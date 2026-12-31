// The mounted push lifecycle with expo-notifications and expo-router mocked at the module boundary: it never asks on
// mount, routes a tap once (the cold-start one too) after the session and pact are read, opens Today for snap_now and
// removes every listener on unmount. Synthetic ids only.
import { act, render } from '@testing-library/react-native';
import { AppState } from 'react-native';

import { PushLifecycle, type PushLifecycleProps } from './PushLifecycle';

const SESSION = '00000000-0000-4000-8000-0000000000a1';

const mockRemove = { token: jest.fn(), response: jest.fn() };
const mockListeners: { token?: () => void; response?: (r: unknown) => void } = {};
const mockLast: { value: unknown } = { value: null };

jest.mock('expo-notifications', () => ({
  addPushTokenListener: jest.fn((fn: () => void) => {
    mockListeners.token = fn;
    return { remove: mockRemove.token };
  }),
  addNotificationResponseReceivedListener: jest.fn((fn: (r: unknown) => void) => {
    mockListeners.response = fn;
    return { remove: mockRemove.response };
  }),
  getLastNotificationResponseAsync: jest.fn(async () => mockLast.value),
  setNotificationHandler: jest.fn(),
  requestPermissionsAsync: jest.fn(),
  getPermissionsAsync: jest.fn(),
}));

const mockRouter = { push: jest.fn(), navigate: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));

const mockStore = { refresh: jest.fn(async () => {}), onTokenChange: jest.fn(async () => {}) };
jest.mock('./store', () => ({ usePushStore: { getState: () => mockStore } }));
jest.mock('./channels', () => ({ installChannels: jest.fn(async () => {}) }));

// eslint-disable-next-line @typescript-eslint/no-require-imports
const notifications = require('expo-notifications') as Record<string, jest.Mock>;
// eslint-disable-next-line @typescript-eslint/no-require-imports
const channels = require('./channels') as { installChannels: jest.Mock };

function response(id: string, data: unknown) {
  return { actionIdentifier: 'expo.modules.notifications.actions.DEFAULT', notification: { request: { identifier: id, content: { data } } } };
}

const READY: PushLifecycleProps = { signedIn: true, hasPact: true, ready: true };
const flush = () => act(async () => {
  await new Promise((r) => setTimeout(r, 0));
});

beforeEach(() => {
  jest.clearAllMocks();
  mockLast.value = null;
  delete mockListeners.token;
  delete mockListeners.response;
});

describe('PushLifecycle', () => {
  it('on mount sets the handler, installs channels, reads the permission and asks nothing', async () => {
    await render(<PushLifecycle {...READY} />);
    await flush();
    expect(notifications.setNotificationHandler).toHaveBeenCalledTimes(1);
    const handler = notifications.setNotificationHandler.mock.calls[0][0] as { handleNotification: () => Promise<unknown> };
    await expect(handler.handleNotification()).resolves.toEqual({
      shouldShowBanner: true,
      shouldShowList: true,
      shouldPlaySound: true,
      shouldSetBadge: false,
    });
    expect(channels.installChannels).toHaveBeenCalledTimes(1);
    expect(mockStore.refresh).toHaveBeenCalledTimes(1);
    expect(notifications.requestPermissionsAsync).not.toHaveBeenCalled();
  });

  it('a tap on session_finished opens the verify view', async () => {
    await render(<PushLifecycle {...READY} />);
    await flush();
    await act(async () => mockListeners.response?.(response('n-1', { kind: 'session_finished', session_id: SESSION })));
    expect(mockRouter.push).toHaveBeenCalledWith(`/verify/${SESSION}`);
  });

  it('a tap on snap_now opens Today', async () => {
    await render(<PushLifecycle {...READY} />);
    await flush();
    await act(async () => mockListeners.response?.(response('n-2', { kind: 'snap_now', session_id: SESSION })));
    expect(mockRouter.navigate).toHaveBeenCalledWith('/');
    expect(mockRouter.push).not.toHaveBeenCalled();
  });

  it('the cold-start tap waits until ready, then opens once, also when the listener repeats it', async () => {
    mockLast.value = response('n-3', { kind: 'plan_locked' });
    const view = await render(<PushLifecycle signedIn={false} hasPact={false} ready={false} />);
    await flush();
    expect(mockRouter.push).not.toHaveBeenCalled();
    await view.rerender(<PushLifecycle {...READY} />);
    await flush();
    expect(mockRouter.push).toHaveBeenCalledWith('/plan');
    await act(async () => mockListeners.response?.(response('n-3', { kind: 'plan_locked' })));
    expect(mockRouter.push).toHaveBeenCalledTimes(1);
  });

  it('a tap while signed out opens nothing', async () => {
    await render(<PushLifecycle signedIn={false} hasPact={false} ready />);
    await flush();
    await act(async () => mockListeners.response?.(response('n-4', { kind: 'chat_message' })));
    expect(mockRouter.push).not.toHaveBeenCalled();
    expect(mockRouter.navigate).not.toHaveBeenCalled();
  });

  it('a token change and the return to the foreground sync the registration', async () => {
    const spy = jest.spyOn(AppState, 'addEventListener');
    await render(<PushLifecycle {...READY} />);
    await flush();
    mockListeners.token?.();
    expect(mockStore.onTokenChange).toHaveBeenCalledTimes(1);
    const onChange = spy.mock.calls[0][1] as (s: string) => void;
    onChange('background');
    onChange('active');
    expect(mockStore.refresh).toHaveBeenCalledTimes(2);
    spy.mockRestore();
  });

  it('removes every listener and the handler on unmount', async () => {
    const view = await render(<PushLifecycle {...READY} />);
    await flush();
    await view.unmount();
    expect(mockRemove.token).toHaveBeenCalledTimes(1);
    expect(mockRemove.response).toHaveBeenCalledTimes(1);
    expect(notifications.setNotificationHandler).toHaveBeenLastCalledWith(null);
  });

  it('a module that cannot answer leaves the app as it was', async () => {
    notifications.addPushTokenListener.mockImplementationOnce(() => {
      throw new Error('synthetic');
    });
    notifications.getLastNotificationResponseAsync.mockImplementationOnce(() => undefined as never);
    const view = await render(<PushLifecycle {...READY} />);
    await flush();
    await view.unmount();
    expect(mockRouter.push).not.toHaveBeenCalled();
  });
});
