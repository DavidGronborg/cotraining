import { act, render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { Text } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { da } from '../lib/i18n/da';
import '../lib/i18n';
import { useLiveStore } from '../lib/live/live-store';
import { LiveAwareModal } from './LiveAwareModal';

// The root layout's provider, with synthetic insets.
const metrics = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 47, left: 0, right: 0, bottom: 34 },
};

function wrapper({ children }: { children: ReactNode }) {
  return <SafeAreaProvider initialMetrics={metrics}>{children}</SafeAreaProvider>;
}

afterEach(async () => {
  await act(async () => {
    useLiveStore.getState().endLive();
  });
});

describe('LiveAwareModal', () => {
  it('renders its children', async () => {
    await render(
      <LiveAwareModal visible>
        <Text>synthetic sheet body</Text>
      </LiveAwareModal>,
      { wrapper },
    );
    expect(screen.getByText('synthetic sheet body')).toBeTruthy();
  });

  it('carries the camera-live indicator inside the modal while a session is live', async () => {
    useLiveStore.getState().startLive();
    await render(
      <LiveAwareModal visible>
        <Text>synthetic sheet body</Text>
      </LiveAwareModal>,
      { wrapper },
    );
    expect(screen.getByLabelText(da.camera.name)).toBeTruthy();
  });

  it('carries no indicator while no session is live', async () => {
    await render(
      <LiveAwareModal visible>
        <Text>synthetic sheet body</Text>
      </LiveAwareModal>,
      { wrapper },
    );
    expect(screen.queryByLabelText(da.camera.name)).toBeNull();
  });
});
