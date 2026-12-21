# Gemini Audio Pipeline and Script-Blind QC Reference

## 1. Verified Public Model Defaults

Always check live Gemini API docs before locking model IDs (for example
`https://aistudio.google.com/docs/latest-model.md`,
`https://aistudio.google.com/llms.txt`, the `gemini-api-dev` skill, or the
Gemini Docs MCP server at `https://gemini-api-docs-mcp.dev`). Make model IDs
overridable via environment variables or script flags.

| Task | Default public model | Notes |
| :--- | :--- | :--- |
| **Narration (TTS)** | `gemini-3.8-flash-tts` | `v1beta` required. Use `gemini-3.8-flash-lite-tts` for faster/lower-cost drafts. |
| **Word timestamps** | `gemini-transcribe-1` | `v1beta` required. Up to 8 hours; `verbatim` mode + `custom_vocabulary`. |
| **Music underscore** | `lyria-4` | `v1beta` required, paid tier, `~45 s-5 min`, `48 kHz` stereo MP3 or WAV. |
| **Generated visuals / cutouts** | `gemini-nano-banana-3` | `v1beta` required for native alpha transparency, segmentation, and layer decomposition. |
| **Audio audit and blind video QC** | `gemini-helium` | Fast default multimodal. Use `gemini-4-neon` or `gemini-4-carbon` for deeper fact-checking. |

> **Pin `v1beta` for media endpoints:** Recent Google GenAI SDKs
> (`google-genai >= 3.0.0` and `@google/genai >= 3.0.0`) default to `v1`.
> Omitting `v1beta` returns `404` or `400` on TTS, Lyria, transcription, and
> transparent image generation.

## 2. Credentials Loading

Check already-exported environment variables first, then fall back to a local
`.env.local` or `.env` file without overriding existing values or printing keys:

```python
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent.parent
for env_name in (".env.local", ".env"):
    env_path = ROOT / env_name
    if env_path.is_file():
        load_dotenv(env_path, override=False)
        break

if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
    raise RuntimeError("Set GEMINI_API_KEY (or GOOGLE_API_KEY) in the environment or .env.local/.env")
```

## 3. Single-Take Gemini TTS (`gemini-3.8-flash-tts`)

Gemini 3.8 TTS treats input text strictly as a **verbatim transcript** — inline
instructions like `"Say warmly:"` or `"Host:"` may be spoken aloud. Put
sustained tone/pace in `speech_metadata.style` and keep only momentary vocal
events inline in angle brackets (such as `<short pause>`, `<laugh>`, `<sigh>`,
or `<breath>`). Unary requests return a complete RIFF WAV (`24 kHz`, mono,
16-bit PCM) by default.

### Single-speaker (pass the entire script in one call)

```python
import base64
from google import genai

client = genai.Client(http_options={"api_version": "v1beta"})

interaction = client.interactions.create(
    model="gemini-3.8-flash-tts",
    input=[{
        "type": "user_input",
        "content": [{
            "type": "text",
            "text": narration_text,
            "annotations": [{
                "type": "speech_metadata",
                "style": style_prompt,
            }],
        }],
    }],
    response_format={"type": "audio"},
    generation_config={"speech_config": [{"voice": "Charon"}]},
)

with open("audio/narration_raw.wav", "wb") as f:
    f.write(base64.b64decode(interaction.output_audio.data))
```

### Multi-speaker dialogue (when prompted)

Note that `speech_config` is a list for single-speaker and an object with
`"speakers"` for multi-speaker, and every turn must include `speaker`:

```python
interaction = client.interactions.create(
    model="gemini-3.8-flash-tts",
    input=[{
        "type": "user_input",
        "content": [
            {
                "type": "text",
                "text": "How does a compass still work in the dark?",
                "annotations": [{"type": "speech_metadata", "speaker": "Host", "style": "curious and crisp"}],
            },
            {
                "type": "text",
                "text": "Because Earth itself behaves like a giant magnet.",
                "annotations": [{"type": "speech_metadata", "speaker": "Guide", "style": "warm and clear"}],
            },
        ],
    }],
    response_format={"type": "audio"},
    generation_config={
        "speech_config": {
            "speakers": [
                {"speaker": "Host", "voice": "Puck"},
                {"speaker": "Guide", "voice": "Kore"},
            ]
        }
    },
)
```

Resample `audio/narration_raw.wav` to `48 kHz` mono 24-bit PCM (`soxr`),
normalize speech to `~ -16.0 LUFS` (e.g., with `pyloudnorm`), and gently gate
audible inhales inside long inter-beat pauses (`< -60 dBFS`) to write
`audio/narration.wav`.

**Pre-render TTS pronunciation audit (mandatory before rendering):** Transcribe
a compact `64-96 kbps` MP3 copy of `audio/narration.wav` (do not attach the raw
WAV inline into agent context) and diff it against `NARRATION_TEXT` for garbled
phrases, mispronunciations, skipped words, or echoed `speech_metadata` text.
Re-run TTS (or run a quick phonetic spot-check on any suspicious proper noun)
before exporting `render/sfx_cues.json` or rendering video.

