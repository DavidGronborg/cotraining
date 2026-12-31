// Work that must run before a sign-out, while the session still holds a valid bearer (WP7, slice wp7-push-client:
// the push device registration is removed with DELETE /v1/me/devices/{id} before the logout clears the pair).
// `lib/auth/session.ts` calls `runBeforeSignOut` first thing in `signOut`. A hook is best effort: its error is
// swallowed and the sign-out never waits longer than the timeout, so a hung network call cannot keep anyone signed
// in. This file imports nothing of the app, so neither the session nor a hook's owner forms a cycle through it.

type Hook = () => Promise<unknown> | unknown;

const hooks = new Set<Hook>();

/** Registers a hook; returns its removal. */
export function onBeforeSignOut(hook: Hook): () => void {
  hooks.add(hook);
  return () => {
    hooks.delete(hook);
  };
}

export const SIGN_OUT_HOOK_TIMEOUT_MS = 3000;

let inFlight: Promise<void> | null = null;

/**
 * Runs every hook at once; resolves when all have settled or the timeout passed, whichever comes first. A call while
 * a run is in flight (a second sign-out tap) joins that run, so no hook runs twice (review F-m4).
 */
export function runBeforeSignOut(timeoutMs: number = SIGN_OUT_HOOK_TIMEOUT_MS): Promise<void> {
  if (inFlight !== null) return inFlight;
  if (hooks.size === 0) return Promise.resolve();
  inFlight = runAll(timeoutMs).finally(() => {
    inFlight = null;
  });
  return inFlight;
}

async function runAll(timeoutMs: number): Promise<void> {
  const settled = Promise.all(
    [...hooks].map(async (hook) => {
      try {
        await hook();
      } catch {
        // Best effort: the sign-out goes on.
      }
    }),
  );
  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<void>((resolve) => {
    timer = setTimeout(resolve, timeoutMs);
  });
  try {
    await Promise.race([settled, timeout]);
  } finally {
    if (timer !== undefined) clearTimeout(timer);
  }
}
