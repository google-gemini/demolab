# Animated Explainer

Build crisp, art-directed animated explainer videos for any topic, reference
link, visual style, duration, and aspect ratio — rendered frame-by-frame in
headless Chromium from a deterministic HTML/SVG/Canvas stage, anchored with
style-consistent Nano Banana 3 plates and transparent cutouts, locked to
word-level Gemini TTS narration timings, scored with Lyria instrumental music
and procedural micro-SFX, and audited end-to-end with both a 7-dimension design
taste gate and a fresh script-blind multimodal video review.

![Kitchen science explainer animated preview](examples/knife-cuts-preview.gif)

## Visual Gallery

The skill adapts its medium, palette, typography, motion grammar, and sound
design to each topic (or user-provided reference URL / brand guide) rather than
forcing one house template or falling back to flat vector slides. Just describe
what you want naturally — the skill infers resolution, pacing, safe margins,
generated-imagery asset plans, and sound design automatically.

### 1. Editorial Cutout Collage — Kitchen Science (`~55 s`)

> *"Make an animated explainer on why a dull knife actually changes how your
> food tastes, covering plant cell walls, proper slicing technique, and matching
> cuts to the pan, in a tactile paper-cutout collage style."*

![Kitchen science 6-beat storyboard](examples/knife-cuts-storyboard.jpg)

### 2. Illustrated Storybook Gouache — Nature & Physics (`~51 s`)

> *"Make a cozy winter storybook animated explainer on why classic snowflakes
> always have six sides, starting with water molecules in a freezing cloud and
> ending with a snowflake landing on a knitted mitten."*

![Snowflake science explainer animated preview](examples/snowflake-science-preview.gif)

![Snowflake science 6-beat storyboard](examples/snowflake-science-storyboard.jpg)

### 3. Technical Blueprint Schematic — Optical Physics (`~60 s`)

> *"Make an animated explainer on how fiber-optic cables carry light around
> corners, in a technical blueprint style."*

![Fiber optics explainer animated preview](examples/fiber-optics-preview.gif)

![Fiber optics 6-beat storyboard](examples/fiber-optics-storyboard.jpg)

### 4. Clean Editorial Motion Graphics — Urban Systems (`~57 s`)

> *"Explain why widening highways still creates traffic jams, in a clean modern
> editorial motion graphics style."*

![Highway traffic explainer animated preview](examples/highway-traffic-preview.gif)

![Highway traffic 6-beat storyboard](examples/highway-traffic-storyboard.jpg)

### 5. Vertical Risograph Print (`9:16`) — Coffee Extraction (`~25 s`)

> *"Make a quick vertical explainer on why over-extracted coffee tastes bitter
> and how a coarser grind fixes it, in a bold risograph print style."*

![Coffee extraction vertical explainer animated preview](examples/coffee-extraction-preview.gif)

![Coffee extraction 4-beat vertical storyboard](examples/coffee-extraction-storyboard.jpg)

See [references/prompt-recipes.md](references/prompt-recipes.md) for full output
breakdowns of all five videos, a Reference-Link / Brand-Style adaptation prompt
example, modality prompt patterns, and troubleshooting.

## Capabilities & Supported Formats

-   **Reference-link & brand-style art direction:** Share any URL (product
    page, blog post, project page, docs), screenshot, or brand guide and the
    skill visually captures its rendered artwork first, extracts exact palette
    and lighting DNA, and can pull real embedded media or demo clips directly
    from **that user-provided URL** (playing them deterministically at `30 fps`
    instead of narrating charts — while keeping general web research 100%
    original/generated).
-   **Rich mixed-media visual directions:** Editorial cutout collage,
    illustrated storybook / gouache, editorial motion graphics, technical
    blueprint schematic, 2.5D layered photo / mixed media, risograph /
    screenprint, and deterministic Canvas 2D / lightweight WebGL simulations —
    always anchoring key beats with bespoke Nano Banana 3 plates and
    transparent cutouts rather than sterile all-vector slides.
