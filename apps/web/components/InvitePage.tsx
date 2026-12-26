'use client';

import { useEffect, useState } from 'react';

import { COPY, type Copy, type Locale } from '../lib/copy';
import {
  deepLinks,
  normalizePreview,
  parseInviteCode,
  previewFields,
  previewState,
  previewUrl,
  type PreviewField,
} from '../lib/invite.mjs';
import { LOCALE_PATH } from '../lib/site';

// The invite page body for one locale (/i/{code} in Danish, /en/i/{code} in English). The export pre-renders one
// shell per locale; the code is read from location.pathname after mount, never from route params (they hold the
// shell's own code). It calls the public preview GET /v1/invites/{code} on the API base URL inlined at build time
// and shows only what previewFields returns (AC-2.2, THREAT-MODEL T10), as text nodes: forfeit_text is user text.
// The request sends no credentials and no referrer. No cookie, no storage, no third-party request.

type Status = 'loading' | 'ready' | 'invalid' | 'busy' | 'unreachable';

type View = {
  status: Status;
  fields: PreviewField[];
  links?: { app: string; universal: string };
  switchHref?: string;
};

const TIMEOUT_MS = 10_000;
const API_BASE_URL = process.env.COTRAINING_API_BASE_URL;
const GET_APP_URL = process.env.COTRAINING_GET_APP_URL;

function label(copy: Copy, field: PreviewField): string {
  switch (field.key) {
    case 'inviter_display_name':
      return copy.inviteFrom;
    case 'reliability':
      return copy.inviteReliability;
    case 'terms.length_weeks':
      return copy.inviteLengthWeeks;
    case 'terms.forfeit_text':
      return copy.inviteForfeit;
  }
}

async function load(pathname: string, origin: string, signal: AbortSignal): Promise<View> {
  const parsed = parseInviteCode(pathname);
  if (parsed === undefined) return { status: 'invalid', fields: [] };
  const { code } = parsed;
  const base = { fields: [], links: deepLinks(code, origin) };
  const url = previewUrl(API_BASE_URL, code);
  if (url === undefined) return { ...base, status: 'unreachable' };
  try {
    const res = await fetch(url, {
      method: 'GET',
      credentials: 'omit',
      cache: 'no-store',
      referrerPolicy: 'no-referrer',
      signal,
    });
    const state = previewState(res.status);
    if (state !== 'ready') return { ...base, status: state };
    const preview = normalizePreview(await res.json());
    if (preview === undefined) return { ...base, status: 'unreachable' };
    return { ...base, status: 'ready', fields: previewFields(preview) };
  } catch {
    return { ...base, status: 'unreachable' };
  }
}

export function InvitePage({ locale }: { locale: Locale }) {
  const copy = COPY[locale];
  const other: Locale = locale === 'da' ? 'en' : 'da';
  const [view, setView] = useState<View>({ status: 'loading', fields: [] });

  useEffect(() => {
    let cancelled = false;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    const { pathname, origin } = window.location;
    const code = parseInviteCode(pathname)?.code;
    const switchHref = code === undefined ? undefined : `${other === 'en' ? '/en' : ''}/i/${encodeURIComponent(code)}/`;
    load(pathname, origin, controller.signal).then((next) => {
      clearTimeout(timer);
      if (!cancelled) setView({ ...next, switchHref });
    });
    return () => {
      cancelled = true;
      clearTimeout(timer);
      controller.abort();
    };
  }, [other]);

  return (
    <main>
      <nav>
        <a href={view.switchHref ?? LOCALE_PATH[other]} hrefLang={other} lang={other}>
          {copy.inviteSwitchLabel}
        </a>
      </nav>
      <h1>{copy.inviteHeading}</h1>
      {view.status === 'loading' && <p role="status">{copy.inviteLoading}</p>}
      {view.status === 'invalid' && <p role="alert">{copy.inviteInvalid}</p>}
      {view.status === 'busy' && <p role="alert">{copy.inviteBusy}</p>}
      {view.status === 'unreachable' && <p role="alert">{copy.inviteUnreachable}</p>}
      {view.status === 'ready' && (
        <section>
          <dl>
            {view.fields.map((field) =>
              field.key === 'inviter_display_name' && field.value === null ? (
                <div key={field.key}>
                  <dt>{copy.inviteNoName}</dt>
                </div>
              ) : (
                <div key={field.key}>
                  <dt>{label(copy, field)}</dt>
                  <dd>{String(field.value)}</dd>
                </div>
              ),
            )}
          </dl>
        </section>
      )}
      {view.links !== undefined && (
        <>
          <p>
            <a href={view.links.app}>{copy.inviteOpenApp}</a>
          </p>
          <p>
            {copy.inviteLinkLabel} <a href={view.links.universal}>{view.links.universal}</a>
          </p>
        </>
      )}
      <p>
        {GET_APP_URL ? (
          <a href={GET_APP_URL} rel="noreferrer">
            {copy.inviteGetApp}
          </a>
        ) : (
          copy.inviteGetAppNoLink
        )}
      </p>
    </main>
  );
}
