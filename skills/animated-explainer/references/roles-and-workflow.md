# Roles, Ownership, and Orchestration Reference

## 1. Choosing an Execution Mode

Pick the mode supported by the host coding agent and project size. Keep the
same five-role boundary and disjoint folders in every mode, and leave the
selected model unchanged unless the user explicitly asks for a specific model.

-   **Shared-board multi-agent team / swarm:** Act strictly as coordinator.
    Spawn `writer`, `visuals`, `sound`, and `animator` together with disjoint
    folder ownership. Keep coordinator turns short (review milestones, inspect
    key PNG frames, route fixes peer-to-peer). Spawn `qc` **fresh** only after
    the first rendered MP4 exists.
-   **Parallel subagents (no shared board):** Launch the same four independent
    tracks concurrently via the host's subagent mechanism, passing completed
    file paths between phases. Spawn a fresh subagent for `qc` with no prior
    script or research text.
-   **Single-agent sequential:** Use when subagent tools are unavailable or for
    quick short cuts (`15-30 s`). Execute Phases 0-5 sequentially in the exact
    same folder layout, and keep Phase 5 blind by uploading **only** the MP4
    with zero script or research context in the Gemini prompt.

## 2. Roster and Disjoint Ownership Matrix

| Role | When invoked | Owns exclusively | Must not edit | Primary deliverable |
| :--- | :--- | :--- | :--- | :--- |
| `writer` | Startup | `story/` | `assets/`, `audio/`, `render/`, `output/`, `qc/`, `SOURCES.md` | `research.md` (if needed), `design_system.md`, `script.md`, clean `narration.txt` |
| `visuals` | Startup | `assets/`, `SOURCES.md` (if used) | `story/`, `audio/`, `render/`, `output/`, `qc/` | Processed/generated/sourced assets (`gemini-api image`), QA previews, `assets/manifest.json`, optional HTTP-200-verified `SOURCES.md` |
| `sound` | Startup | `audio/` | `story/`, `assets/`, `render/`, `output/`, `qc/`, `SOURCES.md` | Live-verified model IDs (`gemini-api models list`), `narration.wav`, `word_timings.json`, `music.wav`, `sfx/*.wav`, `master_mix.wav` |
| `animator` | Startup | `render/`, `output/` | `story/`, `assets/`, `audio/`, `qc/`, `SOURCES.md` | Deterministic `window.renderAt(t)` stage engine, `render/sfx_cues.json`, final `output/<slug>.mp4` |
| `qc` | **After first render only** | `qc/` | `story/`, `assets/`, `audio/`, `render/`, `output/`, `SOURCES.md` | Script-blind `gemini-api files upload` + `analyze` audit, PNG frame checks, `ffprobe`/`ebur128` gates, `qc/report.md` |

## 3. Parallel Startup and Handoff Flow

1.  **Startup (parallel prep while `writer` drafts `story/`):**
    -   `visuals` sets up `assets/.venv`, builds reusable crop/QA-preview
        helpers, and inspects any user-supplied files (or prepares archives if
        the brief calls for archival media).
    -   `sound` checks `gemini-api whoami` and `gemini-api models` /
        `gemini-api models list` (sharing confirmed model IDs for `qc` to
        reuse), sets up `audio/.venv` (local DSP packages only), and prepares
        base micro-SFX tooling.
    -   `animator` initializes `render/` (`puppeteer-core` + bundled fonts) and
        passes a `1.0 s` smoke-test MP4 at the target resolution and `fps`.
2.  **Production handoffs & Phase 1 Taste Sign-Off:**
    -   If a reference URL, website, screenshot, or brand guide was provided,
        `writer` visually captures/inspects its rendered artwork first (never
        text-only scraping) and extracts exact hex colors, lighting, material
        texture, and imagery density into `story/design_system.md`.
    -   `writer` finishes `story/*` -> notify `visuals`, `sound`, and
        `animator`.
    -   **Phase 1 Taste Sign-Off (`D1` / `D2` / `D5`):** Once `visuals`
        generates the first opaque hero style-anchor image, verify
        `design_system.md`, `ASSET_WISHLIST` (`4-7` style-anchored assets
        spanning opening, middle, and closing beats), and the style anchor
        against [design-taste-rubric.md](./design-taste-rubric.md) before
        full scene assembly.
    -   `sound` finishes `narration.wav` + `word_timings.json` + `music.wav`
        (if used) -> notify `animator`.
    -   `visuals` finishes `assets/processed/*` + `assets/manifest.json` (+
        optional `SOURCES.md`) -> notify `animator`.
    -   `animator` exports `render/sfx_cues.json` -> notify `sound` to mix
        `audio/master_mix.wav` -> `sound` notifies `animator` -> `animator`
        renders `output/<slug>.mp4` and notifies coordinator.
3.  **Blind QC & Design Taste Gate spawn:** Launch a **fresh** `qc` worker
    pointing strictly to the rendered MP4 path, target technical specs,
    verified model IDs, and [design-taste-rubric.md](./design-taste-rubric.md).
    Share `SOURCES.md` only for URL/provenance checks **after** the blind video
    upload finishes.
