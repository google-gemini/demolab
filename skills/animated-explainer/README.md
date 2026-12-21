# Animated Explainer

Build crisp, engaging animated explainer videos for any topic, visual style,
duration, and aspect ratio — rendered frame-by-frame in headless Chromium from a
deterministic HTML/SVG/Canvas stage, locked to word-level Gemini TTS narration
timings, scored with Lyria instrumental music and procedural micro-SFX, and
audited end-to-end with a fresh script-blind multimodal video review.

![Kitchen science explainer animated preview](examples/knife-cuts-preview.gif)

## Visual Gallery

The skill adapts its medium, palette, typography, motion grammar, and sound
design to each topic rather than forcing one house template. Below are two
complete `1920x1080` (`30 fps`) explainers built with two distinct visual
directions:

### 1. Editorial Cutout Collage — Kitchen Science (`~55 s`)

> *"Create a 55-second 16:9 animated explainer titled 'Why Your Knife Changes
> Flavor' in an editorial cutout collage style on warm rag paper. Explain why a
> dull blade crushes plant cell walls, why slicing with a claw grip beats
> pressing straight down, how matching cuts control pan heat and garlic
> intensity, and close on a four-step kitchen checklist."*

![Kitchen science 6-beat storyboard](examples/knife-cuts-storyboard.jpg)

### 2. Illustrated Storybook Gouache — Nature & Physics (`~51 s`)

> *"Create a 50-second 16:9 animated explainer titled 'Why Classic Snowflakes
> Always Have Six Sides' in a cozy hand-painted winter storybook gouache style.
> Start inside a freezing cloud with V-shaped water molecules (`H2O`), show six
> molecules snapping into a flat hexagonal ring, animate six feathery arms
> branching fastest from the corners, compare temperature bands along falling
> paths, and finish with a snowflake landing on a knitted winter mitten."*

![Snowflake science 6-beat storyboard](examples/snowflake-science-storyboard.jpg)

See [references/prompt-recipes.md](references/prompt-recipes.md) for three more
ready-to-use prompts (blueprint schematic, clean vector motion graphics, and
`9:16` vertical risograph), modality prompt patterns, and troubleshooting.

## Capabilities & Supported Formats

-   **Visual directions:** Editorial cutout collage, illustrated storybook /
    gouache, clean vector motion graphics, technical blueprint schematic, 2.5D
    layered photo / mixed media, risograph / screenprint, and deterministic
    Canvas 2D / lightweight WebGL simulations.
-   **Formats & pacing:** `16:9` HD (`1920x1080`, default) and 4K (`3840x2160`),
    `9:16` vertical (`1080x1920`), `1:1` square (`1080x1080`), and `4:5`
    portrait (`1080x1350`); `30 fps` or `60 fps`; `15 s` teasers up to `3 min`
    deep dives.
-   **Audio pipeline:** Single-take narration (`gemini-3.8-flash-tts`),
    word-level alignment (`gemini-transcribe-1`), vocal-audited instrumental
    underscore (`lyria-4` / `lyria-3.5` / `lyria-3-clip-preview`), style-matched
    local `numpy`/`scipy` micro-SFX, and `-16.0 LUFS` / `<= -1.0 dBTP` master
    mixing.
-   **Quality assurance:** Fresh script-blind Gemini multimodal video audit on
    the rendered MP4, settled-frame `.png` pixel verification, `ffprobe`
    broadcast VUI checks (`yuv420p`, `bt709`/`tv`, `+faststart`), and
    `ebur128` loudness verification.

### Where It Shines

`animated-explainer` performs strongest on **generalized conceptual, science,
craft, history, everyday systems, and story-driven topics** where visual
metaphors and staged cause-and-effect motion carry the explanation. For dense,
stat-heavy launch blogs or multi-column benchmark breakdowns, distilling the
material down to one sharp narrative angle — or pairing static charts via
[`research-visuals`](../research-visuals) — usually produces a cleaner result
than packing dense specs into spoken video.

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

## Prerequisites & Setup

Ensure these local tools are installed on your machine:

-   `python3` with `uv` (or `python3 -m venv`)
-   `node` and `npm`
-   `ffmpeg` and `ffprobe`
-   Local Google Chrome or Chromium (for headless deterministic frame capture)

Set your public Gemini API key as an environment variable (or in a local
`.env.local` / `.env` file kept out of version control):

```sh
export GEMINI_API_KEY="your-api-key"
```

All media steps use official public Gemini APIs (`gemini-nano-banana-3`,
`gemini-3.8-flash-tts`, `gemini-transcribe-1`, `lyria-4`, and `gemini-helium`
via `google-genai` / `@google/genai`).

## Quick Example Prompts

Copy, paste, and customize any of these prompts after installing the skill (more
examples in [references/prompt-recipes.md](references/prompt-recipes.md)):

-   **Science & Physics:** *"Make a 50-second animated explainer on why classic
    snowflakes always have six sides, using a cozy illustrated winter gouache
    style."*
-   **Engineering Blueprint:** *"Build a 60-second cyanotype technical blueprint
    explainer showing how fiber-optic cables carry light around corners via
    total internal reflection."*
-   **Everyday Systems:** *"Create a 55-second clean flat-vector motion graphics
    explainer on why widening highways still creates traffic jams (induced
    demand)."*
-   **Vertical Short (`9:16`):** *"Make a punchy 25-second 9:16 vertical
    risograph explainer on why over-extracted coffee tastes bitter and how a
    coarser grind fixes it."*

## Skill Structure

```text
skills/animated-explainer/
├── SKILL.md                             # Core workflow, guardrails, and 6-phase pipeline
├── README.md                            # Overview, visual gallery, setup, and usage
├── examples/
│   ├── knife-cuts-preview.gif           # Animated highlight preview (editorial cutout collage)
│   ├── knife-cuts-storyboard.jpg        # 6-beat storyboard (kitchen science)
│   └── snowflake-science-storyboard.jpg # 6-beat storyboard (illustrated storybook gouache)
└── references/
    ├── design-and-rendering.md          # Visual directions, RGBA cutouts, SVG math, Chrome + ffmpeg
    ├── audio-and-qc.md                  # Verified v1beta Gemini audio APIs, mix gains, blind QC
    ├── roles-and-workflow.md            # 5-role ownership matrix, parallel handoffs, starter briefs
    └── prompt-recipes.md                # Style anchors, generic prompt gallery, modality templates, troubleshooting
```

## License

Licensed under the [Apache 2.0 License](../../LICENSE).
