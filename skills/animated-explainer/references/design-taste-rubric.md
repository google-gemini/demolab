# Design Taste Rubric & Reference-Link Art Direction Protocol

Use this reference at two gates: **Phase 1 Sign-Off** (before animating scenes)
and **Phase 5 Design Taste Audit** (alongside script-blind accuracy QC on
settled `.png` keyframes). Its purpose is to keep every explainer visually
distinctive, grounded in bespoke imagery, and free of sterile all-vector
slide-deck monotony.

--------------------------------------------------------------------------------

## 1. Reference-Link and Brand-Style Art Direction Protocol

Whenever a user provides a URL (blog post, product page, launch announcement,
docs site), screenshot, or brand guide, **visually inspect it before designing
a single frame**:

1.  **Visually Capture First (SEE, Don't Just Scrape Text):**
    -   Inspect the page's actual rendered visual identity — not only its body
        copy or benchmark tables.
    -   Capture headless Chromium viewport screenshots (`1440x900` or full-page
        hero crops) and/or inspect the page's hero cover artwork, photography,
        3D/illustration treatment, card styling, and data graphics before
        drafting `story/design_system.md`.
2.  **Extract Visual DNA:**
    -   Sample exact hex colors from the page's hero artwork and editorial
        surfaces (ground, secondary surface, primary/secondary ink, and `1-3`
        semantic accents) — never default to generic browser chrome or a white
        SaaS card template.
    -   Document the lighting and material language (e.g., moody dark studio
        optics, sunlit editorial print, warm rag cardstock, cyanotype drafting
        vellum), typography weight hierarchy, layout negative-space ratio, and
        imagery-to-diagram balance.
3.  **Build a Style-Anchored Generated Asset Suite:**
    -   Generate **one opaque 16:9 (or target-aspect) hero style-anchor plate**
        with `gemini-api image --background opaque` capturing that exact visual
        DNA (zero embedded text, zero borders).
    -   Inspect the generated style anchor side-by-side against the captured
        reference to verify color temperature, material texture, and lighting
        fidelity.
    -   Chain `4-6` supporting plates and transparent RGBA cutouts via
        `-i "$HERO"` so every beat — opening, middle mechanisms, and closing
        payoff — inhabits the same visual world.
4.  **Pull Real Assets from User-Provided URLs (Never from General Research):**
    -   **Direct user-provided URLs:** When the user explicitly hands you a URL
        (blog post, product page, project page, docs site, or portfolio),
        inventory and pull real embedded assets from **that page** — embedded
        demo videos, `<video>` / GIF loops, product photography, UI
        screenshots, or key diagrams — so the video shows real live work
        instead of narrating static benchmark charts. Trim dead air, strip
        player chrome and end-card tails, and stage video clips as
        deterministic `30 fps` frame sequences inside sleek art-directed
        viewports matching the page's visual world.
    -   **General web research (strict boundary):** Do **not** scrape or pull
        images, graphics, or video clips from arbitrary web pages discovered
        during general background research. For general-research topics,
        translate verified facts into original style-anchored `gemini-api image`
        assets and deterministic SVG/Canvas diagrams (using verified PD/CC0
        archival media only when explicitly requested).
    -   **Narrative distillation:** Distill dense pages down to **one clear
        narrative angle** (letting pulled demos and visual metaphors carry the
        story rather than dumping 10 metrics onto back-to-back slides).

--------------------------------------------------------------------------------

## 2. Rich Imagery vs. All-Vector Slop Guardrail

Even when a prompt asks for a **"clean editorial"**, **"Swiss modernist"**,
**"technical blueprint"**, or **"modern tech"** aesthetic, resist turning the
video into flat vector boxes on a solid background:

-   **Anchor key beats in bespoke imagery:** Pair deterministic SVG/Canvas
    diagrams, callouts, and charts with bespoke generated hero plates,
    atmospheric backdrops, tactile surface textures, and transparent RGBA
    object cutouts (`gemini-api image`) so every diagram sits inside a rich,
    art-directed material world.
-   **Distribute imagery across the whole runtime:** Plan **`4-7` style-anchored
    generated (or user-supplied photographic/illustrated) assets** spread across
    opening, middle, and closing beats. Relegating `<= 2` generated assets to
    intro/outro corners while middle beats degrade into bare vector slides is
    an automatic taste blocker.
-   **Respect pure-procedural exceptions only when explicit:** Only build a
    100% procedural Canvas/WebGL or pure-vector piece when the user explicitly
    requests pure geometric/procedural graphics (e.g., an algorithmic shader or
    mathematical proof) — and even then, craft lighting, paper/grain depth, and
    spatial staging intentionally.

--------------------------------------------------------------------------------

## 3. 7-Dimension Design Taste Evaluation Rubric (1–5 Scale)

Score every dimension honestly on settled full-resolution `.png` keyframes
(contact sheet + targeted 1:1 crops):

| Dimension | What Great (`5`) Looks Like | What Weak (`<= 3`) Looks Like |
| :--- | :--- | :--- |
| **D1. Art Direction & Visual Identity Fidelity** | Unmistakable, subject-matched (or reference-derived) visual world with cohesive palette, lighting, and material texture from first frame to last. | Generic default dark/light template, ignored reference-link artwork, or clashing aesthetics mid-video. |
| **D2. Imagery Richness & Mixed-Media Craft** | Key beats anchored in bespoke style-anchored generated plates/cutouts (or real photography/illustration) seamlessly paired with crisp deterministic diagrams. | Flat all-vector slide deck (`> 40%` bare charts/boxes), sterile solid backgrounds, or `<= 2` generated props stuck in corners. |
| **D3. Composition, Hierarchy & Breathing Room** | One clear focal point per beat, calm negative space, respected safe margins (`110/80` 16:9; `72/130/210/320` 9:16), balanced eye flow. | Crowded dashboard layouts, competing focal points, clipped edges, or elements encroaching on safe margins. |
| **D4. Typography & Contrast Discipline** | Clean offline font pairing (`1-2` families), clear weight hierarchy, WCAG AA contrast (`>= 4.5:1` labels, `>= 3:1` display), readable sizing (`>= 22 px`, `>= 28 px` on `9:16`), punchy `1-5 word` labels. | Low-contrast text, micro-labels, cluttered multi-clause sentences, inconsistent pill padding, or clipped glyphs. |
| **D5. Style Anchor & Asset Cohesion** | Unified light direction, color grading, rendering medium, and clean RGBA silhouettes across all cutouts/plates; zero halos or baked shadows. | Unanchored style drift across assets, sticker outlines or double shadows, oval/"egg" crops, or mismatched stock line icons. |
| **D6. Visual Storytelling & Metaphor Clarity** | Visuals physically or spatially explain causal mechanisms so a muted viewer grasps the "why" immediately. | Decorative clip-art, repetitive bar-chart slides, or visuals disconnected from what the narrator is explaining. |
| **D7. Motion Choreography & Beat Pacing** | Purposeful camera moves, clean transitions with zero text overlap, settled reading holds, and at least one breathing-room beat. | Ghosting cross-fade headline collisions, monotonous Ken Burns pans, frantic cuts, or unreadable brief flashes. |

--------------------------------------------------------------------------------

## 4. Banned Visual Anti-Patterns (Auto-REVISE)

Any single occurrence below triggers an automatic **REVISE** regardless of
numeric average:

1.  **All-Vector Slide-Deck Monotony:** `> 40%` of runtime composed solely of
    flat vector charts, boxes, or simple primitives on plain backgrounds, or
    `<= 2` generated assets relegated to intro/outro corners.
2.  **Generic SaaS Bento / QBR Cards:** Rounded white card grids with drop
    shadows, generic pill badges, and gradient headline gimmicks (unless
    explicitly depicting real product UI).
3.  **Orphan Stock / Line Icons:** Generic monochrome UI icons (magnifying
    glass, shield, gear, lightbulb) dropped alongside rich illustrated, 3D, or
    editorial artwork.
4.  **Benchmark-Dump / Text-Wall Slides:** Packing `> 1` core claim or `> 2`
    data series into a single beat, or using multi-clause paragraphs instead of
    `1-5 word` on-screen beats.
5.  **Unanchored Style Drift:** Generating images without passing
    `-i <style_anchor>`, causing medium, brushwork, lighting, or palette shifts
    between scenes.
6.  **Ghosting Cross-Fade Collisions:** Outgoing titles or labels still visible
    while incoming headlines fade in over the same area.
7.  **Text-Only Reference Ingestion:** Extracting claims from a user-provided
    URL while ignoring its actual rendered artwork, color system, and visual
    tone.

--------------------------------------------------------------------------------

## 5. Explicit PASS / REVISE Gates & Workflow Checkpoints

### Gate Thresholds

-   **PASS:** Average score **`>= 4.2 / 5.0`**, **ZERO dimensions `< 4`**, and
    **ZERO Banned Anti-Patterns**.
-   **REVISE (Block):** Average `< 4.2`, **OR** any single dimension `<= 3`,
    **OR** any Banned Anti-Pattern detected. Route concrete, timestamped fix
    instructions to `visuals` and/or `animator`, re-render affected beats, and
    re-verify settled full-resolution `.png` frames until PASS.

### Two Mandatory Checkpoints

1.  **Phase 1 Sign-Off (Pre-Animation):** Before building scenes, check
    `story/design_system.md`, `ASSET_WISHLIST`, and the first generated
    style-anchor hero image against **D1, D2, and D5** (plus visual fidelity to
    the captured reference screenshot when a URL or brand guide was provided).
    Confirm at least `4-7` style-anchored assets span opening, middle, and
    closing beats.
2.  **Phase 5 Design Taste Audit (Post-Render):** Run alongside the fresh
    script-blind factual QC pass on full-resolution settled `.png` keyframes
    (via downscaled contact sheet + targeted 1:1 crops). Record all 7 dimension
    scores, any flagged anti-patterns, and before/after fixes in `qc/report.md`.
