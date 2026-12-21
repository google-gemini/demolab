# 1. `sunlit_postcard` — Sunlit Postcard

- **Shot selection:** Prioritize locked-off or ultra-steady wide and medium-wide
  frames, dead-level horizons, centered architecture/doorways/facades, and
  graphic color pops (cyan sky, teal water, pastel stucco, yellow/red umbrellas,
  terracotta, boats). Use `sunlit_postcard_night` on dusk/night clips.
- **Asset selection & slot logic:** Keeps ~35–65% of the pool (ideal 50%; photo ratio `0–30%`, ideal `15%`). Pulls in high-`symmetry_score`, `locked_off`, `wide`, saturated `bright_sun`/`golden_hour` frames (`architecture`, `scenic`, `water_beach`, `sky_horizon`, `food_coffee`, `serene`/`minimal`/`playful`); cuts `whip_pan`, `chaotic`, `high_action`, `night_neon`, `indoor_flat`, and low-quality/blurry clips. Slots: `opener_title_hold` (1, `min_dur_s: 3.5`), `grid4_tiles` (4 varied previews), `place_reveal` (1 `wide`), `montage_main` (6–12), `outro_film_gate` (3–4 warm/golden). *Skewed-folder fallback:* relaxes symmetry/score threshold if mostly handheld, and lets a calm photo hold `opener_title_hold` with ultra-subtle motion only if no `>= 3.5s` clean video exists (recording `fallback_relaxed: true`).
- **Hook & pacing curve (20–35s):**
  1. `0–5s` **Hero hold (`4–5s`):** One calm, locked-off wide establishing shot
     with subtle ambient motion (waves, swimmers, drifting clouds). Pop the
     title in chunk by chunk on the opening solo guitar plucks (`reveal: "word_pop"`),
     then hold ~2s while the chord rings out.
  2. `~5–7s` **2x2 quadrant wipe (`~1.8s`):** One `grid4_peel` shot synced to an
     8-hit eighth-note drum fill (`~0.22–0.26s`/step). Load 4 distinct preview
     clips/photos from later in the edit; tiles build clockwise (TL, TR, BR, BL),
     swap `base_a` to `base_b` underneath, and peel off clockwise into the first
     montage shot.
  3. `~7–17s+` **Metronomic montage:** Deadpan hard cuts locked cleanly to 2
     beats (`~1.0s` at 120 BPM), with one pair of 3-beat (`~1.5s`) shots in the
     middle to breathe. Snap `serif_place` on the first post-wipe downbeat for
     ~1.0s.
  4. **Final `~3.5–4s` retro outro:** Trigger a `burn_amber` flash (`dur: 0.28`)
     straddling the cut into 3 golden-hour/coastal shots framed by
     `edl.frames: [{"type": "film_gate_rounded", ...}]` with `gate_weave: true`
     and 1–2 subtle `light_leak` washes (`alpha: 0.45–0.60`). End with
     `fade_out: 0.4` (no loop).
- **Framing & `letterbox_16x9`:** Default full-bleed 9:16 (`cover`), using
  `focus` to center symmetry and keep horizons level. If a folder is mostly
  wide 16:9/3:2 architectural shots where 9:16 cropping ruins symmetry, set
  `style: {"frame": "letterbox_16x9", "default_fit": "frame_16x9"}` (and place
  `micro_credit` cleanly in the black bars above/below the `y=656..1263` window).
- **Typography:** `postcard_stack` stacks a lowercase white eyebrow (`that one trip in`,
  `#FDFEFE`) tightly above a huge ALL-CAPS butter-yellow title (`#FEE172`,
  `kerning: -2`, `title_shadow: 0.25`, `scrim: 0.0`, `fade_in/out: 0`). Add a
  `serif_place` chapter (`prefix: "in"`, `text: "LISBON"`, `#FEE170`) over open
  sky, plus a `micro_credit` header (`text: "COAST"`, `italic: "DIARY"`,
  `y: 295`) spanning the montage (drop it right before the film-gate outro).
  Optional footer `micro_credit` at `y: 1385` only when you have a real,
  verified credit/date (never put a placeholder name).
- **Transitions:** Hard cuts only, plus the single `grid4_peel`, 1 `burn_amber`
  into the outro, and 1–2 `light_leak` accents (rendered under the rounded gate).
  No whip pans, snap zooms, or speed ramps.
- **Audio ratio:** ~95–100% music. Keep clip audio muted except an optional
  whisper-quiet wave/breeze bed (`-36` to `-40 dB`) or a single dry, charming
  spoken line (subtitled in `#FEE172` Jost).
- **Photo vs. video:** Works best with 70%+ steady video. For photos, use
  `motion: "none"` or ultra-subtle `zoom: 0.02–0.03` to keep the deadpan
  locked-off feel, and mix crisp photos freely into `grid4_peel` tiles.
- **Signature hook — vintage postage-stamp chapter tag:** Drop
  `CHAPTER_LAYOUTS` `"postage_stamp"` (scalloped-edge pastel-cream/coral stamp
  badge with tiny rotated date/code, e.g. `AMA · JUL '26`, strictly inside safe
  zones) to stamp location/chapter beats like a mailed postcard.

## Matching Soundtrack Prompt

### 1. `sunlit_postcard` — Vintage Postcard Lounge (120 BPM, half-time ~60 feel)

> `{dur}-second original soundtrack for a sunlit, symmetrical vintage postcard travel film in {destination}. 120 BPM, 4/4 time with a relaxed half-time 60 BPM backbeat feel, F major. Late-1960s/1970s warm coastal indie-lounge and vintage soul-jazz ensemble: clean warm vintage electric guitar with subtle spring reverb, sustained warm combo organ and electric piano chords, round melodic electric bass, and dusty dry acoustic drums with a lazy snare on beat 3. Charming, slightly deadpan, breezy, nostalgic, and crisp with unmistakable two-beat pulses. {voice_clause} [0:00-0:03 Intro Plucks] Solo warm clean vintage electric guitar playing six distinct, evenly spaced nostalgic double-stop notes with gentle slides, no drums or bass. [0:03-0:05 Ring-Out] Final warm guitar chord rings out and decays softly into quiet open air. [0:05-0:07 Drum Fill] Dry, punchy, crisp eight-hit acoustic tom and snare eighth-note drum fill leading into the groove. [0:07-0:18 Main Groove] Full laid-back band drops cleanly on the downbeat with sustained warm organ and electric piano, melodic bass, dusty dry drums, and a playful reverb-kissed clean guitar counter-melody. [0:18-{end} Outro] Slightly warmer, dreamier closing phrase with glowing sustained organ and gentle guitar arpeggios, ending in a smooth, short natural fade on a sunlit major-7 chord.`

- **Vocal/lyric option:** Insert `vocal_clause` and add during `[0:07-0:18]`: `Breezy, slightly deadpan vintage-pop lead vocal (warm light tape doubling) singing a crisp, original two-line coastal-postcard chorus about sunlit shutters and slow afternoons in {destination}; keep [0:00-0:07] and the final fade instrumental.`
- **Instrumental toggle:** Insert `instrumental_clause` so the reverb-kissed clean guitar carries the `[0:07-0:18]` melody (best when keeping a dry spoken line).
