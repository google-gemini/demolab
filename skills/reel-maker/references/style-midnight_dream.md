# 10. `midnight_dream` — Midnight Neon Cinema

- **Shot selection:** Twilight-to-midnight atmosphere — neon storefronts, warm
  amber streetlights, bar/restaurant glow, dusk silhouettes, headlights, wet
  pavements, boat wakes at blue hour, ocean horizon at sunset, and intimate
  walking-from-behind clips. Use `tungsten_800t` on night/dusk/sunset shots
  (practical lights bloom with iconic red halation) and `tungsten_800t_day` on
  brighter overcast/greenery/daylight shots to pull them into the same nocturnal
  mood.
- **Asset selection & slot logic:** Very selective preset — keeps ~28–58% of the pool (ideal 42%; photo ratio `0–30%`, ideal `15%`). Boosts `landscape`/`square` (16:9 fit), low `mean_luma`, `night_neon`, `night_warm`, `dusk_blue`, `backlit_silhouette`, `golden_hour`, `neon_lights`, `rain_reflection`, `nightlife_street`, `city_street`, `silhouette`, `sunset_golden`, `interior_cozy`, `moody`/`romantic`/`cinematic`/`serene`, `tracking`/`slow_pan`/`handheld`, and `video`; strongly cuts `bright_sun`, `bright_vivid`, `food_coffee`, `flatlay`, `playful`, bright-day `action_jump`, and `indoor_flat`. Uses `sort_mode: "dusk_to_midnight"`. Slots: `twilight_open` (2–3), `dusk_bar_descent` (2–3), `step_print_heroes` (3–4 `video`, excludes `fps < 20`), `midnight_peak` (3–5), `closing_drift` (1–2). *Skewed-folder fallback:* on a 100% bright sunny pool, smoothly relaxes `min_score_threshold` (`fallback_relaxed: true` + `relax_notes`), picks the moodiest/lowest-luma clean assets, and grades daylight clips with `tungsten_800t_day`.
- **Hook & pacing curve (20–28s):**
  1. `0–4.5s` **Dusk descent:** Open at golden hour or blue hour (silhouette or
     glowing horizon, `2.0–2.4s` shots) as `neon_glow` fades softly into the top
     obsidian bar (`fade_in: 0.45`, `fade_out: 0.45`, or persistent with `0`).
  2. **Hypnotic body (`1.0–2.4s` cuts):** Drift deeper into warm practicals,
     emerald shadows, and neon streets on the `92–100 BPM` groove. Apply
     `step_print: true` (`~10 fps` weighted ghost-trail motion smear) to **2–4
     signature moving hero shots** (walking, spinning, water/wake, passing
     lights — never on static or low-FPS `~16 fps` clips).
  3. **Optional nocturnal chapter tag:** Drop a tiny soft-emerald `minimal`
     timestamp/place label (verified only, e.g. `"01:15 AM"`) in the bottom bar
     (`y=1310`, strictly above `1440`) or top bar (`y=300`).
  4. **Lingering exhale:** Drift back to a dark-horizon silhouette or warm
     streetlight glow (`2.5–3.0s`) with a lingering `fade_out: 1.0`.
- **Framing (`frame_16x9` `focus` check):** Defaults in v5 to `style.frame:
  "neon_scope_169"` (`1080x608` widescreen strip at inclusive rows
  `y=656..1263`, deep indigo-black `matte_color: "#070914"` `656px` bars + thin
  glowing double-neon border; pass `frame: "letterbox_16x9"` and
  `matte_color: "#000000"` for classic pure-black bars) with inherited
  `default_fit: "frame_16x9"`. Because a vertical 9:16 phone clip is cropped
  sharply to `16:9`, **set `focus: [0.5, fy]` on every vertical shot** so eyes,
  faces, and glowing horizons stay inside the strip (zero sliced heads).
- **Typography:** `neon_glow` anchored in the top matte bar (`y=430..625`,
  `max_w=840`, strictly above the `y=656` window and `SAFE_RIGHT_TOP=780`,
  below `269`): warm-white `#FFF2F5` `InstrumentSerif-Italic.ttf` `text`
  (`title_size: 108`, `title_upper: false`) with a soft glowing rose-magenta
  `#FF4D79` outer neon halo (`accent_ink`), plus tiny tracked
  `CourierPrime-Regular.ttf` soft-emerald `#A8E6CF` `subtitle` underneath
  (`scrim: 0.0`, default `fade_in/out: 0.45`). Subtitles in italic
  `Instrument Serif` `46` (`#FFF2F5`).
