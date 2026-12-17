<!-- markdownlint-disable-file -->
# Take "The Token": asset manifest

All files are 1024 x 1024 RGBA PNGs with a native transparent background, made with Seedream 5.5 (`byte-plus-seedream-5-5`) at 1K, 1:1, in OpenArt's Personal Project (Uncategorized). The OpenArt id is the creation's historyId; the resource id is the image inside it. Prices were quoted by `openart_model_cost` before every call: text2image costs 9 credits and image2image costs 13.

**Total spent: 300 of 300 credits** (23 generations: 235 in round 1, 65 in the fix round). The cap is reached; nothing is left for this take.

## Probes and the locked reference

| File | Look | OpenArt id (history / resource) | Mode | Credits | Running total |
| --- | --- | --- | --- | --- | --- |
| `probes/probe-a-softceramic.png` | soft matte-satin ceramic, three-quarter view | k3CCH4soN4ZWKFXuw9Pc / bujlyXEbiYBo0Jn9NpSS | text2image | 9 | 9 |
| `probes/probe-b-clay.png` | velvety clay toy, flatter | ZyNTWBDQJG2KHKTUbAkq / MGmKxd3SevXXXdCwExbQ | text2image | 9 | 18 |
| `probes/probe-c-stoneware.png` | photoreal glossy stoneware, brass rim | owNHnxFjyUL2qU4fT274 / EhCPkvtCZf8NZ0UgFhCd | text2image | 9 | 27 |

**Pick: probe A, locked as the reference (`resource:bujlyXEbiYBo0Jn9NpSS`) for every later image2image call.** Why:

- It has real depth. The three-quarter camera shows the token's thickness, the rim light separates it from the ground, and the contact shadow comes with it. This is the soft-3D tactility that round 2 lacked.
- The material is right for the story. Matte-satin ceramic can crack and be mended with gold, so the kintsugi rescue reads as craft, not as a game effect. It sits between B's toy and C's museum piece: warm enough to love, premium enough for Retail Quiet.
- B was the most juicy, but it reads as a generic 3D icon set and is the closest to Duolingo-style toy rendering. C was the most distinctive, but it is shot nearly head-on (no depth), its gloss fights the calm chrome, and it fills the frame edge to edge, so it gives a UI nothing to crop.
- A risk to watch: the S-curve can read as yin-yang. The asymmetric bean-shaped halves, the brass seam and the pact mark on one half pull it away, and the states (dim, crack, gold, band) make it plainly an object that changes, not a symbol.

## Kept assets

| File | Purpose and screen | OpenArt id (history / resource) | Mode | Credits | Running total |
| --- | --- | --- | --- | --- | --- |
| `token-owes.png` | Partner owes. *Replaced in the fix round*, see below. Today when the partner owes a session; push hero | ~~2TE0nbFSedeni52SOhDl / odbZYlz7FUDZcmKQIVib~~ (now `rejected/token-owes-r1.png`) | image2image | 13 | 40 |
| `token-mended.png` | Rescue. *Replaced in the fix round*, see below. Rescue success; "first rescue" badge | ~~sl3n2uZYKQ4WNdTWkb1o / wF8S6jCWVrG8Th9rAr9F~~ (now `rejected/token-mended-r1.png`) | image2image | 13 | 53 |
| `token-locked.png` | Plan lock. A brushed brass band and clasp. Plan week after Sunday 20:00; lock confirmation | UvAV1GdgIVcBbCxzlfDl / keJq5y3yaTlUKqjkRZcI | image2image | 13 | 66 |
| `token-apart.png` | Two halves apart, facing each other. Invite and pact terms: "your half is waiting"; no-pact empty state | i098lgvWi9LqCpjcBeCh / iUCsnUcAE4seYYJ34vPi | image2image | 13 | 79 |
| `token-alive.png` | Streak alive. *Replaced in the fix round*, see below. Today header when both are on track; pact profile hero | ~~EmBFrIMmYLHhQaGnAQoz / OVg6GFx5QSMd9ZDgGR8p~~ (now `rejected/token-alive-r1.png`) | image2image | 13 | 92 |
| `token-missed.png` | Missed. A gap at the seam and a clear crack through Mette's half, no glow. Missed screen; failed-week recap | qFEeDeVFq2T97yhneBhC / WLLyCwYfauRoWTPWXddz | image2image | 13 | 105 |
| `prop-shoes.png` | A pair of shoes. *Replaced in the fix round*, see below. Empty timeline; "On my way" status | ~~eVQyufDyUJE8xhqkPdxb / QKu20cCUasBjddNXsKa6~~ (now `rejected/prop-shoes-r1.png`) | image2image | 13 | 118 |
| `prop-kettlebell.png` | Cobalt kettlebell, brass handle, pact mark. Empty plan slot; lift session tag | O5ipvDdvb2tHHfKBz0FK / 3sZYLMnFtOsmhBMxbk3k | image2image | 13 | 131 |
| `prop-stopwatch.png` | Saffron stopwatch, brass bezel, cobalt hand. Rescue 24 h countdown; verify-waiting. *Alpha cleaned in the fix round* (baked shadow and fringe removed; original in `rejected/prop-stopwatch-r1.png`) | ymZHsZPsZEluE8ajQGmc / wloSpTZGsBcv7HZwrY6F | image2image | 13 | 144 |
| `prop-stamp.png` | Stamp with the pact mark on its face. Verify-approved moment; pact signed. *Alpha cleaned in the fix round* (original in `rejected/prop-stamp-r1.png`) | teeGHERa2A8thTIMeI5i / j5h5CgBPfWlj1G91lNhp | image2image | 13 | 157 |
| `prop-coffee.png` | Saffron cup, cobalt saucer, steam. Forfeit ledger and the recap's forfeit block ("Taberen køber kaffe") | PFbMr7y3PwETGQVxMQUO / bTyWOxV3OvNAOQNirtkQ | image2image | 13 | 170 |
| `token-levelup.png` | Level up. A notched brass bezel, glow and four crisp sparkles. Level-up sheet; perfect-week recap | 35f5h2po3ldDJXzrQuDU / ONDzjMSKur9csvg1NCYl | image2image | 13 | 183 |

