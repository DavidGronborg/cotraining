# The Postcards: art direction

Take 1 of 3 on Retail Quiet (decision cotraining-D3, 2026-12-15). Art director: agent, take "postcards".

## The idea in one line

Retail Quiet keeps its calm chrome and its proof-first Today screen. The soul comes from a set of small painted postcards
from Jonas and Mette's shared training life. Each one is a scene from the pact, seen from a little way off, warm and a
bit funny. A card header holds one postcard. The UI stays quiet so the postcard can be seen, the way Retail Quiet lets
the merchandise be seen.

Duolingo is the bar for how much feeling a small app can carry: state you can read at a glance, warmth, a moment that
celebrates you. We take the bar, not the look. Duolingo carries emotion through one mascot's face in close-up, flat
vector shapes and saturated green. The Postcards carry it through two people's bodies in a place, painted, in a muted
Nordic palette. There is no mascot and no third character between the friends (TREND-IMPLICATIONS: a companion
character is close to a category default, and it puts a third party into the pact).

## Style bible

### Medium and line

- **Gouache, painted crisp.** Flat opaque shapes with a dry-brush edge and a faint paper tooth inside large areas. No
  outlines; a shape ends where its colour ends. Small dark accents (a window frame, a bench leg) are drawn as single
  confident brush strokes.
- **Crisp at 390px.** Silhouettes read at thumbnail size. Texture lives inside shapes, never across edges. No blur, no
  airbrush, no photographic depth of field.
