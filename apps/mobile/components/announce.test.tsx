// The screen announcer (slice wp8-a11y-pass-1): iOS only, never on the first render unless asked, once per new message.
import { render } from '@testing-library/react-native';
import { AccessibilityInfo, Platform } from 'react-native';

import { announce, useAnnounce } from './announce';

function Speaker({ message, skipInitial }: { message: string | null; skipInitial?: boolean }): null {
  useAnnounce(message, skipInitial === undefined ? undefined : { skipInitial });
  return null;
}

function spy() {
  const s = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
  s.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
  return s;
}

afterEach(() => {
  jest.restoreAllMocks();
});

describe('announce', () => {
  it('speaks on iOS', () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const s = spy();
    announce('Saved');
    expect(s).toHaveBeenCalledWith('Saved');
  });

  it('says nothing on Android, which reads the live region', () => {
    jest.replaceProperty(Platform, 'OS', 'android');
    const s = spy();
    announce('Saved');
    expect(s).not.toHaveBeenCalled();
  });

  it('says nothing for an empty message', () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const s = spy();
    announce('  ');
    expect(s).not.toHaveBeenCalled();
  });
});

describe('useAnnounce', () => {
  it('never speaks the first render, then each new message once', async () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const s = spy();
    const view = await render(<Speaker message="Loaded" />);
    expect(s).not.toHaveBeenCalled();
    await view.rerender(<Speaker message="Saved" />);
    expect(s).toHaveBeenCalledTimes(1);
    expect(s).toHaveBeenLastCalledWith('Saved');
    await view.rerender(<Speaker message="Saved" />);
    expect(s).toHaveBeenCalledTimes(1);
    await view.rerender(<Speaker message={null} />);
    expect(s).toHaveBeenCalledTimes(1);
    await view.rerender(<Speaker message="Saved" />);
    expect(s).toHaveBeenCalledTimes(2);
  });

  it('speaks the first render when skipInitial is false', async () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const s = spy();
    await render(<Speaker message="Could not save" skipInitial={false} />);
    expect(s).toHaveBeenCalledTimes(1);
    expect(s).toHaveBeenCalledWith('Could not save');
  });

  it('says nothing on Android', async () => {
    jest.replaceProperty(Platform, 'OS', 'android');
    const s = spy();
    const view = await render(<Speaker message={null} />);
    await view.rerender(<Speaker message="Saved" />);
    expect(s).not.toHaveBeenCalled();
  });
});
