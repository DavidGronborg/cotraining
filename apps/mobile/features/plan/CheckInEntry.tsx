// The manual check-in's mount on one of my sessions of a locked week (cotraining-D8). SessionRow mounts it on my
// own rows only, never on my partner's row or a planning week; the panel itself (features/checkin/CheckInPanel)
// holds Start, running and End, and decides from the session's status and the clock what it shows
// (docs/DECISIONS.md W7 check-in-mobile decision 1). It addresses the session by id (`/v1/sessions/{session_id}`).
import type { ReactElement } from 'react';

import { CheckInPanel, type CheckInPanelProps } from '../checkin/CheckInPanel';

export function CheckInEntry(props: CheckInPanelProps): ReactElement | null {
  return <CheckInPanel {...props} />;
}
