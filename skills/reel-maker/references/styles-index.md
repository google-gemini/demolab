# Style Presets, Playbooks & Music Blueprints

`reel-maker` ships **20 signature `vibe` presets across 5 mood families of
4 (`5 × 4 = 20`)** (default: `sunlit_postcard`): presets `01–05` are calibrated
from real travel edits, `06–10` are original author-designed genre-archetype
presets, `11–19` (plus the merged reusable `golden_memoir` + `thesis_caption`
option) are original styled remixes, and `20` (`comic_freeze`)
plus signature creative hooks across `01–14` are built-in additions (see
the per-style playbook (`describe-style`) for measured data, `06–10` specs,
style deltas, and creative hooks, and [edl-schema.md](edl-schema.md)
for exact `edl.json` fields). For any other request (classic warm 35mm
editorial, funny dialogue vlog, dreamy romantic, golden memoir, or quick photo
dump), pick the closest of the 20 presets and layer `style` and per-shot
`grade` overrides from [Custom / "Other" Vibes](#custom--other-vibes).

## 5 Mood Families (`STYLE_FAMILIES`)

Use these 5 families (4 styles each, `5 × 4 = 20`) for the 2-step mood-guided picker and for
matching free-form user descriptions (run `reel_maker.py list-styles --json` to
read the exact runtime catalog):

| Family Key | Label | Tagline | Keywords | Styles (`STYLE_ORDER`) |
| :--- | :--- | :--- | :--- | :--- |
| `warm_nostalgic` | Warm & Nostalgic | Sunlit film grain, keepsake frames, and reflective story arcs | warm, nostalgic, nostalgia, vintage, film, golden, sentimental, dreamy, postcard, keepsake, memories, memoir, epilogue, cozy, sunset, autumn, summer | `sunlit_postcard` (`01`), `faded_memory` (`04`), `letterpress_reel` (`11`), `epilogue_roll` (`18`) |
| `fast_hype` | Fast & Hype | Punchy beat drops, rapid flashes, rewind hooks, and kinetic cuts | fast, hype, energy, energetic, punchy, club, party, nightlife, action, adventure, rewind, blitz, vlog, upbeat, bold, graphics, stencil, kinetic, quick, montage | `burst_vlog` (`02`), `hype_kinetic` (`09`), `rewind_capsule` (`16`), `stencil_slice` (`19`) |
| `editorial_design` | Editorial & Design | Magazine grids, split windows, viewfinder HUDs, and rolling credits | editorial, design, magazine, zine, clean, modern, minimal, minimalist, architectural, grid, split, bento, viewfinder, credits, rolling credits, movie credits, fashion, aesthetic, curated, typography, sleek, city | `magazine_editorial` (`08`), `aperture_split` (`12`), `cinema_grid` (`13`), `closing_credits` (`17`) |
| `moody_cinematic` | Moody & Cinematic | Widescreen cinema, neon nights, monochrome noir, and epic builds | moody, cinematic, cinema, movie, epic, dramatic, dark, night, neon, noir, black and white, bw, monochrome, indie, road trip, coastal, widescreen, large-format, anthem, slow, atmospheric, horizon | `indie_cinema` (`03`), `bw_noir` (`07`), `midnight_dream` (`10`), `horizon_invert` (`15`) |
| `candid_retro` | Candid & Scrapbook | Camera-roll dumps, taped print stacks, comic freezes, and home-video warmth | candid, retro, scrapbook, photo dump, dump, collage, instant print, prints, friends, raw, casual, home video, analog tape, camcorder, 90s, camera roll, authentic, unfiltered, core memories, family, fun, comic, comic book, superhero, pop art, halftone, freeze frame | `core_memories` (`05`), `camcorder_98` (`06`), `print_toss` (`14`), `comic_freeze` (`20`) |

## 20-Style Preset Matrix

| `vibe` | Display Name | Matches prompts like | Length | BPM | Pacing / ASL | Default Grade & Texture | Frame / Fit | Title & Chapter Layout | Fonts (Title / Eyebrow or Sub / Meta / Subs) | Ink / Flash / LUFS |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `sunlit_postcard` *(default)* | Sunlit Postcard | "sunlit postcard", "postcard", "symmetrical", "pastel", "Mediterranean", "quirky", "summer film" | 20–35s | 116–122 *(~60 half-time)* | 4–5s hold, 1.8s 2x2 wipe, 1.0–1.5s cuts | `sunlit_postcard` (`_night`), grain `1`, halation `0.0` | `none` / `cover` *(outro `film_gate_rounded`)* | `postcard_stack` (`word_pop`) / `serif_place` + `micro_credit` | Jost Bold / Jost Bold / Jost Reg+Italic / Jost | `#FEE172` / `burn_amber` / `-14.5` |
| `burst_vlog` | Font-Roulette Burst Vlog | "fast", "font changing", "energetic", "city vlog", "collage burst", "curtain", "hype recap", "sticker" | 15–25s | 98–112 *(8th-note ~0.27–0.30s)* | 0.20s bursts, 4–6s hold, 0.30s montage | `vivid_natural`, grain `0`, halation `0.0` | `none` / `cover` *(closing `curtains`)* | `sticker_pop` *(opt. `font_cycle`)* / `minimal` | Archivo Black (+5 cycle) / Libre Caslon Text Bold / DM Mono / Poppins Bold | `#FFFFFF` *(accent `#FF2E88`)* / `white` / `-14.0` |
| `indie_cinema` | Indie Road-Trip Cinema | "cinematic", "road trip", "national park", "indie film", "teal and orange", "epic", "nature" | 20–35s *(up to 45s)* | 80–88 *(~2.8s bar)* | 3–5s open, 1.1s holds vs 0.17–0.30s bursts, 0.72s chorus | `teal_amber` (`_night`), grain `1`, halation `0.16` | `filmstrip_35mm` / `cover` *(opt. `none` or `letterbox_16x9`)* | `cinema_sprocket` (`slam`; opt. `stacked_cinema`) / `minimal` | Instrument Serif Italic / DM Mono / DM Mono / Lato Italic | `#F4EFE6` *(accent `#E87A3E`)* / `cream` / `-14.5` |
| `faded_memory` | 4:3 Nostalgic Memory | "nostalgic", "4:3", "black bars", "vintage", "soft", "faded", "throwback", "couples", "memories" | 11–25s | 138–146 *(~0.41s/beat)* | 1.5–1.9s hook, 0.5–0.9s body, 0.33s tail | `walnut_8mm` *(opt. `faded_memory`)*, grain `2`, halation `0.15` | `letterbox_4x3` / `frame_4x3` *(matte `#120D09`)* | `bar_caption` (persistent) / `minimal` | Be Vietnam Pro SemiBold / — / Be Vietnam Pro Med / Be Vietnam Pro | `#FFFFFF` / `burn_amber` / `-15.0` |
| `core_memories` | Core Memories Match-Cut | "core memories", "year recap", "0.5x", "POV", "match cut", "raw", "authentic", "camera roll" | 18–30s | 152–166 *(76–83 half-time)* | Act 1: 1.0–1.6s; Act 2: 0.65–0.85s; outro: ~1.5s | `camera_roll` (`_night`), grain `0`, halation `0.0` | `none` / `cover` | `micro_center` *(usually `title: null` + center subs)* | Lato Bold / — / Lato Bold / Lato Bold *(center)* | `#FFFFFF` / `none` / `-14.5` |
| `camcorder_98` | '90s Tape Camcorder | "analog tape", "90s", "camcorder", "retro tape", "home video", "tape", "retro", "date stamp" | 22–30s | 86–96 | Handheld 1.2–2.8s cuts, 3–4f static jumps | `analog_tape`, grain `4`, scanlines `0.11`, halation `0.0` | `camcorder_hud` / `cover` *(+ `timecode`)* | `tape_osd` / `date_stamp` | VT323 / Share Tech Mono / Share Tech Mono / Share Tech Mono | `#F6F5EE` *(orange `#FF8C1A`)* / `tape_static` / `-15.0` |
| `bw_noir` | Monochrome 35mm Noir | "black and white", "B&W", "monochrome", "noir", "artsy", "slow", "35mm", "Parisian" | 22–30s | 68–78 | Slow 1.8–3.2s cuts, 12–16f dissolves | `silver_gelatin` (`_night`), grain `3`, vignette `PI/6.5`, halation `0.10` | `none` / `cover` | `noir_editorial` / `minimal` | Cormorant SC SemiBold / Courier Prime + Instrument Serif Italic / Courier Prime / Instrument Serif Italic | `#FFFFFF` *(crimson `#D62828` rule)* / `black` / `-15.5` |
| `magazine_editorial` | Print Magazine Editorial | "magazine", "editorial", "zine", "lookbook", "aesthetic", "clean", "minimal", "triptych" | 20–28s | 102–114 | Crisp 1.0–1.8s page-turn cuts + 3-up strips | `editorial_warm`, grain `1`, halation `0.0` | `zine_cream` / `frame_zine` *(+ `triptych_v`)* | `magazine_masthead` / `zine_caption` | DM Serif Display / DM Mono / DM Mono + Courier Prime Italic / Courier Prime | `#141312` *(terracotta `#B84A27`)* / `warm` / `-15.0` |
| `hype_kinetic` | Kinetic Club Hype | "hype", "club", "festival", "adventure", "fast", "UKG", "house", "high energy", "party" | 14–20s | 126–134 | Zero slow intro, 0.23–0.46s cuts, drop flashes | `club_punch`, grain `0`, vignette `PI/8`, halation `0.0` | `none` / `cover` | `kinetic_echo` (`slam`; opt. `kinetic_poster`) / `kinetic_stamp` | Anton / Barlow Condensed ExtraBold / Barlow Condensed / Barlow Condensed Bold | `#FFFFFF` *(volt `#C8FF00` badge)* / `white` / `-14.0` |
| `midnight_dream` | Midnight Neon Cinema | "midnight", "neon", "nightlife", "tungsten-balanced night film", "moody", "after hours", "neon late-night cinema", "widescreen" | 20–28s | 92–100 | Hypnotic 1.0–2.4s cuts, 10f dissolves, step-print | `tungsten_800t` (`_day`), grain `3`, vignette `PI/5.5`, halation `0.28` (`red`) | `neon_scope_169` / `frame_16x9` *(matte `#070914`)* | `neon_glow` / `minimal` | Instrument Serif Italic / Courier Prime / Courier Prime / Instrument Serif Italic | `#FFF2F5` *(rose `#FF4D79` halo)* / `light_leak` / `-15.0` |
| `letterpress_reel` | Letterpress Spell-Out | "spell out", "letterpress", "warm film", "day to night", "weekend", "soulful", "terracotta" | 18–32s | 108–124 *(or 72–78 slow soul)* | Staccato letter hits, exhale hero, 1-beat body | `letterpress_warm` (`_night`), grain `2`, vignette `PI/8`, halation `0.14` | `letterpress_gate` / `cover` | `spellout_title` / `minimal` | DM Serif Display / DM Mono / DM Mono / Instrument Serif Italic | `#F6EFE2` *(terracotta `#E06D3B`)* / `amber_cream` / `-14.5` |
| `aperture_split` | Aperture Split-Window | "split window", "bento", "aperture", "city", "modern", "sleek", "alt-R&B", "clean" | 16–28s | 96–112 *(or 124–132 half-time)* | Opener, charcoal pause, 2/4-beat grid + bento | `slate_amber` (`_night`), grain `1`, halation `0.06` | `none` / `cover` | `aperture_opener` / `minimal` | Barlow Condensed ExtraBold / Space Mono / Space Mono / Space Mono | `#F2EFE9` *(persimmon `#E85D3F`)* / `amber_cream` / `-14.5` |
| `cinema_grid` | Viewfinder Tile-Grid | "viewfinder", "grid", "tile wipe", "travel vlog", "sleek", "hourglass", "modern cinema" | 16–30s | 118–132 *(or 98–104 funk)* | Hourglass: steady hook -> burst -> payoff | `coastal_slate` (`_night`), grain `1`, vignette `PI/7.5`, halation `0.08` | `viewfinder_split` / `cover` | `editorial` / `minimal` | Barlow Condensed Bold / Share Tech Mono / Share Tech Mono / Share Tech Mono | `#E6DFD3` *(amber `#F2A93B` dot)* / `amber_cream` / `-14.0` |
| `print_toss` | Scrapbook Print-Toss | "scrapbook", "photo dump", "digicam", "prints", "stack", "collage", "lots of photos" | 14–26s | 116–136 *(half-time sway)* | Cumulative 2-pass scatter, 2-speed ramp, living tail | `sunwashed_print`, grain `2`, halation `0.0` | `none` / `cover` *(`print_stack`)* | `print_stamp` / `minimal` | Instrument Serif Italic / Courier Prime / Courier Prime / Courier Prime | `#F7F3EC` *(amber `#D99B66`, matte `#171412`)* / `espresso` / `-14.5` |
| `horizon_invert` | Horizon Invert Anthem | "horizon", "inverted text", "widescreen", "anthem", "adventure", "large-format", "drone", "epic" | 20–34s | 104–120 *(or 90–96 half-time)* | Wide `2.39:1` hold + word hook -> 2-beat drop | `horizon_coastal`, grain `1`, vignette `PI/8`, halation `0.10` | `aperture_scope` / `cover` *(`default_aperture: "2.39"`)* | `invert_word` / `minimal` | Archivo Black / Space Mono / Space Mono / Space Mono | `#F2E6D0` *(coral `#E65A3E`)* / `amber_cream` / `-14.0` |
| `rewind_capsule` | Memory Rewind Capsule | "rewind", "year recap", "camera roll", "many clips", "capsule", "time capsule", "big trip" | 18–32s | 122–140 *(or 114–120)* | Reverse `2f` rewind -> 1s silence -> 1-beat dump | `vivid_natural` (`warm_film`), grain `1`, halation `0.0` | `none` / `cover` *(`rewind_burst`)* | `rewind_stack` / `minimal` | DM Serif Display / DM Mono / Nothing You Could Do / Lato | `#F5EFE4` *(rose `#E8A598`)* / `ink_plum` / `-14.0` |
| `closing_credits` | After the Credits | "closing credits", "rolling credits", "movie credits", "recap", "finale", "end of year" | 20–36s | 94–114 *(or 124–128 synth)* | Dimmed slate opener -> 1-beat + left credit crawl | `warm_film` (`_night`), grain `2`, vignette `PI/7.5`, halation `0.08` | `none` / `cover` *(`side_scrim`)* | `film_slate` / `minimal` | DM Serif Display / DM Mono / DM Mono / Instrument Serif Italic | `#F3EDE2` *(amber `#E87A48`)* / `charcoal` / `-15.0` |
| `epilogue_roll` | Epilogue Roll | "epilogue", "end credits", "bittersweet", "sentimental", "chapter end", "piano ballad" | 20–34s | 76–94 *(or 60–65 half / 124)* | Hero opener -> burn -> ~1s inset + bottom credits | `golden_memoir` + `selenium_bw` closer, grain `2`, halation `0.10` | `epilogue_matte` / `frame_epilogue` | `epilogue_header` / `minimal` | Cormorant SC Bold / DM Mono / DM Mono / Instrument Serif Italic | `#F1EAE0` *(gold `#D4A373`)* / `burn_amber` / `-15.0` |
| `stencil_slice` | Stencil Slice Hype | "stencil", "knockout", "mask", "graphics", "bold", "slice", "nightlife", "fast graphics" | 14–24s | 124–142 *(or 102–112 breaks)* | Knockout intro -> curtain -> 2-beat 8fps slice cuts | `obsidian_punch`, grain `1`, vignette `PI/8.5`, halation `0.0` | `none` / `cover` *(opt. `float_square` / `frame_square`)* | `stencil_callout` / `stencil_callout` | Archivo Black / Space Mono Bold / Space Mono Bold / Barlow Condensed Bold | `#E9DECE` *(coral `#FF5A36`)* / `charcoal` / `-14.0` |
| `comic_freeze` | Comic Book Freeze-Frame | "comic", "comic book", "superhero", "freeze frame", "halftone", "starburst", "pop art", "pow", "graphic novel" | 16–28s | 114–130 | Live action -> inked freeze-frame -> resume + 2–3 panel `comic_spread` | `comic_pop`, grain `1`, halation `0.0` | `none` / `cover` *(`comic_freeze`, `comic_spread`)* | `comic_cover` / `minimal` | Bangers / Space Mono Bold + Bangers / Space Mono Bold + Poppins Bold / Poppins Bold | `#FFE14D` *(red `#FF2E43`, ink `#0B0B0D`)* / `white` / `-14.0` |

Presets `01–06`, `08`, `12`, `14`, `16`, `18`, and `20` default to `vignette: ""`;
`bw_noir` uses `PI/6.5`, `hype_kinetic` / `letterpress_reel` / `horizon_invert`
use `PI/8`, `cinema_grid` / `closing_credits` use `PI/7.5`, `stencil_slice`
uses `PI/8.5`, and `midnight_dream` uses `PI/5.5`. Length/BPM primary ranges in
`11–20` match `STYLE_LABELS` metadata (emitted by `list-styles` and
`preview-styles`); parenthetical tempos note alternative reference-calibrated
feels. For brisk tracks
(`>= 120 BPM`, such as `hype_kinetic`, `faded_memory`, `core_memories`,
`aperture_split`, `cinema_grid`, `print_toss`, `rewind_capsule`,
`closing_credits`, `epilogue_roll`, `stencil_slice`, and `comic_freeze`
(`114–130 BPM`)), pass `--bpm-min 115 --bpm-max 190` to `reel_maker.py beats` so
the estimator locks to the full-time pulse instead of half-time.

### 20-Style Selection Comparison (`reel_maker.py select`)

Run `select --work-dir {work} --vibe {vibe}` (or `--vibe all`) after tagging
media so each style curates its own tailored subset instead of dumping the full
folder. Motion photo pairs are deduplicated (higher-scoring member wins per style),
`hygiene: "skip"` is hard-excluded everywhere, and skewed folders relax
thresholds smoothly (`fallback_relaxed: true`). See
[edl-schema.md](edl-schema.md#asset-selection-signals-asset_tagsjson--select)
for exact schemas and flags.

| `vibe` | Pool Share *(min/ideal/max)* | Photo Ratio *(min/ideal/max)* | Key Boosts | Key Avoids | `sort_mode` | Signature Slots *(count)* |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `sunlit_postcard` | 35 / 50 / 65% | 0 / 15 / 30% | `symmetry_score`, `architecture`, `scenic`, `water_beach`, `locked_off`, `wide`, `bright_sun`, `golden_hour`, `mean_sat` | `whip_pan`, `chaotic`, `high_action`, `night_neon`, `indoor_flat`, low quality | `arc` | `opener_title_hold` (1), `grid4_tiles` (4), `place_reveal` (1), `montage_main` (6–12), `outro_film_gate` (3–4) |
| `burst_vlog` | 55 / 72 / 85% | 10 / 35 / 55% | High variety: `food_coffee`, `city_street`, `friends_group`, `flatlay`, `joyful`, `playful`, `high_energy`, `photo` bursts | Dull/low-sat duplicates, `quality <= 2` | `arc` | `hook_blitz` (8–12), `hero_title_hold` (1), `curtain_burst` (6–10), `montage_main` (8–18), `closing_button` (1) |
| `indie_cinema` | 35 / 52 / 70% | 0 / 8 / 20% | `video`, `epic`, `cinematic`, `scenic`, `mountains`, `nature_falls`, `transit_pov`, `slow_pan`/`drone`, clean foley audio | `photo`, `flatlay`, `indoor_flat`, `chaotic`, `selfie_05x` | `arc` | `ambient_cold_open` (1), `boom_title` (1), `foley_holds` (3–5), `riff_bursts` (6–12), `chorus_payoff` (4–7), `final_stop` (1) |
| `faded_memory` | 35 / 50 / 65% | 5 / 25 / 45% | `landscape`/`square` (4:3 fit), `nostalgic`, `candid`, `romantic`, `friends_group`, `action_jump`, `handheld`, `golden_hour` | `indoor_flat`, sterile `architecture`, `harsh_shadow`, `night_neon`, `whip_pan` | `arc` | `kinetic_hook` (1), `intro_run` (3–5), `pre_burn_closeup` (1), `memory_montage` (6–12), `tail_flashes` (2–3) |
| `core_memories` | 40 / 55 / 70% | 0 / 5 / 15% | `video`, `portrait`, `selfie_05x`, `portrait_solo`, `pov`, dominant `face_anchor` match, `joyful`, `nostalgic`, `handheld` | `photo`, `flatlay`, `detail`, empty `architecture` wides | `scramble_contrast` | `bookend_opener` (1), `act1_slow_captions` (5–7), `act2_drop_montage` (8–14), `bookend_outro` (1) |
| `camcorder_98` | 35 / 50 / 65% | 0 / 5 / 15% | `video`, `handheld`, `candid`, `friends_group`, `interior_cozy`, `night_warm`, live `laugh`/`quote_hook`/`live_music`/`clean_waves` | `photo`, `drone`, `minimal`, `flatlay`, sterile `locked_off` | `chronological` | `cold_open_or_title` (1–2), `live_mic_moments` (1–3), `day_chronological` (6–12), `closing_tape` (1) |
| `bw_noir` | 25 / 38 / 52% | 10 / 30 / 50% | `contrast_span`, `backlit_silhouette`, `harsh_shadow`, `silhouette`, `architecture`, `rain_reflection`, `moody`, `locked_off`/`still` | `chaotic`, `playful`, `food_coffee`, `flatlay`, `indoor_flat`, low-contrast `overcast`, `whip_pan`, `action_jump`, `selfie_05x` | `day_to_night_acts` | `noir_opener_title` (1), `act1_coast_day` (3–5), `act2_after_dark` (3–5), `epilogue_silhouette` (1) |
| `magazine_editorial` | 30 / 45 / 60% | 25 / 55 / 75% | `photo`, `square`/`landscape`, `architecture`, `food_coffee`, `detail_texture`, `interior_cozy`, `serene`, `minimal`, `flatlay`, `still` | `chaotic`, `whip_pan`, `action_jump`, `high_action`, messy `nightlife_street`, `selfie_05x`, `quality <= 2` | `arc` | `cover_plate` (1), `hero_plates` (5–9), `triptych_spreads` (6–9 target; exact `0/3/6/9` cohesive triples), `closing_plate` (1) |
| `hype_kinetic` | 45 / 62 / 80% | 10 / 30 / 45% | `action_jump`, `high_energy`, `nightlife_street`, `transit_pov`, `neon_lights`, `tracking`/`pov`, `motion_score`, `contrast_span`, `mean_sat` | `serene`, `minimal`, `romantic`, `overcast`, `indoor_flat`, `detail_texture`, sleepy `locked_off` | `arc` | `build_blitz` (6–12), `drop1_title_slam` (1), `stamp_heroes` (2–3), `velocity_montage` (6–16), `loop_closer` (1) |
| `midnight_dream` | 28 / 42 / 58% | 0 / 15 / 30% | `landscape`/`square` (16:9), low `mean_luma`, `night_neon`, `night_warm`, `dusk_blue`, `rain_reflection`, `silhouette`, `moody`, `video` | `bright_sun`, `bright_vivid`, `food_coffee`, `flatlay`, `playful`, bright-day `action_jump`, `indoor_flat` | `dusk_to_midnight` | `twilight_open` (2–3), `dusk_bar_descent` (2–3), `step_print_heroes` (3–4, `fps >= 20`), `midnight_peak` (3–5), `closing_drift` (1–2) |
| `letterpress_reel` | 50 / 60 / 78% | 0 / 15 / 35% | `sunset_golden`, `golden_hour`, `architecture`, `nostalgic`, `food_coffee`, `serene`, `detail_texture`, `bright_sun`, `mean_luma_high`, `slow_pan` | `chaotic`, `whip_pan`, `night_neon`, `selfie_05x`, `neon_lights`, `indoor_flat` | `day_to_night` | `spellout_hits` (4–10, ideal 6), `exhale_hero` (1, `min_dur_s: 3.0`), `body_rhythm` (4–13, ideal 8), `dusk_closer` (1–3, ideal 2) |
| `aperture_split` | 42 / 55 / 68% | 0 / 10 / 25% | `architecture`, `city_street`, `minimal`, `transit_pov`, `symmetry_score`, `cinematic`, `overcast`, `tracking`, `harsh_shadow`, `over_shoulder` | `selfie_05x`, `chaotic`, `playful`, `flatlay`, `indoor_flat`, `bright_vivid` | `arc` | `opener_hero` (1, `min_dur_s: 2.0`), `bento_bridges` (2–6, ideal 4), `body_cuts` (4–14, ideal 8), `closing_walkoff` (1–3, ideal 2) |
| `cinema_grid` | 50 / 64 / 78% | 0 / 10 / 25% | `mountains`, `epic`, `nature_falls`, `drone`, `water_beach`, `action_jump`, `contrast_span`, `transit_pov`, `high_energy`, `cinematic` | `indoor_flat`, `selfie_05x`, `food_coffee`, `flatlay`, `interior_cozy`, `romantic` | `energy_hourglass` | `hook_open` (2–4, ideal 3), `grid_bridge_pair` (2), `predrop_burst` (4–12, ideal 7), `payoff_heroes` (3–10, ideal 6), `sunset_hold` (1–3, ideal 2) |
| `print_toss` | 60 / 74 / 95% | 35 / 70 / 95% | `photo`, `still`, `food_coffee`, `flatlay`, `friends_group`, `candid`, `portrait_solo`, `nostalgic`, `detail_texture` | `whip_pan`, `high_action`, `night_neon`, `drone`, `night`, `motion_score` | `contrast_alternate` | `pass1_base` (5–18, ideal 10), `pass2_overlap` (6–20, ideal 12), `living_hero` (1–2, ideal 2, video) |
| `horizon_invert` | 40 / 46 / 68% | 0 / 8 / 25% | `wide`, `epic`, `sky_horizon`, `scenic`, `mountains`, `drone`, `water_beach`, `nature_falls`, `cinematic`, `dusk_blue` | `selfie_05x`, `closeup`, `flatlay`, `food_coffee`, `indoor_flat`, `whip_pan` | `arc` | `establishing_opener` (1, `min_dur_s: 3.0`), `anthem_montage` (6–17, ideal 10), `reprise_closer` (1–2, ideal 2) |
| `rewind_capsule` | 72 / 88 / 100% | 15 / 38 / 65% | `friends_group`, `nostalgic`, `joyful`, `candid`, `mean_sat`, `water_beach`, `transit_pov`, `food_coffee`, `city_street`, `playful` | `indoor_flat`, `moody`, `minimal` | `chronological` | `rewind_source_pool` (4–18, ideal 10), `bridge_openers` (4–10, ideal 7), `capsule_main` (6–30, ideal 17), `ritardando_pair` (2) |
| `closing_credits` | 50 / 64 / 78% | 0 / 12 / 30% | `friends_group`, `nostalgic`, `joyful`, `night_warm`, `golden_hour`, `sunset_golden`, `scenic`, `nightlife_street`, `indoor_warm`, `wide` | `whip_pan`, `indoor_flat`, `flatlay`, `detail`, `minimal`, `chaotic` | `chronological` | `opener_slate` (1, `min_dur_s: 2.0`), `montage_main` (8–25, ideal 15), `closing_button` (1–2, ideal 2) |
| `epilogue_roll` | 45 / 58 / 72% | 15 / 38 / 60% | `romantic`, `nostalgic`, `portrait_solo`, `indoor_warm`, `golden_hour`, `interior_cozy`, `sunset_golden`, `friends_group`, `serene`, `silhouette` | `chaotic`, `whip_pan`, `high_action`, `action_jump`, `high_energy`, `bright_vivid` | `arc` | `opener_hero` (1, `min_dur_s: 1.8`), `inset_montage` (7–21, ideal 13), `mono_epilogue` (1–2, ideal 2) |
| `stencil_slice` | 42 / 48 / 70% | 0 / 8 / 20% | `motion_score`, `action_jump`, `high_energy`, `nightlife_street`, `high_action`, `contrast_span`, `neon_lights`, `transit_pov`, `epic`, `night_neon` | `serene`, `flatlay`, `food_coffee`, `indoor_flat`, `romantic`, `interior_cozy` | `energy_asc` | `knockout_opener` (1, `min_dur_s: 1.5`), `curtain_build` (2–5, ideal 3), `slice_drop_hits` (5–15, ideal 9), `erode_closer` (1–3, ideal 2) |
| `comic_freeze` | 48 / 62 / 78% | 0 / 25 / 55% | `action_jump`, `friends_group`, `playful`, `mean_sat`, `high_action`, `joyful`, `high_energy`, `water_beach`, `bright_vivid`, `contrast_span`, `nightlife_street`, `neon_lights` | `serene`, `indoor_flat`, `detail_texture`, `minimal`, `flatlay`, `overcast`, `interior_cozy`, `detail`, `locked_off` | `arc` | `cover_freeze` (1, `0.8s`), `hero_freezes` (2–4, ideal 3, `1.2s`), `action_panels` (4–14, ideal 7, `0.5s`), `spread_trio` (2–3, ideal 3, `0.5s`), `closer_freeze` (1, `1.0s`) *(all `allow_photo`)* |

---

> **On-demand loading:** Run `python3 scripts/reel_maker.py describe-style <vibe>` (or read `references/style-<vibe>.md`) to load only the selected style playbook and its matching music prompt instead of loading all 20 styles into context.

## Custom / "Other" Vibes

`edl.vibe` must always be one of the **20** preset keys above. Only reach for
the override table below when a user explicitly wants a merged option
(`golden_memoir`), a different framing, or the classic `editorial` title layout
(e.g. full-bleed 9:16 moody city without 16:9 bars, warm 35mm editorial, funny
dialogue vlog, dreamy romantic, or a quick photo dump). Start from the closest
base `vibe` and override `style` using any of the **46 `GRADES`** (15 classic +
15 `01–10` + 11 `v4` + 5 `v5`; see [edl-schema.md](edl-schema.md#grade-presets-46)):

| Requested Vibe | Base `vibe` | Key `style` Overrides | Per-Shot `grade` Variants | Pacing & Music Cue |
| :--- | :--- | :--- | :--- | :--- |
| **Golden memoir *(bonus option)*** *(intimate, bittersweet, single thesis line)* | `indie_cinema`, `faded_memory`, or `letterpress_reel` | `grade: "golden_memoir"`, `frame: "none"`, `default_fit: "cover"`, `halation: 0.14`, `grain: 1`, plus top-level `thesis_caption` (`text`, `tag`, `t0`, `t1`, `fade`) | `warm_film_golden`, `letterpress_warm_night` | 15–28s, 76–82 BPM, calm `1.5–2.0s` handheld cuts + 1 kinetic closer, `0.6s` warm fade-out; fingerpicked acoustic guitar + sparse felt piano |
| **Warm 35mm editorial** *(beach, island, classic)* | `indie_cinema` | `grade: "warm_film"`, `frame: "none"`, `title_layout: "editorial"`, `title_font: "InstrumentSerif-Italic.ttf"`, `title_size: 196`, `title_y: 740`, `title_anim: "none"`, `ink: "#FCF8F0"`, `scrim: 0.28`, `halation: 0.0`, `grain: 2`, `vignette: "PI/7.5"`, `flash: "warm"`, `target_lufs: -15.0` | `warm_film_night`, `warm_film_golden`, `warm_film_water`, `warm_film_falls` | 30–60s, 96–106 BPM, 1.5–2.6s cuts, 1–2 dissolves into sunset; breezy nylon guitar, electric piano, bass, congas, muted trumpet |
| **Funny dialogue vlog** *(chaotic, friends, jokes)* | `burst_vlog` | `grade: "funny_vlog"`, `title_layout: "editorial"`, `title_font: "Poppins-Bold.ttf"`, `title_size: 124`, `title_upper: false`, `title_kerning: -2`, `title_y: 740`, `ink: "#FFFDF7"`, `scrim: 0.28`, `grain: 1`, `flash: "warm"`, `sub_size: 50`, `target_lufs: -15.0` | `funny_vlog_night`, `clean_natural` | 40–75s, 95–112 BPM, 1.5–4.0s dialogue-led cuts, J/L-cuts, 1.2x punch-ins, subs on punchlines; sparse muted guitar, electric piano, pocket bass |
| **Moody night city (full-bleed)** *(Tokyo, NYC; prefer `midnight_dream` for 16:9 neon)* | `indie_cinema` | `grade: "moody_city"`, `frame: "none"`, `title_layout: "editorial"`, `title_font: "InstrumentSerif-Regular.ttf"`, `title_size: 184`, `title_kerning: 1`, `title_y: 740`, `title_anim: "none"`, `meta_font: "SpaceMono-Regular.ttf"`, `ink: "#F2F4F7"`, `scrim: 0.28`, `halation: 0.08`, `grain: 2`, `vignette: "PI/7.0"`, `flash: "cool"` | `moody_city_day`, `bw_film` | 20–45s, 100–118 BPM, 0.8–2.0s crisp cuts; nocturnal glassy synth arps, velvety electric piano, tight sub-bass, minimal rimshot |
| **Hype / adventure (editorial)** *(ski, sports; prefer `hype_kinetic` for club/poster)* | `burst_vlog` | `grade: "hype_fast"`, `title_layout: "editorial"`, `title_font: "BebasNeue-Regular.ttf"`, `title_size: 210`, `title_kerning: 4`, `title_y: 740`, `ink: "#FFFFFF"`, `scrim: 0.24`, `grain: 1`, `vignette: "PI/8.5"`, `flash: "white"`, `sub_size: 52` | `hype_fast_night`, `bw_film` | 15–35s, 120–138 BPM, 0.4–1.4s cuts + 0.2s drop bursts, `white` flashes; punchy melodic house / shuffling-hat bounce, warm sub, synth plucks |
| **Dreamy romantic** *(slow, golden hour)* | `faded_memory` | `grade: "dreamy_nostalgic"`, `frame: "none"`, `default_fit: "cover"`, `title_layout: "editorial"`, `title_font: "PlayfairDisplay-Italic.ttf"`, `title_size: 138`, `title_y: 740`, `meta_font: "DMMono-Regular.ttf"`, `ink: "#FBF5E9"`, `scrim: 0.25`, `grain: 3`, `vignette: "PI/6.8"`, `halation: 0.12`, `flash: "amber"`, `sub_family: "Lato"`, `sub_italic: true`, `target_lufs: -15.5` | `warm_film_golden`, `clean_natural` | 25–50s, 78–92 BPM, 1.8–3.5s cuts, `0.7–0.85x` slow-mo, 12–16f dissolves; soft felt piano, warm electric piano, fingerpicked guitar, brushed snare |
| **Quick photo dump** *(mostly pics, 15s)* | `burst_vlog` | `grade: "photo_dump"`, `title_layout: "editorial"`, `title_font: "InstrumentSerif-Italic.ttf"`, `title_size: 176`, `title_upper: false`, `title_kerning: -1`, `title_y: 740`, `meta_font: "SpaceMono-Regular.ttf"`, `ink: "#FAF6EE"`, `scrim: 0.26`, `grain: 2`, `vignette: "PI/8.0"`, `flash: "white"`, `sub_family: "Lato"`, `sub_bold: false`, `target_lufs: -14.5` | `bw_film`, `clean_natural` | 12–25s, 110–128 BPM, 0.22–0.6s photos, mix `cover`/`instant_print`/`matte_cream`/`split2`, `loop: true`; snappy kick/clap, funky bass, jangly guitar |

When overriding `title_layout: "editorial"`, `title.fade_in` / `title.fade_out`
default to `0.45s` (`0.55s` / `0.85s` on `end_card`), `scrim` defaults to
`0.28` (`0.24` on `end_card`), and `shadow` defaults to `0.52` unless set
explicitly. Remember `bw_film`
works well as a 1–2 shot contrast accent while `clean_natural` protects clips
that are already heavily graded. When blending cues (e.g., "Sunlit Postcard colors
but funny with our audio"), keep the visual `vibe` and pull pacing/ducking from
the mood cue (10–15s stripped-back music pocket + subtitles on punchlines).

---

## Adapting to Folder Mix (Videos, Photos & Orientation)

- **Mostly video (80%+ video):** Any of the 20 styles works natively. Tuck
  photos into `0.20–0.33s` bursts (`motion: "none"`), `grid4_peel` tiles,
  `triptych_v` strips, `spellout_hits`, `rewind_burst`, or an `instant_print` /
  `split2` pause in custom `editorial` edits.
- **Balanced mix (30–70% photos):** Best fits are `print_toss`, `comic_freeze`, `rewind_capsule`,
  `epilogue_roll`, `magazine_editorial`, `bw_noir`, `burst_vlog`,
  `sunlit_postcard`, and `faded_memory`. Alternate 2–3 video shots with 1–2 gently
  moving hero photos (`zoom_in` / `pan_lr`, `1.0–1.6s`), and concentrate rapid
  `0.20–0.30s` photo bursts on drops.
- **Mostly/all photos (80%+ photos):** Keep runtime tight (`12–25s`). Favor
  **`print_toss`** (cumulative scrapbook stack + `dive`), `comic_freeze`, `rewind_capsule`,
  `magazine_editorial` (`triptych_v`), `epilogue_roll` (`3:2` inset), `bw_noir`,
  `burst_vlog`, `faded_memory`, or the custom `photo_dump` recipe. Vary `motion`
  and avoid flat slideshows.
- **Horizontal (16:9 / 4:3 / 3:2) media:**
  - *Whole folder is mostly horizontal:* Choose `horizon_invert`
    (`aperture_scope`), `epilogue_roll` (`3:2` inset), `faded_memory`
    (`frame_4x3`), `midnight_dream` (`frame_16x9`), `magazine_editorial`
    (`frame_zine`), or enable `style: {"frame": "letterbox_16x9", "default_fit":
    "frame_16x9"}` on `sunlit_postcard`, `indie_cinema`, or `bw_noir`.
  - *Occasional horizontal scenic wide:* `fit: "cover"` with `pan_lr`/`pan_rl`
    (photos) or `focus: [fx, fy]` (videos).
  - *Horizontal group shot where `cover` cuts off people:* `fit: "blur_pad"`,
    `matte_dark`, `matte_cream` (optional `matte_color`), `instant_print` (photos),
    or pair two horizontal photos in `type: "split2"`.
- **Small folder (< 15 usable clips):** Favor `bw_noir` (slow `2–3s` cuts),
  `sunlit_postcard` (reuses 4 clips in `grid4_peel`), `faded_memory` (12–15 shots,
  ~12–15s), or `indie_cinema` (foreshadows 3–5 hero clips as `0.2s` slices, then
  expands them in the chorus). Avoid `burst_vlog` and `hype_kinetic` unless you
  can pull 25+ distinct moments.

---
