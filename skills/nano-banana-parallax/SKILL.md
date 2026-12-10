---
name: nano-banana-parallax
description: >-
  Builds scroll-driven 4K multi-plane 2.5D parallax storytelling websites using
  Gemini Nano Banana 3's native transparency and Playwright contrast QA. Use
  when creating an immersive scroll-driven 2.5D microsite or layered visual
  story.
license: Apache-2.0
metadata:
  author: Google Gemini
  origin: gemini-original
  version: "1.0.0"
---

# Nano Banana Parallax

Follow this five-stage workflow to plan, generate, engineer, and verify a
self-contained `4K` (`3840 x 2160`) scroll-driven parallax site.

---

## 1. Plan the Whole Frame Before Generating Anything

Unless the user specifies otherwise, plan **5 to 6 scenes** organically from the
brief: a full-bleed opening cover, at least **3 distinct middle story scenes**,
and a closing finale. Before writing an image prompt or a line of code, draft a
**Shot, Sightline & Continuity Plan** covering four things:

1.  **Lead With a Full-Bleed Opening Cover (Giant Title + No Top Chrome at
    `p = 0`):** Open like a cinema title card rather than a conventional webpage
    header:

    -   **Hide top chrome at `p = 0`, then reveal minimal corner anchors:**
        Leave the opening frame free of header elements (`opacity: 0;
        visibility: hidden; pointer-events: none` or `inert` so hidden controls
        are not Tab-focusable). Once scrolling starts, reveal only a
        transparent, bar-free corner header with generous top padding: the
        **brand wordmark top-left** (returns to top) and **`1-2` solid or
        crisply bordered CTA buttons top-right** (opening `<dialog>` modals).
        Skip chapter-jump nav links and floating pill bars so top-center
        photography stays unobstructed (add section links only if the brief
        explicitly asks for jump navigation).
    -   **Monumental Z-Sandwiched Cover Title:** Place a giant,
        subject-authentic cover title (e.g.
        `clamp(3.5rem, min(11vw, 18dvh), 11rem)`) **inside the shared `16:9`
        layer stack, sandwiched in Z-order between `z-scene` (behind) and a
        `z-mid` or `z-near` foreground layer (in front)**. Letting a foreground
        silhouette (archway, architectural monolith, mountain ridge, product
        bottle, portrait subject, or overhanging boughs) partially overlap the
        bottom or outer edge of the letters - while keeping the title
        immediately readable - delivers unmistakable 2.5D depth on frame one
        (especially with subtle pointer parallax). As scroll begins, drift and
        fade the title out at its own mid-depth speed while the foreground
        pushes past the camera.

2.  **Target 3 Real Depth Planes Per Scene (`z-scene` + `z-mid` + `z-near`) &
    Block All Zones Together:** Compose every chapter as one unified `16:9`
    frame so foreground depth, background hero, and typography reinforce each
    other. Aim for **3 distinct image planes (`z-scene` + `z-mid` + `z-near`)**
    on the opening cover and most chapters (reserve 2-plane stacks for tight
    macro or intimate beats where a third plane would crowd the frame). Vary
    framing across chapters (diagonal counter-balance, left/right asymmetry,
    centered headline over open space, bottom-third cinema framing, overhead
    aperture, macro study, wide horizon):

    -   **Background hero & sightline (`z-scene` / `z-far`):** The primary focal
        landmark, person, object, or leading line and the open region where it
        reads unobstructed.
    -   **Midground subject plane (`z-mid`):** Grounded closer element bled off
        the bottom or side edge (table, doorway, plinth, subject silhouette,
        stone wall, bench) in an open counter-balance zone, drifting faster than
        `z-scene`.
    -   **Near-lens foreground frame (`z-near`):** Close elements `0.5-2m` from
        the lens along `1-2` outer borders or an aperture shell (foliage,
        overhanging eaves, architectural reveal, tools, pendant lamp, doorway
        frame) drifting `2x-3x` faster than `z-scene` with opposing pointer
        parallax and optional shallow-DOF bokeh.
    -   **Open copy pocket (generous breathing room):** Optimize desktop framing
        for `16:9` while keeping mobile clean and functional. Reserve a calm,
        low-detail zone (sky, wall, shadow, open water) tall enough for the
        headline AND the **last line of body or footer text** on both `16:10`
        and `16:9` viewports, with generous inset margins or centered placement
        in open space rather than hugging the top-left corner by default.

