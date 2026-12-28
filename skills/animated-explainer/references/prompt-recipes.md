# Prompt Recipes, Style Anchors & Quick Troubleshooting

Keep every prompt — whether a casual top-level video request, a Nano Banana 3
asset prompt, a Gemini TTS style note, or a Lyria 4 music cue — **natural,
concrete, and clear**. You do not need to type pixel dimensions, frame rates,
safe-margin counts, or beat-by-beat outlines in your request: the skill infers
canvas specs, pacing, art direction, and asset plans automatically.

--------------------------------------------------------------------------------

## 1. Style Anchor Examples (Match the Medium to the Subject)

Derive a 1-sentence **Style Anchor** naming medium, surface texture, palette,
and light direction directly from the brief or any user-provided reference URL,
screenshot, or brand guide. The six anchors below are **illustrative examples
of how to distill a Style Anchor**, not a preset menu:

-   **Editorial Cutout Collage:** `"tactile archival paper-cutout illustration
    on warm rag cream cardstock, crisp gouache-painted culinary props, warm
    top-left studio light, charcoal ink accents, and muted vermilion and slate
    print highlights"`
-   **Illustrated Storybook Gouache:** `"cozy hand-painted winter storybook
    gouache illustration in deep midnight indigo and frost blue with soft
    painterly brush texture, warm lantern-gold glows, and delicate snow
    highlights"`
-   **Editorial Motion Graphics (Mixed-Media):** `"crisp Swiss-modernist
    editorial illustration on warm gallery off-white stone paper, architectural
    isometric miniatures with soft directional daylight, deep graphite ink, and
    signal cobalt and amber accents"`
-   **Technical Blueprint Schematic:** `"luminous cyanotype drafting-vellum
    blueprint with subtle archival paper grain, macro studio-lit glass and brass
    optical cutaway props, chalk-white orthographic linework, and cyan and coral
    signal highlights"`
-   **2.5D Layered Photo / Mixed Media:** `"clean contemporary studio
    photography composited over matte charcoal slate with soft directional rim
    light, crisp masked depth planes, and understated hairline callouts"`
-   **Risograph / Screenprint:** `"bold two-tone risograph print illustration on
    uncoated warm cotton stock with subtle halftone dot grain, slight ink
    overprint texture, espresso brown, burnt orange, and cream"`

--------------------------------------------------------------------------------

## 2. Example Prompts and Visual Outputs

> **Topic Fit & Reference Links:** This workflow shines brightest on conceptual,
> science, craft, history, everyday systems, and story-driven topics with clear
> physical or spatial visual metaphors — and adapts product or engineering blog
> links cleanly when it inspects the page's actual artwork and distills the
> story down to one sharp narrative angle (`2-3` hero proof points).

### Example 1 — Kitchen Science (Editorial Cutout Collage)

**Prompt:**

> Make an animated explainer on why a dull knife actually changes how your food
> tastes, covering plant cell walls, proper slicing technique, and matching cuts
> to the pan, in a tactile paper-cutout collage style.

![Kitchen science explainer animated preview](../examples/knife-cuts-preview.gif)

![Kitchen science 6-beat storyboard](../examples/knife-cuts-storyboard.jpg)

**Output breakdown (inferred automatically by the skill):**

-   **Master specs:** `1920x1080` (`16:9`), `30 fps`, `~55 s`, `-16.0 LUFS`
    integrated, `<= -1.0 dBTP` true peak.
-   **Assets & sound:** `6` transparent Nano Banana 3 cutouts (chef's knife,
    red onion, ripe tomato, basil, carrot, garlic) with renderer-applied
    uniform cotton rims and soft cast shadows, paired with `12` procedural
    paper/kitchen micro-SFX and an upbeat acoustic instrumental underscore.
-   **Beat progression:** Hook ("Same onion, same pan, different taste?") ->
    microscopic plant cell wall comparison (crush vs. clean cut) -> slice vs.
    press physics + claw-grip diagram -> classic cuts (`Dice`, `Julienne`,
    `Chiffonade`) -> pan heat test, `2x` surface-area cube split, and garlic
    intensity scale -> four-card kitchen checklist (`Sharpen`, `Tuck`, `Glide`,
    `Match`).

