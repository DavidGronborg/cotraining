// Screen 8, Camera needed (UX-SPEC 5 row 8, SPEC AC-9.5): the plain explanation, then Allow camera, which asks through
// the CameraPermission port; granted goes back to the consent sheet, and blocked at OS level offers Open Settings. It
// never offers a way to start without the camera. It is shown only with an adapter mounted: until wp4-capture-lib
// supplies one, nothing offers the camera Start and the manual Start (Plan week, Today) remains (W15a decision 8;
// round-1 review, F-M3).
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import { ActionButton, styles as ui } from '../auth/ui';
import { useCameraPermission } from './permission';

export function CameraNeeded({ onGranted, onBack }: { onGranted: () => void; onBack: () => void }): ReactElement {
  const { t } = useTranslation();
  const permission = useCameraPermission();
  const [blocked, setBlocked] = useState(false);
  const [asking, setAsking] = useState(false);

  const ask = async () => {
    setAsking(true);
    const state = await permission.request();
    setAsking(false);
    if (state === 'granted') onGranted();
    else setBlocked(state === 'blocked');
  };

  return (
    <View style={ui.block} testID="session-camera-needed">
      <Text style={ui.body} accessibilityRole="header">
        {t('session.camera.title')}
      </Text>
      <Text style={ui.body}>{t('session.camera.body')}</Text>
      {blocked ? (
        <>
          <Text style={ui.label} accessibilityLiveRegion="polite" testID="session-camera-blocked">
            {t('session.camera.blocked')}
          </Text>
          <ActionButton
            label={t('session.camera.settings')}
            onPress={() => void permission.openSettings()}
            testID="session-camera-settings"
          />
        </>
      ) : (
        <ActionButton label={t('session.camera.allow')} busy={asking} onPress={() => void ask()} testID="session-camera-allow" />
      )}
      <ActionButton label={t('session.consent.back')} onPress={onBack} secondary testID="session-camera-back" />
    </View>
  );
}
