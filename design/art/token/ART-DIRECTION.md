<!-- markdownlint-disable-file -->
# Take "The Token": art direction

Take 1 of 3 on Retail Quiet (cotraining-D3). Object-led tactile depth: the pact becomes one physical, lovable object, and that object carries the feeling the round-2 Retail Quiet attempt lacked. The chrome stays retail-quiet; the token is the merchandise on the shelf.

## The pick: two halves of one pact token

Candidates were two interlocking halves, a shared medal, and a pair of linked wristbands. The subject decides it:

- **The pact has two signatures and one streak.** The subject's own world (CRITIQUE.md) is "two people as two hands or two inks, and the shared streak is where the two overlap, the thing neither owns alone". Two halves that only make a whole together say exactly that. A medal is one person's prize; wristbands are two separate objects worn apart.
- **Every hard state has a physical form.** Halves can lean in (alive), one can go dim (partner owes), the seam can crack (missed), the crack can be mended with a gold seam (rescue: kintsugi, the repair is visible and makes the object more valuable, which is the "rescue, not excuse" rule told without words), the rim can gain a ring (level up), and a brass band can clasp it shut (Sunday 20:00 plan lock).
- **It is ownable.** No fitness app uses a split ceramic token; the category default is a flame, a ring or a trophy.

**The object:** a thick, palm-sized round token, like a heavy board-game piece or a pebble-smooth coin, split down the middle by an S-curve seam (a soft wave, not a zigzag and not a heart). The left half is Jonas's colour, the right half Mette's. Where they meet, a thin brass inlay runs along the seam. On the front face, a shallow embossed mark: two short parallel strokes (the pact mark, "two lines that run together"). It is never a face. *Amended after the probe:* the locked reference put the mark on the saffron half only, and an attempt to make it span the seam produced raised brass bars that read as a "not equal" sign (rejected/token-alive-v1.png). The mark therefore sits on the right half in every state, and the set stays consistent with the reference.

## Style bible

**Shape language.** Soft, heavy, rounded volumes: generous bevels, chamfered rims, no sharp corners anywhere, no thin parts. Everything looks good to hold and slightly too thick, like a premium toy or a well-made kitchen object. Circles and S-curves; no stars, flames, shields or crowns.

**Line.** No outlines. Form is carried by light and shadow only, so it sits on Retail Quiet's line-free product ground the way a product photo would.

**Material.** Matte-satin glazed ceramic with a soft subsurface glow at the edges, brushed brass for the seam, rims and band. Fine, believable surface detail (a faint glaze pooling in the emboss), no noise, no grime, no plastic shine.

**Light.** One soft key from the upper left at about 45 degrees, a gentle warm rim light from behind right, soft contact shadow underneath (generated with the object; the UI can add its own). Same camera for every asset: three-quarter front view, camera about 15 degrees above, object centred, about 70 percent of the frame. Transparent background, square.

**Palette (OKLCH), tuned to sit on Retail Quiet's ground at hue 75** (light ground `oklch(98.5% 0.0006 75)`, dark ground `oklch(15% 0.012 75)`):

| Role | Value | Notes |
| --- | --- | --- |
| Jonas half, cobalt glaze | `oklch(52% 0.14 262)` lit, `oklch(38% 0.11 262)` shade | Echoes the r2 forfeit blue |
| Mette half, saffron glaze | `oklch(82% 0.15 85)` lit, `oklch(66% 0.13 75)` shade | Echoes the r2 action yellow; never orange-red |
| Brass seam, rim, band | `oklch(74% 0.10 80)` | The shared material: belongs to neither partner |
| Glow (alive) | `oklch(92% 0.09 90 / 0.6)` | Warm halo, only in alive and level-up |
| Dim (owes) | the half desaturated to `oklch(70% 0.02 262)` / `oklch(78% 0.03 80)` | Matte, unlit, never grey-black |
| Crack | hairline in `oklch(30% 0.02 75)` | Thin, clean, never shattered |
| Mend (kintsugi) | `oklch(80% 0.13 85)` bright gold | The only metallic shine in the set |

Light vs dark: the object is lit as if on a light table and holds in both, because it carries its own shadow and rim light. On the dark ground `oklch(15% 0.012 75)` the warm rim light separates the cobalt half from the ground; on the light ground the contact shadow does. Partner colour is never the only carrier of meaning: state is also told by gap, crack, gold and band (EN 301 549 use-of-colour).

