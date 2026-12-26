// The app's one TanStack Query client. The root layout provides it and clears it on sign-out, so a second
// account on the device sees nothing of the first (docs/DECISIONS.md W5 decision 13). It lives in its own
// module, not in app/_layout.tsx, so the route tests can seed and clear the same instance.
import { QueryClient } from '@tanstack/react-query';

export const queryClient = new QueryClient();
