import { COPY } from '../../../../lib/copy';
import { PLACEHOLDER_INVITE_CODE } from '../../../../lib/site';

// The invite route /i/{code} as a static placeholder. Codes are unknown at build time, so the export
// pre-renders one shell (out/i/placeholder/index.html) and the host rewrites every /i/* to it
// (public/staticwebapp.config.json). The page never renders the code and fetches nothing.
// W5 (wp0-web-invite-links) fills it in: it reads the real code from location.pathname.
export const dynamicParams = false;

export function generateStaticParams() {
  return [{ code: PLACEHOLDER_INVITE_CODE }];
}

export default async function InvitePlaceholderPage({ params }: { params: Promise<{ code: string }> }) {
  await params;
  return (
    <main>
      <h1>{COPY.da.inviteHeading}</h1>
      <p>{COPY.da.inviteBody}</p>
      <section lang="en">
        <h2>{COPY.en.inviteHeading}</h2>
        <p>{COPY.en.inviteBody}</p>
      </section>
    </main>
  );
}