3.  **Mix Three Within-Scene Depth Mechanisms:** Vary chapters across
    **window / aperture splits** (interior, doorway, greenhouse frame,
    soundhole, or canopy on `z-near` with a transparent opening over a separate
    `4K` distant world `z-far`), **near-lens edge framing** (outer-border
    `z-near` props at `2x-3x` speed), and **midground subject separation**
    (compose `z-scene` *without* the closest grounded object and place it on
    `z-mid`, bled off the bottom edge in a simpler counter-balance zone).

4.  **Plan Continuous One-Way Transitions & Optional Optical Focus:** Carry
    camera momentum in one physical direction between adjacent chapters (or
    open/close through a real native barrier), ensuring every moving foreground
    layer clears `100%` of the viewport before culling. Treat these mechanisms
    as **examples and inspiration, not a checklist** - invent whatever camera
    movement fits your subject:

    -   *Zooming forward* through an opening, window, or parted foliage already
        framing the outgoing scene until it clears the viewport.
    -   *Tracking laterally or tilting vertically* past a solid native element
        (column, tree trunk, wall pier, counter lip, ledge); keep both `4K`
        plates at `opacity: 1` and mask the incoming scene (`clip-path`) inside
        the object's opaque spine to avoid double-exposure ghosting.
    -   *Lifting an overhead element* (awning, curtain, *noren*, low bough)
        **already resting at the top of the outgoing scene** smoothly off the
        top edge as you step forward.
    -   *Parting symmetrical doors, shutters, or curtains* that close completely
        across the frame before swapping scenes behind the seam, then open
        offscreen (or to uncluttered outer flanks on mobile).
    -   *Pure camera pan or tilt* across shared sky, water, or darkness with
        zero wipe prop.
    -   *Selective optical focus (`1-3` moments, optional):* Defocus close
        foreground (`filter: blur(...)`) while zooming past into sharp distance,
        softly rack-focus a detailed background behind a reading beat before
        racking back sharp, or add subtle bokeh to ultra-close edge props. Reset
        `el.style.filter = "none"` once blur nears zero to free GPU surfaces.

---

## 2. Craft Subject-Authentic Identity, Typography & Copy

Design the visual system freshly from first principles rather than adapting
HTML, CSS, or layouts from prior builds.

-   **Copyright-safe inspiration intake:** Visually inspect any user-supplied
    moodboards and distill medium, texture, palette, and light direction into a
    1-sentence text **Style Anchor**. Pass `--ref` only with your own generated
    `4K` plates (or user-owned subject/product assets meant to appear on
    screen).
-   **Subject-authentic typographic voice:** Match fonts to the subject's
    personality and audience: bold geometric or neo-grotesk sans-only for
    modernist architecture or contemporary brands, condensed poster sans for
    music or outdoor events, characterful slab serif for craft workshops or
    bakeries, refined transitional or high-contrast serif for heritage venues or
    weddings, playful expressive display for illustrated stories, or clean
    humanist sans with technical accents for explainers. Let imagery guide
    alignment (left, right, centered, or bottom-third) rather than one fixed
    template.
-   **Warm, direct human copy:** Write like a real person welcoming a friend or
    customer, using concrete product details over vague sensory fluff. Start
    every beat directly with a natural `4-8` word headline and `1-2` relaxed
    sentences. Headlines explain why this matters, what sets the subject apart,
    or what the visitor gets, instead of narrating what is already visible in
    the photo.
-   **Clear interactive hierarchy & full-screen finale:** Pair the post-scroll
    corner header with solid or crisply bordered CTA buttons, and close on a
    complete multi-plane `4K` scene with clear controls opening native
    `<dialog>` modals for a menu, RSVP, schedule, or inquiry sheet.
-   **Natural contrast first:** Default to `text-shadow: none` and transparent
    copy blocks by pairing high-contrast ink with calm negative space (`45-55%`
    uncluttered frame). If verification shows marginal contrast and
    repositioning or rack-focus is unsuitable, add a soft, generously feathered
    `::before` `radial-gradient(closest-side, ...)` fading to zero before any
    box edge shows; reserve subtle `text-shadow` as a rare fallback on an
    isolated line proven to need it.

---

