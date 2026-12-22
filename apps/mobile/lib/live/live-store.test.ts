import { readFileSync } from 'fs';
import { join } from 'path';

import { useLiveStore, type IndicatorState } from './live-store';

afterEach(() => {
  useLiveStore.getState().endLive();
});

describe('the live-session store', () => {
  it('starts idle', () => {
    expect(useLiveStore.getState().status).toBe('idle');
  });

  it('goes live in the live state, takes each indicator state, and ends idle', () => {
    useLiveStore.getState().startLive();
    expect(useLiveStore.getState()).toMatchObject({ status: 'live', indicator: 'live' });
    const states: IndicatorState[] = ['ready', 'capturing', 'off', 'live'];
    for (const s of states) {
      useLiveStore.getState().setIndicator(s);
      expect(useLiveStore.getState().indicator).toBe(s);
    }
    useLiveStore.getState().endLive();
    expect(useLiveStore.getState()).toMatchObject({ status: 'idle', indicator: 'live' });
  });

  it('ignores an indicator change while idle', () => {
    useLiveStore.getState().setIndicator('capturing');
    expect(useLiveStore.getState()).toMatchObject({ status: 'idle', indicator: 'live' });
  });

  it('holds no camera, app-state, timer or network code (D6)', () => {
    const source = readFileSync(join(__dirname, 'live-store.ts'), 'utf8').replace(/\r\n/g, '\n');
    const code = source
      .split('\n')
      .filter((line) => !line.trim().startsWith('//'))
      .join('\n');
    for (const banned of ['expo-camera', 'AppState', 'setTimeout', 'setInterval', 'fetch(']) {
      expect(code).not.toContain(banned);
    }
    expect(code.match(/from '([^']+)'/g)).toEqual(["from 'zustand'"]);
  });
});
