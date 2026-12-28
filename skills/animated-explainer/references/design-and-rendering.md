# Visual Design System and Deterministic Render Reference

## 1. Choosing a Visual Direction

Derive the visual identity from the **subject, audience, and prompt** — treat
the six directions below as starting points, not a closed menu. Commit to **one**
direction per video and resist defaulting to warm beige paper or dark slate
with neon glow unless the brief calls for it.

| Direction | Strong fit for | Ground and palette feel | Signature motion and texture |
| :--- | :--- | :--- | :--- |
| **Editorial cutout collage** | History, journalism, culture, essays, quirky origins | Archival rag cream, cardstock, charcoal ink, `2-3` print accents | Continuous desk stage, stepped paper grain (`6-7.5 fps`), uniform cutout rims, whip-pans |
| **Clean vector / motion graphics** | Science, tech, finance, product concepts, KPIs | Crisp gallery white, cool stone, or bold color-blocked darks + `1-2` vivid accents | Snappy eased shape morphs, sliding masks, kinetic type, animated SVG charts |
| **Illustrated / hand-drawn / risograph** | Stories, biology, nature, educational explainers, brand pieces | Warm cotton, sunlit pastel, or rich ink ground + `2-3` layered spot inks | Custom illustrated plates, subtle stepped line boil (`6-8 fps`), halftone/screenprint grain |
| **Technical blueprint / schematic** | Engineering, hardware, architecture, systems, protocols | Cyanotype/deep slate with chalk ink, or stark drafting white with cobalt/vermilion | Orthographic callouts, exploded views, masked dashed signal/fluid flows, fine grid parallax |
| **2.5D layered photo / mixed media** | Product launches, software/UI, travel, modern explainers | Clean dark or tinted studio ground matched to photography or UI frames | Multi-plane parallax depth, crisp masked reveals, restrained SVG leader-line annotations |
| **Procedural Canvas / lightweight 3D** | Physics, waves, optics, orbits, algorithms, spatial geometry | Subject-grounded studio matte or deep space/lab contrast | Deterministic Canvas 2D or WebGL simulations driven strictly by `timeSec` |

**Universal design rules:**

-   **Rich mixed-media density (no all-vector slop):** Even for *clean vector*
    or *technical blueprint* directions, anchor opening, middle, and closing
    beats with **`4-7` style-anchored generated hero plates, surface textures,
    or transparent RGBA cutouts** (`gemini-api image`) and nest deterministic
    SVG/Canvas diagrams inside that material world. Never let `> 40%` of the
    runtime collapse into flat vector charts or generic white SaaS bento cards.
    See [design-taste-rubric.md](./design-taste-rubric.md) for the full
    7-dimension evaluation gate and reference-link visual ingestion protocol.
-   **Reference-link visual fidelity:** When the user shares a blog post,
    product site, screenshot, or brand guide, capture/inspect its actual
    rendered artwork first and sample hex tokens directly from its hero imagery
    rather than inventing a generic light-mode slide template from text alone.
-   **Layout variety & pill-badge restraint:** Vary spatial framing across
    beats (panoramic hero, macro cutaway, split comparison, dark-ground
    contrast, centered payoff) — never reuse the same left-text/right-card
    template across `> 3` beats. Keep rounded pill badges to `<= 2-3` per beat,
    preferring subject-native leader lines, hairline dividers, or calm negative
    space when artwork should breathe.
-   **Palette & contrast discipline:** Define `ground`, `surface`, `primary
    ink`, `secondary ink`, and `1-3` semantic accents (e.g. highlight,
    mechanism, warning). Keep every label at WCAG AA contrast (`>= 4.5:1` for
    labels, `>= 3:1` for large display) — specifically watch dark-on-dark
    muted red/blue labels and white labels placed over bright pastel artwork.
-   **Typography & scale-floor protection:** Use `1-2` primary font families
    bundled offline with `@fontsource/*` (or local `.woff2`/`.ttf` files) so
    headless Chrome never stalls on external CDNs. Add a 3rd monospace font
    only for genuine code, timestamps, coordinates, or archival/technical
    metadata; otherwise use `font-variant-numeric: tabular-nums`. Never nest
    labels inside `transform: scale(...)` shrink animations that silently push
    rendered text below the `22 px` (`28 px` on `9:16`) floor.
