import type { Metadata } from 'next';
import type { ReactNode } from 'react';

import '../globals.css';
import { COPY } from '../../lib/copy';
import { LOCALE_PATH } from '../../lib/site';

// Root layout for the Danish pages (/ and /i/{code}): one of two root layouts, so each page has the
// right <html lang>.
export const metadata: Metadata = {
  title: COPY.da.metaTitle,
  description: COPY.da.metaDescription,
  alternates: { languages: { da: LOCALE_PATH.da, en: LOCALE_PATH.en } },
};

export default function DanishRootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="da">
      <body>{children}</body>
    </html>
  );
}
