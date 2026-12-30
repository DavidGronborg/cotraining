// The port that opens a ready export's file (screen 22's data section; W11, wp9-retract-and-retention-mobile). The file
// route needs a bearer and answers a zip (services/api/cotraining/http/me.py:273-302), so neither `Linking` nor a
// browser can open it, and a credential never goes in a URL. The adapter (fetch through `getExportFile` in
// lib/api/account.ts under the session's `authed`, write the file with expo-file-system, share it with expo-sharing) is a
// follow-up: it needs David's dependency decision and a new development build (docs/DECISIONS.md W11 decisions, item 3).
// No provider is mounted in this slice, so `useExportFileOpener()` answers null and the panel says the file can't be
// opened in the app yet; tests inject a fake through `ExportFileContext.Provider`.
import { createContext, useContext } from 'react';

/** Open (save or share) the file of one ready export. */
export type ExportFileOpener = (exportId: string) => Promise<void>;

export const ExportFileContext = createContext<ExportFileOpener | null>(null);

export function useExportFileOpener(): ExportFileOpener | null {
  return useContext(ExportFileContext);
}
