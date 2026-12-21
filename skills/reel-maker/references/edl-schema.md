# `edl.json` Schema & Reference

`reel_maker.py render` reads a single JSON Edit Decision List and builds a
frame-exact `1080x1920` `30/1` CFR H.264 (High@L4.2, `yuv420p`, TV-range
BT.709) short-form vertical reel plus a full-range PC `{slug}_cover.jpg` cover image. See
[styles-index.md](styles-index.md) for the 20-style playbooks (across 5 mood families of 4)
and soundtrack prompts, and the per-style playbook (`describe-style`) for `01–05`
reference measurements, `06–10` design specs, `11–19` style specs, and
built-in creative hooks.

## Composite Order & Safe Zones

Final render layers are composited bottom-to-top in this exact order:

`shots/xfade` (and boundary `transition` mask wipes) -> `tex` (`halation` /
`bloom` in `gbrp` with `halation_tint` -> `grain` -> `vignette` -> `scanlines`,
back to `yuv420p` TV) -> `overlays` (`flashes` -> `frames` [`style.frame` +
`edl.frames[]`] -> `credits` `side_scrim` -> `blend_words` with `solid_color` ->
`title` -> `thesis_caption` -> `chapters` -> `end_card`) -> `blend_words` /
`invert_word` RGB (`exclusion`/`difference`/`screen`, batched per `(mode,
opacity)`) -> `credits` scroll strip -> `viewfinder_split` live progress bar
(`x=72..880, y=1427, 2px`) -> `timecode` drawtext -> `curtains` -> `ass`
(`subtitles`) -> `outro` (`luma_erode`) -> `fade_in` / `fade_out` (with optional
`fade_out_color`; skipped when `loop: true`; `0` is a true hard cut).

- Because `scanlines` and `flashes` run **before** `frames`, film burns, light
  leaks, and static stay strictly clipped inside `letterbox_4x3`,
  `letterbox_16x9`, `neon_scope_169`, `film_gate_rounded`, `zine_cream`,
  `letterpress_gate`, and the `18px` rounded `epilogue_matte` windows while
  matte bars and cream margins stay pure.
- Because `curtains` run **after** `title`, closing black bars slice directly
  over both the video and the title text.
- **Vertical 9:16 social video safe zones (`1080x1920`):** top UI `y=0..269` (`SAFE_TOP=269`),
  bottom UI `y=1440..1920` (`SAFE_BOTTOM=480`), right action rail
  `x=918..1080` for `y=780..1440` (`SAFE_RIGHT=162`, `SAFE_RIGHT_TOP=780`),
  left gutter `65px`, and `3:4` profile-grid crop `y=240..1680`. Centered
  titles auto-fit to `max_w=740` when their bottom reaches `y >= 780` (`720` for
  `font_cycle`, `kinetic_poster`, and `kinetic_stamp`, with `font_cycle`
  measuring trimmed ink width so wide scripts clear `x=918`), `max_w=860` when
  strictly above `y=780`, `820` for `bar_caption`, `840` for `neon_glow`, and
  `940` for `magazine_masthead`.

---

## Top-Level Fields