-   **Motion continuity:** Balance brisk, genuinely kinetic in-beat motion and
    clean transitions (eased whip-pans, punch-ins, match cuts, or opaque masked
    wipes) with **clean reading holds** so viewers can digest every label and
    diagram. Never cross-fade overlapping headlines (give outgoing text an
    explicit exit finishing before incoming titles enter), and avoid
    drifting/wobbling small body text.

## 2. Reference Style: Editorial Cutout Collage

When the prompt requests a tactile paper-cutout or archival animatic aesthetic
(or it best fits the subject), use these calibrated tokens and adapt accents to
the topic:

| Token | Hex / Value | Usage |
| :--- | :--- | :--- |
| Primary Stage Paper | `#F2EAD8` | Continuous desk ground (warm archival rag cream) |
| Secondary Cardstock | `#E5D8BE` | Clippings, inset maps, reference cards |
| Cutout Cotton Edge | `#FAF6EC` | Uniform paper-cut rim and label pill fill (avoid pure `#FFFFFF`) |
| Drafting Grid | `#1B1A17` @ `4.5%` opacity (`64 px`) | World-space grid grounding camera pans |
| Animated Paper Grain | Monochrome noise, `6-8%` multiply, `7.5 fps` | Stepped every 4 frames at `30 fps` |
| Primary Ink | `#1B1A17` | Headlines, primary strokes, pill borders (`~14:1` contrast) |
| Secondary Ink | `#575147` | Dates, subtle metadata (`~6.6:1` contrast) |
| Accent 1 (Warning / Myth) | `#C93B2B` | Rubber stamps, strike-outs, hazard callouts |
| Accent 2 (Mechanism) | `#1E507B` | Diagrams, callout arrows |
| Accent 3 (Spotlight) | `#EAB738` | Translucent highlighter swipes (`rgba(234,183,56,0.44)`, `multiply`) |

-   **Parallax speeds:** Background grid and giant `8-11%` opacity chapter type
    at `0.55x`; midground clippings/maps at `1.0x`; foreground hero cutouts and
    SVG annotations at `1.08x`.
-   **Uniform cutout styling (applied in renderer, never baked into PNGs):**
    Assets of different native resolutions end up with mismatched border widths
    if rims are baked into raw files. Apply them uniformly in SVG/CSS:
    -   `cutout`: SVG `<filter>` with `feMorphology operator="dilate" radius="5"`
        (screen-normalized) filled with `#FAF6EC`, cast shadow `dx="9" dy="13"
        stdDeviation="7"` `rgba(27,26,23,0.24)`, subtle cohesion grade
        `sepia(0.14) contrast(1.06) brightness(1.01)`. Use generous filter bounds
        on wide or flat silhouettes (such as knives or carrots), because tight
        `objectBoundingBox` margins (like `±15%`) clip `~34 px` cast shadows —
        set `y="-85%" height="280%"` (and `x="-40%" width="180%"` for tall thin
        shapes) or switch to pixel-padded `filterUnits="userSpaceOnUse"`.
    -   `clipping`: organic deckled SVG `<clipPath>`, angled `-3°..+3.5°`,
        pinned with translucent tape strips (`rgba(229,214,178,0.78)`), shadow
        `dx="5" dy="8" stdDeviation="5"` `rgba(27,26,23,0.20)`.
    -   `label pill`: `#FAF6EC` fill, `2.5 px solid #1B1A17`, hard offset
        shadow `5 px 5 px 0 rgba(27,26,23,0.18)`, `font-size >= 22 px`, `1-5`
        words max. When sizing dynamic SVG pills with `getBBox()`, explicitly
        await `document.fonts.load(...)` for every active family/weight first
        and center labels with `text-anchor="middle"` so horizontal padding
        stays even.

## 3. Aspect Ratios, Resolutions, and Safe Margins

Keep all essential typography, logos, and callout targets inside the title-safe
margins below (vertical feeds leave extra room for platform top/bottom/right
overlays):

| Format | Resolution | Left / Right margin | Top / Bottom margin | Min label size |
| :--- | :--- | :--- | :--- | :--- |
| `16:9` HD *(default)* | `1920x1080` | `110 px` / `110 px` | `80 px` / `80 px` | `22 px` |
| `16:9` 4K | `3840x2160` | `220 px` / `220 px` | `160 px` / `160 px` | `44 px` |
| `9:16` Vertical | `1080x1920` | `72 px` / `130 px` *(target `x <= 940` cushion)* | `210 px` / `320 px` | `28 px` |
| `1:1` Square | `1080x1080` | `72 px` / `72 px` | `72 px` / `72 px` | `22 px` |
| `4:5` Portrait | `1080x1350` | `72 px` / `72 px` | `90 px` / `110 px` | `24 px` |

