---
name: animated-explainer
description: >-
  Builds animated explainer videos for any topic, visual style, duration, and
  aspect ratio using a deterministic HTML/SVG/Canvas stage, Gemini TTS
  narration, word-level alignment, Lyria instrumental music, procedural
  micro-SFX, and script-blind multimodal video QC. Use when creating or
  iterating on an animated explainer video from scratch.
license: Apache-2.0
metadata:
  author: Google Gemini
  origin: gemini-original
  version: "1.0.0"
---

# Animated Explainer

Build crisp, engaging animated explainer videos tailored to any prompt — from
science and product walkthroughs to history, data stories, and original
narratives. Render every frame deterministically in headless Chromium from a
single HTML/SVG/Canvas stage, lock motion and sound to word-level speech
timings, and verify the finished MP4 with a fresh script-blind multimodal
review.

## Defaults and Brief Parsing

Start building autonomously with sensible defaults inferred from the prompt.
Only pause to ask the user when a required credential or a referenced source
file is missing, or when a genuinely high-impact constraint is contradictory.

| Setting | Default (when unspecified) | Supported range |
| :--- | :--- | :--- |
| **Duration** | `45-60 s` | `15 s` teaser up to `3 min` deep dive |
| **Spoken words** | `120-150` words (`~150-170 WPM` incl. pauses) | Scale ~`2.4-2.8` words per second (e.g. `40-75` for `15-30 s`, `210-310` for `90-120 s`, `320-480` for `2-3 min`) |
| **Format** | `1920x1080` (`16:9`), `30 fps` | `9:16`, `1:1`, `4:5`, `4K` (`3840x2160`), or `60 fps` |
| **Visual style** | Derived from subject and audience | Any cohesive style (cutout collage, clean vector, illustrated, blueprint, 2.5D photo/UI, procedural Canvas/3D) |
| **Asset sources** | Best fit for the brief | User-supplied, Gemini-generated, procedural, and optional archival/licensed media |
| **Narration** | Single-speaker Gemini TTS | Single-speaker, multi-speaker dialogue, or voiceover-free (music + kinetic type) |
| **Underscore** | Lyria instrumental, ducked under speech | Mood/tempo matched to topic, or omitted on request |
| **Captions** | Off (rely on concise on-screen beats) | Optional burned-in captions synced to `word_timings.json` |

## Execution Mode and Workspace Layout

Organize work into five roles with disjoint folders and isolated Python virtual
environments (`assets/.venv` and `audio/.venv`) so installs never collide. See
[references/roles-and-workflow.md](./references/roles-and-workflow.md) for the
ownership matrix, handoff order, and starter brief checklists.

-   **Multi-agent team or swarm (if available):** Act as coordinator. Spawn
    `writer`, `visuals`, `sound`, and `animator` in parallel against the
    disjoint folders below, then spawn `qc` **fresh** only after the first MP4
    renders.
-   **Parallel subagents (if available):** Launch the same four independent
    tracks concurrently, relay completed outputs between phases, and invoke a
    fresh subagent for `qc`.
-   **Single-agent fallback (or quick `15-30 s` cuts):** Run Phases 0 through 5
    sequentially in the same folder layout. Keep the Phase 5 Gemini video QC
    call strictly isolated by uploading only the MP4 with zero script or
    research text attached.

Create the project in its own dedicated directory (not cluttering an unrelated
repo, and keeping `.env*`, `.venv/`, and `node_modules/` out of version
control):

```text
project/
├── story/          # writer   - research.md (if needed), design_system.md, script.md
├── assets/         # visuals  - .venv/, raw/, processed/, qa_previews/, tools/, manifest.json
├── SOURCES.md      # visuals  - provenance/citations log (when external or cited sources are used)
├── audio/          # sound    - .venv/, scripts/, sfx/, narration.wav, word_timings.json, music.wav, master_mix.wav
├── render/         # animator - package.json, src/{capture.mjs,server.mjs,main.html,main.js,engine/}, previews/, sfx_cues.json
├── output/         # animator - <slug>.mp4 (final master)
└── qc/             # qc       - blind_gemini_qc.py, blind_gemini_output.md, frames/, report.md
```

## Core Guardrails

