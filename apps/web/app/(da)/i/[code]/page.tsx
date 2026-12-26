import type { Metadata } from 'next';

import { InvitePage } from '../../../../components/InvitePage';
import { PLACEHOLDER_INVITE_CODE } from '../../../../lib/site';

// The Danish invite page /i/{code}. Codes are unknown at build time, so the export pre-renders one shell
// (out/i/placeholder/index.html) and the host rewrites every /i/* to it (public/staticwebapp.config.json).
// InvitePage reads the real code from location.pathname in the browser and calls the public preview.
// The code is in the URL, so no referrer leaves the page and it is not indexed.
export const dynamicParams = false;

export const metadata: Metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } };

export function generateStaticParams() {
  return [{ code: PLACEHOLDER_INVITE_CODE }];
}

export default function DanishInvitePage() {
  return <InvitePage locale="da" />;
}
