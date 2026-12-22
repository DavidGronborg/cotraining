import Link from 'next/link';

import { COPY, type Locale } from '../lib/copy';
import { LOCALE_PATH } from '../lib/site';

// The landing page body for one locale. Static markup only: no script of its own, no external link or asset.
export function Landing({ locale }: { locale: Locale }) {
  const copy = COPY[locale];
  const other: Locale = locale === 'da' ? 'en' : 'da';
  return (
    <main>
      <nav>
        <Link href={LOCALE_PATH[other]} hrefLang={other} lang={other}>
          {copy.switchLabel}
        </Link>
      </nav>
      <h1>{copy.title}</h1>
      <p>{copy.tagline}</p>
      <ul>
        {copy.points.map((point) => (
          <li key={point}>{point}</li>
        ))}
      </ul>
      <p>{copy.beta}</p>
    </main>
  );
}