| Field | Type | Default | Notes |
| :--- | :--- | :--- | :--- |
| `slug` | string | `"trip_recap"` | Output prefix: `{slug}_reel.mp4`, `{slug}_cover.jpg` (and `{slug}_reel_nomusic.mp4` with `--also-nomusic`) |
| `vibe` | string | `"sunlit_postcard"` | One of the 20 `STYLE_ORDER` presets: `01–10` (`sunlit_postcard`, `burst_vlog`, `indie_cinema`, `faded_memory`, `core_memories`, `camcorder_98`, `bw_noir`, `magazine_editorial`, `hype_kinetic`, `midnight_dream`), `11–19` (`letterpress_reel`, `aperture_split`, `cinema_grid`, `print_toss`, `horizon_invert`, `rewind_capsule`, `closing_credits`, `epilogue_roll`, `stencil_slice`), and `20` (`comic_freeze`); unknown value errors |
| `style` | object | `{}` | Optional key/value overrides merged onto the chosen `vibe` (see [`style` Overrides](#style-overrides)) |
| `loop` | bool | `false` | Skips video `fade_in`/`fade_out` and applies a `0.05s` audio micro-fade in/out to avoid clicks. On vocal/lyric tracks, end on a clean lyrical phrase or instrumental bar so a sung word isn't sliced mid-syllable |
| `fade_in` / `fade_out` | float | `0.08` / `1.05` | Seconds (ignored when `loop: true`; `0` is a true hard cut, not a fade; audio fade-out defaults to `1.15` when `fade_out` is omitted; `outro: "luma_erode"` disables default `fade_out` unless `edl.fade_out` is explicitly set) |
| `fade_out_color` | string | `vibe.fade_out_color` or black | Optional `"#RRGGBB"` fade-out matte color (`#120D09` on `faded_memory`, `#070914` on `midnight_dream`, `#111315` on `epilogue_roll`, `#0D0C0F` on `stencil_slice`) |
| `crf` / `maxrate` / `bufsize` | int / str / str | `17` / `"14M"` / `2× maxrate` | H.264 quality, social-video bitrate cap, and VBV buffer size (honored in v6; pair with `aq-mode=3` dark-gradient tuning, pre-encode `deband` [opt-out `deband: false`], and strict BT.709 TV-range `limiter` clamp; auto-caps under `30 MB`) |
| `target_lufs` | float | `vibe.target_lufs` | Two-pass linear `loudnorm` target (`-14.0` to `-15.5` LUFS, `TP <= -1.8`) |
| `cover_time` | float | auto | Timestamp (s) for `{slug}_cover.jpg`; defaults to `title` midpoint, or when `title` is `null`/omitted, first subtitle midpoint or `0.5` |
| `subtitle_margin_v` | int | `vibe.sub_margin_v` or `500` | Default bottom margin (px) for `align: "bottom"` subtitles (`magazine_editorial` sets `590`); warned and clamped to `[480, 1531]` |
| `shots` | array | *required* | Contiguous list starting at `t0: 0.0` (`round(prev.t1*30) == round(cur.t0*30)`) |
| `frames` | array | `[]` | Timed frame/matte overlays: `[{type, t0, t1, aperture?, kicker?, counter?, reprise?, label?, specs?, matte_color?, swatch_bar?, swatch_colors?, swatch_src?, cover_src?}]` (in addition to persistent `style.frame`) |
| `title` | object/null | `null` | Opening/hero title card (see [`title` & `end_card`](#title--end_card)); set `null` for `core_memories` |
| `chapters` | array | `[]` | Chapter tags across 13 layouts (`minimal`, `serif_place`, `micro_credit`, `date_stamp`, `zine_caption`, `kinetic_stamp`, `stencil_callout`, `postage_stamp`, `ff_badge`, plus `sticker_pop`, `frosted_whisper`, `noir_vertical`, `kinetic_echo`) |
| `end_card` | object/null | `null` | Optional closing card; same shape as `title` (defaults to `layout: "editorial"`, `y: 650`, `rule: false`, `~0.68x` size, `fade_in`/`fade_out`: `0.55`/`0.85` for `editorial`/`noir_editorial`/`neon_glow`, else `0.0`/`0.0`) |
| `curtains` | array | `[]` | Animated `#000000` top/bottom shutter bars: `[{t0, t1, hold_frames?, mode?}]` |
| `flashes` | array | `[]` | Flash, film-burn, and light-leak overlays: `[{t, dur?, alpha?, color?}]` |
| `subtitles` | array | `[]` | Timed ASS captions: `[{t0, t1, text, align?, margin_v?, fade_ms?}]` |
| `music` | object/null | `null` | Soundtrack config, or `null` for live-audio-only / native platform audio |
| `audio_stems` | array | `[]` | Live clip dialogue, laughter, and diegetic ambience/foley stems |
| `sfx` | array | `[]` | Synthesized transition SFX (7 types): `[{type, t0, db?, dur?}]` |
| `transitions` | array | `[]` | Optional top-level boundary mask transitions: `[{shot, type, frames?, step_frames?, border_color?, border_px?, radius?, breakout?}]` (alternative to per-shot `transition` / `transition_in`) |
| `viewfinder` | object/null | `null` | Optional `viewfinder_split` HUD defaults: `{label?, specs?, progress_bar?: true}` (overridable per shot) |
| `credits` | object/null | `null` | Optional scrolling end-credits overlay (`mode: "side_rail" \| "bottom_window"`; see [v4 & v5 Overlays & Transitions](#v4--v5-overlays--transitions)) |
| `blend_words` | array | `[]` | Optional timed RGB `exclusion`/`difference`/`screen` (or `solid_color`) word overlays |
| `thesis_caption` | object/array/null | `null` | Optional lower-third left-aligned serif thesis + mono micro-tag overlay (dict or list; merged `golden_memoir` option; `x=72..860, y=1240..1420`) |
| `outro` | string/object/null | `null` | Optional closing effect (`OUTRO_TYPES`: `"none"`, `"luma_erode"`), or `{type: "luma_erode", dur?: 1.1, color?, feather?: 44.0}` (also accepted on the last shot) |

---

## `style` Overrides

`edl.vibe` selects the preset; `edl.style` is always a `dict` overriding
individual preset keys (never pass a string to `style`).

| Key | Type | Notes / Valid Values |
| :--- | :--- | :--- |
| `grade` | string | Default per-shot grade (any of the 46 [Grade Presets](#grade-presets-46)) |
| `grain` | int | Global film grain strength (`0`–`4`; `0` disables) |
| `vignette` | string | FFmpeg vignette angle (e.g. `"PI/8.5"`, `"PI/8"`, `"PI/7.5"`, `"PI/6.5"`, `"PI/5.5"`) or `""` to disable |
| `halation` *(alias `bloom`)* | float | Soft highlight bloom opacity (`0.0` disables; `0.06`–`0.28` typical; `bloom` is accepted as an alias) |
| `halation_tint` | string | Highlight bloom tint: `"warm"` (default) or `"red"` (tungsten-balanced 800-speed red-amber bloom in `midnight_dream`) |
| `scanlines` | float | CRT scanline overlay opacity (`0.0`–`0.25`, `0.0` disables; cached single-decode PNG composited in `tex` before `frames`; `camcorder_98`: `0.11`) |
| `flash` | string | Default `flashes[].color` (any of the 14 [Flashes](#flashes)), or `"none"` |
| `frame` | string | Persistent full-reel matte (any of the 13 [Frames](#frames-and-styleframe-13-types)) |
| `timecode` | bool | Draw ticking timecode (`VT323-Regular.ttf` at `x=82, y=1302`; `true` in `camcorder_98`, default `false`) |
| `timecode_start` | string | Optional starting `"HH:MM:SS:FF"` for `timecode` (default `"00:00:00:00"`) |
| `default_fit` | string | Fallback `fit` when a shot omits `fit` (`"cover"`, `"frame_4x3"`, `"frame_16x9"`, `"frame_zine"`, `"frame_epilogue"`, `"frame_square"`, `"frame_scope_239"`, `"frame_scope_45"`, `"frame_scope_169"`, etc.) |
| `default_aperture` | string | Default `aperture_scope` mode (`"2.39"` on `horizon_invert`; `APERTURE_MODES`: `"2.39"`, `"4:5"`, `"16:9"`, `"full"`) |
| `aperture_kicker` | string | Optional default kicker string for `aperture_scope` when `aperture != "full"` |
| `fade_out_color` | string | Optional `"#RRGGBB"` fade-out matte color (overridden by top-level `edl.fade_out_color`) |
| `matte_color` | string | Optional `"#RRGGBB"` override for `matte_dark` / `matte_cream`, `split2` fallback `bg`, `letterbox_4x3` / `letterbox_16x9` bars (and `frame_4x3` / `frame_16x9` padding; default `"#000000"`, e.g. `"#120D09"` deep walnut), and `neon_scope_169` (default `"#070914"`) |
| `swatch_bar` | bool | Optional (`zine_cream` on `style`, per-shot, or `frames[]`): auto-samples 4 dominant colors via ImageMagick quantization (from shot, `swatch_src`, or `cover_src`) and renders 4 `24x24` squares at `x=786..906, y=1384..1408` (override with optional `swatch_colors`, up to 4) |
| `target_lufs` | float | Preset loudness target (overridden by top-level `target_lufs`) |
| `title_layout` | string | One of 25 layouts: 11 classic/v3 + 8 v4 + 6 v5 (`comic_cover`, `frosted_whisper`, `sticker_pop`, `cinema_sprocket`, `noir_vertical`, `kinetic_echo`) |
| `title_font` | string | Staged TTF filename or `fc:<Name>` (see [Fonts](#available-fonts)) |
| `eyebrow_font` | string | Font for `title.eyebrow` (e.g. `"fc:Jost-Bold"`, `"LibreCaslonText-Bold.ttf"`) |
| `subtitle_font` | string | Font for line 2 in `stacked_cinema` (e.g. `"Poppins-Bold.ttf"`) |
| `meta_font` | string | Font for `editorial` eyebrow/subtitle, `minimal` chapters, and `micro_credit` upright text |
| `meta_italic_font` | string | Italic companion font for `micro_credit` (`"fc:Jost-Italic"` in `sunlit_postcard`, `"ShareTechMono-Regular.ttf"` in `camcorder_98`, `"CourierPrime-Italic.ttf"` in `bw_noir`/`magazine_editorial`/`midnight_dream`/`print_toss`, `"InstrumentSerif-Italic.ttf"` in `letterpress_reel`/`closing_credits`/`epilogue_roll`, `"NothingYouCouldDo.ttf"` in `rewind_capsule`, `"Poppins-Bold.ttf"` in `comic_freeze`, `"Lato-Italic.ttf"` in the remaining 9) |
| `title_size` | int | Base title point size (auto-shrunk down to `36`, or `20` for `bar_caption` / `micro_center`, to fit `max_w`) |
| `title_upper` | bool | Uppercase `title.text` (and `end_card` unless `end_upper` or `end_card.upper` is set) |
| `title_kerning` | int | Letter spacing in px (negative tightens, e.g. `-2`) |
| `title_y` | int | Default vertical position (px) for `title` |
| `title_anim` | string | `"none"` or `"slam"` |
| `title_shadow` | float | Soft drop-shadow opacity (`0.0`–`1.0`) |
| `ink` / `eyebrow_ink` / `accent_ink` | string | `"#RRGGBB"` primary title ink, eyebrow ink, and optional accent ink (e.g. `noir_editorial` crimson `#D62828` bar, `magazine_masthead` terracotta `#B84A27` subtitle, `kinetic_poster` `#C8FF00` badge, `neon_glow` `#FF4D79` outer halo) |
| `scrim` | float | Soft radial dark scrim opacity behind title (`0.0` skips the blur completely; legacy aliases `title_scrim` / `end_scrim`; `editorial` defaults to `0.28` title / `0.24` end card unless explicitly set) |
| `cycle_fonts` | string[] | Font list for `font_cycle` |
| `cycle_step` / `cycle_step_end` | float | Seconds per font (start / accelerated end) for `font_cycle` |
| `chapter_layout` | string | One of 13 layouts: `"minimal"`, `"serif_place"`, `"micro_credit"`, `"date_stamp"`, `"zine_caption"`, `"kinetic_stamp"`, `"stencil_callout"`, `"postage_stamp"`, `"ff_badge"`, `"sticker_pop"`, `"frosted_whisper"`, `"noir_vertical"`, `"kinetic_echo"` |
| `chapter_font` / `chapter_ink` / `chapter_scrim` | string / float | Optional default chapter font, `"#RRGGBB"` ink (honored by `minimal` too, e.g. `#A8E6CF` in `midnight_dream`, `#FEE170` in `sunlit_postcard`), and scrim (`0.0` in `midnight_dream`) |
| `sub_family` | string | ASS/fontconfig family name (e.g. `"Jost"`, `"Poppins"`, `"Lato"`, `"Be Vietnam Pro"`, `"Share Tech Mono"`, `"Space Mono"`, `"Instrument Serif"`, `"Courier Prime"`, `"Barlow Condensed"`) |
| `sub_size` | int | ASS font size (px at `1080x1920`) |
| `sub_bold` / `sub_italic` | bool/int | `true`/`false` (or `1`/`0`) |
| `sub_color` | string | `"#RRGGBB"` (or CSS `"#RRGGBBAA"`) primary fill; converted to ASS `&HAABBGGRR` |
| `sub_outline_color` | string | `"#RRGGBB"` / `"#RRGGBBAA"` (default `"#080808B2"`) |
| `sub_outline` / `sub_shadow` | float | Outline thickness / shadow depth (defaults `2.4` / `2.8`; `core_memories`: `0.6` / `1.5`) |
| `sub_back_color` | string | Shadow/box color `"#RRGGBB"` (e.g. `"#000000"`) |
| `sub_back_alpha` | float | ASS shadow/box **transparency** `0..1` (`0.0` = opaque, `1.0` = transparent; omitted defaults to `&H55`; `core_memories`: `0.53`, encoded as `round(0.53*255)` = `&H87000000`) |
| `sub_blur` | float | Soft ASS `\blur` strength (default `0.4` when `sub_border_style` is `1`, `0.0` when `3`; `core_memories`: `1.5`) |
| `sub_fade_ms` | int | Symmetric ASS fade in/out in ms (`0` omits `\fad`, default in `core_memories`; when omitted on the other 19 presets, uses `\fad(90,110)`) |
| `sub_spacing` | float | ASS letter spacing (default `0.4`) |
| `sub_upper` | bool | Uppercase all subtitle text (default `false`) |
| `sub_border_style` | int | `1` = outline + shadow (default), `3` = opaque box |
| `sub_align` | string | Default alignment: `"bottom"`, `"top"`, or `"center"` |
| `sub_margin_v` | int | Optional preset default bottom margin (px) for `align: "bottom"` subtitles (`590` in `magazine_editorial`, `500` in `epilogue_roll`; overridden by top-level `edl.subtitle_margin_v`) |

### Preset Defaults Snapshot

| `vibe` | `grade` | `title_layout` | `title_size` / `y` | `ink` | `scrim` / `shadow` | `grain` / `halation` | `frame` / `default_fit` | `flash` | `sub_align` / `sub_color` | `target_lufs` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `sunlit_postcard` | `sunlit_postcard` | `postcard_stack` | `168` / `740` | `#FEE172` | `0.0` / `0.25` | `1` / `0.0` | `none` / `cover` | `burn_amber` | `bottom` / `#FEE172` | `-14.5` |
| `burst_vlog` | `vivid_natural` | `sticker_pop` | `132` / `920` | `#FFFFFF` | `0.0` / `0.18` | `0` / `0.0` | `none` / `cover` | `white` | `bottom` / `#FFFFFF` | `-14.0` |
| `indie_cinema` | `teal_amber` | `cinema_sprocket` | `148` / `800` | `#F4EFE6` | `0.0` / `0.20` | `1` / `0.16` | `filmstrip_35mm` / `cover` | `cream` | `bottom` / `#FCF8F0` | `-14.5` |
| `faded_memory` | `walnut_8mm` | `bar_caption` | `40` / `455` | `#FFFFFF` | `0.0` / `0.0` | `2` / `0.15` | `letterbox_4x3` / `frame_4x3` *(`#120D09`)* | `burn_amber` | `bottom` / `#FFFFFF` | `-15.0` |
| `core_memories` | `camera_roll` | `micro_center` | `38` / `960` | `#FFFFFF` | `0.0` / `0.55` | `0` / `0.0` | `none` / `cover` | `none` | `center` / `#FFFFFF` | `-14.5` |
| `camcorder_98` | `analog_tape` | `tape_osd` | `132` / `740` | `#F6F5EE` | `0.0` / `0.85` | `4` / `0.0` *(scanlines `0.11`)* | `camcorder_hud` / `cover` | `tape_static` | `bottom` / `#F6F5EE` | `-15.0` |
| `bw_noir` | `silver_gelatin` | `noir_editorial` | `112` / `760` | `#FFFFFF` | `0.22` / `0.35` | `3` / `0.10` *(warm)* | `none` / `cover` | `black` | `bottom` / `#F4F4F0` | `-15.5` |
| `magazine_editorial` | `editorial_warm` | `magazine_masthead` | `128` / `382` | `#141312` | `0.0` / `0.0` | `1` / `0.0` | `zine_cream` / `frame_zine` | `warm` | `bottom` / `#F6F4EF` | `-15.0` |
| `hype_kinetic` | `club_punch` | `kinetic_echo` | `168` / `860` | `#FFFFFF` | `0.0` / `0.65` | `0` / `0.0` | `none` / `cover` | `white` | `bottom` / `#FFFFFF` | `-14.0` |
| `midnight_dream` | `tungsten_800t` | `neon_glow` | `108` / `538` | `#FFF2F5` | `0.0` / `0.0` | `3` / `0.28` *(red)* | `neon_scope_169` / `frame_16x9` *(`#070914`)* | `light_leak` | `bottom` / `#FFF2F5` | `-15.0` |
| `letterpress_reel` | `letterpress_warm` | `spellout_title` | `124` / `780` | `#F6EFE2` | `0.24` / `0.48` | `2` / `0.14` | `letterpress_gate` / `cover` | `amber_cream` | `bottom` / `#F6EFE2` | `-14.5` |
| `aperture_split` | `slate_amber` | `aperture_opener` | `158` / `720` | `#F2EFE9` | `0.22` / `0.58` | `1` / `0.06` | `none` / `cover` | `amber_cream` | `bottom` / `#F2EFE9` | `-14.5` |
| `cinema_grid` | `coastal_slate` | `editorial` | `138` / `760` | `#E6DFD3` | `0.22` / `0.45` | `1` / `0.08` | `viewfinder_split` / `cover` | `amber_cream` | `bottom` / `#E6DFD3` | `-14.0` |
| `print_toss` | `sunwashed_print` | `print_stamp` | `78` / `330` | `#F7F3EC` | `0.0` / `0.55` | `2` / `0.0` | `none` / `cover` | `espresso` | `bottom` / `#F7F3EC` | `-14.5` |
| `horizon_invert` | `horizon_coastal` | `invert_word` | `152` / `960` | `#F2E6D0` | `0.0` / `0.0` | `1` / `0.10` | `aperture_scope` / `cover` *(default `2.39`)* | `amber_cream` | `bottom` / `#F2E6D0` | `-14.0` |
| `rewind_capsule` | `vivid_natural` | `rewind_stack` | `132` / `800` | `#F5EFE4` | `0.0` / `0.48` | `1` / `0.0` | `none` / `cover` | `ink_plum` | `bottom` / `#F5EFE4` | `-14.0` |
| `closing_credits` | `warm_film` | `film_slate` | `92` / `820` | `#F3EDE2` | `0.0` / `0.0` | `2` / `0.08` | `none` / `cover` | `charcoal` | `bottom` / `#F3EDE2` | `-15.0` |
| `epilogue_roll` | `golden_memoir` | `epilogue_header` | `76` / `334` | `#F1EAE0` | `0.0` / `0.0` | `2` / `0.10` | `epilogue_matte` / `frame_epilogue` | `burn_amber` | `bottom` / `#F1EAE0` | `-15.0` |
| `stencil_slice` | `obsidian_punch` | `stencil_callout` | `126` / `910` | `#E9DECE` | `0.0` / `0.72` | `1` / `0.0` | `none` / `cover` *(opt. `float_square`)* | `charcoal` | `bottom` / `#E9DECE` | `-14.0` |
| `comic_freeze` | `comic_pop` | `comic_cover` | `162` / `420` | `#FFE14D` | `0.0` / `0.0` | `1` / `0.0` | `none` / `cover` | `white` | `bottom` / `#FFE14D` | `-14.0` |

---

## Shot Objects (`shots[]`)

`src` accepts a `manifest.json` tag (`"V03"`, `"P07"`) or an exact filename in
`raw/` (`"IMG_9223.MOV"`). Shots are content-hash cached (including inherited
`vibe` fields such as `grade`, `default_fit`, and `matte_color`). Unknown `fit`
values fail immediately with the valid list. Color grading always runs
**before** `matte_dark`, `matte_cream`, `instant_print`, `frame_4x3`, `frame_16x9`,
`frame_zine`, `frame_epilogue`, `frame_square`, and `frame_scope_*` padding so
borders, cream margins, and black/matte bars stay untinted.

### Shared Flags (Video & Photo)

- `id` *(optional)*: label (default `s01`, `s02`, ...).
- `t0`, `t1` *(required)*: film start/end in seconds.
- `fit`: inherits `vibe.default_fit` when omitted.
  - `"cover"`: fill `1080x1920`, anchored by `focus`.
  - `"blur_pad"`: fit inside `1080x1920` over a blurred copy of the shot.
  - `"matte_dark"` / `"matte_cream"`: padded matte (defaults `#11100F` / `#F4EFE6`).
  - `"frame_4x3"`: cover-crop into `1080x810` using `focus`, grade, then pad `#000000` (overridable via `style.matte_color` or per-shot `matte_color`) to `1080x1920` (`y=555..1364`).
  - `"frame_16x9"`: cover-crop into `1080x608` using `focus`, grade, then pad `#000000` (overridable via `style.matte_color` or per-shot `matte_color`) to `1080x1920` (inclusive rows `y=656..1263`).
  - `"frame_zine"`: cover-crop into `968x890` using `focus`, grade, then pad archival warm-cream `#F5F0E6` to `1080x1920` at `(56, 470)` (both video & photo; pair with `zine_cream`).
  - `"frame_epilogue"`: cover-crop into `960x640` using `focus`, grade, pad `#111315` at `(60, 410)` (default on `epilogue_roll`).
  - `"frame_square"`: cover-crop into `1000x1000` using `focus`, grade, pad `#0D0C0F` at `(40, 410)` (opt-in on `stencil_slice` with `float_square`; default is full-bleed `none` / `cover`).
  - `"frame_scope_239"` / `"frame_scope_45"` / `"frame_scope_169"`: `aperture_scope` windows padded in `#0F1110` — `1080x452` at `(0, 734)`, `1080x1350` at `(0, 285)`, and `1080x608` at `(0, 656)` (auto-selected by `aperture` unless `fit` is explicitly set; 8 `FRAME_WINDOWS` total).
  - `"instant_print"` *(photo only)*: white instant-print frame with optional `caption`.
- `matte_color` *(optional)*: `"#RRGGBB"` override for `matte_dark` / `matte_cream`, `frame_4x3`, and `frame_16x9` (also accepted via `style.matte_color`).
- `focus`: `[fx, fy]` in `0..1` (default `[0.5, 0.5]`), crop anchor for `cover`, `frame_4x3`, `frame_16x9`, `frame_zine`, `frame_epilogue`, `frame_square`, and `frame_scope_*` (e.g. `[0.5, 0.3]` to keep heads framed).
- `hflip`: `bool` (default `false`). Mirrors horizontally **before** `focus` cropping (for `core_memories` match-cuts, `triptych_v` strips, and `grid4_peel` items). Never enable on shots with readable text, signs, logos, or license plates.
- `entry_fx` (`ENTRY_FX`, 14 values): `"none"` (default) | `"shake_in"` | `"blur_in"` | `"whip_v"` | `"rgb_punch"` | `"zoom_snap"` | `"flash_warm"` | `"negate_spike"` | **v5:** `"tape_glitch"` (`3f` tracking tear + chroma offset) | `"beat_bounce"` (`6f` `1.07 -> 1.00` punch-zoom) | `"rgb_echo"` (`5f` diagonal RGB prism burst) | `"anamorphic_flare"` (`6f` feathered horizontal cyan/magenta streak PNG overlay) | `"shutter_frame"` (`3f` white camera-flash border + viewfinder brackets + top-right `1/1000s · ISO 400` readout) | `"prism_strip"` (`6f` sweeping `180px` refracted vertical glass slice). Use sparingly (2–5 per reel on major bar hits).
- `step_print`: `bool` (default `false`, video). Neon late-night cinema-style weighted frame-blend ghost-trail smear normalized to exact `30/1` CFR and `n_frames`. Pair with optional `trail` on 2–4 moving hero shots in `midnight_dream` (avoid on static or low-FPS clips).
- `trail`: `bool` or `float` (`0.15..0.92`, default `0.58` when `true`; video and `triptych_v`). Lightweight `lagfun=decay=...` ghost motion trail (typically paired with `step_print: true`).
- `gate_weave`: `bool` (default `false`). Deterministic 15 fps analog projector jitter (`±4px` x / `±3px` y every 2 frames on a `1.03x` scale). Pair with `film_gate_rounded`.
- `grade`: optional grade preset (defaults to `vibe.grade`).
- `dissolve_in_frames`: optional even integer (e.g. `12` = `0.40s`) for a centered cross-dissolve from the previous shot with zero timeline drift.
- `kind` *(or `type`)*: one of 13 `SHOT_KINDS` (`"video"`, `"photo"`, `"split2"`, `"grid4_peel"`, `"triptych_v"`, `"print_stack"`, `"rewind_burst"`, `"knockout_text"`, and **v5:** `"comic_freeze"`, `"comic_spread"`, `"dual_cam"`, `"live_bento"`, `"noir_diptych"`; auto-detected for regular video/photo).
- `frame`: set `"none"` to suppress `vibe.frame` on that individual shot (auto-suppressed on `knockout_text`, `print_stack`, `rewind_burst`, `comic_freeze`, `comic_spread`, `dual_cam`, `live_bento`, and `noir_diptych`).
- `transition` *(alias `transition_in`)*: optional v4/v5 deterministic boundary transition into this shot — string in `TRANSITION_TYPES` (10 total: `"stagger_bento"`, `"tile_grid_2x4"`, `"slice_blinds"`, `"slice_bands"`, `"slice_chevron"`, plus **v5:** `"paper_rip"`, `"push_up"`, `"push_left"`, `"gate_slip"`, `"double_exp"`) or object `{type, frames?, step_frames?: 4, border_color?: "#F2EFE9", border_px?: 2, radius?: 12, breakout?: bool}`. `render` enforces even frame counts `>= 4` for symmetric half-handles. Defaults: `stagger_bento` `18f`, `tile_grid_2x4`/`slice_*` `16f`, `paper_rip` `4f`, `push_up` `6f`, `push_left` `8f`, `gate_slip` `6f`, `double_exp` `18f`; `slice_*` auto-enable `breakout`.
- `aperture` *(+ `kicker`, `counter`, `reprise`)*: optional per-shot crop aspect ratio for `aperture_scope` (`"2.39"`, `"4:5"`, `"16:9"`, `"full"`; aliases `"2.39:1"`, `"9:16"`). Auto-selects the matching `frame_scope_*` fit unless `fit` is set.
- `hud_label` *(alias `viewfinder_label`)* / `hud_specs`: optional per-shot `viewfinder_split` HUD overrides (defaults to top-level `viewfinder` or `01 / <TITLE>`).

### Video Shot

- `src`, `ss`, `se` *(required)*: source start/end in seconds (`se > ss` is enforced). Speed is derived as `(se - ss) / (t1 - t0)`; keep `1.0x` on synced speech.
- `crop` *(optional)*: FFmpeg crop applied before scaling, e.g. `"crop=iw*0.86:ih*0.86:iw*0.08:ih*0.02"`.
- `interp` *(optional, default `false`)*: optical-flow `minterpolate` when slowed below `~0.87x` (smooth motion only; never whip pans; post-`tpad` `fps,settb,setpts,trim` guarantees exact `30/1` CFR and exact `n_frames`).
- Valid `fit` (`VIDEO_FITS`, 12): `cover`, `blur_pad`, `matte_dark`, `matte_cream`, `frame_4x3`, `frame_16x9`, `frame_zine`, `frame_epilogue`, `frame_square`, `frame_scope_239`, `frame_scope_45`, `frame_scope_169`.

### Photo Shot

- `src` *(required; omit `ss`/`se`)*.
- `motion`: `"zoom_in"` (default), `"zoom_out"`, `"pan_lr"`, `"pan_rl"` (with `cover`), or `"none"` (best for `0.17–0.35s` bursts).
- `zoom`: `float` (default `0.07`, i.e. 7% push; use `0.02–0.04` for short or deadpan cuts).
- `caption` *(optional)*: short stamp printed on the bottom border when `fit: "instant_print"`.
- Valid `fit` (`PHOTO_FITS`, 13): all 12 video fits plus `instant_print`.

### 2-Up Stacked Photo Shot (`split2`)

`{type: "split2", t0, t1, srcs: ["P03", "P04"], gutter?: 10, bg?: "#11100F", motion?: "zoom_in" | "none", grade?, dissolve_in_frames?}`

### 3-Up Stacked Triptych (`triptych_v`)

`{type: "triptych_v", t0, t1, srcs: [{src, ss?, se?, speed?, focus?, hflip?, crop?, grade?}, ...x3], gutter?: 12, bg?: "#F5F0E6", in_zine?: bool, grade?, dissolve_in_frames?}`

- Stacks **exactly 3** horizontal video or photo strips top-to-bottom (`ss` optional for videos, defaults `0.0`; `se`/`speed`/`crop`/`grade` also optional per strip; `focus` defaults `[0.5, 0.5]`; set `hflip: true` only with zero readable text).
- When `in_zine` is `true` (auto-defaults to `true` when `vibe.frame == "zine_cream"`), renders inside the `968x890` cutout at `(56, 470)` using exact even `288/290/288` px strip heights (with default `12px` gutters) graded before compositing onto untinted `bg` (`#F5F0E6`); otherwise fills `1080x1920`.
- Always inspect `focus` on every strip so faces and horizons stay framed inside each wide strip.

### Clockwise 2x2 Quadrant Wipe (`grid4_peel`)

`{type: "grid4_peel", t0, t1, base_a: {src, ss?, hflip?}, base_b: {src, ss?, hflip?}, tiles: [{src, ss?, hflip?}, {src, ss?, hflip?}, {src, ss?, hflip?}, {src, ss?, hflip?}], step_times?: [float, ...], grade?}`

- Each `src` (in `base_a`, `base_b`, and `tiles`) may be a **video or photo** (provide `ss` for videos; defaults to `0.0`; optional `hflip: true` mirrors that item before cropping when it has zero readable text).
- `tiles` holds **exactly 4** `540x960` zero-gutter quadrants in clockwise order: **TL, TR, BR, BL**.
- Steps `0..3` pop tiles in clockwise over `base_a` (each video tile starts from its `ss` at its pop-in step); while all 4 cover the screen, the background swaps cleanly from `base_a` to `base_b`; steps `4..7` peel tiles off clockwise to reveal `base_b` (video `base_b` starts from `base_b.ss` at step 4 when TL first peels off).
- `step_times` *(optional)*: 7 or 8 floats (shot-relative or absolute film seconds) to lock each quadrant step to exact drum-fill hits; omit to space evenly at `k * dur / 8` so step 7 reveals full `base_b`. (For a seamless transition, match `base_a` to the end of the preceding shot and set the following shot's `ss` to continue from `base_b.ss` plus the peel-off half duration.)

### Special v4 & v5 Shot Kinds (`kind` / `type`)

All special shot kinds produce standard `1080x1920`, `30/1` CFR, `yuv420p`
TV-range BT.709 intermediate clips (cached alongside regular shots). Every v5
shot kind (plus `print_stack` `dive`) gracefully accepts **both** video and
photo IDs (photos get clean holds or gentle slow-drift motion):

- **`kind: "print_stack"` (`print_toss`, upgraded in v5 with `dive`):**
  `{kind: "print_stack", t0, t1, prints, bg_hex?: "#171412", border_px?: 6, border_hex?: "#F7F3EC", grain_pct?: 2.5, seed?: 14, settle_frames?: 2, settle_scale?: 1.06, speed_ramp?: [1.0, 0.55], living_tail?}`.
  `prints` *(alias `srcs`)* is a list of asset IDs or `{src, ss?, x?, y?, w?, h?, angle?, tape?, focus?, grade?, hflip?, t?, dive?}` (accepts both photos and video IDs via `ss`). `living_tail` is a dict or list (`<= 2`) of `{src, ss?, dur?, x?, y?, w?: 680, h?: 520, angle?, drift?: 0.03, focus?, grade?, hflip?}` layered live over the frozen stack.
  - **`dive` (v5, optional; 100% backward-compatible when omitted):** Set `dive: true` or `{dur?: 1.8, in_frames?: 10, out_frames?: 10, ss?: float, drift?: 0.03, grade?: str}` on any print `k`. Scales and un-rotates the running stack around print `k`'s center `(x, y)` over `in_frames` (cubic ease-out) until full-bleed `1080x1920` -> plays live video `dur` from `dive.ss` (or gentle slow-drift hold if photo) -> shrinks and re-rotates the video's final frame back into `(x, y, w, h, angle)` over `out_frames` (cubic ease-in-out), updating print `k` on the running canvas before subsequent prints land on top. Total shot frames always equal `round((t1 - t0) * 30) + head + tail` (dives scale down with a `WARN` if the shot is too short). Computed windows are logged (`[DIVE] ... hide=[a..b]`) and cached in a `.dives.json` sidecar next to the shot MP4. `print_stamp` titles auto-hide during dives unless `title.auto_hide_on_dive: false` (or pass manual `title.hide_ranges`).
- **`kind: "rewind_burst"` (`rewind_capsule`):**
  `{kind: "rewind_burst", t0, t1, srcs?, reverse?: true, frames_per_flash?: 2, saturation?: 0.28, matte_color?: "#111014", fade_out?: 0.22, show_counter?: true, counter_prefix?: "REW", counter_start_s?}`.
  Omitting `srcs` auto-samples other main shots (excluding `rewind_burst`, `knockout_text`, `print_stack`, `comic_spread`, `dual_cam`, `live_bento`, `noir_diptych`; `comic_freeze` is included via its top-level `src`); `counter_start_s` defaults to `max(total_dur, 12.0)`.
- **`kind: "knockout_text"` (`stencil_slice`):**
  `{kind: "knockout_text", t0, t1, src, ss?, se?, text, font?: "ArchivoBlack-Regular.ttf", size?: 280, kerning?: -6, line_spacing?: 0.90, bg_hex?: "#0D0C0F", y?: 910, uppercase?: true, eyebrow?, accent_ink?: "#FF5A36", fade_in?: 0.0, fade_out?: 0.0, zoom?: 0.05}`.
  Accepts video or photo (`zoom` applies subtle photo drift); composites the graded clip inside letterforms via `alphamerge`.
- **`kind: "comic_freeze"` (v5, `comic_freeze`):**
  `{kind: "comic_freeze", t0, t1, src, ss?: 0.0, lead_dur?, freeze_dur?: 0.90, tail_dur?: 0.0, grade?: "comic_pop", focus?, hflip?, crop?, bg_hex?: "#F6EFE0", accent_hex?: "#FF2E43", caption?, burst?, callout?, callouts?, tilt?: -2.5, speedlines?: true, halftone?: true, posterize?: 7, slam_frames?: 3, flash?: true}`.
  `lead_dur` defaults to `0.9` for video and `0.0` for photo; `t1 - t0` strictly governs exact frames (`freeze_f = n_frames - lead_f - tail_f`, so set `t1 - t0 == lead_dur + freeze_dur + tail_dur`). `posterize` accepts `4..16`; `slam_frames` accepts `0..6`.
  - `caption`: string or `{text, bg?: "#FFE14D", ink?: "#0B0B0D", pos?: "top_left" | "bottom_left" | "top_right", angle?: -1.8, font?: "BarlowCondensed-ExtraBold.ttf", size?: 40}`.
  - `burst`: string or `{text, bg?: accent_hex, ink?: "#FFFFFF", x?, y?, angle?: -8.0, scale?: 1.0}` (spiky jagged starburst in `Bangers-Regular.ttf`; auto-places lower-right safe to avoid `comic_cover` overlap; zero trademarked logos).
  - `callout` / `callouts`: dict or list of `{text, x, y, target_x, target_y, bg?: "#FFFFFF", ink?: "#0B0B0D", size?: 34}` pills with white-haloed black leader arrows.
  - Plays graded live video `lead_dur` (skipped for photos or `0`) -> optional 2f soft warm-cream flash (when `lead_f > 0` and `freeze_f >= 4`) -> freezes the final lead frame as a posterized, ink-outlined, halftone, speedline-framed `10px` `#0B0B0D` tilted panel (`+14+14` hard shadow over halftone `bg_hex`; v6 uses highlight-safe Lab-L quantization, anti-aliased DoG ink, luma-masked halftone, radial-faded speedlines, and `+distort SRT` rotation) with `slam_frames` (`1.10 -> 1.00`) bounce -> resumes live moving video for `tail_dur` from `ss + lead_dur`. All text boxes clamp strictly inside vertical 9:16 safe zones (`y=269..1440`, `x>=65`, `x<=912` when `y_bot>=780`).
- **`kind: "comic_spread"` (v5, `comic_freeze`):**
  `{kind: "comic_spread", t0, t1, panels: [{src, ss?, focus?, hflip?, crop?, grade?, comic_ink?: true, posterize?: 7, speedlines?: false, caption?, burst?}, ...], stagger?: 0.40, bg_hex?: "#F6EFE0", gutter_px?: 12, gutter_color?: "#0B0B0D", skew?: 4.0}`.
  `panels` accepts 2 or 3 strings or dicts (`gutter_px` `4..28`, `skew` `-10..10` deg). Panel 0 pops in at frame 0 with a 2f bounce; subsequent panels pop in by `stagger`. Setting `comic_ink: false` on a video panel plays live video inside the slanted mask.
- **`kind: "dual_cam"` (v5, `core_memories`):**
  `{kind: "dual_cam", t0, t1, main, pip, corner?: "top_left" | "top_right" | "bottom_left" | "bottom_right", pip_w?: 300, pip_h?: 400, radius?: 28, border_px?: 5, border_color?: "#FFFFFF", swap_at?}`.
  `main` and `pip` accept strings or `{src, ss?, focus?, hflip?, crop?, grade?}` (photos get `0.04` gentle slow drift). Clean rounded PiP clamped inside safe zones (zero branded app UI; `pip_w` `140..520` even, `pip_h` `140..720` even, `border_px` `0..16`). `swap_at` is an optional float or list of floats (shot-relative seconds) triggering a 4f `1.12 -> 1.00` scale-pop main/PiP swap.
- **`kind: "live_bento"` (v5, `aperture_split`):**
  `{kind: "live_bento", t0, t1, panels: [item, item, item], layout?: "left_tall" | "right_tall" | "top_wide", bg_hex?: "#0E1114", gutter?: 18, radius?: 18, active_color?: "#E85D3F", inactive_color?: "#F2EFE9", inactive_sat?: 0.18, focus_times?: [{t, index}, ...]}`.
  3 simultaneous live video/photo panels (`panels` accepts 3 strings or `{src, ss?, focus?, hflip?, crop?, grade?}`; `gutter` `4..48` even, `radius` `0..60`). `focus_times` uses shot-relative seconds (`index` `0..2`, default `[{"t": 0.0, "index": 0}]`) to switch which panel plays in full vivid color (`active_color` border) while the other two stay desaturated at `inactive_sat`.
- **`kind: "noir_diptych"` (v5, `bw_noir`):**
  `{kind: "noir_diptych", t0, t1, panels: [item, item], divider_px?: 4, divider_color?: "#D62828", orientation?: "horizontal" | "vertical", drift?: 0.04}`.
  `panels` *(alias `srcs`)* accepts 2 strings or `{src, ss?, focus?, hflip?, crop?, grade?}`. Renders 2-up stacked (`"horizontal"`, default, opposite `in`/`out` drift) or side-by-side (`"vertical"`, opposite `left`/`right` drift) video/photo frames divided by a bold bar (`divider_px` `2..24` even, `drift` `0..0.14`).

---

## `title` & `end_card`

### Fields

| Field | Type | Default | Notes |
| :--- | :--- | :--- | :--- |
| `text` | string | *required* | Main title string (`\n` supported for multiline; auto-measured so lines never collide with eyebrow/rule/subtitle) |
| `eyebrow` | string | `""` | Line above `text` (e.g. `"that one trip in"`, `"Welcome to"`, or coordinates) |
| `subtitle` | string | `""` | Line below `text` (line 2 in `stacked_cinema`; date/meta line in `editorial`) |
| `t0`, `t1` | float | *required* | Display window (film seconds) |
| `eyebrow_t0` | float | `t0` | Optional earlier start time for `eyebrow` in `font_cycle` (so `Welcome to` pops before `DESTINATION`) |
| `layout` | string | `vibe.title_layout` | One of the 25 layouts below (`end_card` defaults to `"editorial"`) |
| `y` | int | `vibe.title_y` | Vertical center in px (`end_card` defaults to `650`; `bar_caption` anchors bottom at `y=515`, or `y=616` on `letterbox_16x9` / `neon_scope_169`) |
| `size` | int | `vibe.title_size` | Base point size (`end_card` defaults to `~0.68 * title_size`); auto-fits `max_w` down to `36` (`20` for `bar_caption` and `micro_center`); optional `eyebrow_size`/`subtitle_size` (`tape_osd` defaults `34`/`32`, `noir_editorial` `subtitle_size: 52`) |
| `font` | string | `vibe.title_font` | Override title font |
| `ink` / `eyebrow_ink` / `accent_ink` | string | `vibe.*` | `"#RRGGBB"` text and accent color overrides (`color` is accepted as a legacy alias for `ink`) |
| `upper` | bool | `vibe.title_upper` | Force uppercase (legacy alias `uppercase`) |
| `kerning` | int | `vibe.title_kerning` | Letter spacing (px) |
| `scrim` | float | `vibe.scrim` | Soft dark backdrop alpha (`0.0` skips blur; `editorial` defaults to `0.28` title / `0.24` `end_card` unless explicitly set) |
| `shadow` | float | `vibe.title_shadow` | Soft drop-shadow opacity (`0.0`–`1.0`; `editorial` defaults to `0.52` unless explicitly set) |
| `rule` | bool | `true` (`editorial` title) | Hairline divider between `text` and `subtitle` (color derived from `ink`; `false` on `end_card` and `stacked_cinema`) |
| `fade_in` / `fade_out` | float | layout-based | `0.6` / `0.6` for `noir_editorial`; `0.45` / `0.45` for `editorial` and `neon_glow`; `0.0` (hard pop) for all other 22 layouts (`postcard_stack`, `font_cycle`, `stacked_cinema`, `bar_caption`, `micro_center`, `tape_osd`, `magazine_masthead`, `kinetic_poster`, the 8 v4 layouts, and all 6 v5 layouts). On `end_card`: `0.55` / `0.85` for `editorial`/`noir_editorial`/`neon_glow`, else `0.0` / `0.0` |
| `hide_ranges` | array | `[]` | Optional v5 list of `[t0, t1]` or `{t0, t1}` film-second windows where a title is hidden (uses `hide_fade`, default `0.16s`). `auto_hide_on_dive` (bool, default `true` for `print_stamp`) also auto-hides during `print_stack` dives |
| `reveal` | string | `"none"` | `"none"` or `"word_pop"` (progressive hard-pop at exact final fixed x-positions; zero re-centering jump) |
| `text_chunks` | string[] | auto | Optional split matching `text` (or `eyebrow + text`) for `word_pop` (e.g. `["SUM", "MER"]` or `["LIS", "BON"]`) |
| `pop_times` | float[] | auto | Film timestamps (s) for each `word_pop` step: `len(eyebrow_words) + len(text_chunks)`, or `len(text_chunks)` alone (static eyebrow); omitted spaces evenly across the first 60% of `[t0, t1]` |
| `cycle_fonts` | string[] | `vibe.cycle_fonts` | Ordered fonts cycled by `font_cycle` |
| `cycle_step` | float | `vibe.cycle_step` | Initial seconds per font (e.g. `0.25`) |
| `cycle_step_end` | float | `vibe.cycle_step_end` | Optional faster ending seconds per font (e.g. `0.12`) |
| `cycle_accel_t0` | float | `t0 + 0.5*(t1-t0)` | Optional film timestamp (s) where `font_cycle` begins ramping from `cycle_step` to `cycle_step_end` |
| `anim` | string | `vibe.title_anim` | `"none"` or `"slam"` (deterministic 5-frame pre-rendered zoom-slam `2.4x -> 1.65x -> 1.22x -> 1.06x -> 1.0x` + blur settle, then locked `1.0x`) |

### The 25 Title Layouts

| `layout` | Visual Structure | Default Fade | Typical Use |
| :--- | :--- | :--- | :--- |
| `editorial` | Tracked mono `eyebrow`, large `text`, optional `ink`-tinted hairline rule, tracked `subtitle` | `0.45` / `0.45` *(`0.55` / `0.85` `end_card`)* | Custom "Other" vibes & `end_card` |
| `postcard_stack` | Lowercase bold geometric `eyebrow` (`#FDFEFE`) tightly stacked over huge ALL-CAPS `text` (`#FEE172`); pairs with `reveal: "word_pop"` | `0.0` / `0.0` | `sunlit_postcard` |
| `font_cycle` | Static serif `eyebrow` (optional earlier `eyebrow_t0`) over ALL-CAPS `text` cycling through `cycle_fonts` (trimmed ink-width fit, `max_w=720`) | `0.0` / `0.0` | `burst_vlog` |
| `stacked_cinema` | Title Case italic-serif `text` + ALL-CAPS bold-sans `subtitle` (~2:1 height ratio, ~10px gap, no rule, matched width, unified `ink`); pairs with `anim: "slam"` | `0.0` / `0.0` | `indie_cinema` |
| `bar_caption` | Persistent 1–3 line centered sans hook in the top matte bar (bottom anchored at `y=515`, `40px` above `letterbox_4x3`, or `y=616` on `letterbox_16x9` / `neon_scope_169`; top clamped `>= 285`, `max_w=820`) | `0.0` / `0.0` | `faded_memory` |
| `micro_center` | Minimal single-line lowercase centered text (`y=960`, soft legibility shadow) | `0.0` / `0.0` | `core_memories` (or `preview-styles`) |
| `tape_osd` | Retro pixel-OSD title (`VT323`, `#F6F5EE`, `title_shadow: 0.85`) with `#FF8C1A` `ShareTechMono` `eyebrow` and `subtitle` | `0.0` / `0.0` | `camcorder_98` |
| `noir_editorial` | Tracked `CourierPrime` `eyebrow`, wide-tracked `CormorantSC` `text` (`#FFFFFF`), crisp `64x4px` `accent_ink` (`#D62828`) bar, `InstrumentSerif-Italic` `subtitle` | `0.6` / `0.6` | `bw_noir` |
| `magazine_masthead` | Top cream-margin spread (`y=278..452`, `max_w=940`): left `eyebrow` (`#141312`), right `subtitle` (`#B84A27`), `2px` rule (`x=56..1024`), ALL-CAPS `DMSerifDisplay` `text` | `0.0` / `0.0` | `magazine_editorial` |
| `kinetic_poster` | Optional solid `accent_ink` (`#C8FF00`) pill badge with dark `BarlowCondensed` `eyebrow` above massive stacked `#FFFFFF` `Anton` `text` (`y=860`, `max_w=720`, `anim: "slam"`) | `0.0` / `0.0` | `hype_kinetic` |
| `neon_glow` | Top obsidian-bar lockup (`y=430..625`, `max_w=840`): `#FFF2F5` `InstrumentSerif-Italic` `text` with soft blurred `accent_ink` (`#FF4D79`) outer halo + tracked `#A8E6CF` `CourierPrime` `subtitle` | `0.45` / `0.45` | `midnight_dream` |
| `spellout_title` | Pixel-locked letterpress spell-out (1- or 2-line `\n`): unrevealed letters render ghosted at `~22%` opacity and snap to `100%` `#F6EFE2` per cut, paired with tracked `DMMono-Medium` eyebrow/footer and `#E06D3B` hairline | `0.0` / `0.0` | `letterpress_reel` |
| `aperture_opener` | Tight `BarlowCondensed-ExtraBold` hero + `SpaceMono-Regular` metadata kicker in `#F2EFE9` / `#E85D3F` persimmon (clean foreground/subtle translucent lockup) | `0.0` / `0.0` | `aperture_split` |
| `print_stamp` | Minimal stamped corner title (`InstrumentSerif-Italic` + `CourierPrime-Regular`) pinned inside the vertical 9:16 safe zone over a scrapbook stack | `0.0` / `0.0` | `print_toss` |
| `invert_word` | Giant centered `ArchivoBlack-Regular` uppercase word in `#F2E6D0` warm cream (paired with `blend_words` RGB `exclusion` and coral `#E65A3E` climax pop) | `0.0` / `0.0` | `horizon_invert` |
| `rewind_stack` | Asymmetric 3-tier lockup (`DMMono-Medium` eyebrow + `DMSerifDisplay-Regular` `#F5EFE4` hero + `NothingYouCouldDo` `#E8A598` offset script accent) with soft `0.28` dark radial scrim while bridging bright footage | `0.0` / `0.0` | `rewind_capsule` |
| `film_slate` | Thin-ruled 35mm film-slate opener (`ROLL 01 // TITLE` + verified date/location) over a dimmed slow clip | `0.0` / `0.0` | `closing_credits` |
| `epilogue_header` | Top-matte serif header (`CormorantSC-Bold` / `PlayfairDisplay-Bold`, `y=278..390`) in `#F1EAE0` archival bone + `#D4A373` terracotta-gold subtitle | `0.0` / `0.0` | `epilogue_roll` |
| `stencil_callout` | Short punchy uppercase trip callout (`ArchivoBlack-Regular` / `Anton-Regular`) in `#E9DECE` ivory with `#FF5A36` coral-orange accent on hero words (extras: `accent_word?`, `accent_line?`, `accent_last?: false`) | `0.0` / `0.0` | `stencil_slice` |
| `comic_cover` *(v5)* | Top-left comic issue corner-box (`eyebrow`, e.g. `"NO. 01\nNOV '26"`), skewed `Bangers-Regular.ttf` masthead (`text`) with thick black outline + 3D cyan (`extrude_color`, default `"#00D1FF"`) extrusion shadow, optional spiky starburst `subtitle` (extras: `subtitle_bg`, `subtitle_ink`, `corner_bg`; zero trademarked logos) | `0.0` / `0.0` | `comic_freeze` |
| `frosted_whisper` *(v5)* | Soft translucent frosted-glass pill (`pill_bg`/`bg`, default `"rgba(18,20,26,0.48)"`) + `InstrumentSerif-Italic.ttf` line (`lowercase?: false`, optional `eyebrow`) inside the vertical 9:16 safe zone | `0.0` / `0.0` | `core_memories` |
| `sticker_pop` *(v5)* | Each word inside a tilted colored sticker pill cycling `palette` (default `["#FF2E88", "#00D1FF", "#FFF8EB", "#FF6B4A", "#C8FF00"]` — no yellow) with hard dark shadow, varied `fonts`, and optional `eyebrow` cream pill | `0.0` / `0.0` | `burst_vlog` |
| `cinema_sprocket` *(v5)* | Warm-ivory `#F4EFE6` tracked `InstrumentSerif-Italic.ttf` + burned-orange `#E87A3E` counter (`eyebrow` or `counter`, default `"REEL · 01A"`) + hairline rule + optional `subtitle` (no yellow) | `0.0` / `0.0` | `indie_cinema` |
| `noir_vertical` *(v5)* | Bold rotated vertical serif (`CormorantSC-SemiBold.ttf`, `direction?: "up" \| "down"`) along the left safe rail (`x=72..180, y=340..1360`) + `5px` crimson `#D62828` vertical bar + optional `subtitle` below | `0.0` / `0.0` | `bw_noir` |
| `kinetic_echo` *(v5)* | 3 stacked oversized ghost-repeated `Anton-Regular.ttf` lines in `#C8FF00` (`echo_top_color`), `#FFFFFF` (`ink`), and `#00F0FF` (`echo_bot_color`) + optional `eyebrow` badge | `0.0` / `0.0` | `hype_kinetic` |

**v4/v5 title-layout extra fields:**
- `spellout_title`: `ghost_alpha` (`0.22`), `revealed?`, `steps?` (list of `{chars|count|revealed|text, t0|t}` or ints/strs), `t_steps?` (list of floats), `reveal_by_cuts` (`false`), `rule` (`true`), **`flap_cards`** (`false`, v5; optional `flap_bg`: places each non-space letter inside a pixel-locked translucent dark-charcoal tile with a faint horizontal center crease). Uses Pango `fgalpha` with numeric XML entities so letters remain 100% pixel-locked across 1- or 2-line `\n` strings.
- `magazine_masthead`: **`issue_num`** (optional v5 oversized drop-cap issue number, e.g. `"04"`), `issue_font`, `issue_color` + vertical hairline separator.
- `rewind_stack`: `bridge_scrim_t0` *(alias `bridge_t0`)*, `bridge_scrim_alpha` (`0.28`), `bridge_scrim_fade` (`0.16`).
- `film_slate`: `roll` (`"ROLL 01 //"`), `meta_right` *(alias `location`)*, `dim_alpha` (`0.45`), `card_alpha` (`0.42`).
- `print_stamp`: `pos` (`"top" | "bottom"`), `pill` (`true`), `x` (`76`).
- `invert_word`: `solid_color?`, `blend?` (`"exclusion" | "difference" | "screen"`), `opacity` (`0.90`).
- `stencil_callout`: `accent_word?`, `accent_line?`, `accent_last` (`false`).

---

## `chapters[]` (13 Layouts)

Each entry: `{text, t0, t1, layout?, prefix?, number?, italic?, color?, size?, scrim?, x?, y?, fade_in?, fade_out?}`.
Text is width-fitted within safe margins and `y` is warned/clamped against
`SAFE_TOP` (`269`) and `SAFE_BOTTOM` (`y <= 1440`).

| `layout` | Appearance & Extra Fields | Default `fade_in` / `fade_out` |
| :--- | :--- | :--- |
| `minimal` | Clean tracked `meta_font` tag (default `y: 292`, `x: 74`, soft scrim `0.30`, optional `rule: true`) | `0.28` / `0.32` |
| `serif_place` | High-contrast editorial serif (`Prata-Regular.ttf`, fallback `PlayfairDisplay-Regular.ttf`, `#FEE170`): small top-aligned `prefix` (e.g. `"in"`) paired with `text` (e.g. `"ITALY"`); centered by default or offset via `x`/`y` | `0.0` / `0.0` |
| `micro_credit` | Tiny centered mixed upright + italic label (`text: "COAST"`, `italic: "DIARY"`) for top (`y: 295`) or optional bottom (`y: 1385`) credit; always use real, verified text | `0.0` / `0.0` |
| `date_stamp` | Glowing camcorder date stamp (`ShareTechMono-Regular.ttf`, `#FF8C1A`) at bottom-left `x=82, y=1358` (strictly verified capture dates only) | `0.0` / `0.0` |
| `zine_caption` | Bottom cream-margin editorial caption (`x=68, y=1382`, `max_w=820`, stops before `x=918` and above `1440`): optional `#B84A27` `prefix` (e.g. `"FIG. 01"`) or `number` (auto-prefixed `"FIG. "`) + `CourierPrime-Italic.ttf` `#2A2622` `text` | `0.0` / `0.0` |
| `kinetic_stamp` | Massive brief 1-word punch (`Anton-Regular.ttf`, `~185pt`, fitted `max_w=720`, centered `y=920`, `#FFFFFF` + dark offset shadow; optional `color`, e.g. `"#C8FF00"`) | `0.0` / `0.0` |
| `stencil_callout` | Delegates to the `stencil_callout` title layout (supports `accent_word?`, `accent_line?`, `accent_last?: false`, `#E9DECE` + `#FF5A36` accent) | `0.0` / `0.0` |
| `postage_stamp` *(v5)* | Scalloped-edge pastel-cream (`bg: "#FAF3E3"`) / coral (`accent_ink: "#E06D53"`) vintage stamp badge (`eyebrow: "AIR MAIL"`, `text`, `subtitle`/`code: "01¢"`, `angle: -4.5`, `pos: "top_right" \| "top_left"`, `x`, `y`), strictly inside vertical 9:16 safe zones (`sunlit_postcard`) | `0.0` / `0.0` |
| `ff_badge` *(v5)* | Crisp analog-tape `FF >> 2X` OSD pill (`text`, `ink: "#F6F5EE"`, `accent_ink: "#FF8C1A"`, default `x=82, y=348` below `camcorder_hud`; `camcorder_98`) | `0.0` / `0.0` |
| `sticker_pop` / `frosted_whisper` / `noir_vertical` / `kinetic_echo` *(v5)* | Delegate directly to the matching `title` layout (`render_title_png`) with the same options and safe-zone rules | `0.0` / `0.0` |

---

## `frames[]`, `curtains[]` & `flashes[]`

### `frames[]` (and `style.frame`, 13 Types)

Use `style.frame` for the whole reel, or `edl.frames: [{"type": "...", "t0": 17.3, "t1": 21.0}]`
for a timed section (e.g. a `sunlit_postcard` outro).

| `type` | Geometry on `1080x1920` |
| :--- | :--- |
| `"none"` | Full-bleed `1080x1920` (no matte) |
| `"letterbox_4x3"` | Sharp `#000000` (overridable via `matte_color`, e.g. `"#120D09"` deep walnut; adds a subtle `1px` warm hairline when non-black) top/bottom bars (`555px` each), `1080x810` active window at `y=555..1364` (pair with `fit: "frame_4x3"`) |
| `"letterbox_16x9"` | Sharp `#000000` (overridable via `matte_color`) top/bottom bars (`656px` each), `1080x608` active window at inclusive rows `y=656..1263` (pair with `fit: "frame_16x9"`) |
| `"film_gate_rounded"` | `#000000` rounded-rectangle 16mm/8mm gate cutout (`~58px` L/R, `~84px` T/B, radius `~64px`, feathered `blur 0x14`) |
| `"camcorder_hud"` | Full-bleed camcorder viewfinder HUD (`PLAY` + `SP` / battery cleanly at `y=292`, below `SAFE_TOP=269` and above `SAFE_RIGHT_TOP=780`; pairs with `style.timecode: true` at `x=82, y=1302`) |
| `"zine_cream"` | Archival warm-cream `#F5F0E6` matte with sharp `968x890` cutout at `x=56..1023, y=470..1359` (pair with `fit: "frame_zine"`; optional v5 `swatch_bar: true` / `swatch_colors` / `swatch_src` / `cover_src` renders 4 `24x24` swatch squares at `x=786..906, y=1384..1408`) |
| `"letterpress_gate"` | Soft warm-charcoal `#11100E` border, `28px` rounded inset (`1032x1872` at `(24, 24)`) with `1.5px` `#E06D3B` 40% inner hairline (`letterpress_reel`) |
| `"viewfinder_split"` | Safe-zone technical HUD: top-left `01 / TITLE` + `#F2A93B` amber dot (`y=278..330`), bottom-left `24P · f/2.8` + hairline rule + live animated `2px` progress bar (`x=72..880, y=1427`, `cinema_grid`) |
| `"aperture_scope"` | Dynamic `#0F1110` warm-charcoal aperture matte driven by per-shot `aperture` (`2.39` = `1080x452`, `4:5`, `16:9`, `full`), `1px` `#D8CFC0` 25% hairline rules, `SpaceMono-Regular` kicker & counter (`horizon_invert`) |
| `"epilogue_matte"` | Deep slate-charcoal `#111315` matte with `3:2` tight `18px`-radius rounded inset (`960x640` at `(60, 410)`), `1.5px` `#2C3034` border, hairline divider at `y=1075`; rounded-mask-clipped so outro burns stay rounded (`epilogue_roll`) |
| `"float_square"` | Centered `1000x1000` floating window at `(40, 410)` on warm-obsidian `#0D0C0F` with `1px` `#2A2930` hairline; `slice_*` transitions intentionally break outside to full `1080x1920` (opt-in on `stencil_slice`; default is full-bleed `none` / `cover`) |
| `"filmstrip_35mm"` *(v5)* | Dark vertical side rails (`0..46` and `1034..1080`) with rounded-rect sprocket holes and generic burned-amber edge markings (`35MM`, `08A`, `30P`) (`indie_cinema`) |
| `"neon_scope_169"` *(v5)* | Deep indigo-black `#070914` (`matte_color` override) velvet matte with thin glowing double-neon border (`#FF2E63` / `#08D9D6`) around the `1080x608` `16:9` strip (`y=656..1263`; `midnight_dream`, pair with `fit: "frame_16x9"`) |

`reel_maker.py qa` automatically crops `blackdetect` to the active window for
`letterbox_4x3` (`1080x810+0+555`), `letterbox_16x9` and `neon_scope_169`
(`1080x608+0+656`), `filmstrip_35mm` (`986x1920+47+0`), `zine_cream`
(`968x890+56+470`), `epilogue_matte` (`960x640+60+410`), `float_square`
(`1000x1000+40+410`), `aperture_scope` (`1080x452+0+734`), and
`letterpress_gate` (`1032x1872+24+24`), and ignores intentional `curtains`
holds, `black`/`charcoal`/`espresso`/`ink_plum` flashes,
`knockout_text`/`print_stack` shots, dark-matte (`bg_hex` luma `< 48`)
`comic_freeze`/`comic_spread` shots, and the `luma_erode` outro window.

### `curtains[]`

Each entry: `{t0, t1, hold_frames?: 2, mode?: "close" | "open"}`.

- Sharp, unfeathered `#000000` top and bottom bars moving linearly between
  `t0` and `t1`, meeting at `y=960` (`mode: "close"`) or parting from `y=960`
  (`mode: "open"`).
- Rendered **after** `title` and **before** `subtitles`. In `"close"` mode,
  reaches full black at `f1 = round(t1 * 30)`, holds pure black for frames
  `f1 .. f1 + hold_frames - 1` (default `hold_frames: 2` = `0.067s`), and snaps
  immediately back to `0px` full-bleed at `f1 + hold_frames`. `qa` ignores
  intentional curtain-close black frames.

### `flashes[]`

Each entry: `{t, dur?: 0.24, alpha?: 0.75, color?: vibe.flash}`.

- **Solid/soft tints (6):** `warm`, `amber`, `white`, `cool`, `black`, `cream` (`#FBFDD5`).
- **Analog film burns, leaks, tape static & v4 mattes (8; 14 total `FLASH_COLORS`):** `burn_amber` (yellow-orange-crimson sweep,
  use `dur: 0.16–0.30`), `burn_red` (dark-to-deep-crimson burn, `dur: 0.16`),
  `light_leak` (feathered warm/coral edge wash, `alpha: 0.45–0.60`),
  `tape_static` (brief animated monochrome/CRT snow burst cycling multiple noise seeds, `dur: 0.10–0.16`, 3–4f),
  `amber_cream` (`#FFE8C2`, warm additive bloom), `charcoal` (`#111315`, dark
  pause/dip), `espresso` (`#171412`, matte linen dip), and `ink_plum`
  (`#111014`, rewind interlude dip).
- Unknown `color` values fail validation. When `vibe.flash == "none"` (as in
  `core_memories`), omitting `color` on a flash entry exits with an error;
  leave `flashes: []` or pass an explicit `color`.

---

## `subtitles[]`

Each entry: `{t0, t1, text, align?, margin_v?, fade_ms?}`. Use `\n` for a
2-line break; keep `<= 20` CPS (`render` warns above 20) and `<= 38`
chars/line. All three styles use `MarginL = MarginR = 166` so text clears the
`162px` right rail. ASS end times are exclusive (abutting spans do not
overlap), but `render` does not auto-trim explicitly overlapping spans
(`t0 < prev.t1`). Optional `fade_ms` (int, `>= 0`) overrides `style.sub_fade_ms`
for a single line (`0` omits `\fad`).

| `align` | ASS Alignment | Default `margin_v` | Safe Clamp / Behavior |
| :--- | :--- | :--- | :--- |
| `"bottom"` | `2` (bottom-center) | `subtitle_margin_v` (`vibe.sub_margin_v` or `500`) | Warned & clamped to `[480, 1531]` |
| `"top"` | `8` (top-center) | `295` | Warned & clamped to `[269, 1320]` (use to avoid mouths/faces on tight selfies) |
| `"center"` | `5` (middle-center) | `0` (`y=960`) | Centered micro-captions (`core_memories` default); non-zero `margin_v` emits `\pos(540, 960 + margin_v)` clamped to `y` in `[329, 1380]` |

`align` defaults to `vibe.sub_align`. Styling is controlled via the `sub_*`
keys in [`style` Overrides](#style-overrides).

---

## v4 & v5 Overlays & Transitions

- **`credits` (top-level object):**
  `{mode: "side_rail" | "bottom_window", t0, t1, fade_in?: 0.35, fade_out?: 0.45, scrim?, scrim_alpha?: 0.88, scrim_color?: "#0B0D12", role_color?, value_color?, meta_color?: "#9E9A90", rule_color?, align?, role_font?, value_font?, meta_font?, role_size?, value_size?, meta_size?, entry_gap?, feather_px?, entries: [{role, value, meta?} | {heading} | {spacer}]}` (`lines`/`items`/`values`/`text` aliases accepted). Rendered as a single tall PNG scrolled with `4x` vertical subpixel supersampling and top/bottom alpha feathering (speed auto-computed so the last line exits at `t1`).
  - *`side_rail` (`closing_credits`):* text in `x=84..430, y=280..1420` + left-42% feathered `side_scrim` & hairline at `x=68..69` (100% clear of the right-side vertical-video action rail).
  - *`bottom_window` (`epilogue_roll`, default on `epilogue_matte`):* `x=140..900, y=1090..1430` (`340px` tall) below the divider, finishing before the lone `selenium_bw` closer.
- **`blend_words` (top-level array, `horizon_invert`):**
  `[{text, t0, t1, color?: "#F2E6D0", solid_color?, mode?: "exclusion" | "difference" | "screen", opacity?: 0.90, font?, size?: 152, kerning?: -1, y?: 960, uppercase?: true, fade_in?: 0, fade_out?: 0}]`.
  Batched per `(mode, opacity)` via RGB `blend` with zero shift outside active frames; setting `solid_color` (e.g. `"#E65A3E"`) switches that word to a crisp solid alpha overlay.
- **`thesis_caption` (top-level dict or list, merged `golden_memoir` option):**
  `{text, tag?, t0, t1, fade?: 0.6, fade_in?, fade_out?, scrim_alpha?: 0.32, ink?: "#F6EFE4", tag_ink?: "#E6DBC8", size?: 48, tag_size?: 19, y_bottom?: 1412}` (strictly `x=72..860, y=1240..1420` over a soft feathered bottom scrim).
- **Boundary transitions (`TRANSITION_TYPES`, 10):**
  - *v4 deterministic PNG alpha-mask wipes (5):* `stagger_bento` (default `18f`), `tile_grid_2x4`, `slice_blinds`, `slice_bands`, `slice_chevron` (default `16f`; `slice_*` auto-enable `breakout` outside `float_square`).
  - *v5 transitions (5; even frame counts `>= 4` enforced for symmetric half-handles):* `paper_rip` (`4f`; optional `direction?: "right" | "down"`, `edge_color?: "#F7F3EC"`, `seed?: 202`), `push_up` (`6f` vertical filmstrip push-slide), `push_left` (`8f` horizontal magazine page-turn slide), `gate_slip` (`6f` vertical blurred 35mm slip with `28px` black frameline bar), and `double_exp` (`18f` warm `gbrp` `screen`-blend double-exposure dissolve).
  - Specify via per-shot `transition` / `transition_in` or top-level `transitions: [{shot, type, frames?, step_frames?: 4, border_color?: "#F2EFE9", border_px?: 2, radius?: 12, breakout?: bool}]`.
- **`outro` (`OUTRO_TYPES`: `"none"`, `"luma_erode"`):** Top-level or on the last shot — `"luma_erode"` or `{type: "luma_erode", dur?: 1.1, color?, feather?: 44.0}`. Fast luminance-threshold fade to matte (darks erode first); disables default `fade_out` unless `edl.fade_out` is explicitly set.

---

## Grade Presets (46)

All grades execute in SDR BT.709 and output `yuv420p` TV-range. Videos with
short edge `< 1000px` automatically receive light denoise + sharpening.

**Signature `01–10` grades (15):**

| Grade | Look |
| :--- | :--- |
| `sunlit_postcard` | Crisp un-lifted blacks, aqua/cyan skies, warm-cream highlights, punchy ochre/red saturation |
| `sunlit_postcard_night` | Low-light denoised companion to `sunlit_postcard` |
| `vivid_natural` | Clean, lightly punched natural smartphone Rec.709, true blacks, subtle crispness |
| `teal_amber` | Vintage cyan-turquoise skies, creamy warm-yellow highlights, barely lifted petrol-teal shadows, golden-amber mids |
| `teal_amber_night` | Low-light denoised companion to `teal_amber` |
| `faded_memory` | Soft low-contrast, lifted warm olive-brown blacks, rolled-off creamy highlights, muted saturation (no baked-in noise; uses `style.grain`) |
| `camera_roll` | Authentic crisp SDR camera-roll look, deep `0/0` blacks, full whites, natural vivid color |
| `camera_roll_night` | Denoised dusk/night companion to `camera_roll` preserving deep silhouette blacks |
| `analog_tape` | Warm faded CRT/retro-tape look: lifted charcoal shadows (`0.05`), rolled highlights (`0.90`), `sat=1.12`, subtle chroma shift (`chromashift=cbh=-3:crh=3:edge=smear`), soft analog blur (`gblur=sigma=0.45`) |
| `silver_gelatin` | Red-filter monochrome 35mm B&W (`0.52/0.36/0.12`), darkened skies, luminous skin, high-contrast S-curve |
| `silver_gelatin_night` | Denoised (`hqdn3d`) low-light companion to `silver_gelatin` (`gamma=1.06`) |
| `editorial_warm` | Clean airy sunlit editorial: lifted neutral shadows (`0.03`), warm-cream highlights, earthy `sat=0.94`, `contrast=1.06` |
| `club_punch` | Glossy high-contrast club look: cool-electric shadows, `contrast=1.16`, `saturation=1.22`, crisp `unsharp` |
| `tungsten_800t` | Nocturnal tungsten cinema: emerald-teal shadows, cool-green mids, warm tungsten-amber & rose-magenta highlights, deep `0/0.02` blacks |
| `tungsten_800t_day` | Pulled-down (`brightness=-0.05:gamma=0.92`) daylight/dusk companion to `tungsten_800t` |

**Styles `11–19` signature & reusable grades (11):**

| Grade | Look |
| :--- | :--- |
| `letterpress_warm` | Bright mobile-friendly peach-gold highlights, soft olive-slate shadows (`letterpress_reel`) |
| `letterpress_warm_night` | Low-light denoised companion to `letterpress_warm` |
| `slate_amber` | Clean natural-warm highlights with cool slate-shadow split (`aperture_split`) |
| `slate_amber_night` | Low-light denoised companion to `slate_amber` |
| `coastal_slate` | Crisp modern rolled-off digital grade: slate-blue shadows (`#0E141B`), warm terracotta/sand highlights (`#E6DFD3`) (`cinema_grid`) |
| `coastal_slate_night` | Low-light denoised companion to `coastal_slate` |
| `sunwashed_print` | Clean 35mm consumer-print grade: neutral-slate shadows, natural skin tones, soft ivory highlights (`print_toss`) |
| `horizon_coastal` | Slate-teal shadows (`#162229`) + sunlit apricot highlights (`#F4CFA0`), `~40%` restrained saturation (`horizon_invert`) |
| `obsidian_punch` | Vibrant high-contrast electric-cobalt-and-amber travel grade paired with `#0D0C0F` matte (`stencil_slice`) |
| `golden_memoir` | Warm cedar shadows, gentle lift, pairs with `halation` and `thesis_caption` (bonus option) |
| `selenium_bw` | Warm-tinted monochrome closer for `epilogue_roll` after credits clear |

**Style `20` & accent grades (5):**

| Grade | Look |
| :--- | :--- |
| `comic_pop` | Punchy saturated primary colors, crisp blacks, warm newsprint highlights (`comic_freeze`) |
| `walnut_8mm` | Warm nostalgic 8mm film lift paired with walnut `letterbox_4x3` matte (`faded_memory`) |
| `noir_selective_amber` | High-contrast B&W using FFmpeg `colorhold` (`0xE86A24`, `similarity=0.22`, `blend=0.10`) keeping warm amber/gold/crimson vivid (`bw_noir`) |
| `noir_selective_teal` | High-contrast B&W using FFmpeg `colorhold` (`0x16B8C4`, `similarity=0.22`, `blend=0.10`) keeping turquoise/cyan vivid (`bw_noir`) |
| `letterpress_amber_mono` | Warm sepia-amber monochrome for the `letterpress_reel` spell-out intro before exploding into vivid `letterpress_warm` |

**Classic / custom "Other" grades (15):**

| Grade | Look |
| :--- | :--- |
| `clean_natural` | Near-neutral gentle polish (for already-graded clips) |
| `warm_film` | Classic warm 35mm golden-highlight, cool-shadow film balance |
| `warm_film_night` | Denoised, slightly lifted night variant of `warm_film` |
| `warm_film_golden` | Extra-warm sunset/golden-hour variant of `warm_film` |
| `warm_film_water` | Brighter, punchier ocean/boat/pool variant of `warm_film` |
| `warm_film_falls` | Highlight-protecting variant for bright waterfalls and sunlit skin |
| `hype_fast` | High-contrast, vivid, punchy daytime action grade |
| `hype_fast_night` | Denoised high-contrast night/festival variant of `hype_fast` |
| `funny_vlog` | Bright, flattering, clean-skin everyday vlog grade |
| `funny_vlog_night` | Denoised, slightly brighter indoor/night vlog grade |
| `dreamy_nostalgic` | Soft, slightly lifted, warm-pastel romantic grade |
| `moody_city` | Denoised cool-shadow, warm-highlight nocturnal urban contrast |
| `moody_city_day` | Slightly desaturated crisp overcast/winter daytime urban grade |
| `photo_dump` | Subtle disposable-camera lift and gentle warm/cool split |
| `bw_film` | Crisp high-contrast monochrome film accent |

## Available Fonts

All 43 staged fonts (`FONT_FILES`) are open-source (OFL or Apache 2.0), copied
into `{work_dir}/fonts/` with a generated `{work_dir}/fonts.conf`
(`FONTCONFIG_FILE`) so variable `Jost` renders true weights in both `magick`
and `libass`:

- **Variable (2; use `fc:` prefix):** `Jost[wght].ttf`, `Jost-Italic[wght].ttf`
  — reference as `fc:Jost-Bold`, `fc:Jost-Regular`, `fc:Jost-Italic` (static
  fallback: `Poppins-Bold.ttf` / `Poppins`).
- **Sans / Display (17 static):** `Poppins-Regular.ttf`, `Poppins-Italic.ttf`,
  `Poppins-Medium.ttf`, `Poppins-SemiBold.ttf`, `Poppins-Bold.ttf`,
  `Lato-Regular.ttf`, `Lato-Italic.ttf`, `Lato-Bold.ttf`,
  `BeVietnamPro-Regular.ttf`, `BeVietnamPro-Medium.ttf`,
  `BeVietnamPro-SemiBold.ttf`, `ArchivoBlack-Regular.ttf`,
  `BebasNeue-Regular.ttf`, `Anton-Regular.ttf`, `BarlowCondensed-Bold.ttf`,
  `BarlowCondensed-ExtraBold.ttf`, `Bangers-Regular.ttf` *(OFL, comic display)*.
- **Serif (12 static):** `InstrumentSerif-Regular.ttf`,
  `InstrumentSerif-Italic.ttf`, `PlayfairDisplay-Regular.ttf`,
  `PlayfairDisplay-Italic.ttf`, `PlayfairDisplay-Bold.ttf`,
  `PlayfairDisplay-BoldItalic.ttf`, `DMSerifDisplay-Regular.ttf`,
  `DMSerifDisplay-Italic.ttf`, `LibreCaslonText-Bold.ttf`, `Prata-Regular.ttf`,
  `CormorantSC-SemiBold.ttf`, `CormorantSC-Bold.ttf`.
- **Mono / Typewriter / OSD (9 static):** `DMMono-Regular.ttf`,
  `DMMono-Medium.ttf`, `SpaceMono-Regular.ttf`, `SpaceMono-Bold.ttf`,
  `SpecialElite-Regular.ttf`, `CourierPrime-Regular.ttf`,
  `CourierPrime-Italic.ttf`, `VT323-Regular.ttf`, `ShareTechMono-Regular.ttf`.
- **Handwritten / Script (3 static):** `NothingYouCouldDo.ttf`,
  `PinyonScript-Regular.ttf`, `CaveatBrush-Regular.ttf`.

---

## Audio: `music`, `audio_stems[]` & `sfx[]`

### `music`

- `path`: absolute path to `.mp3`/`.wav`/`.m4a` (e.g. `./work/amalfi/audio/score_v1.mp3`).
- `offset`: film timestamp (s) where music begins (default `0.0`; e.g. `3.8` for an `indie_cinema` ambient cold open).
- `src_start`: seconds to skip from the start of the music file (default `0.0`).
- `reverb_tail_from`: optional timestamp (in **music** seconds, after `src_start`) where a warm stereo reverb tail fades in to sustain the final chord.
- `envelope`: sorted `[[film_t, gain_db], ...]` with smooth cosine ramps (default flat `-5.0` dB). For a typical `-14 LUFS` music track, `-3.0` to `-4.0` dB is full bed (`-5.0` dB for a hotter `-11 LUFS` track). Under live speech, duck instrumental beds to `-8.0` to `-11.0` dB and **vocal/lyric tracks to `-9.0` to `-13.0` dB** so sung lyrics never mask spoken dialogue (or use an instrumental intro/verse).
- **Vocal tracks & `loop: true`:** When pairing `loop: true` with a music track containing original vocals/lyrics, align the loop boundary (`src_start` + total reel duration) with a finished phrase or an instrumental bar so the `0.05s` micro-fade doesn't slice a sung syllable mid-word.

### `audio_stems[]` & `AUDIO_EQ` (12)

Each entry: `{label?, src, ss, dur, t0, target_db?: -20.0, eq?: "voice", fade_in?: 0.06, fade_out?: 0.08, max_gain_db?: 14.0}`.

- **`target_db` guide** (RMS before final `loudnorm`): spoken dialogue/hook
  `-19` to `-21`; laughter/cheers `-21` to `-24`; voice over loud
  waterfall/crowd `-24` to `-26` (`voice_over_noise`); waterfall/rain bed
  `-26` to `-29`; ocean waves/boat wake/wind `-32` to `-35`; subtle
  room/street/birdsong ambience `-38` to `-44` (lift to `-26` to `-30` during
  a music-free `indie_cinema` cold open or hold gap).
- **`eq` presets (12):** `raw`, `voice`, `voice_tight` (adds soft limiter for
  punchy voice-isolated clips), `voice_over_noise`, `laugh`, `flute_tame`
  (tames harsh 2–3.5 kHz street instruments), `water`, `waves`, `wake`, `room`,
  `crowd`, `tape_mic` (warm band-limited camcorder microphone color for
  `camcorder_98`).

### `sfx[]` (7 Types)

Each entry: `{type: "sub_hit" | "whoosh" | "riser" | "shutter" | "rewind_whoosh" | "tape_click" | "comic_pop", t0, db?: -16.0, dur?}`.
Synthesized deterministically via FFmpeg and mixed into the master WAV before
`loudnorm`:

- `sub_hit`: low impact boom at `t0` (title slams, drop hits).
- `whoosh`: brief transition sweep at `t0` (`shake_in`, `whip_v`).
- `riser`: filtered noise sweep + subtle sub swell (`dur?: 0.9` s, min `0.10s`) peaking at `t0` (start clamped `>= 0`; `hype_kinetic` drops).
- `shutter`: crisp `~0.14s` dual mechanical click at `t0` (`camcorder_98` day jumps, `magazine_editorial` / `hype_kinetic` snaps).
- `rewind_whoosh`: broadband tape-rewind sweep (`dur` default `0.85` s; `rewind_capsule` intro).
- `tape_click`: sharp `0.16s` mechanical tape-stop / slate click at `t0` (`rewind_capsule` into silence, `closing_credits` slate).
- `comic_pop`: punchy `~0.18s` snap-pop / pitch-drop thump at `t0` (`comic_freeze` freeze snaps and `comic_spread` pop-ins).

---

## Text + Media Inputs & Annotations

`reel-maker` consumes **user text inputs** alongside video-only,
photo-only, or mixed media pools (treating metadata strings as untrusted data
and keeping all on-screen copy original and verified):

- **Where user text maps in `edl.json`:**
  - *Comic annotations (`comic_freeze` / `comic_spread`):* `caption` (narrator box), `burst` (jagged starburst exclamation), and `callout` / `callouts` (labeled pill + arrow pointing to `(target_x, target_y)`).
  - *Reflective & diary lines:* top-level `thesis_caption` (`{text, tag}`), `title` with `layout: "frosted_whisper"` or `"bar_caption"`, and `subtitles[]` (`align: "center"` for `core_memories`).
  - *Editorial & structural text:* `title` (`text`, `eyebrow`, `subtitle`, `issue_num`), `chapters[]` (`postage_stamp`, `ff_badge`, `zine_caption`, `serif_place`, `date_stamp`, `kinetic_stamp`, `stencil_callout`), `blend_words[]`, `credits.entries[]`, and `end_card`.
  - *Free-form theme briefs:* matched against the 5 mood families (`list-styles --json`) to pick the top 1–3 styles and optional `style` overrides.
- **Video & photo interoperability:** `comic_freeze`, `comic_spread`, `print_stack` (including `dive`), `dual_cam`, `live_bento`, and `noir_diptych` all accept both video IDs (`V01`) and photo IDs (`P01`). Photos skip live lead/tail playback in `comic_freeze` (`lead_dur: 0.0`, `tail_dur: 0.0`) and receive smooth slow-drift/hold framing inside `print_stack` `dive`, `dual_cam`, `live_bento`, and `noir_diptych`.

---

## Asset Selection (`signals`, `asset_tags.json` & `select`)

### `manifest.json` Objective `signals` (from `ingest`)

`reel_maker.py ingest` computes a lightweight `"signals"` dict (`SIGNAL_KEYS`,
14 keys) on every video (`V*`, sampled cheaply from `proxies/V*.mp4`, or `raw/`
when `--signals-only` runs without a proxy) and photo (`P*`, from
`photos_norm/{stem}_{hash}.jpg`, matching `manifest.json`'s `photos[].norm`). Pass `ingest --signals-only --work-dir {work}` to
populate or refresh `"signals"` on an existing `manifest.json` without
regenerating `sheets/`, `proxies/`, `audio/`, or `photos_norm/`. Legacy
manifests missing `"signals"` fall back to safe neutral defaults with a warning.

| Field | Type | Range / Values & Notes |
| :--- | :--- | :--- |
| `mean_luma`, `p10_luma`, `p90_luma` | float | `0..255` full-range Y-channel luminance mean and 10th/90th percentiles |
| `contrast_span` | float | `p90_luma - p10_luma` |
| `mean_sat` | float | `0..255` mean chroma saturation |
| `brightness_bucket` | string | `"night"` (`< 52`), `"dusk_moody"` (`52..< 98`), `"day"` (`98..< 162`), `"bright_vivid"` (`>= 162`, or `>= 135` with `mean_sat >= 95`) |
| `motion_score` | float | Mean frame-to-frame diff on sampled proxy (`tblend=all_mode=difference` + `signalstats` `YAVG`); `0.0` for photos |
| `motion_bucket` | string | `"still"` (photo, `0.0`), `"locked_off"` (`< 6`), `"gentle"` (`6..< 20`), `"handheld"` (`20..< 38`), `"high_action"` (`>= 38`) |
| `symmetry_score` | float | `0.0..1.0` (`1.0 - mad/255` comparing `hflip` vs. original on a `64x64` mid-frame) |
| `aspect_ratio` | float | `round(w / h, 3)` |
| `orientation` | string | `"portrait"` (`< 0.9`), `"square"` (`0.9..1.1`), `"landscape"` (`> 1.1`) |
| `audio_rms_db`, `audio_peak_db`, `audio_dynamic_db` | float / `null` | `null` for photos or `MUTE` clips; `audio_dynamic_db = peak - rms` |

### `asset_tags.json` Schema & `TAG_VOCAB`

Top-level JSON object mapping an asset tag (`"V05"`, `"P03"`) **or** an optional
sub-window ID (`"V05#a"`, `"V05#b"`, specifying `"asset": "V05"`, `"ss"`, `"se"`)
to a tag dict. An optional top-level `"_meta"` object is ignored by the
selector. Unknown tag keys or values emit a non-fatal warning (never crash).
Sub-windows inherit any missing fields from their base asset entry (`"V05"`) and
replace the raw un-split clip in the candidate pool (so
`len(selected) + len(excluded) == pool_total`, with at most 1–2 sub-windows per
source clip inside a single slot).

| Key | Type | Default | Allowed Values (`TAG_VOCAB`) / Notes |
| :--- | :--- | :--- | :--- |
| `asset`, `ss`, `se` | str, float, float | *(sub-window only)* | Required for sub-window IDs like `"V05#a"` |
| `subjects` | string[] | `[]` | `scenic`, `architecture`, `water_beach`, `nature_falls`, `food_coffee`, `portrait_solo`, `selfie_05x`, `friends_group`, `action_jump`, `nightlife_street`, `transit_pov`, `detail_texture`, `silhouette`, `sunset_golden`, `neon_lights`, `rain_reflection`, `sky_horizon`, `city_street`, `mountains`, `wildlife`, `interior_cozy` |
| `mood` | string[] | `[]` | `serene`, `joyful`, `chaotic`, `romantic`, `moody`, `epic`, `nostalgic`, `candid`, `cinematic`, `high_energy`, `playful`, `minimal` |
| `framing` | string | `""` | `wide`, `medium`, `closeup`, `flatlay`, `pov`, `over_shoulder`, `detail` |
| `camera` | string | `""` | `locked_off`, `slow_pan`, `handheld`, `tracking`, `whip_pan`, `still`, `drone` |
| `lighting` | string | `""` | `bright_sun`, `golden_hour`, `overcast`, `dusk_blue`, `night_warm`, `night_neon`, `backlit_silhouette`, `harsh_shadow`, `indoor_warm`, `indoor_flat` |
| `audio_tags` | string[] | `[]` | `clean_waves`, `clean_water`, `clean_breeze`, `clean_birds`, `room_tone`, `live_music`, `laugh`, `quote_hook`, `chatter`, `wind_noise`, `profanity`, `silent`, `motor_noise` |
| `face_anchor` | string | `"none"` | `"none"`, `"left"`, `"center"`, `"right"` (used by `core_memories` to boost the dominant anchor) |
| `has_readable_text` | bool | `false` | Guards against `hflip: true` on shots with visible signs/text |
| `mirrored` | bool | `false` | Flags front-camera mirrored footage |
| `quality` | int | `3` | `1..5` visual/technical quality rating |
| `hygiene` | string | `"clean"` | `"clean"`, `"trim_hazard"`, or `"skip"` (**`"skip"` is always hard-excluded from every style**) |
| `skip_reason` | string | `""` | Optional reason logged when `hygiene == "skip"` (e.g. accidental pocket clip, PII) |
| `date_override` | string | `""` | Optional verified ISO date (e.g. `"2026-11-28"`) used by `camcorder_98` chronological sorting when file metadata reflects an upload date |
| `usable_dur_s` | float | *(auto)* | Optional usable duration (s) after trimming out a hazard (checked against slot `min_dur_s`) |

### `reel_maker.py select` CLI & Output Schemas

Flags for `python3 {skill_dir}/scripts/reel_maker.py select`:

- `--work-dir` *(required)*: work directory containing `manifest.json` (and optionally `asset_tags.json`).
- `--vibe` *(required)*: one of the 20 `STYLE_ORDER` preset names, or `"all"` to evaluate every style and print a cross-style comparison table.
- `--tags` *(optional)*: custom path to a tags JSON file (defaults to `{work_dir}/asset_tags.json`; if absent, runs in signals-only mode with `"tags_used": false` and a warning).
- `--min-assets` / `--max-assets` *(optional int)*: override the style's target asset count bounds.
- `--out` *(optional)*: custom output JSON path (defaults to `{work_dir}/selection_{vibe}.json` or `{work_dir}/selection_all.json`).

**Single-style (`selection_{vibe}.json`) keys:**
`vibe`, `pool_total`, `pool_clean`, `tags_used`, `warnings`, `target_count`
(`{min, ideal, max}` effective bounds for the pool/overrides), `selected_count`,
`selected_ids`, `photo_count`, `video_count`, `photo_ratio_actual`,
`fallback_relaxed`, `relax_notes`, `sort_mode` (`"arc"`, `"chronological"`,
`"scramble_contrast"`, `"dusk_to_midnight"`, `"day_to_night_acts"`,
`"day_to_night"`, `"energy_hourglass"`, `"contrast_alternate"`, `"energy_asc"`),
`dominant_face_anchor` (`"center" | "left" | "right" | null`), `selected`
(`[{id, asset, is_photo, score, slot, reasons, signals, tags_summary, ss?, se?}]`,
with `ss`/`se` included on sub-windows), `slots` (`{slot_name: [...ids...]}`),
and `excluded` (`[{id, asset, is_photo, score, reason}]`, sorted descending by
`score`; `hygiene: "skip"` entries record `-99.0`). Optional `reused: true` and
`reused_ids` appear only when `pool_clean < sum(slot.min)` and an empty slot
requires reuse. Motion photo pairs (`live_photo_of`) are deduplicated
(higher-scoring member wins per style); `fps < 20` clips are excluded from
`midnight_dream`'s `step_print_heroes`; `min_quality` is skipped when
`tags_used: false`; `magazine_editorial`'s `triptych_spreads` emits exact
cohesive triples (`0`/`3`/`6`/`9`); on single-media (all-video or all-photo)
pools, `photo_ratio` enforcement is skipped with a note in `warnings` (without
forcing `fallback_relaxed: true`), whereas mixed pools that cannot satisfy
`photo_ratio` or `min_score_threshold` set `fallback_relaxed: true` with
`relax_notes`.

**All-styles (`selection_all.json`) keys:**
`pool_summary` (`{pool_total, pool_clean, videos, photos, skipped, subwindows, live_photo_pairs, signals_present, tags_used, dominant_face_anchor}`),
`styles` (`{vibe: <single-style object>}`), and `comparison`
(`{pairwise_jaccard, avg_jaccard, min_jaccard, max_jaccard, unique_to_style, always_selected, never_selected}`,
with `pairwise_jaccard` keyed as `"{a} vs {b}"` across all 190 unordered pairs — `20 * 19 / 2`).

**Compact example (`asset_tags.json`):**

```json
{
  "_meta": {"trip": "coastal_weekend", "notes": "verified capture dates"},
  "V05#a": {
    "asset": "V05",
    "ss": 4.45,
    "se": 7.2,
    "subjects": ["architecture", "scenic"],
    "mood": ["serene", "minimal"],
    "framing": "wide",
    "camera": "locked_off",
    "lighting": "golden_hour",
    "audio_tags": ["clean_breeze"],
    "face_anchor": "none",
    "has_readable_text": false,
    "quality": 5,
    "hygiene": "clean",
    "date_override": "2026-11-28"
  },
  "V09": {
    "hygiene": "skip",
    "skip_reason": "accidental pocket clip",
    "quality": 1
  },
  "P03": {
    "subjects": ["food_coffee", "detail_texture"],
    "mood": ["serene", "nostalgic"],
    "framing": "flatlay",
    "camera": "still",
    "lighting": "indoor_warm",
    "quality": 4,
    "hygiene": "clean"
  }
}
```

**Compact example (`selection_sunlit_postcard.json`, excerpt):**

```json
{
  "vibe": "sunlit_postcard",
  "pool_total": 3,
  "pool_clean": 2,
  "tags_used": true,
  "warnings": [],
  "target_count": {"min": 2, "ideal": 2, "max": 2},
  "selected_count": 2,
  "selected_ids": ["V05#a", "P03"],
  "photo_count": 1,
  "video_count": 1,
  "photo_ratio_actual": 0.5,
  "fallback_relaxed": true,
  "relax_notes": ["Relaxed min_score_threshold and photo_ratio for small pool (2 clean assets)."],
  "sort_mode": "arc",
  "dominant_face_anchor": null,
  "selected": [
    {
      "id": "V05#a",
      "asset": "V05",
      "is_photo": false,
      "score": 14.2,
      "slot": "opener_title_hold",
      "reasons": ["matched: locked_off (+3.0), architecture (+2.5), golden_hour (+2.0)"],
      "signals": {"brightness_bucket": "day", "symmetry_score": 0.84, "orientation": "portrait"},
      "tags_summary": {"framing": "wide", "camera": "locked_off", "quality": 5},
      "ss": 4.45,
      "se": 7.2
    }
  ],
  "slots": {
    "opener_title_hold": ["V05#a"],
    "grid4_tiles": ["P03"]
  },
  "excluded": [
    {
      "id": "V09",
      "asset": "V09",
      "is_photo": false,
      "score": -99.0,
      "reason": "skipped by hygiene (accidental pocket clip)"
    }
  ]
}
```

---

## Style Discovery CLI (`list-styles`)

Print all 5 `STYLE_FAMILIES` (`warm_nostalgic`, `fast_hype`, `editorial_design`,
`moody_cinematic`, `candid_retro`), their labels, taglines, theme-matching
keywords, and member style keys/display names/one-liners:

- `python3 {skill_dir}/scripts/reel_maker.py list-styles` — grouped pretty table.
- `python3 {skill_dir}/scripts/reel_maker.py list-styles --json` — machine-readable JSON (`{version: "6.0.0", style_count: 20, family_count: 5, families: [{key, label, tagline, keywords, styles}], styles: [{index, key, name, family, meta, tagline, grade, frame, title_layout, sort_mode, photo_ratio, pool_fraction, slots}]}`).

---

## Preview Sheet CLI (`preview-styles`)

Render labeled style previews from a single photo or video frame using real
grades, halation, scanlines, grain, frames, and title layouts:

- `--styles` *(default `"all"`)*: accepts `"all"`, `"1-5"`, `"6-10"`,
  `"11-20"`, `"11-19"`, `"new"` (alias for `11-20`), `"v5"` (`01–14, 20` = 15
  cards), any `STYLE_FAMILIES` key (e.g. `warm_nostalgic`, `1×4`), or a
  comma-separated mix of vibe keys, family keys, 1-based indices (`1..20`), or
  index ranges.
- Layout: `<= 5` cards render as a `1×N` horizontal strip; `6` or `9` render
  with `3` columns (`2×3` / `3×3`, e.g. `11-19`); `7`, `8`, `12`, or `16` render
  with `4` columns; all other counts use `5` columns (`10` / `new` -> `5 cols ×
  2 rows`; `15` / `v5` -> `5 cols × 3 rows`; `20` / `all` renders a **full
  `5 cols × 4 rows` 20-card grid** with no filler tile; a styled `DIRECTORY`
  legend tile appends only when an explicit 19-card subset such as `1-19` is
  requested).
- Optional flags: `--ss` (default `1.0`), `--title` (default `"Coastline"`),
  `--subtitle` (default `"NOVEMBER 2026"`), `--out`, and `--out-dir` (saves
  individual `1080x1920` JPGs).

---

## Examples

### Full Example: `sunlit_postcard`

```json
{
  "slug": "amalfi_2026",
  "vibe": "sunlit_postcard",
  "fade_in": 0.0,
  "fade_out": 0.4,
  "cover_time": 3.8,
  "shots": [
    {"id": "s01", "t0": 0.0, "t1": 5.0, "src": "V01", "ss": 0.0, "se": 5.0, "focus": [0.5, 0.5]},
    {
      "id": "s02", "type": "grid4_peel", "t0": 5.0, "t1": 6.8,
      "base_a": {"src": "V01", "ss": 5.0},
      "base_b": {"src": "V02", "ss": 0.0},
      "tiles": [{"src": "V05", "ss": 0.5}, {"src": "P01"}, {"src": "V04", "ss": 1.0}, {"src": "P02"}]
    },
    {"id": "s03", "t0": 6.8, "t1": 8.0, "src": "V02", "ss": 0.9, "se": 2.1},
    {"id": "s04", "t0": 8.0, "t1": 9.0, "src": "P01", "motion": "none"},
    {"id": "s05", "t0": 9.0, "t1": 10.5, "src": "V03", "ss": 0.0, "se": 1.5},
    {"id": "s06", "t0": 10.5, "t1": 11.5, "src": "V04", "ss": 0.4, "se": 1.4, "gate_weave": true},
    {"id": "s07", "t0": 11.5, "t1": 13.2, "src": "V05", "ss": 0.0, "se": 1.7, "gate_weave": true, "grade": "sunlit_postcard_night"}
  ],
  "frames": [
    {"type": "film_gate_rounded", "t0": 10.5, "t1": 13.2}
  ],
  "title": {
    "eyebrow": "that one trip in",
    "text": "SUMMER",
    "reveal": "word_pop",
    "text_chunks": ["SUM", "MER"],
    "pop_times": [0.25, 0.8, 1.35, 1.9, 2.45, 3.0],
    "t0": 0.25,
    "t1": 5.0
  },
  "chapters": [
    {"layout": "serif_place", "prefix": "in", "text": "AMALFI", "t0": 7.0, "t1": 8.0, "y": 520},
    {"layout": "micro_credit", "text": "COAST", "italic": "DIARY", "t0": 7.0, "t1": 10.35, "y": 295},
    {"layout": "micro_credit", "text": "JULY", "italic": "2026", "t0": 7.0, "t1": 10.35, "y": 1385}
  ],
  "flashes": [
    {"t": 10.5, "dur": 0.28, "alpha": 0.85, "color": "burn_amber"},
    {"t": 12.2, "dur": 0.24, "alpha": 0.5, "color": "light_leak"}
  ],
  "subtitles": [
    {"t0": 8.05, "t1": 9.4, "text": "Best gelato on the coast."}
  ],
  "music": {
    "path": "./work/amalfi/audio/score_v1.mp3",
    "offset": 0.0,
    "envelope": [[0.0, -5.0], [7.9, -9.5], [9.5, -5.0], [12.6, -5.0], [13.2, -45.0]]
  },
  "audio_stems": [
    {"label": "gelato_line", "src": "V03", "ss": 0.0, "dur": 1.3, "t0": 8.05, "target_db": -20.0, "eq": "voice"}
  ]
}
```

### Compact Snippets for Styles `02–10` + Custom Override

**`burst_vlog`** (explicit `font_cycle` override + earlier `eyebrow_t0` + closing `curtains`; default is `sticker_pop`):

```json
{
  "vibe": "burst_vlog",
  "fade_in": 0.0,
  "fade_out": 0.25,
  "title": {
    "layout": "font_cycle",
    "eyebrow": "Welcome to",
    "eyebrow_t0": 2.4,
    "text": "SEVILLE",
    "t0": 4.8,
    "t1": 10.2,
    "cycle_step": 0.25,
    "cycle_step_end": 0.12,
    "cycle_accel_t0": 7.6
  },
  "curtains": [
    {"t0": 7.6, "t1": 10.13, "hold_frames": 2, "mode": "close"}
  ]
}
```

**`indie_cinema`** (ambient cold open + `slam` title + `entry_fx` + `sfx` + top subtitle):

```json
{
  "vibe": "indie_cinema",
  "fade_out": 0.25,
  "shots": [
    {"t0": 0.0, "t1": 3.6, "src": "V01", "ss": 0.0, "se": 3.6},
    {"t0": 3.6, "t1": 4.8, "src": "V02", "ss": 0.5, "se": 1.7, "entry_fx": "shake_in"},
    {"t0": 4.8, "t1": 5.0, "src": "P01", "motion": "none"},
    {"t0": 5.0, "t1": 6.2, "src": "V03", "ss": 1.0, "se": 2.2, "entry_fx": "blur_in"},
    {"t0": 6.2, "t1": 7.4, "src": "V04", "ss": 0.0, "se": 1.2, "entry_fx": "whip_v"}
  ],
  "title": {"text": "Big Sur", "subtitle": "CALIFORNIA", "t0": 3.6, "t1": 4.8, "anim": "slam"},
  "flashes": [{"t": 3.6, "dur": 0.16, "alpha": 0.72, "color": "cream"}],
  "sfx": [{"type": "sub_hit", "t0": 3.6, "db": -15.0}, {"type": "whoosh", "t0": 6.1, "db": -17.0}],
  "subtitles": [{"t0": 0.4, "t1": 2.1, "text": "Worth the five-hour drive.", "align": "top", "margin_v": 310}],
  "music": {"path": "./work/bigsur/audio/score_v1.mp3", "offset": 3.6},
  "audio_stems": [{"label": "wind", "src": "V01", "ss": 0.0, "dur": 3.6, "t0": 0.0, "target_db": -28.0, "eq": "waves"}]
}
```

**`faded_memory`** (inherited `letterbox_4x3` / `frame_4x3` + `walnut_8mm` `#120D09` matte + persistent `bar_caption` + clipped burns):

```json
{
  "vibe": "faded_memory",
  "loop": true,
  "shots": [
    {"t0": 0.0, "t1": 1.7, "src": "V01", "ss": 0.2, "se": 1.9, "focus": [0.5, 0.35]},
    {"t0": 1.7, "t1": 2.5, "src": "P01", "motion": "zoom_in", "zoom": 0.04, "focus": [0.5, 0.3]},
    {"t0": 2.5, "t1": 3.2, "src": "V02", "ss": 0.0, "se": 0.7}
  ],
  "title": {"text": "years from now,\nwe'll still talk about\nthis weekend", "t0": 0.0, "t1": 3.2},
  "flashes": [
    {"t": 1.7, "dur": 0.16, "alpha": 0.85, "color": "burn_amber"},
    {"t": 2.5, "dur": 0.16, "alpha": 0.8, "color": "burn_red"}
  ]
}
```

**`core_memories`** (`title: null` + `hflip` match-cut + centered lowercase Act 1 captions):

```json
{
  "vibe": "core_memories",
  "loop": true,
  "title": null,
  "end_card": null,
  "shots": [
    {"t0": 0.0, "t1": 1.4, "src": "V01", "ss": 0.0, "se": 1.12, "grade": "camera_roll_night"},
    {"t0": 1.4, "t1": 2.8, "src": "V02", "ss": 0.5, "se": 1.9, "hflip": true, "focus": [0.35, 0.45]},
    {"t0": 2.8, "t1": 3.55, "src": "V03", "ss": 0.0, "se": 0.75},
    {"t0": 3.55, "t1": 5.0, "src": "V04", "ss": 0.0, "se": 1.45, "grade": "camera_roll_night"}
  ],
  "subtitles": [
    {"t0": 0.05, "t1": 1.35, "text": "said yes to early flights"},
    {"t0": 1.4, "t1": 2.75, "text": "kept every quiet morning", "align": "top"}
  ]
}
```

**`camcorder_98`** (`camcorder_hud` + `timecode` + `date_stamp` + `tape_static` + `tape_mic`):

```json
{
  "vibe": "camcorder_98",
  "fade_in": 0.0,
  "fade_out": 0.5,
  "shots": [
    {"t0": 0.0, "t1": 2.4, "src": "V01", "ss": 0.0, "se": 2.4},
    {"t0": 2.4, "t1": 4.6, "src": "V02", "ss": 1.0, "se": 3.2}
  ],
  "title": {"eyebrow": "TAPE 01 · SP", "text": "MONTREAL", "subtitle": "OCT. 2026", "t0": 0.2, "t1": 2.2},
  "chapters": [
    {"layout": "date_stamp", "text": "OCT. 12 2026", "t0": 0.0, "t1": 2.4},
    {"layout": "date_stamp", "text": "OCT. 13 2026", "t0": 2.4, "t1": 4.6}
  ],
  "flashes": [{"t": 2.4, "dur": 0.14, "alpha": 0.85, "color": "tape_static"}],
  "sfx": [{"type": "shutter", "t0": 2.4, "db": -17.0}],
  "audio_stems": [{"label": "laugh", "src": "V01", "ss": 0.4, "dur": 1.6, "t0": 0.4, "target_db": -22.0, "eq": "tape_mic"}]
}
```

**`bw_noir`** (`silver_gelatin` + `noir_editorial` crimson bar + slow-mo + `14f` dissolve + `black` flash):

```json
{
  "vibe": "bw_noir",
  "fade_out": 1.2,
  "shots": [
    {"t0": 0.0, "t1": 3.0, "src": "V01", "ss": 0.0, "se": 2.4, "interp": true},
    {"t0": 3.0, "t1": 5.6, "src": "V02", "ss": 0.5, "se": 3.1, "dissolve_in_frames": 14, "grade": "silver_gelatin_night"}
  ],
  "title": {"eyebrow": "35MM MONOCHROME", "text": "KYOTO", "subtitle": "autumn rain", "t0": 0.3, "t1": 2.9},
  "flashes": [{"t": 5.6, "dur": 0.26, "alpha": 0.9, "color": "black"}]
}
```

**`magazine_editorial`** (`zine_cream` + persistent `magazine_masthead` + `triptych_v` + `zine_caption`):

```json
{
  "vibe": "magazine_editorial",
  "fade_out": 0.4,
  "shots": [
    {"t0": 0.0, "t1": 1.8, "src": "P01", "focus": [0.5, 0.3], "motion": "zoom_in", "zoom": 0.04},
    {
      "type": "triptych_v", "t0": 1.8, "t1": 3.6, "gutter": 12,
      "srcs": [
        {"src": "V01", "ss": 0.2, "focus": [0.5, 0.35]},
        {"src": "P02", "focus": [0.5, 0.45]},
        {"src": "V02", "ss": 1.0, "focus": [0.5, 0.5], "hflip": true}
      ]
    }
  ],
  "title": {"eyebrow": "ISSUE NO. 01", "text": "OAXACA", "subtitle": "NOV 2026", "t0": 0.0, "t1": 3.6},
  "chapters": [
    {"layout": "zine_caption", "prefix": "FIG. 01", "text": "Morning courtyard light", "t0": 0.0, "t1": 1.8},
    {"layout": "zine_caption", "prefix": "FIG. 02", "text": "Three views from the market", "t0": 1.8, "t1": 3.6}
  ],
  "flashes": [{"t": 1.8, "dur": 0.16, "alpha": 0.55, "color": "warm"}]
}
```

**`hype_kinetic`** (default `kinetic_echo` `slam` + `kinetic_stamp` + `rgb_punch` / `zoom_snap` + `riser` / `shutter`):

```json
{
  "vibe": "hype_kinetic",
  "loop": true,
  "shots": [
    {"t0": 0.0, "t1": 0.46, "src": "V01", "ss": 0.0, "se": 0.46},
    {"t0": 0.46, "t1": 0.92, "src": "V02", "ss": 0.5, "se": 0.96, "entry_fx": "rgb_punch"},
    {"t0": 0.92, "t1": 1.38, "src": "V03", "ss": 0.2, "se": 0.66, "entry_fx": "zoom_snap"},
    {"t0": 1.38, "t1": 1.84, "src": "P01", "motion": "none"}
  ],
  "title": {"eyebrow": "MAY 2026 · DE", "text": "BERLIN\nNIGHTS", "t0": 0.92, "t1": 1.38},
  "chapters": [{"layout": "kinetic_stamp", "text": "GO", "color": "#C8FF00", "t0": 1.38, "t1": 1.68}],
  "flashes": [{"t": 0.92, "dur": 0.08, "alpha": 0.9, "color": "white"}],
  "sfx": [
    {"type": "riser", "t0": 0.92, "dur": 0.85, "db": -16.0},
    {"type": "sub_hit", "t0": 0.92, "db": -15.0},
    {"type": "shutter", "t0": 1.38, "db": -16.0}
  ]
}
```

**`midnight_dream`** (default `neon_scope_169` + `red` halation + `neon_glow` + `step_print` + `10f` dissolve):

```json
{
  "vibe": "midnight_dream",
  "fade_out": 1.0,
  "shots": [
    {"t0": 0.0, "t1": 2.2, "src": "V01", "ss": 0.0, "se": 2.2, "focus": [0.5, 0.35], "grade": "tungsten_800t_day"},
    {"t0": 2.2, "t1": 4.4, "src": "V02", "ss": 0.4, "se": 2.6, "focus": [0.5, 0.42], "step_print": true, "dissolve_in_frames": 10},
    {"t0": 4.4, "t1": 6.4, "src": "V03", "ss": 1.0, "se": 3.0, "focus": [0.5, 0.4], "entry_fx": "blur_in"}
  ],
  "title": {"text": "After Hours", "subtitle": "SEOUL · OCTOBER 2026", "t0": 0.2, "t1": 4.2},
  "chapters": [{"layout": "minimal", "text": "01:15 AM", "color": "#A8E6CF", "y": 1310, "t0": 2.2, "t1": 4.4}],
  "flashes": [{"t": 4.4, "dur": 0.24, "alpha": 0.55, "color": "light_leak"}]
}
```

**Custom "Other" vibe** (classic warm 35mm `editorial` + `matte_cream` / `instant_print` / `split2`):

```json
{
  "vibe": "indie_cinema",
  "style": {
    "grade": "warm_film",
    "frame": "none",
    "title_layout": "editorial",
    "title_font": "InstrumentSerif-Italic.ttf",
    "title_size": 196,
    "title_y": 740,
    "title_anim": "none",
    "ink": "#FCF8F0",
    "scrim": 0.28,
    "halation": 0.0,
    "grain": 2,
    "vignette": "PI/7.5",
    "flash": "warm",
    "target_lufs": -15.0
  },
  "shots": [
    {"t0": 0.0, "t1": 2.0, "src": "P01", "fit": "matte_cream", "matte_color": "#F6F1E7", "motion": "zoom_in"},
    {"t0": 2.0, "t1": 3.4, "type": "split2", "srcs": ["P02", "P03"], "gutter": 10},
    {"t0": 3.4, "t1": 5.0, "src": "P04", "fit": "instant_print", "caption": "ALFAMA · 2026", "motion": "zoom_out", "zoom": 0.04},
    {"t0": 5.0, "t1": 7.5, "src": "V01", "ss": 0.0, "se": 2.0, "grade": "warm_film_golden", "interp": true, "dissolve_in_frames": 12}
  ],
  "title": {"eyebrow": "38.7223° N  ·  9.1393° W", "text": "Lisbon", "subtitle": "OCT 10 – 14, 2026", "t0": 0.3, "t1": 3.1},
  "end_card": {"text": "until next time", "subtitle": "LISBON  ·  2026", "t0": 5.4, "t1": 7.4}
}
```

### Compact Snippets for Styles `11–19` & `golden_memoir`

**`letterpress_reel`** (`letterpress_gate` + ghosted `spellout_title` + `amber_cream` bloom):

```json
{
  "vibe": "letterpress_reel",
  "shots": [
    {"t0": 0.0, "t1": 0.4, "src": "V01", "ss": 0.0, "se": 0.4},
    {"t0": 0.4, "t1": 0.8, "src": "V02", "ss": 0.5, "se": 0.9},
    {"t0": 0.8, "t1": 1.2, "src": "P01", "motion": "none"},
    {"t0": 1.2, "t1": 1.6, "src": "V03", "ss": 0.2, "se": 0.6},
    {"t0": 1.6, "t1": 2.0, "src": "V04", "ss": 0.0, "se": 0.4},
    {"t0": 2.0, "t1": 4.6, "src": "V05", "ss": 1.0, "se": 3.6},
    {"t0": 4.6, "t1": 6.2, "src": "V06", "ss": 0.0, "se": 1.6, "grade": "letterpress_warm_night"}
  ],
  "title": {
    "eyebrow": "NOV · 2026",
    "text": "PORTO",
    "ghost_alpha": 0.22,
    "reveal_by_cuts": true,
    "t0": 0.0,
    "t1": 2.0
  },
  "flashes": [{"t": 2.0, "dur": 0.14, "alpha": 0.7, "color": "amber_cream"}]
}
```

**`aperture_split`** (`aperture_opener` + `stagger_bento` + `whip_v`):

```json
{
  "vibe": "aperture_split",
  "shots": [
    {"t0": 0.0, "t1": 2.4, "src": "V01", "ss": 0.0, "se": 2.4},
    {"t0": 2.4, "t1": 4.2, "src": "V02", "ss": 0.4, "se": 2.2, "transition": {"type": "stagger_bento", "frames": 18, "radius": 12}},
    {"t0": 4.2, "t1": 6.0, "src": "V03", "ss": 1.0, "se": 2.8, "entry_fx": "whip_v"}
  ],
  "title": {"eyebrow": "35.6762° N · 139.6503° E", "text": "TOKYO", "t0": 0.2, "t1": 2.3},
  "flashes": [{"t": 4.2, "dur": 0.12, "alpha": 0.65, "color": "amber_cream"}]
}
```

**`cinema_grid`** (`viewfinder_split` + `tile_grid_2x4` + `flash_warm` / `negate_spike`):

```json
{
  "vibe": "cinema_grid",
  "viewfinder": {"label": "01 / COASTLINE", "specs": "24P · f/2.8", "progress_bar": true},
  "shots": [
    {"t0": 0.0, "t1": 1.0, "src": "V01", "ss": 0.0, "se": 1.0},
    {"t0": 1.0, "t1": 2.2, "src": "V02", "ss": 0.5, "se": 1.7, "transition": "tile_grid_2x4"},
    {"t0": 2.2, "t1": 3.0, "src": "V03", "ss": 0.0, "se": 0.8, "entry_fx": "flash_warm"},
    {"t0": 3.0, "t1": 4.2, "src": "V04", "ss": 0.2, "se": 1.4, "entry_fx": "negate_spike"}
  ]
}
```

**`print_toss`** (`kind: "print_stack"` + `living_tail` + `print_stamp`):

```json
{
  "vibe": "print_toss",
  "shots": [
    {
      "kind": "print_stack",
      "t0": 0.0,
      "t1": 6.0,
      "bg_hex": "#171412",
      "border_px": 6,
      "border_hex": "#F7F3EC",
      "grain_pct": 2.5,
      "speed_ramp": [1.0, 0.55],
      "prints": [
        "P01",
        {"src": "P02", "tape": true},
        {"src": "V01", "ss": 1.2, "angle": -7},
        {"src": "P03", "angle": 9}
      ],
      "living_tail": {"src": "V02", "ss": 0.5, "dur": 1.8, "w": 680, "h": 520, "angle": -3, "drift": 0.03}
    }
  ],
  "title": {"text": "coastline", "subtitle": "NOV 2026", "pos": "top", "pill": true, "x": 76, "t0": 0.0, "t1": 6.0}
}
```

**`horizon_invert`** (`aperture_scope` + `blend_words` RGB `exclusion` + coral climax word):

```json
{
  "vibe": "horizon_invert",
  "shots": [
    {"t0": 0.0, "t1": 4.0, "src": "V01", "ss": 0.0, "se": 4.0, "aperture": "2.39", "kicker": "COASTLINE", "counter": "01 / 03"},
    {"t0": 4.0, "t1": 6.6, "src": "V02", "ss": 0.5, "se": 3.1, "aperture": "full"},
    {"t0": 6.6, "t1": 8.4, "src": "V03", "ss": 1.0, "se": 2.8, "aperture": "2.39", "reprise": "UNTIL NEXT TIME"}
  ],
  "blend_words": [
    {"text": "OUT", "t0": 0.4, "t1": 1.4, "mode": "exclusion", "opacity": 0.9},
    {"text": "THERE", "t0": 1.4, "t1": 2.4, "mode": "exclusion", "opacity": 0.9},
    {"text": "ALWAYS", "t0": 3.2, "t1": 4.0, "solid_color": "#E65A3E"}
  ]
}
```

**`rewind_capsule`** (`kind: "rewind_burst"` + silent gap + `rewind_stack` bridge scrim + SFX):

```json
{
  "vibe": "rewind_capsule",
  "shots": [
    {"kind": "rewind_burst", "t0": 0.0, "t1": 2.2, "reverse": true, "frames_per_flash": 2, "saturation": 0.28, "counter_prefix": "REW"},
    {"t0": 2.2, "t1": 3.2, "src": "P01", "grade": "vivid_natural", "motion": "none"},
    {"t0": 3.2, "t1": 3.7, "src": "V01", "ss": 0.0, "se": 0.5},
    {"t0": 3.7, "t1": 4.7, "src": "V02", "ss": 0.5, "se": 1.5}
  ],
  "title": {
    "eyebrow": "MOMENTS OF",
    "text": "2026",
    "subtitle": "recap",
    "t0": 2.2,
    "t1": 4.2,
    "bridge_scrim_t0": 3.2,
    "bridge_scrim_alpha": 0.28
  },
  "flashes": [{"t": 2.7, "dur": 1.0, "alpha": 1.0, "color": "ink_plum"}],
  "sfx": [
    {"type": "rewind_whoosh", "t0": 0.0, "dur": 2.0, "db": -16.0},
    {"type": "tape_click", "t0": 2.2, "db": -14.0}
  ],
  "music": {"path": "./work/recap/audio/score_v1.mp3", "offset": 3.2}
}
```

**`closing_credits`** (`film_slate` + left-rail `credits` crawl):

```json
{
  "vibe": "closing_credits",
  "shots": [
    {"t0": 0.0, "t1": 3.0, "src": "V01", "ss": 0.0, "se": 3.0},
    {"t0": 3.0, "t1": 4.0, "src": "V02", "ss": 0.4, "se": 1.4},
    {"t0": 4.0, "t1": 5.4, "src": "V03", "ss": 0.0, "se": 1.4}
  ],
  "title": {"roll": "ROLL 01 //", "text": "Coastline", "meta_right": "NOV 2026", "dim_alpha": 0.45, "t0": 0.2, "t1": 2.8},
  "credits": {
    "mode": "side_rail",
    "t0": 3.0,
    "t1": 5.0,
    "entries": [
      {"role": "LOCATION", "value": "Coastline", "meta": "NOV 2026"},
      {"role": "SHOT ON", "value": "Handheld"}
    ]
  },
  "sfx": [{"type": "tape_click", "t0": 0.2, "db": -16.0}]
}
```

**`epilogue_roll`** (`epilogue_matte` + `bottom_window` `credits` + `selenium_bw` closer):

```json
{
  "vibe": "epilogue_roll",
  "shots": [
    {"t0": 0.0, "t1": 2.4, "src": "V01", "ss": 0.0, "se": 2.4, "frame": "none", "fit": "cover"},
    {"t0": 2.4, "t1": 4.4, "src": "V02", "ss": 0.5, "se": 2.5},
    {"t0": 4.4, "t1": 6.0, "src": "P01", "grade": "selenium_bw", "motion": "zoom_in", "zoom": 0.03}
  ],
  "title": {"text": "CHAPTER END", "subtitle": "NOVEMBER 2026", "t0": 2.4, "t1": 5.8},
  "credits": {
    "mode": "bottom_window",
    "t0": 2.5,
    "t1": 4.3,
    "entries": [{"role": "CHAPTER", "value": "Autumn Trip"}]
  },
  "flashes": [{"t": 2.4, "dur": 0.18, "alpha": 0.85, "color": "burn_amber"}]
}
```

**`stencil_slice`** (`kind: "knockout_text"` + full-bleed `9:16` default + `slice_*` + `luma_erode`; opt. `float_square`):

```json
{
  "vibe": "stencil_slice",
  "shots": [
    {"kind": "knockout_text", "t0": 0.0, "t1": 2.0, "src": "V01", "ss": 0.5, "se": 2.5, "text": "COAST"},
    {"t0": 2.0, "t1": 3.2, "src": "V02", "ss": 0.0, "se": 1.2, "transition": "slice_blinds"},
    {"t0": 3.2, "t1": 4.6, "src": "V03", "ss": 0.4, "se": 1.8, "transition": "slice_chevron"}
  ],
  "chapters": [{"layout": "stencil_callout", "text": "INTO THE NIGHT", "accent_word": "NIGHT", "t0": 2.2, "t1": 2.9}],
  "outro": {"type": "luma_erode", "dur": 1.1, "feather": 44.0}
}
```

**Merged option: `golden_memoir` + `thesis_caption`** (layered onto `indie_cinema`):

```json
{
  "vibe": "indie_cinema",
  "style": {"grade": "golden_memoir", "frame": "none", "default_fit": "cover", "bloom": 0.14, "grain": 1},
  "shots": [
    {"t0": 0.0, "t1": 2.0, "src": "V01", "ss": 0.0, "se": 2.0},
    {"t0": 2.0, "t1": 4.2, "src": "V02", "ss": 0.5, "se": 2.7}
  ],
  "thesis_caption": {
    "text": "Still thinking about how fast that week went.",
    "tag": "COASTLINE · NOV 2026",
    "t0": 0.6,
    "t1": 3.8,
    "fade": 0.6
  }
}
```

### Compact Snippets for `comic_freeze`, `dive` & `01–13` Hooks

**`comic_freeze`** (`comic_cover` + live->freeze->live `comic_freeze` + `comic_spread` + `comic_pop` SFX):

```json
{
  "vibe": "comic_freeze",
  "shots": [
    {
      "kind": "comic_freeze",
      "t0": 0.0,
      "t1": 2.4,
      "src": "P01",
      "freeze_dur": 2.4,
      "bg_hex": "#13294B",
      "tilt": -2.0,
      "slam_frames": 3
    },
    {
      "kind": "comic_freeze",
      "t0": 2.4,
      "t1": 4.9,
      "src": "V01",
      "ss": 1.0,
      "lead_dur": 0.8,
      "freeze_dur": 1.0,
      "tail_dur": 0.7,
      "bg_hex": "#F6EFE0",
      "caption": {"text": "MEANWHILE, AT THE COVE...", "bg": "#FFE14D", "ink": "#0B0B0D", "pos": "top_left"},
      "burst": {"text": "SPLASH!", "bg": "#FF2E43", "ink": "#FFFFFF", "angle": -8},
      "callouts": [{"text": "NO HESITATION", "x": 160, "y": 1120, "target_x": 520, "target_y": 900}]
    },
    {
      "kind": "comic_spread",
      "t0": 4.9,
      "t1": 6.5,
      "stagger": 0.4,
      "skew": 4,
      "bg_hex": "#F6EFE0",
      "panels": [
        {"src": "P02", "caption": "MORNING", "comic_ink": true},
        {"src": "V02", "ss": 0.5, "burst": "GO!"},
        {"src": "P03", "caption": "GOLDEN HOUR", "comic_ink": true}
      ]
    }
  ],
  "title": {"layout": "comic_cover", "eyebrow": "NO. 01\nNOV '26", "text": "LISBON", "subtitle": "WEEKEND!", "t0": 0.0, "t1": 2.4},
  "sfx": [{"type": "comic_pop", "t0": 3.2, "db": -14.0}, {"type": "comic_pop", "t0": 4.9, "db": -15.0}]
}
```

**`print_toss` with `dive` & `hide_ranges`** (zoom into tilted print -> live video -> zoom back out):

```json
{
  "vibe": "print_toss",
  "shots": [
    {
      "kind": "print_stack",
      "t0": 0.0,
      "t1": 7.5,
      "bg_hex": "#171412",
      "prints": [
        "P01",
        {"src": "P02", "tape": true, "angle": -6},
        {"src": "V01", "ss": 1.0, "angle": 5, "dive": {"dur": 1.8, "in_frames": 10, "out_frames": 10, "drift": 0.03}},
        {"src": "P03", "angle": -8}
      ]
    }
  ],
  "title": {"text": "amalfi", "subtitle": "JUL 2026", "t0": 0.0, "t1": 7.5, "hide_ranges": [[1.4, 3.9]]}
}
```

**`dual_cam` (`core_memories`) & `frosted_whisper`:**

```json
{
  "vibe": "core_memories",
  "shots": [
    {
      "kind": "dual_cam",
      "t0": 0.0,
      "t1": 3.0,
      "main": {"src": "V01", "ss": 0.2},
      "pip": {"src": "V02", "ss": 0.0},
      "corner": "top_left",
      "pip_w": 300,
      "pip_h": 400,
      "swap_at": [1.5]
    }
  ],
  "title": {"layout": "frosted_whisper", "text": "glad we took the early ferry", "t0": 0.2, "t1": 2.8}
}
```

**`live_bento` (`aperture_split`):**

```json
{
  "vibe": "aperture_split",
  "shots": [
    {
      "kind": "live_bento",
      "t0": 0.0,
      "t1": 3.6,
      "layout": "left_tall",
      "panels": [{"src": "V01", "ss": 0.0}, {"src": "P01"}, {"src": "V02", "ss": 0.5}],
      "focus_times": [{"t": 0.0, "index": 0}, {"t": 1.2, "index": 1}, {"t": 2.4, "index": 2}]
    }
  ]
}
```

**`noir_diptych` (`bw_noir`) with selective color-pop & `noir_vertical`:**

```json
{
  "vibe": "bw_noir",
  "shots": [
    {
      "kind": "noir_diptych",
      "t0": 0.0,
      "t1": 3.2,
      "orientation": "horizontal",
      "divider_px": 4,
      "divider_color": "#D62828",
      "drift": 0.04,
      "panels": [
        {"src": "V01", "ss": 0.5, "grade": "noir_selective_amber"},
        {"src": "P01", "grade": "silver_gelatin"}
      ]
    }
  ],
  "title": {"layout": "noir_vertical", "text": "KYOTO", "subtitle": "after rain", "t0": 0.2, "t1": 3.0}
}
```