1.  **Official Public Gemini APIs and Secret Hygiene:** Use `google-genai`
    (Python) or `@google/genai` (JS/TS) with the Interactions API
    (`client.interactions.create`). Read `GEMINI_API_KEY` (or `GOOGLE_API_KEY`)
    from the environment or a local `.env.local` / `.env` file. Never print,
    log, pass in CLI flags, or commit API keys. Check live docs
    (`https://aistudio.google.com/docs/latest-model.md`,
    `https://aistudio.google.com/llms.txt`, `gemini-api-dev`, or
    `https://gemini-api-docs-mcp.dev`) before locking model IDs, and pin
    `v1beta` for TTS, Lyria, transcription, and transparent image generation.
2.  **One Cohesive Visual Direction:** Commit to a single visual language,
    disciplined palette (ground, surface, ink, and `1-3` accents with strong
    readability contrast), and `1-2` primary bundled offline fonts (plus an
    optional mono font for technical or numeric metadata). Never blend clashing
    aesthetics mid-video, and never fall back automatically to warm beige paper
    collage or dark neon when the topic calls for something else.
3.  **Flexible, Honest Visual Sourcing:** Do not restrict general explainers to
    public-domain or CC0 media. Mix user-supplied files, Gemini-generated art,
    procedural SVG/Canvas visuals, and external media to fit the prompt. When a
    prompt explicitly asks for archival or public-domain-only visuals, enforce
    strict verified PD/CC0 sourcing. Regardless of mode, avoid watermarked
    media, respect licenses on external files, and never disguise a generated
    illustration or unrelated proxy photo as a verified real-world historical
    artifact.
4.  **Seamless Narration:** Synthesize the entire narration (single-speaker or
    multi-speaker) in **one continuous Gemini TTS pass** so timbre, pace, and
    room tone never jump between lines.
5.  **Deterministic Frames and Restraint on Screen:** Drive every frame from a
    pure `window.renderAt(timeSec)` function with zero wall-clock drift. Keep
    on-screen copy to punchy `1-5 word` beats and put citations or provenance
    in `SOURCES.md` rather than tiny defensive disclaimers.
6.  **Safe Media Inspection:** Never load raw MP4, MOV, WAV, or MP3 files
    directly as inline context or plain text (they quickly exhaust per-request
    media budgets). Extract `.png` frames with `ffmpeg` and inspect downscaled
    contact sheets plus targeted full-resolution crops, audit music with a
    compact MP3 via Gemini audio understanding, and upload the MP4 via the
    Gemini Files API for full video review.

## Phase 0 - Preflight Check

