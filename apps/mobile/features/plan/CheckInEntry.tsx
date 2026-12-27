// The entry point for the manual check-in on one of my planned sessions of a locked week (cotraining-D8). It
// renders nothing in this slice: `wp5-manual-checkin-mobile` replaces this body with the check-in key, which
// addresses the session by id (`/v1/sessions/{session_id}`, docs/DECISIONS.md W6 decision 5). SessionRow already
// mounts it in the right place, so that slice changes this file only. No API module is imported here.
import type { ReactElement } from 'react';

export function CheckInEntry(_props: { sessionId: string }): ReactElement | null {
  return null;
}
