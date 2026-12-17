# The Duo: art direction

Take "duo" for cotraining-D3: Retail Quiet (proof-first, calm chrome), lifted to Duolingo-grade feeling.
Duolingo is the bar for craft and emotion, never a look to copy.

## The idea in one line

The app has no mascot. **The two friends are the characters.** Jonas and Mette are drawn as a matched cast who react
to the pact's state, so the emotion lives between the two people who signed it, not in a third party. This answers
TREND-IMPLICATIONS' warning that a companion character "puts a third party between the friends": here there is no
companion, only the pair.

## Why it is not Duolingo, and not a category default

| Duolingo / category default | The Duo |
|---|---|
| One mascot (owl) who speaks to you | No mascot. Two humans, and they look at each other more than at the viewer |
| Chunky geometric bean bodies, big heads, no outline | Lanky, near-real proportions (about 5 heads tall); expression carried by the whole body, hands and feet, not by a giant face |
| Flat bright green on white, pillowy shading | Warm risograph-like flat colour over a warm ink brush line; a single cut-paper shadow layer for depth |
| Circular eyes with highlights, Feather rounded type face | Small dot eyes, strong eyebrows, open drawn mouths; the brow does the acting |
| Flame, snowflake, trophy props | One prop of our own: **the pact band**, a matching yellow wristband both wear. It is the brand mark in the drawing |

The pact band is what lets a user get "their own" later: any pair of characters wearing the band reads as a pact.

## Style bible

- **Shape language.** Tall, loose, slightly elongated limbs; soft rectangles for torsos, tapered limbs, oversized
  hands and trainers (gesture reads at 64px). No circles-for-heads: heads are soft ovals with a defined jaw and nose.
- **Line.** Variable-weight brush ink line in warm charcoal (not black), thicker on the outside contour, thinner inside.
  Lines are allowed to break slightly at joints. No gradients.
- **Light and depth.** Flat fills plus exactly one shadow tone per colour (a darker, slightly warmer step), cut as a
  hard shape like layered paper. A soft warm ground ellipse under the feet anchors each figure. Depth in the product
  comes from parallax between the two figures and the ground, not from rendering.
- **Texture.** A faint risograph grain on fills only, if the model holds it; never on the line.
- **Expression.** Brows and mouth carry the face; posture carries the state. Every pose answers "what do we owe
  each other right now" in silhouette alone.
- **Backgrounds.** Transparent or plain warm ground. No scenery behind the figures except the two empty-state vignettes.
- **Never.** Photographic humans, real people, owls or birds, green as a lead colour, rounded featherless faces,
  3D renders, glossy highlights, shame (a miss is sheepish and hopeful, never sad or scolded).

## Cast sheet

| | Jonas | Mette |
|---|---|---|
| Build | Tall, lanky, a bit gangly | Shorter, sturdy, athletic, energetic |
| Hair | Short dark-brown messy curls | Copper-auburn hair in a high ponytail |
| Signature colour | Deep blue training top `oklch(46% 0.10 250)`, charcoal shorts | Terracotta hoodie `oklch(62% 0.13 40)`, dark leggings |
| Shoes | Off-white trainers | Off-white trainers |
| Shared | Yellow pact band on left wrist `oklch(86% 0.16 95)` | Same band, same wrist |
| Temper | Dry, earnest, slightly anxious | Bold, warm, cheeky |

Skin is illustrated, not photographic: Jonas warm light `oklch(82% 0.05 60)`, Mette warm medium `oklch(74% 0.07 55)`.

## Palette (OKLCH) on Retail Quiet's ground

Retail Quiet ground is hue 75: light `oklch(98.5% 0.0006 75)`, dark `oklch(15% 0.012 75)`. The art is built to sit on both.

| Role | Value | Note |
|---|---|---|
| Ink line | `oklch(28% 0.02 60)` | Warm charcoal; on dark ground the fills, not the line, carry the silhouette |
| Jonas blue | `oklch(46% 0.10 250)`, shadow `oklch(38% 0.10 255)` | Matches the round-2 navy family |
| Mette terracotta | `oklch(62% 0.13 40)`, shadow `oklch(54% 0.13 35)` | Warm counterweight to blue |
| Pact band yellow | `oklch(86% 0.16 95)` | The prototype's single action accent; in the art only on the band and celebration confetti |
| Cream | `oklch(96% 0.02 85)` | Trainers, highlights, and the die-cut edge |
| Ground shadow | `oklch(85% 0.02 75)` light / `oklch(22% 0.015 75)` dark | Swapped by the prototype in CSS, not in the art |

**Dark mode rule.** Each figure has a thin cream die-cut edge (`oklch(96% 0.02 85)`) around the outer silhouette, so it
holds on `oklch(15% ...)` without a second asset set. If an asset lacks it, the prototype adds a CSS
`drop-shadow(0 0 0 1.5px cream)` stack.

## Asset list (priority order)

