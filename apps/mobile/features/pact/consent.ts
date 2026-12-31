// The language a consent text was shown in, sent with its version (THREAT-MODEL T8: version and locale; W15a decision
// 5). It is the app's current language, the one every `t()` renders in. Callers read it at the agreeing act itself,
// before any await: the pact signature when Sign is pressed (features/pact/queries.ts), the session Start when the
// consent box is ticked (features/session/ConsentSheet.tsx), never later (round-1 review, F-m8).
import type { Locale } from '../../lib/i18n';
import { useLocaleStore } from '../../lib/i18n/locale-store';

/** The current language of the app, `da` or `en`: the consent text's locale. */
export function consentLocale(): Locale {
  return useLocaleStore.getState().locale;
}
