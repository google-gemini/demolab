# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations
from typing import Any
import argparse
import array
import concurrent.futures
import hashlib
import json
import math
import os
import re
import subprocess
import sys

from .config import (
    APERTURE_TO_FIT,
    AUDIO_EQ,
    FLASH_COLORS,
    FPS,
    FRAME_TYPES,
    GRADES,
    HALATION_TINTS,
    OUTRO_TYPES,
    OUT_H,
    OUT_W,
    SFX_TYPES,
    SHOT_KINDS,
    SR,
    STYLE_ORDER,
    SUB_ALIGNS,
    TRANSITION_TYPES,
    VIBES,
)
from .core import (
    _extract_media_still,
    _fmt_bitrate_m,
    _normalize_aperture,
    _parse_bitrate_mbps,
    _resolve_neon_scope_box,
    check_safe_workdir,
    count_frames,
    db_to_lin,
    die,
    ensure_fonts,
    esc_filter_path,
    f_of,
    font_env,
    parse_hex_rgb,
    pick_font,
    resolve_inside,
    resolve_matte_color,
)
from .audio import (
    eval_env,
    load_pcm_stereo,
    rms_db_arr,
    synth_sfx,
    write_ass_subtitles,
    write_master_wav,
)
from .overlays import (
    _sample_swatch_colors,
    build_title_overlays,
    render_chapter_png,
    render_credits_assets,
    render_flash_png,
    render_frame_png,
    render_scanlines_png,
    render_thesis_caption_png,
    render_title_png,
)
from .shots import (
    _render_entry_fx_overlay_png,
    _spans_to_enable_expr,
    build_tex_filter,
    render_comic_freeze_shot,
    render_comic_spread_shot,
    render_dual_cam_shot,
    render_grid4_peel_shot,
    render_knockout_text_shot,
    render_live_bento_shot,
    render_mask_transition,
    render_noir_diptych_shot,
    render_photo_shot,
    render_print_stack_shot,
    render_rewind_burst_shot,
    render_split2_shot,
    render_triptych_v_shot,
    render_video_shot,
)


