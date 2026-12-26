// Static export only (apps/web/AGENTS.md): `next build` writes plain files to out/ and nothing runs on a server.
// Next's rewrites, redirects and headers are unsupported in an export, so host routing (the /i/* rewrite and
// the Apple association file's content type) lives in public/staticwebapp.config.json.
import { readWebConfig } from './lib/invite.mjs';

// The invite page's API base URL and optional get-the-app link are inlined into the bundle at build time.
// A malformed value fails the build and names the variable, never the value; COTRAINING_WEB_STRICT=1 (a deploy
// build) also refuses an unset API base URL.
const { apiBaseUrl, getAppUrl } = readWebConfig(process.env, { strict: process.env.COTRAINING_WEB_STRICT === '1' });

/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  trailingSlash: true,
  images: { unoptimized: true },
  poweredByHeader: false,
  env: { COTRAINING_API_BASE_URL: apiBaseUrl, COTRAINING_GET_APP_URL: getAppUrl },
};

export default nextConfig;
