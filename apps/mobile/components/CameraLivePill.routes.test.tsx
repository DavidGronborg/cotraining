// The route-level test of AC-4.11: every route under app/, rendered through the real root layout,
// shows the camera-live indicator while a session is live, and none while idle. The routes are read
// from the file system, so a route a later slice adds is covered without editing this test. It lives
// in components/, not app/, because expo-router turns every file under app/ into a route.
import { readdirSync, statSync } from 'fs';
import { join, relative, sep } from 'path';

import { act, renderRouter, screen } from 'expo-router/testing-library';

import { getHealth } from '../lib/api/health';
import { da } from '../lib/i18n/da';
import { en } from '../lib/i18n/en';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { useLiveStore } from '../lib/live/live-store';

jest.mock('../lib/api/health', () => {
  const actual = jest.requireActual('../lib/api/health');
  return { ...actual, getHealth: jest.fn() };
});
jest.mock('../lib/api/config', () => ({
  apiBaseUrl: () => 'http://api.synthetic.test',
}));

const APP = join(__dirname, '..', 'app');

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    return statSync(full).isDirectory() ? files(full) : [full];
  });
}

/** A file under app/, as path segments, to its URL; null when it is not a route (layout, `+` file, test). */
function toUrl(parts: string[]): string | null {
  const name = parts[parts.length - 1];
  if (!/\.tsx?$/.test(name) || name.startsWith('_layout.') || name.startsWith('+') || /\.test\./.test(name)) {
    return null;
  }
  const segments = parts
    .map((p, i) => (i === parts.length - 1 ? p.replace(/\.tsx?$/, '') : p))
    .filter((p) => !/^\(.*\)$/.test(p))
    .map((p) => (/^\[.*\]$/.test(p) ? 'synthetic-1' : p));
  if (segments[segments.length - 1] === 'index') segments.pop();
  return '/' + segments.join('/');
}

function routesUnder(dir: string): string[] {
  const urls = files(dir)
    .map((f) => toUrl(relative(dir, f).split(sep)))
    .filter((u): u is string => u !== null);
  return [...new Set(urls)].sort();
}

const routes = routesUnder(APP);
const mockedGetHealth = getHealth as jest.MockedFunction<typeof getHealth>;

beforeEach(() => {
  mockedGetHealth.mockReset();
  mockedGetHealth.mockReturnValue(new Promise(() => {}));
});

afterEach(async () => {
  await act(async () => {
    useLiveStore.getState().endLive();
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the route enumeration', () => {
  it('finds the home route at least', () => {
    expect(routes).toContain('/');
  });

  it('maps groups, params and index files to URLs, and skips what is not a route', () => {
    const cases: [string, string | null][] = [
      ['index.tsx', '/'],
      ['(tabs)/index.tsx', '/'],
      ['(tabs)/today.tsx', '/today'],
      ['pact/[id].tsx', '/pact/synthetic-1'],
      ['[...rest].tsx', '/synthetic-1'],
      ['_layout.tsx', null],
      ['pact/_layout.tsx', null],
      ['+not-found.tsx', null],
      ['index.test.tsx', null],
    ];
    for (const [path, url] of cases) expect(toUrl(path.split('/'))).toBe(url);
  });
});

describe.each(routes)('route %s through the real root layout (AC-4.11)', (route) => {
  it('shows the indicator, named in da and en, while a session is live', async () => {
    useLiveStore.getState().startLive();
    await renderRouter(APP, { initialUrl: route });
    expect(screen).toHavePathname(route);
    expect(screen.getByLabelText(da.camera.name)).toBeTruthy();
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByLabelText(en.camera.name)).toBeTruthy();
  });

  it('shows the capturing state while a snap is taken', async () => {
    useLiveStore.getState().startLive();
    useLiveStore.getState().setIndicator('capturing');
    await renderRouter(APP, { initialUrl: route });
    expect(screen.getByLabelText(da.camera.name).props.accessibilityValue).toEqual({
      text: da.camera.state.capturing,
    });
  });

  it('shows no indicator while no session is live', async () => {
    await renderRouter(APP, { initialUrl: route });
    expect(screen.queryByLabelText(da.camera.name)).toBeNull();
  });
});
