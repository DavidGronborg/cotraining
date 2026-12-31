// Screen 7's consent sheet (UX-SPEC 6, SPEC AC-4.5, AC-9.5) inline in the session route, never a Modal or a modal
// presentation, so nothing can cover the camera-live pill (apps/mobile/AGENTS.md; W7 decision 2, W8 decision 1). One
// idea per row in reading order, the numbers and the partner's name by interpolation, then one checkbox, reset on every
// mount (every Start), that enables Start session. The Start key is the acknowledgement: the server stores it with the
// sheet's text version (SESSION_CONSENT_TEXT_VERSION). A decliner reads what declining means and may pause the pact
// (it needs the partner). The words are marked for David's and counsel's read (lib/i18n, C1, C4).
// The locale sent is the one the text was shown in when the box was ticked: a language switch after the tick unticks
// it, so the owner agrees again to the text now shown (round-1 review, F-m8).
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { Locale } from '../../lib/i18n';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { ActionButton, Checkbox, ErrorText, styles as ui, TextLink } from '../auth/ui';
import { MEDIA_RETENTION_DAYS } from '../pact/rules';

/** The six rows of UX-SPEC 6, in order; row 6 is counsel's wording (C1). */
const ROWS = [
  'session.consent.row1',
  'session.consent.row2',
  'session.consent.row3',
  'session.consent.row4',
  'session.consent.row5',
  'session.consent.row6',
] as const;

export function ConsentSheet({
  partnerName,
  busy,
  error,
  onStart,
  onBack,
}: {
  partnerName: string;
  /** The Start is on its way: the key shows its spinner (UX-SPEC 5 row 7). */
  busy: boolean;
  /** A refused or failed Start, in words, or null. */
  error: string | null;
  /** Start session, with the language the agreed text was shown in. */
  onStart: (locale: Locale) => void;
  onBack: () => void;
}): ReactElement {
  const { t } = useTranslation();
  const locale = useLocaleStore((s) => s.locale);
  // The language the box was ticked in; the tick holds only while the text is still shown in it.
  const [agreedIn, setAgreedIn] = useState<Locale | null>(null);
  const agreed = agreedIn !== null && agreedIn === locale;
  return (
    <View style={ui.block} testID="session-consent">
      <Text style={ui.body} accessibilityRole="header">
        {t('session.consent.title')}
      </Text>
      {ROWS.map((key) => (
        <Text key={key} style={ui.body} testID={`session-consent-${key.slice(-4)}`}>
          {t(key, { partner: partnerName, days: MEDIA_RETENTION_DAYS })}
        </Text>
      ))}
      <Checkbox label={t('session.consent.agree')} checked={agreed} onChange={(on) => setAgreedIn(on ? locale : null)} />
      <ActionButton
        label={t('session.consent.start')}
        disabled={!agreed}
        busy={busy}
        onPress={() => {
          if (agreedIn !== null && agreedIn === locale) onStart(agreedIn);
        }}
        testID="session-consent-start"
      />
      {error !== null && <ErrorText>{error}</ErrorText>}
      <TextLink href="/pact" label={t('session.consent.howSnapsWork')} testID="session-how-snaps-work" />
      <Text style={ui.label}>{t('session.consent.decline')}</Text>
      <TextLink href="/pact" label={t('session.consent.pause')} testID="session-pause-pact" />
      <ActionButton label={t('session.consent.back')} onPress={onBack} secondary testID="session-consent-back" />
    </View>
  );
}
