// Flat config from eslint-config-next (core-web-vitals and typescript), run as plain ESLint with zero
// warnings by scripts/check.mjs. Build output and generated files are not linted.
import { defineConfig, globalIgnores } from 'eslint/config';
import nextVitals from 'eslint-config-next/core-web-vitals';
import nextTs from 'eslint-config-next/typescript';

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores(['out/**', '.next/**', 'next-env.d.ts']),
]);
