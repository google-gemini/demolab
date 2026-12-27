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
  version: "1.1.0"
---

# Animated Explainer

Build crisp, art-directed animated explainer videos tailored to any prompt or
reference link — from science and product walkthroughs to history, data stories,
and original narratives. Render every frame deterministically in headless
Chromium from a single HTML/SVG/Canvas stage, lock motion and sound to
word-level speech timings, and verify the finished MP4 with both a fresh
script-blind multimodal audit and a 7-dimension design-taste gate.

## Defaults and Brief Parsing

Start building autonomously with sensible defaults inferred from the prompt.
Only pause to ask the user when a required credential or a referenced source
file is missing, or when a genuinely high-impact constraint is contradictory.

| Setting | Default (when unspecified) | Supported range |
| :--- | :--- | :--- |
| **Duration** | `45-60 s` | `15 s` teaser up to `3 min` deep dive |
| **Spoken words** | `120-150` words (`~150-170 WPM` incl. pauses) | Scale ~`2.4-2.8` words/s (`40-75` for `15-30 s`, `210-310` for `90-120 s`, `320-480` for `2-3 min`) |
| **Format** | `1920x1080` (`16:9`), `30 fps` | `9:16`, `1:1`, `4:5`, `4K` (`3840x2160`), or `60 fps` |
| **Visual style** | Derived from subject or reference URL/brand | Any cohesive mixed-media direction (cutout collage, editorial motion, illustrated, blueprint, 2.5D photo/UI, Canvas/3D) |
| **Asset sources** | Style-anchored generated + procedural | User-supplied, `gemini-api image` plates/cutouts, procedural SVG/Canvas, optional licensed media |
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

Create the project in its own dedicated directory (keeping `.env*`, `.venv/`,
and `node_modules/` out of version control):

```text
project/
├── story/          # writer   - research.md (if needed), design_system.md, script.md, narration.txt
├── assets/         # visuals  - .venv/, raw/, processed/, qa_previews/, tools/, manifest.json
├── SOURCES.md      # visuals  - provenance/citations log (when external or cited sources are used)
├── audio/          # sound    - .venv/, scripts/, sfx/, narration.wav, word_timings.json, music.wav, master_mix.wav
├── render/         # animator - package.json, src/{capture.mjs,server.mjs,main.html,main.js,engine/}, previews/, sfx_cues.json
├── output/         # animator - <slug>.mp4 (final master)
└── qc/             # qc       - blind_qc_prompt.txt, blind_gemini_output.md, frames/, report.md
```

## Core Guardrails

1.  **Official `gemini-api` CLI First and Secret Hygiene:** Use the official
    [`gemini-api` CLI](https://aistudio.google.com/docs/cli) (`v0.8.0+`;
    companion skill: `npx skills add google-gemini/gemini-skills --skill gemini-api-cli`)
    for all Gemini API calls — `image`, `tts`, `transcribe`, `music`,
    `files upload`, `analyze`, and `models list`. Authenticate via
    `GEMINI_API_KEY` or `gemini-api configure` (the CLI reads `GEMINI_API_KEY`,
    not `GOOGLE_API_KEY`); never print, log, pass in CLI flags, or commit API
    keys. Verify flags with `--help` or `--dry-run -o json` and live defaults
    with `gemini-api models list`. Reserve local Python for image
    post-processing (`pillow`) and local DSP/mixing
    (`numpy`/`scipy`/`pyloudnorm`/`soundfile`). Fall back to `google-genai` /
    `@google/genai` on `v1beta` only if `gemini-api` cannot be installed.
2.  **Cohesive Visual Direction & Rich Imagery (No All-Vector Slop):** Commit
    to one visual world, disciplined palette (ground, surface, ink, `1-3`
    accents, WCAG AA contrast), and `1-2` bundled offline fonts (optional mono
    for technical metadata). Even for "clean editorial" or "technical" topics,
    anchor opening, middle, and closing beats with **`4-7` bespoke
    style-anchored generated plates/cutouts** (`gemini-api image`) paired with
    crisp deterministic diagrams — never fall back to sterile all-vector charts,
    generic SaaS bento cards, or `<= 2` assets stuck in intro/outro corners.
    See [references/design-taste-rubric.md](./references/design-taste-rubric.md).
