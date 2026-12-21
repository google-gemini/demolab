# 16. `rewind_capsule` — Memory Rewind Capsule

- **Shot selection:** The **broadest high-capacity sweep** for huge trip or year-in-review camera rolls (up to 60 items; clean sub-segments allowed on smaller pools). Include a rich chronological mix of places, faces, food, and moments.
- **Asset selection & slot logic:** Keeps `72–100%` of the pool (ideal `88%`; target `16–60`, ideal `36`; photo ratio `15–65%`, ideal `38%`), `sort_mode: "chronological"`. Slots: `rewind_source_pool` (4–18), `bridge_openers` (4–10), `capsule_main` (6–30), `ritardando_pair` (2).
- **Hook & pacing curve (22–38s):** `2.0–2.8s` **true reverse-order (`N -> 1`)** `rewind_burst` (`2f`/flash, cool silver-cyan wash `sat=0.28`, lifted blacks, tiny `REW 00:XX` backward counter) fading to matte -> **`~1.0s` total dead silence** on deep ink-plum `#111014` -> `rewind_stack` title **persisting across the first 6–8 vivid warm 1-beat (`~0.50s`) cuts** -> crisp 1-beat dump -> **2-shot double-length (`~1.0s`) ritardando ending**.
- **Framing & typography:** Full-bleed `cover` with `vivid_natural` / `warm_film` grade. `rewind_stack` asymmetric 3-tier lockup: tracked `DMMono-Medium` eyebrow + `DMSerifDisplay-Regular` `#F5EFE4` hero + `NothingYouCouldDo` `#E8A598` offset script accent, backed by a **soft dark radial scrim (`0.28` alpha)** strictly while bridging bright footage.
- **Transitions & audio:** Hard cuts + `rewind_whoosh` + `tape_click` SFX into `~1.0s` dead silence; set `music.offset` right after the silence for a `114–120 BPM` breezy '80s new-wave / sunlit indie-pop drop, `-14.0 LUFS`.
- **Photo vs. video & remix note:** Fixes the source's actually-forward preview, quiet `-23.8 LUFS` master, pale-yellow `#F8FCC7` title, and abrupt cutoff with true reverse `N -> 1` rewind, cool silver-cyan wash, ink-plum + rose-coral palette, bridging scrim, and ritardando close.

## Matching Soundtrack Prompt

### 16. `rewind_capsule` — Breezy '80s New-Wave & Sunlit Indie-Pop (118 BPM)

Start the music via `music.offset` **after** the `2.0–2.8s` `rewind_burst` SFX
and the `~1.0s` total dead-silence interlude so the track drops hard on the
first vivid color cut.

> `{dur}-second crisp, breezy, uplifting 1980s-inspired new-wave, soft-rock, and sunlit indie-pop soundtrack for a high-energy photo-and-video recap of {destination}. 118 BPM, 4/4 time with an unmistakable steady one-beat pulse (every 0.51 seconds), C major. Bright, sparkling, nostalgic-modern instrumentation: crisp dry palm-muted arpeggiated clean electric guitar with light chorus, tight punchy snare and four-on-the-floor/driving kick, pulsing melodic eighth-note electric bass, warm shimmering vintage poly-synth pads, and sparkling bright synth-bell counter-melody. Crisp, joyful, crisp-edged, and buoyant with zero slow intro. {voice_clause} [0:00-0:12 Crisp Drop Groove] Opens immediately on beat 1 with tight dry snare, punchy kick, pulsing melodic bass, and sparkling palm-muted chorused electric-guitar arpeggios keeping the top crisp and buoyant. [0:12-0:24 Bright Lift] Shimmering vintage poly-synth pads and sparkling counter-melody lift the groove higher with full nostalgic chorus warmth while preserving the crisp 118 BPM pulse. [0:24-{end} Clean Finish] Bright, celebratory two-bar turnaround slowing slightly in feel on the final two beats and landing on one crisp, resonant snare-and-chord stop.`

- **Vocal/lyric option:** Insert `vocal_clause` and add: `Keep [0:00-0:08] clean and instrumental (or very light) while the title bridges the first cuts; enter with a smooth, warm, sunlit original indie-pop vocal at [0:08-0:24] singing buoyant, nostalgic lines about pressing rewind on a favorite chapter in {destination}.`
- **Instrumental toggle:** Insert `instrumental_clause` so chorused arpeggiated guitar and shimmering poly-synth lead the whole capsule cleanly.
