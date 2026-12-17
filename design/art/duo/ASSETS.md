# The Duo: asset manifest

Take "duo" for cotraining-D3. Style bible and probe decision: `ART-DIRECTION.md`.
All generations are in OpenArt Personal Project (`qFHYsxpUQplYqpVgE28K`), Uncategorized. Every kept file was viewed
before it was kept. Every production PNG is RGBA with a real transparent background (PNG colour type 6, checked) and a
cream die-cut edge, so it sits on Retail Quiet's light and dark grounds without a second set.

Locked reference for every production image: `duo-cast-sheet.png` (creation `IR2Tgsc22HMmXu9vK8SF`).
Production model: Seedream 5.5 (`byte-plus-seedream-5-5`), image2image, transparent, 1K, 13 credits each.

## Probes

| File | Purpose | Creation id | Model | Credits | Running total |
|---|---|---|---|---|---|
| `probes/p1-recraft-vector.svg` (+ `p1-recraft-vector-preview.png`, rendered locally) | Style probe, rejected | `nOURkFlQJ08QwVxOUJnF` | Recraft V4.1, vector, fast | 45 | 45 |
| `probes/p2-seedream55.png` = `duo-cast-sheet.png` | Style probe, **chosen**; the locked reference | `IR2Tgsc22HMmXu9vK8SF` | Seedream 5.5, text2image, transparent | 9 | 54 |
| `probes/p3-gpt25sunburst.png` | Style probe, runner-up | `dYZ7fB5AfJ27IWETaVrf` | GPT Image 2.5 Sunburst, medium, 1k | 10 | 64 |

## Production assets