| # | File | Pose | Screen | Purpose |
|---|---|---|---|---|
| 0 | `duo-cast-sheet` | Both standing, neutral, side by side | Reference only | The locked style reference for every later generation |
| 1 | `duo-highfive` | Both high-fiving mid-air, proud | Week recap, Today (perfect week) | Both hit the week |
| 2 | `duo-rescue` | Mette heroic (fist up, cape-like towel) lifting Jonas; Jonas grateful | Rescue offer, rescued state | The rescuer and the rescued |
| 3 | `jonas-sheepish` | Rubbing the back of his neck, lopsided hopeful grin | Missed | Sheepish but hopeful miss, never shamed |
| 4 | `mette-waiting` | Arms crossed, tapping a foot, eyebrow up, half-smile | Today (partner owes proof) | Waiting on proof |
| 5 | `mette-verify` | Thumbs-up and a big rubber stamp | Verify, verify-approved | Verifying the partner's proof |
| 6 | `jonas-onmyway` | Jogging mid-stride, gym bag, determined | Today (On my way), Capture | Mid-workout / on my way |
| 7 | `mette-cheer` | Cupped hands shouting encouragement, one knee up | Nudge sheet | Cheering the other on |
| 8 | `duo-milestone` | Both jumping with confetti, holding one big band-yellow ribbon between them | Streak milestone | Shared streak milestone |
| 9 | `empty-no-pact` | One figure holding out a spare pact band toward an empty space | Invite / welcome | Empty state: no pact yet |
| 10 | `empty-plan-week` | Both leaning over a big paper weekly planner with a pencil | Plan week | Empty state: plan the week |
| 11+ | Mirror poses (Jonas verify, Mette sheepish, Jonas waiting) | As above with roles swapped | Same screens, other user | Only if budget remains |

## Model choice and budget plan

Cap 300 credits including probes. Balance floor 518 (stop below it).

- **Probes (about 64):** P1 Recraft V4.1 vector, fast (45) for animatable SVG; P2 Seedream 5.5, transparent PNG (9);
  P3 GPT Image 2.5 Sunburst, medium 1k (10). Same cast-sheet prompt in all three.
- **Decision rule:** vector wins only if it holds faces, hands and the brush line. At 45 per image, vector buys at most
  5 assets after probes, so it would cover only the heroes (1, 2, 8). Raster at about 10 per image covers the whole
  list with room for retries.
- **Production:** the winning probe becomes the locked reference, passed as a visual reference on every call.
  Remaining about 236 credits: assets 1 to 10 at about 10-20 each, with one retry each where needed.

The outcome of the probes is written under "Probe result" below.

## Probe result (2026-12-15)

Three probes, same cast-sheet prompt, 64 credits. Files in `probes/`.

| Probe | Model | Credits | Verdict |
|---|---|---|---|
| P1 | Recraft V4.1, vector, fast | 45 | Rejected. Stiff, wooden poses, flat dead faces, it printed "CHARACTER MODEL SHEET" and name labels into the art, and the line reads as generic comic. At 45 per image it would also buy only five assets. Vector did not earn its price. |
| P2 | Seedream 5.5, transparent | 9 | **Chosen and locked.** Native RGBA (verified: PNG colour type 6), the cream die-cut edge came through, so the figures hold on the dark ground with no second set. Warm risograph grain, freckles, Mette's hand on hip already carries attitude: the most soul per credit. |
| P3 | GPT Image 2.5 Sunburst, medium | 10 | Close second: finest faces and hands, but an opaque off-white ground (PNG colour type 2), so every asset would need background removal, and a slightly more generic editorial look. |

**Locked reference:** P2, OpenArt creation `IR2Tgsc22HMmXu9vK8SF` (history `nNbvFMcu5oYcEpgMJTuj`), saved as
`duo-cast-sheet.png`. Every later generation is Seedream 5.5 image2image with this image as its visual reference,
transparent background, 1K: 13 credits each.

Known drift to correct in prompts: the probe put Jonas's band on the wrong wrist; every prompt restates "yellow band on
the LEFT wrist". Animation will be part-level CSS on raster (squash, bob, rotate around the feet) rather than SVG paths.

## Critique and fixes (2026-12-15)

**Verdict: usable, not Duolingo-grade.** The set is consistent and has low clone risk: no bird, no green, no bean
bodies. The critic found four gaps against the bar:

- **Depth is weak.** The model gave soft airbrushed shading instead of the hard cut-paper step, drew no ground ellipse
  and barely any ink line. The only depth comes from the sticker edge.
- **Soul is uneven.** Mette acts with her whole body. Jonas, the demo user, is stiff in verify, cheer and sheepish.
- **The scale is wrong for the product.** At 5.5 heads tall, a 120-160px figure has a 20-25px face, so the brows that
  were meant to do the acting cannot be read. Duolingo puts about a third of the height in the head for this reason.
- **Distinction sits in the idea, not the rendering.** The two friends as the cast and the band as the prop are owned.
  Gouache grain, freckles and the die-cut edge are the image models' default house style. Handshake, towel cape and
  confetti jump are stock poses.

**What the fix round did (13 credits; the take ends at 298 of 300):**

1. Regenerated `jonas-verify.png` as a three-quarter lean, driving the stamp down mid-impact with a proud grin, one band
   and a ground shadow. It is the only file that now follows the style bible's ground rule.
2. Drew `pact-band.svg` by hand (0 credits). It is the band as one owned, token-coloured glyph for the streak counter,
   tab icon and badges, so the brand stops depending on a few inconsistent raster pixels.
3. Moved depth into code: the ground ellipse and the dark-ground edge are CSS under each figure (see ASSETS.md notes).

**Direction for the next funded round, in priority order:**

1. Head-and-shoulders busts, 2 x 5 states, to carry the emotion at 32-64px.
2. `duo-pact-signed` as a forearm clasp with both bands touching and no lens flare.
3. A forfeit/failed-week scene that is warm and teasing, never shaming.
4. `empty-no-pact` as Mette alone with a floppy fabric band; the empty slot drawn in CSS.
5. Proof media (phone, photo card) as props in the scenes, so the art shows the act of proving.
6. A part-separated rig (arm, head, band) for the four hero states, so the figures react with anticipation and
   follow-through instead of a whole-figure CSS squash.

Every prompt restates "one band, LEFT wrist, fabric not bangle".

For true distinction, consider a model-agnostic style lock on later rounds: heavier ink line, flatter fills and bigger
heads (about 4 heads tall). This must be probed before it replaces the cast sheet. It is not a prompt tweak.
