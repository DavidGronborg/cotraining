// AC-4.11 "never covered by a modal": a native modal or a modal stack presentation is drawn above the
// root tree, where the root layout's camera-live pill cannot reach. So only LiveAwareModal (which renders
// the pill inside) may import react-native's Modal, and no screen options may present as a modal.
// Caught: a named import or re-export, a namespace or default import used as `X.Modal`, and a require in
// a file that names Modal, in ts, tsx, js and jsx files. Not caught, and left to review and the AC-4.11
// device test: a presentation set through a variable, and a third-party sheet or modal library.
import { readdirSync, readFileSync, statSync } from 'fs';
import { join, relative, sep } from 'path';

const ROOT = join(__dirname, '..');
const SCANNED = ['app', 'features', 'components'];
const WRAPPER = ['components', 'LiveAwareModal.tsx'].join('/');

const RN = String.raw`['"]react-native['"]`;
/** `import { Modal } from 'react-native'`, also beside other names or a default import. */
const MODAL_IMPORT = new RegExp(String.raw`import\s*(?:type\s*)?(?:\w+\s*,\s*)?\{[^}]*\bModal\b[^}]*\}\s*from\s*` + RN);
/** `export { Modal } from 'react-native'`: a re-export would hand the bare Modal to any file. */
const MODAL_REEXPORT = new RegExp(String.raw`export\s*(?:type\s*)?\{[^}]*\bModal\b[^}]*\}\s*from\s*` + RN);
/** `import * as RN from 'react-native'` or `import RN from 'react-native'`: the name is then checked for Modal. */
const WHOLE_IMPORT = new RegExp(String.raw`import\s+(?:\*\s*as\s+)?(\w+)\s*(?:,\s*\{[^}]*\})?\s*from\s*` + RN, 'g');
/** `require('react-native')`: flagged in a file that also names Modal, destructured or as a member. */
const RN_REQUIRE = new RegExp(String.raw`require\s*\(\s*` + RN + String.raw`\s*\)`);
const MODAL_PRESENTATION =
  /presentation\s*:\s*['"](?:modal|formSheet|transparentModal|containedModal|fullScreenModal)['"]/;
/** The source files the guard scans: TypeScript and JavaScript, with or without JSX. */
const SOURCE = /\.[jt]sx?$/;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    return statSync(full).isDirectory() ? files(full) : [full];
  });
}

/** The reasons a source file breaks the rule, empty when it keeps it. */
function violations(path: string, source: string): string[] {
  const text = source.replace(/\r\n/g, '\n');
  const out: string[] = [];
  if (path !== WRAPPER) {
    if (MODAL_IMPORT.test(text)) out.push(`${path}: imports Modal from react-native`);
    if (MODAL_REEXPORT.test(text)) out.push(`${path}: re-exports Modal from react-native`);
    for (const [, name] of text.matchAll(WHOLE_IMPORT)) {
      const member = new RegExp(String.raw`\b${name}\s*(?:\.\s*Modal\b|\[\s*['"]Modal['"]\s*\])`);
      if (member.test(text)) out.push(`${path}: reaches Modal through ${name}`);
    }
    if (RN_REQUIRE.test(text) && /\bModal\b/.test(text)) out.push(`${path}: requires react-native and names Modal`);
  }
  if (MODAL_PRESENTATION.test(text)) out.push(`${path}: uses a modal presentation`);
  return out;
}

describe('the modal guard (AC-4.11)', () => {
  it('flags a bare Modal import and a modal presentation (self-check)', () => {
    expect(violations('features/x/Sheet.tsx', "import { Modal } from 'react-native';\r\n")).toHaveLength(1);
    expect(violations('features/x/Sheet.tsx', "import {\n  View,\n  Modal,\n} from 'react-native';")).toHaveLength(1);
    expect(violations('app/x/_layout.tsx', "<Stack.Screen options={{ presentation: 'formSheet' }} />")).toHaveLength(1);
    expect(violations('app/x/_layout.tsx', 'options={{ presentation: "modal" }}')).toHaveLength(1);
    expect(violations(WRAPPER, "import { Modal, type ModalProps } from 'react-native';")).toHaveLength(0);
    expect(violations('features/x/Card.tsx', "import { ModalLike } from './x';\nimport { View } from 'react-native';")).toHaveLength(0);
  });

  it('flags the bypass forms: namespace, default, require and re-export (self-check)', () => {
    const bad = [
      "import * as RN from 'react-native';\nconst M = RN.Modal;",
      "import * as RN from 'react-native';\n<RN.Modal visible />",
      "import ReactNative, { View } from 'react-native';\nReactNative['Modal'];",
      "import Default, { Modal } from 'react-native';",
      "const { Modal } = require('react-native');",
      "const M = require('react-native').Modal;",
      "export { Modal } from 'react-native';",
    ];
    for (const source of bad) expect(violations('features/x/Sheet.js', source).length).toBeGreaterThan(0);
    expect(violations('features/x/Card.jsx', "import * as RN from 'react-native';\n<RN.View />")).toHaveLength(0);
    expect(violations('features/x/Card.js', "const { View } = require('react-native');")).toHaveLength(0);
    expect(violations('features/x/Card.tsx', "import type { ViewProps } from 'react-native';\nLiveAwareModal;")).toHaveLength(0);
  });

  it('scans js and jsx files as well as ts and tsx', () => {
    for (const name of ['a.ts', 'a.tsx', 'a.js', 'a.jsx']) expect(SOURCE.test(name)).toBe(true);
    expect(SOURCE.test('a.json')).toBe(false);
  });

  it('finds no bare Modal and no modal presentation in app/, features/ or components/', () => {
    const found = SCANNED.flatMap((dir) =>
      files(join(ROOT, dir))
        .filter((f) => SOURCE.test(f) && !/\.test\./.test(f))
        .flatMap((f) => violations(relative(ROOT, f).split(sep).join('/'), readFileSync(f, 'utf8'))),
    );
    expect(found).toEqual([]);
  });

  it('scans the wrapper itself, so the scan is not empty', () => {
    const scanned = SCANNED.flatMap((dir) => files(join(ROOT, dir))).map((f) => relative(ROOT, f).split(sep).join('/'));
    expect(scanned).toContain(WRAPPER);
    expect(scanned).toContain('app/_layout.tsx');
  });
});