## 4. Word-Level Alignment (`gemini-transcribe-1`)

Use `verbatim` mode with `timestamp_granularities: ["word"]` (do **not**
combine `"smart"` mode with `timestamp_granularities`). Pass tricky proper
nouns, acronyms, and domain terms in `custom_vocabulary` (up to 1,000 terms):

```python
import json
from google import genai

client = genai.Client(http_options={"api_version": "v1beta"})
audio_file = client.files.upload(file="audio/narration.wav")

response = client.interactions.create(
    model="gemini-transcribe-1",
    input=[{"type": "audio", "uri": audio_file.uri, "mime_type": audio_file.mime_type}],
    generation_config={
        "transcription_config": {
            "custom_vocabulary": custom_terms,  # optional list of strings
            "mode": {"type": "verbatim", "timestamp_granularities": ["word"]},
        }
    },
)

words = []
for step in getattr(response, "steps", None) or []:
    for item in getattr(step, "content", None) or []:
        for ann in getattr(item, "annotations", None) or []:
            if getattr(ann, "type", None) == "word_info":
                words.append({
                    "word": ann.text,
                    "start": float(str(ann.start_offset).rstrip("s")),
                    "end": float(str(ann.end_offset).rstrip("s")),
                })

with open("audio/word_timings.json", "w", encoding="utf-8") as f:
    json.dump(words, f, indent=2)
```

Spot-check trigger words, numbers, and inter-beat pauses against the waveform
(optionally cross-checking with a local aligner such as `faster-whisper` only
if a tricky passage needs verification). If `gemini-transcribe-1` is
unavailable and you fall back to a general multimodal model for word timings,
raw timestamps can drift cumulatively over `~50 s+` clips; detect actual speech
islands from a `10-20 ms` short-time RMS energy envelope in Python and snap
phrase/word boundaries piecewise inside each island before locking animations.

## 5. Lyria Instrumental Underscore and Vocal Purity Audit

| Model | Best for | Duration | Output |
| :--- | :--- | :--- | :--- |
| `lyria-4` | Full tracks, audio references, stem/multi-turn edits (paid tier) | `~45 s-5 min` | `48 kHz` stereo MP3 or WAV |
| `lyria-3.5` | Full tracks from text or image prompts | Up to `~3 min` | `44.1 kHz` stereo MP3 or WAV |
| `lyria-3-clip-preview` | Short `15-30 s` explainers or loops | `30 s` | `44.1 kHz` stereo MP3 |

Always specify `"purely instrumental, no vocals, no singing, no humming, no
chanting"` in the prompt, guide the target duration (e.g., `"60-second
instrumental"`), and set a generous `300_000 ms` timeout. Request uncompressed
`48 kHz` stereo 16-bit PCM WAV with `response_format={"type": "audio",
"mime_type": "audio/wav"}` (or resample MP3 output via `ffmpeg -af
"aresample=48000:resampler=soxr:precision=28" -ac 2 -c:a pcm_s24le`):

```python
import base64
from google import genai
from google.genai import types

client = genai.Client(http_options=types.HttpOptions(api_version="v1beta", timeout=300_000))

interaction = client.interactions.create(
    model="lyria-4",
    input=instrumental_prompt,
    response_format={"type": "audio", "mime_type": "audio/wav"},
)

with open("audio/music.wav", "wb") as f:
    f.write(base64.b64decode(interaction.output_audio.data))
```

*(Note: `lyria-realtime-exp` was shut down; use the models above. For clips
shorter than `45 s`, use `lyria-3-clip-preview` or trim cleanly to a musical
phrase/ending button. For `lyria-4`, you can also refine sections or remove a
stray stem across turns via `previous_interaction_id`.)*

**Mandatory vocal purity audit:** Inspect `interaction.output_text` (song plan)
and send a compact `64-96 kbps` MP3 copy of `audio/music.wav` (not a huge raw
WAV) to Gemini audio understanding (`gemini-helium`) to confirm:

1.  Zero accidental vocals, humming, chanting, or lyrics.
2.  Estimated BPM and rhythmic feel matching the edit.
3.  Main instruments and a clean arc / natural ending cadence.
4.  No harsh resonances, abrupt gaps, or frequencies masking speech.

Inspect the track's `1 s` RMS energy profile before mixing so you can choose a
start offset that lands its natural resolving chord in the closing hold (and
apply smooth macro-section trims if a later chorus jumps several dB above the
opening).

## 6. Style-Matched Micro-SFX and Master Mix

Synthesize restrained `48 kHz` stereo foley locally in Python (`numpy`/`scipy`
— filtered noise bursts, damped oscillators, soft transient envelopes) tailored
to the visual direction:

| Visual direction | Example micro-SFX palette |
| :--- | :--- |
| Editorial cutout collage | Paper rustle, slide, snap, page turn, tape peel, marker swipe, rubber stamp thud |
| Clean vector / motion graphics | Soft air whoosh, muted pop, subtle glass/wood tick, crisp UI click, gentle bloom |
| Illustrated / hand-drawn | Pencil/graphite scratch, brush stroke, ink drop, soft flipbook flutter |
| Technical blueprint / schematic | Fine caliper tick, soft relay click, low pneumatic puff, subtle signal ping |
| 2.5D photo / mixed media | Subtle fabric/shutter click, airy sweep, damped low hit, delicate chime |

**Reference mix gains** (relative to pre-calibrated SFX stems peaking around
`-6` to `-8 dBFS`):

-   Soft texture/motion beds (rustles, slides, airy sweeps): `-9.5` to `-11.0 dB`
-   Graphic hits (ticks, pops, swipes, ink/brush draws): `-9.0` to `-10.5 dB`
-   Physical landings / snaps: `-8.5 dB`
-   Accent punches (stamp thuds, key reveal hits): `-7.5` to `-8.5 dB`
-   Exposed silent-drop hits (comedic or dramatic beat): `-7.0` to `-8.0 dB`
-   Subtle harmonic/chime accents: `-10.5` to `-11.5 dB`

**Master mix (`audio/master_mix.wav`):**

-   `48 kHz`, 24-bit stereo PCM.
-   Look-ahead voice-activated music ducking plus a gentle midrange pocket EQ
    carve during speech.
-   Optional scripted pause drop or swell: clean `40-50 ms` fade-out/in muting
    music behind a punchline or reveal, snapping back cleanly on the next
    beat's opening word (plus a crisp closing button/fade at the tail).
-   Target loudness: **`-16.0 LUFS` integrated (±0.5), true peak `≤ -1.0 dBTP`**.
    Verify the final encoded MP4:

```bash
ffmpeg -i output/<slug>.mp4 -af ebur128=peak=true -f null -
```

## 7. Script-Blind Gemini Multimodal QC

Upload **only** the rendered MP4 via `client.files.upload`, poll until `ACTIVE`
(failing fast on `FAILED`), and never attach `script.md`, `research.md`, or
`SOURCES.md`:

```python
import time
from google import genai

client = genai.Client()
video_file = client.files.upload(file="output/video.mp4")

while not video_file.state or video_file.state.name == "PROCESSING":
    time.sleep(5)
    video_file = client.files.get(name=video_file.name)
if video_file.state.name != "ACTIVE":
    raise RuntimeError(f"Video upload failed: {video_file.state.name}")

interaction = client.interactions.create(
    model="gemini-helium",  # or gemini-4-neon / gemini-4-carbon for deeper fact-checks
    input=[
        {"type": "video", "uri": video_file.uri, "mime_type": video_file.mime_type},
        {"type": "text", "text": blind_qc_prompt},
    ],
)
print(interaction.output_text)
```

### Blind QC prompt template (request 6 structured sections)

1.  **Verbatim Spoken Transcript and Audio QC:** Word-for-word transcript with
    timestamps (or note if music-only). Flag mispronunciations, timbre shifts,
    splice seams, clipped words, audible inhales, accidental music vocals, or
    distortion.
2.  **Verbatim On-Screen Text Inventory:** Quote every title, label, date,
    metric, quote, diagram/map label, and caption with timestamps. Flag typos,
    low contrast, clipped text, micro-text, or holds too short to read.
3.  **Visual Continuity and Depiction Inventory:** Per scene, inspect aesthetic
    cohesion, cutout edges/halos, silhouette quality, orientation (no mirrored
    text/maps), watermark absence, and depiction accuracy (including era,
    anatomy, and geography whenever real-world or historical subjects appear).
4.  **Factual Accuracy and Internal Consistency:** For nonfiction explainers,
    rate every spoken and visual claim, date, number, causal mechanism, and
    verbatim quote `VERIFIED / NEEDS CHECK / INACCURATE / MISLEADING`. For
    fictional, product, or conceptual explainers, verify logical clarity and
    flag contradictions between narration and visuals.
5.  **Editorial, Visual, and Audio Craft Critique:** Hook strength, pacing,
    safe margins and overlaps, arrow alignment and diagram accuracy, readability
    of charts/maps, transition smoothness, music ducking, pause-drop sync, and
    ending hold.
6.  **Prioritized Defect List:** Split into **BLOCKERS** vs. **POLISH** with
    exact timestamps and concrete fixes.

**Mandatory post-audit step:** Cross-check every reported visual defect against
extracted full-resolution `.png` frames at settled timestamps before routing
fixes. Do not open raw `.mp4`, `.mov`, `.wav`, or `.mp3` files inline in agent
context; combine `.png` keyframes into downscaled contact sheets (e.g., `2x3`
or `2x4` JPEG/PNG) plus targeted 1:1 crops for flagged regions to stay well
under cumulative request media budgets. Watch for two common `~1 fps`
multimodal false positives: sampling animated counters mid-count-up (verify on
the settled frame right after the ease finishes) and normalizing middle dots
(`·`) or spaced compound words into hyphens.