### Example 2 — Nature & Physics (Illustrated Storybook Gouache)

**Prompt:**

> Make a cozy winter storybook animated explainer on why classic snowflakes
> always have six sides, starting with water molecules in a freezing cloud and
> ending with a snowflake landing on a knitted mitten.

![Snowflake science explainer animated preview](../examples/snowflake-science-preview.gif)

![Snowflake science 6-beat storyboard](../examples/snowflake-science-storyboard.jpg)

**Output breakdown (inferred automatically by the skill):**

-   **Master specs:** `1920x1080` (`16:9`), `30 fps`, `~51 s`, `-16.0 LUFS`
    integrated, `<= -1.0 dBTP` true peak.
-   **Assets & sound:** Storybook gouache winter cloud and aurora mountain
    backdrops + transparent knitted mitten cutout, combined with deterministic
    SVG hexagonal crystal branching, temperature-band fall paths, gentle
    celesta/strings underscore, and delicate crystalline chimes.
-   **Beat progression:** Freezing cloud `H2O` V-shape geometry -> molecules
    snapping around a seed -> closed 6-sided hexagon ring -> corners growing
    fastest into 6 feathery arms -> three temperature bands (`5°F`, `14°F`,
    `23°F`) producing distinct crystal shapes -> aurora sky and knitted mitten
    with arms counted `1` through `6`.

### Example 3 — Engineering / Systems (Technical Blueprint Schematic)

**Prompt:**

> Make an animated explainer on how fiber-optic cables carry light around
> corners, in a technical blueprint style.

![Fiber optics explainer animated preview](../examples/fiber-optics-preview.gif)

![Fiber optics 6-beat storyboard](../examples/fiber-optics-storyboard.jpg)

**Output breakdown (inferred automatically by the skill):**

-   **Master specs:** `1920x1080` (`16:9`), `30 fps`, `60 s`, `-16.0 LUFS`
    integrated, `<= -1.0 dBTP` true peak.
-   **Assets & sound:** `6` style-anchored Nano Banana 3 assets (archival
    Prussian-blue cyanotype paper backdrop + `5` studio-lit transparent RGBA
    optical cutaways: curved fiber strand, laser prism lens, subsea armored
    cable bundle, optical amplifier node, and ocean-network globe), paired with
    analytical SVG optics schematics, `36` blueprint/optical micro-SFX cues, an
    exposed silent tension drop before the kink-leak reveal, and a vocal-free
    instrumental underscore.
-   **Beat progression:** Hook ("How light turns corners") -> dual-index glass
    layers (`Core n = 1.48`, `Cladding n = 1.46`) -> steep escape vs. shallow
    critical-angle mirror -> curved total internal reflection bounce -> gentle
    bend vs. sharp kink light leak + armored cable protection -> multi-color
    wavelength multiplexing (`One strand, many colors`).

### Example 4 — Everyday Systems / Economics (Clean Editorial Motion Graphics)

**Prompt:**

> Explain why widening highways still creates traffic jams, in a clean modern
> editorial motion graphics style.

![Highway traffic explainer animated preview](../examples/highway-traffic-preview.gif)

![Highway traffic 6-beat storyboard](../examples/highway-traffic-storyboard.jpg)

**Output breakdown (inferred automatically by the skill):**

-   **Master specs:** `1920x1080` (`16:9`), `30 fps`, `~57 s`, `-16.0 LUFS`
    integrated, `<= -1.0 dBTP` true peak.
-   **Assets & sound:** `8` style-anchored Nano Banana 3 assets (warm mineral
    rag paper Ligne Claire highway overpass plate + walkable city skyline
    horizon plate + `6` transparent RGBA cutouts: amber/cobalt cars, commuter
    rail train, city bus, cyclist, traffic barricades), paired with Swiss
    editorial typography, zero-baseline charts, masked dashed flow arrows, `28`
    tactile editorial/transit micro-SFX cues, and a vocal-free rhythmic
    instrumental underscore.
