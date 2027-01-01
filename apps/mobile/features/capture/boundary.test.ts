// The DualCapture import boundary (ADR-0004 T17; W16b, slice wp4-dual-capture-module). Reads every source file of
// apps/mobile as text (`\r\n` folded, comments dropped, tests included) and fails when a file outside features/capture/
// and modules/dual-capture/ reaches the module: a static or re-exporting import, a dynamic import, a require or a
// jest.mock of a specifier ending in modules/dual-capture (with or without a subpath, so a path alias is caught too),
// or the native name passed to requireNativeModule, requireOptionalNativeModule or NativeModulesProxy. Inside the
// module only src/native.ts may call require*NativeModule. A self-check runs the matcher over good and bad snippets.
import { readdirSync, readFileSync, statSync } from 'fs';
import { join, relative, sep } from 'path';

const APP = join(__dirname, '..', '..');
const SKIP = new Set(['node_modules', 'dist', '.expo', 'ios', 'android']);

function strip(text: string): string {
  return text
    .replace(/\r\n/g, '\n')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

function sources(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      if (!SKIP.has(name)) sources(path, out);
    } else if (/\.(tsx?|jsx?)$/.test(name)) {
      out.push(path);
    }
  }
  return out;
}

const rel = (path: string) => relative(APP, path).split(sep).join('/');

// A quoted specifier that ends in modules/dual-capture, optionally followed by a subpath.
const SPEC = String.raw`['"\x60][^'"\x60]*modules/dual-capture(?:/[^'"\x60]*)?['"\x60]`;
const IMPORT_FORMS = [
  new RegExp(String.raw`\bfrom\s*${SPEC}`),
  new RegExp(String.raw`\bimport\s*${SPEC}`),
  new RegExp(String.raw`\bimport\s*\(\s*${SPEC}`),
  new RegExp(String.raw`\brequire\s*\(\s*${SPEC}`),
  new RegExp(String.raw`\bjest\s*\.\s*(?:mock|doMock|requireActual|unmock)\s*\(\s*${SPEC}`),
];
const NATIVE_NAME = /\b(?:requireNativeModule|requireOptionalNativeModule)\s*(?:<[^>]*>)?\s*\(\s*['"`]DualCapture['"`]|\bNativeModulesProxy\s*(?:\.\s*DualCapture\b|\[\s*['"`]DualCapture['"`])/;
const ANY_NATIVE_CALL = /\brequire(?:Optional)?NativeModule\b/;

/** Whether this source text reaches the DualCapture module from outside its boundary. */
function reachesModule(text: string): boolean {
  const c = strip(text);
  return IMPORT_FORMS.some((re) => re.test(c)) || NATIVE_NAME.test(c);
}

const INSIDE = (path: string) => path.startsWith('features/capture/') || path.startsWith('modules/dual-capture/');
const FILES = sources(APP).map((path) => ({ path: rel(path), text: readFileSync(path, 'utf8') }));

describe('DualCapture import boundary (T17)', () => {
  it('reads the app and the module sources', () => {
    const paths = FILES.map((f) => f.path);
    expect(paths).toEqual(
      expect.arrayContaining([
        'app/_layout.tsx',
        'features/capture/dual-capture.ts',
        'modules/dual-capture/src/native.ts',
        'modules/dual-capture/index.ts',
      ]),
    );
  });

  it('nothing outside features/capture/ and modules/dual-capture/ reaches the module', () => {
    const offenders = FILES.filter((f) => !INSIDE(f.path) && reachesModule(f.text)).map((f) => f.path);
    expect(offenders).toEqual([]);
  });

  it('inside the module only src/native.ts calls require*NativeModule', () => {
    const calling = FILES.filter((f) => f.path.startsWith('modules/dual-capture/') && ANY_NATIVE_CALL.test(strip(f.text)));
    expect(calling.map((f) => f.path)).toEqual(['modules/dual-capture/src/native.ts']);
  });

  it('features/capture does reach the module (the guard reads the real door)', () => {
    const door = FILES.find((f) => f.path === 'features/capture/dual-capture.ts');
    expect(door && reachesModule(door.text)).toBe(true);
  });
});

describe('the boundary matcher (self-check)', () => {
  it.each([
    "import { x } from '../../modules/dual-capture';",
    "import type { CapturePair } from '../../modules/dual-capture/src/types';",
    "const m = await import('../../modules/dual-capture/src/native');",
    "const m = require('../modules/dual-capture');",
    "jest.mock('../../modules/dual-capture');",
    "jest.mock('@/modules/dual-capture', () => ({}));",
    "export * from '../modules/dual-capture';",
    "import '../../modules/dual-capture';",
    "requireOptionalNativeModule('DualCapture');",
    'requireNativeModule<Foo>("DualCapture");',
    'NativeModulesProxy.DualCapture.capture();',
  ])('flags %s', (snippet) => {
    expect(reachesModule(snippet)).toBe(true);
  });

  it.each([
    "import { dualCapture } from '../capture';",
    "import { dualCapture } from '@/features/capture';",
    '// modules/dual-capture is imported only from features/capture',
    '/* import { x } from "../../modules/dual-capture"; */',
    "const note = 'see the dual capture module docs';",
    "requireOptionalNativeModule('ExpoSecureStore');",
  ])('passes %s', (snippet) => {
    expect(reachesModule(snippet)).toBe(false);
  });
});
