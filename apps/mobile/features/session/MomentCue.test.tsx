// Screen 10's cue alone: each step a numeral with its spoken label, and nothing for no step. Nothing mounts it in this
// slice (the capture slices drive it).
import { render, screen } from '@testing-library/react-native';
import { AccessibilityInfo, Platform } from 'react-native';

import '../../lib/i18n';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { MomentCue } from './MomentCue';

describe('the moment cue (screen 10)', () => {
  checkEachTest({ header: false });
  it.each([3, 2, 1] as const)('renders %s with its label', async (step) => {
    await render(<MomentCue step={step} />);
    const cue = screen.getByTestId('session-cue');
    expect(cue.props.children).toBe(step);
    expect(cue.props.accessibilityLabel).toBe(da.session.cue.label.replace('{{step}}', String(step)));
  });

  it('renders nothing with no step', async () => {
    await render(<MomentCue step={null} />);
    expect(screen.queryByTestId('session-cue')).toBeNull();
  });

  it('on iOS speaks each new step', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear();
    const { rerender } = await render(<MomentCue step={null} />);
    await rerender(<MomentCue step={3} />);
    await rerender(<MomentCue step={2} />);
    expect(announce.mock.calls.map((c) => c[0])).toEqual([
      da.session.cue.label.replace('{{step}}', '3'),
      da.session.cue.label.replace('{{step}}', '2'),
    ]);
    announce.mockRestore();
    os.restore();
  });
});