-   **Beat progression:** Hook (4-to-6 lane widening filling back to gridlock)
    -> induced demand & latent trips shifting off transit and off-peak hours ->
    zero-baseline travel-time rebound (`38 min` -> `22 min` brief dip ->
    `38 min` rebound) -> 6-to-4 merge bottleneck and backward braking shockwave
    -> hourly capacity per lane (`2,000` cars vs. `8,000` bus vs. `40,000`
    rapid rail) -> payoff hold (`"Smarter cities move people."`).

### Example 5 — Short-Form Vertical Social (`9:16`, Risograph / Screenprint)

**Prompt:**

> Make a quick vertical explainer on why over-extracted coffee tastes bitter
> and how a coarser grind fixes it, in a bold risograph print style.

![Coffee extraction vertical explainer animated preview](../examples/coffee-extraction-preview.gif)

![Coffee extraction 4-beat vertical storyboard](../examples/coffee-extraction-storyboard.jpg)

**Output breakdown (inferred automatically by the skill):**

-   **Master specs:** `1080x1920` (`9:16` vertical), `30 fps`, `25 s`, `~62`
    spoken words, vertical social safe margins (`210 px` top, `320 px` bottom,
    `72 px` left, `130 px` right), `>= 28 px` label sizes, `-16.0 LUFS`
    integrated, `<= -1.0 dBTP` true peak.
-   **Assets & sound:** `6` style-anchored three-ink Nano Banana 3 risograph
    assets (9:16 uncoated cotton rag paper backdrop + `5` transparent RGBA
    cutouts: pour-over dripper & carafe, steaming ceramic mug, roasted beans,
    fine grind mound, coarse grind mound in espresso brown, burnt orange, and
    warm ochre), paired with animated extraction-stage bars and pore-flow
    schematics, `18` ceramic/pour/grinder micro-SFX cues, and a vocal-free
    instrumental cue resolving cleanly at `25 s`.
-   **Beat progression:** Hook ("Why coffee tastes bitter — not the beans") ->
    three dissolving flavor stages (`Acids` -> `Sugars` -> `Bitters`) -> fine
    grind (trapped water, slow flow) vs. coarse grind (open channels, clean
    flow) -> payoff hold (`"Grind coarser, stop earlier"`).

### Example 6 — Reference-Link & Brand-Style Adaptation (Any User-Provided URL)

**Prompt:**

> Turn this page (`https://example.com/projects/realtime-audio-engine`) into a
> 60-second animated explainer. Pull the visual style, colors, and the demo
> clips embedded on the page so it tells the story visually instead of reading
> off charts.

**Output breakdown (what the skill does automatically):**

-   **Visual DNA ingestion (Phase 0/1):** Captures rendered screenshots of the
    user-provided URL in headless Chromium, samples exact hex tokens from the
    page's hero artwork (ground, midtone glow, ink, semantic accents — never
    generic browser chrome), and documents lighting, material texture, and
    typography mood.
-   **Direct-URL asset pulling (strictly scoped to user-given URLs):**
    Inventories embedded demo videos, GIFs, UI screenshots, and product visuals
    published on **that exact page** (never scraping general web research
    sites), trims out player chrome and end cards, and pre-extracts moving
    clips to deterministic `30 fps` frame sequences (`assets/clips/`) so they
    play smoothly inside sleek viewports styled to the page's palette.
-   **Narrative-first craft & taste gate:** Tells the overall story rather than
    narrating benchmark tables, fills remaining beats with style-anchored
    `gemini-api image` plates (`-i "$HERO"`), and passes the Phase 5
    7-dimension Design Taste Gate (`>= 4.2/5.0`, zero dimensions `< 4`, zero
    banned anti-patterns) alongside script-blind accuracy QC.

--------------------------------------------------------------------------------

## 3. Modality Prompt Patterns

Adapt these patterns freely to match your subject and `story/design_system.md`
tokens.