## Rejected (paid, kept in `rejected/` for the record)

| File | Why rejected | OpenArt id (history / resource) | Credits | Running total |
| --- | --- | --- | --- | --- |
| `rejected/token-alive-v1.png` | The pact mark became raised brass bars across the seam that read as a "not equal" sign, and it broke consistency with the other states | xxmJofnpfAbXDbygeg3D / HYDGf2PLy5OX8SvL3Vg3 | 13 | 196 |
| `rejected/token-missed-v1.png` | The crack was a hairline, unreadable at icon size, and there was no gap at the seam | 4nZLwAOUsHVi64WMittB / xvUoj5LLhRakmFI5haFZ | 13 | 209 |
| `rejected/token-levelup-v1.png` | Good bezel, but the light-burst halo has ragged, blotchy alpha edges that would show on both grounds | SS3KyPs5NvrLGJmTJbmA / L0gN8v73MmjMFQvTuqlS | 13 | 222 |
| `rejected/token-signed-v1.png` | Meant as the "halves click together" moment, but it is nearly the same as `token-alive.png`. Build that moment with motion instead (apart, then alive, with a seam flash) | NgjFIVLH06RMOBIGLDia / ioGSmB1TglSAcaN3GIZr | 13 | 235 |

The running total above counts generations in the order they were paid for (probes 27, first state batch 91, second batch 91, last pair 26 = 235). The kept-assets table lists the kept files first for reading. Its subtotals are cumulative within the take and add up to the same 235.

## Fix round (2026-12-15, after the critic's "usable" verdict)

Cap for this round: 65 credits. Same model, mode and price (Seedream 5.5 image2image, 1K, 1:1, transparent; `openart_model_cost` quoted 13 before each call; balance checked before each call, lowest seen 573). Generated into the Personal Project, Uncategorized.

