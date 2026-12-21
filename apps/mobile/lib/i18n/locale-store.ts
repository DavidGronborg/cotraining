// The app's current language. Changing it here changes i18next, so every `t()` follows.
import { create } from 'zustand';

import i18n, { DEFAULT_LOCALE, type Locale } from './index';

type LocaleState = {
  locale: Locale;
  setLocale: (locale: Locale) => Promise<void>;
};

export const useLocaleStore = create<LocaleState>((set) => ({
  locale: DEFAULT_LOCALE,
  setLocale: async (locale) => {
    await i18n.changeLanguage(locale);
    set({ locale });
  },
}));