*(On `9:16` vertical, leave a `~10 px` cushion inside the `130 px` right margin — `x <= 940` — so expanding 3-digit counters like `100%` never spill past `x = 950` into social platform buttons. Verify every beat against a programmatic safe-margin overlay before full render.)*

## 4. Generating, Segmenting, and Mapping Visual Assets

### Native RGBA assets with `gemini-api image` (`gemini-nano-banana-3`)

Use `gemini-api image` (`gemini-nano-banana-3` default on `v0.8.0+`, `v1beta`
enabled automatically) to write images straight to disk without SDK or base64
boilerplate. Pass `--background transparent` for isolated cutouts and props, or
`--background opaque` for full-bleed plates and backdrops:

```bash
# 1. Generate a style-anchor opaque 16:9 backdrop
HERO=$(gemini-api image \
  "Full-frame 16:9 warm rag-paper editorial gouache backdrop with calm uncluttered upper space, no text, no borders." \
  --background opaque --aspect-ratio 16:9 --image-size 2K \
  --output-mime-type image/jpeg --out assets/raw/backdrop.jpg)

# 2. Generate a style-anchored transparent RGBA cutout prop
gemini-api image \
  "Matching the exact brush texture, palette, and top-left lighting of the reference image: a minimalist isometric brass compass, crisp silhouette edges, zero white outline, zero outer glow, zero drop shadow, and no text." \
  -i "$HERO" --background transparent --aspect-ratio 1:1 --image-size 2K \
  --output-mime-type image/png --out assets/raw/compass.png
```

-   **Style consistency:** Generate one hero plate first, inspect it, and pass
    it via `-i "$HERO"` in follow-up calls so line weight, brushwork, and
    lighting stay cohesive (or pass `--previous-interaction-id` for direct
    iterative edits).
-   **Segmenting or decomposing existing images:** `gemini-api image` also
    supports **object segmentation** (`-i assets/raw/scene.jpg --background
    transparent --output-mime-type image/png --out assets/raw/subject.png`) and
    **layer decomposition** (split a scene into `3-6` full-canvas PNG layers —
    omit `--background`, pass `--output-mime-type image/png --thinking-level
    high`, and iterate returned paths with `--jq '(.paths // [.path])[]'`).
    Verify flags anytime with `gemini-api image --help` or `--dry-run`, and see
    `https://aistudio.google.com/docs/image-generation.md`.

### `assets/manifest.json` minimal schema & programmatic landmarks

Measure exact cutout/plate anchor keypoints programmatically from raw alpha
bounds or landmark pixels in Python (`pillow`/`numpy`) and write them to
`assets/manifest.json` before authoring SVG diagrams, so cables, arrows, and
pointers lock pixel-exact on the first pass instead of eyeballing coordinates:

```json
[
  {
    "id": "compass",
    "path": "assets/processed/compass.png",
    "source_mode": "generated",
    "stage_role": "cutout",
    "width": 1240,
    "height": 1220,
    "aspect_ratio": 1.016,
    "content_bbox": [0, 0, 1240, 1220],
    "has_alpha": true,
    "facing": "right",
    "mirrored": false,
    "landmarks": { "needle_tip": [0.68, 0.24], "center_pin": [0.5, 0.5] }
  }
]
```

### Staging Real Video Clips Deterministically (`30 fps` Frame Sequences)

When a user provides a local video or a **direct URL** containing embedded demo
videos or GIF loops, never drop a live `<video>` tag into parallel headless
Chrome capture tabs (asynchronous video seeking drifts or freezes across worker
tabs). Instead, inspect a contact sheet first to pick the highest-action
`3-6 s` window (trimming out player chrome, dead air, and end-card tails),
pre-extract numbered frames at the stage `fps`, and step them purely from
`timeSec`:

```bash
# Set CLIP (input video), START (seconds), DUR (seconds), and SLUG before running
mkdir -p "assets/clips/${SLUG}"
ffmpeg -y -ss "$START" -t "$DUR" -i "$CLIP" \
  -vf "fps=30,scale=1280:-2:flags=lanczos" -q:v 3 \
  "assets/clips/${SLUG}/f_%04d.jpg"
```

