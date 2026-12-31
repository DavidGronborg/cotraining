import { COPY, type Locale } from '../lib/copy';

// The magic-link fallback page (W14d): /auth/magic-link in Danish, /en/auth/magic-link in English. The mailed link
// opens the app on an iPhone that has it (the `/auth/magic-link` component of apple-app-site-association); this page shows
// only when it opens in a browser instead. It is a server component with no script: it never reads, shows or
// forwards the token in the query string, sets no cookie, uses no storage and sends no referrer.
export function MagicLinkPage({ locale }: { locale: Locale }) {
  const copy = COPY[locale];
  return (
    <main>
      <h1>{copy.magicLinkHeading}</h1>
      <p>{copy.magicLinkBody}</p>
      <p>{copy.magicLinkNotHere}</p>
    </main>
  );
}
