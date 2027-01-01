// Screen 15's snap area: the named seam for the partner's snaps (features/live/snaps.ts). Before the media pipeline
// there are no items and it draws nothing: no placeholder, no image, no URL. The media slice draws the items here
// (UX-SPEC 6 row 15: prints with reactions, stale, unavailable).
import type { PartnerSnapItem } from './snaps';

export function PartnerSnaps(props: { items: readonly PartnerSnapItem[] }): null {
  void props.items;
  return null;
}