- **Transitions & FX:** Hypnotic hard cuts + 1–3 `10f` `dissolve_in_frames` +
  1–3 `light_leak` flashes (clipped cleanly inside the `16:9` window) and
  sparing `blur_in` `entry_fx`. `halation: 0.28` with `halation_tint: "red"`
  creates the glowing red-amber tungsten-balanced 800-speed bloom around highlights (`grain: 3`,
  `vignette: "PI/5.5"`).
- **Audio ratio (~90–95% music / ~5–10% night ambience):** `-15.0 LUFS`
  late-night alt-R&B / dream-pop / synth-noir. Optional whisper-soft ocean
  waves, night street tone, or live acoustic/flute (`eq: "flute_tame"`, `-34`
  to `-40 dB`).
- **Photo vs. video:** Ideal for **16:9/horizontal-heavy** and night-heavy
  video folders (80%+ video lets `step_print` shine). For stills, use slow
  `zoom_in` / `pan_lr` (`zoom: 0.03–0.04`) with `tungsten_800t` and `red`
  halation.
- **Signature hook — neon-bordered indigo matte & anamorphic flare:**
  Defaults to `frame: "neon_scope_169"` (`matte_color: "#070914"`,
  `fade_out_color: "#070914"`; deep indigo-black velvet matte + glowing
  double-neon `#FF2E63` / `#08D9D6` border around the `1080x608` `16:9` strip;
  pass `frame: "letterbox_16x9"` for plain black), slices major transitions with
  `ENTRY_FX` `"anamorphic_flare"` (`6f` horizontal cyan/magenta lens-flare
  streak), and adds optional `trail: true` (or float `0.15..0.92`, default
  `0.58`) on `step_print` shots (`lagfun` ghost motion trail).

*(Note: runtime and BPM figures inside playbooks `11–20` reflect
reference-calibrated or target feels; primary `STYLE_LABELS` ranges appear in the
[20-Style Preset Matrix](#20-style-preset-matrix) above.)*

## Matching Soundtrack Prompt

### 10. `midnight_dream` — Nocturnal Alt-R&B & Synth-Noir (96 BPM)

> `{dur}-second hypnotic, velvety, late-night alt-R&B, dream-pop, and nocturnal synth-noir soundtrack for a moody neon 16:9 travel film in {destination}. 96 BPM, 4/4 time, D minor. Lush, cinematic, rain-slicked after-hours instrumentation: silky warm chorused electric piano chords, expansive glassy vintage analog synth pads, deep smooth sub-bass, minimal echoing crisp rimshot and soft dusty brushed hi-hats, and dreamy reverb-drenched clean electric guitar swells with subtle tape shimmer. Sensual, wistful, glowing, spacious, and immersive. {voice_clause} [0:00-0:04.5 Dusk Drift] Wide glassy analog synth pads and soft shimmering reverb electric guitar swell gently into view with a distant echoing rimshot. [0:04.5-0:14 Neon Groove] Silky chorused electric piano chords, deep smooth sub-bass, and a minimal hypnotic 96 BPM rimshot and dusty brushed-hat groove settle in seamlessly. [0:14-0:22 After-Hours Swell] Lush fuller chorus texture layering a tender, glowing reverb-drenched electric guitar lead line and shimmering high pad harmonies over the steady rolling bass and echoing rimshot. [0:22-{end} Lingering Echo] Drums drop softly away on the final bar, leaving one warm, velvety electric piano and synth-pad minor-9 chord echoing smoothly into quiet darkness.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Silky, intimate alt-R&B / dream-pop lead vocal bathed in subtle hall reverb entering at [0:04.5-0:22] with tender, original late-night lyrics about neon reflections, warm streetlights, and lingering hours in {destination}; let [0:22-{end}] drift out on pure electric piano and synth-pad decay.`
- **Instrumental toggle:** Insert `instrumental_clause` so chorused electric piano and reverb-drenched guitar carry the after-hours swell cleanly (best if blending subtle live street music or speech).
