# Pipeline & QA CLI Reference

Complete command templates, environment setup, and flag details for
`{skill_dir}/scripts/layer_pipeline.mjs` and `{skill_dir}/scripts/qa_capture.mjs`.
Pair these commands with the spatial planning workflow in
[SKILL.md](../SKILL.md) and the prompt patterns in
[prompt recipes](prompt-recipes.md).

---

## 1. Installation & Environment Setup

Install the Node.js asset pipeline and Playwright Chromium runtime once before
generating or auditing:

```bash
cd {skill_dir}/scripts && npm install && npx playwright install chromium
```

`layer_pipeline.mjs` uses the official `@google/genai` SDK and reads credentials
strictly from the environment at asset-generation time (the shipped static site
makes zero runtime API calls and contains no keys):

-   **Required API key:** Export `GEMINI_API_KEY` (or `GOOGLE_API_KEY`). If no
    key is set, ask the user to export one before generating.
-   **Optional model override:** Export `GEMINI_IMAGE_MODEL` (defaults to
    `gemini-nano-banana-3`).
-   **External `.env` file:** If storing the key in a local `.env` file outside
    the repository, run:

    ```bash
    node --env-file=.env {skill_dir}/scripts/layer_pipeline.mjs <subcommand> ...
    ```

-   **Credential hygiene:** Keep keys out of source code, CLI flags,
    repositories, and `dist/`.
-   **Rate limits & timeouts:** Prefer sequential `4K` generation calls (or at
    most `2` concurrent, falling back to sequential on rate-limit or HTTP
    errors).

---

## 2. Layer Generation & RGBA Pipeline (`layer_pipeline.mjs`)

### Step A: Generate & Export Base Scene (`z-scene` / `z-far`)

Pass `--background opaque` for opaque `4K` base plates:

```bash
node {skill_dir}/scripts/layer_pipeline.mjs generate \
  --background opaque \
  --prompt "<Complete 4K scene encoding hero sightline + tall uncluttered copy pocket + simple corner/margin zones for z-mid and z-near>" \
  --out work/s1_scene_raw.png

node {skill_dir}/scripts/layer_pipeline.mjs export-base \
  --src work/s1_scene_raw.png \
  --out assets/layers/s1-scene-3840.webp
```

### Step C: Generate, Clean & Inspect Foreground Layers (`z-mid`, `z-near`, `z-wipe`)

Always pass `--background transparent --ref work/sN_scene_raw.png` on foreground
`z-mid`, `z-near`, and transition `z-wipe` layers so `gemini-nano-banana-3`
returns a native 4-channel RGBA PNG:

```bash
# Midground grounded subject (z-mid)
node {skill_dir}/scripts/layer_pipeline.mjs generate \
  --background transparent \
  --prompt "<Bottom-bled grounded midground subject in the confirmed open counter-balance zone>" \
  --ref work/s1_scene_raw.png \
  --out work/s1_mid_raw.png

node {skill_dir}/scripts/layer_pipeline.mjs clean-rgba \
  --src work/s1_mid_raw.png \
  --bleed 12,16,14 \
  --out assets/layers/s1-mid-3840.webp

node {skill_dir}/scripts/layer_pipeline.mjs inspect-alpha \
  --src assets/layers/s1-mid-3840.webp

# Near-lens edge frame or aperture shell (z-near)
node {skill_dir}/scripts/layer_pipeline.mjs generate \
  --background transparent \
  --prompt "<Close-up outer-margin framing element or aperture shell anchored to opposite border(s)>" \
  --ref work/s1_scene_raw.png \
  --out work/s1_near_raw.png

node {skill_dir}/scripts/layer_pipeline.mjs clean-rgba \
  --src work/s1_near_raw.png \
  --bleed 12,16,14 \
  --out assets/layers/s1-near-3840.webp

node {skill_dir}/scripts/layer_pipeline.mjs inspect-alpha \
  --src assets/layers/s1-near-3840.webp
```

### Mirroring & Symmetrical Door/Shutter Splits

-   **Horizontal mirror (`--flip-x`):** Pass `--flip-x` to `clean-rgba` if
    mirroring a foreground cutout into the opposite corner improves balance and
    directional light still matches. If sunlight is strongly one-sided,
    re-generate that layer for its target corner instead.
-   **Symmetrical parting doors or shutters (`--split-left`, `--split-right`):**
    Pass both flags together to `clean-rgba` to export the left and right halves
    cleanly:

    ```bash
    node {skill_dir}/scripts/layer_pipeline.mjs clean-rgba \
      --src work/s2_doors_raw.png \
      --bleed 12,16,14 \
      --out assets/layers/s2-doors-3840.webp \
      --split-left assets/layers/s2-door-left-3840.webp \
      --split-right assets/layers/s2-door-right-3840.webp
    ```

### Subcommand & Option Summary

