# 4. `faded_memory` — 4:3 Nostalgic Memory

- **Shot selection:** Intimate, candid, in-motion human moments: running/jumping
  into water, biking, scooters, leaning toward the lens, backlit sunset faces,
  reading on the beach, couple/friend spins, POV feet over waves, one quiet
  wide camp/landscape shot. Slight motion blur and imperfect handheld energy
  look great here; avoid sterile, overly sharp posed shots.
- **Asset selection & slot logic:** Keeps ~35–65% of the pool (ideal 50%; photo ratio `5–45%`, ideal `25%`). Boosts `landscape`/`square` (natural `4:3` fit), `nostalgic`, `candid`, `romantic`, `joyful`, `friends_group`, `portrait_solo`, `water_beach`, `sunset_golden`, `action_jump`, `pov`, `handheld`, `golden_hour`, and `backlit_silhouette`; cuts `indoor_flat`, sterile `architecture` wides, `harsh_shadow`, `night_neon`, and `whip_pan`. Slots: `kinetic_hook` (1, `min_dur_s: 1.5`, `action_jump`/`joyful`/`tracking`), `intro_run` (3–5), `pre_burn_closeup` (1, `closeup`/`portrait_solo`/`friends_group`), `memory_montage` (6–12), `tail_flashes` (2–3). *Skewed-folder fallback:* on all-portrait or calm folders, crops carefully with `focus` and assigns the liveliest candid clip to `kinetic_hook` with `fallback_relaxed: true`.
- **Hook & pacing curve (11–25s):**
  1. `0–1.9s` **Kinetic hook (`1.5–1.9s`):** Open mid-action (leap, sprint,
     splash, spin) so viewers immediately feel movement inside the 4:3 frame.
  2. `~1.9–5.0s` **Brisk intro:** 3–4 candid cuts (`0.4–1.0s`, roughly 1–2 beats
     at ~144 BPM), building to a close/lens-fill shot right before Burn 1.
  3. **Burn 1 (`~4.5–5.5s`):** `burn_amber` (`dur: 0.16`, 4–5f) straddling the
     music lift/drop.
  4. **Mid montage:** Steady, slightly organic `0.5–0.9s` cuts (1–2 beats).
     Include 1–2 **subject match cuts** (e.g., two backlit sunset close-ups of
     different friends at `~0.50s` each).
  5. **Burn 2 + rapid tail:** `burn_red` (`dur: 0.16`, 4–5f) into 2–3 fast
     `0.33s` (10f) closing flashes, ending on an abrupt hard cut with
     `loop: true` so the tail snaps naturally back into the kinetic opener.
- **Framing:** Locked `letterbox_4x3` (`1080x810` at `y=555..1364`, sharp 90°
  corners, `555px` bars top and bottom — v5 defaults to deep walnut
  `matte_color: "#120D09"` with a subtle `1px` warm hairline; pass
  `matte_color: "#000000"` for classic pure black) with inherited
  `default_fit: "frame_4x3"`. Always set `focus: [fx, fy]` (e.g. `[0.5, 0.3]`)
  on vertical portraits so heads are never cropped inside 4:3. Because the v5
  default `walnut_8mm` (or optional classic `faded_memory`) lifts blacks and
  rolls off highlights *before* padding, the soft 4:3 image separates cleanly
  from the surrounding matte bars.
- **Typography:** One **persistent, static** 1–3 line `bar_caption` sitting in
  the top matte bar for the **entire** reel (`t0: 0.0`, `t1: total_dur`,
  `fade_in: 0`, `fade_out: 0`, `#FFFFFF`, `BeVietnamPro-SemiBold.ttf`,
  `size: 40`, bottom anchored at `y=515`, `40px` above the 4:3 window, top
  clamped `>= 285`, `max_w=820`). Write an **original**, concise, reflective
  hook tailored to the trip (e.g., `"years from now,\nwe'll still talk about\nthis week"`).
  No chapters, no end card, no date stamps.
- **Transitions:** Hard cuts + **2 short 4–5f (`0.16s`) film burns**
  (`burn_amber`, `burn_red`). Because `flashes` render *before* `frames`, the
  burns stay strictly clipped inside the 4:3 window while the matte bars remain
  untouched (`#120D09` default, or `#000000`). No dissolves (except optional v5
  `double_exp`).
- **Audio ratio:** ~95–100% music (`-15.0 LUFS`, flat/steady energy straight to
  the loop point; `loop: true` adds a 50ms micro-fade to prevent clicks).
  Optionally duck `0–4s` by 4–5 dB for one warm, real spoken line/laugh from
  the trip, or pass `--also-nomusic` if the user wants to add trending platform audio.
- **Photo vs. video:** Ideal for **mixed horizontal + vertical** folders
  because `frame_4x3` gives both orientations generous framing with minimal
  cropping. For photos, use gentle `zoom_in` (`zoom: 0.04`) on `0.7–0.9s` cuts
  and `motion: "none"` on `0.33s` tail flashes.
- **Signature hook — 8mm double-exposure on warm walnut:** Defaults
  to grade `"walnut_8mm"` with `matte_color: "#120D09"` and `fade_out_color:
  "#120D09"` on `letterbox_4x3` (adds a subtle `1px` warm hairline when
  non-black; pass `grade: "faded_memory"` and `matte_color: "#000000"` to
  restore pure black) and bridges memory beats with `TRANSITION_TYPES`
  `"double_exp"` (`18f` warm `gbrp` `screen`-blend double-exposure
  cross-dissolve where the outgoing clip lingers over the incoming clip).

## Matching Soundtrack Prompt

### 4. `faded_memory` — Sunlit Nostalgic Indie-Folk-Pop (144 BPM)

> `{dur}-second sunlit, carefree, bittersweet-nostalgic indie-folk-pop soundtrack for a vintage 4:3 {destination} memory reel. 144 BPM, 4/4 time, G major. Warm, organic, slightly tape-softened instrumentation: briskly strummed acoustic guitar, steady driving four-on-the-floor warm kick and wooden stomp, bright catchy single-note melody played on plucked mandolin and sparkling glockenspiel, warm round bass, mellow vintage upright piano, hazy soft organ pad, light tambourine, and crisp handclaps. Youthful, glowing, road-trip warmth with no slow intro. {voice_clause} [0:00-0:04.5 Intro] Starts right on beat 1 with brisk strummed acoustic guitar, driving four-on-the-floor kick, tambourine, warm bass, and the bright plucked mandolin and glockenspiel hook, keeping the midrange slightly open. [0:04.5-0:05.2 Pocket] Tiny crisp half-bar dip with a snappy clap and snare pickup. [0:05.2-{end} Full Lift] Joyful, nostalgic, euphoric full-band swell layering lead acoustic guitar, sparkling glockenspiel, warm upright piano chords, and hazy organ pad over the steady driving kick and tambourine, holding consistent upbeat energy right to a clean bar-aligned ending with no long fade-out for seamless looping.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Warm, heartfelt indie-folk lead vocal with soft campfire-style harmony entering right at [0:05.2] singing original, bittersweet-joyful lyrics about chasing warm evenings and making memories in {destination}; finish the last sung word at least one full beat before {end} on a clean instrumental bar for seamless looping.`
- **Instrumental toggle:** Insert `instrumental_clause` so mandolin, glockenspiel, and acoustic guitar lead throughout (ideal when layering a real spoken line over `[0:00-0:04.5]`).