Inside `window.renderAt(timeSec)`, compute `idx = Math.min(totalFrames - 1, Math.max(0, Math.floor((timeSec - clipStart) * fps)))` and draw the preloaded frame onto a `<canvas>` (or update an already-decoded `<img>`) framed cleanly inside the video's art direction. Only pull embedded media from URLs the user directly provided — never scrape videos or images from general web research.

### Accurate map rendering fallback (Natural Earth CC0)

When a topic uses real geography and antique or freehand maps look distorted or
illegible at display width:

-   Use Natural Earth `1:50m` vector data (Public Domain / CC0,
    `https://www.naturalearthdata.com/`).
-   Render deterministically at or above display size (e.g., `2200x1487` in
    conformal Mercator or an equal-area/orthographic projection suited to the
    region) styled in the video's palette, with contrasting adjacent landmasses
    and labels verified at their exact rendered pixel width.
-   Compute normalized `(x, y)` landmark coordinates straight from `(lat, lon)`
    using the exact same projection formula and store them in
    `assets/manifest.json`.

## 5. Graphic Precision and Deterministic Motion

### Tangent-locked SVG arrowheads

Compute tip coordinates and angle mathematically from the path geometry instead
of hardcoding `angleDeg`:

```js
// Works for any SVG <path> command (L, Q, C, A):
const totalLen = path.getTotalLength();
const pTip = path.getPointAtLength(totalLen);
const pPrev = path.getPointAtLength(Math.max(0, totalLen - 2));
const dx = pTip.x - pPrev.x;
const dy = pTip.y - pPrev.y;
const headAngleDeg =
  Math.abs(dx) > 1e-4 || Math.abs(dy) > 1e-4
    ? (Math.atan2(dy, dx) * 180) / Math.PI
    : 0;

// For a quadratic Bezier M fromX fromY Q ctrlX ctrlY toX toY:
const endAngleDeg = (Math.atan2(toY - ctrlY, toX - ctrlX) * 180) / Math.PI;
```

-   **Animated dashed paths:** Keep true `stroke-dasharray` on the visible
    stroke and animate a separate solid white `<mask>` stroke via
    `stroke-dashoffset` so dashes reveal cleanly without sliding.
-   **Zero-overlap background watermarks:** Give every oversized background
    date, chapter number, or word an explicit `exitAt` / `exitDur` that
    completes before the camera brings the next beat's backdrop into view.
-   **Deterministic Canvas 2D / WebGL:** Seed all PRNGs with fixed integers
    (never `Math.random()`). Compute procedural animations directly from
    `timeSec`, or reset and step stateful simulations at a fixed `dt` (e.g.,
    `1 / 120`) from `0` to `timeSec` (or reuse cached snapshots) so any worker
    tab can render any frame index identically out of order.

### Chromium SVG & Wipe-Transition Pitfalls

-   **Zero-height SVG glow collapse:** Applying an `objectBoundingBox`
    `feGaussianBlur` filter to a strictly horizontal or vertical `<line>` /
    `<path>` collapses its filter bbox to `0` and makes the line vanish in
    Chromium. Use `filterUnits="userSpaceOnUse"` or layered dual strokes
    instead.
-   **Centered `<image>` feather masks:** `<mask maskUnits="userSpaceOnUse">`
    clips centered `<image x="-w/2" y="-h/2">` elements to one quadrant; use
    `maskUnits="objectBoundingBox" maskContentUnits="objectBoundingBox"` on
    image feather masks.
-   **Scrim vignette drop-shadow rim:** Never apply `feDropShadow` onto a `<g>`
    that also contains a radial-gradient scrim `<ellipse>` (Chromium draws a
    hard dark oval rim around the scrim); apply text shadows strictly to the
    `<text>` subgroup.
-   **Wipe-transition discipline:** Give `clipPath`-wiped incoming groups an
    opaque backdrop (or fade outgoing to `0` first) so incoming art never
    ghosts over outgoing beats. Conversely, apply `exitFade` strictly to
    outgoing **text/headers**, keeping physical cutouts at `opacity=1` until an
    opaque wipe cleanly covers them so artwork never vanishes ahead of
    connected SVG lines.
-   **Zero tile seams & live `<feColorMatrix>` physics:** Use one overscaled
    drifting backdrop sheet (e.g., `2240x1260` on `1080p`) rather than tiled
    paper/grain textures to eliminate vertical seams. For live optical or color
    physics on painted RGBA cutouts (such as depth-based color shift), animate
    an SVG `<feColorMatrix>` filter directly on the cutout.

