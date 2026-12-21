// i18next, initialised synchronously at import: Danish is the default and the fallback (AC-8.6).
// The locale store (locale-store.ts) switches the language at runtime. initReactI18next binds
// this instance to react-i18next, so useTranslation() reads it.
import { createInstance } from 'i18next';
import { initReactI18next } from 'react-i18next';

import { da } from './da';
import { en } from './en';

export const LOCALES = ['da', 'en'] as const;
export type Locale = (typeof LOCALES)[number];
export const DEFAULT_LOCALE: Locale = 'da';

const i18n = createInstance();

void i18n.use(initReactI18next).init({
  resources: { da: { translation: da }, en: { translation: en } },
  lng: DEFAULT_LOCALE,
  fallbackLng: DEFAULT_LOCALE,
  supportedLngs: [...LOCALES],
  interpolation: { escapeValue: false },
  initAsync: false,
});

export default i18n;