-   **Formats & pacing:** `16:9` HD (`1920x1080`, default) and 4K (`3840x2160`),
    `9:16` vertical (`1080x1920`), `1:1` square (`1080x1080`), and `4:5`
    portrait (`1080x1350`); `30 fps` or `60 fps`; `15 s` teasers up to `3 min`
    deep dives.
-   **Audio pipeline:** Single-take narration (`gemini-api tts` with
    `gemini-3.8-flash-tts`), word-level alignment (`gemini-api transcribe` with
    `gemini-transcribe-1`), vocal-audited instrumental underscore
    (`gemini-api music` with `lyria-4` / `lyria-3.5` / `lyria-3-clip-preview`),
    style-matched local `numpy`/`scipy` micro-SFX, and `-16.0 LUFS` /
    `<= -1.0 dBTP` master mixing.
-   **Dual quality gates:** 7-dimension Design Taste Evaluation Rubric
    ([references/design-taste-rubric.md](references/design-taste-rubric.md),
    `>= 4.2/5.0`, zero dimensions `< 4`, zero banned anti-patterns) paired with
    a fresh script-blind Gemini multimodal video audit via `gemini-api files
    upload --wait` + `gemini-api analyze`, settled `.png` pixel verification,
    `ffprobe` broadcast VUI checks (`yuv420p`, `bt709`/`tv`, `+faststart`), and
    `ebur128` loudness verification.

### Where It Shines

`animated-explainer` performs strongest on **conceptual, science, craft,
history, everyday systems, and story-driven topics** where physical and spatial
visual metaphors carry the explanation. When adapting **blog posts, docs, or
product launch URLs**, visually capturing the page's art direction and
distilling the story down to **one sharp narrative angle** (`2-3` hero proof
points) — or pairing exhaustive benchmark tables via
[`research-visuals`](../research-visuals) — keeps the video crisp and memorable.

## Installation

### Using [Vercel skills CLI](https://skills.sh)

```sh
npx skills add google-gemini/demolab --skill animated-explainer
```

### Using [Context7 skills CLI](https://context7.com)

```sh
npx ctx7 skills install /google-gemini/demolab animated-explainer
```

### Full DemoLab Plugin

-   **Antigravity:** `agy plugin install https://github.com/google-gemini/demolab`
-   **Claude Code:** `/plugin marketplace add google-gemini/demolab` then `/plugin install demolab@demolab`
-   **Cursor:** `/add-plugin google-gemini/demolab`
-   **OpenAI Codex:** `codex plugin marketplace add https://github.com/google-gemini/demolab` then `codex plugin add demolab@demolab`

## Gemini API CLI Setup

