# 8. `magazine_editorial` — Print Magazine Editorial

- **Shot selection:** Sunlit, tactile, art-directed travel frames: boutique
  interiors, espresso & ceramics, linen outfits, stucco facades, coastal
  pools, flowers, food spreads, relaxed portraits, and clean architectural
  details. Pair visually related details (3 coffees, 3 doorways, 3 outfits, or
  wide/medium/detail of one scene) for `triptych_v` spreads.
- **Asset selection & slot logic:** Most photo-friendly preset — keeps ~30–60% of the pool (ideal 45%; photo ratio `25–75%`, ideal `55%` — photo-wins motion photos). Boosts `photo`, `square`/`landscape`, `architecture`, `food_coffee`, `detail_texture`, `interior_cozy`, `scenic`, `water_beach`, `serene`/`minimal`/`cinematic`/`romantic`, `flatlay`/`detail`/`wide`, `still`/`locked_off`/`slow_pan`, `golden_hour`/`overcast`/`indoor_warm`; cuts `chaotic`, `whip_pan`, `action_jump`, `high_action`, messy `nightlife_street`, `selfie_05x`, and `quality <= 2`. Slots: `cover_plate` (1, `quality >= 4`, iconic `scenic`/`architecture`/`food_coffee`), `hero_plates` (5–9), `triptych_spreads` (6–9 target; emits exact `0/3/6/9` cohesive mood/lighting triples), `closing_plate` (1, `sunset_golden`/`serene`). *Skewed-folder fallback:* on all-video pools, `photo_ratio` is skipped with a `warnings` entry (keeping `fallback_relaxed: false` unless another constraint relaxes) and plates/triples fill with the steadiest `locked_off`/`slow_pan` clips; on mixed video-heavy pools that miss the `25%` floor, `photo_ratio` relaxes with `fallback_relaxed: true` and `relax_notes`.
- **Hook & pacing curve (20–28s):**
  1. `0–2.5s` **Cover spread:** One bright, iconic hero shot framed inside
     `zine_cream` beneath the persistent `magazine_masthead` (`t0: 0.0`,
     `t1: total_dur`).
  2. **Page-turn spreads (`1.0–1.8s` cuts):** Crisp hard cuts locked to the
     `102–114 BPM` bossa-jazz groove (2–3 beats per page). Pair every 2–3
     spreads with an updated `zine_caption` (`FIG. 01` .. `FIG. 05`).
  3. **1–2 `triptych_v` feature spreads (`1.6–2.4s` each):** Place around the
     1/3 and 2/3 marks to break rhythm like a glossy contact-sheet page.
  4. **Clean closing page:** Land on a serene sunlit detail or portrait with
     `fade_out: 0.4` (or crisp `0.25`).
- **Framing (`frame_zine` & `triptych_v` `focus` check):** Locked
  `style.frame: "zine_cream"` (archival warm-cream `#F5F0E6` matte with a
  sharp `968x890` cutout at `x=56..1023, y=470..1359`) and
  `default_fit: "frame_zine"` (cover-crops into `968x890`, grades before
  padding, pads `#F5F0E6` at `(56, 470)`). Because `968x890` is nearly square
  (`1.09:1`), **set `focus: [fx, fy]` on vertical portraits** (e.g. `[0.5, 0.28]`).
  For `triptych_v` (3 stacked ~`3.4:1` wide horizontal strips — exact even
  `288/290/288` px heights with `12px` `#F5F0E6` gutters inside `968x890`),
  **explicitly check `focus` on all 3 strips** (and pick horizontal/wide shots or subjects with clean eye lines) so
  eyes, heads, or horizons are never sliced off.
