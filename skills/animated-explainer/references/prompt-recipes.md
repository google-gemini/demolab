# Prompt Recipes, Style Anchors & Quick Troubleshooting

Keep every prompt — whether the top-level video brief, a Nano Banana 3 asset
request, a Gemini TTS style note, or a Lyria 4 music cue — **short, concrete,
and structurally clear**. Lock one visual direction and focal angle first so
visuals, typography, voiceover, and underscore serve a single cohesive story.

--------------------------------------------------------------------------------

## 1. Style Anchor Examples (Match the Medium to the Subject)

Derive a 1-sentence **Style Anchor** naming medium, surface texture, palette,
and light direction directly from the brief or any user-provided reference
images. The six anchors below are **illustrative examples of how to distill a
Style Anchor**, not a preset menu or rigid template:

-   **Editorial Cutout Collage:** `"tactile archival paper-cutout illustration
    on warm rag cream cardstock, crisp gouache-painted culinary props, warm
    top-left studio light, charcoal ink accents, and muted vermilion and slate
    print highlights"`
-   **Illustrated Storybook Gouache:** `"cozy hand-painted winter storybook
    gouache illustration in deep midnight indigo and frost blue with soft
    painterly brush texture, warm lantern-gold glows, and delicate snow
    highlights"`
-   **Clean Vector Motion Graphics:** `"crisp Swiss-modernist flat vector
    editorial illustration on cool gallery off-white, sharp geometric silhouettes,
    deep graphite ink, signal cobalt and amber accents, and zero gradients"`
-   **Technical Blueprint Schematic:** `"precision engineering drafting
    schematic on deep cyanotype slate with chalk-white orthographic linework,
    fine coordinate tick marks, and luminous cyan and coral signal highlights"`
-   **2.5D Layered Photo / Mixed Media:** `"clean contemporary studio
    photography composited over matte charcoal slate with soft directional rim
    light, crisp masked depth planes, and understated hairline callouts"`
-   **Risograph / Screenprint:** `"bold two-tone risograph print illustration on
    uncoated warm cotton stock with subtle halftone dot grain, slight ink
    overprint texture, espresso brown, burnt orange, and cream"`

--------------------------------------------------------------------------------

## 2. Generic Example Prompts and Visual Outputs

> **Topic Fit:** This workflow shines brightest on generalized conceptual,
> science, craft, history, everyday systems, and story-driven topics with clear
> physical or spatial visual metaphors. Dense, metric-heavy product launch blogs
> or long specification tables are usually served more naturally by static
> visual reports or slide decks unless distilled into a single narrative angle.

### Example 1 — Kitchen Science (Editorial Cutout Collage)

**Prompt:**

> Create a 55-second 16:9 animated explainer titled "Why Your Knife Changes
> Flavor" in an editorial cutout collage style on warm rag paper. Explain why a
> dull blade crushes plant cell walls (browning herbs, losing juice, releasing
> sharp onion gases), why slicing with a claw grip beats pressing straight down,
> how matching cuts (dice, julienne, chiffonade) control pan heat, surface area,
> and garlic intensity, and close on a four-step kitchen checklist.

![Kitchen science explainer animated preview](../examples/knife-cuts-preview.gif)

![Kitchen science 6-beat storyboard](../examples/knife-cuts-storyboard.jpg)

**Output breakdown:**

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

> Create a 50-second 16:9 animated explainer titled "Why Classic Snowflakes
> Always Have Six Sides" in a cozy hand-painted winter storybook gouache style.
> Start inside a freezing cloud with V-shaped water molecules (`H2O`), show six
> molecules snapping into a flat hexagonal ring, animate six feathery arms
> branching fastest from the six corners, show how different temperature layers
> along a falling crystal's zigzag path create dendrites, plates, and lacy ferns,
> and finish with a six-pointed snowflake landing on a knitted winter mitten.

![Snowflake science 6-beat storyboard](../examples/snowflake-science-storyboard.jpg)

**Output breakdown:**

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

> Create a 60-second 16:9 animated explainer titled "How Fiber-Optic Cables
> Carry Light Around Corners" in a deep cyanotype technical blueprint schematic
> style. Show an exploded cross-section of glass core and lower-index cladding,
> demonstrate critical angle and total internal reflection as a laser pulse
> bounces cleanly through a curved cable, contrast clean bending against a
> too-tight kink where light leaks out, and finish by showing multiplexed color
> wavelengths sharing one hair-thin strand.

-   **Style anchor:** Cyanotype drafting ground (`#0F2537`), chalk-white
    orthographic strokes (`#F4F7FA`), luminous cyan (`#38D9F5`) and coral
    (`#FF6B4A`) beam accents, monospace coordinate labels.
-   **Visual beats:** Cross-section reveal -> refractive index step -> animated
    angle-of-incidence sweep past the critical angle -> curved-cable reflection
    vs. tight-bend light leak -> wavelength-division multiplexing diagram.
-   **SFX & music feel:** Subtle caliper ticks, soft relay clicks, crisp optical
    pings, and a steady, minimal marimba-and-synth pulse at `~104 BPM`.

### Example 4 — Everyday Systems / Economics (Clean Vector Motion Graphics)

**Prompt:**

