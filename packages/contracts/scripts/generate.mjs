#!/usr/bin/env node
// Generate the contract in one command (AC-X6): the OpenAPI schema from the FastAPI app, then the
// TypeScript types from the schema.
//
//   npm run generate -w @cotraining/contracts            writes packages/contracts/{openapi.json,src/schema.d.ts}
//   node packages/contracts/scripts/generate.mjs --out <dir>   writes the same two files under <dir>
//
// Zero dependencies of its own. Spawns `uv` (an .exe on Windows) directly and openapi-typescript as
// `node <bin>`, never through a shell; every argument list is built from constants and paths.
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
export const PACKAGE_DIR = resolve(here, '..');
export const REPO_ROOT = resolve(PACKAGE_DIR, '..', '..');
const API_DIR = join(REPO_ROOT, 'services', 'api');

function openapiTypescriptBin() {
  const candidates = [
    join(PACKAGE_DIR, 'node_modules', 'openapi-typescript', 'bin', 'cli.js'),
    join(REPO_ROOT, 'node_modules', 'openapi-typescript', 'bin', 'cli.js'),
  ];
  const found = candidates.find((p) => existsSync(p));
  if (!found) throw new Error('openapi-typescript is not installed: run `npm ci` at the repository root');
  return found;
}

function run(cmd, args) {
  const r = spawnSync(cmd, args, { cwd: REPO_ROOT, stdio: ['ignore', 'inherit', 'inherit'] });
  if (r.error) throw r.error;
  if (r.status !== 0) throw new Error(`${cmd} ${args.join(' ')} exited ${r.status}`);
}

export function generate(outDir = PACKAGE_DIR) {
  const schemaPath = join(outDir, 'openapi.json');
  const typesPath = join(outDir, 'src', 'schema.d.ts');
  mkdirSync(join(outDir, 'src'), { recursive: true });
  run('uv', ['run', '--project', API_DIR, '--frozen', '--quiet', 'python', '-m', 'cotraining.http.openapi', '--out', schemaPath]);
  run(process.execPath, [openapiTypescriptBin(), schemaPath, '--output', typesPath]);
  return { schemaPath, typesPath };
}

function parseOut(argv) {
  const i = argv.indexOf('--out');
  if (i === -1) return PACKAGE_DIR;
  if (!argv[i + 1]) throw new Error('--out needs a directory');
  return resolve(argv[i + 1]);
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const { schemaPath, typesPath } = generate(parseOut(process.argv.slice(2)));
    console.log(`contracts: wrote ${schemaPath} and ${typesPath}`);
  } catch (err) {
    console.error(`contracts: generate failed: ${err.message}`);
    process.exit(1);
  }
}
