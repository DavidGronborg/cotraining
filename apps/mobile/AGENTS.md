# Agent instructions: apps/mobile

## Overview

The CoTraining Expo app (iOS and Android). **Empty by design until W1** (`wp0-mobile-shell`), which adds the Expo development build, expo-router, TanStack Query, Zustand, i18next (da, en) and the generated client calling `/health`. Per ARCHITECTURE 2.1 and 10 it will hold `app/` (screens), `features/*`, `lib/api/` (the generated client from `packages/contracts`), `lib/push/`, `lib/i18n/` and `modules/dual-capture/` (own Expo module, ADR-04).

## Stack

| Concern | Choice |
| --- | --- |
| Runtime | Expo SDK (current at W1), React Native, TypeScript |
| Navigation and data | expo-router, TanStack Query, Zustand |
| Camera | own Expo module `modules/dual-capture` (ADR-04), from WP4 only |
| Tests | Jest + React Native Testing Library; device flows in `e2e/` |

## Boundaries

- `modules/dual-capture/` is imported only from `features/capture/` (ADR-04, T17); a code-level check will enforce it.
- No camera, upload, push or realtime code before conditions C1 to C4 close (D6). No gallery or media-library picker (AC-4.14).
- Development and release builds only, never Expo Go (AC-0.4).
- Synthetic data only; no secrets in the app bundle or its config.

## Commands

None yet: the package has no code until W1, which adds its test and build commands here and to `scripts/check.mjs`.

## Conventions

- API types come from `@cotraining/contracts`; never hand-write a request or response type.
- Every screen string is in both catalogues (da, en).