def cmd_render(args: argparse.Namespace) -> None:
    work = check_safe_workdir(args.work_dir)
    with open(args.edl) as f:
        edl = json.load(f)
    with open(os.path.join(work, 'manifest.json')) as f:
        manifest = json.load(f)

    raw_dir = manifest['raw_dir']
    norm_dir = os.path.join(work, 'photos_norm')
    shots_dir = os.path.join(work, 'work', 'shots')
    gfx_dir = os.path.join(work, 'gfx')
    out_dir = os.path.join(work, 'out')
    for d in (shots_dir, gfx_dir, out_dir):
        os.makedirs(d, exist_ok=True)
    fdir = ensure_fonts(work)

    vibe_name = edl.get('vibe', 'sunlit_postcard')
    if vibe_name not in VIBES:
        die(f'Unknown vibe {vibe_name!r}. Choose from: {", ".join(STYLE_ORDER)}')
    vibe = dict(VIBES[vibe_name])
    if edl.get('style') is not None:
        if not isinstance(edl['style'], dict):
            die("edl['style'] must be an object of style overrides (use edl['vibe'] to select a preset)")
        if 'scrim' in edl['style']:
            vibe['_scrim_override'] = True
        if 'title_shadow' in edl['style']:
            vibe['_shadow_override'] = True
        vibe.update(edl['style'])
    if vibe.get('matte_color'):
        parse_hex_rgb(str(vibe['matte_color']), 'style.matte_color')
    if vibe.get('accent_ink'):
        parse_hex_rgb(str(vibe['accent_ink']), 'style.accent_ink')
    vibe_hal_tint = str(vibe.get('halation_tint') or 'warm').strip().lower()
    if vibe_hal_tint not in HALATION_TINTS:
        die(f"Unknown style.halation_tint {vibe_hal_tint!r}. Options: {', '.join(HALATION_TINTS)}")
    vibe_frame = str(vibe.get('frame') or 'none').strip()
    if vibe_frame not in FRAME_TYPES:
        die(f"Unknown style.frame {vibe_frame!r}. Options: {', '.join(FRAME_TYPES)}")
    vibe_sub_align = str(vibe.get('sub_align') or 'bottom').strip().lower()
    if vibe_sub_align not in SUB_ALIGNS:
        die(f"Unknown style.sub_align {vibe_sub_align!r}. Options: {', '.join(SUB_ALIGNS)}")
    if vibe.get('grade') not in GRADES:
        die(f"Unknown style.grade {vibe.get('grade')!r}. Options: {', '.join(GRADES)}")

    v_by_key = {}
    for v in manifest['videos']:
        v_by_key[v['name']] = v
        v_by_key[v['tag']] = v
    p_by_key = {}
    for p in manifest['photos']:
        p_by_key[p['name']] = p
        p_by_key[p['tag']] = p

    shots = edl.get('shots') or []
    if not shots:
        die('edl.json has no shots')

    # Validate contiguous frame-exact timeline, dissolve bounds, and v4 mask transitions.
    if f_of(shots[0]['t0']) != 0:
        die(f"First shot must start at 0.0 (got {shots[0]['t0']})")
    for i, sh in enumerate(shots):
        sh.setdefault('id', f's{i + 1:02d}')
    sid_to_idx = {sh['id']: i for i, sh in enumerate(shots)}
    for ti_idx, tr_item in enumerate(edl.get('transitions') or []):
        if not isinstance(tr_item, dict):
            die(f'transitions[{ti_idx}] must be an object')
        ref = tr_item.get('shot')
        t_idx = ref if isinstance(ref, int) else sid_to_idx.get(str(ref))
        if t_idx is None or t_idx <= 0 or t_idx >= len(shots):
            die(f'transitions[{ti_idx}] references invalid boundary shot {ref!r} (must be index >= 1 or shot id)')
        if not shots[t_idx].get('transition') and not shots[t_idx].get('transition_in'):
            shots[t_idx] = dict(shots[t_idx], transition=tr_item)

    dissolves = [0] * len(shots)
    mask_trans: list[tuple[str, int, dict[str, Any]] | None] = [None] * len(shots)
    used_left = [0] * len(shots)
    _def_tr_frames = {
        'stagger_bento': 18, 'tile_grid_2x4': 16,
        'slice_blinds': 16, 'slice_bands': 16, 'slice_chevron': 16,
        'paper_rip': 4, 'push_up': 6, 'push_left': 8, 'gate_slip': 6, 'double_exp': 18,
    }
    for i, sh in enumerate(shots):
        f0, f1 = f_of(sh['t0']), f_of(sh['t1'])
        if f1 <= f0:
            die(f"Shot {sh['id']} has non-positive duration ({sh['t0']}..{sh['t1']})")
        if i > 0 and f_of(shots[i - 1]['t1']) != f0:
            die(f"Timeline gap/overlap between {shots[i - 1]['id']} ({shots[i - 1]['t1']}) and {sh['id']} ({sh['t0']})")
        if i == 0:
            continue
        prev_len = f_of(shots[i - 1]['t1']) - f_of(shots[i - 1]['t0'])
        cur_len = f1 - f0
        tr_raw = sh.get('transition') if sh.get('transition') is not None else sh.get('transition_in')
        tr_type = ''
        tr_cfg: dict[str, Any] = {}
        if isinstance(tr_raw, str):
            tr_type = tr_raw.strip().lower()
        elif isinstance(tr_raw, dict):
            tr_type = str(tr_raw.get('type') or tr_raw.get('mode') or '').strip().lower()
            tr_cfg = dict(tr_raw)
        if tr_type and tr_type not in ('none', 'fade'):
            if tr_type not in TRANSITION_TYPES:
                die(f"Shot {sh['id']} unknown transition {tr_type!r}. Options: {', '.join(TRANSITION_TYPES)}")
            req_d = int(tr_cfg.get('frames') or sh.get('transition_frames') or _def_tr_frames[tr_type])
            req_d = max(4, (req_d // 2) * 2)
            avail_half = min(max(0, prev_len - used_left[i - 1] - 2), max(0, cur_len - 2))
            d_m = min(req_d, avail_half * 2)
            d_m = (d_m // 2) * 2
            if d_m >= 4:
                mask_trans[i] = (tr_type, d_m, tr_cfg)
                used_left[i] = d_m // 2
            else:
                print(f"  WARN: shot {sh['id']} transition {tr_type!r} skipped (adjacent shots too short)")
            continue
        d = int(sh.get('dissolve_in_frames', 0))
        if d > 0:
            d = (d // 2) * 2  # keep even so half-handles match cleanly
            avail_prev = max(0, prev_len - used_left[i - 1])
            max_d = (min(avail_prev, cur_len) // 2) * 2
            dissolves[i] = min(d, max_d)
            used_left[i] = dissolves[i] // 2

    total_frames = f_of(shots[-1]['t1'])
    total_dur = total_frames / FPS
    slug = re.sub(r'[^A-Za-z0-9_-]', '_', edl.get('slug', 'trip_recap')).strip('_') or 'trip_recap'
    loop_mode = bool(edl.get('loop', False))
    print(f'Vibe={vibe_name}  shots={len(shots)}  timeline={total_frames}f ({total_dur:.3f}s)  loop={loop_mode}')
    if total_dur > 90.0:
        print(f'WARN: duration {total_dur:.1f}s exceeds the 90s standard vertical social video sweet spot.')

    # 1) Render shots in parallel with content-hash caching.
    def build_one(i: int) -> tuple[str, str, str, list[tuple[float, float]]]:
        sh = shots[i]
        sid = sh['id']
        f0, f1 = f_of(sh['t0']), f_of(sh['t1'])
        base_f = f1 - f0
        in_d = mask_trans[i][1] if mask_trans[i] else dissolves[i]
        out_d = (mask_trans[i + 1][1] if mask_trans[i + 1] else dissolves[i + 1]) if i + 1 < len(shots) else 0
        head = in_d // 2
        tail = out_d // 2
        n_frames = base_f + head + tail
        gname = sh.get('grade') or vibe['grade']
        if gname not in GRADES:
            die(f"Unknown grade {gname!r} in shot {sid}. Options: {', '.join(GRADES)}")
        grade_str = GRADES[gname]

        stype = str(sh.get('kind') or sh.get('type') or '').strip()
        if stype not in ('', *SHOT_KINDS):
            die(f"Unknown shot kind/type {stype!r} in shot {sid}. Options: {', '.join(SHOT_KINDS)}")
        is_split2 = stype == 'split2'
        is_grid4 = stype == 'grid4_peel'
        is_triptych = stype == 'triptych_v'
        is_pstack = stype == 'print_stack'
        is_rewind = stype == 'rewind_burst'
        is_knockout = stype == 'knockout_text'
        is_cfreeze = stype == 'comic_freeze'
        is_cspread = stype == 'comic_spread'
        is_dual = stype == 'dual_cam'
        is_bento = stype == 'live_bento'
        is_diptych = stype == 'noir_diptych'
        is_special = (
            is_split2 or is_grid4 or is_triptych or is_pstack or is_rewind or is_knockout
            or is_cfreeze or is_cspread or is_dual or is_bento or is_diptych
        )
        eff_aperture = ''
        if not is_special and (sh.get('aperture') is not None or (vibe_frame == 'aperture_scope' and str(sh.get('frame') or '').strip() != 'none')):
            eff_aperture = _normalize_aperture(sh.get('aperture'), str(vibe.get('default_aperture') or '2.39'))
        if is_special:
            eff_fit = ''
        elif sh.get('fit'):
            eff_fit = str(sh['fit'])
        elif eff_aperture:
            eff_fit = APERTURE_TO_FIT[eff_aperture]
        elif str(sh.get('frame') or '').strip() == 'none':
            eff_fit = 'cover'
        else:
            eff_fit = str(vibe.get('default_fit') or 'cover')
        raw_matte = sh.get('matte_color') or vibe.get('matte_color') or ''
        if sh.get('matte_color'):
            parse_hex_rgb(str(sh['matte_color']), f'shot {sid} matte_color')
        eff_matte = ''
        is_in_zine = False
        eff_gutter = 0
        eff_bg = ''
        if eff_fit in ('matte_dark', 'matte_cream'):
            eff_matte = resolve_matte_color(eff_fit, str(raw_matte) if raw_matte else None)
        elif eff_fit in ('frame_4x3', 'frame_16x9') and raw_matte:
            r_c, g_c, b_c = parse_hex_rgb(str(raw_matte), f'shot {sid} matte_color')
            eff_matte = f'#{r_c:02X}{g_c:02X}{b_c:02X}'
        elif is_split2:
            bg_raw = str(sh.get('bg') or raw_matte or '#11100F').strip()
            if bg_raw.startswith('#'):
                r_c, g_c, b_c = parse_hex_rgb(bg_raw, f'shot {sid} bg')
                eff_matte = f'#{r_c:02X}{g_c:02X}{b_c:02X}'
            else:
                eff_matte = bg_raw
            eff_gutter = int(sh.get('gutter', 10))
            eff_bg = eff_matte
        elif is_triptych:
            is_in_zine = (
                bool(sh['in_zine']) if sh.get('in_zine') is not None
                else (vibe_frame == 'zine_cream')
            )
            eff_gutter = max(0, int(sh.get('gutter', 12)))
            bg_raw = str(sh.get('bg_hex') or sh.get('bg') or sh.get('gutter_color') or '#F5F0E6').strip()
            r_c, g_c, b_c = parse_hex_rgb(bg_raw, f'triptych_v shot {sid} bg')
            eff_bg = f'#{r_c:02X}{g_c:02X}{b_c:02X}'
            eff_matte = eff_bg

        eff_frame_h: int | None = None
        if eff_fit == 'frame_16x9':
            if any(sh.get(k_n) for k_n in ('frame_height', 'frame_aspect', 'height', 'aspect')):
                eff_frame_h, _ = _resolve_neon_scope_box(sh)
            elif vibe_frame == 'neon_scope_169' and any(
                vibe.get(k_n) for k_n in ('frame_height', 'frame_aspect', 'height', 'aspect')
            ):
                eff_frame_h, _ = _resolve_neon_scope_box(vibe)
        eff_smooth_retime = bool(sh.get('smooth_retimes', edl.get('smooth_retimes', True)))

        key_obj = {
            'v': 6,
            'shot': sh,
            'head': head,
            'tail': tail,
            'n': n_frames,
            'grade': grade_str,
            'fit': eff_fit,
            'matte_color': eff_matte,
            'step_print': bool(sh.get('step_print', False)),
            'hflip': bool(sh.get('hflip', False)),
            'entry_fx': str(sh.get('entry_fx') or 'none'),
            'in_zine': is_in_zine,
            'gutter': eff_gutter,
            'bg': eff_bg,
            'smooth_retimes': eff_smooth_retime,
        }
        if eff_frame_h is not None:
            key_obj['frame_height'] = eff_frame_h
        if stype in (
            'print_stack', 'rewind_burst', 'knockout_text',
            'comic_freeze', 'comic_spread', 'dual_cam', 'live_bento', 'noir_diptych',
        ):
            key_obj['kind'] = stype
        if sh.get('trail'):
            key_obj['trail'] = sh.get('trail')
        if is_pstack and any(isinstance(x, dict) and x.get('dive') for x in (sh.get('prints') or sh.get('srcs') or [])):
            key_obj['dive_v'] = 6
        if eff_aperture:
            key_obj['aperture'] = eff_aperture
        if is_rewind:
            key_obj['cnt_v'] = 7
        if is_cfreeze:
            key_obj['comic_v'] = 7
        if is_rewind and not sh.get('srcs'):
            key_obj['auto_srcs'] = [
                (o.get('src'), o.get('ss'), o.get('se'))
                for o in shots
                if o is not sh and o.get('src')
            ]
            key_obj['total_dur'] = round(total_dur, 3)
        h = hashlib.sha256(json.dumps(key_obj, sort_keys=True).encode()).hexdigest()[:10]
        out_p = os.path.join(shots_dir, f'{sid}_{h}.mp4')
        dives_sidecar = out_p + '.dives.json'
        if os.path.exists(out_p) and os.path.getsize(out_p) > 4000 and not args.force:
            try:
                if count_frames(out_p) == n_frames:
                    cached_dives: list[tuple[float, float]] = []
                    if is_pstack and os.path.isfile(dives_sidecar):
                        with open(dives_sidecar) as df:
                            cached_dives = [(float(a), float(b)) for a, b in json.load(df)]
                    return sid, out_p, f'{n_frames}f (cached)', cached_dives
            except Exception:  # noqa: BLE001
                pass

        dive_wins: list[tuple[float, float]] = []

        if is_split2:
            srcs = sh.get('srcs') or []
            if len(srcs) != 2 or srcs[0] not in p_by_key or srcs[1] not in p_by_key:
                die(f"split2 shot {sid} requires 'srcs' with 2 photo tags/names")
            tp = resolve_inside(norm_dir, p_by_key[srcs[0]]['norm'])
            bp = resolve_inside(norm_dir, p_by_key[srcs[1]]['norm'])
            render_split2_shot(sh, tp, bp, n_frames, grade_str, out_p, work, matte_color=eff_matte)
            note = f'{n_frames}f (split2)'
        elif is_grid4:
            render_grid4_peel_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, tail, base_f, grade_str, out_p,
            )
            note = f'{n_frames}f (grid4_peel)'
        elif is_triptych:
            render_triptych_v_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, tail, base_f, grade_str, out_p,
                in_zine=is_in_zine, gutter=eff_gutter, bg_hex=eff_bg,
            )
            note = f"{n_frames}f (triptych_v{' zine' if is_in_zine else ''})"
        elif is_pstack:
            dive_wins = render_print_stack_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                n_frames, grade_str, out_p, work, head=head,
            )
            if dive_wins:
                with open(dives_sidecar, 'w') as df:
                    json.dump(dive_wins, df)
            elif os.path.isfile(dives_sidecar):
                os.remove(dives_sidecar)
            note = f"{n_frames}f (print_stack{f' +{len(dive_wins)}dive' if dive_wins else ''})"
        elif is_cfreeze:
            render_comic_freeze_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, tail, base_f, grade_str, out_p, work, fdir,
            )
            note = f'{n_frames}f (comic_freeze)'
        elif is_cspread:
            render_comic_spread_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, n_frames, grade_str, out_p, work, fdir,
            )
            note = f'{n_frames}f (comic_spread)'
        elif is_dual:
            render_dual_cam_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, n_frames, grade_str, out_p, work,
            )
            note = f'{n_frames}f (dual_cam)'
        elif is_bento:
            render_live_bento_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, n_frames, grade_str, out_p, work,
            )
            note = f'{n_frames}f (live_bento)'
        elif is_diptych:
            render_noir_diptych_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, n_frames, grade_str, out_p,
            )
            note = f'{n_frames}f (noir_diptych)'
        elif is_rewind:
            render_rewind_burst_shot(
                sh, shots, v_by_key, p_by_key, raw_dir, norm_dir,
                n_frames, out_p, work, fdir, total_dur, tail=tail,
            )
            note = f'{n_frames}f (rewind_burst)'
        elif is_knockout:
            render_knockout_text_shot(
                sh, v_by_key, p_by_key, raw_dir, norm_dir,
                head, tail, base_f, grade_str, out_p, work, fdir,
            )
            note = f'{n_frames}f (knockout_text)'
        else:
            sh_eff = dict(sh, fit=eff_fit)
            if eff_frame_h is not None:
                sh_eff['frame_height'] = eff_frame_h
            src_key = sh['src']
            if src_key in p_by_key:
                np_path = resolve_inside(norm_dir, p_by_key[src_key]['norm'])
                render_photo_shot(
                    sh_eff, np_path, n_frames, grade_str, out_p, work, fdir,
                    matte_color=eff_matte, head=head,
                )
                note = f"{n_frames}f (photo {eff_fit}/{sh.get('motion', 'zoom_in')})"
            elif src_key in v_by_key:
                vi = v_by_key[src_key]
                vp = resolve_inside(raw_dir, vi['name'])
                ss_v, se_v = float(sh['ss']), float(sh['se'])
                if ss_v < 0 or se_v <= ss_v or se_v > float(vi['dur']) + 0.05:
                    die(
                        f"Shot {sid} has invalid bounds ss={sh['ss']}..se={sh['se']} "
                        f"for {vi['name']} ({vi['dur']}s); require 0 <= ss < se <= dur"
                    )
                spd = render_video_shot(
                    sh_eff, vp, vi, head, tail, base_f, grade_str, out_p,
                    matte_color=eff_matte, smooth_retimes=eff_smooth_retime,
                )
                note = f'{n_frames}f (video {spd:.2f}x)'
            else:
                die(f"Shot {sid} references unknown source {src_key!r}")

        got = count_frames(out_p)
        if got != n_frames:
            raise RuntimeError(f'{sid}: expected {n_frames} frames, got {got}')
        return sid, out_p, note, dive_wins

    print('1) Rendering shots...')
    shot_paths: list[str] = [''] * len(shots)
    dive_windows_all: list[tuple[float, float]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for i, (sid, out_p, note, dwins) in enumerate(ex.map(build_one, range(len(shots)))):
            shot_paths[i] = out_p
            if dwins:
                sh_t0 = f_of(shots[i]['t0']) / FPS
                for a, b in dwins:
                    dive_windows_all.append((round(sh_t0 + a, 3), round(sh_t0 + b, 3)))
            print(f'  [OK] {sid}: {note}')

    # 2) Render any v4 mask boundary transitions & group into hard-cut blocks.
    print('2) Assembling blocks...')
    frame_cache: dict[str, str] = {}

    def _get_frame_png(ftype: str, meta: dict[str, Any] | None = None) -> str:
        ck = ftype + ('|' + json.dumps(meta, sort_keys=True) if meta else '')
        if ck not in frame_cache:
            sfx = ('_' + hashlib.sha256(ck.encode()).hexdigest()[:8]) if meta else ''
            fp = os.path.join(gfx_dir, f'frame_{ftype}{sfx}.png')
            render_frame_png(fp, ftype, fdir=fdir, meta=meta)
            frame_cache[ck] = fp
        return frame_cache[ck]

    trans_clips: dict[int, tuple[str, int]] = {}  # shot_i -> (mp4_path, d_frames)
    breakout_spans: list[tuple[int, int]] = []    # [f_start, f_end) spans where float_square breaks out
    for i in range(1, len(shots)):
        mt = mask_trans[i]
        if not mt:
            continue
        tr_type, d_m, tr_cfg = mt
        clip_a = shot_paths[i - 1]
        clip_b = shot_paths[i]
        is_slice = tr_type in ('slice_blinds', 'slice_bands', 'slice_chevron')
        prev_is_sq = (
            (vibe_frame == 'float_square' and str(shots[i - 1].get('frame') or '').strip() != 'none')
            or str(shots[i - 1].get('frame') or '').strip() == 'float_square'
        )
        want_breakout = bool(tr_cfg.get('breakout', is_slice and prev_is_sq))
        bg_frame_png = ''
        if want_breakout and is_slice:
            f_cut = f_of(shots[i]['t0'])
            breakout_spans.append((f_cut - d_m // 2, f_cut + d_m // 2))
            if prev_is_sq:
                bg_frame_png = _get_frame_png('float_square')
            # Ensure clip_b is full-bleed cover during the slice breakout so slices escape float_square.
            sh_b = shots[i]
            sk_b = str(sh_b.get('kind') or sh_b.get('type') or '').strip()
            fit_b = str(sh_b.get('fit') or vibe.get('default_fit') or 'cover')
            if sk_b in ('', 'video', 'photo') and fit_b != 'cover' and sh_b.get('src'):
                gn_b = sh_b.get('grade') or vibe['grade']
                b_len = max(1, f_of(sh_b['t1']) - f_of(sh_b['t0']))
                out_d_b = (mask_trans[i + 1][1] if mask_trans[i + 1] else dissolves[i + 1]) if i + 1 < len(shots) else 0
                tot_b_frames = b_len + (d_m // 2) + (out_d_b // 2)
                bh = hashlib.sha256(json.dumps({
                    'v': 6, 'b': sh_b, 'g': GRADES[gn_b], 'd': d_m, 'tot': tot_b_frames,
                }, sort_keys=True).encode()).hexdigest()[:8]
                bp_bleed = os.path.join(shots_dir, f"{sh_b['id']}_bleed_{bh}.mp4")
                if not (os.path.exists(bp_bleed) and os.path.getsize(bp_bleed) > 4000 and count_frames(bp_bleed) == d_m) or args.force:
                    sh_bc = dict(sh_b, fit='cover', entry_fx='none')
                    s_key = sh_b['src']
                    if s_key in p_by_key:
                        mot_b = str(sh_b.get('motion', 'zoom_in'))
                        if mot_b in ('zoom_in', 'zoom_out') and tot_b_frames > 1:
                            sh_bc['zoom'] = float(sh_b.get('zoom', 0.07)) * (d_m / max(1, tot_b_frames))
                        render_photo_shot(sh_bc, resolve_inside(norm_dir, p_by_key[s_key]['norm']), d_m, GRADES[gn_b], bp_bleed, work, fdir, head=d_m // 2)
                    elif s_key in v_by_key:
                        vi_b = v_by_key[s_key]
                        spd_b = (float(sh_b['se']) - float(sh_b['ss'])) / (b_len / FPS)
                        ss_adj_b = max(0.0, float(sh_b['ss']) - (d_m // 2) / FPS * spd_b)
                        se_adj_b = min(float(vi_b['dur']), float(sh_b['se']) + (out_d_b // 2) / FPS * spd_b)
                        act_src_b = max(0.05, se_adj_b - ss_adj_b)
                        pts_b = (tot_b_frames / FPS) / act_src_b
                        se_new = min(float(vi_b['dur']), ss_adj_b + (d_m / FPS) / max(1e-4, pts_b))
                        sh_bc['ss'], sh_bc['se'] = ss_adj_b, max(ss_adj_b + 0.05, se_new)
                        sr_b = bool(sh_b.get('smooth_retimes', edl.get('smooth_retimes', True)))
                        render_video_shot(sh_bc, resolve_inside(raw_dir, vi_b['name']), vi_b, 0, 0, d_m, GRADES[gn_b], bp_bleed, smooth_retimes=sr_b)
                clip_b = bp_bleed
        win_rect: tuple[int, int, int, int, str] | None = None
        if (
            tr_type == 'push_left'
            and vibe_frame == 'zine_cream'
            and str(shots[i - 1].get('frame') or '').strip() != 'none'
            and str(shots[i].get('frame') or '').strip() != 'none'
        ):
            win_rect = (56, 470, 968, 890, '#F5F0E6')
        th_key = hashlib.sha256(json.dumps({
            'v': 6, 'a': os.path.basename(clip_a), 'b': os.path.basename(clip_b),
            't': tr_type, 'd': d_m, 'c': tr_cfg, 'f': os.path.basename(bg_frame_png), 'wr': win_rect,
        }, sort_keys=True).encode()).hexdigest()[:10]
        tp_mp4 = os.path.join(shots_dir, f'tr_{i:02d}_{tr_type}_{th_key}.mp4')
        if not (os.path.exists(tp_mp4) and os.path.getsize(tp_mp4) > 2000 and count_frames(tp_mp4) == d_m) or args.force:
            render_mask_transition(clip_a, clip_b, d_m, tr_type, tr_cfg, tp_mp4, work, bg_frame_png=bg_frame_png, window_rect=win_rect)
        trans_clips[i] = (tp_mp4, d_m)
        print(f"  [TR] {shots[i - 1]['id']}->{shots[i]['id']}: {tr_type} ({d_m}f{' breakout' if want_breakout and is_slice else ''})")

    blocks: list[tuple[list[str], int, tuple[str, int] | None]] = []  # (paths, dissolve_in, (tr_mp4, d))
    cur_paths: list[str] = []
    cur_d = 0
    cur_tr: tuple[str, int] | None = None
    for i, sp in enumerate(shot_paths):
        if i > 0 and (dissolves[i] > 0 or i in trans_clips):
            blocks.append((cur_paths, cur_d, cur_tr))
            cur_paths = [sp]
            cur_d = dissolves[i]
            cur_tr = trans_clips.get(i)
        else:
            cur_paths.append(sp)
    blocks.append((cur_paths, cur_d, cur_tr))

    blk_files: list[tuple[str, int, int, tuple[str, int] | None]] = []
    for bi, (paths, din, tr_info) in enumerate(blocks):
        lst = os.path.join(work, 'work', f'blk_{bi}.txt')
        with open(lst, 'w') as f:
            for p in paths:
                f.write(f"file '{p}'\n")
        bp = os.path.join(work, 'work', f'blk_{bi}.mp4')
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', bp],
            check=True,
        )
        bf = count_frames(bp)
        blk_files.append((bp, bf, din, tr_info))
        tag_tr = f', mask_tr={tr_info[1]}f' if tr_info else ''
        print(f'  blk_{bi}: {bf}f (dissolve_in={din}f{tag_tr})')

    # 3) Graphics overlays in strict composite order:
    #    flashes -> frames -> title -> chapters -> end_card (then curtains -> ass in step 5).
    print('3) Rendering flashes, frames, titles, chapters, and subtitles...')
    overlays: list[tuple[str, float, float, float, float, float, str | None]] = []

    flash_cache: dict[str, str] = {}
    _tape_static_seeds = (98, 137, 211, 307, 409, 521, 631, 743)
    for fl_i, fl in enumerate(edl.get('flashes') or []):
        raw_c = fl.get('color')
        cname = str(raw_c if raw_c is not None else vibe.get('flash', 'none')).strip()
        if cname == 'none':
            if raw_c is None:
                die(
                    f"Flash at t={fl.get('t')} omitted 'color' while vibe {vibe_name!r} sets "
                    f"flash='none'. Choose from: {', '.join(FLASH_COLORS)}"
                )
            die(f"Unknown flash color {cname!r}. Options: {', '.join(FLASH_COLORS)}")
        if cname not in FLASH_COLORS:
            die(f"Unknown flash color {cname!r}. Options: {', '.join(FLASH_COLORS)}")
        ft = float(fl['t'])
        fdur = max(1.0 / FPS, float(fl.get('dur', 0.24)))
        alpha = max(0.0, min(1.0, float(fl.get('alpha', 0.75))))
        fts = max(0.0, ft - fdur * 0.45)
        fte = min(total_dur, ft + fdur * 0.55)
        if fte <= fts:
            continue
        if cname == 'tape_static':
            for si_t, sd_t in enumerate(_tape_static_seeds):
                ck_t = f'tape_static_{si_t}'
                if ck_t not in flash_cache:
                    fp_t = os.path.join(gfx_dir, f'flash_tape_static_{si_t}.png')
                    render_flash_png(fp_t, cname, seed=sd_t)
                    flash_cache[ck_t] = fp_t
            ff0 = max(0, f_of(fts))
            ff1 = min(total_frames, max(ff0 + 1, f_of(fte)))
            rise_d = max(1e-4, ft - fts)
            fall_d = max(1e-4, fte - ft)
            for fk in range(ff0, ff1):
                tk = (fk + 0.5) / FPS
                tri = ((tk - fts) / rise_d) if tk <= ft else ((fte - tk) / fall_d)
                ak = max(0.0, min(1.0, tri)) * alpha
                if ak < 0.01:
                    continue
                si_t = (fk + fl_i * 3) % len(_tape_static_seeds)
                overlays.append((
                    flash_cache[f'tape_static_{si_t}'], fk / FPS, (fk + 1) / FPS,
                    0.0, 0.0, ak, f'between(n,{fk},{fk})',
                ))
        else:
            if cname not in flash_cache:
                fp = os.path.join(gfx_dir, f'flash_{cname}.png')
                render_flash_png(fp, cname)
                flash_cache[cname] = fp
            overlays.append((
                flash_cache[cname], fts, fte,
                max(0.0, ft - fts), max(0.0, fte - ft), alpha, None,
            ))

    # Entry-FX PNG overlays (anamorphic_flare, shutter_frame) and prism_strip cut frames.
    fx_ov_cache: dict[str, str] = {}
    prism_strip_frames: list[int] = []
    for sh in shots:
        efx = str(sh.get('entry_fx') or 'none').strip()
        if efx in ('anamorphic_flare', 'shutter_frame'):
            if efx == 'anamorphic_flare':
                fl_col = str(sh.get('flare_color') or sh.get('fx_color') or vibe.get('flare_color') or '#FFB86C').strip()
                fl_a_raw = sh.get('flare_alpha') if sh.get('flare_alpha') is not None else (
                    sh.get('fx_alpha') if sh.get('fx_alpha') is not None else vibe.get('flare_alpha', 0.72)
                )
                fl_a = round(max(0.05, min(1.0, float(fl_a_raw))), 3)
                fx_ck = f'{efx}|{fl_col}|{fl_a}'
                if fx_ck not in fx_ov_cache:
                    sfx_fx = hashlib.sha256(fx_ck.encode()).hexdigest()[:6]
                    fp_fx = os.path.join(gfx_dir, f'fx_{efx}_{sfx_fx}.png')
                    _render_entry_fx_overlay_png(fp_fx, efx, fdir=fdir, color=fl_col, alpha=fl_a)
                    fx_ov_cache[fx_ck] = fp_fx
            else:
                fx_ck = efx
                if fx_ck not in fx_ov_cache:
                    fp_fx = os.path.join(gfx_dir, f'fx_{efx}.png')
                    _render_entry_fx_overlay_png(fp_fx, efx, fdir=fdir)
                    fx_ov_cache[fx_ck] = fp_fx
            sf0 = f_of(sh['t0'])
            if efx == 'anamorphic_flare':
                sf1 = min(total_frames, sf0 + 6)
                if sf1 > sf0:
                    overlays.append((fx_ov_cache[fx_ck], sf0 / FPS, sf1 / FPS, 0.02, 0.16, 0.90, f'between(n,{sf0},{sf1 - 1})'))
            else:
                sf1 = min(total_frames, sf0 + 3)
                if sf1 > sf0:
                    overlays.append((fx_ov_cache[fx_ck], sf0 / FPS, sf1 / FPS, 0.0, 0.07, 0.92, f'between(n,{sf0},{sf1 - 1})'))
        elif efx == 'prism_strip':
            sf0 = f_of(sh['t0'])
            if sf0 < total_frames:
                prism_strip_frames.append(sf0)

    _no_frame_kinds = (
        'knockout_text', 'print_stack', 'rewind_burst',
        'comic_freeze', 'comic_spread', 'dual_cam', 'live_bento', 'noir_diptych',
    )

    def _resolve_swatch_list(explicit_cols: Any, src_ref: Any, fallback_mp4: str = '', tag: str = 'g') -> list[str]:
        if isinstance(explicit_cols, (list, tuple)) and explicit_cols:
            out_c = [str(c).strip() for c in explicit_cols[:4] if str(c).strip()]
            for c in out_c:
                parse_hex_rgb(c, 'swatch_colors')
            if out_c:
                return out_c
        tmp_s = os.path.join(gfx_dir, f'_sw_{tag}.png')
        try:
            ref = str(src_ref or '').strip()
            if ref and (ref in v_by_key or ref in p_by_key):
                _extract_media_still({'src': ref}, v_by_key, p_by_key, raw_dir, norm_dir, tmp_s, max_dim=480)
                return _sample_swatch_colors(tmp_s, 4)
            if ref and os.path.isfile(ref):
                return _sample_swatch_colors(ref, 4)
            if fallback_mp4 and os.path.isfile(fallback_mp4):
                nf_m = max(1, count_frames(fallback_mp4))
                mid_f = nf_m // 2
                subprocess.run(
                    ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                     '-i', fallback_mp4, '-vf', f'select=eq(n\\,{mid_f}),crop=968:890:56:470,scale=180:-2,format=rgb24',
                     '-fps_mode', 'vfr', '-frames:v', '1', tmp_s],
                    check=True,
                )
                return _sample_swatch_colors(tmp_s, 4)
        finally:
            if os.path.exists(tmp_s):
                os.remove(tmp_s)
        return ['#B84A27', '#2F5D62', '#D4A373', '#2A2622']

    vf_live_bar = False
    vf_excluded: list[tuple[int, int]] = []
    if vibe_frame == 'aperture_scope' or any(sh.get('aperture') is not None for sh in shots):
        # Group consecutive shots sharing the same (aperture, kicker, counter, reprise) overlay.
        ap_runs: list[tuple[dict[str, Any], int, int]] = []
        for si, sh in enumerate(shots):
            sk = str(sh.get('kind') or sh.get('type') or '').strip()
            if sk in _no_frame_kinds or str(sh.get('frame') or '').strip() == 'none':
                continue
            if vibe_frame != 'aperture_scope' and sh.get('aperture') is None:
                continue
            ap = _normalize_aperture(sh.get('aperture'), str(vibe.get('default_aperture') or '2.39'))
            sc_meta = {
                'aperture': ap,
                'kicker': str(sh.get('kicker') or (vibe.get('aperture_kicker') if ap != 'full' else '') or ''),
                'counter': str(sh.get('counter') or ''),
                'reprise': str(sh.get('reprise') or ''),
            }
            if ap == 'full' and not any((sc_meta['kicker'], sc_meta['counter'], sc_meta['reprise'])):
                continue
            sf0, sf1 = f_of(sh['t0']), f_of(sh['t1'])
            if ap_runs and ap_runs[-1][0] == sc_meta and ap_runs[-1][2] == sf0:
                ap_runs[-1] = (sc_meta, ap_runs[-1][1], sf1)
            else:
                ap_runs.append((sc_meta, sf0, sf1))
        for sc_meta, sf0, sf1 in ap_runs:
            overlays.append((
                _get_frame_png('aperture_scope', sc_meta), sf0 / FPS, sf1 / FPS, 0.0, 0.0, 1.0,
                f'between(n,{sf0},{sf1 - 1})',
            ))
    elif vibe_frame == 'viewfinder_split':
        vf_cfg = edl.get('viewfinder') if isinstance(edl.get('viewfinder'), dict) else {}
        def_lbl = str(vf_cfg.get('label') or '').strip()
        if not def_lbl and isinstance(edl.get('title'), dict) and edl['title'].get('text'):
            first_ln = str(edl['title']['text']).split('\n')[0].strip()[:18]
            def_lbl = f'01 / {first_ln}' if first_ln else '01 / REEL'
        def_lbl = def_lbl or '01 / REEL'
        def_specs = str(vf_cfg.get('specs') or '24P · f/2.8')
        vf_runs: list[tuple[dict[str, Any], int, int]] = []
        for si, sh in enumerate(shots):
            sf0, sf1 = f_of(sh['t0']), f_of(sh['t1'])
            sk = str(sh.get('kind') or sh.get('type') or '').strip()
            if sk in _no_frame_kinds or str(sh.get('frame') or '').strip() == 'none':
                vf_excluded.append((sf0, sf1))
                continue
            lbl = str(sh.get('hud_label') or sh.get('viewfinder_label') or def_lbl)
            spc = str(sh.get('hud_specs') or def_specs)
            meta_v: dict[str, Any] = {'label': lbl, 'specs': spc}
            if vf_cfg.get('scrim') is not None:
                meta_v['scrim'] = vf_cfg['scrim']
            elif vibe.get('hud_scrim') is not None:
                meta_v['scrim'] = vibe['hud_scrim']
            if vf_runs and vf_runs[-1][0] == meta_v and vf_runs[-1][2] == sf0:
                vf_runs[-1] = (meta_v, vf_runs[-1][1], sf1)
            else:
                vf_runs.append((meta_v, sf0, sf1))
        for meta_v, sf0, sf1 in vf_runs:
            overlays.append((
                _get_frame_png('viewfinder_split', meta_v), sf0 / FPS, sf1 / FPS, 0.0, 0.0, 1.0,
                f'between(n,{sf0},{sf1 - 1})',
            ))
        vf_live_bar = bool(vf_cfg.get('progress_bar', True)) and bool(vf_runs)
    elif vibe_frame != 'none':
        excluded_f: list[tuple[int, int]] = []
        if vibe_frame == 'float_square':
            excluded_f.extend(breakout_spans)
        for sh in shots:
            sk = str(sh.get('kind') or sh.get('type') or '').strip()
            if sk in _no_frame_kinds or str(sh.get('frame') or '').strip() == 'none':
                excluded_f.append((f_of(sh['t0']), f_of(sh['t1'])))
        want_swatch = vibe_frame == 'zine_cream' and (
            bool(vibe.get('swatch_bar')) or bool(vibe.get('swatch_colors'))
            or any(bool(sh.get('swatch_bar')) or bool(sh.get('swatch_colors')) for sh in shots)
        )
        if want_swatch and not vibe.get('swatch_colors') and not (vibe.get('swatch_src') or vibe.get('cover_src') or edl.get('cover_src')):
            sw_runs: list[tuple[list[str] | None, int, int]] = []
            for si, sh in enumerate(shots):
                sf0, sf1 = f_of(sh['t0']), f_of(sh['t1'])
                sk = str(sh.get('kind') or sh.get('type') or '').strip()
                if sk in _no_frame_kinds or str(sh.get('frame') or '').strip() == 'none':
                    continue
                cols_s: list[str] | None = None
                if sh.get('swatch_colors') or sh.get('swatch_bar') is True or (vibe.get('swatch_bar') and sh.get('swatch_bar') is not False):
                    cols_s = _resolve_swatch_list(sh.get('swatch_colors'), sh.get('swatch_src'), fallback_mp4=shot_paths[si], tag=f's{si}')
                if sw_runs and sw_runs[-1][0] == cols_s and sw_runs[-1][2] == sf0:
                    sw_runs[-1] = (cols_s, sw_runs[-1][1], sf1)
                else:
                    sw_runs.append((cols_s, sf0, sf1))
            for cols_s, sf0, sf1 in sw_runs:
                fmeta_s = {'swatch_colors': cols_s} if cols_s else None
                overlays.append((
                    _get_frame_png('zine_cream', fmeta_s), sf0 / FPS, sf1 / FPS, 0.0, 0.0, 1.0,
                    f'between(n,{sf0},{sf1 - 1})',
                ))
        elif vibe_frame == 'camcorder_hud':
            ff_spans: list[tuple[int, int]] = []
            for ch_item in edl.get('chapters') or []:
                if str(ch_item.get('layout') or '').strip() == 'ff_badge':
                    a_ff = max(0, f_of(max(0.0, float(ch_item['t0']))))
                    b_ff = min(total_frames, f_of(min(total_dur, float(ch_item['t1']))))
                    if b_ff > a_ff:
                        ff_spans.append((a_ff, b_ff))
            if ff_spans:
                en_norm = _spans_to_enable_expr(total_frames, excluded_f + ff_spans)
                if en_norm:
                    overlays.append((_get_frame_png('camcorder_hud', None), 0.0, total_dur, 0.0, 0.0, 1.0, en_norm))
                ff_merged: list[tuple[int, int]] = []
                for a_ff, b_ff in sorted(ff_spans):
                    if ff_merged and a_ff <= ff_merged[-1][1]:
                        ff_merged[-1] = (ff_merged[-1][0], max(ff_merged[-1][1], b_ff))
                    else:
                        ff_merged.append((a_ff, b_ff))
                non_ff: list[tuple[int, int]] = []
                cur_ff = 0
                for a_ff, b_ff in ff_merged:
                    if a_ff > cur_ff:
                        non_ff.append((cur_ff, a_ff))
                    cur_ff = max(cur_ff, b_ff)
                if cur_ff < total_frames:
                    non_ff.append((cur_ff, total_frames))
                en_ff = _spans_to_enable_expr(total_frames, excluded_f + non_ff)
                if en_ff:
                    overlays.append((
                        _get_frame_png('camcorder_hud', {'hide_play': True}), 0.0, total_dur, 0.0, 0.0, 1.0, en_ff,
                    ))
            else:
                en_f = _spans_to_enable_expr(total_frames, excluded_f)
                if en_f:
                    overlays.append((_get_frame_png('camcorder_hud', None), 0.0, total_dur, 0.0, 0.0, 1.0, en_f))
        else:
            en_f = _spans_to_enable_expr(total_frames, excluded_f)
            if en_f:
                fmeta_g: dict[str, Any] | None = None
                if vibe_frame in ('letterbox_4x3', 'letterbox_16x9', 'neon_scope_169', 'letterpress_gate'):
                    fg: dict[str, Any] = {}
                    if vibe.get('matte_color'):
                        fg['matte_color'] = str(vibe['matte_color']).strip()
                    if vibe.get('matte_grain') is not None:
                        fg['matte_grain'] = vibe['matte_grain']
                    if vibe_frame == 'neon_scope_169':
                        for k_n in ('height', 'frame_height', 'aspect', 'frame_aspect'):
                            if vibe.get(k_n) is not None:
                                fg[k_n] = vibe[k_n]
                    fmeta_g = fg or None
                elif want_swatch:
                    g_ref = vibe.get('swatch_src') or vibe.get('cover_src') or edl.get('cover_src')
                    fmeta_g = {'swatch_colors': _resolve_swatch_list(vibe.get('swatch_colors'), g_ref, fallback_mp4=shot_paths[0] if shot_paths else '', tag='glob')}
                overlays.append((
                    _get_frame_png(vibe_frame, fmeta_g), 0.0, total_dur, 0.0, 0.0, 1.0, en_f,
                ))

    for fi_idx, fr in enumerate(edl.get('frames') or []):
        ftype = str(fr.get('type') or 'none').strip()
        if ftype not in FRAME_TYPES:
            die(f"frames[{fi_idx}] unknown type {ftype!r}. Options: {', '.join(FRAME_TYPES)}")
        if ftype == 'none':
            continue
        fr0 = max(0.0, float(fr['t0']))
        fr1 = min(total_dur, float(fr['t1']))
        if fr1 <= fr0:
            die(f'frames[{fi_idx}] must have t1 > t0 (got {fr.get("t0")}..{fr.get("t1")})')
        ff0, ff1 = f_of(fr0), max(f_of(fr0) + 1, min(total_frames, f_of(fr1)))
        def_fr_fade = 0.20 if ftype == 'film_gate_rounded' else 0.0
        ffi = float(fr.get('fade_in', def_fr_fade))
        ffo = float(fr.get('fade_out', def_fr_fade))
        fmeta = {
            k: fr[k]
            for k in (
                'aperture', 'kicker', 'counter', 'reprise', 'label', 'specs',
                'matte_color', 'matte_grain', 'height', 'frame_height', 'aspect', 'frame_aspect',
                'hide_play', 'scrim',
            )
            if k in fr
        }
        if ftype == 'zine_cream' and (fr.get('swatch_bar') or fr.get('swatch_colors')):
            fmeta['swatch_colors'] = _resolve_swatch_list(
                fr.get('swatch_colors'), fr.get('swatch_src') or fr.get('cover_src') or edl.get('cover_src'),
                fallback_mp4=shot_paths[0] if shot_paths else '', tag=f'fr{fi_idx}',
            )
        overlays.append((
            _get_frame_png(ftype, fmeta or None), ff0 / FPS, ff1 / FPS, ffi, ffo, 1.0,
            f'between(n,{ff0},{ff1 - 1})',
        ))

    # Optional credits overlay (side_scrim goes before titles/credits; scroll strip is composited in step 5).
    credits_plan: dict[str, Any] | None = None
    if isinstance(edl.get('credits'), dict):
        cc = edl['credits']
        ct0 = max(0.0, float(cc.get('t0', 0.0)))
        ct1 = min(total_dur, float(cc.get('t1', total_dur)))
        if ct1 > ct0:
            cr_assets = render_credits_assets(gfx_dir, cc, vibe, fdir)
            if cr_assets:
                cf0 = max(0, f_of(ct0))
                cf1 = max(cf0 + 1, min(total_frames, f_of(ct1)))
                cfi = float(cc.get('fade_in', 0.35))
                cfo = float(cc.get('fade_out', 0.45))
                sc_f1 = cf1
                sc_fo = cfo
                if cc.get('scrim_fade_out_t0') is not None:
                    sfo_t0 = max(cf0 / FPS, min(total_dur, float(cc['scrim_fade_out_t0'])))
                    sc_end_t = min(total_dur, sfo_t0 + max(1.0 / FPS, cfo))
                    sc_f1 = max(cf0 + 1, min(total_frames, f_of(sc_end_t)))
                    sc_fo = max(0.0, sc_f1 / FPS - sfo_t0)
                sc_en = f'between(n,{cf0},{sc_f1 - 1})'
                if cr_assets.get('scrim_png'):
                    overlays.append((cr_assets['scrim_png'], cf0 / FPS, sc_f1 / FPS, cfi, sc_fo, 1.0, sc_en))
                if cr_assets.get('rule_png'):
                    overlays.append((cr_assets['rule_png'], cf0 / FPS, sc_f1 / FPS, cfi, sc_fo, 1.0, sc_en))
                credits_plan = {**cr_assets, 't0': cf0 / FPS, 't1': cf1 / FPS, 'fade_in': cfi, 'fade_out': cfo}

    # Optional top-level blend_words (RGB exclusion in step 5, or solid_color alpha overlay here).
    blend_word_items: list[dict[str, Any]] = []
    for bwi, bw in enumerate(edl.get('blend_words') or []):
        if not isinstance(bw, dict):
            continue
        bt0 = max(0.0, float(bw['t0']))
        bt1 = min(total_dur, float(bw['t1']))
        if bt1 <= bt0:
            continue
        bf0, bf1 = f_of(bt0), max(f_of(bt0) + 1, min(total_frames, f_of(bt1)))
        bwp = os.path.join(gfx_dir, f'bw_{bwi:02d}.png')
        bw_cfg = {
            'layout': 'invert_word',
            'text': bw.get('text', ''),
            'font': bw.get('font') or 'ArchivoBlack-Regular.ttf',
            'size': bw.get('size', 152),
            'kerning': bw.get('kerning', -1),
            'y': bw.get('y', 960),
            'uppercase': bw.get('uppercase', True),
            'ink': bw.get('color') or '#F2E6D0',
        }
        if bw.get('solid_color'):
            bw_cfg['solid_color'] = bw['solid_color']
            render_title_png(bwp, bw_cfg, vibe, fdir, is_end=False)
            overlays.append((
                bwp, bf0 / FPS, bf1 / FPS,
                float(bw.get('fade_in', 0.0)), float(bw.get('fade_out', 0.0)), 1.0,
                f'between(n,{bf0},{bf1 - 1})',
            ))
        else:
            bmode = str(bw.get('mode') or 'exclusion').strip().lower()
            if bmode not in ('exclusion', 'difference', 'screen'):
                die(f'blend_words[{bwi}] unknown mode {bmode!r}. Options: exclusion, difference, screen')
            bop = max(0.0, min(1.0, float(bw.get('opacity', 0.90))))
            render_title_png(bwp, bw_cfg, vibe, fdir, is_end=False)
            # Flatten onto pure black RGB24 so exclusion(A, 0) == A outside glyph pixels.
            bw_flat = os.path.join(gfx_dir, f'bw_{bwi:02d}_blk.png')
            subprocess.run(
                ['magick', bwp, '-background', '#000000', '-alpha', 'remove', '-alpha', 'off', f'PNG24:{bw_flat}'],
                check=True,
            )
            blend_word_items.append({'png': bw_flat, 'f0': bf0, 'f1': bf1, 'mode': bmode, 'opacity': round(bop, 3)})

    title_cover_t: float | None = None
    if edl.get('title'):
        tc_obj = edl['title']
        tc_lay = str(tc_obj.get('layout') or vibe.get('title_layout', 'editorial')).strip()
        if tc_lay == 'invert_word' and str(tc_obj.get('blend') or '').strip().lower() in ('exclusion', 'difference', 'screen') and not tc_obj.get('solid_color'):
            tt0, tt1 = max(0.0, float(tc_obj['t0'])), min(total_dur, float(tc_obj['t1']))
            tf0, tf1 = f_of(tt0), max(f_of(tt0) + 1, min(total_frames, f_of(tt1)))
            tp = os.path.join(gfx_dir, 'title_main.png')
            render_title_png(tp, tc_obj, vibe, fdir, is_end=False)
            tp_blk = os.path.join(gfx_dir, 'title_main_blk.png')
            subprocess.run(
                ['magick', tp, '-background', '#000000', '-alpha', 'remove', '-alpha', 'off', f'PNG24:{tp_blk}'],
                check=True,
            )
            blend_word_items.append({
                'png': tp_blk, 'f0': tf0, 'f1': tf1,
                'mode': str(tc_obj['blend']).strip().lower(),
                'opacity': round(max(0.0, min(1.0, float(tc_obj.get('opacity', 0.90)))), 3),
            })
            title_cover_t = 0.5 * (tt0 + tt1)
        else:
            shot_starts = [f_of(sh['t0']) / FPS for sh in shots]
            auto_hide_list: list[tuple[float, float]] = []
            if (
                dive_windows_all
                and (tc_lay == 'print_stamp' or bool(tc_obj.get('auto_hide_on_dive')))
                and tc_obj.get('auto_hide_on_dive') is not False
            ):
                auto_hide_list.extend(dive_windows_all)
            if tc_lay == 'magazine_masthead':
                mh_runs: list[tuple[str, str, int, int]] = []
                for sh in shots:
                    sh_h = str(sh.get('header') or '').strip()
                    sh_k = str(sh.get('kicker') or '').strip()
                    if not sh_h and not sh_k:
                        continue
                    sf0, sf1 = f_of(sh['t0']), f_of(sh['t1'])
                    if mh_runs and mh_runs[-1][0] == sh_h and mh_runs[-1][1] == sh_k and mh_runs[-1][3] == sf0:
                        mh_runs[-1] = (sh_h, sh_k, mh_runs[-1][2], sf1)
                    else:
                        mh_runs.append((sh_h, sh_k, sf0, sf1))
                for mhi, (sh_h, sh_k, sf0, sf1) in enumerate(mh_runs):
                    auto_hide_list.append((sf0 / FPS, sf1 / FPS))
                    mhp = os.path.join(gfx_dir, f'title_mh_{mhi:02d}.png')
                    mh_cfg = dict(tc_obj)
                    if sh_h:
                        mh_cfg['text'] = sh_h
                        mh_cfg['header'] = sh_h
                    if sh_k:
                        mh_cfg['eyebrow'] = sh_k
                        mh_cfg['kicker'] = sh_k
                    render_title_png(mhp, mh_cfg, vibe, fdir, is_end=False)
                    overlays.append((mhp, sf0 / FPS, sf1 / FPS, 0.0, 0.0, 1.0, f'between(n,{sf0},{sf1 - 1})'))
            auto_hide = auto_hide_list or None
            t_ovs, title_cover_t = build_title_overlays(
                gfx_dir, tc_obj, vibe, fdir, total_dur,
                shot_starts=shot_starts, extra_hide_ranges=auto_hide,
            )
            overlays.extend(t_ovs)

    # Optional top-level thesis_caption (merged golden_memoir lower-third serif overlay).
    raw_thesis = edl.get('thesis_caption')
    thesis_list = raw_thesis if isinstance(raw_thesis, list) else ([raw_thesis] if isinstance(raw_thesis, dict) else [])
    for tci, tcc in enumerate(thesis_list):
        if not isinstance(tcc, dict):
            continue
        tt0 = max(0.0, float(tcc.get('t0', 0.0)))
        tt1 = min(total_dur, float(tcc.get('t1', total_dur)))
        if tt1 <= tt0:
            continue
        tcp = os.path.join(gfx_dir, f'thesis_{tci:02d}.png')
        render_thesis_caption_png(tcp, tcc, vibe, fdir)
        f_def = float(tcc.get('fade', 0.6))
        tfi = float(tcc['fade_in']) if tcc.get('fade_in') is not None else f_def
        tfo = float(tcc['fade_out']) if tcc.get('fade_out') is not None else f_def
        overlays.append((tcp, tt0, tt1, tfi, tfo, 1.0, None))

    for ci, ch in enumerate(edl.get('chapters') or []):
        cp = os.path.join(gfx_dir, f'ch_{ci:02d}.png')
        ch_layout = str(ch.get('layout') or vibe.get('chapter_layout', 'minimal')).strip()
        render_chapter_png(cp, ch, vibe, fdir)
        def_cfi, def_cfo = (0.28, 0.32) if ch_layout == 'minimal' else (0.0, 0.0)
        cfi = float(ch['fade_in']) if ch.get('fade_in') is not None else def_cfi
        cfo = float(ch['fade_out']) if ch.get('fade_out') is not None else def_cfo
        ct0 = max(0.0, float(ch['t0']))
        ct1 = min(total_dur, float(ch['t1']))
        if ct1 > ct0:
            overlays.append((cp, ct0, ct1, cfi, cfo, 1.0, None))

    if edl.get('end_card'):
        ec = edl['end_card']
        ec_layout = str(ec.get('layout') or 'editorial').strip()
        ep = os.path.join(gfx_dir, 'title_end.png')
        render_title_png(ep, ec, vibe, fdir, is_end=True)
        def_efi, def_efo = (0.55, 0.85) if ec_layout in ('editorial', 'noir_editorial', 'neon_glow') else (0.0, 0.0)
        efi = float(ec['fade_in']) if ec.get('fade_in') is not None else def_efi
        efo = float(ec['fade_out']) if ec.get('fade_out') is not None else def_efo
        et0 = max(0.0, float(ec['t0']))
        et1 = min(total_dur, float(ec['t1']))
        if et1 > et0:
            overlays.append((ep, et0, et1, efi, efo, 1.0, None))

    curtains_cfg: list[tuple[int, int, int, str]] = []
    for ci, c in enumerate(edl.get('curtains') or []):
        ct0, ct1 = float(c['t0']), float(c['t1'])
        if ct1 <= ct0:
            die(f'curtains[{ci}] must have t1 > t0 (got {ct0}..{ct1})')
        hold_f = max(0, int(c.get('hold_frames', 2)))
        mode = str(c.get('mode', 'close')).strip().lower()
        if mode not in ('close', 'open'):
            die(f"curtains[{ci}] unknown mode {mode!r}. Options: close, open")
        cf0 = max(0, f_of(ct0))
        cf1 = max(cf0 + 1, f_of(ct1))
        curtains_cfg.append((cf0, cf1, hold_f, mode))

    subs = edl.get('subtitles') or []
    sub_margin_v = int(edl.get('subtitle_margin_v', vibe.get('sub_margin_v', 500)))
    ass_path = ''
    if subs:
        ass_path = os.path.join(work, 'work', 'subs.ass')
        write_ass_subtitles(ass_path, subs, vibe, sub_margin_v=sub_margin_v, fdir=fdir)

    # 4) Sample-accurate 48 kHz stereo audio mix.
    print('4) Mixing 48kHz stereo audio...')
    n_samp = int(round(total_dur * SR))
    live_l = array.array('f', [0.0]) * n_samp
    live_r = array.array('f', [0.0]) * n_samp

    for st in edl.get('audio_stems') or []:
        src_key = st['src']
        if src_key in v_by_key:
            vi = v_by_key[src_key]
            if not vi.get('has_audio'):
                print(f"  WARN: skipping audio stem {src_key} (no audio stream)")
                continue
            sp = resolve_inside(raw_dir, vi['name'])
        else:
            sp = resolve_inside(raw_dir, src_key)
        ss = float(st['ss'])
        dur = float(st['dur'])
        ft = float(st['t0'])
        tgt = float(st.get('target_db', -20.0))
        eq_name = st.get('eq', 'voice')
        if eq_name not in AUDIO_EQ:
            die(f"Unknown audio eq preset {eq_name!r}. Options: {', '.join(AUDIO_EQ)}")
        fi = float(st.get('fade_in', 0.06))
        fo = float(st.get('fade_out', 0.08))
        max_g = float(st.get('max_gain_db', 14.0))
        af = f'atrim=start={ss:.4f}:duration={dur:.4f},asetpts=PTS-STARTPTS'
        if AUDIO_EQ[eq_name]:
            af += ',' + AUDIO_EQ[eq_name]
        if round(fi, 3) > 0:
            af += f',afade=t=in:st=0:d={fi:.3f}'
        if round(fo, 3) > 0:
            af += f',afade=t=out:st={max(0.0, dur - fo):.3f}:d={fo:.3f}'
        pcm = load_pcm_stereo(['-i', sp, '-vn', '-af', af])
        cur = rms_db_arr(pcm)
        gdb = min(max_g, tgt - cur)
        g = db_to_lin(gdb)
        start = int(round(ft * SR))
        nf = len(pcm) // 2
        for k in range(nf):
            di = start + k
            if 0 <= di < n_samp:
                live_l[di] += pcm[2 * k] * g
                live_r[di] += pcm[2 * k + 1] * g
        print(f"  + {st.get('label', src_key):20s} @{ft:5.2f}s ({dur:4.2f}s) {cur:5.1f}dB -> {gdb:+5.1f}dB")

    sfx_cache: dict[tuple[str, float], array.array] = {}
    for sx in edl.get('sfx') or []:
        stype = str(sx.get('type', '')).strip()
        if stype not in SFX_TYPES:
            die(f"Unknown sfx type {stype!r}. Options: {', '.join(SFX_TYPES)}")
        ft = float(sx['t0'])
        if stype == 'riser':
            req_dur = max(0.10, min(6.0, float(sx.get('dur', 0.9))))
            if ft <= 0.02:
                continue
            eff_dur = min(req_dur, ft) if ft < req_dur else req_dur
            eff_dur = max(0.10, eff_dur)
            start_s = max(0.0, ft - eff_dur)
            ck = (stype, round(eff_dur, 3))
            if ck not in sfx_cache:
                sfx_cache[ck] = synth_sfx(stype, dur=eff_dur)
        elif stype == 'rewind_whoosh':
            eff_dur = max(0.15, min(6.0, float(sx.get('dur', 0.85))))
            start_s = max(0.0, ft)
            ck = (stype, round(eff_dur, 3))
            if ck not in sfx_cache:
                sfx_cache[ck] = synth_sfx(stype, dur=eff_dur)
        else:
            start_s = max(0.0, ft)
            ck = (stype, 0.0)
            if ck not in sfx_cache:
                sfx_cache[ck] = synth_sfx(stype)
        pcm = sfx_cache[ck]
        tgt = float(sx.get('db', -16.0))
        cur = rms_db_arr(pcm)
        peak = max((abs(v) for v in pcm), default=1e-7)
        g = db_to_lin(tgt - cur)
        max_peak_lin = db_to_lin(min(-1.0, tgt + 9.0))
        if peak * g > max_peak_lin:
            g = max_peak_lin / max(peak, 1e-7)
        start = int(round(start_s * SR))
        nf = len(pcm) // 2
        for k in range(nf):
            di = start + k
            if 0 <= di < n_samp:
                live_l[di] += pcm[2 * k] * g
                live_r[di] += pcm[2 * k + 1] * g
        at_lbl = f'peak@{ft:5.2f}s' if stype == 'riser' else f'@{ft:5.2f}s'
        print(f'  + sfx:{stype:16s} {at_lbl} ({nf / SR:4.2f}s) target={tgt:5.1f}dB')

    mix_l = array.array('f', live_l)
    mix_r = array.array('f', live_r)
    mcfg = edl.get('music')
    if mcfg:
        mpath = os.path.realpath(mcfg['path'])
        if not os.path.isfile(mpath):
            die(f'Music file not found: {mpath}')
        m_off = float(mcfg.get('offset', 0.0))
        m_ss = float(mcfg.get('src_start', 0.0))
        tail_from = mcfg.get('reverb_tail_from')
        m_pre = os.path.join(work, 'work', 'music_pre.wav')
        if tail_from is not None:
            tf = float(tail_from)
            delay_ms = int(round(tf * 1000))
            mfc = (
                f'[0:a]atrim=start={m_ss:.4f},asetpts=PTS-STARTPTS,'
                'aresample=48000,aformat=channel_layouts=stereo,apad=pad_dur=5.0,asplit=2[dry][w0];'
                f'[w0]atrim={tf:.3f}:{tf + 12.0:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=2.2,'
                'aecho=0.85:0.82:210|440|710|1050|1420|1850:0.42|0.36|0.30|0.24|0.18|0.13,'
                f'lowpass=f=3600,highpass=f=110,volume=1.3,adelay={delay_ms}|{delay_ms}[wet];'
                f'[dry][wet]amix=inputs=2:duration=first:normalize=0,atrim=0:{total_dur + 2.0:.3f}[out]'
            )
        else:
            mfc = (
                f'[0:a]atrim=start={m_ss:.4f},asetpts=PTS-STARTPTS,'
                f'aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total_dur + 2.0:.3f}[out]'
            )
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-i', mpath, '-filter_complex', mfc, '-map', '[out]', '-c:a', 'pcm_f32le', m_pre],
            check=True,
        )
        mpcm = load_pcm_stereo(['-i', m_pre])
        env_pts = mcfg.get('envelope') or [[0.0, -5.0], [total_dur, -5.0]]
        m_off_s = int(round(m_off * SR))
        m_frames = len(mpcm) // 2
        fi_m = int(round(0.025 * SR)) if m_off > 0.0 else 0
        blk = 256
        for b0 in range(max(0, m_off_s), n_samp, blk):
            b1 = min(b0 + blk, n_samp)
            g0 = db_to_lin(eval_env(b0 / SR, env_pts))
            g1 = db_to_lin(eval_env(b1 / SR, env_pts))
            dg = (g1 - g0) / max(b1 - b0, 1)
            g = g0
            for idx in range(b0, b1):
                mi = idx - m_off_s
                if mi >= m_frames:
                    break
                gm = g * (0.5 * (1.0 - math.cos(math.pi * mi / fi_m))) if (fi_m > 0 and mi < fi_m) else g
                mix_l[idx] += mpcm[2 * mi] * gm
                mix_r[idx] += mpcm[2 * mi + 1] * gm
                g += dg

    target_lufs = float(edl.get('target_lufs', vibe['target_lufs']))
    aud_fi = 0.05 if loop_mode else 0.04
    aud_fo = 0.05 if loop_mode else float(edl.get('fade_out', 1.15))
    fo_curve = str(edl.get('fade_out_curve') or 'hsin').strip()
    master_wav = write_master_wav(
        mix_l, mix_r, work, 'mix', total_dur, target_lufs, aud_fo,
        fade_in=aud_fi, fade_out_curve=fo_curve,
    )

    # 5) Final composite + vertical 9:16 H.264 encode.
    print('5) Encoding final 1080x1920 @ 30fps CFR Reel...')
    inputs: list[str] = []
    for bp, _, _, _ in blk_files:
        inputs += ['-i', bp]
    aud_idx = len(blk_files)
    inputs += ['-i', master_wav]
    sl_idx: int | None = None
    sl_alpha = max(0.0, min(0.25, float(vibe.get('scanlines') or 0.0)))
    if sl_alpha > 0.0:
        sl_png = os.path.join(gfx_dir, 'scanlines.png')
        if not os.path.isfile(sl_png) or os.path.getsize(sl_png) == 0:
            render_scanlines_png(sl_png)
        sl_idx = len(inputs) // 2
        inputs += ['-i', sl_png]
    ov_base = len(inputs) // 2
    for op, *_ in overlays:
        inputs += ['-i', op]
    tr_in_idx: dict[int, int] = {}
    for bi, (_, _, _, tr_info) in enumerate(blk_files):
        if tr_info:
            tr_in_idx[bi] = len(inputs) // 2
            inputs += ['-i', tr_info[0]]
    cr_strip_idx = cr_mask_idx = -1
    if credits_plan:
        cr_strip_idx = len(inputs) // 2
        inputs += ['-i', credits_plan['strip_png']]
        cr_mask_idx = len(inputs) // 2
        inputs += ['-i', credits_plan['mask_png']]
    bw_in_base = len(inputs) // 2
    for bwi_item in blend_word_items:
        inputs += ['-i', bwi_item['png']]

    fc_parts: list[str] = []
    for bi in range(len(blk_files)):
        fc_parts.append(f'[{bi}:v]fps={FPS},settb=1/{FPS},setpts=PTS-STARTPTS[vb{bi}]')
    cur_v = 'vb0'
    acc_frames = blk_files[0][1]
    for bi in range(1, len(blk_files)):
        _, bf, din, tr_info = blk_files[bi]
        nxt = f'vx{bi}'
        if tr_info:
            _, d_m = tr_info
            ti = tr_in_idx[bi]
            fc_parts.append(f'[{cur_v}]trim=end_frame={acc_frames - d_m},setpts=PTS-STARTPTS[vpre{bi}]')
            fc_parts.append(f'[{ti}:v]fps={FPS},settb=1/{FPS},setpts=PTS-STARTPTS,trim=end_frame={d_m}[vtr{bi}]')
            fc_parts.append(f'[vb{bi}]trim=start_frame={d_m},setpts=PTS-STARTPTS[vpost{bi}]')
            fc_parts.append(
                f'[vpre{bi}][vtr{bi}][vpost{bi}]concat=n=3:v=1:a=0,settb=1/{FPS},setpts=N/{FPS}/TB[{nxt}]'
            )
            acc_frames = acc_frames + bf - d_m
        else:
            off = (acc_frames - din) / FPS
            dd = din / FPS
            fc_parts.append(f'[{cur_v}][vb{bi}]xfade=transition=fade:duration={dd:.6f}:offset={off:.6f}[{nxt}]')
            acc_frames = acc_frames + bf - din
        cur_v = nxt

    fc_parts.extend(
        build_tex_filter(cur_v, 'vg', vibe, include_fps=True, scanlines_idx=sl_idx, n_frames=total_frames)
    )
    cur_v = 'vg'

    # Optional prism_strip vertical glass-refraction slice sweeps at marked shot cuts.
    for pi_fx, pf0 in enumerate(prism_strip_frames):
        pf1 = min(total_frames - 1, pf0 + 5)
        if pf1 <= pf0:
            continue
        en_p = f'between(n,{pf0},{pf1})'
        xp = f'round(-180+1260*clip((floor(t*{FPS}+0.5)-{pf0})/5,0,1))'
        fc_parts.append(f'[{cur_v}]split=2[ps_a{pi_fx}][ps_b{pi_fx}]')
        fc_parts.append(
            f"[ps_b{pi_fx}]crop=180:{OUT_H}:x='clip({xp}+36,0,{OUT_W - 180})':y=0,"
            f"chromashift=cbh=-16:crh=16:edge=smear:enable='{en_p}',"
            f"eq=brightness=0.10:saturation=1.18:enable='{en_p}',"
            f"drawbox=x=0:y=0:w=3:h=ih:color=white@0.65:t=fill:enable='{en_p}',"
            f"drawbox=x=177:y=0:w=3:h=ih:color=0x00F0FF@0.55:t=fill:enable='{en_p}'[ps_s{pi_fx}]"
        )
        fc_parts.append(
            f"[ps_a{pi_fx}][ps_s{pi_fx}]overlay=x='{xp}':y=0:eof_action=pass:enable='{en_p}'[ps_o{pi_fx}]"
        )
        cur_v = f'ps_o{pi_fx}'

    for oi, (_, ts, te, fi, fo, ma, en_expr) in enumerate(overlays):
        f0_ov = max(0, f_of(ts))
        f1_ov = max(f0_ov + 1, f_of(te))
        dur = max(1.0 / FPS, te - ts)
        n_ov = max(1, (f1_ov - f0_ov) + 2)
        lbl, nxt = f'ov{oi}', f'vm{oi}'
        # Single-decode PNG loop filter avoids re-decoding PNGs and guarantees finite EOF.
        ov_ops = [
            'format=rgba',
            f'loop=loop={n_ov}:size=1:start=0',
            f'settb=1/{FPS}',
            f'setpts=N/{FPS}/TB',
        ]
        # Guard d > 0: FFmpeg 9 treats fade d=0 as default nb_frames=25.
        if round(fi, 4) > 0:
            ov_ops.append(f'fade=t=in:st=0:d={fi:.4f}:alpha=1')
        if round(fo, 4) > 0:
            ov_ops.append(f'fade=t=out:st={max(0.0, dur - fo):.4f}:d={fo:.4f}:alpha=1')
        if ma < 0.999:
            ov_ops.append(f'colorchannelmixer=aa={ma:.3f}')
        if en_expr is not None:
            ov_ops.append(f'setpts=PTS+{f0_ov}/{FPS}/TB')
            enable_s = en_expr
        else:
            ov_ops.append(f'setpts=PTS+{ts:.4f}/TB')
            enable_s = f'between(t,{ts:.4f},{te:.4f})'
        fc_parts.append(f"[{ov_base + oi}:v]{','.join(ov_ops)}[{lbl}]")
        fc_parts.append(
            f"[{cur_v}][{lbl}]overlay=0:0:eof_action=pass:enable='{enable_s}'[{nxt}]"
        )
        cur_v = nxt

    # Optional RGB exclusion/difference/screen blend_words (batch per (mode, opacity); zero shift outside active frames).
    if blend_word_items:
        bw_groups: dict[tuple[str, float], list[tuple[int, dict[str, Any]]]] = {}
        for idx_bw, item_bw in enumerate(blend_word_items):
            bw_groups.setdefault((item_bw['mode'], item_bw['opacity']), []).append((idx_bw, item_bw))
        for gi, ((bmode, bop), members) in enumerate(bw_groups.items()):
            f_min = min(m['f0'] for _, m in members)
            f_max = max(m['f1'] for _, m in members)
            n_g = max(1, (f_max - f_min) + 2)
            fc_parts.append(
                f'color=c=black:s={OUT_W}x{OUT_H}:r={FPS}:d={n_g / FPS:.4f},format=rgb24,'
                f'settb=1/{FPS},setpts=(N+{f_min})/{FPS}/TB[bwb{gi}_0]'
            )
            cur_b = f'bwb{gi}_0'
            en_parts: list[str] = []
            for mi, (idx_bw, m) in enumerate(members, 1):
                nm = max(1, (m['f1'] - m['f0']) + 2)
                fc_parts.append(
                    f'[{bw_in_base + idx_bw}:v]format=rgb24,loop=loop={nm}:size=1:start=0,'
                    f'settb=1/{FPS},setpts=(N+{m["f0"]})/{FPS}/TB[bwi{gi}_{mi}]'
                )
                fc_parts.append(
                    f"[{cur_b}][bwi{gi}_{mi}]overlay=0:0:eof_action=pass:enable='between(n,{m['f0'] - f_min},{m['f1'] - f_min - 1})'[bwb{gi}_{mi}]"
                )
                cur_b = f'bwb{gi}_{mi}'
                en_parts.append(f"between(n,{m['f0']},{m['f1'] - 1})")
            en_all = '+'.join(en_parts)
            fc_parts.append(f'[{cur_v}]split=2[bvs{gi}a][bvs{gi}b]')
            fc_parts.append(
                f'[bvs{gi}b]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=gbrp[bvg{gi}]'
            )
            fc_parts.append(f'[{cur_b}]format=gbrp[btg{gi}]')
            fc_parts.append(
                f"[bvg{gi}][btg{gi}]blend=all_mode={bmode}:all_opacity={bop:.3f}:eof_action=pass:enable='{en_all}',"
                f'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p[bvr{gi}]'
            )
            fc_parts.append(f"[bvs{gi}a][bvr{gi}]overlay=0:0:eof_action=pass:enable='{en_all}'[vbm{gi}]")
            cur_v = f'vbm{gi}'

    # Optional scrolling movie/epilogue credits crawl with top/bottom alpha feather (uses floor(t*FPS+0.5)).
    if credits_plan:
        cf0 = max(0, f_of(credits_plan['t0']))
        cf1 = max(cf0 + 1, min(total_frames, f_of(credits_plan['t1'])))
        n_cr = (cf1 - cf0) + 2
        span_cr = max(1, (cf1 - cf0) - 1)
        wx, wy = credits_plan['win_x'], credits_plan['win_y']
        ww, wh = credits_plan['win_w'], credits_plan['win_h']
        sh_cr = credits_plan['strip_h']
        cdur = max(1.0 / FPS, (cf1 - cf0) / FPS)
        prog_cr = f'clip((floor(t*{FPS}+0.5)-{cf0})/{span_cr},0,1)'
        cr_ss = 4 if max(sh_cr, wh) * 4 <= 16000 else 2
        fc_parts.append(
            f'[{cr_strip_idx}:v]format=rgba,scale={ww}:{sh_cr * cr_ss}:flags=lanczos,'
            f'loop=loop={n_cr}:size=1:start=0,'
            f'settb=1/{FPS},setpts=(N+{cf0})/{FPS}/TB[crs_ss]'
        )
        fc_parts.append(
            f'color=c=black@0.0:s={ww}x{wh * cr_ss}:r={FPS}:d={n_cr / FPS:.4f},format=rgba,'
            f'settb=1/{FPS},setpts=(N+{cf0})/{FPS}/TB[crb_ss]'
        )
        fc_parts.append(
            f"[crb_ss][crs_ss]overlay=x=0:y='{wh * cr_ss}-round({(wh + sh_cr) * cr_ss}*{prog_cr})':eof_action=pass,"
            f'scale={ww}:{wh}:flags=lanczos,split=2[crw_rgb][crw_a]'
        )
        fc_parts.append('[crw_a]alphaextract[cra]')
        fc_parts.append(
            f'[{cr_mask_idx}:v]format=gray,loop=loop={n_cr}:size=1:start=0,'
            f'settb=1/{FPS},setpts=(N+{cf0})/{FPS}/TB[crm]'
        )
        fc_parts.append("[cra][crm]lut2=c0='x*y/255'[cra_f]")
        cr_fin_ops = []
        if round(credits_plan['fade_in'], 4) > 0:
            cr_fin_ops.append(f"fade=t=in:st={cf0 / FPS:.4f}:d={credits_plan['fade_in']:.4f}:alpha=1")
        if round(credits_plan['fade_out'], 4) > 0:
            cr_fin_ops.append(f"fade=t=out:st={max(cf0 / FPS, cf1 / FPS - credits_plan['fade_out']):.4f}:d={credits_plan['fade_out']:.4f}:alpha=1")
        cr_tail = (',' + ','.join(cr_fin_ops)) if cr_fin_ops else ''
        fc_parts.append(f'[crw_rgb][cra_f]alphamerge{cr_tail}[cr_fin]')
        fc_parts.append(
            f"[{cur_v}][cr_fin]overlay=x={wx}:y={wy}:eof_action=pass:enable='between(n,{cf0},{cf1 - 1})'[vcr]"
        )
        cur_v = 'vcr'

    # Optional live animated progress bar fill for viewfinder_split HUD (x=72..880, y=1427, 2px tall).
    if vf_live_bar:
        en_vb = _spans_to_enable_expr(total_frames, vf_excluded)
        if en_vb:
            bw_bar = 808
            n_vb = total_frames + 2
            span_vb = max(1, total_frames - 1)
            fc_parts.append(
                f'color=c=black@0.0:s={bw_bar}x4:r={FPS}:d={n_vb / FPS:.4f},format=rgba,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB[vbb]'
            )
            fc_parts.append(
                f'color=c=0xF2A93B:s={bw_bar}x4:r={FPS}:d={n_vb / FPS:.4f},format=rgba,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB[vbf]'
            )
            fc_parts.append(
                f"[vbb][vbf]overlay=x='-{bw_bar}+round({bw_bar}*clip(floor(t*{FPS}+0.5)/{span_vb},0,1))':y=0:eof_action=pass[vbp]"
            )
            fc_parts.append(
                f"[{cur_v}][vbp]overlay=x=72:y=1418:eof_action=pass:enable='{en_vb}'[vbar]"
            )
            cur_v = 'vbar'

    # Optional running analog tape camcorder timecode (AFTER HUD/overlays, BEFORE curtains & fade_out).
    if bool(vibe.get('timecode', False)):
        tc_font = pick_font(fdir, 'VT323-Regular.ttf')
        tc_start = str(vibe.get('timecode_start') or '00:00:00:00').strip()
        if not re.fullmatch(r'\d{2}:\d{2}:\d{2}:\d{2}', tc_start):
            die(f"Invalid style.timecode_start {tc_start!r}; expected HH:MM:SS:FF")
        tc_esc = tc_start.replace(':', '\\:')
        fc_parts.append(
            f"[{cur_v}]drawtext=fontfile='{esc_filter_path(tc_font)}':"
            f"timecode='{tc_esc}':rate={FPS}:fontsize=64:fontcolor=#F6F5EE:"
            f"borderw=3:bordercolor=black@0.92:shadowcolor=black@0.88:shadowx=2:shadowy=2:x=82:y=1288[vtc]"
        )
        cur_v = 'vtc'

    # Animated closing/opening black letterbox curtains (AFTER title/chapters, BEFORE ass).
    # Use floor(t*FPS+0.5) inside overlay y= because FFmpeg vf_overlay increments VAR_N early.
    for ci, (cf0, cf1, hold_f, mode) in enumerate(curtains_cfg):
        if mode == 'close':
            f_end = min(total_frames - 1, cf1 + hold_f - 1)
            span = max(1, cf1 - cf0)
            prog = f'clip((floor(t*{FPS}+0.5)-{cf0})/{span},0,1)'
        else:
            f_end = min(total_frames - 1, cf1 - 1)
            open_f0 = cf0 + hold_f
            span = max(1, cf1 - open_f0 + 1)
            prog = f'(1-clip((floor(t*{FPS}+0.5)-{open_f0 - 1})/{span},0,1))'
        if f_end < cf0:
            continue
        n_c = (f_end - cf0) + 3
        fc_parts.append(
            f'color=c=black:s={OUT_W}x{OUT_H // 2}:r={FPS}:d={n_c / FPS:.4f},'
            'format=yuv420p,'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            f'settb=1/{FPS},setpts=N+{cf0},split=2[ct{ci}][cb{ci}]'
        )
        m1, m2 = f'vc{ci}a', f'vc{ci}b'
        fc_parts.append(
            f"[{cur_v}][ct{ci}]overlay=x=0:y='-h+round(h*{prog})':"
            f"eof_action=pass:enable='between(n,{cf0},{f_end})'[{m1}]"
        )
        fc_parts.append(
            f"[{m1}][cb{ci}]overlay=x=0:y='H-round(h*{prog})':"
            f"eof_action=pass:enable='between(n,{cf0},{f_end})'[{m2}]"
        )
        cur_v = m2

    if ass_path:
        fc_parts.append(f"[{cur_v}]ass='{esc_filter_path(ass_path)}':fontsdir='{esc_filter_path(fdir)}'[vass]")
        cur_v = 'vass'

    # Optional fast outro: 'luma_erode' luminance-threshold fade to matte (2x2 geq ramp + lut2 + maskedmerge).
    outro_raw = edl.get('outro') if edl.get('outro') is not None else shots[-1].get('outro')
    outro_type = ''
    outro_cfg: dict[str, Any] = {}
    if isinstance(outro_raw, str):
        outro_type = outro_raw.strip().lower()
    elif isinstance(outro_raw, dict):
        outro_type = str(outro_raw.get('type') or outro_raw.get('mode') or '').strip().lower()
        outro_cfg = dict(outro_raw)
    if outro_type and outro_type not in OUTRO_TYPES:
        die(f"Unknown outro {outro_type!r}. Options: {', '.join(OUTRO_TYPES)}")
    er_st_active: float | None = None
    if outro_type == 'luma_erode' and not loop_mode:
        er_dur = max(0.20, min(total_dur, float(outro_cfg.get('dur', 1.1))))
        er_col = str(outro_cfg.get('color') or vibe.get('matte_color') or '#0D0C0F').strip()
        parse_hex_rgb(er_col, 'outro.color')
        er_f = max(8.0, min(120.0, float(outro_cfg.get('feather', 44.0))))
        er_blur = max(0.0, float(outro_cfg.get('blur', 2.5)))
        er_st = max(0.0, total_dur - er_dur)
        er_st_active = er_st
        er_end_t = max(er_st + 1.0 / FPS, (total_frames - 1) / FPS)
        er_span = max(1.0 / FPS, er_end_t - er_st)
        er_ff = '0x' + er_col[1:]
        fc_parts.append(f'[{cur_v}]split=2[ers_a][ers_y]')
        fc_parts.append(
            f'color=c={er_ff}:s={OUT_W}x{OUT_H}:r={FPS}:d={(total_frames + 2) / FPS:.4f},'
            'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
            f'settb=1/{FPS},setpts=N[er_mt]'
        )
        fc_parts.append(
            f'color=c=black:s=2x2:r={FPS}:d={(total_frames + 2) / FPS:.4f},format=gray,'
            f'settb=1/{FPS},setpts=N,'
            f"geq=lum='round(255*clip((T-{er_st:.6f})/{er_span:.6f},0,1))',"
            f'scale={OUT_W}:{OUT_H}:flags=neighbor,format=gray[er_thr]'
        )
        blur_s = f',gblur=sigma={er_blur:.2f}' if er_blur > 0.0 else ''
        fc_parts.append(f'[ers_y]extractplanes=y{blur_s}[er_yy]')
        # Full 0..255 normalization so super-white (Y>235) bokeh erodes completely to matte on the final frame.
        span_t = 255.0 + 2.0 * er_f
        fc_parts.append(
            f"[er_yy][er_thr]lut2=c0='clip(((y*{span_t:.2f}/255-{er_f:.2f})-x)*255/{er_f:.2f},0,255)',"
            'split=2[er_my][er_my2]'
        )
        fc_parts.append(f'[er_my2]scale={OUT_W // 2}:{OUT_H // 2}:flags=fast_bilinear,split=2[er_mu][er_mv]')
        fc_parts.append('[er_my][er_mu][er_mv]mergeplanes=0x001020:yuv420p[er_msk]')
        fc_parts.append(
            f"[ers_a][er_mt][er_msk]maskedmerge=planes=7:enable='gte(t,{max(0.0, er_st - 0.001):.6f})',format=yuv420p[verode]"
        )
        cur_v = 'verode'

    tail_ops = []
    if edl.get('deband', True) is not False:
        tail_ops.append('deband=1thr=0.02:2thr=0.02:3thr=0.02:blur=1')
    has_pstack_any = any(str(s.get('kind') or s.get('type') or '').strip() == 'print_stack' for s in shots)
    if (
        (
            vibe_frame in ('letterbox_4x3', 'letterbox_16x9', 'neon_scope_169', 'letterpress_gate', 'epilogue_matte')
            or has_pstack_any
        )
        and vibe.get('matte_grain') != 0
        and vibe.get('matte_grain') is not False
    ):
        # Run AFTER deband so deband does not wipe the micro-grain; stop before luma_erode/fade_out so final black hits Y=16.
        mg_en = f":enable='lt(t,{er_st_active:.6f})'" if er_st_active is not None else ''
        tail_ops.append(f'noise=c0s=2:c0f=t+u{mg_en}')
    vid_fi = 0.0 if loop_mode else float(edl.get('fade_in', 0.08))
    if outro_type == 'luma_erode' and edl.get('fade_out') is None:
        vid_fo = 0.0
    else:
        vid_fo = 0.0 if loop_mode else float(edl.get('fade_out', 1.05))
    fo_col_raw = str(edl.get('fade_out_color') or vibe.get('fade_out_color') or '').strip()
    fo_col_s = ''
    if fo_col_raw:
        parse_hex_rgb(fo_col_raw, 'fade_out_color')
        fo_col_s = f':color=0x{fo_col_raw[1:]}'
    if round(vid_fi, 4) > 0:
        tail_ops.append(f'fade=t=in:st=0:d={vid_fi:.4f}')
    if round(vid_fo, 4) > 0:
        # Subtract 1 frame from d so FFmpeg's fade=out lands on exact TV black (Y=16) on the final frame.
        fo_d = max(1e-4, vid_fo - 1.0 / FPS)
        fo_st = max(0.0, (total_frames - 1) / FPS - fo_d)
        tail_ops.append(f'fade=t=out:st={fo_st:.6f}:d={fo_d:.6f}{fo_col_s}')
    tail_ops += [
        'scale=in_range=tv:out_range=tv:out_color_matrix=bt709',
        'format=yuv420p',
        'limiter=min=16:max=235:planes=1',
        'limiter=min=16:max=240:planes=6',
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
    ]
    fc_parts.append(f"[{cur_v}]{','.join(tail_ops)}[vout]")

    final_mp4 = os.path.join(out_dir, f'{slug}_reel.mp4')
    cur_crf = int(edl['crf']) if edl.get('crf') is not None else 17
    if edl.get('maxrate') is not None:
        cur_mr = _parse_bitrate_mbps(edl['maxrate'], 14.0)
    elif edl.get('target_mb') is not None:
        cur_mr = max(2.0, (float(edl['target_mb']) * 8.0) / max(1.0, total_dur) - 0.32)
    else:
        cur_mr = 14.0
    if edl.get('bufsize') is not None:
        cur_buf = _parse_bitrate_mbps(edl['bufsize'], cur_mr * 2.0)
    else:
        cur_buf = cur_mr * 2.0
    enc_threads = str(min(8, os.cpu_count() or 4))
    cap_mb = float(edl['max_mb']) if edl.get('max_mb') is not None else float(getattr(args, 'max_mb', 29.2))
    fc_joined = ';'.join(fc_parts)
    x264_params = 'aq-mode=3:aq-strength=0.85:qcomp=0.65:b-adapt=2:rc-lookahead=60:me=umh'
    for attempt in range(1, 5):
        mr_s = _fmt_bitrate_m(cur_mr)
        buf_s = _fmt_bitrate_m(cur_buf)
        subprocess.run(
            [
                'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                '-reinit_filter', '0',
                *inputs, '-filter_complex', fc_joined,
                '-map', '[vout]', '-map', f'{aud_idx}:a',
                '-r', str(FPS), '-fps_mode', 'cfr',
                '-frames:v', str(total_frames), '-t', f'{total_dur:.4f}',
                '-c:v', 'libx264', '-preset', args.preset, '-crf', str(cur_crf),
                '-maxrate', mr_s, '-bufsize', buf_s,
                '-threads', enc_threads,
                '-x264-params', x264_params,
                '-g', '60', '-flags', '+cgop', '-tune', 'film',
                '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p',
                '-color_range', 'tv', '-colorspace', 'bt709',
                '-color_primaries', 'bt709', '-color_trc', 'bt709',
                '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR), '-ac', '2',
                '-movflags', '+faststart', final_mp4,
            ],
            env=font_env(fdir),
            check=True,
        )
        sz_mb = os.path.getsize(final_mp4) / 1e6
        if cap_mb <= 0.0 or sz_mb <= cap_mb or attempt == 4:
            if cap_mb > 0.0 and sz_mb > cap_mb:
                print(f'  WARN: final MP4 {sz_mb:.2f} MB still exceeds cap {cap_mb:.2f} MB after {attempt} attempts')
            break
        ratio = max(0.55, (cap_mb - 0.6) / sz_mb)
        next_mr = max(2.0, cur_mr * ratio)
        next_buf = max(2.5, next_mr * 1.5)
        next_crf = min(26, cur_crf + 1)
        print(
            f'  WARN: encode attempt {attempt} was {sz_mb:.2f} MB (> {cap_mb:.2f} MB cap); '
            f're-encoding with crf={next_crf} maxrate={_fmt_bitrate_m(next_mr)} bufsize={_fmt_bitrate_m(next_buf)}'
        )
        cur_mr, cur_buf, cur_crf = next_mr, next_buf, next_crf
    out_mbps = (os.path.getsize(final_mp4) * 8.0) / (max(0.1, total_dur) * 1e6)
    if out_mbps < 2.8:
        print(f'  WARN: low output bitrate {out_mbps:.2f} Mbps (< 2.8 Mbps) — check crf/maxrate on dark matted reel')

    # Extract 9:16 cover frame (title settled midpoint, else first subtitle midpoint, else 0.5s).
    cover_t = edl.get('cover_time')
    if cover_t is None:
        if title_cover_t is not None:
            cover_t = title_cover_t
        elif subs:
            cover_t = 0.5 * (float(subs[0]['t0']) + float(subs[0]['t1']))
        else:
            cover_t = 0.5
    cover_t = max(0.0, min(max(0.0, total_dur - 1.0 / FPS), float(cover_t)))
    cover_jpg = os.path.join(out_dir, f'{slug}_cover.jpg')
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
         '-ss', f'{float(cover_t):.4f}', '-i', final_mp4,
         '-vf', 'scale=in_range=tv:in_color_matrix=bt709:out_range=pc:out_color_matrix=bt470bg:flags=lanczos,format=yuvj420p',
         '-frames:v', '1', '-q:v', '2', '-color_range', 'pc', '-colorspace', 'bt470bg', cover_jpg],
        check=True,
    )

    print(f'DONE: {final_mp4} ({os.path.getsize(final_mp4) / 1e6:.2f} MB)')
    print(f'COVER: {cover_jpg} (t={float(cover_t):.2f}s)')

    if args.also_nomusic and mcfg:
        nm_wav = write_master_wav(
            live_l, live_r, work, 'nomusic', total_dur, -16.0, aud_fo,
            fade_in=aud_fi, fade_out_curve=fo_curve,
        )
        nm_mp4 = os.path.join(out_dir, f'{slug}_reel_nomusic.mp4')
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-i', final_mp4, '-i', nm_wav, '-map', '0:v', '-map', '1:a',
             '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR), '-ac', '2',
             '-movflags', '+faststart', nm_mp4],
            check=True,
        )
        print(f'NO-MUSIC: {nm_mp4} ({os.path.getsize(nm_mp4) / 1e6:.2f} MB)')


def cmd_validate_edl(args: argparse.Namespace) -> None:
    """Validate an edl.json file against manifest.json without rendering."""
    work = check_safe_workdir(args.work_dir)
    if not os.path.isfile(args.edl):
        die(f'EDL file not found: {args.edl}')
    try:
        with open(args.edl, encoding='utf-8') as f:
            edl = json.load(f)
    except json.JSONDecodeError as exc:
        die(f'Invalid JSON in {args.edl}: {exc}')

    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(edl, dict):
        die('edl.json root must be a JSON object')

    vibe_name = edl.get('vibe', 'sunlit_postcard')
    if vibe_name not in VIBES:
        errors.append(f'Unknown vibe {vibe_name!r}. Choose from: {", ".join(STYLE_ORDER)}')
        vibe = {}
    else:
        vibe = dict(VIBES[vibe_name])

    style_ov = edl.get('style')
    if style_ov is not None:
        if not isinstance(style_ov, dict):
            errors.append("edl['style'] must be an object of overrides (use edl['vibe'] for preset)")
        else:
            vibe.update(style_ov)

    if vibe:
        if vibe.get('grade') not in GRADES:
            errors.append(f"Unknown style.grade {vibe.get('grade')!r}")
        if str(vibe.get('frame') or 'none').strip() not in FRAME_TYPES:
            errors.append(f"Unknown style.frame {vibe.get('frame')!r}")
        if str(vibe.get('halation_tint') or 'warm').strip().lower() not in HALATION_TINTS:
            errors.append(f"Unknown style.halation_tint {vibe.get('halation_tint')!r}")
        if str(vibe.get('sub_align') or 'bottom').strip().lower() not in SUB_ALIGNS:
            errors.append(f"Unknown style.sub_align {vibe.get('sub_align')!r}")
        for ck in ('matte_color', 'accent_ink'):
            if vibe.get(ck):
                try:
                    parse_hex_rgb(str(vibe[ck]), f'style.{ck}')
                except SystemExit:
                    errors.append(f'Invalid hex color for style.{ck}: {vibe[ck]!r}')

    manifest_path = os.path.join(work, 'manifest.json')
    known_videos: set[str] = set()
    known_photos: set[str] = set()
    if os.path.isfile(manifest_path):
        with open(manifest_path, encoding='utf-8') as f:
            man = json.load(f)
        for v in man.get('videos', []):
            known_videos.update((v.get('tag', ''), v.get('name', '')))
        for p in man.get('photos', []):
            known_photos.update((p.get('tag', ''), p.get('name', '')))
        known_videos.discard('')
        known_photos.discard('')
    else:
        warnings.append(f'manifest.json not found in {work}; skipped asset-ID lookup')
    known_assets = known_videos | known_photos

    shots = edl.get('shots') or []
    if not shots:
        errors.append('edl.json has no shots')
    prev_t1 = 0.0
    for idx, sh in enumerate(shots):
        if 't0' not in sh or 't1' not in sh:
            errors.append(f'shot[{idx}] missing t0/t1')
            continue
        t0, t1 = float(sh['t0']), float(sh['t1'])
        if t1 <= t0:
            errors.append(f'shot[{idx}] has non-positive duration ({t0}..{t1})')
        if idx > 0 and t0 < prev_t1 - 0.02:
            warnings.append(f'shot[{idx}] overlaps previous shot ({t0:.3f} < {prev_t1:.3f})')
        prev_t1 = max(prev_t1, t1)
        src = sh.get('src') or sh.get('asset')
        sk = str(sh.get('kind') or sh.get('type') or '').strip()
        if src and known_assets and src not in known_assets:
            errors.append(f'shot[{idx}] references unknown asset {src!r}')
        elif src and src in known_videos and not sk:
            if 'ss' not in sh or 'se' not in sh:
                errors.append(f'shot[{idx}] ({src}) video shot requires both "ss" and "se"')
            elif float(sh['se']) <= float(sh['ss']):
                errors.append(f'shot[{idx}] ({src}) has se <= ss ({sh["ss"]}..{sh["se"]})')

    music = edl.get('music')
    if isinstance(music, dict) and music.get('path'):
        mp = os.path.expanduser(str(music['path']))
        if not os.path.isfile(mp):
            errors.append(f'music.path not found: {mp}')

    subs = edl.get('subtitles') or []
    prev_st1 = -1.0
    for idx, sb in enumerate(subs):
        st0, st1 = float(sb.get('t0', 0)), float(sb.get('t1', 0))
        if st1 <= st0:
            errors.append(f'subtitle[{idx}] has non-positive duration ({st0}..{st1})')
        if st0 < prev_st1 - 0.01:
            warnings.append(f'subtitle[{idx}] overlaps previous subtitle ({st0:.2f} < {prev_st1:.2f})')
        txt = str(sb.get('text', ''))
        cps = len(txt.replace('\n', '')) / max(0.05, st1 - st0)
        if cps > 20.0:
            warnings.append(f'subtitle[{idx}] exceeds 20 CPS ({cps:.1f} CPS): {txt!r}')
        prev_st1 = max(prev_st1, st1)

    if prev_t1 > 90.0:
        warnings.append(f'Total duration {prev_t1:.2f}s exceeds 90s vertical-reel recommendation')

    print(f'EDL check: {len(shots)} shots, dur={prev_t1:.2f}s, vibe={vibe_name}, errors={len(errors)}, warnings={len(warnings)}')
    for w in warnings:
        print(f'  [WARN] {w}')
    for e in errors:
        print(f'  [FAIL] {e}', file=sys.stderr)
    if errors:
        sys.exit(1)
    print('EDL VALID.')