4.  **Revision loop and completion:**
    -   `qc` verifies every Gemini flag against extracted full-resolution
        `.png` frames, scores all 7 Design Taste dimensions (`PASS`: average
        `>= 4.2/5.0`, zero dimensions `< 4`, zero Banned Anti-Patterns), and
        routes true factual or taste blockers directly to the owning role.
    -   Once `qc` reports `0` blockers and Design Taste `PASS`, spot-check key
        extracted `.png` frames directly and deliver the final MP4 path,
        concise summary, and any `SOURCES.md` / `qc/report.md` links.
    -   In multi-agent sessions where idle workers cost nothing while waiting,
        keep them available until follow-up edits are unlikely, then shut them
        down cleanly per host conventions.

## 4. Starter Brief Checklists

Because fresh workers cannot see earlier conversation turns, include these
items in every delegated brief:

-   **Shared context:** Absolute workspace path, prompt summary, target
    duration, resolution, aspect ratio, `fps`, exclusive folder ownership,
    do-not-touch list, and path to this skill's `SKILL.md` plus the role's
    reference file.
-   **`writer`:** Single sharp focal angle (`2-3` hero proof points max),
    verified facts/quotes (when nonfiction), invention-vs-adoption accuracy,
    visual capture of any user-provided reference URL/brand guide before
    drafting `design_system.md` (never text-only scraping), cohesive
    mixed-media direction (`4-7` style-anchored generated plates/cutouts across
    beats, zero all-vector slide fallback), duration-scaled clean
    `NARRATION_TEXT` (or multi-speaker turns / silent beat sheet),
    pronunciation notes, deliberate breathing-room beat, storyboard, and
    `ASSET_WISHLIST` with `source_mode` and `stage_role`.
-   **`visuals`:** Exact `source_mode` mix (enforce PD/CC0-only strictly when
    requested), generate 1 opaque hero style anchor first and verify against
    D1/D2/D5 (and any captured reference screenshot) before chaining `4-6`
    supporting plates & transparent RGBA cutouts via `-i "$HERO"`, zero baked
    rims, shadows, or stray text on isolated props, natural silhouettes (no
    oval crops), orientation lock (no mirrored text/maps), side-by-side
    raw-vs-final QA preserving thin structures, programmatically measured
    alpha-bound `landmarks` in `assets/manifest.json`, and HTTP-200-verified
    `SOURCES.md` when applicable.
-   **`sound`:** `gemini-api whoami` + live model check, never print API keys,
    never open raw `.wav`/`.mp3` inline, single continuous `gemini-api tts`
    take with explicit crisp WPM in `--style` (avoid `"unhurried"`) +
    pre-render `gemini-api transcribe` pronunciation check,
    `gemini-api transcribe --format json` word alignment snapped to real
    silence gaps (`>= 0.25-0.30 s`) in a `10-20 ms` narration RMS envelope,
    `gemini-api music` instrumental with positive-only instrument nouns (never
    list forbidden instruments) + compact-MP3 `gemini-api analyze` vocal-purity
    audit + `1 s` RMS `--music-offset`/`--resume-offset` outro alignment,
    style-matched local `numpy`/`scipy` micro-SFX, and `-16.0 LUFS` /
    `≤ -1.0 dBTP` master mix with breath gating and clean pause/ending fades.
-   **`animator`:** Local `127.0.0.1` server with traversal guard, bundled
    offline fonts with explicit `document.fonts.load(...)` per weight before
    measuring centered SVG pills, pure deterministic `window.renderAt(timeSec)`
    (seeded Canvas/WebGL if used), varied layouts (`<= 3` beats same template)
    and pill restraint (`<= 2-3`/beat), overscaled seam-free backdrops,
    renderer-applied uniform rims/shadows with generous filter padding,
    Chromium SVG pitfall hygiene (no `objectBoundingBox` blur on zero-height
    lines, `objectBoundingBox` feather masks on centered `<image>`, no
    `feDropShadow` on scrim `<g>`, `exitFade` on text only under opaque wipes),
    tangent-locked SVG arrowheads, masked animated dashes, orientation-paired
    schematics, readable `1-5 word` labels inside safe margins (never shrunk
    below `22 px` / `28 px` via `scale(...)`; `x <= 940` cushion on `9:16`),
    pre-render Motion/Transition Sheet (`t`, `t+0.5s`, `t+1.0s`, `beatStart +
    0.18s`) + safe-box overlay check, non-destructive CLI flags, `~20 s`
    watchdog + atomic temp-file rename, and explicit `bt709`/`tv` `ffmpeg`
    muxing (`setparams`, `h264_metadata`, `+write_colr`).
-   **`qc`:** Never read `script.md` or `research.md` before running
    `gemini-api files upload --wait` + `gemini-api analyze`; never open raw
    MP4/MOV/WAV/MP3 files inline; inspect settled `.png` contact sheets,
    targeted 1:1 crops, a rendered **Motion & Transition Sheet** (`t`,
    `t+0.5s`, `t+1.0s`, `beatStart + 0.18s`), and programmatic safe-margin
    overlay (filtering mid-ramp, middle-dot, and caliper-rule false positives);
    score all 7 Design Taste dimensions in
    [design-taste-rubric.md](./design-taste-rubric.md) (`PASS`: average
    `>= 4.2/5.0`, zero dimensions `< 4`, zero Banned Anti-Patterns including
    layout monotony, pill clutter, and static-poster syndrome); run
    `ffprobe -count_frames`, `ffmpeg ebur128`, and live HTTP `200` checks on
    `SOURCES.md` (if present).
-   **Explicit "done when" trigger:** Name the exact output files and who to
    notify next.
