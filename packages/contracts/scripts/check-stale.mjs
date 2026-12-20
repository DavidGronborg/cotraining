#!/usr/bin/env node
// The stale-client check (AC-X6): regenerate into a temporary directory and byte-compare with the
// committed openapi.json and src/schema.d.ts (CRLF folded to LF on both sides), then type-check the
// package. Exits 1 when either file is stale or the types do not compile, 0 otherwise.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { generate, PACKAGE_DIR, REPO_ROOT } from './generate.mjs';

const FILES = ['openapi.json', 'src/schema.d.ts'];
const lf = (s) => s.replace(/\r\n/g, '\n');
const read = (p) => (existsSync(p) ? lf(readFileSync(p, 'utf8')) : null);

function tscBin() {
  const candidates = [
    join(PACKAGE_DIR, 'node_modules', 'typescript', 'bin', 'tsc'),
    join(REPO_ROOT, 'node_modules', 'typescript', 'bin', 'tsc'),
  ];
  const found = candidates.find((p) => existsSync(p));
  if (!found) throw new Error('typescript is not installed: run `npm ci` at the repository root');
  return found;
}

let code = 0;
const tmp = mkdtempSync(join(tmpdir(), `cotraining-contracts-${process.pid}-`));
try {
  generate(tmp);
  const stale = FILES.filter((f) => read(join(PACKAGE_DIR, f)) !== read(join(tmp, f)));
  for (const f of stale) console.error(`stale: packages/contracts/${f}`);
  if (stale.length) {
    console.error('contracts: run npm run generate -w @cotraining/contracts');
    code = 1;
  } else {
    const r = spawnSync(process.execPath, [tscBin(), '--noEmit', '-p', PACKAGE_DIR], { stdio: 'inherit' });
    if (r.error) throw r.error;
    if (r.status !== 0) {
      console.error('contracts: tsc --noEmit failed');
      code = 1;
    } else {
      console.log('contracts: committed client is current and type-checks');
    }
  }
} catch (err) {
  console.error(`contracts: check failed: ${err.message}`);
  code = 1;
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
process.exit(code);
