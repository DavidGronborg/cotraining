import type { Metadata } from 'next';

import { MagicLinkPage } from '../../../../../components/MagicLinkPage';

// The English magic-link fallback page /en/auth/magic-link (W14d), the twin of app/(da)/auth/magic-link/page.tsx
// under the English root layout.
export const metadata: Metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } };

export default function EnglishMagicLinkPage() {
  return <MagicLinkPage locale="en" />;
}
