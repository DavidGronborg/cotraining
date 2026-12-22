import type { Locale } from './copy';

// The one invite code the export pre-renders: out/i/placeholder/index.html. The host rewrites every /i/*
// to it (public/staticwebapp.config.json repeats the literal; scripts/verify-export.mjs checks they agree).
// W5 (wp0-web-invite-links) reads the real code from location.pathname.
export const PLACEHOLDER_INVITE_CODE = 'placeholder';

export const LOCALE_PATH: Record<Locale, string> = { da: '/', en: '/en/' };
