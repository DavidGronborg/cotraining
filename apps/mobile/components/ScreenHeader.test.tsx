// ScreenHeader's `underChrome` (W5 decision 2): inside the root layout TopChrome owns the top inset and the
// pill clearance, so the header takes neither; without the prop it keeps its own reserve (nav.test.tsx).
import { render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import '../lib/i18n';
import { checkEachTest } from '../lib/testing/a11y';
import { PILL_CLEARANCE } from './metrics';
import { ScreenHeader } from './ScreenHeader';

const metrics = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 47, left: 0, right: 0, bottom: 34 },
};

function wrapper({ children }: { children: ReactNode }) {
  return <SafeAreaProvider initialMetrics={metrics}>{children}</SafeAreaProvider>;
}

function paddingTop(): unknown {
  const style = screen.getByTestId('screen-header').props.style;
  return [style].flat(Infinity).reduce<Record<string, unknown>>((a, s) => ({ ...a, ...(s as object) }), {}).paddingTop;
}

describe('ScreenHeader underChrome', () => {
  checkEachTest();
  it('takes no top inset and no pill clearance under the root layout chrome', async () => {
    await render(<ScreenHeader title="I dag" underChrome />, { wrapper });
    expect(paddingTop()).toBe(0);
    expect(screen.getByRole('header', { name: 'I dag' })).toBeTruthy();
  });

  it('keeps its own reserve without the prop', async () => {
    await render(<ScreenHeader title="I dag" />, { wrapper });
    expect(paddingTop()).toBe(metrics.insets.top + PILL_CLEARANCE);
  });

  it('keeps its own reserve with underChrome false', async () => {
    await render(<ScreenHeader title="I dag" underChrome={false} />, { wrapper });
    expect(paddingTop()).toBe(metrics.insets.top + PILL_CLEARANCE);
  });
});