- Not vector-clean (that is Duolingo and every SaaS spot illustration), not loose watercolour (that is the
  wellness-app default), not riso grain (round 2's Tactile Print, archived).

### Shape language

- Architecture and landscape are big, simple, slightly squared planes: Copenhagen warehouses as stacked rectangles with
  a pitched roof, the harbour as one horizontal band, a cafe table as one ellipse.
- People are small: 12 to 25 percent of the frame height. Rounded-rectangle bodies, small heads, long limbs in motion.
  Proportions are natural adults at about 1:7, never chibi, never big-headed.
- **Faces are minimal**: at most a dot or a short stroke, often turned away. Expression lives in posture and situation:
  a slump into a sofa, a hand thrown up, two people leaning together. This is the main line against Duolingo's
  face-forward character acting.

### Light and depth

- Every scene has one light source and a clear time of day: low dawn sun, a cafe pendant lamp, a grey rain-day window,
  a gym strip light. Lit edges get a warm rim; shadows go cool and blue, never black.
- Depth is built in three or four value planes (foreground, figures, middle ground, sky), lightest at the back
  (atmospheric perspective). The "juicy depth" Duolingo gets from drop shadows and bevels, the postcards get from
  painted air.
- The one warm-yellow light in a scene (sun, lamp, a lit window) echoes the app's owed-action accent, so the art and the
  owed button share one light without the art using the button's colour as fill.

### Palette (OKLCH)

Painted colours, written as targets the prompts describe in words. Chroma ceiling 0.15 so the art sits on Retail
Quiet's ground (hue 75, `oklch(98.5% 0.0045 75)` light, `oklch(15% 0.012 75)` dark) without shouting.

| Role | OKLCH | In words |
|---|---|---|
| Paper / sky light | `oklch(94% 0.025 80)` | warm unbleached paper |
| Dawn | `oklch(84% 0.08 60)` | apricot |
| Harbour water / shadow | `oklch(48% 0.06 240)` | slate harbour blue |
| Deep shadow | `oklch(32% 0.04 250)` | ink blue-grey, never black |
| Brick | `oklch(58% 0.11 35)` | Nyhavn brick red, muted |
| Ochre wall | `oklch(76% 0.10 80)` | ochre |
| Light source | `oklch(88% 0.14 95)` | lamp yellow, kin to the owed-action accent |
| Jonas | `oklch(62% 0.14 40)` | rust-orange beanie, rust jacket |
| Mette | `oklch(52% 0.13 255)` | cobalt jacket |

No green above chroma 0.06 anywhere (no Duolingo green; plants are grey-sage). No neon, no gradients, no pure black.

### Light and dark mode

The postcards carry their own painted ground, so one file serves both modes. Rules for the build:

- Imagery has radius 0 (Retail Quiet: radius on controls only). The postcard bleeds to the card edges.
- Light mode: no border, no shadow; the paper tone sits on the near-white ground like a print on a table.
- Dark mode: a 1px hairline `oklch(28% 0.012 75)` around the image and `filter: brightness(0.92)` so the paper whites do
  not glare against `oklch(15% 0.012 75)`.
- Text never sits on the painting. Labels go below or on a solid chip, as Retail Quiet's proof chips already do.

### What makes it distinct

| Default it avoids | Where the default lives | What the postcards do instead |
|---|---|---|
| Mascot face reacting to your state | Duolingo, Focus Friend, Harvee | Two real-proportioned friends, small, in a place; state carried by posture and weather |
| Flat vector, bright primaries | Duolingo, every SaaS spot illustration | Gouache with paper tooth, muted Nordic palette |
| Dark athletic dashboards, neon, sweat photography | Strava, WHOOP, gym apps | Daylight, cafes, sofas and harbours: the life around training |
| Flame plus a big number for the streak | Snapchat, Duolingo | The week-won card is a scene of two people, not a counter |
| Shame for a miss | Loss-framed streak apps | The miss scene is funny and kind: the partner arrives with an umbrella |

## Cast sheet

Both are adults in their early thirties, ordinary builds, illustrated only. No real person is the model for either.

- **Jonas.** Tall, lanky, long stride. Rust-orange knit beanie he never takes off, rust running jacket, dark navy
  trousers, rust trainers (corrected in the fix round: the art always gave him rust). Short sandy beard as a single shape. Shows feeling by throwing his arms up.
- **Mette.** Shorter, compact, energetic. Dark brown hair in a high bun, cobalt-blue jacket, charcoal leggings, ochre
  trainers. Carries a small canvas tote. Shows feeling by leaning in and pointing.
- Together they are always recognisable by the two jacket colours, rust and cobalt, even at 40px tall. That pairing is
  the product's two-person colour code; the UI can borrow the two hues for each partner's proof chip later.

## Asset list (priority order)

All postcards are 3:2 landscape, generated at 2K, used as card headers at 390px wide (390 x 260, about 1170 x 780 at
3x).

| # | File | Scene | Screen and purpose |
|---|---|---|---|
| 1 | `pc-01-dawn-harbour.png` | Jonas and Mette jog along a Copenhagen harbour quay at dawn, seen from behind, warehouses and moored boats | Onboarding hero and Today header when both are on track. Also the style reference |
| 2 | `pc-02-pact-napkin.png` | Two hands across a cafe table, a pen and a napkin with a scribbled contract, two coffee cups, pendant lamp | Pact terms and pact signed |
| 3 | `pc-03-rescue-umbrella.png` | Jonas slumped on a sofa under a small personal rain cloud; Mette in the doorway with an umbrella and her trainers on | Missed session and rescue offer |
| 4 | `pc-04-week-won.png` | The two on a rooftop or a harbour bath ladder at evening, high-fiving, a few paper streamers, warm lamplight | Week recap, week closed |
| 5 | `pc-05-gym-corner.png` | A quiet gym corner, Mette mid-deadlift, Jonas spotting and holding a phone up to film the proof | Verify screen header and the proof idea |
| 6 | `pc-06-rainy-indoor.png` | A rainy afternoon, the two doing a living-room session on mats, laptop on a stool, rain on the window | Capture empty state, pause, bad-weather plan |
| 7 | `pc-07-forfeit-coffee.png` | Mette handing Jonas a takeaway coffee at a kiosk with a theatrical bow (the forfeit is paid) | Week didn't close, forfeit ledger "mark as paid" |
| 8 | `pc-00-cast.png` | Cast sheet: Jonas and Mette standing side by side, full body, front and three-quarter | Reference only: holds the characters across the set |
| 9 | `pc-08-invite-postbox.png` | Added after the core set landed under budget: Jonas posts a postcard; Mette listens from a window | Invite partner |
| 10 | `pc-09-waiting-dusk.png` | Added: split dusk scene, Mette waiting on a bench, Jonas just reaching for his phone | Today when a proof waits for verification |
| 11 | `pc-10-pause-train.png` | Added: Mette leaves by train, Jonas keeps both pairs of trainers | Pact paused |
| 12 | `pc-11-verified-bus.png` | Fix round: Jonas on a dark winter bus gives a thumbs-up; inset postcard of Mette's headlamp run, postmarked | Partner verified |

The final generation config is Nano Banana 2 image2image 1K (see the probe section). Actual spend: 300 of 300 credits (240 in round 1, 60 in the fix round),
itemised in `ASSETS.md`.

## Probe result and the locked reference (2026-12-15)

Three probes of postcard 1 (dawn harbour), same brief. Files in `probes/`.

| Probe | Model | Credits | Verdict |
|---|---|---|---|
| A `probe-a-gouache.png` | GPT Image 2.5 Sunburst 1K medium | 10 | Rejected. Beautiful but impressionist oil-painting realism: dense detail that turns to mush at 390px, a green copper dome (breaks the no-green rule), and the generic "AI golden hour" look anyone could get |
| B `probe-b-poster.png` | GPT Image 2.5 Sunburst 1K medium | 10 | Rejected. Crisper, but still near-photographic perspective and busy; reads as stock travel art, not as the pair's own life |
| C `probe-c-nano.png` | Nano Banana 2 1K | 20 | **Chosen and locked** |

Why C: it is the only one that is a postcard rather than a painting. Flat opaque gouache planes with a dry-brush edge,
no outlines, a muted palette that matches the bible almost exactly (brick, ochre, slate, apricot, one lamp-yellow
light), and the figures are large enough to read at 390px while the faces stay out of the picture. It also invented the
device that names this take: the scene is painted on unbleached paper with a hand-torn, uneven painted edge, so every
card header reads as a physical postcard from the pair. That edge becomes the signature (see the amended mode rules
below). Simple planes also leave room for the humour to read from posture.

**Locked reference:** OpenArt creation `V6IXQrAfpbd2ZNtjfang` (probe C) is reference 1 on every later generation;
the cast sheet becomes reference 2 once kept.

**Amendments to the bible from the probe:**

- The painted rectangle sits on a paper margin with an uneven painted edge. Keep it: in the UI the postcard is shown
  whole, including its paper margin, as an object on the ground, radius 0.
- Light mode: the paper tone `oklch(94% 0.025 80)` sits one step warmer than the page ground, so the postcard reads as
  a print lying on the table, with no shadow and no border.
- Dark mode: the postcard stays a lit paper object on the dark ground. Apply `filter: brightness(0.9)` and a 1px
  hairline `oklch(28% 0.012 75)`; never invert or recolour it. A lit print on a dark table is part of the charm, the way
  a photo sits on Retail Quiet's ground.
- Model for the set changes to **Nano Banana 2 image2image, 1K** (1264 x 848, enough for 390pt at 3x), 20 credits per
  generation with references. Sunburst is cheaper but pulls toward painterly realism, which is exactly what the probe
  rejected.

## Model and budget (planned before the probe)

- **Model: GPT Image 2.5 Sunburst** (`gpt-image-2-5-sunburst`). It is the quality- and editing-control-focused GPT
  Image, it takes up to 16 reference images in image2image, and it is the cheapest strong model on the list: 10
  credits for a 1K medium text2image probe, 14 credits for a 2K medium image2image with references. Nano Banana 2
  (20-30 credits) is the comparison probe for its character consistency.
- **Consistency:** the chosen probe is locked as reference 1 for every later generation, the cast sheet as reference 2
  once it exists.

| Line | Calls | Credits each | Credits |
|---|---|---|---|
| Probes (2 Sunburst 1K, 1 Nano Banana 2 1K) | 3 | 10, 10, 20 | 40 |
| Cast sheet (image2image, 2K) | 1 | 14 | 14 |
| Postcards 1-7 (image2image, 2K) | 7 | 14 | 98 |
| Retries and a 2K re-render of the locked probe | about 8 | 14 | about 112 |
| **Planned** | | | **about 264 of 300** |

Hard cap 300 credits including probes. The account balance is checked before every generation and generation stops if
it is below 518.

## Critique and fixes (fix round, 2026-12-15)

The critic rated the set **usable, not yet at the Duolingo bar**. Craft and consistency hold: one hand across all 11
cards, the rust/cobalt code readable at every size, no clone risk. What was missing: every face wore the same contented
half-smile, so the miss, the win and the forfeit felt alike; the interiors were flat; seven of 11 cards were golden
hour; the style sits close to the mid-2020s editorial default; and the peak moment (pc-04) was two small silhouettes.

**What the fix round did (60 credits, the take's last):**

- **pc-04 week won, regenerated.** Blue hour, no sun disc, a close three-quarter view: Jonas shouting with joy, Mette
  laughing with her eyes shut, both mid-air. String lights and a lit kiosk are the warm source; rust and cobalt
  streamers and painted postmarks fly through the air. This is now the set's peak and its first real joy.
- **pc-03 rescue, regenerated.** Jonas is now sheepish and guilty, Mette grins and dangles his trainers. The cloud did
  not move indoors (the model kept it in the window plane), so the gag works through the faces more than the cloud.
- **pc-11 verified, new.** The core loop's most repeated positive event had no card. Jonas on a dark 06:30 winter bus,
  lit by his phone, gives a proud thumbs-up; a pinned inset postcard of Mette's headlamp run carries a postmark. It adds
  the set's first winter-dark light and the first image of the postmark as verification.
- **pc-01 and pc-05, fixed by hand** at no cost: shoes recoloured on model; the hard strip light painted out rather than
  cropped, because a crop would cut the torn paper margin.
- **pc-06, skipped** as the critic allowed; the credits went to pc-11.

**Bible amendments from the critique (binding for any later round):**

1. **Expression range, not "faces often turned away".** Each scene names one emotion for each partner from this list:
   sheepish, proud, laughing, mock-outraged, sleepy-determined, peak joy, gritted effort. Faces stay a few brush
   strokes, never big-eyed, but they act. The state of the pact must read from the faces at a glance.
2. **Close card variant.** Figures at 35-60 percent of frame height are a named variant for emotional peaks (pc-04,
   pc-11, and pc-02, pc-05, pc-09). Wide cards (12-25 percent) stay for place and calm (pc-01, pc-08, pc-10).
3. **Light rota.** No more than three cards at dusk or sunset, and no sun disc on a horizon again. New cards go to a
   dark winter morning, a flat grey midday or a bright cold spring day first.
4. **The postmark is the signature.** A round painted cancellation mark with wavy lines and no letters or numbers. It
   appears in celebration and verification art, and it is the proposed shared-streak mark in the UI: one stamped
   postmark per verified day, its centre pictogram changing by state (run, lift, mat, rest, rescue). It replaces a
   flame and a number, with no mascot. Prompts must say "no letters" (pc-04's ring still grew pseudo-letters).
5. **Never crop the paper margin.** Fix a flaw in the file, not with a crop in the build.

**Still open (no budget left in this take):**

- An expression sheet per character, as a second cast reference: the source of the soul for every later card.
- The postmark and stamp set itself (one mark, five state pictograms) and 40px partner avatars (beanie or bun, in
  rust and cobalt), cut-out pose pairs and background-free spot vignettes for empty states.
- pc-03's cloud inpainted inside the room; pc-06 regenerated with separate mats; pc-10 with both pairs of trainers
  swinging by their laces; a rescue-success card (the two training in the rain under one umbrella).
- A motion plan for the peaks: the postcard drops onto the ground and settles, the postmark stamps in with a light
  haptic. Duolingo's juice is motion, and the stills alone will not carry it.
- A rendered dark-mode check of the paper margins on `oklch(15% 0.012 75)` with `brightness(0.9)` and the hairline.
