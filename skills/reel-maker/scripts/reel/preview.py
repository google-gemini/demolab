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
import concurrent.futures
import json
import os
import re
import subprocess

from .config import (
    APERTURE_TO_FIT,
    FRAME_WINDOWS,
    GRADES,
    OUT_H,
    OUT_W,
    PHOTO_EXTS,
    STYLE_FAMILIES,
    STYLE_LABELS,
    STYLE_ORDER,
    STYLE_SELECTION_PROFILES,
    VIBES,
    VIDEO_EXTS,
)
from .core import (
    _resolve_neon_scope_box,
    _style_family_of,
    check_safe_workdir,
    die,
    ensure_fonts,
    esc_magick,
    font_env,
    hdr_tonemap_filter,
    pick_font,
    skill_root_dir,
)
from .ingest import probe_video
from .overlays import (
    _fmt_pen,
    _sample_swatch_colors,
    _scrim_ops,
    measure_pen_bbox,
    render_chapter_png,
    render_credits_assets,
    render_frame_png,
    render_scanlines_png,
    render_title_png,
)
from .shots import (
    _make_textured_matte_png,
    _pad_frame_ops,
    _render_comic_freeze_card_png,
    _render_entry_fx_overlay_png,
    _render_print_card_png,
    build_tex_filter,
    grade_photo_still,
)


def cmd_list_styles(args: argparse.Namespace) -> None:
    """Print all 20 styles grouped into 5 mood families (pretty table or --json)."""
    fam_list = [
        {
            'key': fkey,
            'label': fdef['label'],
            'tagline': fdef['tagline'],
            'keywords': list(fdef['keywords']),
            'styles': list(fdef['styles']),
        }
        for fkey, fdef in STYLE_FAMILIES.items()
    ]
    style_list = []
    for idx, skey in enumerate(STYLE_ORDER, 1):
        nice, meta, tag = STYLE_LABELS[skey]
        vb = VIBES[skey]
        prof = STYLE_SELECTION_PROFILES[skey]
        style_list.append({
            'index': idx,
            'key': skey,
            'name': nice,
            'family': _style_family_of(skey),
            'meta': meta,
            'tagline': tag,
            'grade': vb['grade'],
            'frame': vb.get('frame', 'none'),
            'title_layout': vb.get('title_layout', 'editorial'),
            'sort_mode': prof['sort_mode'],
            'photo_ratio': list(prof['photo_ratio']),
            'pool_fraction': list(prof['pool_fraction']),
            'slots': [s['name'] for s in prof['slots']],
        })
    if getattr(args, 'json', False):
        print(json.dumps({
            'version': '6.0.0',
            'style_count': len(STYLE_ORDER),
            'family_count': len(STYLE_FAMILIES),
            'families': fam_list,
            'styles': style_list,
        }, indent=2))
        return

    by_key = {s['key']: s for s in style_list}
    print(f'reel-maker v1.0.0  ·  {len(STYLE_ORDER)} styles across {len(STYLE_FAMILIES)} mood families')
    for fkey, fdef in STYLE_FAMILIES.items():
        kw_preview = ', '.join(fdef['keywords'][:6])
        print(f"\n[{fkey}] {fdef['label']} — {fdef['tagline']}")
        print(f'  keywords: {kw_preview}, ...')
        for skey in fdef['styles']:
            s = by_key[skey]
            print(f"  {s['index']:02d}  {skey:20s}  {s['name']:26s}  {s['tagline']}")
    print('\nReusable option: grade "golden_memoir" + top-level "thesis_caption" lower-third serif overlay.')


def _parse_preview_styles(spec: str) -> tuple[list[tuple[int, str]], str]:
    """Parse --styles ('all', '1-5', '6-10', '11-20', '11-19', 'new', 'v5', family key, or csv) -> ([(1-based idx, key)], header)."""
    raw = str(spec or 'all').strip().lower()
    if raw == 'all':
        return [(i, s) for i, s in enumerate(STYLE_ORDER, 1)], f'{len(STYLE_ORDER)} SIGNATURE STYLES'
    if raw == '1-5':
        return [(i, s) for i, s in enumerate(STYLE_ORDER[:5], 1)], 'STYLES 1-5'
    if raw == '6-10':
        return [(i, s) for i, s in enumerate(STYLE_ORDER[5:10], 6)], 'STYLES 6-10'
    if raw in ('11-20', 'new'):
        return [(i, s) for i, s in enumerate(STYLE_ORDER[10:], 11)], 'STYLES 11-20 (NEW)'
    if raw == '11-19':
        return [(i, s) for i, s in enumerate(STYLE_ORDER[10:19], 11)], 'STYLES 11-19'
    if raw == 'v5':
        items_v5 = [(i, STYLE_ORDER[i - 1]) for i in (*range(1, 15), 20) if i <= len(STYLE_ORDER)]
        return items_v5, 'STYLES V5 UPDATED (01-14, 20)'
    if raw in STYLE_FAMILIES:
        fdef = STYLE_FAMILIES[raw]
        items = [(STYLE_ORDER.index(s) + 1, s) for s in fdef['styles']]
        return items, f"{fdef['label'].upper()} FAMILY"

    chosen: list[tuple[int, str]] = []
    seen: set[str] = set()

    def _add(key: str) -> None:
        if key not in seen:
            seen.add(key)
            chosen.append((STYLE_ORDER.index(key) + 1, key))

    for tok in raw.split(','):
        name = tok.strip()
        if not name:
            continue
        if name in STYLE_FAMILIES:
            for s in STYLE_FAMILIES[name]['styles']:
                _add(s)
        elif name in ('11-20', 'new'):
            for s in STYLE_ORDER[10:]:
                _add(s)
        elif name == 'v5':
            for i_v5 in (*range(1, 15), 20):
                if i_v5 <= len(STYLE_ORDER):
                    _add(STYLE_ORDER[i_v5 - 1])
        elif re.fullmatch(r'\d+-\d+', name):
            a_s, b_s = name.split('-', 1)
            a_i, b_i = int(a_s), int(b_s)
            if a_i < 1 or b_i > len(STYLE_ORDER) or a_i > b_i:
                die(f'Range {name!r} out of bounds (1..{len(STYLE_ORDER)})')
            for i in range(a_i - 1, b_i):
                _add(STYLE_ORDER[i])
        elif name.isdigit():
            idx = int(name)
            if idx < 1 or idx > len(STYLE_ORDER):
                die(f'Style index {idx} out of bounds (1..{len(STYLE_ORDER)})')
            _add(STYLE_ORDER[idx - 1])
        elif name in VIBES:
            _add(name)
        else:
            fams = ', '.join(STYLE_FAMILIES)
            die(
                f"Unknown style {name!r} in --styles. Use 'all', '1-5', '6-10', '11-20', '11-19', 'new', 'v5', "
                f'a family ({fams}), or: {", ".join(STYLE_ORDER)}'
            )
    if not chosen:
        die("Empty --styles selection. Use 'all', '1-5', '6-10', '11-20', '11-19', 'new', 'v5', a family key, or csv.")
    hdr = f'{len(chosen)} SIGNATURE STYLE' if len(chosen) == 1 else f'{len(chosen)} SIGNATURE STYLES'
    return chosen, hdr


