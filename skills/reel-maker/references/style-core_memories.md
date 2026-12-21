# 5. `core_memories` — Core Memories Match-Cut

- **Shot selection:** Authentic, un-overproduced "straight from the camera roll"
  moments spanning the widest range of light, weather, and color in the folder.
  Best with handheld 0.5x ultra-wide selfies or 3/4-profile clips where the
  subject sits in the **left third** (`x ~ 15–45%`, head `y ~ 38–55%`) and
  smiles or turns to look **right** into the scenic backdrop. Pick a matching
  dark/silhouette **bookend pair** (e.g., dim plane window sunrise to open,
  dusk boat/overlook silhouette to close). Use `camera_roll_night` for dark
  dusk/night clips (keeps `0/0` blacks deep while cleaning noise).
- **Asset selection & slot logic:** Keeps ~40–70% of the pool (ideal 55%; photo ratio `0–15%`, ideal `5%`). Boosts `video`, `portrait`, `selfie_05x`, `portrait_solo`, `friends_group`, `pov`, and the pool's dominant non-`none` `face_anchor`, plus `joyful`/`nostalgic`/`candid`/`handheld`; cuts `photo`, `flatlay`, `detail`, and empty `architecture` wides. Uses `sort_mode: "scramble_contrast"` to alternate bright/dark and warm/cool in Act 2. Slots: `bookend_opener` (1 dark/silhouette/sunset), `act1_slow_captions` (5–7, `min_dur_s: 1.0`, `face_anchor` match), `act2_drop_montage` (8–14, contrast-scrambled), `bookend_outro` (1 echoing opener). *Skewed-folder fallback:* if selfies/faces are scarce (`dominant_face_anchor: null` or few matches), falls back to centered subjects or locked horizons and opens `act2_drop_montage` to gently zoomed stills.
- **Hook & pacing curve (18–30s, 2-act + bookend):**
  1. `0–9s` **Act 1 (reflective, ~6–8 shots):** `1.0–1.6s` per shot (~1 bar at
     152–166 BPM; optional gentle `0.8x` slow-mo via `se - ss` on smooth clips,
     `interp: true` only without fast shake). Carry 4–6 sequential lowercase
     micro-captions that may bridge across cuts.
  2. `~9s` **Act 2 drop (`~1.7x` faster, 12–18 shots):** All text vanishes
     cleanly on the exact downbeat as the music swells UP. Cut tightly on
     **2 beats (`0.65–0.85s`, e.g. `0.75s` at 160 BPM)**. Deliberately
     **scramble** bright/dark and warm/cool palettes (beach -> night -> forest
     -> sunset -> street) instead of strict chronological order.
  3. **Outro bookend (`~1.5s`, ~1 bar):** One calm exhale shot echoing the
     opener's silhouette and subject side. Set `loop: true` (hard cut, 50ms
     audio micro-fade, no fade to black, no end card).
- **Framing & `hflip` fallback:** 100% full-bleed 9:16 (`cover`), zero borders,
  mattes, or splits. Align the spatial anchor across consecutive shots with
  `focus`, `crop`, and `hflip: true` (flips a right-side selfie looking left
  into a left-third selfie looking right).
  - **Strict `hflip` rule:** Inspect the clip first and **only** set
    `hflip: true` when there is **no readable text, signage, logos, clothing
    print, license plates, or reversed landmarks** (and remember `hflip` runs
    *before* `focus` cropping).
  - **Fallback when a folder lacks matching 0.5x selfies:** Match-cut on a
    consistent **centered subject** (same head height) or a locked **horizon
    line** across scenic shots instead of forcing awkward crops.
