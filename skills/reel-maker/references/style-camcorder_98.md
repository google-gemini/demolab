# 6. `camcorder_98` — '90s Tape Camcorder

- **Shot selection:** Candid, lived-in, handheld home-video energy — airport
  walks, car passengers turning back to wave, meals passed across a table,
  street markets, beach waves, hotel balconies, and goofy unposed laughs.
  Prefer chronological ordering by **verified** capture date so the orange
  `date_stamp` advances truthfully across days (never stamp an unverified
  upload date; omit or use `MONTH YEAR` when capture metadata is missing).
- **Asset selection & slot logic:** Keeps ~35–65% of the pool (ideal 50%; photo ratio `0–15%`, ideal `5%` — video-wins motion photos). Boosts `video`, `handheld`, `candid`, `nostalgic`, `playful`, `friends_group`, `portrait_solo`, `interior_cozy`, `nightlife_street`, `water_beach`, `food_coffee`, `night_warm`/`indoor_warm`/`golden_hour`, and warm live audio (`laugh`, `quote_hook`, `live_music`, `clean_waves`); cuts `photo`, `drone`, `minimal`, `flatlay`, and sterile `locked_off` shots. Uses `sort_mode: "chronological"` (`date_override` first, then capture timestamp). Slots: `cold_open_or_title` (1–2, `min_dur_s: 1.8`, `quote_hook`/scenic), `live_mic_moments` (1–3), `day_chronological` (6–12), `closing_tape` (1). *Skewed-folder fallback:* if no live-audio tags exist, fills `live_mic_moments` with the most candid handheld clips (or relaxes to stills on photo-heavy pools).
- **Hook & pacing curve (22–30s):**
  1. `0–3.5s` **Tape-play cold hook:** Drop straight onto a candid moving shot
     with `camcorder_hud`, ticking `timecode`, and hard-popped `tape_osd` title.
  2. **Chronological day chapters (`1.2–2.8s` cuts):** Relaxed, head-nodding
     hard cuts anchored to the `86–96 BPM` boom-bap groove. Group 2–4 shots per
     day and fire a `3–4f` (`0.13–0.16s`) `tape_static` flash (optionally paired
     with subtle `sfx` `shutter`) on each day/scene jump.
  3. **Live-audio pockets:** Let 1–2 short, crisp, authentic spoken lines or
     laughs breathe inside the middle or opener (2–3s each).
  4. **Tape stop:** Close on a warm, lingering final moment (waves, sunset,
     friend smiling at the lens) with `fade_out: 0.5` (or a final `tape_static`
     pop and short tail).
- **Framing:** Full-bleed 9:16 (`cover`) under `style.frame: "camcorder_hud"`
  with `timecode: true` and `scanlines: 0.11`. Symmetric `PLAY` / `SP` /
  battery indicators sit at `y=292` (below `SAFE_TOP=269`, strictly above
  `SAFE_RIGHT_TOP=780`); the ticking `00:00:00:00` timecode sits bottom-left at
  `x=82, y=1302`. Keep faces clear of `y=292` and the bottom-left corner.
- **Typography:** `tape_osd` (`VT323-Regular.ttf`, `#F6F5EE`, `title_size: 132`,
  `title_upper: true`, `title_y: 740`, `title_shadow: 0.85`, `scrim: 0.0`,
  `fade_in/out: 0`) with `ShareTechMono-Regular.ttf` `#FF8C1A` eyebrow (e.g.
  `"TAPE 01 · SP"`) and subtitle (e.g. `"NOV. 2026"`). `chapter_layout:
  "date_stamp"` renders glowing `#FF8C1A` `ShareTechMono-Regular.ttf` at
  `x=82, y=1358` (`fade_in/out: 0`). Subtitles use `Share Tech Mono` `40` in
  `#F6F5EE` (`bottom`).
- **Transitions & FX:** Mostly hard cuts + 2–4 `tape_static` flashes (`dur:
  0.13–0.16`, animated across multiple noise seeds in v6) on day/scene jumps.
  `analog_tape` adds lifted charcoal shadows
  (`0.05`), rolled highlights (`0.90`), subtle chroma shift, and soft analog
  blur; `grain: 4` and `scanlines: 0.11` add tape texture (scanlines run before
  `frames`). Skip dissolves and modern whip pans.
- **Audio ratio (~80% music / ~20% tape mic):** `-15.0 LUFS` dusty '90s lo-fi
  boom-bap. Route 1–2 clean spoken lines, laughs, or ocean waves through
  `eq: "tape_mic"` (duck music to `-9` to `-11 dB` underneath, zero clipped
  syllables), plus optional `sfx` `shutter` (`-18` to `-16 dB`) on day jumps.
- **Photo vs. video:** Best with 75%+ video so handheld motion sells the tape.
  For photos, use `motion: "none"` or gentle `zoom_in` (`zoom: 0.03`) for
  `1.2–1.6s` (feels like pausing a tape on a snapshot).
- **Signature hook — analog-tape tracking glitch & FF scrub:** Punctuate scene
  jumps with `ENTRY_FX` `"tape_glitch"` (3f horizontal tracking-line tear +
  chroma offset bar) and mark fast time-skips with `CHAPTER_LAYOUTS`
  `"ff_badge"` (tiny crisp `FF >>` / `2×` analog-tape OSD badge in the top safe zone).

## Matching Soundtrack Prompt

### 6. `camcorder_98` — Dusty '90s Lo-Fi Boom-Bap (92 BPM)

> `{dur}-second warm, nostalgic late-1990s lo-fi boom-bap and chillhop soundtrack for a handheld camcorder travel tape from {destination}. 92 BPM, 4/4 time with a relaxed swung sixteenth-note pocket, Eb major. Dusty analog tape-saturated palette: warm mellow electric piano seventh chords, soft clean hollow-body jazz guitar melodic licks, crunchy vintage 12-bit drum-machine kick and dusty crisp snare, relaxed brushed hi-hat, deep round muted electric bass, delicate subtle vinyl crackle, and very gentle warm tape pitch wobble. Cozy, sunlit, candid, unhurried, and open in the midrange. {voice_clause} [0:00-0:03 Tape Intro] Warm electric piano seventh chords and faint vinyl crackle fading in gently with a single soft brushed cymbal tap, no kick yet. [0:03-0:12 Main Pocket] Full head-nodding 92 BPM boom-bap beat drops cleanly on beat 1 with warm muted bass, mellow electric piano progression, and gentle clean jazz guitar answers. [0:12-0:18 Warm Pocket Dip] Guitar steps back for a slightly sparser two-bar stretch of electric piano, round bass, and tight dusty drums to leave clear breathing room. [0:18-{end} Tape Outro] Jazz guitar returns with a tender closing motif over glowing electric piano chords and steady beat, ending with a soft natural tape fade on a warm major-9 chord.`

- **Vocal/lyric option:** Insert `vocal_clause` (best when skipping `tape_mic` dialogue): `Laid-back, warm neo-soul vocal hook with subtle dusty tape warmth and original relaxed lines about rewinding good days in {destination} during [0:03-0:12] and [0:18-{end}], dropping out during [0:12-0:18] to leave room for any live laugh or quote.`
- **Instrumental toggle (preferred with `tape_mic` live audio):** Insert `instrumental_clause` so electric piano and clean jazz guitar leave the midrange open for spoken moments and laughs.
