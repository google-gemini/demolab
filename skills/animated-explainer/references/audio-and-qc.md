# Gemini API CLI Audio Pipeline and Script-Blind QC Reference

## 1. Verified `gemini-api` CLI Commands and Model Defaults

Use the official [Gemini API CLI (`gemini-api`)](https://aistudio.google.com/docs/cli)
(`v0.8.0+`, companion skill `npx skills add google-gemini/gemini-skills --skill
gemini-api-cli`) for all media generation, transcription, file upload, and
blind QC calls. It defaults to `v1beta`, writes outputs straight to disk
(printing only paths to `stdout`), and validates unfamiliar flags offline with
`--dry-run -o json`.

Always check live models before locking overrides (`gemini-api models` for the
offline catalog, `gemini-api models list` for the live API, or
`https://aistudio.google.com/docs/latest-model.md`). If running an older CLI
version than `v0.8.0`, pass `-m <model>` explicitly.

| Task | CLI command | Default public model (`v0.8.0+`) | Notes |
| :--- | :--- | :--- | :--- |
| **Narration (TTS)** | `gemini-api tts` | `gemini-3.8-flash-tts` | Writes `24 kHz` mono WAV. Use `-m gemini-3.8-flash-lite-tts` for faster drafts. |
| **Word timestamps** | `gemini-api transcribe` | `gemini-transcribe-1` | Supports `--format json`, `text`, `md`, `srt` (up to `8 h` audio). |
| **Music underscore** | `gemini-api music` | `lyria-4` | Paid tier, `~45 s-5 min`, `48 kHz` stereo MP3 (or WAV via `--body`). |
| **Generated visuals** | `gemini-api image` | `gemini-nano-banana-3` | Native `--background transparent` RGBA PNGs, segmentation, layer splits. |
| **Audio audit & blind QC** | `gemini-api analyze` | `gemini-4-neon` | Pass `-m gemini-helium` for fast/free-tier audits or `gemini-4-carbon` for deep checks. |

## 2. Authentication and Dry-Run Preflight

`gemini-api` reads `GEMINI_API_KEY` (not `GOOGLE_API_KEY`) or credentials saved
in your OS keychain via `gemini-api configure` (on headless Linux, pass
`--no-keyring` or `GEMINI_NO_KEYRING=true` to use
`~/.config/gemini-api/config.yaml`):

```bash
# Confirm active credential source without printing the key
gemini-api whoami

# Preview any unfamiliar command offline before spending tokens
gemini-api tts "Test line." -v Charon --dry-run -o json
```

Keep inline `-i` media inputs under `~14 MB` (`20 MB` base64 cap). Upload
larger or reused files (such as rendered MP4s) once with
`gemini-api files upload <path> --wait` and pass the returned `files/<id>` URI.

## 3. Single-Take Gemini TTS (`gemini-api tts`)

`gemini-3.8-flash-tts` treats input text strictly as a **verbatim transcript**
— inline directions like `"Say warmly:"` or `"Host:"` may be spoken aloud. Put
sustained emotion or pace in `--style`, choose the speaker persona with `-v`
(or browse prebuilt voices with `gemini-api voices list --type '["prebuilt"]'`),
and keep only momentary vocal events inline in angle brackets (`<short pause>`,
`<long pause>`, `<laugh>`, `<sigh>`, `<breath>`). Avoid vague slow adjectives
like `"unhurried"` or `"leisurely"` in `--style`, which can drag delivery down
to `~115 WPM` and blow past target duration — specify an explicit crisp target
WPM instead (e.g., `"crisp ~160 WPM editorial cadence"`).

### Single-speaker (pass the entire script file in one call)

```bash
gemini-api tts \
  -f story/narration.txt \
  -v Charon \
  --style "warm, curious, crisp editorial documentary cadence" \
  --out audio/narration_raw.wav
```

### Two-speaker dialogue (when prompted)

Start each turn in `story/dialogue.txt` with a case-sensitive `Speaker:` or
`Speaker [style]:` header and pair two prebuilt voices with `--multi-speaker`:

```bash
gemini-api tts \
  -f story/dialogue.txt \
  --multi-speaker "Host=Puck,Guide=Kore" \
  --out audio/narration_raw.wav
```

Resample `audio/narration_raw.wav` to `48 kHz` mono 24-bit PCM (`soxr`),
normalize speech to `~ -16.0 LUFS` (e.g., with `pyloudnorm`), and gently gate
audible inhales inside long inter-beat pauses (`< -60 dBFS`) to write
`audio/narration.wav`.

**Pre-render TTS pronunciation audit (mandatory before rendering):** Run a
plain-text transcription check on `audio/narration.wav` (do not attach raw WAV
or MP3 files inline into agent context) and diff it against
`story/narration.txt` for garbled phrases, mispronunciations, skipped words, or
echoed style text before exporting `render/sfx_cues.json` or rendering video:

```bash
gemini-api transcribe \
  -i audio/narration.wav \
  --format text --no-speakers --no-timestamps \
  --out audio/narration_check.txt
```

## 4. Word-Level Alignment (`gemini-api transcribe`)

Generate word-level timestamped JSON directly with `gemini-api transcribe`
(`gemini-transcribe-1` default; pass `--no-speakers` for single-speaker
narration):

```bash
gemini-api transcribe \
  -i audio/narration.wav \
  --format json --no-speakers \
  --out audio/word_timings.json
```

*(If `audio/narration.wav` exceeds `14 MB`, upload it first with `AUDIO_URI=$(gemini-api files upload audio/narration.wav --wait)` and pass `-i "$AUDIO_URI"`. If rare domain terms need `custom_vocabulary` biasing, escalate to `gemini-api generate` with `--body` or the public `google-genai` SDK on `v1beta`.)*

Spot-check trigger words, numbers, and inter-beat pauses against the waveform
(optionally cross-checking with a local aligner such as `faster-whisper` only
if a tricky passage needs verification). Always compute a `10-20 ms` short-time
RMS speech envelope (`audio/narration_envelope.json`) in Python and snap major
beat transitions and pause-drop cues to real silence gaps (`>= 0.25-0.30 s`) —
this prevents cumulative timestamp drift over `50 s+` tracks (especially if
falling back to a general multimodal model) and locks silent drops with
frame-exact precision.

## 5. Lyria Instrumental Underscore (`gemini-api music`) and Vocal Purity Audit

| Model | Best for | Duration | Output |
| :--- | :--- | :--- | :--- |
| `lyria-4` *(default)* | Full tracks, audio references, stem/multi-turn edits (paid tier) | `~45 s-5 min` | `48 kHz` stereo MP3 or WAV |
| `lyria-3.5` | Full tracks from text or image prompts | Up to `~3 min` | `44.1 kHz` stereo MP3 or WAV |
| `lyria-3-clip-preview` | Short `15-30 s` explainers or loops | `30 s` | `44.1 kHz` stereo MP3 |

Always specify `"purely instrumental, no vocals, no singing, no humming, no
chanting"` in `audio/music_prompt.txt` and guide the target duration (e.g.,
`"60-second instrumental"`). **Never name forbidden instruments** (e.g., `"no
acoustic guitar, no handclaps"`), as negative instrument nouns can cause Lyria
to generate those exact instruments — describe desired instrumentation strictly
in positive terms, reserving negation for vocals/singing/humming/chanting.
Request uncompressed `48 kHz` stereo 16-bit PCM WAV via `--body` (or resample
default MP3 output via `ffmpeg -af
"aresample=48000:resampler=soxr:precision=28" -ac 2 -c:a pcm_s24le`):

```bash
gemini-api music \
  -f audio/music_prompt.txt \
  --body '{"response_format":{"type":"audio","mime_type":"audio/wav"}}' \
  --out audio/music_raw.wav
```

*(Note: `lyria-realtime-exp` was shut down; use the models above. For clips
shorter than `45 s`, pass `-m lyria-3-clip-preview` or trim cleanly to a
musical phrase/ending button. For `lyria-4`, you can refine sections or remove
a stray stem across turns with `--previous-interaction-id` using the
`response_id` printed by `-o json`.)*

**Mandatory vocal purity audit:** Encode a compact `64-96 kbps` MP3 copy
(`audio/music_audit.mp3`) and audit it with `gemini-api analyze`:

```bash
ffmpeg -y -i audio/music.wav -b:a 80k audio/music_audit.mp3
gemini-api analyze -m gemini-helium -i audio/music_audit.mp3 \
  "Confirm whether there are any vocals, humming, chanting, or lyrics; estimate BPM, main instruments, ending cadence, and any harsh resonances or awkward gaps."
```

Inspect the track's `1 s` RMS energy profile in Python before mixing so you can
set a clean `--music-offset` (skipping slow quiet intros) and `--resume-offset`
after any dramatic pause drop so the track's natural resolving chord lands
directly on the closing hold (and apply smooth macro-section trims if a later
chorus jumps several dB above the opening).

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
ffmpeg -i "output/${SLUG}.mp4" -af ebur128=peak=true -f null -
```

## 7. Script-Blind Gemini Multimodal QC (`gemini-api files upload` + `analyze`)

Upload **only** the rendered MP4 via `gemini-api files upload --wait`, then run
`gemini-api analyze` with the blind QC prompt saved in `qc/blind_qc_prompt.txt`
— never attach `script.md`, `research.md`, or `SOURCES.md`:

```bash
FILE_URI=$(gemini-api files upload "output/${SLUG}.mp4" --wait)
gemini-api analyze \
  -m gemini-helium \
  -i "$FILE_URI" \
  "$(cat qc/blind_qc_prompt.txt)" > qc/blind_gemini_output.md
```

*(Pass `-m gemini-4-neon` or `-m gemini-4-carbon` for deeper fact-checking when
needed, and delete the uploaded file afterward with `gemini-api files delete
"$FILE_URI"` if desired.)*

### Blind QC prompt template (`qc/blind_qc_prompt.txt` — 6 structured sections)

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
5.  **Editorial, Visual, Design-Taste, and Audio Craft Critique:** Hook
    strength, pacing, safe margins and overlaps, imagery richness (flag if
    middle beats collapse into flat all-vector charts, generic SaaS bento
    cards, or orphan stock line icons), cross-fade headline collisions, arrow
    alignment and diagram accuracy, readability of charts/maps, transition
    smoothness, music ducking, pause-drop sync, and ending hold.
6.  **Prioritized Defect List:** Split into **BLOCKERS** (including any
    design-taste anti-patterns) vs. **POLISH** with exact timestamps and
    concrete fixes.

**Mandatory post-audit step:** Cross-check every reported visual defect against
extracted full-resolution `.png` frames at settled timestamps **plus** a
rendered **Motion & Transition Contact Sheet** (`t`, `t+0.5s`, `t+1.0s` per
beat and mid-transition frames at `beatStart + 0.18s`) and programmatic
safe-margin overlay before routing fixes. Do not open raw `.mp4`, `.mov`,
`.wav`, or `.mp3` files inline in agent context; combine `.png` keyframes into
downscaled contact sheets plus targeted 1:1 crops for flagged regions to stay
well under cumulative request media budgets. Watch for common `~1 fps`
multimodal false positives: sampling slow animated counters mid-ramp (keep
headline stat reveals crisp and fast so settled values appear promptly) and
misreading middle dots (`·`), architectural caliper rules, or spaced compounds
as hyphens.

## 8. Design Taste Evaluation Gate (Phase 5)

Alongside script-blind factual QC, score settled full-resolution `.png`
keyframes, the **Motion & Transition Contact Sheet**, and the **safe-margin
overlay** across all 7 dimensions in
[design-taste-rubric.md](./design-taste-rubric.md) (`D1` Art Direction Fidelity,
`D2` Imagery Richness & Mixed-Media Craft, `D3` Composition, Layout Variety &
Safe Margins, `D4` Typography & Contrast, `D5` Style Anchor & Asset Cohesion,
`D6` Visual Storytelling Clarity, `D7` Motion Choreography & In-Beat Kinetics)
on a `1–5` scale:

-   **PASS:** Average **`>= 4.2 / 5.0`**, **0 dimensions `< 4`**, and **0
    Banned Anti-Patterns** (all-vector slide-deck monotony, generic SaaS bento
    cards, orphan stock icons, benchmark-dump text walls, unanchored style
    drift, ghosting cross-fade collisions, text-only reference ingestion,
    layout monotony, pill-badge clutter, or static-poster syndrome).
-   **REVISE (Block):** Average `< 4.2`, any single dimension `<= 3`, or any
    Banned Anti-Pattern -> route concrete timestamped fixes to `visuals` /
    `animator`, re-render affected beats, and log all scores plus before/after
    fixes in `qc/report.md`.
