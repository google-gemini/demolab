# Reel Maker

An open agent skill that turns any messy folder of photos and videos into a
beat-synced, post-ready vertical social reel (`1080x1920`, `30 fps` CFR, H.264,
BT.709) and a `3:4` grid-safe cover image — with **20 distinct editing styles
across 5 mood families**.

Works on **real user footage** (trips, events, cafes/food, weddings, product
BTS, fitness, weekend photo dumps) using a modular, zero-pip-dependency Python
engine powered by FFmpeg and ImageMagick 7. Rather than slapping filters onto
the same slideshow, your agent inspects contact sheets, proxies, and audio,
skips awkward or duplicate frames, selects a different subset of clips for each
style, cuts to the beat, checks platform safe zones and mobile readability, and
renders the finished reel.

## 20 Styles Across 5 Mood Families

| Mood Family | Styles |
| :--- | :--- |
| **Warm & Nostalgic** | Sunlit Postcard, 4:3 Nostalgic Memory, Letterpress Spell-Out, Epilogue Roll |
| **Fast & Hype** | Font-Roulette Burst Vlog, Kinetic Club Hype, Memory Rewind Capsule, Stencil Slice Hype |
| **Editorial & Design** | Print Magazine Editorial, Aperture Split-Window, Viewfinder Tile-Grid, After the Credits |
| **Moody & Cinematic** | Indie Road-Trip Cinema, Monochrome 35mm Noir, Midnight Neon Cinema, Horizon Invert Anthem |
| **Candid & Scrapbook** | Core Memories Match-Cut, '90s Tape Camcorder, Scrapbook Print-Toss, Comic Book Freeze-Frame |

## Installation

### Vercel `skills` CLI (recommended)

```bash
npx skills add google-gemini/demolab --skill reel-maker
```

### Antigravity / Claude Code / Cursor / Codex

Install the full DemoLab plugin per the repository root README (for example
`agy plugin install https://github.com/google-gemini/demolab`).

## Prerequisites

- **Python 3.10+** (core engine uses stdlib only — zero pip packages required)
- **FFmpeg >= 5.1** and **ffprobe** (with `libx264`, `aac`, `drawtext`;
  `libass` and `libzimg`/`zscale` recommended for captions and HDR tone mapping)
- **ImageMagick 7+** (`magick` CLI on `PATH`)
- **macOS / Linux** (on Windows, run inside WSL2)

```bash
# macOS
brew install ffmpeg imagemagick

# Verify your setup
python3 scripts/reel_maker.py doctor

# One-time download of the 43 open-source OFL/Apache Google Fonts (~6.6 MB)
python3 scripts/reel_maker.py setup-fonts
```

### Audio

Pass your own owned/royalty-free audio track, or export with no music
(`--also-nomusic`) for native platform audio — **no API key required**.
Tested with **Gemini Helium**.

## Example Prompts

- *"Use reel-maker on `./my-weekend-folder` and make a 25-second reel. Show me
  a preview of the 20 styles on my best shot first."*
- *"Turn `./cafe-launch-clips` into a `print_toss` reel optimized for X using
  `./track.mp3`, and also export a no-music version."*
- *"Edit `./roadtrip` into an `after the credits` (`closing_credits`) reel with
  no music for native platform audio, then show me the mobile safe-zone QA
  check."*

## Running the Smoke Test

```bash
python3 tests/smoke_test.py
```

The smoke test generates synthetic clips, photos, and a beat track with FFmpeg
(no personal media or network calls required) and validates `doctor`, `ingest`,
`select`, `beats`, `validate-edl`, `preview-styles`, `render`, and `qa`.

## License

Licensed under the [Apache License 2.0](../../LICENSE). See [NOTICE](NOTICE) for
third-party open-source font attributions.