3.  **Direct User-Provided URLs vs. General Research:** Mix user-supplied files,
    media embedded directly on a **user-provided URL**, Gemini-generated art,
    and procedural SVG/Canvas visuals to fit the prompt. When a user directly
    shares a URL (blog post, product page, docs, or project page), you may pull
    real embedded assets from **that page** — demo videos, GIFs, UI
    screenshots, product photos, or figures — and frame them cleanly inside the
    page's art direction instead of narrating static charts. **Never** pull or
    scrape images/videos from general web research pages the user did not
    directly provide (generate original assets instead, or use verified PD/CC0
    media only when explicitly requested). Avoid watermarked media and never
    disguise generated art as a verified historical artifact.
4.  **Seamless Narration:** Synthesize the entire narration (single-speaker or
    multi-speaker) in **one continuous Gemini TTS pass** so timbre, pace, and
    room tone never jump between lines.
5.  **Deterministic Frames and Restraint on Screen:** Drive every frame from a
    pure `window.renderAt(timeSec)` function with zero wall-clock drift. Keep
    on-screen copy to punchy `1-5 word` beats and put citations or provenance
    in `SOURCES.md` rather than tiny defensive disclaimers.
6.  **Safe Media Inspection:** Never load raw MP4, MOV, WAV, or MP3 files
    directly as inline context or plain text. Extract `.png` frames with
    `ffmpeg` and inspect downscaled contact sheets plus targeted 1:1 crops,
    audit music with a compact MP3 via `gemini-api analyze`, and upload the MP4
    via `gemini-api files upload --wait` for full video review.

## Phase 0 - Preflight Check

