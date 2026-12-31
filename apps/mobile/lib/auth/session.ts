// The session: who is signed in, and the only code that touches the token pair.
//
// Rules this file keeps (docs/DECISIONS.md W4 decisions 2 to 4):
// - The pair lives in the token store (Keychain) only; `pending` (a provider credential held for the 16+
//   retry) lives in memory only and is never persisted.
// - Refresh is single flight: concurrent 401s share one POST /v1/auth/refresh, because the API revokes the
//   whole token family when a spent refresh token is presented again (W3 decisions 4 and 19, no grace).
//   The rotated pair is written to the store before the new access token is used.
// - Sign-out wins over a refresh in flight: it waits for the refresh to settle, and a refresh that started
//   before the sign-out never writes its pair back (review F-M1). The logout still revokes the family,
//   because the API revokes a family from any of its tokens, spent or not.
// - A 503 or a network failure is "not ready", never a bad credential: it keeps the tokens.
import { create } from 'zustand';

import * as authApi from '../api/auth';
import type { Provider, TokenPair } from '../api/auth';
import { apiBaseUrl } from '../api/config';
import { ApiError, type ApiErrorKind, isApiError, withAuth } from '../api/http';
import * as meApi from '../api/me';
import type { Me, MePatch } from '../api/me';
import { type Locale, LOCALES } from '../i18n';
import { useLocaleStore } from '../i18n/locale-store';
import { useAdminSession } from './admin-session';
import { deviceTimeZone } from './device-zone';
import { runBeforeSignOut } from './sign-out-hooks';
import * as tokenStore from './token-store';
import type { StoredTokens } from './token-store';

export type SessionStatus = 'loading' | 'signed-out' | 'age-needed' | 'signed-in';

/** A catalogue key shown on the welcome screen. */
export type SessionNotice = 'auth.error.expired' | 'auth.error.unavailable' | 'auth.error.network';

/** The provider credential held, in memory only, while screen 2 asks for the 16+ confirmation. */
export type PendingCredential = { provider: Provider; idToken: string; nonce: string };

/** What a sign-in or profile call came to. Errors are returned, not thrown: the screens map the kind. */
export type Outcome = { ok: true } | { ok: false; kind: ApiErrorKind | 'unknown' };

export type SessionDeps = {
  baseUrl: () => string;
  api: {
    signInWithProviderToken: typeof authApi.signInWithProviderToken;
    signInDev: typeof authApi.signInDev;
    refreshTokens: typeof authApi.refreshTokens;
    signOut: typeof authApi.signOut;
    getMe: typeof meApi.getMe;
    updateMe: typeof meApi.updateMe;
  };
  tokens: {
    save: (t: StoredTokens) => Promise<void>;
    load: () => Promise<StoredTokens | null>;
    clear: () => Promise<void>;
  };
  now: () => number;
  locale: () => Locale;
  applyLocale: (locale: Locale) => Promise<void>;
  timeZone: () => string | undefined;
  /** Runs while the bearer is still valid, before the logout (lib/auth/sign-out-hooks.ts; WP7 push). */
  beforeSignOut?: () => Promise<void>;
};

export type SessionState = {
  status: SessionStatus;
  me: Me | null;
  notice: SessionNotice | null;
  pending: PendingCredential | null;
  bootstrap: () => Promise<void>;
  signInWithProvider: (credential: PendingCredential) => Promise<Outcome>;
  confirmAge: () => Promise<Outcome>;
  cancelAge: () => void;
  signInDev: (email: string, passphrase: string, ageConfirmed: boolean) => Promise<Outcome>;
  refresh: () => Promise<string>;
  loadMe: () => Promise<Outcome>;
  updateProfile: (patch: MePatch) => Promise<Outcome>;
  signOut: () => Promise<void>;
  clearNotice: () => void;
  /**
   * Run a bearer call with the current access token: one refresh and one retry on a 401, and a refresh the
   * API refuses ends the session. The only way a feature makes a signed-in call (W5 decision 1).
   */
  authed: <T>(call: (bearer: string) => Promise<T>) => Promise<T>;
};

/** Refresh this long before the access token's stated expiry, so a call never leaves with a dying token. */
const EXPIRY_MARGIN_MS = 30_000;

