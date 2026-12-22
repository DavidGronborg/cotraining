import type { Metadata } from 'next';
import type { ReactNode } from 'react';

import '../globals.css';
import { COPY } from '../../lib/copy';
import { LOCALE_PATH } from '../../lib/site';

// Root layout for the English pages (/en/): one of two root layouts, so each page has the right <html lang>.
export const metadata: Metadata = {
  title: COPY.en.metaTitle,
  description: COPY.en.metaDescription,
  alternates: { languages: { da: LOCALE_PATH.da, en: LOCALE_PATH.en } },
};

export default function EnglishRootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
