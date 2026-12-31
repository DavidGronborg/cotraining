import type { Metadata } from 'next';

import { MagicLinkPage } from '../../../../components/MagicLinkPage';

// The Danish magic-link fallback page /auth/magic-link (W14d). The token is in the query string, so no referrer
// leaves the page, it is not indexed, and the page has no script that could read it.
export const metadata: Metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } };

export default function DanishMagicLinkPage() {
  return <MagicLinkPage locale="da" />;
}