**How expression is carried, without a face.** Duolingo's emotion lives in characters that react; here the reacting thing is the relationship between two halves:

| State | Posture | Light |
| --- | --- | --- |
| Alive | halves pressed together, the whole token tilts up slightly, proud | warm inner glow along the seam |
| Partner owes | the owing half sits a few millimetres lower, unlit and matte | the other half still lit, waiting |
| Missed | a fine crack across the seam, halves slightly apart | no glow, cool |
| Mended | the crack is filled with bright gold kintsugi | gold catches the light, a small sparkle |
| Level up | an extra brass ring around the rim, token lifted, confident | full glow plus a soft burst |
| Locked | a brushed brass band wraps the token, with a tiny clasp | neutral, calm, sealed |

**Distinct from Duolingo.** No mascot, no bird, no face, no eyes, no limbs; no green; no flat vector with hard highlights. Our emotion is in material and touch (ceramic, brass, kintsugi) and in a pair, where Duolingo's is in one cartoon character. **Distinct from category defaults.** No flame for a streak, no trophy, no confetti of rainbow squares, no neon gradients, no glossy 3D-blob "Corporate Memphis in 3D" look, no cream-plus-terracotta.

## Object sheet and asset list

Highest value first. The token states are the product; the props fill empty states and celebrations.

| # | File | State or prop | Purpose and screen |
| --- | --- | --- | --- |
| 1 | `token-alive.png` | whole, glowing | Today header when both are on track; pact profile hero |
| 2 | `token-owes.png` | one half dim | Today when the partner owes a session; push-notification hero |
| 3 | `token-missed.png` | cracked | Missed screen; week recap of a failed week |
| 4 | `token-mended.png` | kintsugi gold seam | Rescue success; badge "first rescue" |
| 5 | `token-levelup.png` | extra brass ring, glow | Level-up celebration sheet; week recap of a perfect week |
| 6 | `token-locked.png` | brass band and clasp | Plan week after Sunday 20:00; lock confirmation |
| 7 | `token-apart.png` | two halves separated, facing each other | Invite and pact-terms screen: "your half is waiting" |
| 8 | `prop-shoes.png` | pair of running shoes | Empty timeline; "On my way" status |
| 9 | `prop-kettlebell.png` | kettlebell | Plan-week empty slot; lift session tag |
| 10 | `prop-stopwatch.png` | stopwatch | Rescue 24 h countdown; verify-waiting state |
| 11 | `prop-stamp.png` | rubber stamp | Verify approved moment; pact signed |
| 12 | `prop-coffee.png` | coffee cup and saucer | Forfeit ledger and recap forfeit block ("Taberen køber kaffe") |

Props share the token's materials: cobalt and saffron glazes, brass, the same camera and light, each one small detail of the pact mark (two parallel strokes) where it fits.

## Model and budget plan

- **Model:** Seedream 5.5 (`byte-plus-seedream-5-5`), native transparent background, 1K, 1:1. Text-to-image for the probes; image-to-image with the locked probe as reference for every later asset, so camera, light and material stay one set.
- **Price:** 9 credits per 1K image (quoted by `openart_model_cost` 2026-12-15).
- **Cap:** 300 credits for this take, probes included.
- **Plan:** probes 3 x 9 = 27. Token states 7 x 9 = 63, plus up to 7 retries = 63. Props 4 x 9 = 36, plus up to 4 retries = 36. Extras about 27. Planned about 250, with 50 held back.
- **Guard:** account balance checked before every generation; stop below 518.

## Critique and fixes (fix round, 2026-12-15)

**The verdict was "usable".** Quality and depth are there; soul is not yet. The states changed the surface but not the posture, and two readings hurt the take's distinction: the S-split reads as a yin-yang at small sizes, and the pact mark reads as "=". The fix round spent the last 65 credits. The take now stands at 300 of 300. The fix round did these four things:

- **Continuity.** The new `token-mended.png` was made from `token-missed.png`. The gold fills the same single crack on Mette's half and the cobalt half stays whole, so a cross-fade from missed to mended no longer moves the damage to Jonas.
- **Posture.** In `token-alive.png` the token tilts up and toward the viewer. In `token-owes.png` Mette's half sits lower, with a step at the seam. Both moves are real but small: the greyscale test separates alive from owes by flatness at 64 px, not by the step.
- **Alpha.** The halo is gone from alive and mended. The baked shadows were cut out of the stopwatch and the stamp, and the shoes were regenerated without a shadow. Every kept file is on the contact sheet on both grounds (`contact-grounds.png`).
- **Shoes.** The new pair is mirrored, left and right, with the toes turned toward each other. The shoes also test a new pact mark.

**Soul comes from motion, not more stills.** Duolingo's emotion is acting. Our character is the pair of halves, and its acting is specified here so the build can deliver it from the stills we have. Durations assume a 60 fps spring; every move has a reduced-motion fallback that cross-fades only.

| Moment | From to | Acting | Haptic |
| --- | --- | --- | --- |
| Pact signed | `token-apart` to `token-alive` | The halves drift together, overshoot 4 px, snap shut; the seam flashes once (opacity 0 to 1 to 0, 240 ms); the token lifts 6 px and settles | success, on the snap |
| Proof verified | `token-alive` | A 3 degree wobble and a 1.04 scale squash on the partner's half only, 320 ms | light |
| Partner owes | `token-alive` to `token-owes` | The owing half sinks 6 px over 400 ms with an ease-in, and its light fades last; Jonas's half stays put | none |
| Missed | `token-owes` to `token-missed` | A 10 px drop, one small bounce, a 2 px horizontal shake at the moment of the crack, then stillness. No sound, no red | warning |
| Rescue pending | `token-missed` plus UI | The cracked token breathes (scale 1.00 to 1.015, 2.4 s loop), and a brass countdown ring (UI-drawn, `oklch(74% 0.10 80)`) empties over 24 h around it | none |
| Mended | `token-missed` to `token-mended` | Gold is drawn along the crack path, a masked wipe from top to bottom over 900 ms; the halves close the gap; one glint travels the gold; the token lifts 8 px, prouder than alive | success, when the gold reaches the end |
| Level up | `token-alive` to `token-levelup` | The bezel rises from behind (scale 0.9 to 1), and exactly one glint fires | success |
| Plan locked | `token-locked` | The band slides on from the left and the clasp clicks (2 px drop) | rigid |
| Pact ended (forfeit) | `token-apart`, desaturated by the UI | The halves part slowly, 600 ms, and rest apart in muted glaze. No crack: an ended pact is not a failure. The forfeit itself is `prop-coffee` | none |

**Decisions for the next asset round.** None of these were generated; they come before any more art.

1. **The pact mark.** Replace "=" with two strokes that run together: different lengths, offset, on a slight 20 degree diagonal, one stroke tinted toward cobalt and one toward saffron. `prop-shoes.png` tests the shape, and at a glance it reads as "//" or a tick. The next try should make the strokes clearly unequal and curve them very slightly, like two running tracks. Decide it once, then regenerate every token and prop with it, as one batch from probe A.
2. **Yin-yang.** At 24 px every whole state reads as a taijitu (`greyscale-small-sizes.png`). Two fixes. (a) Below 48 px never use the token art: use a flat two-stroke glyph of the new pact mark in UI ink, with the state carried by a UI ring or badge. (b) For the next round, try a flatter, off-centre seam, a single wave that does not reach the rim symmetrically, plus a brass notch at the top where the halves lock, so the silhouette stops being a circle cut by an S.
3. **Who is who.** Partner identity must not ride on cobalt and saffron alone. In the UI, each half carries its owner's initial (J, M) in a small engraved-brass UI chip beside the token, never on the art. The next asset round can add an embossed initial on each half's rim.
4. **Verify moment.** The stamp is generic. Verifying works better as the partner's half pressing onto the proof, through the "proof verified" acting above, with the stamp kept only for the signed-pact moment.
5. **Coffee cup.** It needs a handle so it reads as coffee. Low priority.

**What not to regress.** One camera, one light, one hand: every new state is image2image from probe A or from the state it animates from. Never draw the cracks or gold on the cobalt half unless Jonas is the one who missed, and in that case mirror the crack onto his half from a cobalt-crack variant of `token-missed`. Never let light or glow pass the silhouette.