In one read-only shell command, confirm installed binaries (`gemini-api`,
`python3`, `uv` or `python3 -m venv`, `node`, `npm`, `ffmpeg`, `ffprobe`, and
local Chrome/Chromium) and verify CLI version and auth with
`gemini-api --version && gemini-api whoami` (never print raw key values). If
`gemini-api` or its credentials are missing and the video needs Gemini APIs,
stop and point the user to [README.md](./README.md#gemini-api-cli-setup). If
the user supplied a reference URL, website, screenshot, or brand guide, plan a
visual capture in Phase 1 before designing any assets.

## Phase 1 - Research, Reference Ingestion, Design System, and Script (`writer` -> `story/`)

1.  **Reference-Link & Brand-Style Art Direction (when URL/brand provided):**
    Follow the protocol in
    [references/design-taste-rubric.md](./references/design-taste-rubric.md#1-reference-link-and-brand-style-art-direction-protocol):
    visually capture the page first (headless Chromium viewport screenshot
    and/or hero artwork inspection — never scrape text alone), inventory real
    embedded media on that URL (demo videos, GIFs, product/UI shots you can
    stage directly instead of charts), sample exact hex colors from its hero
    artwork (not browser chrome), and record lighting, material texture, and
    typography mood.
2.  **`story/research.md` (when grounded in facts or source docs):** Verify
    dates, numbers, names, causal mechanisms, and verbatim quotes from primary
    sources or user-provided docs/repos. Distill dense articles down to **one
    clear focal angle** (`2-3` hero proof points max) rather than cramming
    benchmark tables. Watch the chronology trap: separate *invention* from
    *widespread adoption*. Skip external research for purely fictional or
    prompt-contained concepts.
3.  **`story/design_system.md`:** Lock one visual direction tailored to the
    subject or reference link: exact canvas size, aspect ratio, `fps`, safe
    margins, sampled color tokens, `@fontsource/*` (or local) font pairing,
    style anchor sentence, motion grammar (continuous world canvas, match cuts,
    clean wipes — zero overlapping cross-fades), and sound/SFX mood. See
    [references/design-and-rendering.md](./references/design-and-rendering.md)
    and [references/prompt-recipes.md](./references/prompt-recipes.md).
4.  **`story/script.md`:**
    -   **Clean `NARRATION_TEXT` (`story/narration.txt`):** Write strictly
        verbatim spoken text with zero inline stage directions or speaker
        labels (expand years/symbols when counting words) and save verbatim to
        `story/narration.txt` for `gemini-api tts -f`. For multi-speaker
        scripts, format `Speaker: line` turns in `story/dialogue.txt`. For
        voiceover-free videos, write a timed beat sheet instead.
    -   **Structure and tone:** Hook within `3 seconds`, link beats with cause
        and friction (*"but / therefore"*, not *"and then"*), match the
        prompt's tone, leave at least one deliberate **breathing-room beat**,
        and close on a crisp payoff with a `1-2 s` ending hold.
    -   **Pronunciation notes & `ASSET_WISHLIST`:** Add phonetic hints for
        proper nouns/acronyms. List each asset's `id`, `source_mode` (`user`,
        `generated`, `procedural`, `external`), `stage_role` (`cutout`,
        `plate`, `clip`, `clipping`, `diagram`, `ui`), aspect ratio, subject,
        and anchor keypoints — ensuring `4-7` style-anchored plates/cutouts (or
        real `clip`/media assets pulled from a user-provided URL) span opening,
        middle, and closing beats.
5.  **Phase 1 Taste Sign-Off (D1 / D2 / D5):** Before animating scenes, verify
    `design_system.md`, `ASSET_WISHLIST`, and the first generated style-anchor
    hero image side-by-side against the brief (or reference screenshot) for art
    direction fidelity, imagery richness, and zero all-vector fallback.

## Phase 2 - Visual Assets and Cutout Prep (`visuals` -> `assets/`, optional `SOURCES.md`)

Start in parallel with Phase 1 by creating `assets/.venv` (`pillow`, `numpy`,
and `scipy` / `opencv-python-headless` as needed) and inspecting any
user-supplied files, then fulfill `ASSET_WISHLIST`.

1.  **Source by `source_mode`:**
    -   `user`: Use user-supplied local files (logos, screenshots, photos,
        clips, SVGs) **or** real embedded media pulled directly from a URL the
        user gave you (demo videos, GIFs, product/UI captures). Preserve aspect
        ratios, strip player chrome and end-card tails, and pre-extract moving
        video clips to deterministic `30 fps` frame sequences (`assets/clips/`)
        stepped by `timeSec` (see
        [references/design-and-rendering.md](./references/design-and-rendering.md)).
        Never pull media from unrequested general-research URLs.
    -   `generated`: Use `gemini-api image` (`gemini-nano-banana-3` default on
        `v0.8.0+`: `--background transparent` for isolated cutouts/props,
        `--background opaque` for full-bleed plates, `-i <ref>` for object
        segmentation, or omit `--background` with `--output-mime-type image/png
        --thinking-level high` for parallax layer decomposition). Generate one
        opaque **style anchor** hero plate first, inspect it, and chain `4-6`
        supporting plates and transparent RGBA cutouts via `-i "$HERO"` so
        palette, lighting, and material texture stay locked. Request **zero
        baked outlines, zero drop shadows, and zero unintended text** on props
        (see [references/prompt-recipes.md](./references/prompt-recipes.md)).
    -   `procedural`: Hand off crisp SVG diagrams, charts, and Canvas/WebGL
        simulations to `animator` (nested inside the generated material world;
        see [references/design-and-rendering.md](./references/design-and-rendering.md)
        for accurate Natural Earth maps).
    -   `external` *(optional)*: Fetch clean, watermark-free media with
        verified licensing (strictly PD/CC0 when requested). Log source page
        URL, direct URL, creator, date, and license in `SOURCES.md`, and verify
        live HTTP `200`. Match exact era details and label proxies honestly.
2.  **Visuals-to-Animator Contract:**
    -   `cutout` / isolated props: tight-cropped RGBA PNGs with transparent
        backgrounds and **no baked rims or drop shadows** (the renderer applies
        uniform screen-space rims, shadows, and grading).
    -   `plate` / `clipping` / `ui`: borderless, trimmed assets sized at or
        above their largest rendered pixel dimension (avoid upscaling).
    -   **Natural silhouettes & orientation:** Segment along real contours
        (never lazy oval crops). Never mirror maps, UI screenshots, asymmetric
        landmarks, or images containing text; record any mirrored text-free
        profiles in `assets/manifest.json`.
    -   **Side-by-side QA:** Preview every cutout next to its raw source on a
        contrasting matte (`assets/qa_previews/`), verifying thin structures
        survived intact with no stray halos.
3.  **Write `assets/manifest.json`** recording `id`, `path`, `source_mode`,
    `stage_role`, `width`, `height`, `aspect_ratio`, `content_bbox`,
    `has_alpha`, `facing`, `mirrored`, and normalized `(x, y)` `landmarks`.
    Write `SOURCES.md` whenever external media or citations are used.

## Phase 3 - Narration, Music, and Sound Design (`sound` -> `audio/`)

See [references/audio-and-qc.md](./references/audio-and-qc.md) for verified
`gemini-api` CLI commands, gain defaults, and mastering rules. Start in
parallel with Phase 1 by checking `gemini-api models list`, setting up
`audio/.venv` for local DSP/mixing, and building base micro-SFX.

1.  **Narration (`audio/narration.wav`):** Synthesize the full script in one
    `gemini-api tts -f story/narration.txt` call (`gemini-3.8-flash-tts`
    default; tone/pace in `--style "..."`, momentary cues like `<short pause>`
    inline, or `--multi-speaker` for dialogue). Resample `24 kHz` mono WAV to
    `48 kHz` mono 24-bit PCM, gently gate loud inhales in long pauses
    (`< -60 dBFS`), and run a pre-render `gemini-api transcribe --format text
    --no-speakers --no-timestamps` check to catch garbled words or echoed style
    text early. Skip if voiceover-free.
2.  **Word-level alignment (`audio/word_timings.json`):** Align every spoken
    word with `gemini-api transcribe -i audio/narration.wav --format json
    --no-speakers --out audio/word_timings.json` (`gemini-transcribe-1`
    default; upload via `gemini-api files upload --wait` first if `> 14 MB`).
    Verify timestamps on beat transitions, reveals, and pause windows.
3.  **Instrumental underscore (`audio/music.wav`):** Generate mood/tempo-matched
    instrumental music with `gemini-api music` (`lyria-4` default; `-m
    lyria-3.5` or `-m lyria-3-clip-preview` for image-seeded or short `30 s`
    cuts; skip if omitted). Resample to `48 kHz` stereo, encode a compact
    `80-96 kbps` MP3, and **audit with `gemini-api analyze -m gemini-helium
    -i`** to verify zero accidental vocals, humming, or dead air.
4.  **Style-matched micro-SFX (`audio/sfx/*.wav`):** Synthesize restrained
    `48 kHz` stereo foley locally in Python (`numpy`/`scipy`) matched to the
    visual direction (paper/tape for collage, soft clicks/whooshes for
    editorial/UI, graphite/ink for hand-drawn, ticks/relays for blueprint).
5.  **Master mix (`audio/master_mix.wav`):** Once `animator` exports
    `render/sfx_cues.json`, combine narration, look-ahead ducked music (gentle
    midrange pocket EQ carve, optional pause drop/swell, clean ending button),
    and frame-locked SFX at **`-16.0 LUFS` integrated (±0.5), true peak
    `≤ -1.0 dBTP`**.

## Phase 4 - Deterministic Stage Engine and Mastering (`animator` -> `render/`, `output/`)

See [references/design-and-rendering.md](./references/design-and-rendering.md)
for capture architecture, SVG math, and `ffmpeg` flags. Start in parallel with
Phase 1 by initializing `render/` and passing a `1.0 s` smoke-test MP4 at the
target resolution and `fps`.

1.  **Offline fonts and deterministic server:** Bundle fonts with
    `@fontsource/*` (or local font files) and serve from a local `127.0.0.1`
    Node HTTP server with path-traversal protection. Explicitly call
    `document.fonts.load(...)` for every required weight/family alongside
    `document.fonts.ready` and image decoding before measuring SVG pills or
    setting `window.__SCENE_READY__ = true`.
2.  **Pure `window.renderAt(timeSec)` engine:** Stage beats on one continuous
    2D/2.5D world canvas with parallax layers, or use purposeful match cuts,
    masked wipes, and camera moves — never cross-fade overlapping headlines.
    Never rely on `requestAnimationFrame`, `Date.now()`, or unseeded
    `Math.random()` — make Canvas 2D, particles, textures, and lightweight
    WebGL strictly deterministic functions of `timeSec`.
3.  **Graphic Precision Rules:**
    -   **Tangent-locked SVG arrowheads:** Compute tip coordinates and angle
        from path geometry (`getPointAtLength` or Bézier tangent) — never
        hardcode `angleDeg` on curved arrows.
    -   **Clean animated dashes:** Keep true `stroke-dasharray` on the visible
        stroke and animate a separate solid white `<mask>` stroke via
        `stroke-dashoffset` so dashes do not crawl.
    -   **Zero-overlap watermarks & headlines:** Give every oversized backdrop
        numeral/word and scene headline an explicit `exitAt` / `exitDur`
        finishing cleanly before the next beat enters view.
    -   **Orientation-paired diagrams & readable typography:** When an asset's
        `facing` flips, retarget paired schematics and pointer arrows to the
        updated `manifest.json` keypoints. Place bold `1-5 word` labels in calm
        negative space inside safe margins (`>= 22 px` on `1080p`, `>= 28 px`
        on `9:16`, zero dashes). Derive optional captions from
        `word_timings.json`.
    -   **Non-destructive CLI overrides:** Expose `--out`, `--audio`,
        `--stills`, `--export-cues`, and per-slot overrides in `capture.mjs`.
4.  **Capture and mux:** Export `render/sfx_cues.json` for `sound` to build
    `audio/master_mix.wav`, then render exact frames `i / fps` via parallel
    headless Chrome pages (`puppeteer-core`) with a `~20 s` per-frame
    watchdog and tab-reopen retry. Pipe PNGs strictly in order into `ffmpeg`
    (`libx264`, CRF `17`, `yuv420p`, explicit `bt709`/`tv` VUI tags via
    `setparams`, `h264_metadata`, and `+write_colr`, `48 kHz` stereo AAC,
    `+faststart`), writing to a temp file and atomically renaming on exit `0`.

## Phase 5 - Blind QC, Design Taste Audit, and Revision Protocol (`qc` -> `qc/`)

1.  **Fresh Script-Blind Audit:** Upload **only** the rendered MP4 via
    `gemini-api files upload "output/$SLUG.mp4" --wait` and audit with
    `gemini-api analyze -m gemini-helium -i "$FILE_URI" "$(cat qc/blind_qc_prompt.txt)" > qc/blind_gemini_output.md`
    (template in [references/audio-and-qc.md](./references/audio-and-qc.md)).
    Never attach `script.md`, `research.md`, or `SOURCES.md`.
2.  **Pixel Verification & Design Taste Gate:** Extract full-resolution `.png`
    keyframes at settled timestamps with `ffmpeg`, review via downscaled
    contact sheets plus targeted 1:1 crops to filter `~1 fps` false positives
    (mid-count-up numbers, normalized middle dots), AND score all 7 dimensions
    in [references/design-taste-rubric.md](./references/design-taste-rubric.md)
    (`D1`–`D7`, `1–5` scale):
    -   **PASS:** Average **`>= 4.2 / 5.0`**, **0 dimensions `< 4`**, and
        **0 Banned Anti-Patterns**.
    -   **REVISE (Block):** Average `< 4.2`, any dimension `<= 3`, or any
        Banned Anti-Pattern -> route timestamped fixes to `visuals`/`animator`.
3.  **Technical & Provenance Gates:** `ffprobe -count_frames` (exact target
    resolution, CFR `fps`, `yuv420p`, explicit `bt709`/`tv`, `+faststart`),
    `ffmpeg ebur128` (`-16.0 LUFS` ±0.5, true peak `≤ -1.0 dBTP`), and live
    HTTP `200` checks on `SOURCES.md` URLs (when present).
4.  **Iterate Until 0 Blockers & PASS:** Re-render affected beats, spot-check
    settled `.png` frames, and log all taste scores and before/after fixes in
    `qc/report.md`.
5.  **Post-Delivery Edits:** When a user edits spoken text, confirm **on-screen
    only** vs. **full TTS re-record**, and preserve earlier masters via `--out`.

## Things to Avoid

-   **All-vector slide-deck slop & SaaS bento cards:** Relying on flat vector
    charts, white rounded card grids, or `<= 2` corner assets instead of rich
    style-anchored generated plates/cutouts paired with diagrams.
-   **Text-only URL scraping:** Pulling facts from a user's reference link
    without visually capturing and matching its rendered artwork and palette.
-   **Ken Burns slideshows or ghosting cross-fades:** Slowly zooming static
    stills, or letting outgoing headlines overlap incoming titles.
-   **One-size-fits-all beige collage or unanchored style drift:** Forcing a
    default theme onto mismatched topics, generating assets without
    `-i <style_anchor>`, or baking outlines/shadows into raw PNGs.
-   **Unverified proof, spliced TTS, or unchecked Lyria vocals:** Disguising
    generated art as archival proof, calling TTS line-by-line, leaving stage
    directions in `narration.txt`, or shipping un-audited music.
-   **Wall-clock drift or raw binary inline reads:** Using `requestAnimationFrame`
    or unseeded `Math.random()`, opening raw `.wav`/`.mp3`/`.mp4` inline, or
    exporting `.jpg` directly with default `mjpeg` on TV-range `yuv420p`.