> Create a 55-second 16:9 animated explainer titled "Why Adding Highway Lanes
> Still Creates Traffic Jams" in a crisp Swiss-modernist flat vector motion
> graphics style. Open on a choked four-lane highway widening to six lanes,
> explain induced demand as off-peak drivers and transit riders shift back onto
> the faster road, plot travel time before and after expansion on a clean
> zero-baseline chart, show bottleneck merge physics where lanes narrow again,
> and close on moving people instead of cars.

-   **Style anchor:** Gallery off-white ground (`#F6F5F1`), graphite ink
    (`#1A1D21`), signal cobalt (`#1D5BD6`) and amber (`#E08A1E`) traffic flows.
-   **Diagram discipline:** Start every travel-time and vehicle-throughput axis
    at zero, reveal dashed flow arrows with SVG `<mask>` strokes (never crawling
    dashes), and keep on-screen labels to `1-4` words (`Induced Demand`,
    `Latent Trips`, `Merge Bottleneck`).
-   **Voice & music feel:** Curious, crisp editorial narrator (`~160 WPM`) over
    a rhythmic pizzicato-and-brush-percussion instrumental track.

### Example 5 — Short-Form Vertical Social (`9:16`, `25 s`, Risograph / Screenprint)

**Prompt:**

> Create a 25-second 9:16 vertical animated explainer (`1080x1920`, `30 fps`)
> titled "Why Over-Extracted Coffee Tastes Bitter" in a bold two-tone risograph
> screenprint style (espresso brown, burnt orange, warm cream). Keep narration
> tight (~60 words), keep all text inside vertical safe margins (`210 px` top,
> `320 px` bottom, `130 px` right), show acids, sugars, and bitter compounds
> dissolving in order during a pour-over brew, and close with a one-line grind
> fix.

-   **Vertical pacing:** `~60-65` spoken words (`~2.5 words/s`), `3` bold visual
    beats (compound extraction timeline -> fine vs. coarse grind surface-area
    swap -> `"Grind coarser, stop earlier"` payoff hold).
-   **Audio:** Use `lyria-3-clip-preview` (or trim a `lyria-4` phrase to a clean
    resolving chord) plus subtle ceramic cup and pour micro-SFX.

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
    narrator; crisp articulation, natural rhythm around 160 words per minute,
    subtle smile on surprising reveals, unhurried pause before the final
    takeaway."`
-   **Illustrated storybook:** `"Gentle, expressive, wonder-filled storyteller;
    clear diction, warm cadence around 145 words per minute, light enthusiasm on
    visual transformations, calm cozy landing on the closing sentence."`
-   **Crisp technical / engineering:** `"Clear, authoritative, approachable
    engineering presenter; steady pacing around 155 words per minute, crisp
    consonants on technical terms, confident pause at each mechanism reveal."`

### Lyria 4 — Instrumental Underscore

Always forbid vocals explicitly and ask for midrange clarity and a clean ending:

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
| Cutout cast shadows clip sharply on wide or flat shapes (knives, rulers, branches) | Expand the SVG `<filter>` bounds well past `±15%` (e.g. `y="-85%" height="280%"` for wide shapes, `x="-40%" width="180%"` for tall thin shapes) or switch to pixel-padded `filterUnits="userSpaceOnUse"`. |
| Dynamic SVG label pills have uneven left/right padding or clipped glyphs | Explicitly `await document.fonts.load(...)` for every active family and weight before running `getBBox()`, and align text with `text-anchor="middle"` inside the computed pill center. |
| `ffprobe` shows `unknown` for `color_primaries` or `color_transfer` | Keep all three in the `ffmpeg` command: `setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709` in `-vf`, `-bsf:v h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1`, and `-movflags +faststart+write_colr`. |
| TTS mispronounces a term or speaks stage directions aloud | Remove all non-spoken directions from `story/narration.txt` (move tone to `--style`), run the pre-render `gemini-api transcribe --format text --no-speakers --no-timestamps` check before rendering, and respell tricky proper nouns phonetically if needed. |
| On-screen cues drift out of sync with speech on `50 s+` cuts | Use `gemini-api transcribe -i audio/narration.wav --format json --no-speakers` (`gemini-transcribe-1` default). If falling back to a general multimodal model, detect speech islands from a `10-20 ms` RMS energy envelope and snap phrase boundaries piecewise. |
| Lyria track has subtle humming/vocals or cuts off abruptly at the end | Include `"strictly no vocals, no singing, no humming, no chanting"` in `audio/music_prompt.txt`, audit a compact MP3 with `gemini-api analyze`, and inspect the `1 s` RMS profile to align the track's resolving chord into the closing hold (or refine stems via `--previous-interaction-id`). |
| Headless Chrome hangs mid-render on a capture tab | Set a bounded Puppeteer `protocolTimeout` (`45_000 ms`), wrap `Page.captureScreenshot` in a `~20 s` per-frame timeout watchdog that closes and reopens the stalled tab, re-waits for `window.__SCENE_READY__`, retries the frame, and atomically renames the temp MP4 only on `ffmpeg` exit `0`. |
| Blind QC flags a half-finished number or a phantom hyphen that is not in the video | Remember multimodal video sampling runs around `~1 fps` and can catch animated count-ups mid-ease or normalize middle dots (`·`) and spaced compounds into hyphens. Extract full-resolution `.png` keyframes at settled timestamps and verify visually before editing the stage. |
