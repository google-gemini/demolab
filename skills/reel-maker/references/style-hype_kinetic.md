# 9. `hype_kinetic` — Kinetic Club Hype

- **Shot selection:** Pure kinetic energy and bold contrast — dancing, club
  lights, jumping into water, neon streets, scooters/boats/trains in motion,
  toasts/cheers, stadium/festival crowds, dramatic skylines, sunglasses/outfit
  flashes, and fast forward camera movement. Pull 30–50 punchy micro-moments so
  no clip feels repeated.
- **Asset selection & slot logic:** Keeps ~45–80% of the pool (ideal 62%; photo ratio `10–45%`, ideal `30%` — video-wins motion photos). Boosts `action_jump`, `high_energy`, `nightlife_street`, `friends_group`, `water_beach`, `transit_pov`, `neon_lights`, `city_street`, `tracking`/`handheld`/`pov`, `high_action`, `motion_score`, `contrast_span`, `mean_sat`, `bright_sun`, `night_neon`, `joyful`, and `chaotic`; cuts `serene`, `minimal`, `romantic`, `overcast`, `indoor_flat`, `detail_texture`, and sleepy `locked_off` clips. Slots: `build_blitz` (6–12), `drop1_title_slam` (1 punchy `wide`/`epic`/`action_jump`), `stamp_heroes` (2–3), `velocity_montage` (6–16), `loop_closer` (1, `joyful`/`portrait_solo`/`friends_group`). *Skewed-folder fallback:* on calm/photo-heavy folders, relaxes motion/energy thresholds and leans on saturated/high-contrast `motion: "none"` bursts.
- **Hook & pacing curve (14–20s):**
  1. `0–0.9s` **Instant impact (zero slow intro):** Slam straight into
     `0.23–0.46s` (half-beat/1-beat at `130 BPM`) cuts on frame 1.
  2. **Riser & drop (`~3–4s`):** Build with a brief `sfx` `riser` (`dur: 0.9`)
     into `kinetic_poster` (`anim: "slam"`) paired with a `2–3f` (`0.07–0.10s`)
     `white` flash and `sfx` `sub_hit`.
  3. **Peak rush (`0.23–0.46s` cuts):** Alternate rapid half-beat (`~0.23s`) and
     1-beat (`~0.46s`) cuts across 20–35 shots, flashing 1–3 brief single-word
     `kinetic_stamp` overlays (`0.23–0.40s` each, e.g. `"GO"`, `"LOUD"`, `"NOW"`).
  4. **Seamless loop (`loop: true`):** End on a tight bar-aligned hit that
     snaps straight back into frame 1 (no slow fade out, no end card).
- **Framing:** Full-bleed 9:16 (`cover`), punchy dynamic centering (keep
  action in the middle third so `zoom_snap` pops cleanly).
- **Typography:** Defaults to `kinetic_echo` in v5 (see differentiator below).
  For the classic optional `kinetic_poster` layout (set
  `layout: "kinetic_poster"`), at `y=860` (`max_w=720`, strictly inside
  `x=918`; zero yellow!): optional solid `#C8FF00` acid-volt badge with
  `#0B0B0D` `BarlowCondensed-ExtraBold.ttf` ALL-CAPS `eyebrow`, stacked above
  massive `#FFFFFF` `Anton-Regular.ttf` ALL-CAPS `text` (`title_size: 168`,
  tight leading `0.90x`, `title_shadow: 0.65`, `scrim: 0.0`, `anim: "slam"`,
  `fade_in/out: 0`). `chapter_layout: "kinetic_stamp"` flashes a massive 1-word
  `Anton-Regular.ttf` punch (`~185pt`, `max_w=720`, `y=920`, `#FFFFFF` or
  optional `color: "#C8FF00"`, `fade_in/out: 0`). Subtitles in bold
  `Barlow Condensed` `50` (`#FFFFFF`).
- **Transitions & FX:** Razor-sharp hard cuts + `rgb_punch` and `zoom_snap`
  `entry_fx` on bar-1 hits (2–5 per reel, never every cut) + 2–3 brief `2–3f`
  `white` flashes on drops. `club_punch` delivers glossy high-contrast,
  cool-electric shadows, `sat=1.22`, crisp `unsharp`, `grain: 0`, `vignette:
  "PI/8"`.
- **Audio ratio (~95–100% music + punch SFX):** `-14.0 LUFS` UK garage /
  melodic house (pass `--bpm-min 115 --bpm-max 190` to `beats`). Layer crisp
  `sfx` `riser` (`dur: 0.9`, peaking at `t0`), `sub_hit` (`-15 dB`), and
  `shutter` (`-16 dB`) on key drops and stamp pops; skip quiet spoken beds.
- **Photo vs. video:** Thrives on 60–90% fast-moving video; slot sharp flash
  photos (`motion: "none"`, `0.20–0.30s`) into peak half-beat clusters.
- **Signature hook — chromatic echo & beat-bounce zoom-pump:** Defaults
  to `TITLE_LAYOUTS` `"kinetic_echo"` (3 stacked oversized ghost-repeated lines
  in `#C8FF00` lime, `#FFFFFF`, and `#00F0FF` cyan; set `title_layout:
  "kinetic_poster"` explicitly for the classic poster) paired with `ENTRY_FX`
  `"beat_bounce"` (`6f` `1.07 -> 1.00` punch-zoom) and `"rgb_echo"` (`5f`
  diagonal RGB prism-split flash burst).

## Matching Soundtrack Prompt

### 9. `hype_kinetic` — High-Energy UK Garage & Melodic House (130 BPM)

> `{dur}-second sleek, glossy, high-energy UK garage and modern melodic house soundtrack for a rapid-cut travel highlight reel in {destination}. 130 BPM, 4/4 time with snappy two-step swung sixteenth-note hi-hats, F minor. Punchy, modern, club-ready electronic palette: tight knocking four-on-the-floor and skippy two-step kick, crisp layered clap and rimshot, deep rolling warm analog sub-bass, bright chopped glossy synth-chord stabs, sparkling arpeggiated synth pluck lead, filtered white-noise sweep, and taut snare build. Instant adrenaline from frame 1, clean low end, zero muddy distortion, and crisp bar-1 transients. {voice_clause} [0:00-0:03 Instant Pulse] Opens right on beat 1 with snappy two-step hats, filtered chopped synth stabs, and a tight pulsing kick building immediate momentum. [0:03-0:04.2 Riser] Crisp ascending snare roll and bright filtered noise sweep climbing sharply into the drop. [0:04.2-0:15 Full Drop] Explosive, crystal-clear drop on beat 1 with punchy kick, deep rolling sub-bass, infectious syncopated synth-chord stabs, sparkling pluck melody, and razor-sharp shuffling hats driving at steady peak energy. [0:15-{end} Loop Turnaround] High-energy two-bar turnaround maintaining full club drive straight to a crisp, exact bar-line cut with no slow fade-out for seamless looping.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Crisp, kinetic UK-garage vocal hook (tight, clean, rhythmic original lines or tasteful melodic vocal chops) riding the [0:04.2-0:15] drop with an energetic tagline suited to {destination}; clear vocals before the final beat of [0:15-{end}] so the loop hits on a clean percussion/synth bar.`
- **Instrumental toggle:** Insert `instrumental_clause` for a pure club-dub bed led by glossy synth stabs and arpeggiated plucks.
