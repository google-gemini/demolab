# 7. `bw_noir` — Monochrome 35mm Noir

- **Shot selection:** High-contrast geometry, dramatic shadows, silhouettes,
  sunbeams, rain-slicked cobblestones, moody portraits, steam/coffee, dark
  skies with bright clouds, and calm architectural vistas. Red-filter
  `silver_gelatin` darkens blue skies dramatically and makes warm skin and
  sunlit highlights glow. Switch to `silver_gelatin_night` on dark/noisy night
  clips (`hqdn3d` + `gamma=1.06`).
- **Asset selection & slot logic:** Most selective preset — keeps ~25–52% of the pool (ideal 38%; photo ratio `10–50%`, ideal `30%` — photo-wins motion photos). Massively boosts `contrast_span`, `backlit_silhouette`, `harsh_shadow`, `night_warm`, `dusk_blue`, `silhouette`, `architecture`, `city_street`, `rain_reflection`, `water_beach`, `portrait_solo`, `moody`/`cinematic`/`serene`/`minimal`, and `locked_off`/`slow_pan`/`still`; cuts `chaotic`, `playful`, `food_coffee`, `flatlay`, `indoor_flat`, low-contrast `overcast`, `whip_pan`, `action_jump`, and goofy `selfie_05x`. Uses `sort_mode: "day_to_night_acts"`. Slots: `noir_opener_title` (1, `min_dur_s: 2.2`, `wide`/`silhouette`/`architecture`/dramatic sky), `act1_coast_day` (3–5), `act2_after_dark` (3–5), `epilogue_silhouette` (1). *Skewed-folder fallback:* on all-day or low-contrast pools, relaxes score threshold (`fallback_relaxed: true`) and picks the highest `contrast_span` calm frames.
- **Hook & pacing curve (22–30s):**
  1. `0–4.5s` **Atmospheric opening:** One slow, poised wide or silhouette shot
     (`2.5–3.2s` or two shots dissolved together) where `noir_editorial` fades
     in smoothly (`fade_in: 0.6`, `fade_out: 0.6`) over the opening piano.
  2. **Contemplative body (`1.8–3.2s` cuts):** Unhurried cuts on downbeats and
     half-bars (`68–78 BPM`). Apply gentle `0.75–0.85x` slow-mo (`interp: true`
     **only** on smooth motion — waves, walking, drifting clouds; never whip
     pans or low-FPS clips).
  3. **Mid-reel breath:** Use 1–2 dramatic `black` flashes (`dur: 0.24–0.32`)
     between chapters/moods (e.g. daylight architecture -> night street).
  4. **Lingering close:** Hold a strong quiet portrait or twilight horizon for
     `3.0–3.5s` with a lingering `fade_out: 1.2`.
- **Framing:** Full-bleed 9:16 (`cover`), framed with strong negative space,
  leading lines, and `PI/6.5` vignette. Optional `letterbox_16x9` +
  `frame_16x9` works well for horizontal-heavy architectural shoots.
- **Typography:** `noir_editorial` (`CormorantSC-SemiBold.ttf`, `#FFFFFF`,
  `title_size: 112`, `title_upper: true`, `title_kerning: 10`, `title_y: 760`,
  `scrim: 0.22`, `title_shadow: 0.35`, default `fade_in/out: 0.6`) with
  `CourierPrime-Regular.ttf` `#EAEAE6` eyebrow, a crisp `64x4px` crimson-red
  `accent_ink` (`#D62828`) bar, and `InstrumentSerif-Italic.ttf` subtitle.
  Because `y=760` crosses `SAFE_RIGHT_TOP=780`, keep titles concise so they
  stay airy inside `max_w=740`. `chapter_layout: "minimal"` for sparse chapter
  labels; subtitles in italic `Instrument Serif` `50` (`#F4F4F0`).
- **Transitions & FX:** Blend hard cuts with 3–5 silky `12–16f`
  `dissolve_in_frames` and 1–2 `black` flashes. Keep `grain: 3`, `vignette:
  "PI/6.5"`, and subtle `halation: 0.10` (`warm`). Avoid flashy `entry_fx`.
- **Audio ratio (~85–95% music / ~5–15% room tone):** `-15.5 LUFS` melancholic
  felt piano, brushed upright bass, cello, and muted trumpet. Optional subtle
  rain, footsteps, or quiet street ambience (`-34` to `-40 dB`); skip loud SFX.
- **Photo vs. video:** Great with both video and fine-art stills (even 50/50
  mixed folders). Give stills very slow `zoom_in` / `zoom_out` (`zoom: 0.04`)
  or `pan_lr` across `2.0–2.8s` paired with `12–16f` dissolves.
- **Signature hook — selective color-pop, 2-up diptych & vertical type:**
  Spotlight one vivid hue inside B&W using `GRADES` `"noir_selective_amber"`
  (warm amber/gold/crimson) or `"noir_selective_teal"` (turquoise/cyan), pair
  contrasting video or still moments in `kind: "noir_diptych"` (2-up stacked/split
  B&W frames with a bold `4px` crimson `#D62828` divider and subtle opposite
  drift), and use `TITLE_LAYOUTS` `"noir_vertical"` (rotated vertical serif
  along the left safe rail `x=72..180, y=340..1360` + crimson `#D62828` bar).

## Matching Soundtrack Prompt

### 7. `bw_noir` — Slow Monochrome Noir Chamber-Jazz (74 BPM)

> `{dur}-second intimate, melancholic, cinema-noir chamber-jazz soundtrack for a slow monochrome 35mm travel film in {destination}. 74 BPM, 4/4 time, C minor. Moody, tactile, spacious acoustic ensemble recorded in a warm resonant room: close-miked soft felt upright piano playing sparse reflective chords, warm bowed solo cello, deep woody plucked upright bass, delicate slow brushed snare and ride cymbal, and a lyrical, subdued stem-out muted jazz trumpet carrying a haunting minimal melody. Elegant, poetic, restrained, and unhurried with rich dynamic space. {voice_clause} [0:00-0:05 Piano & Bass Open] Sparse, resonant solo felt piano chords joined by a single warm plucked upright bass note and subtle brushed cymbal air. [0:05-0:14 Cello Swell] Soft bowed solo cello enters with a slow, expressive counter-line as gentle brushed drums settle into a hushed 74 BPM pulse. [0:14-0:23 Muted Trumpet Peak] Lyrical, intimate muted trumpet enters warmly over layered piano, cello, and woody upright bass for a bittersweet emotional peak without harsh brass. [0:23-{end} Lingering Resolve] Trumpet and brushes ease away, leaving felt piano and a fading sustained cello note resolving softly on an open minor-9 chord with a long gentle decay.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Hushed, velvet, close-miked jazz vocal entering softly at [0:14-0:23] in duet with the felt piano and muted trumpet, delivering one spare, poetic original line about rain, shadow, and quiet streets in {destination}, leaving [0:23-{end}] pure piano and cello.`
- **Instrumental toggle:** Insert `instrumental_clause` so the muted trumpet and bowed cello carry the entire emotional arc.