## 3. Generate & Check `4K` Assets Layer-by-Layer

Install once (`cd {skill_dir}/scripts && npm install && npx playwright install chromium`).
Run `{skill_dir}/scripts/layer_pipeline.mjs` with
[prompt recipes](references/prompt-recipes.md) and full command templates/flags
in [pipeline CLI reference](references/pipeline-cli.md). Prefer sequential `4K`
calls (or at most `2` concurrent, falling back to sequential on rate-limit or
HTTP errors) to avoid rate limits and 4K timeouts.

-   **API key & environment:** `layer_pipeline.mjs` calls `@google/genai` only
    at asset-generation time (the shipped static site makes zero runtime API
    calls and contains no keys). Export `GEMINI_API_KEY` (or `GOOGLE_API_KEY`)
    and optional `GEMINI_IMAGE_MODEL` (default `gemini-nano-banana-3`), or pass
    `--env-file=.env` from a `.env` outside the repo. Keep keys out of source
    code, CLI flags, repositories, and `dist/`; if unset, ask the user to export
    one before generating.

1.  **Step A - Generate `z-scene` with explicit spatial zones:** Name where the
    hero landmark, tall uncluttered copy pocket, and simpler `z-mid`/`z-near`
    corner/margins sit. Run `generate --background opaque` then `export-base` to
    write `assets/layers/sN-scene-3840.webp`.

2.  **Step B - Inspect `z-scene` visually BEFORE prompting `z-mid` / `z-near`:**
    Image generators drift, so verify two gates right after `z-scene` renders:

    -   **Sightline & foreground pockets:** Confirm the hero sightline is open
        and planned `z-mid`/`z-near` zones are unobstructed. If a landmark
        landed in a foreground zone, re-generate `z-scene`, pan within overscan,
        or move that layer to an open counter-balance corner before Step C.
    -   **Last-line vertical clearance:** Trace where the **lowest line of body,
        CTA, or address text** lands on short `16:9` screens (`1366x768`, where
        nav + headline + body/actions span `10%` to `56-62%` height). If a dark
        treeline, high horizon, or busy ledge intrudes, re-roll with a lower
        horizon or plan optical rack-focus / a soft veil now.

3.  **Step C - Generate `z-mid` and `z-near`, clean RGBA & measure bounds:**
    Pass `--background transparent --ref work/sN_scene_raw.png` on all `z-mid`,
    `z-near`, and `z-wipe` layers so `gemini-nano-banana-3` outputs native
    4-channel RGBA PNGs. Match `z-scene`'s exact **camera elevation angle,
    real-world physical scale relative to nearby objects, and believable surface
    contact** (no top-down cutouts over eye-level rooms, oversized props next to
    furniture, or legless tables floating over water). Process each cutout via
    `clean-rgba --bleed <R,G,B>` and verify bounds/anchored borders via
    `inspect-alpha`. Use `clean-rgba --flip-x` only when mirroring into the
    opposite corner preserves directional light (re-generate under strongly
    one-sided sunlight), and `--split-left`/`--split-right` for symmetrical
    parting doors or shutters.

---

## 4. Engineer the Stage & Elastic Framing

