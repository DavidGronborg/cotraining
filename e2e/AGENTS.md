# Agent instructions: e2e

## Overview

End-to-end device flows for the mobile app. **Empty by design until WP10**, which adds Maestro flows run on emulators and devices (TECH-SPEC section 1, ARCHITECTURE 10).

## Stack

| Concern | Choice |
| --- | --- |
| Runner | Maestro (YAML flows) |
| Targets | iOS and Android development builds |

## Boundaries

- Flows run against a local or test environment with synthetic users only; never against a real person's account.
- No flow captures a real snap of a person: camera flows use synthetic scenes.
- No credentials in a flow file.

## Commands

None yet: WP10 adds the Maestro commands here.

## Conventions

- One flow per user journey, named after the screen's primary action.
