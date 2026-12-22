// Static export only (apps/web/AGENTS.md): `next build` writes plain files to out/ and nothing runs on a server.
// Next's rewrites, redirects and headers are unsupported in an export, so host routing (the /i/* rewrite and
// the Apple association file's content type) lives in public/staticwebapp.config.json.
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  trailingSlash: true,
  images: { unoptimized: true },
  poweredByHeader: false,
};

export default nextConfig;