-   **Fixed stage + shared `16:9` overscan container:** Use a
    `position: fixed; inset: 0;` full-viewport stage over a scroll-height spacer
    (avoids Chromium's HiDPI `position: sticky` clip limits on tall tracks).
    Stack all `16:9` layers inside one shared `16:9` cover-sized container with
    `6-10%` overscan so foreground cutouts stay aligned with `z-scene` across
    aspect ratios and subtle parallax never exposes empty edges.
-   **Height-aware copy scaling:** Tie display sizes and vertical offsets to
    width and height (e.g. `clamp(..., min(3.2vw, 5.2dvh), ...)`) so copy
    compresses cleanly on short `16:9` laptops instead of hitting bottom props
    or mid-frame horizons.
-   **Asymmetric edge-clamp + scene pan:** On edge-anchored RGBA cutouts, clamp
    only *inward* travel so cut borders stay offscreen; allow unrestricted
    *outward* tucking (`+tx` right-, `-tx` left-, `+ty` bottom-, `-ty`
    top-anchored, freely `10-30%+` past the anchored edge) since inner edges are
    transparent. Pair with `z-scene` pan offsets within overscan
    (`scale(1.12-1.22)` gives `+-6%-11%` headroom) to open sightlines around key
    landmarks.
-   **Reliable `4K` loading, strict wipe boundaries & culling:** Omit
    `decoding="async"` on layer `<img>` tags so newly revealed `4K` WebPs render
    without blank flashes, and asynchronously warm-decode offscreen `4K` layers
    (`img.decode()`) after Beat 0 boots. Activate each incoming scene strictly
    inside its wipe or closed-door window (zero pre-activation padding before
    `clip-path` engages) so later-DOM scenes cannot flash unclipped over the
    outgoing scene. Cull layers (`visibility: hidden`, clearing `will-change`
    and resetting `filter: none`) only once `100%` occluded or offscreen,
    keeping `<= 6` active `4K` textures at any scroll `p`. Gate the boot loader
    on `img.complete && img.naturalWidth > 0` (`load` + `error` + timeout) for
    Beat-0 layers instead of `Promise.all(img.decode())`; in `?screenshot=1`
    mode hide it immediately with `display: none` so fades cannot ghost into QA
    captures.
-   **Reversible state & motion accessibility:** Drive all transforms,
    visibility, and active nav states as a pure reversible function of scroll
    progress `p`. Give `z-scene`, `z-mid`, and `z-near` distinct scroll speeds
    plus subtle opposing fine-pointer parallax (disabled on `pointer: coarse`
    and `prefers-reduced-motion: reduce`). Wire every visible button and link to
    a real scroll jump or `<dialog>` action.

---

## 5. Verify Across Viewports & Run Pixel-Contrast QA

1.  **Deterministic QA hooks in `app.js`:** Support `?p=<0..1>`, `?screenshot=1`
    (disables scroll smoothing, hides `#stage-loader` immediately once visible
    `<img>` load and `document.fonts.ready` resolve, waits `2`
    `requestAnimationFrame` ticks, sets `document.body.id = "screenshot-ready"`,
    and optionally populates `window.__QA_TEXT_BOXES__` - schema in
    [pipeline CLI reference](references/pipeline-cli.md)), and
    `?reducedMotion=1`.

2.  **Playwright capture + automated pixel-contrast QA:** Start a local static
    preview server (`npx serve -l 8124 .` or `python3 -m http.server 8124`) and
    run `{skill_dir}/scripts/qa_capture.mjs` (flags in
    [pipeline CLI reference](references/pipeline-cli.md)). It captures
    `1440x900` (`16:10`), `1366x768` (`16:9` laptop), `390x844` (mobile visual
    review), `?reducedMotion=1` (`prefers-reduced-motion: reduce` emulated), and
    transition boundaries (`start - 0.001`, `start`, `25%`, `50%`, `95%`),
    extracts visible DOM text boxes + computed colors, and runs `check-contrast`
    automatically on desktop viewports (`1440x900` and `1366x768`).

3.  **Pixel-contrast thresholds & standalone `check-contrast`:** Visual skimming
    misses low-contrast small text and partial treeline overlaps. You can also
    run `layer_pipeline.mjs check-contrast` standalone via `--boxes` or
    `--region`. It enforces median WCAG 2.1 (`>= 4.5:1` body/small, `>= 3.0:1`
    large display), worst-15% pixels, `3x2` sub-cell minimums, bottom-30%
    last-line contrast, and background luminance variance (`bg_std` for
    horizon/clutter crossings), exiting non-zero until all failures are fixed.
    For a Z-sandwiched opening cover title, pass `--cover-allow-busy-bg` in
    `qa_capture.mjs` (scoped to cover title only); standalone `--allow-busy-bg`
    applies globally, so use it only on a single cover-title region while
    keeping strict checks on all body beats, chapter headlines, buttons, and nav
    links.

4.  **Side-by-side visual review:** Inspect each chapter's raw
    `sN-scene-3840.webp` plate alongside live desktop, mobile, and
    `?reducedMotion=1` captures (including around culling boundaries) to
    confirm:

    -   **Cohesive photograph test:** Every composite reads as one real
        photograph shot with one camera; rescale, reposition, or re-generate any
        `z-mid`/`z-near` layer whose perspective angle, physical scale relative
        to nearby objects, or missing ground contact breaks believability.
    -   **Unobstructed hero sightlines:** Standalone composites can look natural
        while hiding `z-scene`'s best landmark, so check against the raw plate
        to confirm no foreground layer covers a face, peak, landmark, or focal
        detail.
    -   **Last-line clearance & generous spacing:** The bottom edge of the
        lowest line of body, button, or address text clears any horizon,
        treeline, or foreground prop on both `1440x900` and `1366x768`, with
        comfortable edge breathing room instead of hugging corners when space
        permits.
    -   **Parallax & transition integrity:** Visible within-scene parallax
        between early and late chapter captures, clean one-way transitions with
        **zero pre-wipe boundary flashes** (check `start - 0.001` and `start`
        seams alongside `25%`, `50%`, `95%`), and zero mid-screen culling pops.

5.  **Clean delivery:** Build in a clean project directory, prune unreferenced
    `work/` and temporary QA captures from the static bundle (`index.html`,
    `styles.css`, `app.js`, `assets/`), verify the clean bundle on a local
    preview server (`npx serve .` or equivalent), and deliver the self-contained
    static directory ready for any static host.

---

## 6. Things to Avoid

Keep the visual craft, motion, and copy effortless by steering clear of these
common failure patterns:

**Visual & Motion Pitfalls**

-   **Flat 1-layer chapters, 2-layer monotony, or fake CSS gradient-veil
    parallax:** Target `3` real visual planes (`z-scene` + `z-mid` + `z-near`)
    on the opening cover and most chapters so depth feels lush rather than a
    single foreground prop over a backdrop.
-   **Cluttered opening covers:** Keep the top navigation bar hidden at `p = 0`
    so the giant cover title and 3-plane hero image land cleanly on arrival,
    revealing navigation once scrolling starts.
-   **Isolated cutouts on plain color washes or floating unanchored
    mid-screen:** Ground every chapter (including the finale) on a complete `4K`
    full-bleed environment, and bleed foreground cutouts cleanly off `1-2` outer
    edges so cut seams stay invisible. *(Exception: uniform deep-water abyssal
    columns or cut-paper collages where floating planes are intrinsic to the
    medium, and even there the base plate should be richly textured.)*
-   **Same-edge "yo-yo" transition wipes:** Dropping a prop in from an edge and
    pulling it straight back out the same edge (`Math.sin(Math.PI * t)`) looks
    mechanical. Keep transitions strictly one-way or symmetrical doors.
-   **Unmotivated arches, 3-sided U-frames, sharp-room opacity crossfades, or
    fake RGBA fog/steam cutouts:** Bake atmosphere directly into the `4K` plate
    and hide scene swaps behind solid spines or closed doors.

**Copy & UI Clutter**

-   **Eyebrows or kickers above headlines:** Start beats directly with the
    headline; kickers add noise and frequently fail contrast.
-   **UI numbering or Roman numerals** (`01`, `02`, `I`, `II`, `Stage 1`,
    `01 / 04`) in nav links, chapters, cards, or timelines: Name sections in
    plain words (only factual quantities belonging to the story belong in
    prose).
-   **Scroll cues** (`Scroll to explore`, animated mouse icons), **em-dashes
    (`U+2014`) / en-dashes (`U+2013`)** (use periods, commas, colons, or regular
    hyphens `-`), and **pure `#000000` / `#ffffff` tokens**.
-   **Heavy top navbars & chapter-jump clutter:** Avoid floating pill navbars,
    opaque full-width header strips, or unnecessary middle chapter-jump links
    across the top of full-bleed photography. Once scrolling begins, stick to a
    transparent wordmark top-left and `1-2` clean CTA buttons top-right.
-   **Underline clutter:** Stacking underlines across links and actions makes
    screens look busy; prefer clean buttons or un-underlined links.
-   **Overused AI mood clichés:** Avoid repetitive atmospheric filler words like
    `"quiet"`, `"quietly"`, `"unhurried"`, `"whisper"`, or `"honest"` (unless
    literally relevant) in headlines and body copy.
-   **Generic template chrome:** Version stamps (`v1.0`, `BETA`), decorative
    status dots, rotated vertical text, `<br>`-*italic* headline splits,
    excessive middle-dots (`<= 1` per line), overlaid tags or fabricated photo
    credits on imagery, atmospheric time/weather strips unrelated to the brief,
    or fake `<div>`-drawn product UI mockups.
