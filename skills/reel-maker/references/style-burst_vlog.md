# 2. `burst_vlog` — Font-Roulette Burst Vlog

- **Shot selection:** High-variety, colorful, sensory snapshots: balcony/street
  wides, iconic landmarks, top-down coffee and food flatlays, markets, friends
  walking from behind, storefronts, mirror/outfit check, and 2–3 vibrant
  nightlife or golden-hour pops. Reserve your single best steady, wide scenic
  overlook (4–6s) for the title hold.
- **Asset selection & slot logic:** Most inclusive preset — keeps ~55–85% of the pool (ideal 72%; photo ratio `10–55%`, ideal `35%`). Pulls high-variety `food_coffee`, `city_street`, `friends_group`, `nightlife_street`, `water_beach`, `flatlay`, `joyful`/`playful`/`high_energy`/`candid` clips and crisp photos for `0.20s` bursts; cuts dull/low-saturation duplicates and `quality <= 2`. Slots: `hook_blitz` (8–12, high variety), `hero_title_hold` (1, `min_dur_s: 3.0`, `wide`/`locked_off`/`slow_pan`), `curtain_burst` (6–10), `montage_main` (8–18), `closing_button` (1, `joyful`/`friends_group`). *Skewed-folder fallback:* uses a slow `zoom_in` wide photo for `hero_title_hold` on all-photo folders, and relaxes thresholds or reuses distinct sub-windows when the pool has `< 25` moments.
- **Hook & pacing curve (15–25s):**
  1. `0–2.5s` **Sensory blitz:** 10–13 rapid `0.20s` (6f) cuts (3 per beat at
     100 BPM; mix in 1–2 `0.17s` 5f cuts). Open on frame 1 with a bright, crisp
     establishing shot and alternate wide/close/flatlay every cut.
  2. `~2.5–8.0s` **Steady hero hold (`4–6s`):** One continuous wide scenic shot.
     `Welcome to` hard-pops immediately at `eyebrow_t0` over the quiet pause;
     `DESTINATION` hard-pops at `t0` right on the brass fanfare and cycles
     through 6 fonts every `0.25s`.
  3. `~8.0–10.6s` **Closing-curtain burst (`~2.5s`):** Switch back to 10–13
     `0.20s` cuts while `title` keeps cycling and accelerates (`cycle_accel_t0`
     at the burst start, `cycle_step_end: 0.12`). Simultaneously close
     `curtains` (`mode: "close"`, `hold_frames: 2`) linearly over both video
     and title to 2 frames of pure black at `y=960`.
  4. `~10.7s–end` **Snap-open montage:** Curtain snaps straight back to
     full-bleed on the piano groove with **zero text**. Cut 20–30 clips strictly
     on eighth notes (`~0.27–0.30s`, 8–9f), sprinkling 2–3 `0.13–0.17s` (4–5f)
     syncopations and 1–2 `0.43–0.47s` beats.
  5. **Ending:** Finish on a crisp, memorable real closing shot (0.8–1.5s) or
     tight `end_card` with `fade_out: 0.25` (or `loop: true`). **Never** leave a
     multi-second dead black tail.
- **Framing:** Full-bleed 9:16 (`cover`), clean and unbordered except during the
  closing curtain. Keep `title_y: 920` (near the `y=960` curtain seam so the
  bars slice dramatically across the word last); `max_w=740` keeps it clear of
  the right action rail (`x=918`).
- **Typography:** Defaults to `sticker_pop` in v5 (see differentiator below).
  For the classic optional `font_cycle` layout (set `layout: "font_cycle"`), it
  pairs a static white serif eyebrow (`Welcome to`,
  `#FAFEFF`, `LibreCaslonText-Bold.ttf`) above ALL-CAPS sunny yellow (`#ECCE16`,
  `scrim: 0.0`, `title_shadow: 0.18`, `fade_in/out: 0`) cycling through
  `ArchivoBlack-Regular.ttf`, `PlayfairDisplay-BoldItalic.ttf`,
  `SpecialElite-Regular.ttf`, `NothingYouCouldDo.ttf`,
  `PinyonScript-Regular.ttf`, and `CaveatBrush-Regular.ttf`. Skip chapters,
  date stamps, and subtitles unless a real spoken line sits in the quiet pause.
