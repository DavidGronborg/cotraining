// The live channel's address, from the API base URL (lib/api/config.ts): `http` becomes `ws`, `https` becomes `wss`,
// and the path is `/v1/live`. Nothing else goes in it: the access token is the first frame, never the URL, a query or
// a header (services/api/AGENTS.md "Live channel", T6).

const SCHEME = /^(https?):\/\/([^?#]+)$/i;

export function liveUrl(base: string): string {
  const match = SCHEME.exec(base.trim().replace(/\/+$/, ''));
  if (match === null) throw new Error('the API base URL is not an http or https address');
  const scheme = match[1].toLowerCase() === 'https' ? 'wss' : 'ws';
  return `${scheme}://${match[2]}/v1/live`;
}