/** A refresh overtaken by a sign-out. Not an ApiError: it must not end the session a second time. */
class SignedOutDuringRefresh extends Error {
  constructor() {
    super('signed out while the refresh was in flight');
    this.name = 'SignedOutDuringRefresh';
  }
}

function kindOf(err: unknown): ApiErrorKind | 'unknown' {
  return isApiError(err) ? err.kind : 'unknown';
}

function noticeFor(kind: ApiErrorKind | 'unknown'): SessionNotice | null {
  if (kind === 'unavailable') return 'auth.error.unavailable';
  if (kind === 'network') return 'auth.error.network';
  return null;
}

function asLocale(value: string): Locale | undefined {
  return (LOCALES as readonly string[]).includes(value) ? (value as Locale) : undefined;
}

export const defaultDeps: SessionDeps = {
  baseUrl: apiBaseUrl,
  api: {
    signInWithProviderToken: authApi.signInWithProviderToken,
    signInDev: authApi.signInDev,
    refreshTokens: authApi.refreshTokens,
    signOut: authApi.signOut,
    getMe: meApi.getMe,
    updateMe: meApi.updateMe,
  },
  tokens: { save: tokenStore.saveTokens, load: tokenStore.loadTokens, clear: tokenStore.clearTokens },
  now: () => Date.now(),
  locale: () => useLocaleStore.getState().locale,
  applyLocale: (locale) => useLocaleStore.getState().setLocale(locale),
  timeZone: () => deviceTimeZone(),
  beforeSignOut: () => runBeforeSignOut(),
};

