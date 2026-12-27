// The shared ErrorText's announcement (slice wp8-a11y-pass-1, review rework F-M3): an error line mounts when its error
// appears, so on iOS it is spoken then, once; Android reads it through its assertive live region and nothing is
// spoken; it stays silent when the error goes away; a non-string child is read by the live region only; and the same
// words are not spoken twice while the line stays mounted (docs/DECISIONS.md W8 decision 1). Synthetic text only.
import { render, screen } from '@testing-library/react-native';
import { AccessibilityInfo, Platform, Text, View } from 'react-native';

import { checkEachTest } from '../../lib/testing/a11y';
import { ErrorText } from './ui';

jest.mock('expo-router', () => ({ Link: ({ children }: { children: never }) => children }));

const ERROR = 'Synthetic error line';
const OTHER = 'Another synthetic error line';

function Host({ error }: { error: string | null }) {
  return <View>{error === null ? null : <ErrorText>{error}</ErrorText>}</View>;
}

let announce: jest.SpyInstance;

beforeEach(() => {
  announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
  announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
});

afterEach(() => {
  announce.mockRestore();
});

describe('ErrorText on iOS', () => {
  checkEachTest({ header: false });
  let os: { restore: () => void };
  beforeEach(() => {
    os = jest.replaceProperty(Platform, 'OS', 'ios');
  });
  afterEach(() => {
    os.restore();
  });

  it('says nothing while there is no error, and speaks the line once when it appears', async () => {
    const view = await render(<Host error={null} />);
    expect(announce).not.toHaveBeenCalled();
    await view.rerender(<Host error={ERROR} />);
    expect(screen.getByRole('alert').props.accessibilityLiveRegion).toBe('assertive');
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledWith(ERROR);
  });

  it('a screen that mounts already showing the error speaks it once', async () => {
    await render(<Host error={ERROR} />);
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledWith(ERROR);
  });

  it('stays silent when the error goes away, and speaks again when it comes back', async () => {
    const view = await render(<Host error={ERROR} />);
    await view.rerender(<Host error={null} />);
    expect(screen.queryByRole('alert')).toBeNull();
    expect(announce).toHaveBeenCalledTimes(1);
    await view.rerender(<Host error={ERROR} />);
    expect(announce).toHaveBeenCalledTimes(2);
  });

  it('speaks new words while mounted, but not the same words twice (W8 decision 1)', async () => {
    const view = await render(<Host error={ERROR} />);
    await view.rerender(<Host error={ERROR} />);
    expect(announce).toHaveBeenCalledTimes(1);
    await view.rerender(<Host error={OTHER} />);
    expect(announce).toHaveBeenCalledTimes(2);
    expect(announce).toHaveBeenLastCalledWith(OTHER);
  });

  it('a non-string child is not spoken (the live region reads it); every call site passes a string', async () => {
    await render(
      <ErrorText>
        <Text>{ERROR}</Text>
      </ErrorText>,
    );
    expect(screen.getByRole('alert')).toBeTruthy();
    expect(announce).not.toHaveBeenCalled();
  });
});

describe('ErrorText on Android', () => {
  checkEachTest({ header: false });
  it('speaks nothing: the assertive live region reads the line', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'android');
    const view = await render(<Host error={null} />);
    await view.rerender(<Host error={ERROR} />);
    expect(screen.getByRole('alert').props.accessibilityLiveRegion).toBe('assertive');
    expect(announce).not.toHaveBeenCalled();
    os.restore();
  });
});