def _render_preview_legend_tile(
    out_png: str,
    w: int,
    h: int,
    hdr_font: str,
    mono_font: str,
    note_font: str,
    env: dict[str, str] | None,
) -> None:
    """Render styled 20th legend/info tile for the 5x4 19-style preview grid."""
    ops: list[str] = [
        'magick', '-size', f'{w}x{h}', 'xc:#15181E',
        '+antialias', '-fill', 'none', '-stroke', '#2D3139', '-strokewidth', '1',
        '-draw', f'rectangle 0,0 {w - 1},{h - 1}',
        '-stroke', 'none', '-fill', '#E06D3B',
        '-draw', 'rectangle 30,52 108,55',
        '-antialias', '-gravity', 'NorthWest',
        '-font', mono_font, '-pointsize', '14', '-kerning', '3', '-fill', '#E06D3B',
        '-annotate', '+30+74', 'DIRECTORY',
        '-font', hdr_font, '-pointsize', '28', '-kerning', '0', '-fill', '#F4F5F7',
        '-annotate', '+30+104', 'reel-maker',
        '-font', mono_font, '-pointsize', '16', '-kerning', '1', '-fill', '#D4A373',
        '-annotate', '+30+144', f'v1.0  ·  {len(STYLE_ORDER)} styles',
        '-font', note_font, '-pointsize', '14', '-fill', '#9CA3AF',
        '-annotate', '+30+176', '5 mood families for quick picking:',
        '+antialias', '-fill', 'rgba(255,255,255,0.10)',
        '-draw', f'rectangle 30,210 {w - 30},210', '-antialias',
    ]
    cy = 232
    for fi, (fkey, fdef) in enumerate(STYLE_FAMILIES.items(), 1):
        nums = ' · '.join(f'{STYLE_ORDER.index(s) + 1:02d}' for s in fdef['styles'])
        names = ', '.join(s.replace('_', ' ') for s in fdef['styles'][:2])
        names2 = ', '.join(s.replace('_', ' ') for s in fdef['styles'][2:])
        ops += [
            '-font', hdr_font, '-pointsize', '16', '-kerning', '0', '-fill', '#F4F5F7',
            '-annotate', f'+30+{cy}', esc_magick(f"{fi}. {fdef['label']}"),
            '-font', mono_font, '-pointsize', '13', '-kerning', '1', '-fill', '#E87A48',
            '-annotate', f'+30+{cy + 24}', esc_magick(f'{nums}   [{fkey}]'),
            '-font', note_font, '-pointsize', '13', '-fill', '#8B93A1',
            '-annotate', f'+30+{cy + 46}', esc_magick(names + (',' if names2 else '')),
        ]
        if names2:
            ops += ['-annotate', f'+30+{cy + 64}', esc_magick(names2)]
        cy += 100
    ops += [
        '+antialias', '-fill', 'rgba(255,255,255,0.10)',
        '-draw', f'rectangle 30,{h - 118} {w - 30},{h - 118}', '-antialias',
        '-font', mono_font, '-pointsize', '12', '-kerning', '1', '-fill', '#D4A373',
        '-annotate', f'+30+{h - 96}', '+ REUSABLE OPTION',
        '-font', note_font, '-pointsize', '13', '-fill', '#C7CCD6',
        '-annotate', f'+30+{h - 74}', 'golden_memoir grade + thesis_caption',
        '-font', mono_font, '-pointsize', '12', '-fill', '#7A8290',
        '-annotate', f'+30+{h - 46}', 'CLI: list-styles --json',
        out_png,
    ]
    subprocess.run(ops, env=env, check=True)