Subcommand       | Required Flags             | Optional Flags & Notes
:--------------- | :------------------------- | :---------------------
`generate`       | `--prompt`, `--out`        | `--ref <path>` (repeatable), `--background auto\|transparent\|opaque`, `--thinking minimal\|medium\|high`, `--model <id>`, `--size 4K`, `--ratio 16:9`
`export-base`    | `--src`, `--out`           | Exports an opaque `4K` WebP base plate.
`clean-rgba`     | `--src`, `--out`           | `--bleed R,G,B` (default `8,22,32`), `--flip-x`, `--png-out <path>`, `--split-left <path> --split-right <path>` (provide both together).
`inspect-alpha`  | `--src`                    | Reports opaque/visible percentage bounds and anchored edges (use to confirm solid wipe spines and edge bleeds).
`check-contrast` | `--image` + `--boxes` or `--region` | `--boxes <json>` (repeatable), `--region "label\|#HEX\|x0,y0,x1,y1[\|font_px[\|font_weight]]"` (repeatable), `--min-ratio <num>`, `--max-luma-std <num>` (default `0.20`), `--allow-busy-bg`.

---

## 3. Multi-Viewport QA Capture & Pixel-Contrast Audit

### Deterministic QA Hooks (`app.js`)

Expose these URL parameters in the static site before running Playwright QA:

-   `?p=<0..1>`: Jumps directly to normalized scroll progress `p`.
-   `?screenshot=1`: Disables scroll smoothing, hides `#stage-loader`
    immediately (`display: none`) once visible `<img>` elements load and
    `document.fonts.ready` resolves, waits `2` `requestAnimationFrame` ticks,
    sets `document.body.id = "screenshot-ready"`, and optionally populates
    `window.__QA_TEXT_BOXES__` with
    `{label, color, fontSize, fontWeight, x0, y0, x1, y1}` entries.
-   `?reducedMotion=1`: Renders the reduced-motion layout/state.

### Full Multi-Viewport Capture + Auto Contrast (`qa_capture.mjs`)

Start a local static preview server (e.g. `npx serve -l 8124 .` or
`python3 -m http.server 8124`), then run `qa_capture.mjs`:

```bash
node {skill_dir}/scripts/qa_capture.mjs \
  --url "http://localhost:8124" \
  --out-dir "./qa-captures" \
  --chapters "0.00,0.06,0.22,0.44,0.66,0.88,0.98" \
  --transitions "0.14:0.20,0.36:0.42,0.58:0.64,0.80:0.86" \
  --cover-allow-busy-bg
```

`qa_capture.mjs` captures `1440x900` (`16:10`), `1366x768` (short-height `16:9`
laptop), `390x844` (mobile portrait for visual review), `?reducedMotion=1` (with
`prefers-reduced-motion: reduce` emulated), and transition boundary frames
(`start - 0.001`, `start`, `25%`, `50%`, `95%`), extracts visible DOM text
bounding boxes and computed colors, and runs `check-contrast` automatically on
both desktop viewports (`1440x900` and `1366x768`).

Flag                   | Default                 | Purpose
:--------------------- | :---------------------- | :------
`--url <url>`          | `http://localhost:8124` | Base URL of the local preview server.
`--out-dir <dir>`      | `./qa-out`              | Output directory for captured PNGs and `*_boxes.json` files.
`--chapters <p,...>`   | `0.00,0.25,0.50,0.75,0.96` | Comma-separated chapter scroll stops (`0..1`).
`--transitions <s:e,...>` | *(none)*             | Transition windows sampled at `start - 0.001`, `start`, `25%`, `50%`, `95%`.
`--reduced-motion-p <p,...>` | `0.00,0.50,0.96`  | Scroll stops for `?reducedMotion=1` captures.
`--cover-allow-busy-bg` | `false`                | Scopes `bg_std` relaxation to a monumental Z-sandwiched cover title only.
`--skip-contrast`      | `false`                 | Capture screenshots and boxes without running `check-contrast`.
`--max-luma-std <num>` | `0.20`                  | Maximum allowed background luminance standard deviation (`bg_std`).
`--timeout <ms>`       | `25000`                 | Maximum wait per frame for `#screenshot-ready`.

### Standalone Pixel-Contrast Check (`layer_pipeline.mjs check-contrast`)

Run `check-contrast` directly on any screenshot using `--boxes <json>` or inline
`--region "label|#HEX|x0,y0,x1,y1|font_px"`:

```bash
node {skill_dir}/scripts/layer_pipeline.mjs check-contrast \
  --image ./qa-captures/qa_169_p0_000.png \
  --boxes ./qa-captures/qa_169_p0_000_boxes.json
```

`check-contrast` audits median WCAG 2.1 contrast (`>= 4.5:1` body/small text,
`>= 3.0:1` large display), worst-15% pixels, `3x2` spatial sub-cell minimums,
bottom-30% last-line contrast, and background luminance variance (`bg_std`,
flagging horizon/clutter crossings), exiting non-zero on any failure.

-   **Scoping busy-background relaxation:** For a monumental opening cover title
    intentionally tucked partially behind a foreground silhouette, prefer
    `--cover-allow-busy-bg` in `qa_capture.mjs` (scoped to the cover title
    only). In standalone `check-contrast`, `--allow-busy-bg` applies globally to
    all audited regions, so pass it only when auditing a single cover-title
    region while keeping strict full checks on all body beats, chapter
    headlines, buttons, and nav links.