| File | Size | Pact state / purpose | Screen | Creation id | Credits | Running total |
|---|---|---|---|---|---|---|
| `duo-cast-sheet.png` | 1024x1024 | Cast reference, both neutral; also usable on Welcome | Reference, Welcome | `IR2Tgsc22HMmXu9vK8SF` | (probe) | 64 |
| `duo-highfive.png` | 1152x864 | Both hit the week: mid-air high-five, spark at the hands | Week recap, Today (perfect week) | `iDN7XvcgjTCXInOnNeB3` | 13 | 77 |
| `duo-rescue.png` | 1152x864 | Mette rescues: towel cape, fist up, pulls grateful Jonas up | Rescue offer / rescued, when Mette is the rescuer | `5XUxH3drppXmY2nputUx` | 13 | 90 |
| `jonas-sheepish.png` | 864x1152 | Jonas missed: rubs neck, lopsided hopeful grin, small wave | Missed (Jonas's own miss) | `kuId0g2oIbGChpR6vxl5` | 13 | 103 |
| `mette-waiting.png` | 864x1152 | Partner owes proof: arms crossed, ankles crossed, eyebrow up, teasing half-smile | Today, Mette waiting on Jonas | `5f0vSLdchAnpLGvP86is` | 13 | 116 |
| `mette-verify.png` | 864x1152 | Verifying: slams a wooden stamp, thumbs-up, wink | Verify / verify-approved (Mette verifies) | `AbxZR5XlAizkpwdU8fTn` | 13 | 129 |
| `jonas-onmyway.png` | 864x1152 | On my way: jogging with gym bag, motion ticks at heels | Today "On my way", Capture | `gXWn7Z6kp6McZqkB2jlt` | 13 | 142 |
| `mette-cheer.png` | 864x1152 | Nudge: hands cupped, shouting, knee up, yellow sound ticks | Nudge sheet (Mette nudges) | `amW1vnwSp8R6Q7ndkTC1` | 13 | 155 |
| `duo-milestone.png` | 1152x864 | Streak milestone: both jump holding a band-yellow ribbon, confetti | Streak milestone, badge unlock | `iCa5jfHCo6NFyDMqtYuk` | 13 | 168 |
| `empty-no-pact.png` | 1152x864 | Empty state, no pact: Mette holds out a spare band to a dashed empty silhouette | Invite / welcome with no pact | `AH7s6VINa31fxFCvteLV` | 13 | 181 |
| `empty-plan-week.png` | 1152x864 | Empty state, plan the week: both kneel over a blank paper week grid | Plan week before anything is placed | `7n1lL2550zyWSuUlZ0nn` | 13 | 194 |
| ~~`jonas-verify.png`~~ (superseded in the fix round, see below) | 864x1152 | Verifying: holds a stamp, earnest thumbs-up | Verify (Jonas verifies) | `cLmcAxLBh98vktrPytvB` | 13 | 207 |
| `mette-sheepish.png` | 864x1152 | Mette missed: scratches head, apologetic grin, "next time" finger | Missed, from Jonas's view (the round-2 demo state) | `jKSNRdJLWMyq3Z7bUUOa` | 13 | 220 |
| `jonas-waiting.png` | 864x1152 | Partner owes proof: hand on hip, checks his band like a watch, wry pout | Today, Jonas waiting on Mette (the demo's main state) | `YMXR3V8Dm9BauPOyMdCS` | 13 | 233 |
| `mette-workout.png` | 864x1152 | Mid-workout: kettlebell swing, puffed cheeks, sweat drops | Today "in session", proof pending | `1VrBmdkkLIkQC1FoLO2n` | 13 | 246 |
| `duo-rescue-jonas.png` | 1152x864 | Jonas rescues: towel cape, fist up, pulls laughing Mette up | Rescue offer / rescued, when Jonas (the demo user) rescues | `jzRCvFsHadku9F3Gjmqp` | 13 | 259 |
| `jonas-cheer.png` | 864x1152 | Nudge: fist pump, hand cupped, shouting | Nudge sheet (Jonas nudges) | `aQWFJd75PuV2GgTU5LZS` | 13 | 272 |
| `duo-pact-signed.png` | 1152x864 | Pact signed: handshake, the two yellow bands touch with a glint | Pact terms, pact-signed | `VCBWYB9FwlWnYpOakupn` | 13 | 285 |

**Total: 298 of 300 credits** (64 probes + 234 production). Round 1: 17 production images at 221. Fix round: one
regeneration of `jonas-verify.png` at 13 (the superseded round-1 creation `cLmcAxLBh98vktrPytvB` stays in OpenArt,
not on disk). 2 credits left, below any generation's price, so generation stopped. The balance never fell below the
518 floor (lowest check: 619, after the fix round).

## Fix round (2026-12-15)

The critic rated the set "usable, not Duolingo-grade" (see ART-DIRECTION.md, "Critique and fixes"). With a 15-credit
cap, one image fitted, so it went where the critic said: the demo user's Verify screen.

| File | Change | Creation id | Credits | Running total |
|---|---|---|---|---|
| `jonas-verify.png` | Regenerated: Seedream 5.5 image2image from `duo-cast-sheet.png`, transparent, 1K, 3:4. Checked before it was kept: one band, blank card with no lettering, asymmetric three-quarter stance, RGBA (colour type 6), cream die-cut edge | `lYbBE6GPkG4TL47Id0Gc` (history `yr1bUEy2FWntd83qsGMB`) | 13 | 298 |
| `pact-band.svg` | New, hand-drawn SVG, 0 credits: the pact band as a standalone mark (streak counter, tab icon, badges). Fills are CSS tokens (`--pact-band`, `--pact-band-shadow`, `--ink`, `--ground-shadow`) with OKLCH fallbacks, so the theme swaps it for dark mode. Rendered and checked on light and dark grounds | (none, not generated) | 0 | 298 |

Still open (unfunded; each is one 13-credit Seedream call unless noted):
`duo-pact-signed` (forearm clasp, both bands touching, no flare), `empty-no-pact` (Mette alone with a floppy fabric
band; the empty slot drawn in CSS), `duo-highfive` (two different jumps, one band each), `jonas-cheer`,
`jonas-sheepish` (one gesture), 2 x 5 head-and-shoulders busts for 32-64px, a forfeit/failed-week scene, a disputed-proof
scene, five milestone badges built around `pact-band.svg`, and a week-recap share card.

## Coverage of the brief's pose set

| Asked for | Delivered |
|---|---|
| Proud and high-fiving (both hit the week) | `duo-highfive` |
| Waiting and tapping a foot (partner owes proof) | `jonas-waiting` (foot-tap and band-check), `mette-waiting` (crossed-ankle lean, not a literal tap) |
| Cheering the other on (nudge) | `mette-cheer`, `jonas-cheer` |
| Mid-workout (on my way) | `jonas-onmyway`, `mette-workout` |
| Sheepish but hopeful miss | `jonas-sheepish`, `mette-sheepish` |
| Rescuer heroic, rescued grateful | `duo-rescue` (Mette rescues), `duo-rescue-jonas` (Jonas rescues) |
| Verifying (stamp or thumbs-up) | `mette-verify`, `jonas-verify` |
| Both celebrating a streak milestone | `duo-milestone` |
| Empty states: no pact, plan the week | `empty-no-pact`, `empty-plan-week` |
| Extra | `duo-pact-signed` for the Pact terms screen |

Every state exists from both sides for the single-figure poses, so the demo user can be either Jonas or Mette.

## Notes for the prototype

- **Animation.** Raster, not SVG: animate whole figures with CSS (a 2-4deg rotate around the feet for waiting, a
  squash-and-hop for high-five and milestone, a bob for on-my-way). Respect `prefers-reduced-motion` with a static frame.
- **Light ground.** The dashed silhouette in `empty-no-pact.png` is cream and almost disappears on the light ground.
  On light, either set the image on a `--surface-sunken` panel or draw the dashed outline in CSS/SVG over a cropped
  Mette.
- **Band drift (corrected note).** Mette wears a band on BOTH wrists in `duo-highfive.png` and `empty-no-pact.png`
  (plus the spare, drawn as a rigid bangle), not in `duo-rescue.png` as round 1 said. In `duo-pact-signed.png` the
  bands do not touch at the handshake. Band size shifts from a thin strip to a thick cuff. In the UI, use
  `pact-band.svg` wherever the band has to read as the brand; do not crop it out of the raster art.
- **Ground and depth, in CSS (free).** No round-1 file has the ground ellipse the style bible asked for. Under every
  figure, draw a `radial-gradient` ellipse in `--ground-shadow` at about 70% of the figure's width, offset 0 4px. On
  dark ground, add `filter: drop-shadow(0 0 1.5px oklch(96% 0.02 85))` to the near-black clothes and props.
  `jonas-verify.png` carries its own shadow; do not double it.
- **Small sizes.** At 5.5 heads tall the faces vanish below about 120px. For avatars and partner chips (32-64px), crop
  the head and shoulders with `object-position` until busts exist.
- **Sizing.** Single figures are 3:4 portraits, scenes 4:3; at 390px width a figure works at 120-160px tall beside the
  proof card, and a scene at full card width.
- **No real people or personal data** went into any prompt; Jonas and Mette are the fictional demo partners.