- **Typography:** Set `title: null` and `end_card: null` for real edits (keep
  `title_layout: "micro_center"` for `preview-styles` or an optional
  single-line title). Write **4–6 original, all-lowercase, single-line**
  reflective `subtitles` in Act 1 (never copy a verbatim movie quote; e.g.
  `took a few flights this year`, `said yes to the early mornings`,
  `got a little lost on purpose`, `and somehow every single day`,
  `turned into a favorite memory`). Leave a 1–2 frame gap (no overlap!) between
  lines and end the last line on or just before the Act 2 drop. `core_memories`
  defaults to `sub_align: "center"` and `sub_fade_ms: 0` (0ms hard pop; `Lato`
  Bold `38`, `#FFFFFF`, subtle soft shadow `sub_outline: 0.6`,
  `sub_shadow: 1.5`, `sub_blur: 1.5`, `sub_back_alpha: 0.53` so white text
  stays legible over bright walls/surf).
  Override an individual line to `align: "top"` whenever a face/eyes sit right
  at `(540, 960)`.
- **Transitions:** 100% straight hard cuts. Zero dissolves, zero flashes
  (`flash: "none"`, keep `flashes: []`), zero `entry_fx`, zero `curtains`.
- **Audio ratio:** 100% music (all clip audio muted), **or** one quiet, real
  user-recorded spoken reflection in Act 1 (duck music to `-10 dB` in Act 1,
  then swell **up** to `-5 dB` on the Act 2 drop so Act 2 always feels bigger
  than Act 1).
- **Photo vs. video:** Best with 80%+ video (the subtle head-turn/walking
  motion sells the match cut). If mixing in photos, keep them in Act 2 at
  `0.65–0.75s` with gentle `zoom_in` (`zoom: 0.03–0.04`) and matched `focus`.
- **Signature hook — dual-cam swapping PiP & frosted whisper:** Add
  `kind: "dual_cam"` (clean rounded PiP overlay with zero branded app UI,
  placed inside safe zones, plus optional `swap_at` timestamps for a crisp 4f
  scale-pop main/PiP swap — accepts both video and photo IDs) and optional
  `TITLE_LAYOUTS` `"frosted_whisper"` (soft frosted-glass pill + italic
  lowercase diary line).

## Matching Soundtrack Prompt

### 5. `core_memories` — Euphoric Orchestral Indie-Pop (160 BPM, half-time 80 feel)

> `{dur}-second brisk, euphoric-yet-bittersweet orchestral baroque indie-pop anthem for a {destination} memories montage. 160 BPM, 4/4 time (80 BPM half-time pulse), D major, built on a repeating uplifting four-bar IV-V-I-vi chord progression. Crisp, luminous acoustic-orchestral ensemble: staccato and legato bowed violins, violas, and cellos, bright acoustic piano octaves, sparkling glockenspiel and celesta chimes, warm sustained French horn and string harmony, muted concert bass drum and timpani, crisp tambourine, shaker, and subtle handclaps. No distorted guitars and no busy rock drum kit. {voice_clause} [0:00-0:09 Act 1 Ostinato] Driving, crisp staccato bowed string-section ostinato with syncopated off-beat chord pushes and soft, warm muted timpani downbeats; restrained, intimate, and spacious in the midrange. [0:09-0:20 Act 2 Swell] Immediate, unmistakable, noticeably louder and fuller lift right on the downbeat: soaring legato lead violin and cello melody, bright piano octaves, sparkling glockenspiel chimes, warm French horn swells, punchier low timpani and kick pulse, crisp tambourine, shaker, and subtle handclaps. [0:20-{end} Cadence] One-bar soaring exhale resolving cleanly on a bright, open, phrase-ending cadence right on the bar line with no long fade-out so the track loops smoothly.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Keep [0:00-0:09] instrumental (or ultra-hushed) so Act 1 text/VO breathes; launch a bright, euphoric indie-pop vocal and light unison chorus at [0:09-0:20] singing original reflective lyrics about holding onto favorite days, releasing cleanly on a pure-string cadence bar at [0:20-{end}] so the loop never cuts mid-word.`
- **Instrumental toggle:** Insert `instrumental_clause` so legato violins, piano octaves, and glockenspiel carry the Act 2 swell (ideal under user-recorded Act 1 voiceover).