def cmd_preview_styles(args: argparse.Namespace) -> None:
    """Render selected signature styles onto one sample photo/video frame as a labeled preview JPG."""
    work = check_safe_workdir(args.work_dir)
    selected, hdr_label = _parse_preview_styles(getattr(args, 'styles', 'all'))
    inp = os.path.realpath(args.input)
    if not os.path.isfile(inp):
        die(f'Input file not found: {inp}')
    out_jpg = args.out or os.path.join(work, 'out', 'styles_preview.jpg')
    out_jpg = os.path.abspath(out_jpg)
    check_safe_workdir(os.path.dirname(out_jpg), allow_gemini=True)
    os.makedirs(os.path.dirname(out_jpg), exist_ok=True)
    out_dir = ''
    if args.out_dir:
        out_dir = check_safe_workdir(args.out_dir, allow_gemini=True)
        os.makedirs(out_dir, exist_ok=True)

    pdir = os.path.join(work, 'work', 'preview_styles')
    os.makedirs(pdir, exist_ok=True)
    fdir = ensure_fonts(work)
    env = font_env(fdir)

    src_png = os.path.join(pdir, 'src_frame.png')
    ext = os.path.splitext(inp)[1].lower()
    if ext in VIDEO_EXTS:
        vi = probe_video(inp)
        ss = max(0.0, min(max(0.0, float(vi['dur']) - 0.05), float(args.ss)))
        vf_ops = [hdr_tonemap_filter()] if vi.get('hdr') else []
        vf_ops.append('scale=in_range=auto:out_range=pc,format=rgb24')
        subprocess.run(
            [
                'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                '-ss', f'{ss:.3f}', '-i', inp, '-vf', ','.join(vf_ops),
                '-frames:v', '1', src_png,
            ],
            check=True,
        )
    elif ext in PHOTO_EXTS:
        subprocess.run(
            [
                'magick', f'{inp}[0]', '-auto-orient', '-colorspace', 'sRGB',
                '-resize', '4096x4096>', '-strip', src_png,
            ],
            check=True,
        )
    else:
        die(f'Unsupported preview input extension {ext!r} (expected image or video)')

    title = str(args.title or 'Coastline').strip()
    subtitle = str(args.subtitle or 'NOVEMBER 2026').strip()
    hdr_font = pick_font(fdir, 'Poppins-SemiBold.ttf')
    mono_font = pick_font(fdir, 'DMMono-Regular.ttf')
    note_font = pick_font(fdir, 'Lato-Regular.ttf')

    card_w, card_h = 432, 768
    label_h = 96
    sl_png = os.path.join(pdir, 'scanlines.png')
    if any(float(VIBES[s].get('scanlines') or 0.0) > 0.0 for _, s in selected):
        if not os.path.isfile(sl_png) or os.path.getsize(sl_png) == 0:
            render_scanlines_png(sl_png)

    def _grade_base(sname: str, vibe: dict[str, Any], fit_override: str | None = None, fx: float = 0.5, fy: float = 0.5, out_name: str = '') -> str:
        grade_str = GRADES[vibe['grade']]
        fit = fit_override if fit_override is not None else str(vibe.get('default_fit', 'cover'))
        if fit in FRAME_WINDOWS:
            fw, fh, fx_left, fy_top, bg_hex = FRAME_WINDOWS[fit]
            if fit == 'frame_16x9' and any(vibe.get(k_n) for k_n in ('frame_height', 'frame_aspect', 'height', 'aspect')):
                fh, fy_top = _resolve_neon_scope_box(vibe)
            if fit in ('frame_4x3', 'frame_16x9') and vibe.get('matte_color'):
                bg_hex = str(vibe['matte_color']).strip()
            pad_s = ',' + ','.join(_pad_frame_ops(fy_top, '0x' + bg_hex[1:], fx_left=fx_left))
        else:
            fw, fh = OUT_W, OUT_H
            pad_s = ''
        ff_in = ['-i', src_png]
        sl_idx: int | None = None
        if max(0.0, min(0.25, float(vibe.get('scanlines') or 0.0))) > 0.0:
            sl_idx = 1
            ff_in += ['-i', sl_png]
        fc_parts = [
            f'[0:v]scale={fw}:{fh}:force_original_aspect_ratio=increase:'
            f'flags=lanczos:in_range=pc:out_range=tv,'
            f"crop={fw}:{fh}:(iw-{fw})*{fx:.3f}:(ih-{fh})*{fy:.3f},setsar=1,format=yuv420p,"
            f'{grade_str},scale=in_range=auto:out_range=tv,'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            f'format=yuv420p{pad_s}[v0]'
        ]
        fc_parts.extend(build_tex_filter('v0', 'vt', vibe, include_fps=False, scanlines_idx=sl_idx))
        fc_parts.append('[vt]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[vo]')
        bp = os.path.join(pdir, out_name or f'base_{sname}.png')
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             *ff_in, '-filter_complex', ';'.join(fc_parts), '-map', '[vo]', '-frames:v', '1', bp],
            check=True,
        )
        return bp

    def _build_card(pair: tuple[int, str]) -> str:
        idx, sname = pair
        vibe = dict(VIBES[sname])
        fit_ov = APERTURE_TO_FIT['2.39'] if sname == 'horizon_invert' else None
        base_png = _grade_base(sname, vibe, fit_override=fit_ov)
        comp_ops = ['magick', base_png]
        ftype = str(vibe.get('frame') or 'none')
        t_png = os.path.join(pdir, f'title_{sname}.png')

        if ftype != 'none' and sname not in ('stencil_slice', 'horizon_invert', 'cinema_grid', 'epilogue_roll', 'magazine_editorial'):
            fr_png = os.path.join(pdir, f'frame_{sname}.png')
            fr_meta_d: dict[str, Any] = {}
            if ftype in ('letterbox_4x3', 'letterbox_16x9', 'neon_scope_169', 'letterpress_gate'):
                if vibe.get('matte_color'):
                    fr_meta_d['matte_color'] = str(vibe['matte_color']).strip()
                if ftype == 'neon_scope_169':
                    for k_n in ('height', 'frame_height', 'aspect', 'frame_aspect'):
                        if vibe.get(k_n) is not None:
                            fr_meta_d[k_n] = vibe[k_n]
            if ftype == 'camcorder_hud' and sname == 'camcorder_98':
                fr_meta_d['hide_play'] = True
            render_frame_png(fr_png, ftype, fdir=fdir, meta=fr_meta_d or None)
            comp_ops += [fr_png, '-composite']

        if sname == 'sunlit_postcard':
            render_title_png(t_png, {'eyebrow': 'highlights from', 'text': title}, vibe, fdir)
            comp_ops += [t_png, '-composite']
            mc_png = os.path.join(pdir, 'mc_postcard.png')
            render_chapter_png(mc_png, {'layout': 'micro_credit', 'text': 'ISLAND', 'italic': 'VLOG', 'y': 295}, vibe, fdir)
            comp_ops += [mc_png, '-composite']
            ps_png = os.path.join(pdir, 'ps_postcard.png')
            render_chapter_png(ps_png, {'layout': 'postage_stamp', 'eyebrow': 'AIR MAIL', 'text': "NOV '26", 'subtitle': '04¢', 'pos': 'top_right'}, vibe, fdir)
            comp_ops += [ps_png, '-composite']
        elif sname == 'burst_vlog':
            bv_txt = title if ' ' in title else f'WELCOME TO\n{title}'
            render_title_png(t_png, {'text': bv_txt}, vibe, fdir)
            comp_ops += [t_png, '-composite']
        elif sname == 'indie_cinema':
            render_title_png(t_png, {'eyebrow': 'REEL · 08A', 'text': title, 'subtitle': subtitle}, vibe, fdir)
            comp_ops += [t_png, '-composite']
        elif sname == 'faded_memory':
            render_title_png(t_png, {'text': f"years from now,\nwe'll still talk about\n{title}"}, vibe, fdir)
            comp_ops += [t_png, '-composite']
        elif sname == 'core_memories':
            # Dual-cam rounded PiP preview + frosted_whisper title pill (zero branded UI).
            pip_src = _grade_base(sname, dict(vibe, grade='warm_film_golden'), fit_override='cover', fx=0.82, fy=0.28, out_name='base_core_pip.png')
            pip_card = os.path.join(pdir, 'core_pip_card.png')
            subprocess.run([
                'magick', pip_src, '-flop', '-resize', '290x388^', '-gravity', 'center', '-crop', '290x388+0+0', '+repage',
                '(', '-size', '290x388', 'xc:black', '-fill', 'white', '-draw', 'roundrectangle 0,0 289,387 26,26', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
                '-compose', 'Over', '-fill', 'none', '-stroke', '#FFFFFF', '-strokewidth', '5',
                '-draw', 'roundrectangle 2,2 287,385 24,24',
                '(', '+clone', '-background', 'rgba(0,0,0,0.85)', '-shadow', '50x10+0+6', ')',
                '+swap', '-background', 'none', '-layers', 'merge', '+repage',
                f'PNG32:{pip_card}',
            ], check=True)
            render_title_png(t_png, {'layout': 'frosted_whisper', 'text': f'still thinking about {title.lower()}'}, vibe, fdir)
            comp_ops += [pip_card, '-gravity', 'NorthWest', '-geometry', '+64+286', '-composite', t_png, '-geometry', '+0+0', '-composite']
        elif sname == 'camcorder_98':
            render_title_png(t_png, {'eyebrow': 'TAPE 01 · SP', 'text': title, 'subtitle': subtitle}, vibe, fdir)
            comp_ops += [t_png, '-composite']
            ff_png = os.path.join(pdir, 'ff_cam.png')
            render_chapter_png(ff_png, {'layout': 'ff_badge', 'text': 'FF 2X'}, vibe, fdir)
            comp_ops += [ff_png, '-composite']
            ds_png = os.path.join(pdir, 'ds_cam.png')
            render_chapter_png(ds_png, {'layout': 'date_stamp', 'text': subtitle}, vibe, fdir)
            comp_ops += [ds_png, '-composite']
            vt_font = pick_font(fdir, 'VT323-Regular.ttf')
            tcb = measure_pen_bbox(vt_font, '00:00:04:12', 52, 0, env=env) or (0, -30, 180, 30)
            tcx, tcy = 82 - tcb[0], 1302 - tcb[1]
            comp_ops += [
                '-gravity', 'None', '-font', vt_font, '-pointsize', '52',
                '-fill', 'rgba(0,0,0,0.85)', '-annotate', _fmt_pen(tcx + 2, tcy + 2), '00:00:04:12',
                '-fill', '#F6F5EE', '-annotate', _fmt_pen(tcx, tcy), '00:00:04:12',
            ]
        elif sname == 'bw_noir':
            # 2-up diptych peek (top silver_gelatin, bottom noir_selective_amber) + 4px crimson bar + noir_vertical title.
            amb_png = _grade_base(sname, dict(vibe, grade='noir_selective_amber'), fit_override='cover', fx=0.72, fy=0.45, out_name='base_noir_amb.png')
            render_title_png(t_png, {'layout': 'noir_vertical', 'text': title, 'subtitle': subtitle.lower()}, vibe, fdir)
            comp_ops = [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:#D62828',
                '(', base_png, '-resize', f'{OUT_W}x958^', '-gravity', 'center', '-crop', f'{OUT_W}x958+0+0', '+repage', ')',
                '-gravity', 'NorthWest', '-geometry', '+0+0', '-composite',
                '(', amb_png, '-flop', '-resize', f'{OUT_W}x958^', '-gravity', 'center', '-crop', f'{OUT_W}x958+0+0', '+repage', ')',
                '-gravity', 'NorthWest', '-geometry', '+0+962', '-composite',
                t_png, '-geometry', '+0+0', '-composite',
            ]
        elif sname == 'magazine_editorial':
            sw_cols = _sample_swatch_colors(src_png, 4)
            fr_png = os.path.join(pdir, f'frame_{sname}.png')
            render_frame_png(fr_png, 'zine_cream', fdir=fdir, meta={'swatch_colors': sw_cols})
            render_title_png(t_png, {'eyebrow': 'ISSUE NO. 04', 'text': title, 'subtitle': subtitle, 'issue_num': '04'}, vibe, fdir)
            comp_ops += [fr_png, '-composite', t_png, '-composite']
            zc_png = os.path.join(pdir, 'zc_zine.png')
            render_chapter_png(zc_png, {'layout': 'zine_caption', 'prefix': 'FIG. 01', 'text': f'Notes from {title}'}, vibe, fdir)
            comp_ops += [zc_png, '-composite']
        elif sname == 'hype_kinetic':
            stacked = '\n'.join(title.split()) if (' ' in title and len(title) <= 16) else title
            render_title_png(t_png, {'eyebrow': subtitle, 'text': stacked}, vibe, fdir)
            comp_ops += [t_png, '-composite']
        elif sname == 'midnight_dream':
            fl_png = os.path.join(pdir, 'fx_md_flare.png')
            _render_entry_fx_overlay_png(fl_png, 'anamorphic_flare', fdir=fdir)
            render_title_png(t_png, {'text': title, 'subtitle': subtitle}, vibe, fdir)
            comp_ops += ['(', fl_png, '-channel', 'A', '-evaluate', 'multiply', '0.52', '+channel', ')', '-composite', t_png, '-composite']
        elif sname == 'letterpress_reel':
            mono_base = _grade_base(sname, dict(vibe, grade='letterpress_amber_mono'), out_name='base_lp_mono.png')
            fr_lp = os.path.join(pdir, 'frame_letterpress_reel.png')
            comp_ops = ['magick', mono_base, fr_lp, '-composite']
            clean_len = sum(1 for c in title if not c.isspace())
            rev = max(2, min(clean_len - 1, (clean_len + 1) // 2)) if clean_len > 2 else clean_len
            render_title_png(t_png, {'eyebrow': 'FIELD NOTES', 'text': title, 'subtitle': subtitle, 'revealed': rev, 'ghost_alpha': 0.24, 'flap_cards': True}, vibe, fdir)
            comp_ops += [t_png, '-composite']
        elif sname == 'aperture_split':
            # Live 3-panel bento preview (left_tall vivid w/ #E85D3F border, right 2 desaturated w/ #F2EFE9 border).
            b_boxes = [(44, 620, 526, 820), (588, 620, 448, 400), (588, 1038, 448, 402)]
            alt1 = _grade_base(sname, dict(vibe, grade='golden_memoir'), fit_override='cover', fx=0.15, fy=0.35, out_name='base_ap_b1.png')
            alt2 = _grade_base(sname, dict(vibe, grade='slate_amber'), fit_override='cover', fx=0.85, fy=0.72, out_name='base_ap_b2.png')
            comp_ops = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:#0E1114']
            for bi_p, (ps, (bx, by, bw, bh), active) in enumerate(((base_png, b_boxes[0], True), (alt1, b_boxes[1], False), (alt2, b_boxes[2], False))):
                tp_b = os.path.join(pdir, f'ap_pan_{bi_p}.png')
                sat_ops = ['-modulate', '106,120,100'] if active else ['-modulate', '88,18,100']
                fl_ops = ['-flop'] if bi_p == 1 else []
                subprocess.run([
                    'magick', ps, *fl_ops, *sat_ops, '-resize', f'{bw}x{bh}^', '-gravity', 'center', '-crop', f'{bw}x{bh}+0+0', '+repage',
                    '(', '-size', f'{bw}x{bh}', 'xc:black', '-fill', 'white', '-draw', f'roundrectangle 0,0 {bw - 1},{bh - 1} 16,16', ')',
                    '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', f'PNG32:{tp_b}',
                ], check=True)
                comp_ops += [tp_b, '-gravity', 'NorthWest', '-geometry', f'+{bx}+{by}', '-compose', 'Over', '-composite',
                             '-fill', 'none', '-stroke', '#E85D3F' if active else 'rgba(242,239,233,0.72)',
                             '-strokewidth', '6' if active else '2',
                             '-draw', f'roundrectangle {bx},{by} {bx + bw - 1},{by + bh - 1} 16,16']
            render_title_png(t_png, {'eyebrow': '02 // LIVE BENTO', 'text': title, 'y': 435}, vibe, fdir)
            comp_ops += [t_png, '-geometry', '+0+0', '-composite']
        elif sname == 'cinema_grid':
            # 2x4 diagonal tile-wipe peek + 1px white 22% hairlines + viewfinder_split HUD w/ 42% live bar.
            alt_png = _grade_base(sname, dict(vibe, grade='warm_film_golden'), fit_override='cover', fx=0.88, fy=0.28, out_name='base_cg_alt.png')
            subprocess.run(['magick', alt_png, '-flop', '-resize', '118%', '-gravity', 'center', '-crop', f'{OUT_W}x{OUT_H}+0+0', '+repage', alt_png], check=True)
            gm = os.path.join(pdir, 'cg_mask.png')
            gb = os.path.join(pdir, 'cg_bord.png')
            tw_c, th_c = OUT_W // 2, OUT_H // 4
            mo = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black', '+antialias', '-fill', 'white']
            for r_i in range(4):
                for c_i in range(2):
                    if r_i + c_i <= 1:
                        mo += ['-draw', f'rectangle {c_i * tw_c},{r_i * th_c} {(c_i + 1) * tw_c - 1},{(r_i + 1) * th_c - 1}']
            subprocess.run([*mo, '-colorspace', 'Gray', gm], check=True)
            bo = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
                  '-stroke', 'rgba(255,255,255,0.28)', '-strokewidth', '2',
                  '-draw', f'line {tw_c},0 {tw_c},{OUT_H - 1}']
            for r_i in range(1, 4):
                bo += ['-draw', f'line 0,{r_i * th_c} {OUT_W - 1},{r_i * th_c}']
            subprocess.run([*bo, f'PNG32:{gb}'], check=True)
            fr_png = os.path.join(pdir, f'frame_{sname}.png')
            render_frame_png(fr_png, 'viewfinder_split', fdir=fdir, meta={'label': f'01 / {title[:14]}', 'specs': '24P · f/2.8', 'progress': 0.44})
            render_title_png(t_png, {'text': title, 'subtitle': subtitle, 'y': 820, 'scrim': 0.18}, vibe, fdir)
            sf_png = os.path.join(pdir, 'fx_cg_shutter.png')
            _render_entry_fx_overlay_png(sf_png, 'shutter_frame', fdir=fdir)
            comp_ops += [
                '(', alt_png, gm, '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
                '-compose', 'Over', '-composite',
                gb, '-composite', fr_png, '-composite',
                '(', sf_png, '-channel', 'A', '-evaluate', 'multiply', '0.55', '+channel', ')', '-composite',
                t_png, '-composite',
            ]
        elif sname == 'print_toss':
            # Textured espresso-linen matte + 5 tilted bordered prints + masking tape + print_stamp corner title.
            matte_p = os.path.join(pdir, 'pt_matte.jpg')
            _make_textured_matte_png(matte_p, '#171412', grain_pct=2.8, seed=14)
            graded_p = os.path.join(pdir, 'pt_graded.png')
            grade_photo_still(src_png, GRADES['sunwashed_print'], graded_p)
            comp_ops = ['magick', matte_p]
            specs_pt = [
                (310, 720, 480, 380, -8.5, (0.15, 0.25), True),
                (760, 740, 470, 390, 7.2, (0.85, 0.30), False),
                (300, 1180, 490, 400, 6.0, (0.25, 0.78), False),
                (760, 1170, 470, 380, -6.5, (0.78, 0.75), True),
                (540, 960, 560, 440, -2.5, (0.50, 0.50), True),
            ]
            for pi, (cx, cy, pw, ph, ang, foc, tape) in enumerate(specs_pt):
                cp = os.path.join(pdir, f'pt_c{pi}.png')
                cw, ch = _render_print_card_png(graded_p, cp, pw, ph, 6, '#F7F3EC', ang, tape, foc, seed=14 + pi)
                comp_ops += [cp, '-gravity', 'NorthWest', '-geometry', f'{cx - cw // 2:+d}{cy - ch // 2:+d}', '-compose', 'Over', '-composite']
            render_title_png(t_png, {'eyebrow': 'MEMORY ROLL', 'text': title, 'subtitle': subtitle, 'pos': 'top'}, vibe, fdir)
            comp_ops += [t_png, '-gravity', 'NorthWest', '-geometry', '+0+0', '-composite']
        elif sname == 'horizon_invert':
            fr_png = os.path.join(pdir, f'frame_{sname}.png')
            render_frame_png(fr_png, 'aperture_scope', fdir=fdir, meta={
                'aperture': '2.39', 'kicker': 'CHAPTER 01', 'counter': '01 / 07', 'reprise': subtitle,
            })
            render_title_png(t_png, {'layout': 'invert_word', 'text': title, 'ink': '#F2E6D0', 'y': 920}, vibe, fdir)
            comp_ops += [
                fr_png, '-compose', 'Over', '-composite',
                '(', t_png, '-channel', 'A', '-evaluate', 'multiply', '0.90', '+channel', ')',
                '-compose', 'Exclusion', '-composite',
                '-compose', 'Over',
            ]
            # Subtle coral accent climax label beneath the inverted word inside the 2.39 band.
            c_png = os.path.join(pdir, 'hi_coral.png')
            render_title_png(c_png, {'layout': 'invert_word', 'text': 'STAY', 'solid_color': '#E65A3E', 'size': 78, 'y': 1068}, vibe, fdir)
            comp_ops += [c_png, '-composite']
        elif sname == 'rewind_capsule':
            sc_ops = _scrim_ops(660, 960, 0.36, rx=450)
            render_title_png(t_png, {'eyebrow': 'BACK TO THE START', 'text': title, 'subtitle': 'wish we stayed', 'y': 800, 'scrim': 0.0}, vibe, fdir)
            st_font = pick_font(fdir, 'ShareTechMono-Regular.ttf')
            comp_ops += [
                *sc_ops, t_png, '-composite',
                '-gravity', 'NorthWest', '-fill', 'rgba(17,16,20,0.72)',
                '-draw', 'roundrectangle 68,284 316,336 6,6',
                '-font', st_font, '-pointsize', '24', '-kerning', '3', '-fill', '#DDE8F0',
                '-annotate', '+86+299', '<< REW 00:18',
            ]
        elif sname == 'closing_credits':
            cr = render_credits_assets(pdir, {
                'mode': 'side_rail',
                'entries': [
                    {'role': 'ROLL 01 //', 'value': title, 'meta': subtitle},
                    {'role': 'DIRECTED BY', 'value': ['The Crew', 'Golden Hour']},
                    {'role': 'FILMED ON', 'value': 'Handheld 24p'},
                    {'role': 'SOUNDTRACK', 'value': 'Original Score'},
                    {'role': 'ENDING', 'value': 'Fin.'},
                ],
            }, vibe, fdir)
            if cr:
                if cr.get('scrim_png'):
                    comp_ops += [cr['scrim_png'], '-compose', 'Over', '-composite']
                if cr.get('rule_png'):
                    comp_ops += [cr['rule_png'], '-compose', 'Over', '-composite']
                comp_ops += [
                    '(', cr['strip_png'], '-gravity', 'North', '-background', 'none',
                    '-extent', f"{cr['win_w']}x{cr['win_h']}", ')',
                    '-gravity', 'NorthWest', '-geometry', f"+{cr['win_x']}+{cr['win_y'] + 180}", '-composite',
                ]
        elif sname == 'epilogue_roll':
            fr_png = os.path.join(pdir, f'frame_{sname}.png')
            render_frame_png(fr_png, 'epilogue_matte', fdir=fdir)
            render_title_png(t_png, {'eyebrow': 'EPILOGUE', 'text': title, 'subtitle': subtitle}, vibe, fdir)
            comp_ops += [fr_png, '-compose', 'Over', '-composite', t_png, '-composite']
            cr = render_credits_assets(pdir, {
                'mode': 'bottom_window',
                'entries': [
                    {'role': 'STARRING', 'value': 'Friends & Salt Air'},
                    {'role': 'LOCATION', 'value': title, 'meta': subtitle},
                    {'role': 'FIN', 'value': 'Until next time'},
                ],
            }, vibe, fdir)
            if cr:
                comp_ops += [
                    '(', '(', cr['strip_png'], '-gravity', 'North', '-background', 'none',
                    '-splice', '0x18', '-extent', f"{cr['win_w']}x{cr['win_h']}", ')',
                    '(', cr['mask_png'], '-alpha', 'copy', ')', '-compose', 'DstIn', '-composite', ')',
                    '-compose', 'Over', '-gravity', 'NorthWest', '-geometry', f"+{cr['win_x']}+{cr['win_y']}", '-composite',
                ]
        elif sname == 'stencil_slice':
            fr_png = os.path.join(pdir, f'frame_{sname}.png')
            render_frame_png(fr_png, 'float_square', fdir=fdir)
            bleed_png = _grade_base(sname, dict(vibe, grade='club_punch'), fit_override='cover', fx=0.78, fy=0.40, out_name='base_ss_bleed.png')
            subprocess.run(['magick', bleed_png, '-flop', '-modulate', '104,118,98', bleed_png], check=True)
            sm = os.path.join(pdir, 'ss_mask.png')
            mo = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black', '+antialias', '-fill', 'white']
            # Stepped alternating horizontal bands breaking outside the 1000x1000 float_square matte.
            for r_i, (y0, y1, bw) in enumerate(((120, 290, 440), (340, 480, 520), (1320, 1490, 560), (1560, 1730, 420))):
                if r_i % 2 == 0:
                    mo += ['-draw', f'rectangle 0,{y0} {bw},{y1}']
                else:
                    mo += ['-draw', f'rectangle {OUT_W - bw},{y0} {OUT_W - 1},{y1}']
            subprocess.run([*mo, '-colorspace', 'Gray', sm], check=True)
            render_title_png(t_png, {'eyebrow': '01 // DROP', 'text': f'INTO\n{title}', 'accent_last': True, 'y': 910}, vibe, fdir)
            comp_ops += [
                fr_png, '-compose', 'Over', '-composite',
                '(', bleed_png, sm, '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
                '-compose', 'Over', '-composite',
                t_png, '-composite',
            ]
        else:  # comic_freeze (#20)
            cf_jpg = os.path.join(pdir, 'comic_freeze_card.jpg')
            _render_comic_freeze_card_png(
                base_png, cf_jpg,
                {
                    'bg_hex': '#F6EFE0',
                    'accent_hex': '#FF2E43',
                    'tilt': -2.5,
                    'speedlines': True,
                    'halftone': True,
                    'posterize': 7,
                    'caption': {'text': 'MEANWHILE... CH. 01', 'pos': 'bottom_left'},
                    'burst': {'text': 'BOOM!', 'bg': '#FF2E43', 'ink': '#FFFFFF', 'x': 700, 'y': 1140, 'angle': -10, 'scale': 0.92},
                    'callout': {'text': 'MAIN QUEST', 'x': 230, 'y': 680, 'target_x': 520, 'target_y': 860},
                },
                fdir, seed=20,
            )
            render_title_png(t_png, {'eyebrow': "NO. 01\nNOV '26", 'text': title, 'subtitle': ''}, vibe, fdir)
            comp_ops = ['magick', cf_jpg, t_png, '-gravity', 'NorthWest', '-geometry', '+0+0', '-compose', 'Over', '-composite']

        full_jpg = os.path.join(out_dir if out_dir else pdir, f'{sname}.jpg')
        subprocess.run([*comp_ops, '-quality', '93', full_jpg], env=env, check=True)

        nice_name, meta_line, tag_line = STYLE_LABELS[sname]
        card_png = os.path.join(pdir, f'card_{sname}.png')
        subprocess.run(
            [
                'magick', full_jpg, '-resize', f'{card_w}x{card_h}!',
                '-bordercolor', '#2D3139', '-border', '1x1',
                '-gravity', 'South', '-background', '#111317', '-splice', f'0x{label_h}', '+repage',
                '-gravity', 'NorthWest',
                '-font', hdr_font, '-pointsize', '20', '-fill', '#F4F5F7',
                '-annotate', f'+6+{card_h + 16}', esc_magick(f'{idx}. {nice_name}'),
                '-font', mono_font, '-pointsize', '13', '-fill', '#9CA3AF',
                '-annotate', f'+6+{card_h + 46}', esc_magick(meta_line),
                '-font', note_font, '-pointsize', '13', '-fill', '#8B93A1',
                '-annotate', f'+6+{card_h + 69}', esc_magick(tag_line),
                card_png,
            ],
            env=env, check=True,
        )
        return card_png

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, max(1, len(selected)))) as ex:
        cards = list(ex.map(_build_card, selected))

    # Append styled legend/info tile in slot 20 only when rendering an explicit 19-card subset (e.g. 1-19).
    if len(cards) == 19:
        leg_png = os.path.join(pdir, 'card_legend.png')
        _render_preview_legend_tile(leg_png, card_w + 2, card_h + 2 + label_h, hdr_font, mono_font, note_font, env)
        cards.append(leg_png)

    if len(cards) <= 5:
        cols = len(cards)
    elif len(cards) in (6, 9):
        cols = 3
    elif len(cards) in (7, 8, 12, 16):
        cols = 4
    else:
        cols = 5

    gap_png = os.path.join(pdir, 'gap.png')
    subprocess.run(['magick', '-size', f'20x{card_h + 2 + label_h}', 'xc:#111317', gap_png], check=True)
    row_chunks = [cards[i:i + cols] for i in range(0, len(cards), cols)]
    row_pngs: list[str] = []
    for ri, chunk in enumerate(row_chunks):
        row_items: list[str] = []
        for i, cp in enumerate(chunk):
            if i > 0:
                row_items.append(gap_png)
            row_items.append(cp)
        rp = os.path.join(pdir, f'row_{ri}.png')
        subprocess.run(['magick', *row_items, '-background', '#111317', '+append', '+repage', rp], check=True)
        row_pngs.append(rp)
    if len(row_pngs) > 1:
        vgap_png = os.path.join(pdir, 'vgap.png')
        subprocess.run(['magick', '-size', '20x24', 'xc:#111317', vgap_png], check=True)
        stack_items: list[str] = []
        for ri, rp in enumerate(row_pngs):
            if ri > 0:
                stack_items.append(vgap_png)
            stack_items.append(rp)
        grid_png = os.path.join(pdir, 'grid.png')
        subprocess.run(['magick', *stack_items, '-background', '#111317', '-append', '+repage', grid_png], check=True)
    else:
        grid_png = row_pngs[0]
    hdr_sz = 16 if len(selected) == 1 else 24
    hdr_y = 26 if len(selected) == 1 else 22
    hdr_cmd = [
        'magick', grid_png,
        '-bordercolor', '#111317', '-border', '28x20', '+repage',
        '-gravity', 'North', '-background', '#111317', '-splice', '0x56', '+repage',
        '-gravity', 'NorthWest', '-font', hdr_font, '-pointsize', str(hdr_sz), '-kerning', '1',
        '-fill', '#F4F5F7', '-annotate', f'+28+{hdr_y}', esc_magick(f'REEL MAKER  ·  {hdr_label}'),
    ]
    if len(selected) >= 2:
        hdr_cmd += [
            '-gravity', 'NorthEast', '-font', mono_font, '-pointsize', '16', '-kerning', '1',
            '-fill', '#9CA3AF', '-annotate', '+28+26', esc_magick(f'{title}  /  {subtitle}'),
        ]
    hdr_cmd += ['-quality', '92', out_jpg]
    subprocess.run(hdr_cmd, env=env, check=True)
    print(f'PREVIEW: {out_jpg} ({os.path.getsize(out_jpg) / 1e3:.0f} KB)')
    if out_dir:
        sel_names = ', '.join(s for _, s in selected)
        print(f'CARDS (1080x1920): {out_dir}/{{{sel_names}}}.jpg')


def cmd_describe_style(args: argparse.Namespace) -> None:
    """Print one style's playbook and music blueprint for low-context on-demand loading."""
    vibe = args.vibe
    root = skill_root_dir()
    p = os.path.join(root, 'references', f'style-{vibe}.md')
    if os.path.isfile(p):
        with open(p, encoding='utf-8') as f:
            print(f.read().strip())
    else:
        print(json.dumps({
            'vibe': vibe,
            'label': STYLE_LABELS.get(vibe, {}),
            'defaults': VIBES.get(vibe, {}),
        }, indent=2))