| File | What changed and why | OpenArt id (history / resource) | Reference | Credits | Round total | Take total |
| --- | --- | --- | --- | --- | --- | --- |
| `rejected/token-mended-v2.png` | Gold now fills the *same* single crack on Mette's saffron half that `token-missed` shows; the cobalt half is untouched. Rejected only because the dark gap at the seam stayed open, so the halves did not read as whole again | XBkbxyrvzWv2Bx4Je6is / wz1e6uZ13j9dMcB97Xui | token-missed (WLLyCwYfauRoWTPWXddz) | 13 | 13 | 248 |
| `token-alive.png` | Tilted further up and toward the viewer, rim showing, halves pressed together, light only inside the brass seam. No halo: the ragged warm fringe is gone | EEw4wdcK0pT9X8mfSSMm / 91QKGDdPQ8NkrFiJNqy3 | probe A (bujlyXEbiYBo0Jn9NpSS) | 13 | 26 | 261 |
| `token-owes.png` | Mette's half sits lower, with a visible step at the brass seam at the top; matte and unlit. Jonas's half is lit. Clean alpha | m1vtagSmk45liafvIzC8 / V534kYPDSaG4wvvJBMJN | probe A | 13 | 39 | 274 |
| `prop-shoes.png` | A mirrored left (cobalt) and right (saffron) pair turned toward each other, no ground shadow, and a test of the redesigned pact mark on each heel tab (two staggered diagonal strokes) | hi2KlFZ5MuqxmqibCeA4 / jVBTd0oIpF0e21P6JU8g | probe A | 13 | 52 | 287 |
| `token-mended.png` | The retry, from mended-v2: the seam gap is closed, the same gold line runs through the saffron half and the pact mark, a small glint sits on the gold, and the cobalt half has no crack. Clean alpha. **Kept** | 78KWi4uJNZX82xbluQh9 / L5YsD0fNdbj6lSf1cwAj | mended-v2 (wz1e6uZ13j9dMcB97Xui) | 13 | 65 | **300** |

Post-processing at 0 credits: on `prop-stopwatch.png` and `prop-stamp.png`, the baked pale cyan shadow and the warm bounce-light blob under the base were cut out of the alpha. The method kept the opaque core, dropped low-chroma pixels below y 700, applied a morphological opening to the lower silhouette, eroded the edge 2 px and feathered it 1.2 px. A pixel-wide nub of the old contact shadow remains under each base; it vanishes under the UI's own contact shadow. The round-1 files are in `rejected/*-r1.png`.

Proofs in this folder:

- `contact-grounds.png`: every kept file on the light ground `oklch(98.5% 0.0006 75)` and the dark ground `oklch(15% 0.012 75)`. No halo or smudge shows on either.
- `greyscale-small-sizes.png`: alive, owes, mended, missed and apart in greyscale at 64, 48 and 24 px on both grounds. Findings: **alive and owes** separate at 64 and 48 px, because the owing half is flat and lighter with no shading, but the step is too small to read. **Mended and missed** separate at 64 px only by the glint, and not at all at 24 px. **Apart** reads clearly at every size. **At 24 px every whole state reads as a yin-yang.** Small sizes must therefore carry state with a UI cue (a badge, ring or label), not with the art alone.

Still open after this round (no credits left):

- **Pact mark.** The tokens and props still carry the "=" mark. The shoes test the staggered-diagonal version, which reads as "//" or a tick at a glance. It is better than "=" but not yet decided.
- **Owes material.** The off half still reads as unglazed bisque rather than switched-off saffron. Keep it if "not fired yet" is the intended metaphor; otherwise fix it with a UI desaturation filter on `token-alive.png` and no new art.
- **Shoe gloss.** The shoes are still glossier than the tokens, with a soft sheen on the cobalt shoe. They are acceptable at prop size.
- **Remaining fringes.** `token-levelup.png`, `token-locked.png`, `prop-kettlebell.png` and `prop-coffee.png` were not reworked. Their alpha looks clean on the contact sheet.

## Notes for the build

- **Consistency.** Every token state comes from the same reference, so the camera, the bean-shaped halves, the brass seam and the pact mark on the saffron half match. Swap the states in place (cross-fade, as in Retail Quiet's variant-swap signature move) and the object appears to change state, not to be replaced.
- **Sizes.** The token fills about 75 to 80 percent of the frame. Crop the PNGs to a common square bounding box before export, and serve them at 1x, 2x and 3x from the 1024 px masters.
- **Grounds.** *Corrected in the fix round:* round 1 claimed the alpha was clean on all kept files; it was not (warm fringe on alive and mended, cyan-tinted baked shadows on stopwatch and stamp, a white-grey shadow on shoes). The fix round replaced or cleaned those five files; see "Fix round" below. The warm rim light separates the cobalt half from the dark ground `oklch(15% 0.012 75)`. On the light ground, add a soft UI contact shadow under the token, because the generated shadow is faint.
- **Motion the stills imply.** The signing moment (`token-apart` to `token-alive`, with a seam flash and a haptic), the rescue (`token-missed` to `token-mended`, the gold drawn along the cracks), and level-up (`token-alive` to `token-levelup`, the bezel rising). This is where the Duolingo-grade feeling gets finished, and none of it needs more generated art.
- **Colour is never the only signal.** Owes is dim plus lowered, missed is gap plus crack, mended is gold, locked is a band. Each state still reads in greyscale.