### Nano Banana 3 — Opaque Full-Bleed Backdrop (`gemini-api image --background opaque`)

> `Full-frame 16:9 [Style Anchor] depicting [environment or atmospheric setting
> with clear visual depth]. Keep the [center / upper-third / left 55%] open,
> calm, and uncluttered with soft low-frequency detail so foreground diagrams
> and crisp labels read cleanly over it. No embedded text, no labels, no
> borders, and no watermarks.`

### Nano Banana 3 — Style-Anchored Transparent RGBA Cutout (`gemini-api image --background transparent -i <ref>`)

> `Matching the exact medium, brush texture, color temperature, and top-left
> lighting of the reference image: an isolated [single hero object or prop],
> cleanly framed in full with generous transparent padding around every edge.
> Crisp natural silhouette, zero white outline, zero sticker border, zero outer
> glow, zero cast or drop shadow, and no text. Isolated on a completely
> transparent background, RGBA PNG.`

### Nano Banana 3 — Object Segmentation & Layer Decomposition

-   **Object segmentation:** Pass an existing photo or illustration via `-i`
    alongside a short extraction prompt (`"Extract only the [subject] cleanly
    along its natural silhouette onto a transparent background, preserving fine
    edges and removing the background completely"`) with `--background
    transparent --output-mime-type image/png`.
-   **Layer decomposition:** When splitting one rich illustration into `3-6`
    stacked parallax layers (`sky`, `midground`, `hero`, `foreground`), omit
    `--background` and pass `--output-mime-type image/png --thinking-level
    high` so the base backdrop stays opaque while upper layers carry native
    alpha transparency.

### Gemini 3.8 Flash TTS — `gemini-api tts --style` & Verbatim Transcript

Keep `story/narration.txt` **strictly verbatim** (only spoken words plus
optional momentary cues like `<short pause>`), and place sustained delivery
direction exclusively in `--style` (which sets `speech_metadata.style`):

-   **Editorial explainer:** `"Warm, curious, conversational science-magazine
    narrator; crisp articulation, steady natural rhythm around 160 words per
    minute, subtle smile on surprising reveals, crisp pause before the final
    takeaway."` *(Avoid vague slow adjectives like `"unhurried"` — they can
    drag delivery to ~115 WPM.)*
-   **Illustrated storybook:** `"Gentle, expressive, wonder-filled storyteller;
    clear diction, warm cadence around 145 words per minute, light enthusiasm on
    visual transformations, calm cozy landing on the closing sentence."`
-   **Crisp technical / engineering:** `"Clear, authoritative, approachable
    engineering presenter; steady pacing around 155 words per minute, crisp
    consonants on technical terms, confident pause at each mechanism reveal."`

### Lyria 4 — Instrumental Underscore

Always forbid vocals explicitly, describe desired instruments strictly in
positive terms (never name forbidden instruments like `"no guitar"` — Lyria may
generate them), and ask for midrange clarity and a clean ending:

> `Purely instrumental [target duration, e.g. 60-second] [genre & mood, e.g.
> playful acoustic chamber-folk / minimal pulsing marimba and warm synth]
> underscore at [BPM, e.g. 108 BPM]. Featuring [2-3 specific instruments, e.g.
> plucked acoustic guitar, soft brushed snare, warm upright bass] with an open
> midrange so spoken narration sits clearly on top. Build gently through the
> middle section and resolve cleanly onto a final held chord in the last three
> seconds. Strictly no vocals, no singing, no humming, no chanting, no lyrics,
> and no spoken words.`

--------------------------------------------------------------------------------

## 4. Quick Troubleshooting

