import type { Metadata } from 'next';

import { InvitePage } from '../../../../../components/InvitePage';
import { PLACEHOLDER_INVITE_CODE } from '../../../../../lib/site';

// The English invite page /en/i/{code}, the twin of app/(da)/i/[code]/page.tsx under the English root layout:
// one pre-rendered shell (out/en/i/placeholder/index.html) that the host rewrites every /en/i/* to.
export const dynamicParams = false;

export const metadata: Metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } };

export function generateStaticParams() {
  return [{ code: PLACEHOLDER_INVITE_CODE }];
}

export default function EnglishInvitePage() {
  return <InvitePage locale="en" />;
}
