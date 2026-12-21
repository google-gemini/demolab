# 3. `indie_cinema` — Indie Road-Trip Cinema

- **Shot selection:** Contrast **epic scale** (tiny centered person against
  cliffs, mountains, coast, desert, canyon, or skyline; tripod/gimbal-steady
  wides; dark-to-bright tunnel/doorway reveals) with **intimate transit**
  (car-window portraits, hands on the wheel, driving POV, hiking steps, candid
  laughs). Use `teal_amber_night` for twilight/night silhouettes and campfires.
- **Asset selection & slot logic:** Keeps ~35–70% of the pool (ideal 52%; photo ratio `0–20%`, ideal `8%` — video-wins motion photos). Pulls `epic`, `cinematic`, `scenic`, `mountains`, `nature_falls`, `water_beach`, `transit_pov`, `sunset_golden`, `backlit_silhouette`, `wide`, `slow_pan`/`locked_off`/`tracking`/`drone`, and clean foley (`clean_waves`, `clean_water`, `clean_birds`, `clean_breeze`, `room_tone`); cuts `photo`-heavy clutter, `flatlay`, `indoor_flat`, `chaotic`, and `selfie_05x`. Slots: `ambient_cold_open` (1, `min_dur_s: 3.0`, clean foley + calm `wide`), `boom_title` (1, `epic`/`wide`/`sunset_golden`), `foley_holds` (3–5), `riff_bursts` (6–12, varied/energetic), `chorus_payoff` (4–7 best heroes), `final_stop` (1). *Skewed-folder fallback:* expands best clean wides even without tagged foley (pair with instrumental intro) and allows stills inside `riff_bursts` if video count is low.
- **Hook & pacing curve (20–35s, up to 45s):**
  1. `0–4s` **Quiet ambient cold open (`3–5s`):** 1–2 calm, atmospheric shots
     (portrait or scenic reveal) with **no music** — only real birds, wind,
     waves, rain, or soft street ambience. Do **not** overlay a cloned
     third-party music-app/playlist UI.
  2. **Title boom (`~1.0–1.2s`):** Set `music.offset` so the opening chord slams
     in on this cut. Pair `title.anim: "slam"` with a brief `cream` flash
     (`dur: 0.16`, `alpha: 0.70`) and optional `sfx` `sub_hit` (`db: -16`).
  3. **Hold-vs-burst verse (`~10–14s`):** Alternate **atmospheric `~1.0–1.2s`
     holds** (placed on the `~2.8s` bar grid, during sparse musical gaps) with
     **staccato `0.17–0.30s` riff bursts** (3–8 rapid clips cut to the
     syncopated guitar runs). Preview 3–5 of your strongest hero clips briefly
     inside the bursts to foreshadow the chorus.
  4. **Euphoric chorus (`~7–12s`):** Open up to soaring **1-beat (`~0.72s`)**
     and **2-beat (`~1.45s`)** cuts, revisiting and expanding those 3–5
     foreshadowed hero clips (different/longer slice, e.g. tunnel exit, summit
     embrace, driving road, waterfall).
  5. **Ending:** Land a crisp final hero shot on the last chord/snare stop with
     `fade_out: 0.25` (or `0.0` hard cut on the beat; no long dead black tail).
- **Framing & `letterbox_16x9`:** Uses `default_fit: "cover"` with the v5
  default `frame: "filmstrip_35mm"` (pass `frame: "none"` for full-bleed 9:16).
  When a folder is predominantly horizontal 16:9 camera/gimbal/drone footage, enable
  `style: {"frame": "letterbox_16x9", "default_fit": "frame_16x9"}` for the
  widescreen cinema-in-feed look without slicing off sweeping landscapes.
- **Typography:** Defaults to `cinema_sprocket` in v5 (see differentiator
  below). For the classic optional `stacked_cinema` layout (set
  `layout: "stacked_cinema"`), it pairs Title Case italic serif line 1
  (`DMSerifDisplay-Italic.ttf`, `text: "Yosemite"`) tightly above ALL-CAPS bold
  sans line 2 (`Poppins-Bold.ttf`, `subtitle: "NATIONAL PARK"`, ~1:2 height,
  ~10px gap, no hairline rule, both in warm mustard-gold `#E9C236`,
  `title_y: 800`, `title_shadow: 0.20`, `scrim: 0.0`). Place over mid/dark
  foliage, rock, or water; bump `scrim: 0.18` only if the sky behind it is pale.
  Zero chapters or date stamps needed.