| Symptom | Fix |
| :--- | :--- |
| Middle beats feel like a flat PowerPoint or SaaS bento slide deck | Audit against [design-taste-rubric.md](./design-taste-rubric.md): generate `4-7` style-anchored plates and transparent RGBA cutouts chained via `-i "$HERO"` across opening, middle, and closing beats, and remove generic card boxes or orphan line icons. |
| Video from a blog/product URL looks nothing like the source page's aesthetic | Visually capture the page first in headless Chromium, sample hexes directly from its hero artwork (not browser chrome), and verify the generated style-anchor plate side-by-side before building scenes. |
| Outgoing headline ghosts behind the incoming beat's title, or a cutout vanishes ahead of a wipe | Give outgoing **text/headers** an explicit `exitAt` / `exitDur` finishing before incoming titles enter, keep physical cutouts at `opacity=1` until an opaque wipe covers them, and give `clipPath`-wiped incoming groups an opaque backdrop. |
| Strictly horizontal/vertical glowing SVG line vanishes, centered `<image>` feather mask clips to one quadrant, or a scrim gets a hard dark oval rim | Use `filterUnits="userSpaceOnUse"` (or dual strokes) on zero-height `<line>`/`<path>` glows; set `maskUnits="objectBoundingBox" maskContentUnits="objectBoundingBox"` on centered `<image>` feather masks; apply `feDropShadow` strictly to `<text>`, never a `<g>` wrapping a radial-gradient scrim. |
| Vertical paper-texture seam appears during pans, or labels shrink below the `22 px` (`28 px` on `9:16`) floor | Use one overscaled drifting backdrop sheet (e.g. `2240x1260` on `1080p`) instead of tiled textures, keep labels outside `transform: scale(...)` shrink animations, and check a pre-render safe-margin overlay (`x <= 940` right cushion on `9:16`). |
| Cutout cast shadows clip sharply on wide or flat shapes (knives, rulers, branches) | Expand the SVG `<filter>` bounds well past `±15%` (e.g. `y="-85%" height="280%"` for wide shapes, `x="-40%" width="180%"` for tall thin shapes) or switch to pixel-padded `filterUnits="userSpaceOnUse"`. |
| Dynamic SVG label pills have uneven left/right padding or clipped glyphs | Explicitly `await document.fonts.load(...)` for every active family and weight before running `getBBox()`, and align text with `text-anchor="middle"` inside the computed pill center. |
| `ffprobe` shows `unknown` for `color_primaries` or `color_transfer` | Keep all three in the `ffmpeg` command: `setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709` in `-vf`, `-bsf:v h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1`, and `-movflags +faststart+write_colr`. |
| TTS speaks stage directions aloud, mispronounces a term, or drags far over target duration | Remove all non-spoken directions from `story/narration.txt`, specify explicit crisp WPM in `--style` (avoid `"unhurried"`), and run the pre-render `gemini-api transcribe --format text --no-speakers --no-timestamps` check before rendering. |
| On-screen cues or pause drops drift out of sync with speech on `50 s+` cuts | Run `gemini-api transcribe -i audio/narration.wav --format json --no-speakers` and snap major beat transitions and pause drops to real silence gaps (`>= 0.25-0.30 s`) in a `10-20 ms` narration RMS envelope (`audio/narration_envelope.json`). |
| Lyria generates unwanted instruments, subtle vocals, or cuts off abruptly at the end | Describe desired instruments strictly in positive terms (never name forbidden instruments like `"no acoustic guitar"`), keep `"strictly no vocals, no singing, no humming, no chanting"`, audit a compact MP3 with `gemini-api analyze`, and use `1 s` RMS inspection (`--music-offset` / `--resume-offset`) to land the resolving chord on the closing hold. |
| Headless Chrome hangs mid-render on a capture tab | Set a bounded Puppeteer `protocolTimeout` (`45_000 ms`), wrap `Page.captureScreenshot` in a `~20 s` per-frame timeout watchdog that closes and reopens the stalled tab, re-wait for `window.__SCENE_READY__`, retries the frame, and atomically renames the temp MP4 only on `ffmpeg` exit `0`. |
| Blind QC flags a half-finished number or a phantom hyphen that is not in the video | Keep headline stat reveals crisp instead of slow multi-second count-ups (so `~1 fps` sampling sees settled figures), and verify apparent hyphens against middle dots (`·`) or architectural caliper rules on extracted full-resolution `.png` frames before editing. |