- **Typography:** Persistent `magazine_masthead` anchored in the top cream
  margin (`y=278..452`, `max_w=940`, strictly above `y=780`, below `269`):
  left-aligned `eyebrow` (`"ISSUE NO. 01"`, `DMMono-Medium.ttf` `#141312`),
  right-aligned `subtitle` (`"OCT 2026"`, `#B84A27` terracotta), `2px`
  `#141312` hairline rule (`x=56..1024`), and ALL-CAPS `DMSerifDisplay-Regular.ttf`
  `#141312` masthead `text` (`scrim: 0.0`, `shadow: 0.0`, `fade_in/out: 0`).
  `chapter_layout: "zine_caption"` sits in the bottom cream margin (`x=68,
  y=1382`, `max_w=820`, stops before `x=918` and above `1440`): optional
  `#B84A27` `prefix` (`"FIG. 01"`) or `number` (`"01"`, auto-prefixed `FIG. `) +
  `CourierPrime-Italic.ttf` `#2A2622` `text` (`fade_in/out: 0`). Subtitles (use
  sparingly; `zine_caption` carries most text) render in `Courier Prime` `38`
  (`#F6F4EF`) inside the bottom of the `968x890` image window
  (`sub_margin_v: 590`).
- **Transitions & FX:** Crisp page-turn hard cuts + 1–2 optional subtle `warm`
  flashes (clipped strictly inside the `968x890` cutout so `#F5F0E6` paper
  stays untouched). `editorial_warm` + `grain: 1`, zero vignette/halation.
- **Audio ratio (~95–100% music):** `-15.0 LUFS` sunlit acoustic bossa-jazz.
  Optional whisper-soft café/wave ambience or 1 subtle `shutter` click (`-19 dB`)
  entering a `triptych_v` spread.
- **Photo vs. video:** The **strongest style for curated photo-heavy or
  50/50 mixed folders** (and great for mixed 16:9/4:3/3:2/9:16 assets since
  `968x890` flatters every orientation). Give photos `zoom_in` / `zoom_out`
  (`zoom: 0.03–0.05`) and `motion: "none"` or gentle video motion inside
  `triptych_v` strips.
- **Signature hook — auto color-swatch bar, page-slide & drop-cap issue:**
  Enable `swatch_bar: true` on `zine_cream` / `style` (auto-samples 4 dominant
  hex colors via `magick -colors 6` and renders 4 crisp `24x24` swatch squares
  in the bottom cream margin), set an oversized `issue_num` drop-cap (e.g. `"04"`)
  on `magazine_masthead`, and turn feature spreads with `TRANSITION_TYPES`
  `"push_left"` (`8f` smooth horizontal magazine page-turn slide).

## Matching Soundtrack Prompt

### 8. `magazine_editorial` — Sunlit Modern Acoustic Bossa-Jazz (108 BPM)

> `{dur}-second chic, airy, sunlit modern acoustic bossa-jazz soundtrack for a print travel-magazine lookbook from {destination}. 108 BPM, 4/4 time with a crisp, light syncopated bossa pulse, A major. Refined, organic boutique ensemble: crisp fingerpicked nylon-string acoustic guitar playing breezy syncopated chords, shimmering warm wooden-mallet vibraphone notes, taut round plucked upright bass, light feathery brushed snare and soft rim click, and delicate dry cabasa shaker. Effortless, gallery-clean, tactile, optimistic, and uncluttered. {voice_clause} [0:00-0:04 Breezy Cover] Solo crisp nylon-string acoustic guitar and soft cabasa shaker establishing the buoyant 108 BPM bossa rhythm on beat 1. [0:04-0:13 Editorial Groove] Warm plucked upright bass, feathery brushed snare, and playful sparkling vibraphone chords lock into a sleek, sunlit groove with crisp bar transitions. [0:13-0:19 Vibraphone Feature] Bright, delicate melodic vibraphone phrase dances lightly over steady nylon guitar and walking upright bass. [0:19-{end} Clean Close] Full acoustic quartet glides smoothly into a crisp, upbeat turnaround finishing on one resonant, clean nylon-guitar and vibraphone major-7 chord with a brief natural decay.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Airy, understated, conversational bossa-pop vocal (light, crisp, unforced) floating over [0:04-0:13] with short original lines about morning espresso, warm stone, and slow afternoons in {destination}, then stepping back for the [0:13-0:19] vibraphone feature.`
- **Instrumental toggle:** Insert `instrumental_clause` so nylon-string guitar and vibraphone keep the mix gallery-clean.