- **Transitions:** ~85–90% hard cuts, plus **2–4 sparing `entry_fx`** on major
  bar hits only: `shake_in` (impact onto a big wide), `blur_in` (rack-focus on
  a bright reveal/chorus drop), and `whip_v` (paired with a `cream` flash into
  a dramatic finale shot like a waterfall or cliff). Never put `entry_fx` on
  every burst cut.
- **Audio ratio (~70% music / ~30% diegetic foley & ambience):** This is what
  makes the style feel expensive. Layer real `audio_stems` into the cold open
  and every `~1.1s` hold gap: birdsong, rushing car-window wind, footsteps on
  gravel, waves, waterfall roar. Add 1–3 subtle synthesized `sfx` (`sub_hit` on
  the title boom, `whoosh` into `shake_in`/`whip_v` transitions, `db: -18` to
  `-14`). Keep high dynamic contrast between the quiet open and the chorus.
- **Photo vs. video:** Best with 75%+ video. Use photos with `motion: "none"`
  inside the 4–7f (`0.17–0.23s`) riff bursts, or slow `zoom_in` (`zoom: 0.04`)
  on locked-off scenic holds.
- **Signature hook — 35mm sprocket & gate-slip:** Defaults to
  `FRAME_TYPES` `"filmstrip_35mm"` (dark vertical side rails `0..46` and
  `1034..1080` with rounded-rect sprocket holes and generic burned-amber edge
  markings `35MM`, `08A`, `30P`), `TITLE_LAYOUTS` `"cinema_sprocket"`
  (warm-ivory `#F4EFE6` tracked `InstrumentSerif-Italic` + burned-orange
  `#E87A3E` `REEL · 01A` counter + hairline rule, `DMMono-Medium` subtitle, no
  yellow; set `frame: "none"` / `title_layout: "stacked_cinema"` explicitly for
  the classic look), and `TRANSITION_TYPES` `"gate_slip"` (`6f` vertical
  blurred 35mm gate-slip slide with `28px` black frameline bar).

## Matching Soundtrack Prompt

### 3. `indie_cinema` — Psychedelic Indie Road-Trip (84 BPM, ~2.86s bar)

Start the music at the title-card boom using `music.offset` (e.g. `3.5–4.5s`)
so the opening `3–5s` cold open stays pure natural ambience.

> `{dur}-second cinematic, nostalgic psychedelic indie-rock soundtrack for a sweeping {destination} road-trip film. 84 BPM, 4/4 time, A minor with a bittersweet, euphoric lift. Warm, textured, tape-compressed instrumentation: slightly fuzzy and chorused mid-range electric guitar, deep round melodic bass, punchy dry vintage acoustic drums, crisp shaker and rim clicks, swirling warm analog synth pads, and a soaring phased-and-reverbed high electric guitar and vintage analog synth lead melody. {voice_clause} [0:00-0:01.2 Opening Hit] One massive, crunchy, resonant electric guitar, deep bass, and dry drum chord hit immediately on beat 1, followed by a dramatic open rest. [0:01.2-0:12 Call-and-Response Verse] Groovy verse alternating tight, syncopated, slightly overdriven electric-guitar sixteenth-note riff bursts with sparse one-second breathing gaps containing only dry shaker, crisp hi-hat or rim ticks, and warm quiet bass. [0:12-0:13.5 Build] Tight punchy acoustic drum fill and shimmering cymbal swell lifting sharply into the chorus. [0:13.5-0:22 Chorus] Lush, wide-stereo, euphoric payoff with swirling warm analog synth pads, soaring phased guitar and synth lead melody, punchy tape-compressed drums, and groovy bass with clear, steady quarter-note beats. [0:22-{end} Stop] Energetic two-beat turnaround ending on one crisp, abrupt full-band snare and chord stop with a short natural room decay.`

- **Vocal/lyric option:** Insert `vocal_clause` and hold vocals until the payoff: `Keep [0:00-0:13.5] instrumental so real trip foley owns the verse gaps; bring in a soaring, lightly reverbed indie-rock lead vocal at [0:13.5-0:22] with a short, original anthem refrain about open roads and golden light, finishing cleanly before the [0:22-{end}] stop.`
- **Instrumental toggle (often preferred for foley-heavy cuts):** Insert `instrumental_clause` so phased guitar and analog synth carry the `[0:13.5-0:22]` chorus alongside rich diegetic ambience.
