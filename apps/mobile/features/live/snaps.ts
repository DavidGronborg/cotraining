// The snap seam of screen 15 (W16b, wp4-mobile-live-client; docs/DECISIONS.md W16b decision 7), pure. The partner's
// snaps as they arrive (UX-SPEC 6 row 15: populated as prints with reactions, stale "Last snap 12 min ago", and the
// unavailable placeholder "This snap couldn't be loaded") need the media pipeline (wp4-media-pipeline), which lands
// in parallel: until then there are no items, so screen 15 shows the session's state only. The slice that brings
// snap reads fills `PartnerSnapItem` from its contract type and `partnerSnaps` from its query, and draws them in
// `PartnerSnaps.tsx`; nothing here loads or shows an image (features/live/source-guard.test.ts).

/** One snap of the partner's live session. Only an id until the media read exists; no URL, no image. */
export type PartnerSnapItem = { id: string };

/** The snaps of a live session to show: none before the media pipeline. */
export function partnerSnaps(_sessionId: string): readonly PartnerSnapItem[] {
  return [];
}