## 6. Deterministic Parallel Chrome Capture and `ffmpeg` Mastering

-   **Pre-render motion/transition & safe-box gate (`--stills`):** Before
    running a full MP4 render, export a **Motion & Transition Contact Sheet**
    sampling in-beat motion (`t`, `t+0.5s`, `t+1.0s` per beat) and
    mid-transition frames (`beatStart + 0.18s`), plus a programmatic
    safe-margin overlay (`110/80` on `16:9`; `72L/130R/210T/320B` on `9:16`).
    Catch static beats, wipe leaks, tile seams, low-contrast labels, and margin
    breaches early so you avoid full-video re-renders.

-   **Local static server (`server.mjs`):** Bind strictly to `127.0.0.1` on an
    ephemeral port (`0`). Resolve requested paths against the workspace root
    and reject traversal attempts outside it with `403`.
-   **Browser discovery:** Launch one Chrome/Chromium instance via
    `puppeteer-core`, checking `process.env.CHROME_PATH` first, then standard
    OS paths:
    -   macOS: `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`
    -   Linux: `google-chrome`, `google-chrome-stable`, or `chromium` on `PATH`
    -   Windows: `C:\Program Files\Google\Chrome\Application\chrome.exe` (and
        `Program Files (x86)` / `%LOCALAPPDATA%`)
-   **Parallel tab pool and stall guard (`capture.mjs`):** Open `workers = 4`
    tabs (reduce to `2` for `4K` or low-RAM machines) at the target
    width/height with `deviceScaleFactor: 1`, and set a bounded Puppeteer
    `protocolTimeout` (e.g., `45_000 ms`). Explicitly await
    `document.fonts.load(...)` for every needed weight/family plus
    `document.fonts.ready` and image decoding before setting
    `window.__SCENE_READY__ === true`. For each frame `i` (`timeSec = i / fps`):
    1.  `await page.evaluate((t) => { window.renderAt(t); void document.documentElement.offsetHeight; }, timeSec);`
    2.  Capture PNG via CDP `Page.captureScreenshot({ format: 'png',
        fromSurface: true, optimizeForSpeed: true })` wrapped in a `~20 s`
        per-frame timeout watchdog; if a tab stalls, close and reopen it,
        re-wait for `window.__SCENE_READY__`, and retry the frame.
    3.  Store buffers in a `Map` keyed by `i` and flush **strictly in order**
        to `ffmpeg` `stdin`, awaiting `drain` on backpressure.
-   **Non-destructive CLI flags and atomic writes:** Support `--out`,
    `--audio`, `--stills`, `--export-cues`, `--fps`, `--workers`, and per-slot
    asset override flags. Stream `ffmpeg` into a sibling temp path (such as
    `output/<slug>.tmp.mp4`) and atomically rename to `--out` only after
    `ffmpeg` exits `0`, so a stalled run never overwrites a working master.

### Broadcast `ffmpeg` mastering flags

Some FFmpeg builds drop `color_primaries` and `color_transfer` to `unknown`
after `scale` (or `-c:v copy`) unless written into the H.264 VUI bitstream and
MP4 `colr` atom. Keep `setparams`, `-bsf:v h264_metadata`, and `+write_colr`
below. Replace `30` with the chosen `fps` and omit `-i audio/master_mix.wav` /
`-map 1:a:0 -c:a ...` only if the user asked for a silent video:

```bash
# Set DURATION (seconds) and SLUG before running
ffmpeg -y \
  -f image2pipe -vcodec png -framerate 30 -i - \
  -i audio/master_mix.wav \
  -vf "scale=in_range=full:out_color_matrix=bt709:out_range=tv,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709" \
  -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -r 30 \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -bsf:v h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1 \
  -map 0:v:0 -map 1:a:0 -c:a aac -b:a 192k -ar 48000 -ac 2 -t "$DURATION" \
  -movflags +faststart+write_colr "output/${SLUG}.tmp.mp4" && \
mv -f "output/${SLUG}.tmp.mp4" "output/${SLUG}.mp4"
```

*Tip:* Always extract QC frames as `.png` (`ffmpeg -ss "$T" -i "output/${SLUG}.mp4" -frames:v 1 frame.png`) so default `mjpeg` does not fail on TV-range `yuv420p`.