export function createSessionStore(deps: SessionDeps = defaultDeps) {
  const store = create<SessionState>((set, get) => {
    let inflight: Promise<string> | null = null;
    /** Bumped when a sign-out starts; a refresh started in an older generation stores nothing. */
    let generation = 0;
    /** Set while a sign-out runs: a refresh asked for meanwhile is refused before any request leaves (RT32). */
    let signingOut = false;

    const stored = (p: TokenPair): StoredTokens => ({
      access: p.access_token,
      refresh: p.refresh_token,
      expiresAt: deps.now() + p.expires_in * 1000,
    });

    const signedOut = async (notice: SessionNotice | null) => {
      await deps.tokens.clear();
      set({ status: 'signed-out', me: null, pending: null, notice });
    };

    const auth = {
      access: async () => {
        const t = await deps.tokens.load();
        return t !== null && t.expiresAt - EXPIRY_MARGIN_MS > deps.now() ? t.access : undefined;
      },
      refresh: () => get().refresh(),
    };

    /** A bearer call; a refresh the API refuses ends the session. */
    const authed = async <T>(call: (bearer: string) => Promise<T>): Promise<T> => {
      try {
        return await withAuth(call, auth);
      } catch (err) {
        if (isApiError(err, 'unauthorized')) await signedOut('auth.error.expired');
        throw err;
      }
    };

    const applyMe = async (me: Me) => {
      set({ me });
      const locale = asLocale(me.locale);
      if (locale !== undefined && locale !== deps.locale()) await deps.applyLocale(locale);
    };

    /** Store the pair, then read the profile. A profile read that fails still leaves the user signed in. */
    const completeSignIn = async (p: TokenPair): Promise<Outcome> => {
      await deps.tokens.save(stored(p));
      set({ status: 'signed-in', pending: null, notice: null });
      try {
        await applyMe(await deps.api.getMe(deps.baseUrl(), p.access_token));
      } catch {
        // The profile screen reads it again (loadMe); the sign-in itself succeeded.
      }
      return { ok: true };
    };

    const providerSignIn = async (c: PendingCredential, ageConfirmed: boolean) =>
      deps.api.signInWithProviderToken(deps.baseUrl(), c.provider, {
        id_token: c.idToken,
        nonce: c.nonce,
        age_confirmed_16_plus: ageConfirmed,
        locale: deps.locale(),
        timezone: deps.timeZone() ?? null,
      });

    return {
      status: 'loading',
      me: null,
      notice: null,
      pending: null,

      bootstrap: async () => {
        let tokens: StoredTokens | null;
        try {
          tokens = await deps.tokens.load();
        } catch {
          tokens = null;
        }
        if (tokens === null) {
          set({ status: 'signed-out', me: null, pending: null });
          return;
        }
        try {
          const me = await authed((bearer) => deps.api.getMe(deps.baseUrl(), bearer));
          set({ status: 'signed-in', notice: null });
          await applyMe(me);
        } catch (err) {
          const kind = kindOf(err);
          if (kind === 'unauthorized') return; // authed already signed out
          // Not ready or offline: the tokens stay, the user stays signed in, the profile reads later.
          set({ status: 'signed-in', notice: noticeFor(kind) });
        }
      },

      signInWithProvider: async (credential) => {
        set({ notice: null });
        try {
          return await completeSignIn(await providerSignIn(credential, false));
        } catch (err) {
          const kind = kindOf(err);
          if (kind === 'age-required') {
            set({ status: 'age-needed', pending: credential });
            return { ok: true };
          }
          return { ok: false, kind };
        }
      },

      confirmAge: async () => {
        const pending = get().pending;
        if (pending === null) {
          set({ status: 'signed-out' });
          return { ok: false, kind: 'unauthorized' };
        }
        try {
          return await completeSignIn(await providerSignIn(pending, true));
        } catch (err) {
          const kind = kindOf(err);
          if (kind === 'unauthorized') {
            // The ID token expired while the user read screen 2: start again from screen 1.
            set({ status: 'signed-out', pending: null, notice: 'auth.error.expired' });
          }
          return { ok: false, kind };
        }
      },

      cancelAge: () => set({ status: 'signed-out', pending: null }),

      signInDev: async (email, passphrase, ageConfirmed) => {
        set({ notice: null });
        try {
          const p = await deps.api.signInDev(deps.baseUrl(), {
            email,
            passphrase,
            age_confirmed_16_plus: ageConfirmed,
            locale: deps.locale(),
            timezone: deps.timeZone() ?? null,
          });
          return await completeSignIn(p);
        } catch (err) {
          return { ok: false, kind: kindOf(err) };
        }
      },

      refresh: () => {
        if (signingOut) return Promise.reject(new SignedOutDuringRefresh());
        if (inflight === null) {
          const started = generation;
          inflight = (async () => {
            const current = await deps.tokens.load();
            if (generation !== started) throw new SignedOutDuringRefresh();
            if (current === null) throw new ApiError('unauthorized', 'no refresh token stored');
            const next = stored(await deps.api.refreshTokens(deps.baseUrl(), current.refresh));
            // The user signed out while the API answered: the rotated pair is never stored.
            if (generation !== started) throw new SignedOutDuringRefresh();
            // Write before use: the old refresh token is already spent on the server.
            await deps.tokens.save(next);
            return next.access;
          })().finally(() => {
            inflight = null;
          });
        }
        return inflight;
      },

      loadMe: async () => {
        try {
          await applyMe(await authed((bearer) => deps.api.getMe(deps.baseUrl(), bearer)));
          return { ok: true };
        } catch (err) {
          return { ok: false, kind: kindOf(err) };
        }
      },

      updateProfile: async (patch) => {
        try {
          await applyMe(await authed((bearer) => deps.api.updateMe(deps.baseUrl(), bearer, patch)));
          return { ok: true };
        } catch (err) {
          return { ok: false, kind: kindOf(err) };
        }
      },

      signOut: async () => {
        // Before anything is revoked: a hook may still make a bearer call (the push device's DELETE).
        if (deps.beforeSignOut !== undefined) await deps.beforeSignOut().catch(() => undefined);
        generation += 1;
        signingOut = true;
        try {
          // Let every refresh in flight settle before the clear, so none can write a pair after it.
          while (inflight !== null) await inflight.catch(() => undefined);
          try {
            const t = await deps.tokens.load();
            if (t !== null) await deps.api.signOut(deps.baseUrl(), t.refresh);
          } catch {
            // Best effort: the server revokes nothing it cannot reach, and the device forgets the pair anyway.
          }
          await signedOut(null);
        } finally {
          // Cleared however the sign-out ends, so a later sign-in can refresh again.
          signingOut = false;
        }
      },

      clearNotice: () => set({ notice: null }),

      authed,
    };
  });
  // The admin token (W10, screen 25) never outlives the member session on this device: every step out of
  // signed-in (a sign-out, a refresh refused, an expired session) forgets it, so the next member cannot use it
  // (review F-M1).
  store.subscribe((state) => {
    if (state.status === 'signed-in') return;
    const admin = useAdminSession.getState();
    if (admin.token !== null || admin.expiresAt !== null) admin.clear();
  });
  return store;
}

export const useSession = createSessionStore();
