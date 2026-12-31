// The camera session's commands: the camera Start with the consent sheet's version and locale (W15a, AC-4.5, AC-9.5,
// THREAT-MODEL T8), and the landed End (features/checkin/queries.ts), which submits the session for the partner's
// verdict like a manual one. The Start's answer is the session view; it names no moment, and nothing here asks for one.
import type { CameraStartBody } from '../../lib/api/checkin';
import type { Locale } from '../../lib/i18n';
import { useCameraStartSession } from '../checkin/queries';
import { consentLocale } from '../pact/consent';
import { SESSION_CONSENT_TEXT_VERSION } from '../pact/rules';

export { useEndSession } from '../checkin/queries';

/**
 * The camera Start's body: the planned length, and the consent sheet's text version in `locale`, the language the sheet
 * was agreed in (ConsentSheet), else the app's current language.
 */
export function cameraStartBody(plannedMinutes: number, locale: Locale = consentLocale()): CameraStartBody {
  return {
    planned_minutes: plannedMinutes,
    consent_version: SESSION_CONSENT_TEXT_VERSION,
    consent_locale: locale,
  };
}

/** Start a session with the camera: `start(sessionId, plannedMinutes, { locale, onSuccess, onSettled })`. */
export function useCameraStart(pactId: string) {
  const command = useCameraStartSession(pactId);
  return {
    start: (
      sessionId: string,
      plannedMinutes: number,
      options?: { locale?: Locale; onSuccess?: () => void; onSettled?: () => void },
    ) =>
      command.mutate(
        { sessionId, body: cameraStartBody(plannedMinutes, options?.locale) },
        { onSuccess: () => options?.onSuccess?.(), onSettled: () => options?.onSettled?.() },
      ),
    isPending: command.isPending,
    error: command.error,
    reset: command.reset,
  };
}