- **Transitions:** 100% hard cuts plus the single closing `curtains` transition.
  No dissolves, whip pans, or shake effects.
- **Audio ratio:** 95–100% music (punchy, bright, `-14.0 LUFS`). Optionally slip
  one crisp 1.5–2s live spoken line or laugh into the `2.5–5s` quiet pause
  before the fanfare hits.
- **Photo vs. video:** The single best style for **huge mixed or photo-heavy
  folders** (35–50+ assets). Use `motion: "none"` on `0.17–0.30s` photos; keep
  the 4–6s hero hold a real moving video whenever possible (or a slow
  `zoom_in`, `zoom: 0.06` panoramic photo if all-photo).
- **Signature hook — sticker-pop & paper-rip:** Defaults to
  `TITLE_LAYOUTS` `"sticker_pop"` (`ink: "#FFFFFF"`, `accent_ink: "#FF2E88"`;
  each word inside a bold slightly-tilted colored sticker pill cycling magenta
  `#FF2E88`, cyan `#00D1FF`, cream `#FFF8EB`, coral `#FF6B4A`, lime `#C8FF00` —
  no yellow — with thick dark offset shadow and varied fonts; set
  `title_layout: "font_cycle"` explicitly to keep the classic 6-font stack) plus
  `TRANSITION_TYPES` `"paper_rip"` (`4f` jagged torn-paper white-edge wipe) and
  `"push_up"` (`6f` vertical filmstrip push-slide).

## Matching Soundtrack Prompt

### 2. `burst_vlog` — Sunny Brass Fanfare & Piano Burst (100 BPM, 200 BPM 8th-note pulse)

> `{dur}-second upbeat, playful, celebratory travel-vlog soundtrack inspired by {destination}. 100 BPM, 4/4 time with a crisp, bouncy double-time eighth-note pulse (every 0.30 seconds), F major. Vibrant acoustic Latin-jazz and sunny brass-and-piano energy: tight rhythmic synth-bass and crisp percussion for the opening burst, dry wooden clave, bright joyful acoustic trumpets and trombone, warm upright bass, crisp sparkling solo acoustic piano playing a syncopated montuno, light shaker, congas, and snappy timbales. {voice_clause} [0:00-0:02.5 Hook Riser] High-energy, punchy, tightly stuttering rhythmic synth-bass and crisp percussion buildup loop, cutting abruptly to silence at 0:02.5. [0:02.5-0:05 Quiet Pause] Very sparse, dry, spacious pause with only two soft wooden clave taps and quiet room tone. [0:05-0:11 Brass Fanfare] Bright, joyful acoustic trumpet and trombone fanfare entering sharply on the downbeat, climbing into one long, soaring sustained high trumpet note backed by a warm rising bass swell. [0:11-0:19 Piano Groove] Brass stops sharply as a crisp, dry, bouncy, syncopated solo acoustic piano montuno locks onto clear eighth notes with very subtle light shaker. [0:19-{end} Finale] Punchy brass stab and snappy timbales pickup bursting into a celebratory full-band payoff that finishes cleanly on one tight, crisp final downbeat chord.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Joyful, punchy original hook vocal (English or light bilingual phrasing fitting {destination}) entering at [0:11-0:19] with crisp rhythmic chants and a bright celebratory chorus tagline into [0:19-{end}]; keep [0:02.5-0:05] open if placing a live spoken clip.`
- **Instrumental toggle:** Insert `instrumental_clause` so the solo trumpet fanfare and acoustic piano montuno lead cleanly (ideal under a quick spoken intro in `[0:02.5-0:05]`).

*(For cooler/non-tropical city trips, swap the salsa piano montuno and timbales
for a crisp staccato funk-pop upright piano, snappy snare, and bright indie
horn section while keeping the exact 5-part dynamic arc and 100–108 BPM.)*