In one read-only shell command, confirm installed binaries (`python3`, `uv` or
`python3 -m venv`, `node`, `npm`, `ffmpeg`, `ffprobe`, and local
Chrome/Chromium) and verify that `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) is
exported in the environment or declared in `.env.local` / `.env` (print key
names only, never values). If the key is missing and the video needs Gemini
APIs, stop and ask the user to set it before generating media.

## Phase 1 - Research, Design System, and Script (`writer` -> `story/`)

1.  **`story/research.md` (when grounded in facts or source docs):** Verify
    dates, numbers, names, causal mechanisms, and verbatim quotes from primary
    sources or user-provided docs/repos. Find **one clear focal angle** (a
    surprising mechanism, twist, tension, or payoff) instead of summarizing an
    encyclopedia. Watch the chronology trap: separate *invention* from
    *widespread adoption* (e.g., "before cars were common", not "before cars
    existed"). Skip external research for purely fictional or prompt-contained
    concepts, and write a brief premise note instead.
2.  **`story/design_system.md`:** Lock one visual direction tailored to the
    subject, including exact canvas size, aspect ratio, `fps`, safe margins,
    color tokens, `@fontsource/*` (or local) font pairing, motion grammar
    (continuous world canvas, match cuts, wipes, or stepped texture), and
    sound/SFX mood. See
    [references/design-and-rendering.md](./references/design-and-rendering.md)
    and [references/prompt-recipes.md](./references/prompt-recipes.md) for style
    anchor examples and prompt patterns.
3.  **`story/script.md`:**
    -   **Clean `NARRATION_TEXT` block:** Strictly verbatim spoken text with
        zero inline stage directions or speaker labels (expand years, symbols,
        and tricky abbreviations when counting words). For multi-speaker
        scripts, label each turn separately for structured `speech_metadata`
        annotations. For voiceover-free videos, write a timed beat sheet
        instead.
    -   **Structure and tone:** Hook within the first `3 seconds`, link beats
        with cause and friction (*"but / therefore"*, not *"and then"*), match
        the prompt's tone (playful, crisp, inquisitive, cinematic, or
        instructional), leave at least one deliberate **breathing-room beat**
        (pause, reveal, or optional music drop), and close on a crisp payoff
        with a `1-2 s` ending hold.
    -   **Pronunciation notes:** Phonetic hints for proper nouns, acronyms, and
        non-English terms, plus a custom vocabulary list for transcription.
    -   **Beat-by-beat storyboard and `ASSET_WISHLIST`:** For each asset, list
        its `id`, `source_mode` (`user`, `generated`, `procedural`, or
        `external`), `stage_role` (`cutout`, `plate`, `clipping`, `diagram`, or
        `ui`), aspect ratio, exact subject, and any required anchor keypoints.

## Phase 2 - Visual Assets and Cutout Prep (`visuals` -> `assets/`, optional `SOURCES.md`)

Start in parallel with Phase 1 by creating `assets/.venv` (with `pillow`,
`numpy`, and `scipy` / `opencv-python-headless` as needed) and inspecting any
user-supplied files, then fulfill `ASSET_WISHLIST`.

1.  **Source by `source_mode`:**
    -   `user`: Copy or convert provided logos, screenshots, photos, or SVGs
        without distorting aspect ratios or cropping critical text.
    -   `generated`: Use `gemini-nano-banana-3` on `v1beta` (native RGBA
        transparency for isolated cutouts/props, opaque for full-bleed plates,
        or object segmentation / layer decomposition for parallax). Establish a
        **style anchor** from the first approved hero image and pass it as a
        reference to subsequent calls so palette, lighting, and line weight
        stay consistent. Ask for **zero baked outlines, zero drop shadows, and
        zero unintended embedded text** on isolated props (see
        [references/prompt-recipes.md](./references/prompt-recipes.md) for
        copy-adaptable prompt templates and troubleshooting).
    -   `procedural`: Hand off pure SVG diagrams, animated charts, icons, and
        Canvas/WebGL visuals to `animator` (or pre-render crisp accurate
        reference maps when real geography matters; see
        [references/design-and-rendering.md](./references/design-and-rendering.md)).
    -   `external` *(optional)*: Fetch clean, watermark-free media with
        verified licensing (strictly PD/CC0 when requested). Log source page
        URL, direct URL, creator, date, and license in `SOURCES.md`, and verify
        live HTTP `200`. Match exact era/model-year details for historical
        references and label period proxies honestly.
2.  **Visuals-to-Animator Contract:**
    -   `cutout` / isolated props: tight-cropped RGBA PNGs with transparent
        backgrounds and **no baked rims or drop shadows** (the renderer applies
        uniform screen-space rims, shadows, and color grading so mixed-size
        assets stay visually consistent).
    -   `plate` / `clipping` / `ui`: borderless, properly trimmed assets sized
        at or above their largest rendered pixel dimension (avoid upscaling).
    -   **Natural silhouettes:** Segment people, characters, and objects along
        real contours (hair, hats, shoulders, limbs, edges) — never lazy
        oval/"egg" crops.
    -   **Orientation:** Never mirror maps, UI screenshots, asymmetric iconic
        landmarks, or images containing text. Only mirror strictly text-free
        profiles when needed to match motion direction, and record mirrored
        files in `assets/manifest.json` (and `SOURCES.md` if external).
    -   **Side-by-side QA:** Preview every isolated cutout next to its raw
        source on a contrasting matte (`assets/qa_previews/`). Confirm thin
        structures (spokes, wires, glasses, stems, antennae) survived intact
        with no stray speckles or background halos.
3.  **Write `assets/manifest.json`** recording `id`, `path`, `source_mode`,
    `stage_role`, `width`, `height`, `aspect_ratio`, `content_bbox`,
    `has_alpha`, `facing`, `mirrored`, and normalized `(x, y)` `landmarks` for
    pins, arrows, and callout targets. Write `SOURCES.md` whenever external
    media, factual citations, or attribution-required assets are used.

## Phase 3 - Narration, Music, and Sound Design (`sound` -> `audio/`)

See [references/audio-and-qc.md](./references/audio-and-qc.md) for verified
API snippets, `v1beta` setup, gain defaults, and mastering rules. Start in
parallel with Phase 1 by checking live model IDs, setting up `audio/.venv`, and
building base micro-SFX.

1.  **Narration (`audio/narration.wav`):** Generate the full script in one
    `client.interactions.create` call with `gemini-3.8-flash-tts` (putting tone
    and pace in `speech_metadata.style` and momentary cues like `<short pause>`
    inline). Resample to `48 kHz` mono 24-bit PCM, gently gate loud inhales
    inside long inter-beat pauses (`< -60 dBFS`), and run a quick pre-render
    transcript/pronunciation audit before cueing or rendering to catch garbled
    words or echoed style text early. Skip if voiceover-free.
2.  **Word-level alignment (`audio/word_timings.json`):** Align every spoken
    word with `gemini-transcribe-1` in `verbatim` mode using
    `timestamp_granularities: ["word"]` (pass `custom_vocabulary` for tricky
    names/terms; if falling back to a general multimodal model, snap phrase
    boundaries piecewise against the `10-20 ms` RMS speech envelope to remove
    cumulative drift). Verify timestamps on beat transitions, reveals, and pause
    windows.
3.  **Instrumental underscore (`audio/music.wav`):** Generate an instrumental
    track matching the mood, tempo, and duration with `lyria-4` (or `lyria-3.5`
    / `lyria-3-clip-preview` for image-seeded or short `30 s` cuts; skip if
    omitted). Resample or export as `48 kHz` stereo, inspect the returned song
    plan, and **audit with Gemini audio understanding** to verify zero
    accidental vocals, humming, or awkward dead air.
4.  **Style-matched micro-SFX (`audio/sfx/*.wav`):** Synthesize restrained,
    `48 kHz` stereo foley locally in Python (`numpy`/`scipy`) matched to the
    chosen visual direction (paper/tape for collage, soft clicks/pops/whooshes
    for vector/UI, graphite/ink for hand-drawn, ticks/relays for blueprint).
    Keep SFX subtle and tactile, never cartoonish.
5.  **Master mix (`audio/master_mix.wav`):** Once `animator` exports
    `render/sfx_cues.json`, combine narration, look-ahead ducked music (gentle
    midrange pocket EQ carve plus any scripted pause drop/swell and clean
    ending button), and frame-locked SFX at **`-16.0 LUFS` integrated (±0.5),
    true peak `≤ -1.0 dBTP`**.

## Phase 4 - Deterministic Stage Engine and Mastering (`animator` -> `render/`, `output/`)

See [references/design-and-rendering.md](./references/design-and-rendering.md)
for capture architecture, SVG math, and `ffmpeg` flags. Start in parallel with
Phase 1 by initializing `render/` and passing a `1.0 s` smoke-test MP4 at the
target resolution and `fps`.

1.  **Offline fonts and deterministic server:** Bundle fonts with
    `@fontsource/*` (or local font files) and serve the workspace from a local
    `127.0.0.1` Node HTTP server with path-traversal protection. Explicitly
    call `document.fonts.load(...)` for every required weight/family alongside
    `document.fonts.ready` and image decoding before measuring SVG pills or
    setting `window.__SCENE_READY__ = true`.
2.  **Pure `window.renderAt(timeSec)` engine:** Stage beats on one continuous
    2D/2.5D world canvas with parallax layers, or use purposeful match cuts,
    masked wipes, and camera moves when the topic spans distinct worlds. Never
    rely on `requestAnimationFrame`, `Date.now()`, or unseeded `Math.random()`
    — make Canvas 2D, particles, textures, and lightweight WebGL strictly
    deterministic functions of `timeSec` (using seeded PRNGs and fixed-step
    advancement if stateful).
3.  **Graphic Precision Rules:**
    -   **Tangent-locked SVG arrowheads:** Compute tip coordinates and angle
        from path geometry (`getPointAtLength` or Bézier tangent) — never
        hardcode `angleDeg` or `rotate(...)` on curved arrows.
    -   **Clean animated dashes:** Keep true `stroke-dasharray` on the visible
        stroke and animate a separate solid white `<mask>` stroke via
        `stroke-dashoffset` so dashes do not crawl.
    -   **Zero-overlap background watermarks:** Give every oversized background
        date, numeral, or word an explicit `exitAt` / `exitDur` finishing
        before the next beat's backdrop enters view.
    -   **Orientation-paired diagrams:** When an asset's `facing` flips, update
        paired schematics and retarget pointer arrows to the new
        `manifest.json` keypoints.
    -   **Readable, minimal typography:** Place bold `1-5 word` labels in calm
        negative space or crisp pills/cards inside safe margins (`>= 22 px` on
        `1080p`, scaled proportionally for `4K` or `9:16`). If burned-in
        captions are requested, derive them directly from `word_timings.json`
        and keep them clear of lower-third labels.
    -   **Non-destructive CLI overrides:** Expose `--out`, `--audio`,
        `--stills`, `--export-cues`, and per-slot asset/layout override flags
        in `capture.mjs` so revision exports never overwrite existing masters.
4.  **Capture and mux:** Export `render/sfx_cues.json` for `sound` to build
    `audio/master_mix.wav`, then render exact frames `i / fps` via parallel
    headless Chrome pages (`puppeteer-core`) with a `~20 s` per-frame
    screenshot watchdog and tab-reopen retry. Pipe PNGs strictly in order into
    `ffmpeg` (`libx264`, CRF `17`, `yuv420p`, explicit `bt709`/`tv` VUI tags
    via `setparams` and `h264_metadata`, `48 kHz` stereo AAC, `+faststart`),
    writing to a temporary file and atomically renaming on exit `0`.

## Phase 5 - Blind QC and Revision Protocol (`qc` -> `qc/`)

1.  **Fresh Script-Blind Audit:** After the first render, run
    `qc/blind_gemini_qc.py` uploading **only** the rendered MP4 via the Gemini
    Files API (prompt template in
    [references/audio-and-qc.md](./references/audio-and-qc.md)). Never attach
    `script.md`, `research.md`, or `SOURCES.md`.
2.  **Pixel Verification (Filter False Positives):** Multimodal models catch
    real defects and occasionally hallucinate issues (for instance, `~1 fps`
    sampling catching animated numbers mid-count-up, normalizing middle dots
    `·` or spaced compounds into hyphens, or claiming a real plate is
    AI-generated). Extract full-resolution `.png` keyframes at settled
    timestamps with `ffmpeg`, review via downscaled contact sheets plus zoomed
    crops for flagged spots, and inspect directly before acting on any flag.
3.  **Technical and Provenance Gates:**
    -   `ffprobe -count_frames`: exact target resolution, CFR `fps`, duration
        inside target window, `yuv420p`, explicit `bt709`/`tv`, `+faststart`.
    -   `ffmpeg ebur128`: integrated loudness `~ -16.0 LUFS` (±0.5), true peak
        `≤ -1.0 dBTP` (when audio is present).
    -   Live HTTP `200` check for every external URL in `SOURCES.md` (when
        present).
4.  **Iterate Until 0 Blockers:** Route verified defects to the owning role,
    re-render/re-check affected beats, spot-check key `.png` frames, and log
    every before/after fix in `qc/report.md`.
5.  **Post-Delivery Edits:** When a user edits text that is also spoken aloud,
    confirm whether to update **on-screen only** (keeps existing beat timings
    intact) or run a **full TTS re-record** (shifts timings slightly). Keep
    untouched masters intact using `--out` (e.g., `<slug>_v2.mp4`).

## Things to Avoid

-   **Ken Burns slideshows:** Slowly zooming static still images with plain
    cross-fades instead of staged, word-timed motion.
-   **One-size-fits-all beige collage:** Forcing warm paper cutouts onto a
    modern software, biotech, or sci-fi brief when another aesthetic fits
    better.
-   **Style drift across generated assets:** Generating isolated images without
    a shared style anchor reference, or baking outlines and shadows into raw
    PNGs.
-   **Unverified external proof:** Presenting generated art or a later-era
    proxy image as a specific real archival document or photo.
-   **Spliced TTS takes or missing `v1beta`:** Calling TTS sentence-by-sentence
    or forgetting `api_version="v1beta"` on `google-genai >= 3.0.0`.
-   **Unchecked Lyria vocals:** Skipping the Gemini audio audit and shipping
    hidden humming or lyrics underneath narration.
-   **Wall-clock animation drift:** Using `requestAnimationFrame`, CSS
    real-time timers, or unseeded `Math.random()` across parallel Chrome tabs.
-   **Unverified QC flags or `.jpg` dumps:** Rebuilding scenes without opening
    extracted `.png` frames, opening raw `.wav`/`.mp3`/`.mp4` files inline, or
    exporting `.jpg` with default `mjpeg` on TV-range `yuv420p` streams.
