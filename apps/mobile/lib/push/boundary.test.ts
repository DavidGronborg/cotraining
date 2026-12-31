// The push module's source guard (WP7, slice wp7-push-client). Reads every source file of lib/push/ as text (`\r\n`
// folded, comments dropped, tests skipped) and fails when:
// - a file other than permission.ts calls `requestPermissionsAsync` (the ask is Settings' tap, never launch or sign-in);
// - any file schedules a local notification (`scheduleNotificationAsync`: the server outbox is the one sender, AC-7.1);
// - any file calls `fetch` (the network goes only through lib/api/me.ts and `useSession.authed`).
// Also app-wide: no file that imports expo-notifications outside lib/push/permission.ts names `requestPermissionsAsync`;
// `askPermission` is named only in permission.ts and store.ts; and the push store's `ask` is reached only from
// features/settings/SettingsScreen.tsx (its Notifications row's tap). That the row asks only on the tap, never on
// render, is SettingsScreen.test.tsx's; that nothing asks on mount or sign-in is PushLifecycle.test.tsx's and
// store.test.ts's (review F-m1).
import { readdirSync, readFileSync, statSync } from 'fs';
import { join, relative, sep } from 'path';

const APP = join(__dirname, '..', '..');
const SKIP = new Set(['node_modules', 'dist', '.expo', 'ios', 'android']);

function code(path: string): string {
  return readFileSync(path, 'utf8')
    .replace(/\r\n/g, '\n')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

function sources(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      if (!SKIP.has(name)) sources(path, out);
    } else if (/\.tsx?$/.test(name) && !/\.test\.tsx?$/.test(name)) {
      out.push(path);
    }
  }
  return out;
}

const rel = (path: string) => relative(APP, path).split(sep).join('/');
const PUSH_FILES = sources(__dirname);
const APP_FILES = ['app', 'components', 'features', 'lib'].flatMap((d) => sources(join(APP, d)));

describe('lib/push source guard', () => {
  it('reads the push sources', () => {
    expect(PUSH_FILES.map(rel)).toEqual(expect.arrayContaining(['lib/push/permission.ts', 'lib/push/store.ts']));
  });

  it('asks for the permission only in permission.ts', () => {
    const asking = PUSH_FILES.filter((f) => /\brequestPermissionsAsync\b/.test(code(f))).map(rel);
    expect(asking).toEqual(['lib/push/permission.ts']);
  });

  it('no other file that imports expo-notifications asks, app-wide', () => {
    const asking = APP_FILES.filter((f) => {
      const c = code(f);
      return /['"]expo-notifications['"]/.test(c) && /\brequestPermissionsAsync\b/.test(c);
    }).map(rel);
    expect(asking).toEqual(['lib/push/permission.ts']);
  });

  it('askPermission is named only by permission.ts and the push store, app-wide', () => {
    const naming = APP_FILES.filter((f) => /\baskPermission\b/.test(code(f))).map(rel);
    expect(naming.sort()).toEqual(['lib/push/permission.ts', 'lib/push/store.ts']);
  });

  it("the push store's ask is reached only from Settings, app-wide", () => {
    const callers = APP_FILES.filter((f) => {
      const c = code(f);
      return /\b(usePushStore|createPushStore)\b/.test(c) && /\.ask\b/.test(c);
    }).map(rel);
    expect(callers).toEqual(['features/settings/SettingsScreen.tsx']);
  });

  it('schedules no local notification', () => {
    expect(APP_FILES.filter((f) => /\bscheduleNotificationAsync\b/.test(code(f))).map(rel)).toEqual([]);
  });

  it('calls no fetch of its own', () => {
    expect(PUSH_FILES.filter((f) => /\bfetch\s*\(/.test(code(f))).map(rel)).toEqual([]);
  });
});