This skill uses the official
[Gemini API CLI (`gemini-api`)](https://aistudio.google.com/docs/cli)
(`v0.8.0+`, [GitHub](https://github.com/google-gemini/gemini-api-cli)) for
every Gemini media, transcription, file upload, and blind video QC call — no
Python/Node Gemini SDK boilerplate or manual base64 decoding required. It
defaults to `v1beta`, writes generated files directly to disk (printing only
the output path to `stdout` so binary bytes stay out of agent context), and
supports `--dry-run` for offline flag validation.

### 1. Install `gemini-api`

```sh
# macOS / Linux (set GEMINI_VERSION=v0.8.0 to pin a specific release)
curl -fsSL https://raw.githubusercontent.com/google-gemini/gemini-api-cli/main/scripts/install.sh | bash
```

*(Windows PowerShell: `iwr -useb https://raw.githubusercontent.com/google-gemini/gemini-api-cli/main/scripts/install.ps1 | iex` — or install via `go install github.com/google-gemini/gemini-api-cli/cmd/gemini-api@latest` or prebuilt archives on [GitHub Releases](https://github.com/google-gemini/gemini-api-cli/releases).)*

### 2. Configure authentication

Create an API key in [Google AI Studio](https://aistudio.google.com/apikey) and
set `GEMINI_API_KEY` (note: `gemini-api` reads `GEMINI_API_KEY`, **not**
`GOOGLE_API_KEY`), or store it in your OS keychain with `gemini-api configure`:

```sh
export GEMINI_API_KEY="your-api-key"
# Or save to your OS keychain without keeping the key in shell history:
# gemini-api configure

# Verify your active credential source
gemini-api whoami
```

### 3. Install the companion `gemini-api-cli` skill (recommended)

```sh
npx skills add google-gemini/gemini-skills --skill gemini-api-cli
```

Installing `gemini-api-cli` alongside `animated-explainer` teaches your coding
agent exact `gemini-api` flags, `--dry-run` checks, and structured `--jq`
chaining.

## Local Tool Prerequisites

In addition to `gemini-api`, ensure these local tools are installed:

-   `python3` with `uv` (or `python3 -m venv`) — used strictly for local image
    cropping (`pillow`) and local audio DSP/micro-SFX/mixing (`numpy`, `scipy`,
    `pyloudnorm`, `soundfile`)
-   `node` and `npm` — local static server, offline `@fontsource/*` fonts, and
    `puppeteer-core`
-   `ffmpeg` and `ffprobe` — broadcast H.264/AAC encoding, PNG frame
    extraction, and `ebur128` loudness checks
-   Local Google Chrome or Chromium — deterministic headless frame capture and
    visual inspection of reference URLs

## Quick Example Prompts

Copy, paste, and customize any of these natural prompts after installing the
skill (more details in [references/prompt-recipes.md](references/prompt-recipes.md)):

-   **Science & Physics:** *"Make a cozy winter storybook animated explainer on
    why classic snowflakes always have six sides, starting with water molecules
    in a freezing cloud and ending with a snowflake landing on a knitted
    mitten."*
-   **Engineering Blueprint:** *"Make an animated explainer on how fiber-optic
    cables carry light around corners, in a technical blueprint style."*
-   **Everyday Systems:** *"Explain why widening highways still creates traffic
    jams, in a clean modern editorial motion graphics style."*
-   **Vertical Short (`9:16`):** *"Make a quick vertical explainer on why
    over-extracted coffee tastes bitter and how a coarser grind fixes it, in a
    bold risograph print style."*
-   **Reference-Link / Brand Style:** *"Turn this engineering blog post
    (`https://example.com/blog/how-distributed-locks-work`) into a 60-second
    animated explainer. Match the dark sculptural art direction and color
    palette from the post's hero visuals instead of making it look like plain
    slides."*

## Skill Structure

```text
skills/animated-explainer/
├── SKILL.md                             # Core workflow, guardrails, and 6-phase pipeline
├── README.md                            # Overview, visual gallery, setup, and usage
├── examples/
│   ├── knife-cuts-preview.gif           # Animated preview (editorial cutout collage)
│   ├── knife-cuts-storyboard.jpg        # 6-beat storyboard (kitchen science)
│   ├── snowflake-science-preview.gif    # Animated preview (storybook gouache)
│   ├── snowflake-science-storyboard.jpg # 6-beat storyboard (nature & physics)
│   ├── fiber-optics-preview.gif         # Animated preview (technical blueprint schematic)
│   ├── fiber-optics-storyboard.jpg      # 6-beat storyboard (optical physics)
│   ├── highway-traffic-preview.gif      # Animated preview (editorial motion graphics)
│   ├── highway-traffic-storyboard.jpg   # 6-beat storyboard (urban systems)
│   ├── coffee-extraction-preview.gif    # Animated preview (9:16 vertical risograph)
│   └── coffee-extraction-storyboard.jpg # 4-beat vertical storyboard (coffee extraction)
└── references/
    ├── design-taste-rubric.md           # 7-dimension taste rubric, PASS/REVISE gates, URL art-direction protocol
    ├── design-and-rendering.md          # Visual directions, gemini-api image cutouts, SVG math, Chrome + ffmpeg
    ├── audio-and-qc.md                  # Verified gemini-api CLI audio & QC commands, mix gains, blind QC + taste gate
    ├── roles-and-workflow.md            # 5-role ownership matrix, parallel handoffs, starter briefs
    └── prompt-recipes.md                # Natural prompt gallery, style anchors, modality templates, troubleshooting
```

## License

Licensed under the [Apache 2.0 License](../../LICENSE).
