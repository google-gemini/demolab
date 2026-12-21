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
from collections import Counter
import concurrent.futures
import hashlib
import math
import os
import random
import shutil
import subprocess
import tempfile

from .config import (
    ENTRY_FX,
    FPS,
    FRAME_WINDOWS,
    GRADES,
    HALATION_TINTS,
    OUT_H,
    OUT_W,
    PHOTO_FITS,
    SAFE_BOTTOM,
    SAFE_LEFT,
    SAFE_RIGHT,
    SAFE_RIGHT_TOP,
    SAFE_TOP,
    TRANSITION_TYPES,
    VIDEO_FITS,
)
from .core import (
    _extract_media_still,
    _inter_enc_args,
    _norm_nl,
    _pango_esc,
    _pango_font_desc,
    _render_pango_png,
    _resolve_neon_scope_box,
    _wrap_text_to_width,
    count_frames,
    die,
    esc_magick,
    f_of,
    font_env,
    hdr_tonemap_filter,
    hex_to_rgba,
    parse_hex_rgb,
    pick_font,
    resolve_inside,
    resolve_matte_color,
)
from .overlays import (
    _clamp_box_safe,
    _compose_text_png,
    _draw_starburst_png,
    _fmt_pen,
    _layout_lines_pen,
    fit_text_and_kerning,
    measure_pen_bbox,
)


def build_tex_filter(
    in_lbl: str,
    out_lbl: str,
    vibe: dict[str, Any],
    include_fps: bool = True,
    scanlines_idx: int | None = None,
    n_frames: int | None = None,
) -> list[str]:
    """Build filter_complex clauses for halation (gbrp) -> grain -> vignette -> scanlines -> yuv420p tv BT.709."""
    parts: list[str] = []
    cur = in_lbl
    fps_ops = [f'fps={FPS}', f'settb=1/{FPS}'] if include_fps else []
    hal = max(0.0, min(1.0, float(vibe.get('halation') or vibe.get('bloom') or 0.0)))
    hal_tint = str(vibe.get('halation_tint') or 'warm').strip().lower()
    if hal_tint not in HALATION_TINTS:
        die(f"Unknown halation_tint {hal_tint!r}. Options: {', '.join(HALATION_TINTS)}")
    if hal > 0.0:
        pre = (','.join(fps_ops) + ',') if fps_ops else ''
        fps_ops = []
        parts.append(
            f'[{cur}]{pre}scale=in_range=auto:out_range=pc:in_color_matrix=bt709:sws_dither=ed,'
            f'format=gbrp,split=2[{out_lbl}_ha][{out_lbl}_hb]'
        )
        tint_op = (
            ',colorchannelmixer=rr=1.0:gg=0.38:bb=0.32'
            if hal_tint == 'red'
            else ',colorchannelmixer=rr=1.0:gg=0.78:bb=0.46'
        )
        parts.append(f"[{out_lbl}_hb]curves=all='0/0 0.65/0 1/1',gblur=sigma=18{tint_op}[{out_lbl}_hbl]")
        parts.append(
            f'[{out_lbl}_ha][{out_lbl}_hbl]blend=all_mode=screen:all_opacity={hal:.3f},'
            f'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:sws_dither=ed,format=yuv420p[{out_lbl}_hm]'
        )
        cur = f'{out_lbl}_hm'
    tex = list(fps_ops)
    grain = int(vibe.get('grain') or 0)
    if grain > 0:
        tex.append(f'noise=c0s={grain}:c0f=t+u')
    vig = str(vibe.get('vignette') or '').strip()
    if vig:
        tex.append(f'vignette=angle={vig}:mode=forward')
    tex += [
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
        'format=yuv420p',
    ]
    sl = max(0.0, min(0.25, float(vibe.get('scanlines') or 0.0)))
    if sl > 0.0 and scanlines_idx is not None:
        parts.append(f"[{cur}]{','.join(tex)}[{out_lbl}_psl]")
        if n_frames is not None:
            sl_ops = [
                'format=rgba',
                f'loop=loop={max(1, n_frames + 2)}:size=1:start=0',
                f'settb=1/{FPS}',
                f'setpts=N/{FPS}/TB',
                f'colorchannelmixer=aa={sl:.3f}',
            ]
        else:
            sl_ops = ['format=rgba', f'colorchannelmixer=aa={sl:.3f}']
        parts.append(f"[{scanlines_idx}:v]{','.join(sl_ops)}[{out_lbl}_sl]")
        parts.append(
            f'[{out_lbl}_psl][{out_lbl}_sl]overlay=0:0:eof_action=pass,'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            f'format=yuv420p[{out_lbl}]'
        )
    else:
        parts.append(f"[{cur}]{','.join(tex)}[{out_lbl}]")
    return parts


def shot_fx_filters(
    w: int | None,
    h: int | None,
    entry_fx: str = 'none',
    gate_weave: bool = False,
    head: int = 0,
) -> list[str]:
    """Build per-shot entry_fx (shake_in/blur_in/whip_v/rgb_punch/zoom_snap) and 15fps gate_weave FFmpeg filters."""
    fx = str(entry_fx or 'none').strip()
    if fx not in ENTRY_FX:
        die(f"Unknown entry_fx {entry_fx!r}. Options: {', '.join(ENTRY_FX)}")
    ops: list[str] = []
    k = f'(n-{head})' if head > 0 else 'n'

    def _zoom_crop(mult: float, dx_expr: str, dy_expr: str) -> list[str]:
        if w is not None and h is not None:
            sw = (int(math.ceil(w * mult)) + 1) // 2 * 2
            sh = (int(math.ceil(h * mult)) + 1) // 2 * 2
            return [
                f'scale={sw}:{sh}:flags=lanczos',
                f"crop={w}:{h}:x='(iw-{w})/2+({dx_expr})':y='(ih-{h})/2+({dy_expr})'",
            ]
        return [
            f'scale=trunc(iw*{mult:.4f}/2)*2:trunc(ih*{mult:.4f}/2)*2:flags=lanczos',
            f"crop=trunc(iw/{mult:.4f}/2)*2:trunc(ih/{mult:.4f}/2)*2:"
            f"x='(iw-ow)/2+({dx_expr})':y='(ih-oh)/2+({dy_expr})'",
        ]

    if fx == 'shake_in':
        ax = min(28, max(2, int((w or 1080) * 0.026)))
        ay = min(24, max(2, int((h or 1920) * 0.024)))
        dx = f'if(between({k},0,5),round({ax}*exp(-0.52*{k})*cos({k}*2.4)),0)'
        dy = f'if(between({k},0,5),round({ay}*exp(-0.52*{k})*sin({k}*2.9)),0)'
        ops += _zoom_crop(1.06, dx, dy)
        ops.append(f"gblur=sigma=2.5:enable='eq(n,{head})'")
    elif fx == 'blur_in':
        for i, sig in enumerate((18.0, 13.0, 9.0, 5.5, 3.0, 1.5, 0.6)):
            ops.append(f"gblur=sigma={sig:g}:enable='eq(n,{head + i})'")
    elif fx == 'whip_v':
        ay = min(28, max(2, int((h or 1920) * 0.018)))
        dy = f'if(between({k},0,4),round({ay}*exp(-0.70*{k})),0)'
        ops += _zoom_crop(1.04, '0', dy)
        for i, sig_v in enumerate((28.0, 20.0, 13.0, 7.5, 3.5, 1.2)):
            ops.append(f"gblur=sigma=0.5:sigmaV={sig_v:g}:enable='eq(n,{head + i})'")
    elif fx == 'rgb_punch':
        # Brief 5-frame decaying horizontal chroma split + micro contrast punch (resolution-independent).
        for i, (sh, sv) in enumerate(((18, 2), (12, 1), (7, 0), (4, 0), (2, 0))):
            ops.append(
                f"chromashift=cbh=-{sh}:crh={sh}:cbv={sv}:crv=-{sv}:edge=smear:enable='eq(n,{head + i})'"
            )
        ops.append(f"eq=contrast=1.10:saturation=1.18:enable='between(n,{head},{head + 1})'")
    elif fx == 'zoom_snap':
        # 6-frame punch-in zoom snap (1.18x -> 1.0x) returning cleanly to exact 1:1 on frame head+6.
        z = f'if(between({k},0,5),0.18*exp(-0.55*{k}),0)'
        if w is not None and h is not None:
            ops += [
                f"scale=w='trunc({w}*(1+{z})/2)*2':h='trunc({h}*(1+{z})/2)*2':eval=frame:flags=lanczos",
                f'crop={w}:{h}',
                'setsar=1',
            ]
        else:
            ops.append(
                f"split=2[_zsb][_zsa];[_zsa]scale=w='trunc(iw*(1+{z})/2)*2':"
                f"h='trunc(ih*(1+{z})/2)*2':eval=frame:flags=lanczos[_zsz];"
                '[_zsb][_zsz]overlay=(W-w)/2:(H-h)/2,setsar=1'
            )

    elif fx == 'flash_warm':
        # 4-frame crisp decaying warm #FFE8C2 flash spike starting on frame head.
        for i, (br, rs, gs, bs) in enumerate((
            (0.52, 0.14, 0.06, -0.10),
            (0.30, 0.09, 0.04, -0.06),
            (0.14, 0.04, 0.02, -0.03),
            (0.05, 0.02, 0.01, -0.01),
        )):
            ops.append(f"eq=brightness={br:.2f}:enable='eq(n,{head + i})'")
            ops.append(f"colorbalance=rs={rs:.2f}:gs={gs:.2f}:bs={bs:.2f}:rm={rs:.2f}:gm={gs:.2f}:bm={bs:.2f}:enable='eq(n,{head + i})'")
    elif fx == 'negate_spike':
        # Crisp 1-frame color/luma inversion punch on frame head.
        ops.append(f"negate=enable='eq(n,{head})'")
    elif fx == 'tape_glitch':
        # 3-frame horizontal analog tape tracking-line tear + chroma offset bar burst.
        ops.append(f"chromashift=cbh=-26:crh=22:edge=smear:enable='eq(n,{head})'")
        ops.append(f"chromashift=cbh=18:crh=-16:edge=smear:enable='eq(n,{head + 1})'")
        ops.append(f"chromashift=cbh=-8:crh=8:edge=smear:enable='eq(n,{head + 2})'")
        ops.append(f"gblur=sigma=7:sigmaV=0.5:enable='eq(n,{head})'")
        ops.append(f"drawbox=x=0:y=ih*0.27:w=iw:h=16:color=white@0.42:t=fill:enable='eq(n,{head})'")
        ops.append(f"drawbox=x=0:y=ih*0.64:w=iw:h=12:color=0x00E5FF@0.28:t=fill:enable='eq(n,{head + 1})'")
        ops.append(f"drawbox=x=0:y=ih*0.66:w=iw:h=8:color=black@0.48:t=fill:enable='eq(n,{head + 1})'")
        ops.append(f"noise=c0s=18:c0f=t+u:enable='eq(n,{head})'")
    elif fx == 'beat_bounce':
        # 6-frame crisp 1.07x -> 1.00x punch-zoom returning cleanly to 1:1 on frame head+6.
        z = f'if(between({k},0,5),0.07*pow(1-{k}/6,1.8),0)'
        if w is not None and h is not None:
            ops += [
                f"scale=w='trunc({w}*(1+{z})/2)*2':h='trunc({h}*(1+{z})/2)*2':eval=frame:flags=lanczos",
                f'crop={w}:{h}',
                'setsar=1',
            ]
        else:
            ops.append(
                f"split=2[_bbb][_bba];[_bba]scale=w='trunc(iw*(1+{z})/2)*2':"
                f"h='trunc(ih*(1+{z})/2)*2':eval=frame:flags=lanczos[_bbz];"
                '[_bbb][_bbz]overlay=(W-w)/2:(H-h)/2,setsar=1'
            )
    elif fx == 'rgb_echo':
        # Bold 5-frame diagonal RGB prism-split flash burst.
        for i, (sh, sv) in enumerate(((32, -10), (-20, 7), (14, -5), (7, -2), (3, -1))):
            ops.append(
                f"chromashift=cbh=-{sh}:crh={sh}:cbv={sv}:crv=-{sv}:edge=smear:enable='eq(n,{head + i})'"
            )
        ops.append(f"eq=brightness=0.16:contrast=1.18:saturation=1.42:enable='between(n,{head},{head + 1})'")
    elif fx == 'anamorphic_flare':
        # Subtle 2-frame brightness kiss here; feathered horizontal cyan/magenta flare PNG composites in cmd_render.
        ops.append(f"eq=brightness=0.08:saturation=1.12:enable='between(n,{head},{head + 1})'")
    elif fx == 'shutter_frame':
        # 1-frame bright flash kiss here; white border + 1/1000s readout PNG composites in cmd_render.
        ops.append(f"eq=brightness=0.26:contrast=1.08:enable='eq(n,{head})'")
    elif fx == 'prism_strip':
        # Sweeping vertical glass-refraction slice runs in cmd_render step 5; subtle 1f crisp contrast pop here.
        ops.append(f"eq=contrast=1.08:enable='eq(n,{head})'")

    if gate_weave:
        # Deterministic +-4px x / +-3px y updated every 2 frames (15 fps on 30 fps CFR).
        dx = 'round(4*sin(floor(n/2)*1.73+0.4*cos(floor(n/2)*3.11)))'
        dy = 'round(3*cos(floor(n/2)*2.19+0.5*sin(floor(n/2)*1.37)))'
        ops += _zoom_crop(1.03, dx, dy)
    return ops


def _render_entry_fx_overlay_png(
    out_png: str,
    fx_name: str,
    fdir: str = '',
    color: str = '#FFB86C',
    alpha: float = 0.72,
) -> None:
    """Render feathered PNG32 overlay for anamorphic_flare or shutter_frame entry FX."""
    if fx_name == 'anamorphic_flare':
        qw, qh = OUT_W // 2, OUT_H // 2
        cy = qh // 2
        r_f, g_f, b_f = parse_hex_rgb(str(color or '#FFB86C').strip(), 'anamorphic_flare color')
        a_f = max(0.05, min(1.0, float(alpha)))
        # Subtle warm golden-amber optical anamorphic streak (replaces harsh neon magenta/cyan bar).
        subprocess.run([
            'magick', '-size', f'{qw}x{qh}', 'xc:none',
            '(', '-size', f'{qw}x{qh}', 'xc:none',
            '-fill', f'rgba({r_f},{g_f},{b_f},{0.34 * a_f:.3f})',
            '-draw', f'ellipse {qw // 2},{cy} {qw // 2 + 48},22 0,360',
            '-fill', f'rgba({min(255, r_f + 16)},{min(255, g_f + 28)},{min(255, b_f + 40)},{0.48 * a_f:.3f})',
            '-draw', f'ellipse {qw // 2},{cy} {qw // 2 + 12},9 0,360',
            '-blur', '0x18', ')', '-composite',
            '(', '-size', f'{qw}x{qh}', 'xc:none',
            '-fill', f'rgba(255,244,220,{0.68 * a_f:.3f})', '-draw', f'ellipse {qw // 2},{cy} {qw // 2 - 10},3 0,360',
            '-fill', f'rgba(255,252,244,{0.82 * a_f:.3f})', '-draw', f'ellipse {qw // 2},{cy} 96,4 0,360',
            '-blur', '0x2.8', ')', '-composite',
            '-resize', f'{OUT_W}x{OUT_H}!', f'PNG32:{out_png}',
        ], check=True)
    elif fx_name == 'shutter_frame':
        env = font_env(fdir) if fdir else font_env()
        mfont = pick_font(fdir, 'ShareTechMono-Regular.ttf') if fdir else 'DejaVu-Sans-Mono'
        bw = 14
        # Crisp white camera-flash border + brackets positioned outside viewfinder_split (x=72..880,y=290..1428),
        # ff_badge (x=82,y=348), and 1/1000s · ISO 400 readout (top-right inside x<=974, y=258).
        subprocess.run([
            'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
            '-fill', '#FFFFFF',
            '-draw', f'rectangle 0,0 {OUT_W - 1},{bw - 1}',
            '-draw', f'rectangle 0,{OUT_H - bw} {OUT_W - 1},{OUT_H - 1}',
            '-draw', f'rectangle 0,0 {bw - 1},{OUT_H - 1}',
            '-draw', f'rectangle {OUT_W - bw},0 {OUT_W - 1},{OUT_H - 1}',
            '-fill', 'none', '-stroke', 'rgba(255,255,255,0.92)', '-strokewidth', '3',
            '-draw', 'polyline 42,292 42,250 84,250',
            '-draw', 'polyline 996,250 1038,250 1038,292',
            '-draw', 'polyline 42,1418 42,1460 84,1460',
            '-draw', 'polyline 996,1460 1038,1460 1038,1418',
            '-stroke', 'none', '-antialias', '-gravity', 'NorthEast',
            '-font', mfont, '-pointsize', '22', '-kerning', '2',
            '-stroke', 'rgba(0,0,0,0.85)', '-strokewidth', '2.5',
            '-fill', 'rgba(0,0,0,0.85)', '-annotate', '+106+254', '1/1000s · ISO 400',
            '-stroke', 'none', '-fill', '#FFFFFF', '-annotate', '+106+254', '1/1000s · ISO 400',
            f'PNG32:{out_png}',
        ], env=env, check=True)


def grade_photo_still(src_path: str, grade_str: str, out_png: str) -> None:
    """Apply an FFmpeg color grade to a single sRGB photo before matte/border padding."""
    vf = (
        'scale=trunc(iw/2)*2:trunc(ih/2)*2:in_range=pc:out_range=tv,'
        f'format=yuv420p,{grade_str},'
        'scale=in_range=auto:out_range=pc,format=rgb24'
    )
    r = subprocess.run(
        [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-i', src_path, '-vf', vf, '-frames:v', '1', out_png,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f'grade_photo_still failed on {src_path}: {r.stderr.strip()}')


def _step_print_ops(n_frames: int) -> list[str]:
    """Neon late-night cinema ~15 fps crisp subtle ghost-trail cadence normalized to exact 30/1 CFR."""
    return [
        'fps=15',
        "tmix=frames=2:weights='1 2'",
        f'fps={FPS}',
        'tpad=stop_mode=clone:stop_duration=0.35',
        f'fps={FPS}',
        f'settb=1/{FPS}',
        f'setpts=N/{FPS}/TB',
        f'trim=end_frame={n_frames}',
    ]


def _pad_frame_ops(fy_top: int, bg_ff: str = '0x000000', fx_left: int = 0) -> list[str]:
    """Pad a graded inner frame into 1080x1920 at exact (fx_left, fy_top)."""
    ops: list[str] = []
    if fy_top % 2 == 1 or fx_left % 2 == 1:
        ops.append('format=yuv444p')
    ops += [
        f'pad={OUT_W}:{OUT_H}:{fx_left}:{fy_top}:{bg_ff}',
        'setsar=1',
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
        'format=yuv420p',
    ]
    return ops


def _cover_crop_photo(
    src_path: str,
    dst_path: str,
    tw: int,
    th: int,
    fx: float,
    fy: float,
    hflip: bool = False,
) -> None:
    wh = subprocess.check_output(
        ['magick', 'identify', '-format', '%w %h', src_path], text=True
    ).strip().split()
    iw, ih = int(wh[0]), int(wh[1])
    s = max(tw / iw, th / ih)
    rw, rh = int(math.ceil(iw * s)), int(math.ceil(ih * s))
    ox = int(round((rw - tw) * fx))
    oy = int(round((rh - th) * fy))
    flop = ['-flop'] if hflip else []
    subprocess.run(
        ['magick', src_path, *flop, '-resize', f'{rw}x{rh}!',
         '-crop', f'{tw}x{th}+{ox}+{oy}', '+repage', '-quality', '95', dst_path],
        check=True,
    )


def build_photo_canvas(
    norm_path: str,
    canvas_path: str,
    fit: str,
    focus: tuple[float, float],
    caption: str,
    fdir: str,
    scale_mult: int = 2,
    matte_color: str = '',
    hflip: bool = False,
) -> None:
    """Create a 9:16 photo canvas (at 2x=2160x3840 for smooth jitter-free zoompan)."""
    cw, ch = OUT_W * scale_mult, OUT_H * scale_mult
    fx = max(0.0, min(1.0, float(focus[0])))
    fy = max(0.0, min(1.0, float(focus[1])))
    flop = ['-flop'] if hflip else []
    env = font_env(fdir)

    if fit == 'cover':
        _cover_crop_photo(norm_path, canvas_path, cw, ch, fx, fy, hflip=hflip)
    elif fit in FRAME_WINDOWS:
        fw, fh, fx_left, fy_top, bg_hex = FRAME_WINDOWS[fit]
        if fit in ('frame_4x3', 'frame_16x9') and matte_color:
            parse_hex_rgb(matte_color, f'{fit} matte_color')
            bg_hex = matte_color
        tw, th, tx, ty = fw * scale_mult, fh * scale_mult, fx_left * scale_mult, fy_top * scale_mult
        wh = subprocess.check_output(
            ['magick', 'identify', '-format', '%w %h', norm_path], text=True
        ).strip().split()
        iw, ih = int(wh[0]), int(wh[1])
        s = max(tw / iw, th / ih)
        rw, rh = int(math.ceil(iw * s)), int(math.ceil(ih * s))
        ox = int(round((rw - tw) * fx))
        oy = int(round((rh - th) * fy))
        subprocess.run(
            [
                'magick', '-size', f'{cw}x{ch}', f'xc:{bg_hex}',
                '(', norm_path, *flop, '-resize', f'{rw}x{rh}!',
                '-crop', f'{tw}x{th}+{ox}+{oy}', '+repage', ')',
                '-gravity', 'NorthWest', '-geometry', f'+{tx}+{ty}',
                '-composite', '-quality', '95', canvas_path,
            ],
            check=True,
        )
    elif fit == 'blur_pad':
        inner_w = int(cw * 0.94)
        inner_h = int(ch * 0.78)
        subprocess.run(
            [
                'magick',
                '(', norm_path, *flop, '-resize', f'{cw}x{ch}^', '-gravity', 'center',
                '-extent', f'{cw}x{ch}', '-blur', '0x48', '-brightness-contrast', '-14x-8', ')',
                '(', norm_path, *flop, '-resize', f'{inner_w}x{inner_h}',
                '(', '+clone', '-background', 'black', '-shadow', '45x24+0+10', ')',
                '+swap', '-background', 'none', '-layers', 'merge', '+repage', ')',
                '-gravity', 'center', '-composite', '-quality', '95', canvas_path,
            ],
            check=True,
        )
    elif fit in ('matte_dark', 'matte_cream'):
        bg = resolve_matte_color(fit, matte_color or None)
        inner_w = int(cw * 0.88)
        inner_h = int(ch * 0.74)
        subprocess.run(
            [
                'magick', '-size', f'{cw}x{ch}', f'xc:{bg}',
                '(', norm_path, *flop, '-resize', f'{inner_w}x{inner_h}', ')',
                '-gravity', 'center', '-composite', '-quality', '95', canvas_path,
            ],
            check=True,
        )
    elif fit == 'instant_print':
        # Classic tilted-free crisp 35mm instant print on blurred warm backdrop.
        pw = int(cw * 0.80)
        ph = int(ch * 0.56)
        pad = int(34 * scale_mult)
        bot = int(120 * scale_mult)
        mfont = pick_font(fdir, 'DMMono-Regular.ttf')
        cap_ops: list[str] = []
        if caption:
            cap_ops = [
                '-gravity', 'South', '-font', mfont,
                '-pointsize', str(28 * scale_mult), '-fill', '#2B2825',
                '-annotate', f'+0+{int(42 * scale_mult)}', esc_magick(caption),
            ]
        subprocess.run(
            [
                'magick',
                '(', norm_path, *flop, '-resize', f'{cw}x{ch}^', '-gravity', 'center',
                '-extent', f'{cw}x{ch}', '-blur', '0x56', '-brightness-contrast', '-18x-10', ')',
                '(', norm_path, *flop, '-resize', f'{pw}x{ph}',
                '-bordercolor', '#F7F3EB', '-border', f'{pad}x{pad}',
                '-gravity', 'South', '-background', '#F7F3EB', '-splice', f'0x{bot - pad}',
                *cap_ops,
                '(', '+clone', '-background', 'black', '-shadow', '50x30+0+16', ')',
                '+swap', '-background', 'none', '-layers', 'merge', '+repage', ')',
                '-gravity', 'center', '-geometry', f'+0-{int(40 * scale_mult)}',
                '-composite', '-quality', '95', canvas_path,
            ],
            env=env, check=True,
        )
    else:
        die(f"Unknown photo fit mode {fit!r}. Options: {', '.join(PHOTO_FITS)}")


def _smooth_zoom_photo_vf(
    w: int,
    h: int,
    n_frames: int,
    zoom_amt: float,
    motion: str,
    fx: float,
    fy: float,
    ease: str = 'linear',
    use_perspective: bool = False,
) -> str:
    """Build subpixel-smooth photo zoom filter ending at exact (w, h) @ FPS yuv420p tv-ready."""
    denom = max(n_frames - 1, 1)
    u = f'(on/{denom})'
    if ease == 'inout':
        u = f'(({u})*({u})*(3-2*({u})))'
    z_expr = f'(1.0+{zoom_amt:.5f}*{u})' if motion == 'zoom_in' else f'({1.0 + zoom_amt:.5f}-{zoom_amt:.5f}*{u})'
    if use_perspective:
        m = f'(1-1/{z_expr})'
        x0 = f'{fx:.4f}*W*{m}'
        x1 = f'W-{1.0 - fx:.4f}*W*{m}'
        y0 = f'{fy:.4f}*H*{m}'
        y2 = f'H-{1.0 - fy:.4f}*H*{m}'
        return (
            f'format=yuv444p,loop=loop={n_frames}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,'
            f"perspective=x0='{x0}':y0='{y0}':x1='{x1}':y1='{y0}':"
            f"x2='{x0}':y2='{y2}':x3='{x1}':y3='{y2}':"
            f'interpolation=cubic:sense=source:eval=frame,'
            f'scale={w}:{h}:flags=lanczos:in_range=auto:out_range=tv,setsar=1,format=yuv420p,settb=1/{FPS}'
        )
    return (
        f"zoompan=z='{z_expr}':x='(iw-iw/zoom)*{fx:.4f}':y='(ih-ih/zoom)*{fy:.4f}':"
        f'd={n_frames}:s={w}x{h}:fps={FPS},'
        f'scale=in_range=auto:out_range=tv,setsar=1,format=yuv420p,settb=1/{FPS}'
    )


def render_photo_shot(
    shot: dict[str, Any],
    norm_path: str,
    n_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
    fdir: str,
    matte_color: str = '',
    head: int = 0,
) -> None:
    fit = str(shot.get('fit', 'cover'))
    if fit not in PHOTO_FITS:
        die(f"Unknown photo fit mode {fit!r}. Options: {', '.join(PHOTO_FITS)}")
    motion = shot.get('motion', 'zoom_in')
    focus = tuple(shot.get('focus', [0.5, 0.5]))
    fx = max(0.0, min(1.0, float(focus[0])))
    fy = max(0.0, min(1.0, float(focus[1])))
    zoom_amt = float(shot.get('zoom', 0.07))
    caption = str(shot.get('caption', ''))
    hflip = bool(shot.get('hflip', False))
    entry_fx = str(shot.get('entry_fx') or 'none')
    gate_weave = bool(shot.get('gate_weave', False))
    dur = n_frames / FPS
    sid = shot['id']
    out_base = os.path.basename(out_path)
    matte_hex = (
        resolve_matte_color(fit, matte_color or shot.get('matte_color'))
        if fit in ('matte_dark', 'matte_cream') else ''
    )
    tv_tail = (
        'scale=in_range=auto:out_range=tv,'
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p'
    )

    if fit in FRAME_WINDOWS:
        # Animate, grade, and apply shot FX inside the exact 4:3/16:9/zine window, then pad matte.
        fw, fh, fx_left, fy_top, bg_hex = FRAME_WINDOWS[fit]
        if fit == 'frame_16x9' and (shot.get('frame_height') or shot.get('frame_aspect')):
            fh, fy_top = _resolve_neon_scope_box(shot)
        raw_mc = matte_color or str(shot.get('matte_color') or '').strip()
        if fit in ('frame_4x3', 'frame_16x9') and raw_mc:
            parse_hex_rgb(raw_mc, f'{fit} matte_color')
            bg_hex = raw_mc
        fx_ops = shot_fx_filters(fw, fh, entry_fx, gate_weave, head=head)
        fx_s = (','.join(fx_ops) + ',') if fx_ops else ''
        pad_s = ','.join(_pad_frame_ops(fy_top, '0x' + bg_hex[1:], fx_left=fx_left))
        ease = str(shot.get('ease') or 'linear').strip().lower()
        if motion in ('pan_lr', 'pan_rl'):
            wh = subprocess.check_output(
                ['magick', 'identify', '-format', '%w %h', norm_path], text=True
            ).strip().split()
            iw, ih = int(wh[0]), int(wh[1])
            th2, tw2 = fh * 2, fw * 2
            min_w = int(math.ceil(tw2 * 1.18)) // 2 * 2
            scaled_w = int(round(iw * (th2 / ih)))
            scale_expr = f'scale={min_w}:-2:flags=lanczos' if scaled_w < min_w else f'scale=-2:{th2}:flags=lanczos'
            prog = f'min(1,t/{max(dur, 0.033):.4f})'
            x_expr = f'(iw-{tw2})*{prog}' if motion == 'pan_lr' else f'(iw-{tw2})*(1-{prog})'
            hf = 'hflip,' if hflip else ''
            vf = (
                f'{hf}{scale_expr},format=yuv444p,loop=loop={n_frames}:size=1:start=0,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB,'
                f"crop={tw2}:{th2}:x='{x_expr}':y='(ih-{th2})*{fy:.3f}':exact=1,"
                f'scale={fw}:{fh}:flags=lanczos:in_range=auto:out_range=tv,'
                f'setsar=1,format=yuv420p,{grade_str},{fx_s}{tv_tail},{pad_s}'
            )
            inp = ['-i', norm_path]
        else:
            is_zoom = motion in ('zoom_in', 'zoom_out') and n_frames > 1 and zoom_amt > 1e-4
            is_slow_zoom = is_zoom and n_frames >= 24 and zoom_amt <= 0.12
            if is_slow_zoom:
                mult = 2 if (fw * fh) <= (1080 * 1080) else 1
            elif is_zoom:
                mult = 4 if (fw * fh) <= (1080 * 960) else 3
            else:
                mult = 1
            canvas = os.path.join(work_dir, 'work', f'canvas_{sid}_{out_base}.jpg')
            _cover_crop_photo(norm_path, canvas, fw * mult, fh * mult, fx, fy, hflip=hflip)
            if is_zoom:
                zvf = _smooth_zoom_photo_vf(fw, fh, n_frames, zoom_amt, motion, fx, fy, ease=ease, use_perspective=is_slow_zoom)
                vf = f'{zvf},{grade_str},{fx_s}{tv_tail},{pad_s}'
            else:
                vf = (
                    f'scale={fw}:{fh}:flags=lanczos:in_range=pc:out_range=tv,'
                    f'setsar=1,format=yuv420p,{grade_str},'
                    f'loop=loop={n_frames}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,'
                    f'{fx_s}{tv_tail},{pad_s}'
                )
            inp = ['-i', canvas]
        cmd = [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-framerate', str(FPS), *inp, '-vf', vf, '-r', str(FPS), '-frames:v', str(n_frames),
        ]
    elif motion in ('pan_lr', 'pan_rl') and fit == 'cover':
        fx_ops = shot_fx_filters(OUT_W, OUT_H, entry_fx, gate_weave, head=head)
        fx_s = (','.join(fx_ops) + ',') if fx_ops else ''
        # Pan smoothly across a wide photo at 2x height in yuv444p exact=1, then downsample to 1080x1920.
        wh = subprocess.check_output(
            ['magick', 'identify', '-format', '%w %h', norm_path], text=True
        ).strip().split()
        iw, ih = int(wh[0]), int(wh[1])
        target_h = 3840
        scaled_w = int(round(iw * (target_h / ih)))
        if scaled_w < 2560:
            scale_expr = 'scale=2560:-2:flags=lanczos'
        else:
            scale_expr = f'scale=-2:{target_h}:flags=lanczos'
        prog = f'min(1,t/{max(dur, 0.033):.4f})'
        x_expr = f'(iw-2160)*{prog}' if motion == 'pan_lr' else f'(iw-2160)*(1-{prog})'
        hf = 'hflip,' if hflip else ''
        vf = (
            f'{hf}{scale_expr},format=yuv444p,loop=loop={n_frames}:size=1:start=0,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,'
            f"crop=2160:3840:x='{x_expr}':y='(ih-3840)*{fy:.3f}':exact=1,"
            f'scale={OUT_W}:{OUT_H}:flags=lanczos:in_range=auto:out_range=tv,'
            f'setsar=1,format=yuv420p,{grade_str},{fx_s}{tv_tail}'
        )
        cmd = [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-framerate', str(FPS), '-i', norm_path, '-vf', vf, '-r', str(FPS), '-frames:v', str(n_frames),
        ]
    else:
        fx_ops = shot_fx_filters(OUT_W, OUT_H, entry_fx, gate_weave, head=head)
        fx_s = (','.join(fx_ops) + ',') if fx_ops else ''
        ease = str(shot.get('ease') or 'linear').strip().lower()
        is_zoom = motion in ('zoom_in', 'zoom_out') and n_frames > 1 and zoom_amt > 1e-4
        is_slow_zoom = is_zoom and n_frames >= 24 and zoom_amt <= 0.12
        mult = 2 if (is_slow_zoom and fit == 'cover') else (1 if is_slow_zoom else (3 if is_zoom else 1))
        if is_slow_zoom and fit == 'cover':
            mult = 1  # perspective float cubic on 1080x1920 yuv444p is exact subpixel & fast
        canvas = os.path.join(work_dir, 'work', f'canvas_{sid}_{out_base}.jpg')
        # Grade BEFORE matte/instant_print padding so borders and mattes stay untinted.
        pre_graded = fit in ('matte_dark', 'matte_cream', 'instant_print')
        if pre_graded:
            graded_tmp = os.path.join(work_dir, 'work', f'graded_{sid}_{out_base}.png')
            grade_photo_still(norm_path, grade_str, graded_tmp)
            try:
                build_photo_canvas(
                    graded_tmp, canvas, fit, (fx, fy), caption, fdir,
                    scale_mult=mult, matte_color=matte_hex, hflip=hflip,
                )
            finally:
                if os.path.exists(graded_tmp):
                    os.remove(graded_tmp)
        else:
            build_photo_canvas(norm_path, canvas, fit, (fx, fy), caption, fdir, scale_mult=mult, hflip=hflip)
        grade_op = '' if pre_graded else f'{grade_str},'
        if is_zoom:
            zvf = _smooth_zoom_photo_vf(OUT_W, OUT_H, n_frames, zoom_amt, motion, fx, fy, ease=ease, use_perspective=is_slow_zoom)
            vf = f'{zvf},{grade_op}{fx_s}{tv_tail}'
        else:
            vf = (
                f'scale={OUT_W}:{OUT_H}:flags=lanczos:in_range=pc:out_range=tv,'
                f'setsar=1,format=yuv420p,{grade_op}'
                f'loop=loop={n_frames}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,'
                f'{fx_s}{tv_tail}'
            )
        cmd = [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-framerate', str(FPS), '-i', canvas, '-vf', vf, '-r', str(FPS), '-frames:v', str(n_frames),
        ]

    cmd += [
        '-an', '-map_metadata', '-1',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-bf', '0',
        '-threads', str(min(4, os.cpu_count() or 4)),
        '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p',
        '-color_range', 'tv', '-colorspace', 'bt709',
        '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-video_track_timescale', '15360',
        out_path,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())


def render_split2_shot(
    shot: dict[str, Any],
    top_path: str,
    bot_path: str,
    n_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
    matte_color: str = '',
) -> None:
    """Render a 2-up stacked vertical collage of two photos (great for horizontal shots)."""
    gutter = int(shot.get('gutter', 10))
    bg_raw = str(shot.get('bg') or matte_color or '#11100F').strip()
    if bg_raw.startswith('#'):
        r_c, g_c, b_c = parse_hex_rgb(bg_raw, 'split2 bg')
        bg = f'#{r_c:02X}{g_c:02X}{b_c:02X}'
    else:
        bg = bg_raw
    half_h = (OUT_H - gutter) // 2
    out_base = os.path.basename(out_path)
    canvas = os.path.join(work_dir, 'work', f"split_{shot['id']}_{out_base}.jpg")
    top_g = os.path.join(work_dir, 'work', f"split_top_{shot['id']}_{out_base}.png")
    bot_g = os.path.join(work_dir, 'work', f"split_bot_{shot['id']}_{out_base}.png")
    # Grade panes before compositing so the gutter background stays untinted.
    grade_photo_still(top_path, grade_str, top_g)
    try:
        grade_photo_still(bot_path, grade_str, bot_g)
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W * 2}x{OUT_H * 2}', f'xc:{bg}',
                '(', top_g, '-resize', f'{OUT_W * 2}x{half_h * 2}^',
                '-gravity', 'center', '-extent', f'{OUT_W * 2}x{half_h * 2}', ')',
                '-gravity', 'North', '-composite',
                '(', bot_g, '-resize', f'{OUT_W * 2}x{half_h * 2}^',
                '-gravity', 'center', '-extent', f'{OUT_W * 2}x{half_h * 2}', ')',
                '-gravity', 'South', '-composite',
                '-quality', '95', canvas,
            ],
            check=True,
        )
    finally:
        for tmp in (top_g, bot_g):
            if os.path.exists(tmp):
                os.remove(tmp)
    motion = shot.get('motion', 'zoom_in')
    sp_zoom = max(0.0, float(shot.get('zoom', 0.04)))
    if motion in ('zoom_in', 'zoom_out') and n_frames > 1 and sp_zoom > 1e-4:
        use_p = n_frames >= 24 and sp_zoom <= 0.12
        zvf = _smooth_zoom_photo_vf(OUT_W, OUT_H, n_frames, sp_zoom, motion, 0.5, 0.5, ease=str(shot.get('ease') or 'linear'), use_perspective=use_p)
        pre_s = f'scale={OUT_W}:{OUT_H}:flags=lanczos,' if use_p else ''
        vf = (
            f'{pre_s}{zvf},'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p'
        )
        inp = ['-framerate', str(FPS), '-i', canvas]
    else:
        vf = (
            f'scale={OUT_W}:{OUT_H}:flags=lanczos:in_range=pc:out_range=tv,'
            f'setsar=1,format=yuv420p,loop=loop={n_frames}:size=1:start=0,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,'
            'scale=in_range=auto:out_range=tv,'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p'
        )
        inp = ['-framerate', str(FPS), '-i', canvas]
    r = subprocess.run(
        [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            *inp, '-vf', vf, *_inter_enc_args(n_frames),
            out_path,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())


def render_grid4_peel_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    tail: int,
    base_frames: int,
    grade_str: str,
    out_path: str,
) -> None:
    """Render a clockwise 2x2 zero-gutter quadrant build-and-peel transition shot."""
    sid = shot['id']
    n_frames = base_frames + head + tail
    out_dur = n_frames / FPS
    base_dur = base_frames / FPS
    t0 = float(shot['t0'])

    def _norm_item(val: Any, label: str) -> dict[str, Any]:
        if isinstance(val, str):
            return {'src': val}
        if isinstance(val, dict) and val.get('src'):
            return val
        die(f'grid4_peel shot {sid} {label} must be {{src, ss?}}')
        return {}

    base_a = _norm_item(shot.get('base_a'), 'base_a')
    base_b = _norm_item(shot.get('base_b'), 'base_b')
    raw_tiles = shot.get('tiles') or []
    if not isinstance(raw_tiles, list) or len(raw_tiles) != 4:
        die(f'grid4_peel shot {sid} requires exactly 4 tiles (TL, TR, BR, BL)')
    tiles = [_norm_item(raw_tiles[i], f'tiles[{i}]') for i in range(4)]

    raw_st = shot.get('step_times')
    if raw_st is None:
        st = [k * base_dur / 8.0 for k in range(8)]
    else:
        if not isinstance(raw_st, list) or len(raw_st) not in (7, 8):
            die(f'grid4_peel shot {sid} step_times must have 7 or 8 floats')
        st = [float(x) for x in raw_st]
        # Accept either absolute film timestamps or shot-relative seconds.
        if t0 > 0 and st[0] >= t0 - 0.02 and st[-1] > base_dur + 0.05:
            st = [x - t0 for x in st]
        if len(st) == 7:
            st = (st + [base_dur]) if st[0] <= 0.02 else ([0.0] + st)
        for i in range(7):
            if st[i] > st[i + 1]:
                die(f'grid4_peel shot {sid} step_times must be non-decreasing (got {raw_st})')
    sf = [max(0, min(n_frames, head + int(round(x * FPS)))) for x in st]

    gutter = max(0, min(24, int(shot.get('gutter', 0))))
    border = max(0, min(32, int(shot.get('border', shot.get('outer_border', 0)))))
    gutter_color = str(shot.get('gutter_color') or shot.get('bg') or '#F6F0E4').strip()
    parse_hex_rgb(gutter_color, f'grid4_peel shot {sid} gutter_color')
    tw_q = ((OUT_W - 2 * border - gutter) // 2) // 2 * 2 if (gutter > 0 or border > 0) else (OUT_W // 2)
    th_q = ((OUT_H - 2 * border - gutter) // 2) // 2 * 2 if (gutter > 0 or border > 0) else (OUT_H // 2)

    inputs: list[str] = []
    fc_parts: list[str] = []
    specs = [
        (base_a, OUT_W, OUT_H, 'ba'),
        (base_b, OUT_W, OUT_H, 'bb'),
        (tiles[0], tw_q, th_q, 'q0'),  # TL
        (tiles[1], tw_q, th_q, 'q1'),  # TR
        (tiles[2], tw_q, th_q, 'q2'),  # BR
        (tiles[3], tw_q, th_q, 'q3'),  # BL
    ]
    for idx, (item, tw, th, lbl) in enumerate(specs):
        sk = str(item['src'])
        foc = item.get('focus', [0.5, 0.5])
        fx = max(0.0, min(1.0, float(foc[0])))
        fy = max(0.0, min(1.0, float(foc[1])))
        hf = 'hflip,' if item.get('hflip') else ''
        if sk in p_by_key:
            pp = resolve_inside(norm_dir, p_by_key[sk]['norm'])
            inputs += ['-framerate', str(FPS), '-i', pp]
            fc_parts.append(
                f'[{idx}:v]{hf}scale={tw}:{th}:force_original_aspect_ratio=increase:'
                f'flags=lanczos:in_range=pc:out_range=tv,'
                f"crop={tw}:{th}:x='(iw-{tw})*{fx:.3f}':y='(ih-{th})*{fy:.3f}',"
                f'setsar=1,format=yuv420p,loop=loop={n_frames + 2}:size=1:start=0,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB,fps={FPS},'
                f'trim=end_frame={n_frames},setpts=PTS-STARTPTS,settb=1/{FPS}[{lbl}]'
            )
        elif sk in v_by_key:
            vi = v_by_key[sk]
            vp = resolve_inside(raw_dir, vi['name'])
            ss = float(item.get('ss', 0.0))
            if ss < 0 or ss >= float(vi['dur']):
                die(f"grid4_peel shot {sid} {lbl} ss={ss} out of range for {vi['name']} ({vi['dur']}s)")
            pre_seek = max(0.0, ss - 0.5)
            rel_ss = ss - pre_seek
            tm = f'{hdr_tonemap_filter()},' if vi.get('hdr') else ''
            # Start base_b and each tile playing from its `ss` right when it first becomes visible.
            delay_f = (
                sf[4] if lbl == 'bb'
                else sf[int(lbl[1])] if lbl.startswith('q')
                else 0
            )
            start_pad = f'start={delay_f}:start_mode=clone:' if delay_f > 0 else ''
            inputs += ['-ss', f'{pre_seek:.4f}', '-i', vp]
            fc_parts.append(
                f'[{idx}:v]trim=start={rel_ss:.4f}:duration={out_dur + 0.25:.4f},setpts=PTS-STARTPTS,'
                f'{hf}{tm}scale={tw}:{th}:force_original_aspect_ratio=increase:'
                f'flags=lanczos:in_range=auto:out_range=tv,'
                f"crop={tw}:{th}:x='(iw-{tw})*{fx:.3f}':y='(ih-{th})*{fy:.3f}',"
                f'setsar=1,format=yuv420p,fps={FPS},'
                f'tpad={start_pad}stop_mode=clone:stop_duration={out_dur + 0.35:.3f},'
                f'trim=end_frame={n_frames},setpts=PTS-STARTPTS,settb=1/{FPS}[{lbl}]'
            )
        else:
            die(f'grid4_peel shot {sid} references unknown source {sk!r}')

    # Swap base_a -> base_b at sf[3] while all 4 tiles cover the screen (sf[3]..sf[4]).
    fc_parts.append(f"[ba][bb]overlay=0:0:eof_action=pass:enable='gte(n,{sf[3]})'[g0]")
    coords = (
        [(border, border), (OUT_W - border - tw_q, border), (OUT_W - border - tw_q, OUT_H - border - th_q), (border, OUT_H - border - th_q)]
        if (gutter > 0 or border > 0)
        else [(0, 0), (OUT_W // 2, 0), (OUT_W // 2, OUT_H // 2), (0, OUT_H // 2)]
    )
    cur = 'g0'
    for qi, (qx, qy) in enumerate(coords):
        nxt = f'g{qi + 1}'
        fc_parts.append(
            f"[{cur}][q{qi}]overlay={qx}:{qy}:eof_action=pass:"
            f"enable='gte(n,{sf[qi]})*lt(n,{sf[qi + 4]})'[{nxt}]"
        )
        cur = nxt

    fx_ops = shot_fx_filters(
        OUT_W, OUT_H, str(shot.get('entry_fx') or 'none'), bool(shot.get('gate_weave', False)), head=head
    )
    fx_s = (','.join(fx_ops) + ',') if fx_ops else ''
    # Draw optional untinted post-grade gutter crosshair & outer border during active 2x2 span.
    gb_ops: list[str] = []
    if gutter > 0 or border > 0:
        gc_ff = '0x' + gutter_color[1:]
        en_gb = f'between(n,{sf[0]},{max(sf[0], sf[7] - 1)})'
        need_444_g = (gutter % 2 == 1) or (border % 2 == 1)
        if need_444_g:
            gb_ops.append('format=yuv444p')
        if gutter > 0:
            gx_m = border + tw_q
            gw_m = max(gutter, OUT_W - 2 * border - 2 * tw_q)
            gy_m = border + th_q
            gh_m = max(gutter, OUT_H - 2 * border - 2 * th_q)
            gb_ops.append(f"drawbox=x={gx_m}:y=0:w={gw_m}:h={OUT_H}:color={gc_ff}:t=fill:enable='{en_gb}'")
            gb_ops.append(f"drawbox=x=0:y={gy_m}:w={OUT_W}:h={gh_m}:color={gc_ff}:t=fill:enable='{en_gb}'")
        if border > 0:
            gb_ops.append(f"drawbox=x=0:y=0:w={OUT_W}:h={border}:color={gc_ff}:t=fill:enable='{en_gb}'")
            gb_ops.append(f"drawbox=x=0:y={OUT_H - border}:w={OUT_W}:h={border}:color={gc_ff}:t=fill:enable='{en_gb}'")
            gb_ops.append(f"drawbox=x=0:y=0:w={border}:h={OUT_H}:color={gc_ff}:t=fill:enable='{en_gb}'")
            gb_ops.append(f"drawbox=x={OUT_W - border}:y=0:w={border}:h={OUT_H}:color={gc_ff}:t=fill:enable='{en_gb}'")
        if need_444_g:
            gb_ops.append('format=yuv420p')
    gb_s = (','.join(gb_ops) + ',') if gb_ops else ''
    fc_parts.append(
        f'[{cur}]fps={FPS},tpad=stop_mode=clone:stop_duration=0.25,'
        f'trim=end_frame={n_frames},setpts=PTS-STARTPTS,settb=1/{FPS},'
        f'{grade_str},{fx_s}{gb_s}scale=in_range=auto:out_range=tv,'
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
        'format=yuv420p[vo]'
    )
    r = subprocess.run(
        [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-reinit_filter', '0',
            *inputs, '-filter_complex', ';'.join(fc_parts),
            '-map', '[vo]', *_inter_enc_args(n_frames),
            out_path,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())


def render_triptych_v_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    tail: int,
    base_frames: int,
    grade_str: str,
    out_path: str,
    in_zine: bool = False,
    gutter: int = 12,
    bg_hex: str = '#F5F0E6',
) -> None:
    """Render a 3-up stacked horizontal video/photo triptych (full 1080x1920 or inside 968x890 zine)."""
    sid = shot['id']
    n_frames = base_frames + head + tail
    out_dur = n_frames / FPS
    base_dur = base_frames / FPS
    raw_srcs = shot.get('srcs') or []
    if not isinstance(raw_srcs, list) or len(raw_srcs) != 3:
        die(f'triptych_v shot {sid} requires srcs with exactly 3 items ({{src, ss?, focus?, hflip?}})')
    items: list[dict[str, Any]] = []
    for i, val in enumerate(raw_srcs):
        if isinstance(val, str):
            items.append({'src': val})
        elif isinstance(val, dict) and val.get('src'):
            items.append(val)
        else:
            die(f'triptych_v shot {sid} srcs[{i}] must be a tag/name or {{src, ss?, focus?, hflip?}}')

    gutter = max(0, (int(gutter) // 2) * 2)
    outer_pad = 0 if in_zine else max(0, (int(shot.get('outer_pad', 0)) // 2) * 2)
    box_w, box_h, box_x, box_y = (968, 890, 56, 470) if in_zine else (OUT_W - 2 * outer_pad, OUT_H - 2 * outer_pad, outer_pad, outer_pad)
    avail_h = max(6, box_h - 2 * gutter)
    h0 = max(2, (avail_h // 3) // 2 * 2)
    h2 = h0
    h1 = max(2, (avail_h - h0 - h2) // 2 * 2)
    if h0 + h1 + h2 + 2 * gutter < box_h:
        h1 += 2
    heights = [h0, h1, h2]
    ys = [0, h0 + gutter, h0 + gutter + h1 + gutter]
    need_444 = any(v % 2 == 1 for v in (*heights, *ys, gutter, box_w, box_h))
    work_fmt = 'yuv444p' if need_444 else 'yuv420p'
    bg_ff = '0x' + bg_hex[1:]

    inputs: list[str] = []
    fc_parts: list[str] = [
        f'color=c={bg_ff}:s={box_w}x{box_h}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
        f'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format={work_fmt},'
        f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[tbase]'
    ]
    for idx, (item, sh_h) in enumerate(zip(items, heights)):
        sk = str(item['src'])
        foc = item.get('focus', [0.5, 0.5])
        fx = max(0.0, min(1.0, float(foc[0])))
        fy = max(0.0, min(1.0, float(foc[1])))
        hf = 'hflip,' if item.get('hflip') else ''
        crop_ex = str(item.get('crop') or '').strip()
        cr_pre = f'{crop_ex},' if crop_ex else ''
        sg_name = item.get('grade')
        if sg_name:
            if sg_name not in GRADES:
                die(f"Unknown grade {sg_name!r} in triptych_v shot {sid} srcs[{idx}]")
            sg_str = GRADES[sg_name]
        else:
            sg_str = grade_str
        # Grade each strip BEFORE compositing onto the untinted bg canvas so gutters stay clean.
        if sk in p_by_key:
            pp = resolve_inside(norm_dir, p_by_key[sk]['norm'])
            inputs += ['-framerate', str(FPS), '-i', pp]
            p_mot = str(item.get('motion') or shot.get('motion') or ('zoom_in' if idx % 2 == 0 else 'zoom_out')).strip().lower()
            p_dr = max(0.0, min(0.15, float(item.get('drift', shot.get('drift', 0.045)))))
            if p_mot in ('zoom_in', 'zoom_out') and p_dr > 0.002 and n_frames > 1:
                zvf = _smooth_zoom_photo_vf(box_w, sh_h, n_frames, p_dr, p_mot, 0.5, 0.5, use_perspective=(n_frames >= 16))
                fc_parts.append(
                    f'[{idx}:v]{hf}{cr_pre}scale={box_w}:{sh_h}:force_original_aspect_ratio=increase:'
                    'flags=lanczos:in_range=pc:out_range=tv,'
                    f"crop={box_w}:{sh_h}:x='(iw-{box_w})*{fx:.3f}':y='(ih-{sh_h})*{fy:.3f}',"
                    f'{zvf},{sg_str},scale=in_range=auto:out_range=tv,'
                    'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                    f'format={work_fmt},trim=end_frame={n_frames}[ts{idx}]'
                )
            else:
                fc_parts.append(
                    f'[{idx}:v]{hf}{cr_pre}scale={box_w}:{sh_h}:force_original_aspect_ratio=increase:'
                    'flags=lanczos:in_range=pc:out_range=tv,'
                    f"crop={box_w}:{sh_h}:x='(iw-{box_w})*{fx:.3f}':y='(ih-{sh_h})*{fy:.3f}',"
                    f'setsar=1,format=yuv420p,{sg_str},'
                    'scale=in_range=auto:out_range=tv,'
                    'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                    f'format={work_fmt},loop=loop={n_frames + 2}:size=1:start=0,'
                    f'fps={FPS},settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[ts{idx}]'
                )
        elif sk in v_by_key:
            vi = v_by_key[sk]
            vp = resolve_inside(raw_dir, vi['name'])
            ss = float(item.get('ss', 0.0))
            if ss < 0 or ss >= float(vi['dur']):
                die(f"triptych_v shot {sid} srcs[{idx}] ss={ss} out of range for {vi['name']} ({vi['dur']}s)")
            if item.get('se') is not None:
                se = float(item['se'])
                if se <= ss or se > float(vi['dur']) + 0.05:
                    die(f"triptych_v shot {sid} srcs[{idx}] invalid bounds {ss}..{se}")
                spd = (se - ss) / base_dur
                ss_adj = max(0.0, ss - (head / FPS) * spd)
                se_adj = min(float(vi['dur']), se + (tail / FPS) * spd)
                src_dur = max(0.05, se_adj - ss_adj)
                pts_f = out_dur / src_dur
            else:
                spd = max(0.1, float(item.get('speed', 1.0)))
                ss_adj = max(0.0, ss - (head / FPS) * spd)
                src_dur = max(0.05, min(float(vi['dur']) - ss_adj, out_dur * spd + 0.25))
                pts_f = 1.0 / spd
            pre_seek = max(0.0, ss_adj - 0.5)
            rel_ss = ss_adj - pre_seek
            tm = f'{hdr_tonemap_filter()},' if vi.get('hdr') else ''
            pts_op = f'setpts={pts_f:.6f}*PTS,' if abs(pts_f - 1.0) > 0.005 else ''
            inputs += ['-ss', f'{pre_seek:.4f}', '-i', vp]
            fc_parts.append(
                f'[{idx}:v]trim=start={rel_ss:.4f}:duration={src_dur:.4f},setpts=PTS-STARTPTS,'
                f'{hf}{cr_pre}{tm}scale={box_w}:{sh_h}:force_original_aspect_ratio=increase:'
                'flags=lanczos:in_range=auto:out_range=tv,'
                f"crop={box_w}:{sh_h}:x='(iw-{box_w})*{fx:.3f}':y='(ih-{sh_h})*{fy:.3f}',"
                f'setsar=1,format=yuv420p,{pts_op}fps={FPS},'
                f'tpad=stop_mode=clone:stop_duration={out_dur + 0.35:.3f},'
                f'fps={FPS},settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames},'
                f'{sg_str},scale=in_range=auto:out_range=tv,'
                'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                f'format={work_fmt}[ts{idx}]'
            )
        else:
            die(f'triptych_v shot {sid} references unknown source {sk!r}')

    cur = 'tbase'
    for idx, yy in enumerate(ys):
        nxt = f'tm{idx}'
        fc_parts.append(f'[{cur}][ts{idx}]overlay=0:{yy}:eof_action=pass[{nxt}]')
        cur = nxt

    post = [
        'format=yuv420p',
        f'fps={FPS}',
        f'settb=1/{FPS}',
        f'setpts=N/{FPS}/TB',
        f'trim=end_frame={n_frames}',
    ]
    is_sp = bool(shot.get('step_print', False))
    if is_sp:
        post += _step_print_ops(n_frames)
    raw_trail = shot.get('trail', False)
    if raw_trail:
        dec = (0.28 if is_sp else 0.50) if isinstance(raw_trail, bool) else max(0.10, min(0.85, float(raw_trail)))
        post.append(f'lagfun=decay={dec:.3f}')
    post += shot_fx_filters(
        box_w, box_h, str(shot.get('entry_fx') or 'none'), bool(shot.get('gate_weave', False)), head=head
    )
    post += [
        'scale=in_range=auto:out_range=tv',
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
        'format=yuv420p',
    ]
    if in_zine or outer_pad > 0:
        post += _pad_frame_ops(box_y, bg_ff, fx_left=box_x)
    fc_parts.append(f"[{cur}]{','.join(post)}[vo]")

    r = subprocess.run(
        [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-reinit_filter', '0',
            *inputs, '-filter_complex', ';'.join(fc_parts),
            '-map', '[vo]', *_inter_enc_args(n_frames),
            out_path,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())


def _append_media_input_fc(
    item: dict[str, Any],
    w: int,
    h: int,
    n_frames: int,
    grade_str: str,
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    inputs: list[str],
    fc_parts: list[str],
    out_lbl: str,
    ctx_label: str = 'shot',
    work_fmt: str = 'yuv420p',
    drift: float = 0.0,
    drift_dir: str = 'in',
    start_frame: int = 0,
    head_s: float = 0.0,
) -> None:
    """Append an FFmpeg video or photo input and normalized wxh CFR filter chain ending in [out_lbl]."""
    sk = str(item['src'])
    foc = item.get('focus', [0.5, 0.5])
    fx = max(0.0, min(1.0, float(foc[0])))
    fy = max(0.0, min(1.0, float(foc[1])))
    hf = 'hflip,' if item.get('hflip') else ''
    crop_ex = str(item.get('crop') or '').strip()
    cr_pre = f'{crop_ex},' if crop_ex else ''
    gn = item.get('grade')
    if gn:
        if gn not in GRADES:
            die(f'Unknown grade {gn!r} in {ctx_label}')
        g_use = GRADES[gn]
    else:
        g_use = grade_str
    w_e = max(2, (int(w) // 2) * 2)
    h_e = max(2, (int(h) // 2) * 2)
    dr = max(0.0, min(0.18, float(drift)))
    out_dur = max(1.0 / FPS, n_frames / FPS)
    in_idx = sum(1 for tok in inputs if tok == '-i')

    if dr > 0.002 and n_frames > 1:
        sw = max(w_e + 2, int(math.ceil(w_e * (1.0 + dr + 0.015))) // 2 * 2)
        sh = max(h_e + 2, int(math.ceil(h_e * (1.0 + dr + 0.015))) // 2 * 2)
    else:
        sw, sh = w_e, h_e

    def _drift_ops() -> str:
        if dr <= 0.002 or n_frames <= 1:
            return ''
        denom = max(1, n_frames - 1)
        prog = f'clip(n/{denom},0,1)'
        # Upscale to 2x yuv444p before crop to eliminate 1x 2-pixel staircase jitter on slow video drift.
        sw2, sh2 = sw * 2, sh * 2
        we2, he2 = w_e * 2, h_e * 2
        if drift_dir == 'left':
            return (
                f'scale={sw2}:{sh2}:flags=lanczos,format=yuv444p,'
                f"crop={we2}:{he2}:x='round((iw-{we2})*{prog})':y='(ih-{he2})/2':exact=1,"
                f'scale={w_e}:{h_e}:flags=lanczos,format=yuv420p,'
            )
        if drift_dir == 'right':
            return (
                f'scale={sw2}:{sh2}:flags=lanczos,format=yuv444p,'
                f"crop={we2}:{he2}:x='round((iw-{we2})*(1-{prog}))':y='(ih-{he2})/2':exact=1,"
                f'scale={w_e}:{h_e}:flags=lanczos,format=yuv420p,'
            )
        if drift_dir == 'out':
            return (
                f'scale={sw2}:{sh2}:flags=lanczos,format=yuv444p,'
                f"crop=w='round({we2}*(1+{dr:.4f}*{prog}))':"
                f"h='round({he2}*(1+{dr:.4f}*{prog}))':"
                f"x='round((iw-ow)/2)':y='round((ih-oh)/2)':exact=1,"
                f'scale={w_e}:{h_e}:flags=lanczos,format=yuv420p,'
            )
        return (
            f'scale={sw2}:{sh2}:flags=lanczos,format=yuv444p,'
            f"crop=w='round({we2}*(1+{dr:.4f}*(1-{prog})))':"
            f"h='round({he2}*(1+{dr:.4f}*(1-{prog})))':"
            f"x='round((iw-ow)/2)':y='round((ih-oh)/2)':exact=1,"
            f'scale={w_e}:{h_e}:flags=lanczos,format=yuv420p,'
        )

    pts_shift = f',setpts=PTS+{start_frame}/{FPS}/TB' if start_frame > 0 else ''
    if sk in p_by_key:
        pp = resolve_inside(norm_dir, p_by_key[sk]['norm'])
        inputs += ['-framerate', str(FPS), '-i', pp]
        if dr > 0.002 and n_frames > 1 and drift_dir in ('in', 'out'):
            zvf = _smooth_zoom_photo_vf(w_e, h_e, n_frames, dr, 'zoom_in' if drift_dir == 'in' else 'zoom_out', 0.5, 0.5, use_perspective=(n_frames >= 16 and dr <= 0.12))
            sm = 1 if (n_frames >= 16 and dr <= 0.12) else 3
            fc_parts.append(
                f'[{in_idx}:v]{hf}{cr_pre}scale={w_e * sm}:{h_e * sm}:force_original_aspect_ratio=increase:'
                'flags=lanczos:in_range=pc:out_range=tv,'
                f"crop={w_e * sm}:{h_e * sm}:x='(iw-{w_e * sm})*{fx:.3f}':y='(ih-{h_e * sm})*{fy:.3f}',"
                f'{zvf},{g_use},'
                'scale=in_range=auto:out_range=tv,'
                'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                f'format={work_fmt},settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}{pts_shift}[{out_lbl}]'
            )
        else:
            fc_parts.append(
                f'[{in_idx}:v]{hf}{cr_pre}scale={sw}:{sh}:force_original_aspect_ratio=increase:'
                'flags=lanczos:in_range=pc:out_range=tv,'
                f"crop={sw}:{sh}:x='(iw-{sw})*{fx:.3f}':y='(ih-{sh})*{fy:.3f}',"
                f'setsar=1,format=yuv420p,{g_use},'
                f'loop=loop={n_frames + 2}:size=1:start=0,fps={FPS},settb=1/{FPS},setpts=N/{FPS}/TB,'
                f'trim=end_frame={n_frames},{_drift_ops()}setsar=1,scale=in_range=auto:out_range=tv,'
                'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                f'format={work_fmt}{pts_shift}[{out_lbl}]'
            )
    elif sk in v_by_key:
        vi = v_by_key[sk]
        vp = resolve_inside(raw_dir, vi['name'])
        vdur = max(0.05, float(vi['dur']))
        ss = float(item.get('ss', 0.0))
        ss_adj = max(0.0, min(max(0.0, vdur - 0.05), ss - max(0.0, head_s)))
        spd = max(0.1, float(item.get('speed', 1.0)))
        src_dur = max(0.05, min(vdur - ss_adj, out_dur * spd + 0.30))
        pre_seek = max(0.0, ss_adj - 0.5)
        rel_ss = ss_adj - pre_seek
        tm = f'{hdr_tonemap_filter()},' if vi.get('hdr') else ''
        pts_op = f'setpts={1.0 / spd:.6f}*PTS,' if abs(spd - 1.0) > 0.005 else ''
        inputs += ['-ss', f'{pre_seek:.4f}', '-i', vp]
        fc_parts.append(
            f'[{in_idx}:v]trim=start={rel_ss:.4f}:duration={src_dur:.4f},setpts=PTS-STARTPTS,'
            f'{hf}{cr_pre}{tm}scale={sw}:{sh}:force_original_aspect_ratio=increase:'
            'flags=lanczos:in_range=auto:out_range=tv,'
            f"crop={sw}:{sh}:x='(iw-{sw})*{fx:.3f}':y='(ih-{sh})*{fy:.3f}',"
            f'setsar=1,format=yuv420p,{pts_op}fps={FPS},'
            f'tpad=stop_mode=clone:stop_duration={out_dur + 0.35:.3f},'
            f'fps={FPS},settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames},'
            f'{g_use},{_drift_ops()}setsar=1,scale=in_range=auto:out_range=tv,'
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            f'format={work_fmt}{pts_shift}[{out_lbl}]'
        )
    else:
        die(f'{ctx_label} references unknown source {sk!r}')


def _make_textured_matte_png(out_png: str, bg_hex: str, grain_pct: float = 2.5, seed: int = 14) -> None:
    r, g, b = parse_hex_rgb(bg_hex, 'matte bg_hex')
    hx = f'#{r:02X}{g:02X}{b:02X}'
    gp = max(0.0, min(15.0, float(grain_pct)))
    dst = f'PNG24:{out_png}' if out_png.lower().endswith('.png') else out_png
    if gp <= 0.05:
        subprocess.run(['magick', '-size', f'{OUT_W}x{OUT_H}', f'xc:{hx}', dst], check=True)
        return
    # Native 1x monochrome grain blended via SoftLight + subtle warm-charcoal radial vignette.
    att = f'{max(0.18, gp * 0.14):.4f}'
    subprocess.run(
        [
            'magick', '-size', f'{OUT_W}x{OUT_H}', f'xc:{hx}',
            '(', '-size', f'{OUT_W}x{OUT_H}', 'radial-gradient:rgba(255,246,232,0.06)-rgba(0,0,0,0.34)', ')',
            '-compose', 'Over', '-composite',
            '(', '-seed', str(int(seed)), '-size', f'{OUT_W}x{OUT_H}', 'xc:#808080',
            '-attenuate', att, '+noise', 'Gaussian', '-colorspace', 'Gray', '-colorspace', 'sRGB', ')',
            '-compose', 'SoftLight', '-composite', '-compose', 'Over',
            dst,
        ],
        check=True,
    )


def _render_print_card_png(
    src_png: str,
    out_png: str,
    card_w: int,
    card_h: int | None,
    border_px: int,
    border_hex: str,
    angle: float,
    tape: bool,
    focus: tuple[float, float],
    seed: int = 0,
) -> tuple[int, int]:
    """Render a bordered, shadowed, rotated photo/video print PNG32 (returns final w, h)."""
    wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', src_png], text=True).strip().split()
    iw, ih = max(1, int(wh[0])), max(1, int(wh[1]))
    pw = max(80, int(round(card_w)))
    if card_h is not None and int(card_h) > 0:
        ph = max(80, int(round(card_h)))
    else:
        aspect = max(0.62, min(1.58, ih / iw))
        ph = max(80, int(round(pw * aspect)))
    bp = max(0, int(border_px))
    fx = max(0.0, min(1.0, float(focus[0])))
    fy = max(0.0, min(1.0, float(focus[1])))
    s = max(pw / iw, ph / ih)
    rw, rh = int(math.ceil(iw * s)), int(math.ceil(ih * s))
    ox = int(round((rw - pw) * fx))
    oy = int(round((rh - ph) * fy))

    cmd = [
        'magick', src_png, '-resize', f'{rw}x{rh}!',
        '-crop', f'{pw}x{ph}+{ox}+{oy}', '+repage',
    ]
    if bp > 0:
        cmd += [
            '-fill', 'none', '-stroke', 'rgba(0,0,0,0.10)', '-strokewidth', '1',
            '-draw', f'rectangle 0,0 {pw - 1},{ph - 1}', '-stroke', 'none',
            '-bordercolor', border_hex, '-border', f'{bp}x{bp}',
            '-fill', 'none', '-stroke', 'rgba(0,0,0,0.18)', '-strokewidth', '1',
            '-draw', f'rectangle 0,0 {pw + 2 * bp - 1},{ph + 2 * bp - 1}', '-stroke', 'none',
        ]
    # Soft drop shadow + optional translucent masking-tape corner strip before rotation.
    fw, fh = pw + 2 * bp, ph + 2 * bp
    cmd = [
        'magick', '(', *cmd[1:], ')',
    ]
    if tape:
        pad_t = 22
        tw_t = max(72, min(132, fw // 4))
        th_t = max(24, min(34, tw_t // 4))
        ang_t = -26 if (seed % 2 == 0) else 26
        gx_t = pad_t + (10 if (seed % 2 == 0) else max(0, fw - tw_t - 10))
        cmd += [
            '-bordercolor', 'none', '-border', f'{pad_t}x{pad_t}',
            '(', '-size', f'{tw_t}x{th_t}', 'xc:rgba(244,234,206,0.68)',
            '-background', 'none', '-rotate', str(ang_t), ')',
            '-gravity', 'NorthWest', '-geometry', f'{gx_t:+d}+4', '-compose', 'Over', '-composite',
        ]
    cmd += [
        '-background', 'none', '-virtual-pixel', 'transparent',
        '+distort', 'SRT', f'{angle:.2f}', '+repage',
        '(', '+clone', '-background', 'rgba(0,0,0,0.88)', '-shadow', '38x26+0+14', ')',
        '+swap', '(', '+clone', '-background', 'rgba(0,0,0,0.92)', '-shadow', '62x4+0+3', ')',
        '+swap', '-background', 'none', '-layers', 'merge', '+repage',
        f'PNG32:{out_png}',
    ]
    subprocess.run(cmd, check=True)
    owh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', out_png], text=True).strip().split()
    return int(owh[0]), int(owh[1])


def _encode_jpg_seq_segment(frame_paths: list[str], out_mp4: str, seg_dir: str, hold_grain: bool = False) -> None:
    """Encode a list of 1080x1920 JPEG/PNG frame paths into an exact CFR intermediate MP4."""
    os.makedirs(seg_dir, exist_ok=True)
    ext = '.png' if frame_paths[0].lower().endswith('.png') else '.jpg'
    for fi, sp in enumerate(frame_paths):
        dst = os.path.join(seg_dir, f'f_{fi:04d}{ext}')
        if os.path.lexists(dst):
            os.remove(dst)
        os.symlink(sp, dst)
    hg = ',noise=c0s=2:c0f=t+u' if hold_grain else ''
    vf = (
        f'scale={OUT_W}:{OUT_H}:in_range=pc:out_range=tv:out_color_matrix=bt709,'
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
        f'format=yuv420p{hg},setsar=1,settb=1/{FPS},setpts=N/{FPS}/TB'
    )
    r = subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
         '-framerate', str(FPS), '-i', os.path.join(seg_dir, f'f_%04d{ext}'),
         '-vf', vf, *_inter_enc_args(len(frame_paths)), out_mp4],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f'seq encode failed: {r.stderr.strip()}')


def _render_dive_transition_frame(
    pre_canvas: str,
    full_still: str,
    out_jpg: str,
    cx: int,
    cy: int,
    pw: int,
    ph: int,
    border_px: int,
    border_hex: str,
    angle: float,
    bg_hex: str,
    e: float,
) -> None:
    """Render one frame of a print_stack dive zoom (e=0 resting tilted print, e=1 full-bleed 1080x1920)."""
    e = max(0.0, min(1.0, float(e)))
    s0 = max(pw / OUT_W, ph / OUT_H)
    w0 = pw / s0
    h0 = ph / s0
    scale_e = s0 + (1.0 - s0) * e
    bg_sc = scale_e / s0
    cur_x = cx + (OUT_W / 2.0 - cx) * e
    cur_y = cy + (OUT_H / 2.0 - cy) * e
    bg_rot = -angle * e
    card_rot = angle * (1.0 - e)
    win_w = max(2, min(OUT_W, int(round(w0 + (OUT_W - w0) * e))))
    win_h = max(2, min(OUT_H, int(round(h0 + (OUT_H - h0) * e))))
    ox = (OUT_W - win_w) // 2
    oy = (OUT_H - win_h) // 2
    disp_w = max(2, int(round(win_w * scale_e)))
    disp_h = max(2, int(round(win_h * scale_e)))
    bp_e = max(0, int(round(border_px * bg_sc)))
    card_ops = [
        full_still, '-crop', f'{win_w}x{win_h}+{ox}+{oy}', '+repage',
        '-resize', f'{disp_w}x{disp_h}!',
    ]
    if bp_e > 0:
        card_ops += ['-bordercolor', border_hex, '-border', f'{bp_e}x{bp_e}']
    if abs(card_rot) > 0.05:
        card_ops += ['-background', 'none', '-virtual-pixel', 'transparent',
                     '+distort', 'SRT', f'{card_rot:.3f}', '+repage']
    if e < 0.96:
        sh_a_c = int(round(62 * (1.0 - e)))
        sh_a_a = int(round(38 * (1.0 - e)))
        if sh_a_c >= 4:
            card_ops += [
                '(', '+clone', '-background', 'rgba(0,0,0,0.88)', '-shadow', f'{sh_a_a}x22+0+12', ')',
                '+swap', '(', '+clone', '-background', 'rgba(0,0,0,0.92)', '-shadow', f'{sh_a_c}x4+0+3', ')',
                '+swap', '-background', 'none', '-layers', 'merge', '+repage',
            ]
    gx = int(round(cur_x - OUT_W / 2.0))
    gy = int(round(cur_y - OUT_H / 2.0))
    srt = f'{cx:.2f},{cy:.2f} {bg_sc:.5f} {bg_rot:.3f} {cur_x:.2f},{cur_y:.2f}'
    out_tok = [f'PNG24:{out_jpg}'] if out_jpg.lower().endswith('.png') else ['-quality', '94', out_jpg]
    subprocess.run([
        'magick',
        '(', pre_canvas, '-virtual-pixel', 'Background', '-background', bg_hex,
        '-distort', 'SRT', srt, '+repage', ')',
        '(', *card_ops, ')',
        '-gravity', 'Center', '-geometry', f'{gx:+d}{gy:+d}', '-compose', 'Over', '-composite',
        '-extent', f'{OUT_W}x{OUT_H}', *out_tok,
    ], check=True)


def render_print_stack_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    n_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
    head: int = 0,
) -> list[tuple[float, float]]:
    """Cumulative overlapping print-scatter shot on textured matte + optional dive zoom & living_tail video."""
    sid = shot['id']
    raw_prints = shot.get('prints') if shot.get('prints') is not None else shot.get('srcs')
    if not isinstance(raw_prints, list) or not raw_prints:
        die(f'print_stack shot {sid} requires a non-empty prints (or srcs) list')
    prints: list[dict[str, Any]] = []
    for i, val in enumerate(raw_prints):
        if isinstance(val, str):
            prints.append({'src': val})
        elif isinstance(val, dict) and val.get('src'):
            prints.append(dict(val))
        else:
            die(f'print_stack shot {sid} prints[{i}] must be a source ID or object with src')

    bg_hex = str(shot.get('bg_hex') or shot.get('bg') or '#171412').strip()
    parse_hex_rgb(bg_hex, f'print_stack shot {sid} bg_hex')
    border_hex = str(shot.get('border_hex') or '#F7F3EC').strip()
    parse_hex_rgb(border_hex, f'print_stack shot {sid} border_hex')
    border_px = max(0, min(24, int(shot.get('border_px', 6))))
    grain_pct = float(shot.get('grain_pct', 2.5))
    seed = int(shot.get('seed', 14))
    settle_f = max(0, min(6, int(shot.get('settle_frames', 3))))
    settle_scale = max(1.0, min(1.25, float(shot.get('settle_scale', 1.06))))
    hold_grain = shot.get('hold_grain', True) is not False
    ramp = shot.get('speed_ramp') or [1.0, 0.55]
    r0 = max(0.1, float(ramp[0])) if isinstance(ramp, list) and len(ramp) >= 1 else 1.0
    r1 = max(0.1, float(ramp[1])) if isinstance(ramp, list) and len(ramp) >= 2 else r0

    raw_lt = shot.get('living_tail')
    lt_items: list[dict[str, Any]] = []
    if isinstance(raw_lt, dict) and raw_lt.get('src'):
        lt_items = [dict(raw_lt)]
    elif isinstance(raw_lt, list):
        lt_items = [dict(x) for x in raw_lt if isinstance(x, dict) and x.get('src')][:2]

    tmp = tempfile.mkdtemp(prefix=f'pstack_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        base_png = os.path.join(tmp, 'matte.png')
        _make_textured_matte_png(base_png, bg_hex, grain_pct=grain_pct, seed=seed)

        # Deterministic two-pass scatter layout for any prints omitting explicit x/y/w/angle.
        rng = random.Random(seed)
        n_p = len(prints)
        split_i = max(1, int(round(n_p * 0.45)))
        anchors_p1 = [
            (320, 560), (760, 580), (310, 1080), (760, 1100),
            (540, 620), (540, 1040), (340, 820), (740, 840),
        ]
        # Extract graded stills in parallel.
        stills: list[str] = [os.path.join(tmp, f'still_{i:02d}.png') for i in range(n_p)]

        def _prep_still(i: int) -> None:
            it = prints[i]
            gn = it.get('grade')
            if gn and gn not in GRADES:
                die(f'Unknown grade {gn!r} in print_stack {sid} prints[{i}]')
            _extract_media_still(it, v_by_key, p_by_key, raw_dir, norm_dir, stills[i], GRADES[gn] if gn else grade_str, max_dim=1100)

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, max(1, n_p))) as ex:
            list(ex.map(_prep_still, range(n_p)))

        # Parse optional per-print dive specs early so dived prints suppress corner tape (no dive pop-off).
        dive_specs: dict[int, dict[str, Any]] = {}
        for i, it in enumerate(prints):
            dv = it.get('dive')
            if dv is True:
                dive_specs[i] = {}
            elif isinstance(dv, dict):
                dive_specs[i] = dict(dv)
            elif dv not in (None, False):
                die(f'print_stack shot {sid} prints[{i}].dive must be true/false or an object')

        cards: list[tuple[str, int, int, int, int]] = []  # (png, w, h, cx, cy)
        card_meta: list[tuple[int, int, float, bool, tuple[float, float]]] = []  # (pw, ph, ang, tape, focus)
        for i, it in enumerate(prints):
            if it.get('x') is not None and it.get('y') is not None:
                cx, cy = int(round(float(it['x']))), int(round(float(it['y'])))
            elif i < split_i:
                ax, ay = anchors_p1[i % len(anchors_p1)]
                cx = ax + rng.randint(-48, 48)
                cy = ay + rng.randint(-56, 56)
            else:
                j = i - split_i
                rad = max(30.0, 210.0 * (1.0 - j / max(1, n_p - split_i)))
                th = j * 2.39996 + rng.uniform(-0.25, 0.25)
                cx = int(round(540 + rad * math.cos(th)))
                cy = int(round(850 + rad * 1.05 * math.sin(th)))
            w_val = int(it['w']) if it.get('w') is not None else (
                rng.randint(540, 660) if i < split_i else rng.randint(480, 620)
            )
            h_val = int(it['h']) if it.get('h') is not None else None
            ang = float(it['angle']) if it.get('angle') is not None else (
                rng.uniform(-6.5, 6.5) if i < split_i else rng.uniform(-11.5, 11.5)
            )
            tape = False if (i in dive_specs and not bool(it.get('tape_on_dive', False))) else (
                bool(it['tape']) if it.get('tape') is not None else (i >= split_i and (i % 3 == 0))
            )
            foc = tuple(it.get('focus', [0.5, 0.5]))
            cp = os.path.join(tmp, f'card_{i:02d}.png')
            cw, ch = _render_print_card_png(stills[i], cp, w_val, h_val, border_px, border_hex, ang, tape, (float(foc[0]), float(foc[1])), seed=seed + i)
            s_wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', stills[i]], text=True).strip().split()
            siw, sih = max(1, int(s_wh[0])), max(1, int(s_wh[1]))
            pw_eff = max(80, int(round(w_val)))
            ph_eff = max(80, int(round(h_val))) if (h_val is not None and int(h_val) > 0) else max(80, int(round(pw_eff * max(0.62, min(1.58, sih / siw)))))
            cards.append((cp, cw, ch, cx, cy))
            card_meta.append((pw_eff, ph_eff, ang, tape, (float(foc[0]), float(foc[1]))))

        if dive_specs:
            # v5 Dive path: stack builds -> zoom into print k -> full-bleed live video/photo -> zoom out -> update canvas -> continue!
            dive_windows: list[tuple[float, float]] = []
            lt_total_f = 0
            if lt_items:
                lt_total_f = sum(max(12, f_of(float(x.get('dur', 1.4)))) for x in lt_items)
            dive_plan: dict[int, tuple[int, int, int, float, float, str]] = {}
            for i, dcfg in dive_specs.items():
                in_f = max(2, min(30, int(dcfg.get('in_frames', 10))))
                out_f = max(2, min(30, int(dcfg.get('out_frames', 10))))
                hold_f = max(4, f_of(float(dcfg.get('dur', 1.8))))
                d_ss = float(dcfg['ss']) if dcfg.get('ss') is not None else float(prints[i].get('ss', 0.0))
                d_drift = max(0.0, min(0.15, float(dcfg.get('drift', 0.03))))
                d_gn = str(dcfg.get('grade') or prints[i].get('grade') or '').strip()
                if d_gn and d_gn not in GRADES:
                    die(f'Unknown grade {d_gn!r} in print_stack {sid} prints[{i}].dive')
                dive_plan[i] = (in_f, hold_f, out_f, d_ss, d_drift, GRADES[d_gn] if d_gn else grade_str)
            tot_dive_f = sum(v[0] + v[1] + v[2] for v in dive_plan.values())
            min_toss_f = max(n_p * 3 + len(dive_plan) * 4, n_p * (settle_f + 1))
            if lt_total_f > 0 and (tot_dive_f + lt_total_f + min_toss_f) > n_frames:
                lt_total_f = max(0, min(lt_total_f, (n_frames - min_toss_f) // 4))
            avail_for_dives = max(0, n_frames - lt_total_f - max(n_p, min_toss_f))
            if avail_for_dives < len(dive_plan) * 4:
                avail_for_dives = max(0, n_frames - lt_total_f - n_p)
            if tot_dive_f > avail_for_dives and tot_dive_f > 0:
                sc_d = avail_for_dives / tot_dive_f
                print(f'  WARN: print_stack {sid} total dive frames ({tot_dive_f}f) scaled by {sc_d:.2f} to fit {n_frames}f shot')
                for i in list(dive_plan):
                    inf, hf, outf, dss, ddr, dg = dive_plan[i]
                    dive_plan[i] = (max(1, int(round(inf * sc_d))), max(2, int(round(hf * sc_d))), max(1, int(round(outf * sc_d))), dss, ddr, dg)
                tot_dive_f = sum(v[0] + v[1] + v[2] for v in dive_plan.values())
            if tot_dive_f + n_p > n_frames:
                # Trim hold_f / lt_total_f down strictly so total == n_frames.
                lt_total_f = 0
                for i in sorted(dive_plan):
                    while tot_dive_f + n_p > n_frames and dive_plan[i][1] > 1:
                        inf, hf, outf, dss, ddr, dg = dive_plan[i]
                        dive_plan[i] = (inf, hf - 1, outf, dss, ddr, dg)
                        tot_dive_f -= 1
            toss_budget = max(n_p, n_frames - lt_total_f - tot_dive_f)
            weights = [r0 if i < split_i else r1 for i in range(n_p)]
            wsum = sum(weights) or 1.0
            raw_spans = [max(1, int(round(toss_budget * (w / wsum)))) for w in weights]
            diff_s = toss_budget - sum(raw_spans)
            idx_adj = 0
            while diff_s != 0 and idx_adj < 1000:
                j = idx_adj % n_p
                if diff_s > 0:
                    raw_spans[j] += 1
                    diff_s -= 1
                elif raw_spans[j] > 1:
                    raw_spans[j] -= 1
                    diff_s += 1
                idx_adj += 1

            # Pre-render live dive MP4s + exact first/last 1080x1920 stills so dive seams are pixel-exact.
            dive_assets: dict[int, tuple[str, str, str]] = {}
            for i in sorted(dive_plan):
                inf, hf, outf, dss, ddr, dg = dive_plan[i]
                it = prints[i]
                pw_e, ph_e, ang_e, tape_e, foc_e = card_meta[i]
                d_item = dict(it, ss=dss, focus=list(foc_e))
                d_mp4 = os.path.join(tmp, f'dive_live_{i:02d}.mp4')
                d_in: list[str] = []
                d_fc: list[str] = []
                _append_media_input_fc(
                    d_item, OUT_W, OUT_H, hf, dg, v_by_key, p_by_key, raw_dir, norm_dir,
                    d_in, d_fc, 'dvo', ctx_label=f'print_stack {sid} prints[{i}] dive',
                    work_fmt='yuv420p', drift=ddr, drift_dir='in',
                )
                r = subprocess.run(
                    ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                     '-reinit_filter', '0', *d_in, '-filter_complex', ';'.join(d_fc),
                     '-map', '[dvo]', *_inter_enc_args(hf), d_mp4],
                    capture_output=True, text=True,
                )
                if r.returncode != 0:
                    raise RuntimeError(f'print_stack dive live render failed ({sid}[{i}]): {r.stderr.strip()}')
                f_first = os.path.join(tmp, f'dive_first_{i:02d}.png')
                f_last = os.path.join(tmp, f'dive_last_{i:02d}.png')
                subprocess.run(
                    ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                     '-i', d_mp4, '-vf', 'select=eq(n\\,0),scale=in_range=tv:out_range=pc,format=rgb24',
                     '-fps_mode', 'vfr', '-frames:v', '1', f_first],
                    check=True,
                )
                subprocess.run(
                    ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                     '-i', d_mp4, '-vf', f'select=eq(n\\,{max(0, hf - 1)}),scale=in_range=tv:out_range=pc,format=rgb24',
                     '-fps_mode', 'vfr', '-frames:v', '1', f_last],
                    check=True,
                )
                cp_new = os.path.join(tmp, f'card_dstart_{i:02d}.png')
                cw_n, ch_n = _render_print_card_png(f_first, cp_new, pw_e, ph_e, border_px, border_hex, ang_e, tape_e, (0.5, 0.5), seed=seed + i)
                _, _, _, cx_o, cy_o = cards[i]
                cards[i] = (cp_new, cw_n, ch_n, cx_o, cy_o)
                dive_assets[i] = (d_mp4, f_first, f_last)

            seg_files: list[str] = []
            pending_frames: list[str] = []
            cursor_f = 0

            def _flush_pending() -> None:
                if not pending_frames:
                    return
                idx_seg = len(seg_files)
                sp_mp4 = os.path.join(tmp, f'seg_{idx_seg:03d}.mp4')
                _encode_jpg_seq_segment(pending_frames, sp_mp4, os.path.join(tmp, f'segseq_{idx_seg:03d}'), hold_grain=hold_grain)
                seg_files.append(sp_mp4)
                pending_frames.clear()

            prev_canvas = base_png
            for i, (cp, cw, ch, cx, cy) in enumerate(cards):
                pre_k = prev_canvas
                span = raw_spans[i]
                settled = os.path.join(tmp, f'cv_{i:02d}.png')
                gx, gy = cx - cw // 2, cy - ch // 2
                subprocess.run(
                    ['magick', pre_k, cp, '-gravity', 'NorthWest', '-geometry', f'{gx:+d}{gy:+d}',
                     '-composite', f'PNG24:{settled}'],
                    check=True,
                )
                pre_span = max(1, (span + 1) // 2) if i in dive_plan else span
                post_span = max(0, span - pre_span) if i in dive_plan else 0
                n_set = min(settle_f, max(0, pre_span - 1))
                for sf in range(n_set):
                    frac = (1.0 - (sf / max(1, settle_f))) ** 2.6
                    sc = 1.0 + (settle_scale - 1.0) * frac
                    dy_drop = int(round(-12.0 * frac))
                    sw_c, sh_c = max(2, int(round(cw * sc))), max(2, int(round(ch * sc)))
                    spng = os.path.join(tmp, f'cv_{i:02d}_s{sf}.png')
                    subprocess.run(
                        ['magick', pre_k, '(', cp, '-resize', f'{sw_c}x{sh_c}!', ')',
                         '-gravity', 'NorthWest', '-geometry', f'{cx - sw_c // 2:+d}{cy - sh_c // 2 + dy_drop:+d}',
                         '-composite', f'PNG24:{spng}'],
                        check=True,
                    )
                    pending_frames.append(spng)
                for _ in range(pre_span - n_set):
                    pending_frames.append(settled)
                cursor_f += pre_span

                if i in dive_plan:
                    inf, hf, outf, _, _, _ = dive_plan[i]
                    d_mp4, f_first, f_last = dive_assets[i]
                    pw_e, ph_e, ang_e, tape_e, _ = card_meta[i]
                    in_jobs = []
                    in_paths: list[str] = []
                    for fi_d in range(inf):
                        u = (fi_d + 1) / (inf + 1)
                        e_v = 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0
                        fp = os.path.join(tmp, f'di_{i:02d}_{fi_d:03d}.png')
                        in_paths.append(fp)
                        in_jobs.append((pre_k, f_first, fp, cx, cy, pw_e, ph_e, border_px, border_hex, ang_e, bg_hex, e_v))
                    out_jobs = []
                    out_paths: list[str] = []
                    for fi_d in range(outf):
                        u = (fi_d + 1) / (outf + 1)
                        e_v = 1.0 - (4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0)
                        fp = os.path.join(tmp, f'do_{i:02d}_{fi_d:03d}.png')
                        out_paths.append(fp)
                        out_jobs.append((pre_k, f_last, fp, cx, cy, pw_e, ph_e, border_px, border_hex, ang_e, bg_hex, e_v))
                    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex_d:
                        list(ex_d.map(lambda a: _render_dive_transition_frame(*a), in_jobs + out_jobs))
                    dive_in_f0 = cursor_f
                    pending_frames.extend(in_paths)
                    _flush_pending()
                    dive_out_f0 = dive_in_f0 + inf + hf
                    seg_files.append(d_mp4)
                    cursor_f += inf + hf
                    pending_frames.extend(out_paths)
                    cursor_f += outf
                    # Update resting card on running canvas to the dive's ending frame!
                    cp_end = os.path.join(tmp, f'card_dend_{i:02d}.png')
                    cw_e, ch_e = _render_print_card_png(f_last, cp_end, pw_e, ph_e, border_px, border_hex, ang_e, tape_e, (0.5, 0.5), seed=seed + i)
                    settled_end = os.path.join(tmp, f'cv_{i:02d}_end.png')
                    subprocess.run(
                        ['magick', pre_k, cp_end, '-gravity', 'NorthWest',
                         '-geometry', f'{cx - cw_e // 2:+d}{cy - ch_e // 2:+d}',
                         '-composite', f'PNG24:{settled_end}'],
                        check=True,
                    )
                    prev_canvas = settled_end
                    for _ in range(post_span):
                        pending_frames.append(settled_end)
                    cursor_f += post_span
                    dw0 = max(0.0, (dive_in_f0 + inf * 0.35 - head) / FPS)
                    dw1 = max(dw0, (dive_out_f0 + outf * 0.65 - head) / FPS)
                    dive_windows.append((round(dw0, 3), round(dw1, 3)))
                    print(
                        f"  [DIVE] {sid} prints[{i}] ({prints[i]['src']}): "
                        f'in={inf}f live={hf}f out={outf}f  hide=[{dw0:.2f}s..{dw1:.2f}s]'
                    )
                else:
                    prev_canvas = settled

            rem_f = n_frames - cursor_f
            if lt_items and rem_f > 0:
                lt_use_f = rem_f
                _flush_pending()
                lt_mp4 = os.path.join(tmp, 'seg_lt.mp4')
                lt_base_mp4 = os.path.join(tmp, 'seg_lt_base.mp4')
                _encode_jpg_seq_segment([prev_canvas] * lt_use_f, lt_base_mp4, os.path.join(tmp, 'lt_seq'), hold_grain=hold_grain)
                lt_inputs = ['-i', lt_base_mp4]
                lt_fc = [f'[0:v]settb=1/{FPS},setpts=N/{FPS}/TB,format=yuv420p[ltbase]']
                cur_lt = 'ltbase'
                lt_cur_f = 0
                b_ff = '0x' + border_hex[1:]
                for li, lt in enumerate(lt_items):
                    sk_lt = str(lt['src'])
                    if sk_lt not in v_by_key and sk_lt not in p_by_key:
                        die(f'print_stack {sid} living_tail[{li}] unknown source {sk_lt!r}')
                    rem_lt = max(1, lt_use_f - lt_cur_f)
                    this_f = rem_lt if li == len(lt_items) - 1 else max(4, min(rem_lt - 2, f_of(float(lt.get('dur', rem_lt / FPS)))))
                    alive_f = max(1, lt_use_f - lt_cur_f)
                    lw = max(160, (int(lt.get('w', 680)) // 2) * 2)
                    lh = max(160, (int(lt.get('h', 520)) // 2) * 2)
                    lx = int(lt.get('x', 540 + (-30 if li == 0 else 25)))
                    ly = int(lt.get('y', 880 + (20 if li == 0 else -10)))
                    ang_l = float(lt.get('angle', -3.0 if li == 0 else 3.5))
                    rad_l = math.radians(ang_l)
                    _append_media_input_fc(
                        lt, lw, lh, alive_f, grade_str, v_by_key, p_by_key, raw_dir, norm_dir,
                        lt_inputs, lt_fc, f'ltr{li}', ctx_label=f'print_stack {sid} living_tail[{li}]',
                        drift=float(lt.get('drift', 0.03)), drift_dir='in',
                    )
                    fw_b, fh_b = lw + 2 * border_px, lh + 2 * border_px
                    ow_e = f'ceil(rotw({rad_l:.6f})/2)*2'
                    oh_e = f'ceil(roth({rad_l:.6f})/2)*2'
                    # Render matching rotated dual contact+ambient shadow PNG for dive-branch living_tail.
                    dsh_png = os.path.join(tmp, f'lt_dsh_{li}.png')
                    subprocess.run([
                        'magick', '-size', f'{fw_b}x{fh_b}', 'xc:black',
                        '-background', 'none', '-virtual-pixel', 'transparent',
                        '+distort', 'SRT', f'{ang_l:.2f}', '+repage',
                        '(', '+clone', '-background', 'rgba(0,0,0,0.88)', '-shadow', '38x26+0+14', ')',
                        '(', '-clone', '0', '-background', 'rgba(0,0,0,0.92)', '-shadow', '62x4+0+3', ')',
                        '-delete', '0', '-background', 'none', '-layers', 'merge', '+repage',
                        f'PNG32:{dsh_png}',
                    ], check=True)
                    dsh_wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', dsh_png], text=True).strip().split()
                    dsh_w, dsh_h = int(dsh_wh[0]), int(dsh_wh[1])
                    dsh_idx = sum(1 for tok in lt_inputs if tok == '-i')
                    lt_inputs += ['-i', dsh_png]
                    lt_fc.append(
                        f'[{dsh_idx}:v]format=rgba,loop=loop={alive_f + 2}:size=1:start=0,'
                        f'settb=1/{FPS},setpts=(N+{lt_cur_f})/{FPS}/TB[ltds{li}]'
                    )
                    lt_fc.append(
                        f'[{cur_lt}][ltds{li}]overlay=x={lx - dsh_w // 2}:y={ly - dsh_h // 2 + 8}:'
                        f"eof_action=pass:enable='between(n,{lt_cur_f},{lt_use_f - 1})'[ltdm{li}]"
                    )
                    lt_fc.append(
                        f'[ltr{li}]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgba,'
                        f'pad={fw_b}:{fh_b}:{border_px}:{border_px}:color={b_ff},'
                        f"rotate={rad_l:.6f}:c=none:ow='{ow_e}':oh='{oh_e}',"
                        f'setpts=PTS+{lt_cur_f}/{FPS}/TB[ltv{li}]'
                    )
                    lt_fc.append(
                        f"[ltdm{li}][ltv{li}]overlay=x='{lx}-w/2':y='{ly}-h/2':"
                        f"eof_action=pass:enable='between(n,{lt_cur_f},{lt_use_f - 1})'[ltm{li}]"
                    )
                    cur_lt = f'ltm{li}'
                    lt_cur_f += this_f
                lt_fc.append(f'[{cur_lt}]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[lvo]')
                subprocess.run(
                    ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                     '-reinit_filter', '0', *lt_inputs, '-filter_complex', ';'.join(lt_fc),
                     '-map', '[lvo]', *_inter_enc_args(lt_use_f), lt_mp4],
                    check=True,
                )
                seg_files.append(lt_mp4)
            else:
                if rem_f > 0:
                    pending_frames.extend([prev_canvas] * rem_f)
                elif rem_f < 0 and pending_frames:
                    del pending_frames[rem_f:]
                _flush_pending()

            if len(seg_files) == 1:
                shutil.copyfile(seg_files[0], out_path)
            else:
                clst = os.path.join(tmp, 'concat.txt')
                with open(clst, 'w') as cf:
                    for sf_p in seg_files:
                        cf.write(f"file '{sf_p}'\n")
                r = subprocess.run(
                    ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                     '-f', 'concat', '-safe', '0', '-i', clst, '-c', 'copy', out_path],
                    capture_output=True, text=True,
                )
                if r.returncode != 0:
                    raise RuntimeError(f'print_stack dive concat failed: {r.stderr.strip()}')
            return dive_windows

        # Compute living_tail timing window at end of shot.
        lt_total_f = 0
        if lt_items:
            lt_total_f = sum(max(12, f_of(float(x.get('dur', 1.4)))) for x in lt_items)
            lt_total_f = min(lt_total_f, max(12, n_frames - n_p * 2)) if n_frames > n_p * 2 + 12 else min(lt_total_f, max(6, n_frames // 3))
        stack_frames = max(1, n_frames - lt_total_f)

        # Compute landing frame for each print (explicit t or 2-speed ramp).
        has_exp_t = all(it.get('t') is not None for it in prints)
        if has_exp_t:
            land_f = [max(0, min(stack_frames - 1, f_of(float(it['t'])))) for it in prints]
            for i in range(1, n_p):
                if land_f[i] < land_f[i - 1]:
                    land_f[i] = land_f[i - 1]
        else:
            weights = [r0 if i < split_i else r1 for i in range(n_p)]
            wsum = sum(weights) or 1.0
            land_f = []
            acc = 0.0
            for i, wv in enumerate(weights):
                land_f.append(int(round(acc)))
                acc += stack_frames * (wv / wsum)

        # Build cumulative canvases + 2-frame settle-scale frames.
        seq_dir = os.path.join(tmp, 'seq')
        os.makedirs(seq_dir, exist_ok=True)
        frame_map: list[str] = [base_png] * n_frames
        prev_canvas = base_png
        for i, (cp, cw, ch, cx, cy) in enumerate(cards):
            f_start = land_f[i]
            f_next = land_f[i + 1] if i + 1 < n_p else stack_frames
            settled = os.path.join(tmp, f'cv_{i:02d}.png')
            gx, gy = cx - cw // 2, cy - ch // 2
            subprocess.run(
                ['magick', prev_canvas, cp, '-gravity', 'NorthWest', '-geometry', f'{gx:+d}{gy:+d}',
                 '-composite', f'PNG24:{settled}'],
                check=True,
            )
            span = max(1, f_next - f_start)
            n_set = min(settle_f, max(0, span - 1))
            for sf in range(n_set):
                frac = (1.0 - (sf / max(1, settle_f))) ** 2.6
                sc = 1.0 + (settle_scale - 1.0) * frac
                dy_drop = int(round(-12.0 * frac))
                sw, sh = max(2, int(round(cw * sc))), max(2, int(round(ch * sc)))
                sgx, sgy = cx - sw // 2, cy - sh // 2 + dy_drop
                spng = os.path.join(tmp, f'cv_{i:02d}_s{sf}.png')
                subprocess.run(
                    ['magick', prev_canvas, '(', cp, '-resize', f'{sw}x{sh}!', ')',
                     '-gravity', 'NorthWest', '-geometry', f'{sgx:+d}{sgy:+d}',
                     '-composite', f'PNG24:{spng}'],
                    check=True,
                )
                if f_start + sf < n_frames:
                    frame_map[f_start + sf] = spng
            for fi in range(f_start + n_set, n_frames):
                frame_map[fi] = settled
            prev_canvas = settled

        # Encode stack sequence (with optional living_tail live video overlay).
        for fi, src_f in enumerate(frame_map):
            os.symlink(src_f, os.path.join(seq_dir, f'f_{fi:04d}.png'))

        hg_op = ',noise=c0s=2:c0f=t+u' if hold_grain else ''
        if not lt_items:
            vf = (
                'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,'
                'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                f'format=yuv420p{hg_op},setsar=1,settb=1/{FPS},setpts=N/{FPS}/TB'
            )
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-framerate', str(FPS), '-i', os.path.join(seq_dir, 'f_%04d.png'),
                 '-vf', vf, *_inter_enc_args(n_frames), out_path],
                capture_output=True, text=True,
            )
            if r.returncode != 0:
                raise RuntimeError(r.stderr.strip())
            return []

        # Living tail: 1-2 tilted bordered live video cards playing over the cumulative stack.
        inputs = ['-framerate', str(FPS), '-i', os.path.join(seq_dir, 'f_%04d.png')]
        n_in = 1
        fc = [
            f'[0:v]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,'
            f'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            f'format=yuv420p{hg_op},setsar=1,settb=1/{FPS},setpts=N/{FPS}/TB[base]'
        ]
        cur_v = 'base'
        lt_cursor = stack_frames
        b_ff = '0x' + border_hex[1:]
        for li, lt in enumerate(lt_items):
            sk = str(lt['src'])
            if sk not in v_by_key:
                if sk in p_by_key:
                    continue
                die(f'print_stack {sid} living_tail[{li}] unknown source {sk!r}')
            vi = v_by_key[sk]
            vp = resolve_inside(raw_dir, vi['name'])
            rem_f = max(1, n_frames - lt_cursor)
            lt_f = rem_f if li == len(lt_items) - 1 else max(8, min(rem_f - 4, f_of(float(lt.get('dur', rem_f / FPS)))))
            lt_dur = lt_f / FPS
            f0_lt = lt_cursor
            lt_cursor += lt_f
            # Keep card alive to end of shot so 2nd overlaps 1st cleanly.
            alive_f = max(1, n_frames - f0_lt)
            alive_dur = alive_f / FPS
            lw = max(160, (int(lt.get('w', 680)) // 2) * 2)
            lh = max(160, (int(lt.get('h', 520)) // 2) * 2)
            lx = int(lt.get('x', 540 + (-30 if li == 0 else 25)))
            ly = int(lt.get('y', 880 + (20 if li == 0 else -10)))
            ang = float(lt.get('angle', -3.0 if li == 0 else 3.5))
            rad = math.radians(ang)
            drift = max(0.0, min(0.15, float(lt.get('drift', 0.03))))
            foc = lt.get('focus', [0.5, 0.5])
            fx, fy = max(0.0, min(1.0, float(foc[0]))), max(0.0, min(1.0, float(foc[1])))
            ss = float(lt.get('ss', 0.0))
            ss = max(0.0, min(max(0.0, float(vi['dur']) - 0.1), ss))
            src_dur = max(0.05, min(float(vi['dur']) - ss, alive_dur + 0.25))
            pre_seek = max(0.0, ss - 0.5)
            rel_ss = ss - pre_seek
            tm = f'{hdr_tonemap_filter()},' if vi.get('hdr') else ''
            hf = 'hflip,' if lt.get('hflip') else ''
            gn = lt.get('grade')
            g_use = GRADES[gn] if (gn and gn in GRADES) else grade_str
            # Render matching rotated drop-shadow PNG once.
            fw_b, fh_b = lw + 2 * border_px, lh + 2 * border_px
            sh_png = os.path.join(tmp, f'lt_sh_{li}.png')
            subprocess.run(
                [
                    'magick', '-size', f'{fw_b}x{fh_b}', 'xc:black',
                    '-background', 'none', '-virtual-pixel', 'transparent',
                    '+distort', 'SRT', f'{ang:.2f}', '+repage',
                    '(', '+clone', '-background', 'rgba(0,0,0,0.88)', '-shadow', '38x26+0+14', ')',
                    '(', '-clone', '0', '-background', 'rgba(0,0,0,0.92)', '-shadow', '62x4+0+3', ')',
                    '-delete', '0', '-background', 'none', '-layers', 'merge', '+repage',
                    f'PNG32:{sh_png}',
                ],
                check=True,
            )
            sh_wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', sh_png], text=True).strip().split()
            sh_w, sh_h = int(sh_wh[0]), int(sh_wh[1])
            sh_idx = n_in
            inputs += ['-i', sh_png]
            n_in += 1
            vid_idx = n_in
            inputs += ['-ss', f'{pre_seek:.4f}', '-i', vp]
            n_in += 1
            fc.append(
                f'[{sh_idx}:v]format=rgba,loop=loop={alive_f + 2}:size=1:start=0,'
                f'settb=1/{FPS},setpts=(N+{f0_lt})/{FPS}/TB[lts{li}]'
            )
            fc.append(
                f'[{cur_v}][lts{li}]overlay=x={lx - sh_w // 2}:y={ly - sh_h // 2 + 8}:'
                f"eof_action=pass:enable='between(n,{f0_lt},{n_frames - 1})'[ltm{li}a]"
            )
            z_expr = f'1.0+{drift:.4f}*min(1,t/{max(alive_dur, 0.033):.4f})'
            ow_expr = f'ceil(rotw({rad:.6f})/2)*2'
            oh_expr = f'ceil(roth({rad:.6f})/2)*2'
            fc.append(
                f'[{vid_idx}:v]trim=start={rel_ss:.4f}:duration={src_dur:.4f},setpts=PTS-STARTPTS,'
                f'{hf}{tm}scale={int(lw * (1 + drift + 0.02)) // 2 * 2}:{int(lh * (1 + drift + 0.02)) // 2 * 2}:'
                'force_original_aspect_ratio=increase:flags=lanczos:in_range=auto:out_range=tv,'
                f"crop={int(lw * (1 + drift + 0.02)) // 2 * 2}:{int(lh * (1 + drift + 0.02)) // 2 * 2}:"
                f"x='(iw-ow)*{fx:.3f}':y='(ih-oh)*{fy:.3f}',"
                f'setsar=1,format=yuv420p,fps={FPS},'
                f'tpad=stop_mode=clone:stop_duration={alive_dur + 0.35:.3f},'
                f'fps={FPS},settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={alive_f},'
                f'{g_use},'
                f"scale=w='round({lw * 2}*({z_expr}))':h='round({lh * 2}*({z_expr}))':eval=frame:flags=lanczos,"
                f'format=yuv444p,crop={lw * 2}:{lh * 2}:exact=1,scale={lw}:{lh}:flags=lanczos:in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgba,'
                f'pad={fw_b}:{fh_b}:{border_px}:{border_px}:color={b_ff},'
                f"rotate={rad:.6f}:c=none:ow='{ow_expr}':oh='{oh_expr}',"
                f'setpts=PTS+{f0_lt}/{FPS}/TB[ltv{li}]'
            )
            fc.append(
                f"[ltm{li}a][ltv{li}]overlay=x='{lx}-w/2':y='{ly}-h/2':"
                f"eof_action=pass:enable='between(n,{f0_lt},{n_frames - 1})'[ltm{li}b]"
            )
            cur_v = f'ltm{li}b'

        fc.append(
            f'[{cur_v}]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            'format=yuv420p[vo]'
        )
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
             '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip())
        return []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _make_comic_halftone_bg_png(out_png: str, bg_hex: str = '#F6EFE0', w: int = OUT_W, h: int = OUT_H) -> None:
    """Render a printed comic-page gutter backdrop with subtle diagonal halftone dots."""
    r, g, b = parse_hex_rgb(bg_hex, 'comic bg_hex')
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    dot_col = 'rgba(11,11,13,0.11)' if luma >= 96 else 'rgba(255,255,255,0.10)'
    subprocess.run([
        'magick', '-size', '14x14', f'xc:{bg_hex}',
        '-fill', dot_col, '-draw', 'circle 3,3 5,3', '-draw', 'circle 10,10 12,10',
        '-write', 'mpr:ht', '+delete',
        '-size', f'{w}x{h}', 'tile:mpr:ht', out_png,
    ], check=True)


def _stylize_comic_panel_png(
    src_png: str,
    out_png: str,
    w: int,
    h: int,
    focus: tuple[float, float] = (0.5, 0.5),
    halftone: bool = True,
    posterize: int = 7,
    speedlines: bool = True,
    accent_hex: str = '#FF2E43',
    seed: int = 20,
    pre_graded: bool = True,
) -> None:
    """Transform a still into a highlight-safe graphic-novel comic panel (Lab-L cel, DoG ink, luma halftone, feathered speedlines)."""
    wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', src_png], text=True).strip().split()
    iw, ih = max(1, int(wh[0])), max(1, int(wh[1]))
    fx, fy = max(0.0, min(1.0, float(focus[0]))), max(0.0, min(1.0, float(focus[1])))
    sc = max(w / iw, h / ih)
    rw, rh = int(math.ceil(iw * sc)), int(math.ceil(ih * sc))
    ox, oy = int(round((rw - w) * fx)), int(round((rh - h) * fy))
    post_n = max(6, min(10, int(posterize)))
    tmp_dir = os.path.dirname(os.path.abspath(out_png)) or '/tmp'
    crop_p = os.path.join(tmp_dir, f'_cm_c_{os.getpid()}_{seed}_{os.path.basename(out_png)}')
    try:
        subprocess.run([
            'magick', src_png, '-resize', f'{rw}x{rh}!',
            '-crop', f'{w}x{h}+{ox}+{oy}', '+repage', f'PNG24:{crop_p}',
        ], check=True)
        # Skip double-grading when upstream already applied comic_pop; use highlight-safe Kuwahara + Lab-L cel blend.
        pre_ops = [] if pre_graded else ['-modulate', '100,108,100', '-sigmoidal-contrast', '2.0x50%']
        cmd = [
            'magick',
            '(', crop_p, *pre_ops, '+level', '0%,94%', '-write', 'mpr:src',
            '-kuwahara', '2',
            '-colorspace', 'Lab', '-channel', 'R', '+dither', '-posterize', str(max(6, min(10, post_n))),
            '+channel', '-colorspace', 'sRGB',
            '-colorspace', 'HCL', '-channel', 'G', '-evaluate', 'min', '82%', '+channel', '-colorspace', 'sRGB',
            '-write', 'mpr:cel', '+delete',
            'mpr:src', '+level', '0%,95%', 'mpr:cel',
            '-define', 'compose:args=62', '-compose', 'Blend', '-composite', ')',
            # Soft anti-aliased Difference-of-Gaussians (DoG) fine charcoal ink lines (no binary speckle threshold).
            '(', 'mpr:src', '-colorspace', 'Gray', '-blur', '0x0.9',
            '(', '+clone', '-blur', '0x2.2', ')', '+swap', '-compose', 'MinusDst', '-composite',
            '-level', '3.5%,14%', '-negate', '-evaluate', 'Max', '18%', ')',
            '-compose', 'Multiply', '-composite',
        ]
        if halftone:
            # Luma-masked subtle halftone dots strictly in shadows/midtones (keeps faces & highlights clean).
            cmd += [
                '(', '-size', f'{w}x{h}', 'xc:#18181C',
                '(',
                '(', '-size', '8x8', 'xc:black', '-fill', 'white',
                '-draw', 'circle 2,2 3.2,2', '-draw', 'circle 6,6 7.2,6',
                '-write', 'mpr:bd', '+delete', '-size', f'{w}x{h}', 'tile:mpr:bd', ')',
                '(', 'mpr:src', '-colorspace', 'Gray', '-level', '15%,72%', '-negate',
                '-evaluate', 'multiply', '0.16', ')',
                '-compose', 'Multiply', '-composite', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
                '-compose', 'Over', '-composite',
            ]
        if speedlines:
            rng = random.Random(seed)
            # Clamp center into [0.30..0.70] so extreme focus values still keep an open safe zone around the subject.
            cx_s = w * max(0.30, min(0.70, fx))
            cy_s = h * max(0.28, min(0.66, fy))
            r_out = math.hypot(w, h) * 0.78
            r_min = min(w, h)
            lines_mvg: list[str] = []
            n_rays = 32
            for ri in range(n_rays):
                ang = (2.0 * math.pi * ri) / n_rays + rng.uniform(-0.045, 0.045)
                r_in = r_min * rng.uniform(0.58, 0.74)
                half_w = rng.uniform(0.0025, 0.0085)
                x0 = cx_s + r_in * math.cos(ang)
                y0 = cy_s + r_in * math.sin(ang)
                x1 = cx_s + r_out * math.cos(ang - half_w)
                y1 = cy_s + r_out * math.sin(ang - half_w)
                x2 = cx_s + r_out * math.cos(ang + half_w)
                y2 = cy_s + r_out * math.sin(ang + half_w)
                if ri % 9 == 0:
                    col = hex_to_rgba(accent_hex, 0.26, 'speedline accent')
                elif ri % 2 == 0:
                    col = 'rgba(18,18,22,0.24)'
                else:
                    col = 'rgba(255,248,236,0.28)'
                lines_mvg.append(f'fill {col} polygon {x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f}')
            rad_m = max(r_min * 0.95, math.hypot(w, h) * 0.50)
            cmd += [
                '(',
                '(', '-size', f'{w}x{h}', 'xc:none', '-draw', ' '.join(lines_mvg), ')',
                '(', '-size', f'{w}x{h}', 'xc:white',
                '(', '-size', f'{w}x{h}', '-define', f'gradient:center={cx_s:.1f},{cy_s:.1f}',
                '-define', f'gradient:radii={rad_m:.1f},{rad_m:.1f}',
                'radial-gradient:white-black', '-level', '12%,52%', '-negate', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
                '-compose', 'DstIn', '-composite',
                ')', '-compose', 'Over', '-composite',
            ]
        cmd += ['-compose', 'Over', f'PNG24:{out_png}']
        subprocess.run(cmd, check=True)
    finally:
        if os.path.exists(crop_p):
            os.remove(crop_p)


def _render_comic_caption_box_png(
    out_png: str,
    cap: str | dict[str, Any],
    fdir: str,
    max_w: int = 580,
    env: dict[str, str] | None = None,
) -> tuple[int, int, str]:
    """Render a tilted yellow comic narrator box with crisp 5px black border + hard shadow."""
    cdict: dict[str, Any] = {'text': cap} if isinstance(cap, str) else dict(cap)
    txt = _norm_nl(cdict.get('text', '')).strip().upper()
    bg = str(cdict.get('bg') or '#FFE14D').strip()
    ink = str(cdict.get('ink') or '#0B0B0D').strip()
    pos = str(cdict.get('pos') or 'top_left').strip().lower()
    ang = float(cdict.get('angle', -1.8))
    parse_hex_rgb(bg, 'comic caption bg')
    parse_hex_rgb(ink, 'comic caption ink')
    cfont = pick_font(fdir, str(cdict.get('font') or 'BarlowCondensed-ExtraBold.ttf'))
    sz = int(cdict.get('size', 40))
    wrapped = _wrap_text_to_width(txt, cfont, sz, 2, max(180, max_w - 60), env)
    wtxt = '\n'.join(wrapped[:3])
    lines, th = _layout_lines_pen(cfont, wtxt, sz, 2, 0, env, cx=0, line_gap=max(6, sz // 5))
    tw = max((ln[3] for ln in lines), default=120)
    while sz > 20 and (tw > max_w - 60 or th > 220):
        sz -= 2
        lines, th = _layout_lines_pen(cfont, wtxt, sz, 2, 0, env, cx=0, line_gap=max(6, sz // 5))
        tw = max((ln[3] for ln in lines), default=120)
    px_p, py_p = 26, 16
    bw, bh = tw + 2 * px_p, th + 2 * py_p
    cw, ch = bw + 30, bh + 30
    tlines, _ = _layout_lines_pen(cfont, wtxt, sz, 2, 10 + py_p, env, cx=10 + bw // 2, line_gap=max(6, sz // 5))
    ops = [
        'magick', '-size', f'{cw}x{ch}', 'xc:none', '-gravity', 'None',
        '-fill', '#0B0B0D', '-draw', f'rectangle 18,18 {bw + 17},{bh + 17}',
        '-fill', bg, '-stroke', '#0B0B0D', '-strokewidth', '5',
        '-draw', f'rectangle 10,10 {bw + 9},{bh + 9}',
        '-stroke', 'none',
    ]
    for ln, lpx, lpy, _, _ in tlines:
        if ln.strip():
            ops += ['-font', cfont, '-pointsize', str(sz), '-kerning', '2',
                    '-fill', ink, '-annotate', _fmt_pen(lpx, lpy), esc_magick(ln)]
    ops += ['-background', 'none', '-virtual-pixel', 'transparent',
            '+distort', 'SRT', f'{ang:.2f}', '+repage', '-trim', '+repage', f'PNG32:{out_png}']
    subprocess.run(ops, env=env, check=True)
    wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', out_png], text=True).strip().split()
    return int(wh[0]), int(wh[1]), pos


def _render_comic_freeze_card_png(
    src_png: str,
    out_png: str,
    cfg: dict[str, Any],
    fdir: str,
    seed: int = 20,
) -> None:
    """Compose a full 1080x1920 comic-book freeze-frame card with tilted panel, caption, starburst, and callouts."""
    env = font_env(fdir)
    bfont = pick_font(fdir, 'Bangers-Regular.ttf')
    cfont = pick_font(fdir, 'BarlowCondensed-ExtraBold.ttf')
    bg_hex = str(cfg.get('bg_hex') or '#F6EFE0').strip()
    accent_hex = str(cfg.get('accent_hex') or '#FF2E43').strip()
    parse_hex_rgb(bg_hex, 'comic_freeze bg_hex')
    parse_hex_rgb(accent_hex, 'comic_freeze accent_hex')
    tilt = float(cfg.get('tilt', -2.5))
    speedlines = bool(cfg.get('speedlines', True))
    halftone = bool(cfg.get('halftone', True))
    posterize = int(cfg.get('posterize', 7))
    foc = cfg.get('focus', [0.5, 0.5])
    focus = (float(foc[0]), float(foc[1]))
    pw, ph = 880, 1460
    tmp_dir = os.path.dirname(os.path.abspath(out_png)) or '/tmp'
    os.makedirs(tmp_dir, exist_ok=True)
    tmps: list[str] = []
    try:
        bg_p = os.path.join(tmp_dir, f'_cf_bg_{os.getpid()}_{seed}.png')
        pan_p = os.path.join(tmp_dir, f'_cf_pan_{os.getpid()}_{seed}.png')
        til_p = os.path.join(tmp_dir, f'_cf_til_{os.getpid()}_{seed}.png')
        tmps += [bg_p, pan_p, til_p]
        _make_comic_halftone_bg_png(bg_p, bg_hex)
        _stylize_comic_panel_png(
            src_png, pan_p, pw, ph, focus=focus, halftone=halftone, posterize=posterize,
            speedlines=speedlines, accent_hex=accent_hex, seed=seed,
            pre_graded=bool(cfg.get('pre_graded', True)),
        )
        subprocess.run([
            'magick', pan_p, '-bordercolor', '#0B0B0D', '-border', '10x10',
            '-background', 'none', '-virtual-pixel', 'transparent',
            '+distort', 'SRT', f'{tilt:.2f}', '+repage',
            f'PNG32:{til_p}',
        ], check=True)
        wh_t = subprocess.check_output(['magick', 'identify', '-format', '%w %h', til_p], text=True).strip().split()
        tw_p, th_p = int(wh_t[0]), int(wh_t[1])
        px_p, py_p = (OUT_W - tw_p) // 2, (OUT_H - th_p) // 2
        cmd = [
            'magick', bg_p,
            '(', til_p, '-fill', '#0B0B0D', '-colorize', '100', ')',
            '-gravity', 'NorthWest', '-geometry', f'{px_p + 14:+d}{py_p + 14:+d}', '-compose', 'Over', '-composite',
            til_p, '-gravity', 'NorthWest', '-geometry', f'{px_p:+d}{py_p:+d}', '-compose', 'Over', '-composite',
        ]

        callouts_raw: list[Any] = []
        if isinstance(cfg.get('callout'), dict):
            callouts_raw.append(cfg['callout'])
        if isinstance(cfg.get('callouts'), list):
            callouts_raw.extend(cfg['callouts'])
        for co in callouts_raw:
            if not isinstance(co, dict) or not str(co.get('text') or '').strip():
                continue
            ct = _norm_nl(co['text']).strip().upper()
            cbg = str(co.get('bg') or '#FFFFFF').strip()
            cink = str(co.get('ink') or '#0B0B0D').strip()
            parse_hex_rgb(cbg, 'callout bg')
            parse_hex_rgb(cink, 'callout ink')
            csz, ck = fit_text_and_kerning(cfont, ct, int(co.get('size', 34)), 2, 340, 18, 2, env)
            cbb = measure_pen_bbox(cfont, ct, csz, ck, env=env) or (0, -csz, len(ct) * 16, csz)
            bw_c, bh_c = cbb[2] + 38, cbb[3] + 22
            bx_c = int(round(float(co.get('x', 240)) - bw_c / 2.0))
            by_c = int(round(float(co.get('y', 720)) - bh_c / 2.0))
            bx_c, by_c = _clamp_box_safe(bx_c, by_c, bw_c + 8, bh_c + 8)
            pcx, pcy = bx_c + bw_c / 2.0, by_c + bh_c / 2.0
            tx = max(20.0, min(OUT_W - 20.0, float(co.get('target_x', pcx + 120))))
            ty = max(20.0, min(OUT_H - 20.0, float(co.get('target_y', pcy + 120))))
            dx, dy = tx - pcx, ty - pcy
            dist = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / dist, dy / dist
            ax1 = tx - ux * 24 - uy * 12
            ay1 = ty - uy * 24 + ux * 12
            ax2 = tx - ux * 24 + uy * 12
            ay2 = ty - uy * 24 - ux * 12
            cmd += [
                '-gravity', 'None', '-fill', 'none',
                '-stroke', '#FFFFFF', '-strokewidth', '11',
                '-draw', f'stroke-linecap round line {pcx:.1f},{pcy:.1f} {tx - ux * 14:.1f},{ty - uy * 14:.1f}',
                '-stroke', '#0B0B0D', '-strokewidth', '6',
                '-draw', f'stroke-linecap round line {pcx:.1f},{pcy:.1f} {tx - ux * 14:.1f},{ty - uy * 14:.1f}',
                '-fill', '#0B0B0D', '-stroke', '#FFFFFF', '-strokewidth', '2',
                '-draw', f'polygon {tx:.1f},{ty:.1f} {ax1:.1f},{ay1:.1f} {ax2:.1f},{ay2:.1f}',
                '-stroke', 'none',
                '-fill', '#0B0B0D', '-draw', f'roundrectangle {bx_c + 6},{by_c + 6} {bx_c + bw_c + 5},{by_c + bh_c + 5} 14,14',
                '-fill', cbg, '-stroke', '#0B0B0D', '-strokewidth', '4',
                '-draw', f'roundrectangle {bx_c},{by_c} {bx_c + bw_c - 1},{by_c + bh_c - 1} 14,14',
                '-stroke', 'none', '-font', cfont, '-pointsize', str(csz), '-kerning', str(ck),
                '-fill', cink, '-annotate', _fmt_pen(bx_c + 19 - cbb[0], by_c + 11 - cbb[1]), esc_magick(ct),
            ]

        cap_pos_used = ''
        if cfg.get('caption'):
            cap_p = os.path.join(tmp_dir, f'_cf_cap_{os.getpid()}_{seed}.png')
            tmps.append(cap_p)
            cw_b, ch_b, cpos = _render_comic_caption_box_png(cap_p, cfg['caption'], fdir, max_w=760, env=env)
            cap_pos_used = cpos
            if cpos == 'top_right':
                cx_b, cy_b = OUT_W - SAFE_LEFT - cw_b - 14, 290
            elif cpos == 'bottom_left':
                cx_b, cy_b = 78, OUT_H - SAFE_BOTTOM - ch_b - 20
            elif cpos == 'bottom_right':
                cx_b, cy_b = OUT_W - SAFE_RIGHT - cw_b - 12, OUT_H - SAFE_BOTTOM - ch_b - 20
            else:
                cx_b, cy_b = 78, 290
            cx_b, cy_b = _clamp_box_safe(cx_b, cy_b, cw_b, ch_b)
            cmd += [cap_p, '-gravity', 'NorthWest', '-geometry', f'+{cx_b}+{cy_b}', '-compose', 'Over', '-composite']

        if cfg.get('burst'):
            braw = cfg['burst']
            bd = {'text': braw} if isinstance(braw, str) else dict(braw)
            if str(bd.get('text') or '').strip():
                bst_p = os.path.join(tmp_dir, f'_cf_bst_{os.getpid()}_{seed}.png')
                tmps.append(bst_p)
                bw_s, bh_s = _draw_starburst_png(
                    bst_p, str(bd['text']), bfont,
                    bg_hex=str(bd.get('bg') or accent_hex),
                    ink_hex=str(bd.get('ink') or '#FFFFFF'),
                    angle=float(bd.get('angle', -8.0)),
                    scale=float(bd.get('scale', 1.0)),
                    max_w=500, env=env,
                )
                if bd.get('x') is not None and bd.get('y') is not None:
                    bx_s = int(round(float(bd['x']) - bw_s / 2.0))
                    by_s = int(round(float(bd['y']) - bh_s / 2.0))
                elif cap_pos_used == 'bottom_right':
                    bx_s, by_s = 78, 1140 - bh_s // 2
                else:
                    bx_s, by_s = OUT_W - SAFE_RIGHT - bw_s - 12, 1140 - bh_s // 2
                bx_s, by_s = _clamp_box_safe(bx_s, by_s, bw_s, bh_s)
                cmd += [bst_p, '-gravity', 'NorthWest', '-geometry', f'+{bx_s}+{by_s}', '-compose', 'Over', '-composite']

        cmd += [f'PNG24:{out_png}'] if out_png.lower().endswith('.png') else ['-quality', '95', out_png]
        subprocess.run(cmd, env=env, check=True)
    finally:
        for p in tmps:
            if os.path.exists(p):
                os.remove(p)


def render_comic_freeze_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    tail: int,
    base_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
    fdir: str,
) -> None:
    """Live lead -> optional 2f flash -> tilted graphic-novel comic panel freeze w/ slam -> optional live tail."""
    sid = shot['id']
    sk = str(shot.get('src') or '').strip()
    if not sk:
        die(f'comic_freeze shot {sid} requires src')
    if sk not in v_by_key and sk not in p_by_key:
        die(f'comic_freeze shot {sid} references unknown source {sk!r}')
    is_photo = sk in p_by_key
    n_frames = base_frames + head + tail
    ss = float(shot.get('ss', 0.0))
    if is_photo:
        lead_f, tail_f, freeze_f = 0, 0, n_frames
    else:
        has_lead = shot.get('lead_dur') is not None
        has_tail = shot.get('tail_dur') is not None
        has_freeze = shot.get('freeze_dur') is not None
        lead_dur = float(shot['lead_dur']) if has_lead else 0.9
        tail_dur = float(shot['tail_dur']) if has_tail else 0.0
        lead_f = max(0, f_of(lead_dur))
        tail_f = max(0, f_of(tail_dur))
        if has_freeze:
            req_freeze = max(3, f_of(float(shot['freeze_dur'])))
            if has_lead and not has_tail:
                tail_f = max(0, base_frames - lead_f - req_freeze)
            elif not has_lead and has_tail:
                lead_f = max(0, base_frames - tail_f - req_freeze)
            elif has_lead and has_tail:
                rem_lt = max(0, base_frames - req_freeze)
                if lead_f + tail_f != rem_lt and (lead_f + tail_f) > 0:
                    sc_r = rem_lt / (lead_f + tail_f)
                    lead_f = int(round(lead_f * sc_r))
                    tail_f = max(0, rem_lt - lead_f)
            else:
                lead_f = max(0, base_frames - req_freeze)
        if lead_f > 0:
            lead_f += head
            ss = max(0.0, ss - head / FPS)
        if tail_f > 0:
            tail_f += tail
        if lead_f + tail_f >= n_frames - 2:
            sc_lt = max(0.0, (n_frames - 3) / max(1, lead_f + tail_f))
            lead_f = int(round(lead_f * sc_lt))
            tail_f = max(0, (n_frames - 3) - lead_f)
        freeze_f = n_frames - lead_f - tail_f

    slam_f = max(0, min(6, int(shot.get('slam_frames', 3))))
    do_flash = bool(shot.get('flash', True))
    seed = int(hashlib.sha256(f'{sid}:{sk}'.encode()).hexdigest()[:8], 16) % 100000
    tmp = tempfile.mkdtemp(prefix=f'cfreeze_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        segs: list[str] = []
        freeze_src_png = os.path.join(tmp, 'freeze_src.png')
        if not is_photo and lead_f > 0:
            lead_mp4 = os.path.join(tmp, 'lead.mp4')
            li: list[str] = []
            lfc: list[str] = []
            _append_media_input_fc(
                dict(shot, ss=ss), OUT_W, OUT_H, lead_f, grade_str, v_by_key, p_by_key,
                raw_dir, norm_dir, li, lfc, 'lvo', ctx_label=f'comic_freeze {sid} lead',
            )
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-reinit_filter', '0', *li, '-filter_complex', ';'.join(lfc),
                 '-map', '[lvo]', *_inter_enc_args(lead_f), lead_mp4],
                capture_output=True, text=True,
            )
            if r.returncode != 0:
                raise RuntimeError(f'comic_freeze lead failed: {r.stderr.strip()}')
            segs.append(lead_mp4)
            subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-i', lead_mp4, '-vf', f'select=eq(n\\,{max(0, lead_f - 1)}),scale=in_range=tv:out_range=pc,format=rgb24',
                 '-fps_mode', 'vfr', '-frames:v', '1', freeze_src_png],
                check=True,
            )
        else:
            _extract_media_still(dict(shot, ss=ss), v_by_key, p_by_key, raw_dir, norm_dir, freeze_src_png, grade_str, max_dim=1920)

        card_png = os.path.join(tmp, 'card.png')
        _render_comic_freeze_card_png(freeze_src_png, card_png, dict(shot, pre_graded=True), fdir, seed=seed)
        fr_frames: list[str] = []
        if do_flash and freeze_f >= 4 and lead_f > 0:
            fl_col = str(shot.get('flash_color') or '#FFF7E8').strip()
            parse_hex_rgb(fl_col, 'comic_freeze flash_color')
            fl_a = max(0.0, min(1.0, float(shot.get('flash_alpha', 0.38))))
            fl0 = os.path.join(tmp, 'fl0.png')
            fl1 = os.path.join(tmp, 'fl1.png')
            subprocess.run(['magick', card_png, '-fill', fl_col, '-colorize', str(int(round(fl_a * 100))), f'PNG24:{fl0}'], check=True)
            subprocess.run(['magick', card_png, '-fill', fl_col, '-colorize', str(int(round(fl_a * 42))), f'PNG24:{fl1}'], check=True)
            fr_frames += [fl0, fl1]
        rem_fr = freeze_f - len(fr_frames)
        n_slam = min(slam_f, max(0, rem_fr - 1))
        for si in range(n_slam):
            u = si / max(1, slam_f)
            sc_s = 1.10 - 0.10 * (u ** 0.7)
            sw_s, sh_s = int(round(OUT_W * sc_s)), int(round(OUT_H * sc_s))
            sp = os.path.join(tmp, f'slam_{si}.png')
            subprocess.run(
                ['magick', card_png, '-resize', f'{sw_s}x{sh_s}!', '-gravity', 'center',
                 '-crop', f'{OUT_W}x{OUT_H}+0+0', '+repage', f'PNG24:{sp}'],
                check=True,
            )
            fr_frames.append(sp)
        while len(fr_frames) < freeze_f:
            fr_frames.append(card_png)
        freeze_mp4 = os.path.join(tmp, 'freeze.mp4')
        _encode_jpg_seq_segment(fr_frames, freeze_mp4, os.path.join(tmp, 'fseq'))
        segs.append(freeze_mp4)

        if not is_photo and tail_f > 0:
            tail_ss = ss + lead_f / FPS
            tail_mp4 = os.path.join(tmp, 'tail.mp4')
            ti: list[str] = []
            tfc: list[str] = []
            _append_media_input_fc(
                dict(shot, ss=tail_ss), OUT_W, OUT_H, tail_f, grade_str, v_by_key, p_by_key,
                raw_dir, norm_dir, ti, tfc, 'tvo', ctx_label=f'comic_freeze {sid} tail',
            )
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-reinit_filter', '0', *ti, '-filter_complex', ';'.join(tfc),
                 '-map', '[tvo]', *_inter_enc_args(tail_f), tail_mp4],
                capture_output=True, text=True,
            )
            if r.returncode != 0:
                raise RuntimeError(f'comic_freeze tail failed: {r.stderr.strip()}')
            segs.append(tail_mp4)

        if len(segs) == 1:
            shutil.copyfile(segs[0], out_path)
        else:
            clst = os.path.join(tmp, 'concat.txt')
            with open(clst, 'w') as cf:
                for sp in segs:
                    cf.write(f"file '{sp}'\n")
            subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-f', 'concat', '-safe', '0', '-i', clst, '-c', 'copy', out_path],
                check=True,
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def render_comic_spread_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    n_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
    fdir: str,
) -> None:
    """2- or 3-panel slanted diagonal comic-page spread popping in sequentially with thick black gutters."""
    sid = shot['id']
    raw_panels = shot.get('panels') or []
    if not isinstance(raw_panels, list) or len(raw_panels) not in (2, 3):
        die(f'comic_spread shot {sid} requires panels list with 2 or 3 items')
    panels: list[dict[str, Any]] = []
    for i, p in enumerate(raw_panels):
        if isinstance(p, str):
            panels.append({'src': p})
        elif isinstance(p, dict) and p.get('src'):
            panels.append(dict(p))
        else:
            die(f'comic_spread shot {sid} panels[{i}] must be a source ID or object with src')

    bg_hex = str(shot.get('bg_hex') or '#F6EFE0').strip()
    g_col = str(shot.get('gutter_color') or '#0B0B0D').strip()
    parse_hex_rgb(bg_hex, 'comic_spread bg_hex')
    parse_hex_rgb(g_col, 'comic_spread gutter_color')
    g_px = max(4, min(28, int(shot.get('gutter_px', 12))))
    skew = max(-10.0, min(10.0, float(shot.get('skew', 4.0))))
    stagger_f = max(2, f_of(float(shot.get('stagger', 0.40))))
    env = font_env(fdir)
    bfont = pick_font(fdir, 'Bangers-Regular.ttf')

    x0, x1 = 42, OUT_W - 42
    y_top = max(80, min(600, int(shot.get('y_top', 220))))
    y_bot = max(y_top + 400, min(OUT_H - 80, int(shot.get('y_bot', 1620))))
    shot_ink = shot.get('comic_ink')
    shot_accent = str(shot.get('accent_hex') or '#FF2E43').strip()
    pw = x1 - x0
    dy = int(max(-86, min(86, round(pw * math.tan(math.radians(skew)) * 0.5))))
    half_g = g_px + 4
    if len(panels) == 2:
        ym = (y_top + y_bot) // 2
        polys = [
            [(x0, y_top), (x1, y_top), (x1, ym - dy - half_g), (x0, ym + dy - half_g)],
            [(x0, ym + dy + half_g), (x1, ym - dy + half_g), (x1, y_bot), (x0, y_bot)],
        ]
    else:
        y1 = y_top + (y_bot - y_top) // 3
        y2 = y_top + 2 * (y_bot - y_top) // 3
        polys = [
            [(x0, y_top), (x1, y_top), (x1, y1 - dy - half_g), (x0, y1 + dy - half_g)],
            [(x0, y1 + dy + half_g), (x1, y1 - dy + half_g), (x1, y2 + dy - half_g), (x0, y2 - dy - half_g)],
            [(x0, y2 - dy + half_g), (x1, y2 + dy + half_g), (x1, y_bot), (x0, y_bot)],
        ]

    n_p = len(panels)
    pop_f = [0]
    for i in range(1, n_p):
        pop_f.append(min(max(2, n_frames - 4 * (n_p - i)), head + i * stagger_f))
        if pop_f[-1] <= pop_f[-2]:
            pop_f[-1] = min(n_frames - 1, pop_f[-2] + 2)

    tmp = tempfile.mkdtemp(prefix=f'cspread_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        bg_p = os.path.join(tmp, 'bg.png')
        _make_comic_halftone_bg_png(bg_p, bg_hex)

        inputs: list[str] = ['-i', bg_p]
        fc: list[str] = [
            f'[0:v]scale={OUT_W}:{OUT_H}:in_range=pc:out_range=tv:out_color_matrix=bt709,'
            f'format=yuv420p,loop=loop={n_frames + 2}:size=1:start=0,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[base]'
        ]
        cur = 'base'
        for i, (pan, poly) in enumerate(zip(panels, polys)):
            min_x = min(pt[0] for pt in poly)
            max_x = max(pt[0] for pt in poly)
            min_y = min(pt[1] for pt in poly)
            max_y = max(pt[1] for pt in poly)
            bw, bh = max(4, (max_x - min_x) // 2 * 2), max(4, (max_y - min_y) // 2 * 2)
            poly_s = ' '.join(f'{px},{py}' for px, py in poly)
            poly_sh = ' '.join(f'{px + 10},{py + 10}' for px, py in poly)
            mask_p = os.path.join(tmp, f'pm_{i}.png')
            bord_p = os.path.join(tmp, f'pb_{i}.png')
            sh_p = os.path.join(tmp, f'ps_{i}.png')
            subprocess.run([
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black',
                '-fill', 'white', '-draw', f'polygon {poly_s}',
                '-colorspace', 'Gray', '-depth', '8', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mask_p,
            ], check=True)
            subprocess.run([
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '-fill', 'rgba(11,11,13,0.72)', '-draw', f'polygon {poly_sh}',
                '-blur', '0x6', f'PNG32:{sh_p}',
            ], check=True)
            subprocess.run([
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '-fill', 'none', '-stroke', g_col, '-strokewidth', str(g_px),
                '-draw', f'polygon {poly_s}', f'PNG32:{bord_p}',
            ], check=True)

            pf0 = pop_f[i]
            alive = max(1, n_frames - pf0)
            sh_idx = sum(1 for tok in inputs if tok == '-i')
            inputs += ['-i', sh_p]
            fc.append(f'[{sh_idx}:v]format=rgba,loop=loop={alive + 2}:size=1:start=0,settb=1/{FPS},setpts=(N+{pf0})/{FPS}/TB[sh{i}]')
            fc.append(f"[{cur}][sh{i}]overlay=0:0:eof_action=pass:enable='between(n,{pf0},{n_frames - 1})'[cs{i}a]")

            if pan.get('comic_ink') is not None:
                use_ink = bool(pan['comic_ink'])
            elif shot_ink is not None:
                use_ink = bool(shot_ink)
            else:
                use_ink = True
            gn = pan.get('grade')
            if gn and gn not in GRADES:
                die(f'Unknown grade {gn!r} in comic_spread {sid} panels[{i}]')
            g_use = GRADES[gn] if gn else grade_str
            # Face-aware default focus_y=0.35 when omitted on horizontal spread strips; honor explicit focus/focus_x/focus_y.
            if pan.get('focus') is not None:
                foc_x, foc_y = float(pan['focus'][0]), float(pan['focus'][1])
            else:
                foc_x = float(pan.get('focus_x', 0.5))
                foc_y = float(pan.get('focus_y', 0.35))
            pan_eff = dict(pan, focus=[foc_x, foc_y])
            if use_ink or not (str(pan['src']) in v_by_key):
                st_p = os.path.join(tmp, f'st_{i}.png')
                _extract_media_still(pan_eff, v_by_key, p_by_key, raw_dir, norm_dir, st_p, g_use, max_dim=1400)
                pan_img = os.path.join(tmp, f'pi_{i}.png')
                if use_ink:
                    _stylize_comic_panel_png(
                        st_p, pan_img, bw, bh, focus=(foc_x, foc_y),
                        halftone=bool(pan.get('halftone', True)),
                        posterize=int(pan.get('posterize', 7)),
                        speedlines=bool(pan.get('speedlines', False)),
                        accent_hex=str(pan.get('accent_hex') or shot_accent),
                        seed=300 + i, pre_graded=True,
                    )
                else:
                    _cover_crop_photo(st_p, pan_img, bw, bh, foc_x, foc_y)
                full_pan = os.path.join(tmp, f'pf_{i}.png')
                subprocess.run([
                    'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                    pan_img, '-gravity', 'NorthWest', '-geometry', f'+{min_x}+{min_y}', '-composite',
                    mask_p, '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
                    '-compose', 'Over', bord_p, '-composite', f'PNG32:{full_pan}',
                ], check=True)
                p_idx = sum(1 for tok in inputs if tok == '-i')
                inputs += ['-i', full_pan]
                z_pop = 'if(lt(n,2),1.05-0.025*n,1.0)'
                cx_c = min_x + bw // 2
                cy_c = min_y + bh // 2
                fc.append(
                    f'[{p_idx}:v]format=rgba,loop=loop={alive + 2}:size=1:start=0,'
                    f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={alive},'
                    f"scale=w='trunc({OUT_W}*{z_pop}/2)*2':h='trunc({OUT_H}*{z_pop}/2)*2':eval=frame:flags=lanczos,"
                    f'setpts=PTS+{pf0}/{FPS}/TB[pv{i}]'
                )
                fc.append(
                    f"[cs{i}a][pv{i}]overlay=x='{cx_c}*(1-w/{OUT_W})':y='{cy_c}*(1-h/{OUT_H})':eof_action=pass:enable='between(n,{pf0},{n_frames - 1})'[cs{i}b]"
                )
            else:
                _append_media_input_fc(
                    pan_eff, bw, bh, alive, g_use, v_by_key, p_by_key, raw_dir, norm_dir,
                    inputs, fc, f'pr{i}', ctx_label=f'comic_spread {sid} panels[{i}]',
                )
                rel_poly = ' '.join(f'{px - min_x},{py - min_y}' for px, py in poly)
                rmask_p = os.path.join(tmp, f'rm_{i}.png')
                subprocess.run([
                    'magick', '-size', f'{bw}x{bh}', 'xc:black', '-fill', 'white',
                    '-draw', f'polygon {rel_poly}', '-colorspace', 'Gray', '-depth', '8', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', rmask_p,
                ], check=True)
                m_idx = sum(1 for tok in inputs if tok == '-i')
                inputs += ['-i', rmask_p]
                b_idx = sum(1 for tok in inputs if tok == '-i')
                inputs += ['-i', bord_p]
                fc.append(f'[{m_idx}:v]format=gray,loop=loop={alive + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={alive}[rm{i}]')
                fc.append(f'[pr{i}]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[prg{i}]')
                fc.append(f'[prg{i}][rm{i}]alphamerge,setpts=PTS+{pf0}/{FPS}/TB[pa{i}]')
                fc.append(f"[cs{i}a][pa{i}]overlay=x={min_x}:y={min_y}:eof_action=pass:enable='between(n,{pf0},{n_frames - 1})'[cs{i}m]")
                fc.append(f'[{b_idx}:v]format=rgba,loop=loop={alive + 2}:size=1:start=0,settb=1/{FPS},setpts=(N+{pf0})/{FPS}/TB[bd{i}]')
                fc.append(f"[cs{i}m][bd{i}]overlay=0:0:eof_action=pass:enable='between(n,{pf0},{n_frames - 1})'[cs{i}b]")
            cur = f'cs{i}b'

            if pan.get('caption') or pan.get('burst'):
                ov_p = os.path.join(tmp, f'pov_{i}.png')
                ocmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
                if pan.get('caption'):
                    cp_b = os.path.join(tmp, f'pcap_{i}.png')
                    cw_b, ch_b, _ = _render_comic_caption_box_png(cp_b, pan['caption'], fdir, max_w=460, env=env)
                    cx_b, cy_b = _clamp_box_safe(76, max(SAFE_TOP + 10, min_y + 24), cw_b, ch_b)
                    ocmd += [cp_b, '-gravity', 'NorthWest', '-geometry', f'+{cx_b}+{cy_b}', '-composite']
                if pan.get('burst'):
                    bd = {'text': pan['burst']} if isinstance(pan['burst'], str) else dict(pan['burst'])
                    if str(bd.get('text') or '').strip():
                        bp_s = os.path.join(tmp, f'pbst_{i}.png')
                        bw_s, bh_s = _draw_starburst_png(
                            bp_s, str(bd['text']), bfont,
                            bg_hex=str(bd.get('bg') or '#FF2E43'),
                            ink_hex=str(bd.get('ink') or '#FFFFFF'),
                            angle=float(bd.get('angle', -6.0)),
                            scale=float(bd.get('scale', 0.72)), max_w=320, env=env,
                        )
                        bx_s, by_s = _clamp_box_safe(OUT_W - SAFE_RIGHT - bw_s - 10, max(SAFE_TOP + 10, (min_y + max_y) // 2 - bh_s // 2), bw_s, bh_s)
                        ocmd += [bp_s, '-gravity', 'NorthWest', '-geometry', f'+{bx_s}+{by_s}', '-composite']
                subprocess.run([*ocmd, f'PNG32:{ov_p}'], check=True)
                o_idx = sum(1 for tok in inputs if tok == '-i')
                inputs += ['-i', ov_p]
                fc.append(f'[{o_idx}:v]format=rgba,loop=loop={alive + 2}:size=1:start=0,settb=1/{FPS},setpts=(N+{pf0})/{FPS}/TB[po{i}]')
                fc.append(f"[{cur}][po{i}]overlay=0:0:eof_action=pass:enable='between(n,{pf0},{n_frames - 1})'[cs{i}c]")
                cur = f'cs{i}c'

        fc.append(f'[{cur}]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[vo]')
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
             '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f'comic_spread failed: {r.stderr.strip()}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _span_ramp_expr(spans: list[tuple[int, int]], n_frames: int, fade_f: int = 4) -> str:
    """Build a 0..255 FFmpeg geq luma expression with smooth fade_f-frame ramps around each [a, b] span."""
    if not spans:
        return '0'
    ff = max(1, int(fade_f))
    terms: list[str] = []
    for a, b in spans:
        left = '1' if a <= 0 else f'clip((N-{a - 1})/{ff},0,1)'
        right = '1' if b >= n_frames - 1 else f'clip(({b + ff}-N)/{ff},0,1)'
        terms.append(f'({left}*{right})')
    return f"round(255*clip({'+'.join(terms)},0,1))"


def _item_focus_xy(item: dict[str, Any], default: tuple[float, float] = (0.5, 0.5)) -> tuple[float, float]:
    foc = item.get('focus')
    if isinstance(foc, (list, tuple)) and len(foc) >= 2:
        fx, fy = float(foc[0]), float(foc[1])
    else:
        fx, fy = default
    if item.get('focus_x') is not None:
        fx = float(item['focus_x'])
    if item.get('focus_y') is not None:
        fy = float(item['focus_y'])
    return max(0.0, min(1.0, fx)), max(0.0, min(1.0, fy))


def render_dual_cam_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    n_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
) -> None:
    """Clean dual-camera full-bleed + rounded-corner PiP shot (zero branded UI) with optional swap_at 4f pop."""
    sid = shot['id']
    raw_m, raw_p = shot.get('main'), shot.get('pip')
    if not raw_m or not raw_p:
        die(f'dual_cam shot {sid} requires both main and pip sources')
    m_item = {'src': raw_m} if isinstance(raw_m, str) else dict(raw_m)
    p_item = {'src': raw_p} if isinstance(raw_p, str) else dict(raw_p)
    corner = str(shot.get('corner') or 'top_left').strip().lower()
    if corner not in ('top_left', 'top_right', 'bottom_left', 'bottom_right'):
        die(f'dual_cam shot {sid} invalid corner {corner!r}')
    pip_w = max(140, min(520, int(shot.get('pip_w', 300)) // 2 * 2))
    pip_h = max(140, min(720, int(shot.get('pip_h', 400)) // 2 * 2))
    rad = max(0, min(min(pip_w, pip_h) // 2, int(shot.get('radius', 28))))
    bpx = max(0, min(16, int(shot.get('border_px', 5))))
    bcol = str(shot.get('border_color') or '#FFFFFF').strip()
    parse_hex_rgb(bcol, 'dual_cam border_color')

    if corner == 'top_left':
        px, py = 76, 296
    elif corner == 'top_right':
        px, py = OUT_W - 76 - pip_w, 296
    elif corner == 'bottom_left':
        px, py = 76, OUT_H - SAFE_BOTTOM - 28 - pip_h
    else:
        px, py = OUT_W - SAFE_RIGHT - 20 - pip_w, OUT_H - SAFE_BOTTOM - 28 - pip_h
    px, py = _clamp_box_safe(px, py, pip_w + 2 * bpx, pip_h + 2 * bpx)

    raw_sw = shot.get('swap_at')
    swaps: list[int] = []
    if isinstance(raw_sw, (int, float)) and not isinstance(raw_sw, bool):
        swaps = [head + f_of(float(raw_sw))]
    elif isinstance(raw_sw, list):
        swaps = [head + f_of(float(x)) for x in raw_sw]
    swaps = sorted(set(f for f in swaps if 0 < f < n_frames))
    swap_spans: list[tuple[int, int]] = []
    is_sw = False
    prev_f = 0
    for sf in [*swaps, n_frames]:
        if is_sw and sf > prev_f:
            swap_spans.append((prev_f, sf - 1))
        is_sw = not is_sw
        prev_f = sf
    en_swap = '+'.join(f'between(n,{a},{b})' for a, b in swap_spans) if swap_spans else ''

    tmp = tempfile.mkdtemp(prefix=f'dual_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        mask_p = os.path.join(tmp, 'pmask.png')
        chrome_p = os.path.join(tmp, 'pchrome.png')
        pad_c = 14
        cw_c, ch_c = pip_w + 2 * bpx + 2 * pad_c, pip_h + 2 * bpx + 2 * pad_c
        subprocess.run([
            'magick', '-size', f'{pip_w}x{pip_h}', 'xc:black', '-fill', 'white',
            '-draw', f'roundrectangle 0,0 {pip_w - 1},{pip_h - 1} {rad},{rad}',
            '-colorspace', 'Gray', f'PNG8:{mask_p}',
        ], check=True)
        chrome_cmd = [
            'magick', '-size', f'{cw_c}x{ch_c}', 'xc:none',
            '(', '-size', f'{cw_c}x{ch_c}', 'xc:none', '-fill', 'rgba(0,0,0,0.68)',
            '-draw', f'roundrectangle {pad_c},{pad_c + 4} {cw_c - pad_c - 1},{ch_c - pad_c + 3} {rad + bpx},{rad + bpx}',
            '-blur', '0x7', ')', '-composite',
            '(', '-size', f'{cw_c}x{ch_c}', 'xc:none', '-fill', 'white',
            '-draw', f'roundrectangle {pad_c + bpx},{pad_c + bpx} {cw_c - pad_c - bpx - 1},{ch_c - pad_c - bpx - 1} {rad},{rad}',
            ')', '-compose', 'DstOut', '-composite', '-compose', 'Over',
        ]
        if bpx > 0:
            chrome_cmd += [
                '-fill', 'none', '-stroke', bcol, '-strokewidth', str(bpx),
                '-draw', f'roundrectangle {pad_c + bpx / 2:.1f},{pad_c + bpx / 2:.1f} {cw_c - pad_c - bpx / 2 - 1:.1f},{ch_c - pad_c - bpx / 2 - 1:.1f} {rad + bpx / 2:.1f},{rad + bpx / 2:.1f}',
            ]
        subprocess.run([*chrome_cmd, f'PNG32:{chrome_p}'], check=True)

        inputs: list[str] = []
        fc: list[str] = []
        m_fx, m_fy = _item_focus_xy(m_item)
        p_fx, p_fy = _item_focus_xy(p_item)
        m_item_f = dict(m_item, focus=[m_fx, m_fy])
        p_item_f = dict(p_item, focus=[p_fx, p_fy])
        m_dr = 0.04 if str(m_item['src']) in p_by_key else 0.0
        p_dr = 0.04 if str(p_item['src']) in p_by_key else 0.0
        _append_media_input_fc(m_item_f, OUT_W, OUT_H, n_frames, grade_str, v_by_key, p_by_key, raw_dir, norm_dir, inputs, fc, 'mf_raw', ctx_label=f'dual_cam {sid} main', drift=m_dr, head_s=head / FPS)
        _append_media_input_fc(p_item_f, OUT_W, OUT_H, n_frames, grade_str, v_by_key, p_by_key, raw_dir, norm_dir, inputs, fc, 'pf_raw', ctx_label=f'dual_cam {sid} pip', drift=p_dr, head_s=head / FPS)
        if en_swap:
            sw_ff = max(1, min(12, int(shot.get('swap_fade_frames', 4))))
            rmp_e = _span_ramp_expr(swap_spans, n_frames, fade_f=sw_ff)
            fc.append(
                f'color=c=black:s=2x2:r={FPS}:d={(n_frames + 2) / FPS:.4f},format=gray,'
                f"settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames},geq=lum='{rmp_e}',split=2[sw_g1][sw_g2]"
            )
            fc.append(f'[sw_g1]scale={OUT_W}:{OUT_H}:flags=neighbor[sw_bg_m]')
            fc.append(f'[sw_g2]scale={pip_w}:{pip_h}:flags=neighbor[sw_pip_m]')
            fc.append('[mf_raw]split=2[m_bg][m_fg]')
            fc.append('[pf_raw]split=2[p_bg][p_fg]')
            fc.append('[p_bg]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[p_bg_r]')
            fc.append('[p_bg_r][sw_bg_m]alphamerge[p_bg_a]')
            fc.append('[m_bg][p_bg_a]overlay=0:0:eof_action=pass[bg]')
            fc.append(
                f'[p_fg]scale={pip_w}:{pip_h}:force_original_aspect_ratio=increase:flags=lanczos,'
                f"crop={pip_w}:{pip_h}:x='(iw-{pip_w})*{p_fx:.3f}':y='(ih-{pip_h})*{p_fy:.3f}',"
                'scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[p_sm]'
            )
            fc.append(
                f'[m_fg]scale={pip_w}:{pip_h}:force_original_aspect_ratio=increase:flags=lanczos,'
                f"crop={pip_w}:{pip_h}:x='(iw-{pip_w})*{m_fx:.3f}':y='(ih-{pip_h})*{m_fy:.3f}',"
                'scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[m_sm]'
            )
            fc.append('[m_sm][sw_pip_m]alphamerge[m_sm_a]')
            fc.append('[p_sm][m_sm_a]overlay=0:0:eof_action=pass,format=rgb24[pip_rgb]')
        else:
            fc.append('[mf_raw]null[bg]')
            fc.append(
                f'[pf_raw]scale={pip_w}:{pip_h}:force_original_aspect_ratio=increase:flags=lanczos,'
                f"crop={pip_w}:{pip_h}:x='(iw-{pip_w})*{p_fx:.3f}':y='(ih-{pip_h})*{p_fy:.3f}',"
                'scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[pip_rgb]'
            )
        m_idx = sum(1 for tok in inputs if tok == '-i')
        inputs += ['-i', mask_p]
        c_idx = sum(1 for tok in inputs if tok == '-i')
        inputs += ['-i', chrome_p]
        fc.append(f'[{m_idx}:v]format=gray,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[pm]')
        fc.append(f'[{c_idx}:v]format=rgba,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[pc]')
        fc.append('[pip_rgb][pm]alphamerge[pip_a]')
        fc.append(
            f'color=c=black@0.0:s={cw_c}x{ch_c}:r={FPS}:d={(n_frames + 2) / FPS:.4f},format=rgba,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[pbox]'
        )
        fc.append(f'[pbox][pip_a]overlay={pad_c + bpx}:{pad_c + bpx}[pbox1]')
        fc.append('[pbox1][pc]overlay=0:0[pip_fin]')
        if swaps:
            pop_terms = [f'if(between(floor(t*{FPS}+0.5),{sf},{sf + 3}),0.12*(1-(floor(t*{FPS}+0.5)-{sf})/4),0)' for sf in swaps]
            pop_e = '+'.join(pop_terms)
            fc.append(
                f"[pip_fin]scale=w='trunc({cw_c}*(1+{pop_e})/2)*2':h='trunc({ch_c}*(1+{pop_e})/2)*2':eval=frame:flags=lanczos[pip_pop]"
            )
            fc.append(f"[bg][pip_pop]overlay=x='{px - pad_c}+({cw_c}-w)/2':y='{py - pad_c}+({ch_c}-h)/2':eof_action=pass[vm]")
        else:
            fc.append(f'[bg][pip_fin]overlay=x={px - pad_c}:y={py - pad_c}:eof_action=pass[vm]')
        fc.append('[vm]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[vo]')
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
             '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f'dual_cam failed: {r.stderr.strip()}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def render_live_bento_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    n_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
) -> None:
    """3 simultaneous live video/photo panels with color-pop focal highlight & active persimmon border."""
    sid = shot['id']
    raw_panels = shot.get('panels') or []
    if not isinstance(raw_panels, list) or len(raw_panels) != 3:
        die(f'live_bento shot {sid} requires panels list with exactly 3 items')
    panels = [{'src': p} if isinstance(p, str) else dict(p) for p in raw_panels]
    for i, p in enumerate(panels):
        if not p.get('src'):
            die(f'live_bento shot {sid} panels[{i}] missing src')
    layout = str(shot.get('layout') or 'left_tall').strip().lower()
    if layout not in ('left_tall', 'right_tall', 'top_wide'):
        die(f'live_bento shot {sid} invalid layout {layout!r} (left_tall, right_tall, top_wide)')
    bg_hex = str(shot.get('bg_hex') or '#0E1114').strip()
    act_col = str(shot.get('active_color') or '#E85D3F').strip()
    inact_col = str(shot.get('inactive_color') or '#F2EFE9').strip()
    for lbl_c, hx in (('bg_hex', bg_hex), ('active_color', act_col), ('inactive_color', inact_col)):
        parse_hex_rgb(hx, f'live_bento {lbl_c}')
    g = max(4, min(48, (int(shot.get('gutter', 18)) // 2) * 2))
    rad = max(0, min(60, int(shot.get('radius', 18))))
    inact_sat = max(0.0, min(1.0, float(shot.get('inactive_sat', 0.18))))
    inact_br = max(-0.35, min(0.15, float(shot.get('inactive_brightness', -0.08))))
    inact_ct = max(0.75, min(1.10, float(shot.get('inactive_contrast', 0.94))))
    act_sw = max(1.0, min(10.0, float(shot.get('active_border_px', 3.0))))
    inact_sw = max(0.5, min(6.0, float(shot.get('inactive_border_px', 1.5))))
    use_glow = bool(shot.get('glow', True))
    focus_ff = max(1, min(12, int(shot.get('focus_fade_frames', 5))))

    x0 = max(16, min(180, (int(shot.get('pad_x', 44)) // 2) * 2))
    y0 = max(120, min(480, (int(shot.get('y0', 290)) // 2) * 2))
    W = (OUT_W - 2 * x0) // 2 * 2
    x0 = (OUT_W - W) // 2
    H = max(600, min(1560, (int(shot.get('h', 1150)) // 2) * 2))
    if layout == 'left_tall':
        lw = int((W - g) * 0.54) // 2 * 2
        rw = (W - g) - lw
        th = int((H - g) * 0.52) // 2 * 2
        bh = (H - g) - th
        boxes = [(x0, y0, lw, H), (x0 + lw + g, y0, rw, th), (x0 + lw + g, y0 + th + g, rw, bh)]
    elif layout == 'right_tall':
        rw = int((W - g) * 0.54) // 2 * 2
        lw = (W - g) - rw
        th = int((H - g) * 0.52) // 2 * 2
        bh = (H - g) - th
        boxes = [(x0, y0, lw, th), (x0, y0 + th + g, lw, bh), (x0 + lw + g, y0, rw, H)]
    else:
        th = int((H - g) * 0.48) // 2 * 2
        bh = (H - g) - th
        lw = (W - g) // 2 // 2 * 2
        rw = (W - g) - lw
        boxes = [(x0, y0, W, th), (x0, y0 + th + g, lw, bh), (x0 + lw + g, y0 + th + g, rw, bh)]

    raw_ft = shot.get('focus_times')
    events: list[tuple[int, int]] = []
    if isinstance(raw_ft, list) and raw_ft:
        for ev in raw_ft:
            if isinstance(ev, dict):
                tf = max(0, min(n_frames - 1, head + f_of(float(ev.get('t', 0.0)))))
                idx_f = max(0, min(2, int(ev.get('index', 0))))
                events.append((tf, idx_f))
    if not events:
        events = [(0, 0)]
    events.sort(key=lambda e: e[0])
    if events[0][0] > 0:
        events.insert(0, (0, events[0][1]))
    spans_by_idx: dict[int, list[tuple[int, int]]] = {0: [], 1: [], 2: []}
    for ei, (sf, idx_f) in enumerate(events):
        ef = events[ei + 1][0] - 1 if ei + 1 < len(events) else n_frames - 1
        if ef >= sf:
            spans_by_idx[idx_f].append((sf, ef))

    tmp = tempfile.mkdtemp(prefix=f'bento_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        bg_ff = '0x' + bg_hex[1:]
        br_bg, bg_bg, bb_bg = parse_hex_rgb(bg_hex)
        bg_is_dark = (0.299 * br_bg + 0.587 * bg_bg + 0.114 * bb_bg) < 72
        inputs: list[str] = []
        if bg_is_dark:
            bg_png = os.path.join(tmp, 'bento_bg.png')
            _make_textured_matte_png(bg_png, bg_hex, grain_pct=1.8, seed=12)
            inputs += ['-i', bg_png]
            fc: list[str] = [
                f'[0:v]scale={OUT_W}:{OUT_H}:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
                f'loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[base]'
            ]
        else:
            fc = [
                f'color=c={bg_ff}:s={OUT_W}x{OUT_H}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
                'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[base]'
            ]
        cur = 'base'
        ramp_lbls: dict[int, str] = {}
        for idx, (pan, (bx, by, bw, bh)) in enumerate(zip(panels, boxes)):
            dr = 0.04 if str(pan['src']) in p_by_key else 0.0
            _append_media_input_fc(pan, bw, bh, n_frames, grade_str, v_by_key, p_by_key, raw_dir, norm_dir, inputs, fc, f'bp{idx}', ctx_label=f'live_bento {sid} panels[{idx}]', drift=dr, head_s=head / FPS)
            mp = os.path.join(tmp, f'bm_{idx}.png')
            subprocess.run([
                'magick', '-size', f'{bw * 2}x{bh * 2}', 'xc:black', '-fill', 'white',
                '-draw', f'roundrectangle 0,0 {bw * 2 - 1},{bh * 2 - 1} {rad * 2},{rad * 2}',
                '-filter', 'Lanczos', '-resize', f'{bw}x{bh}!',
                '-colorspace', 'Gray', '-depth', '8', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp,
            ], check=True)
            m_idx = sum(1 for tok in inputs if tok == '-i')
            inputs += ['-i', mp]
            sp_list = spans_by_idx[idx]
            dim_f = f'eq=saturation={inact_sat:.3f}:brightness={inact_br:.3f}:contrast={inact_ct:.3f}'
            if not sp_list:
                fc.append(f'[{m_idx}:v]format=gray,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[bmk{idx}]')
                fc.append(f'[bp{idx}]{dim_f},scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[bpr{idx}]')
                fc.append(f'[bpr{idx}][bmk{idx}]alphamerge[bpa{idx}]')
                fc.append(f'[{cur}][bpa{idx}]overlay={bx}:{by}:eof_action=pass[bmix{idx}]')
            elif len(sp_list) == 1 and sp_list[0] == (0, n_frames - 1):
                fc.append(f'[{m_idx}:v]format=gray,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[bmk{idx}]')
                fc.append(f'[bp{idx}]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[bpr{idx}]')
                fc.append(f'[bpr{idx}][bmk{idx}]alphamerge[bpa{idx}]')
                fc.append(f'[{cur}][bpa{idx}]overlay={bx}:{by}:eof_action=pass[bmix{idx}]')
            else:
                rmp_e = _span_ramp_expr(sp_list, n_frames, fade_f=focus_ff)
                fc.append(
                    f'color=c=black:s=2x2:r={FPS}:d={(n_frames + 2) / FPS:.4f},format=gray,'
                    f"settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames},geq=lum='{rmp_e}',split=2[brmp{idx}p][brmp{idx}b]"
                )
                ramp_lbls[idx] = f'brmp{idx}b'
                fc.append(f'[{m_idx}:v]format=gray,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames},split=2[bmk{idx}d][bmk{idx}a]')
                fc.append(f'[brmp{idx}p]scale={bw}:{bh}:flags=neighbor[brmps{idx}]')
                fc.append(f"[bmk{idx}a][brmps{idx}]lut2=c0='x*y/255'[bmka{idx}]")
                fc.append(f'[bp{idx}]split=2[bp{idx}d][bp{idx}a]')
                fc.append(f'[bp{idx}d]{dim_f},scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[bprd{idx}]')
                fc.append(f'[bp{idx}a]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24[bpra{idx}]')
                fc.append(f'[bprd{idx}][bmk{idx}d]alphamerge[bpad{idx}]')
                fc.append(f'[bpra{idx}][bmka{idx}]alphamerge[bpaa{idx}]')
                fc.append(f'[{cur}][bpad{idx}]overlay={bx}:{by}:eof_action=pass[bmix{idx}d]')
                fc.append(f'[bmix{idx}d][bpaa{idx}]overlay={bx}:{by}:eof_action=pass[bmix{idx}]')
            cur = f'bmix{idx}'

        # 2x supersampled strictly inset rounded borders (zero gutter asymmetry or 1px white halo fringe).
        for ai in sorted(k for k, v in spans_by_idx.items() if v):
            bp_png = os.path.join(tmp, f'bord_{ai}.png')
            bcmd = ['magick', '-size', f'{OUT_W * 2}x{OUT_H * 2}', 'xc:none']
            if use_glow:
                gbx, gby, gbw, gbh = boxes[ai]
                g_ins = act_sw
                g_rad = max(0.0, rad * 2 - g_ins)
                bcmd += [
                    '(', '-size', f'{OUT_W * 2}x{OUT_H * 2}', 'xc:none', '-fill', 'none',
                    '-stroke', act_col, '-strokewidth', f'{act_sw * 2.4:.1f}',
                    '-draw', f'roundrectangle {gbx * 2 + g_ins:.1f},{gby * 2 + g_ins:.1f} {(gbx + gbw) * 2 - 1 - g_ins:.1f},{(gby + gbh) * 2 - 1 - g_ins:.1f} {g_rad:.1f},{g_rad:.1f}',
                    '-blur', '0x28', '-channel', 'A', '-evaluate', 'multiply', '0.32', '+channel', ')',
                    '-compose', 'Over', '-composite',
                ]
            bcmd += ['-fill', 'none']
            for idx, (bx, by, bw, bh) in enumerate(boxes):
                is_a = (idx == ai)
                col = act_col if is_a else hex_to_rgba(inact_col, 0.42, 'bento inactive')
                sw2 = (act_sw if is_a else inact_sw) * 2.0
                ins = sw2 / 2.0
                r_in = max(0.0, rad * 2.0 - ins)
                bcmd += ['-stroke', col, '-strokewidth', f'{sw2:.2f}',
                         '-draw', f'roundrectangle {bx * 2 + ins:.2f},{by * 2 + ins:.2f} {(bx + bw) * 2 - 1 - ins:.2f},{(by + bh) * 2 - 1 - ins:.2f} {r_in:.2f},{r_in:.2f}']
            bcmd += ['-stroke', 'none', '-filter', 'Lanczos', '-resize', f'{OUT_W}x{OUT_H}!', f'PNG32:{bp_png}']
            subprocess.run(bcmd, check=True)
            b_idx = sum(1 for tok in inputs if tok == '-i')
            inputs += ['-i', bp_png]
            if ai in ramp_lbls:
                fc.append(f'[{b_idx}:v]format=rgba,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames},split=2[bor{ai}][boa{ai}]')
                fc.append(f'[boa{ai}]alphaextract[boae{ai}]')
                fc.append(f'[{ramp_lbls[ai]}]scale={OUT_W}:{OUT_H}:flags=neighbor[brmpb{ai}]')
                fc.append(f"[boae{ai}][brmpb{ai}]lut2=c0='x*y/255'[boam{ai}]")
                fc.append(f'[bor{ai}][boam{ai}]alphamerge[bov{ai}]')
                fc.append(f'[{cur}][bov{ai}]overlay=0:0:eof_action=pass[bb{ai}]')
            else:
                en_a = '+'.join(f'between(n,{a},{b})' for a, b in spans_by_idx[ai])
                fc.append(f'[{b_idx}:v]format=rgba,loop=loop={n_frames + 2}:size=1:start=0,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[bov{ai}]')
                fc.append(f"[{cur}][bov{ai}]overlay=0:0:eof_action=pass:enable='{en_a}'[bb{ai}]")
            cur = f'bb{ai}'

        fc.append(f'[{cur}]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[vo]')
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
             '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f'live_bento failed: {r.stderr.strip()}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def render_noir_diptych_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    n_frames: int,
    grade_str: str,
    out_path: str,
) -> None:
    """2-up stacked or side-by-side B&W video/photo diptych with bold crimson #D62828 divider & opposite drift."""
    sid = shot['id']
    raw_p = shot.get('panels') if shot.get('panels') is not None else shot.get('srcs')
    if not isinstance(raw_p, list) or len(raw_p) != 2:
        die(f'noir_diptych shot {sid} requires panels (or srcs) with exactly 2 items')
    panels = [{'src': p} if isinstance(p, str) else dict(p) for p in raw_p]
    div_px = max(2, min(24, int(shot.get('divider_px', 4)) // 2 * 2))
    div_col = str(shot.get('divider_color') or '#D62828').strip()
    parse_hex_rgb(div_col, 'noir_diptych divider_color')
    orient = str(shot.get('orientation') or 'horizontal').strip().lower()
    if orient not in ('horizontal', 'vertical'):
        die(f'noir_diptych shot {sid} orientation must be horizontal or vertical')
    drift = max(0.0, min(0.14, float(shot.get('drift', 0.04))))
    if orient == 'horizontal':
        ph = ((OUT_H - div_px) // 2) // 2 * 2
        boxes = [(0, 0, OUT_W, ph), (0, OUT_H - ph, OUT_W, ph)]
        dirs = ('in', 'out')
    else:
        pw = ((OUT_W - div_px) // 2) // 2 * 2
        boxes = [(0, 0, pw, OUT_H), (OUT_W - pw, 0, pw, OUT_H)]
        dirs = ('left', 'right')
    bg_ff = '0x' + div_col[1:]
    inputs: list[str] = []
    fc: list[str] = [
        f'color=c={bg_ff}:s={OUT_W}x{OUT_H}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
        'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
        f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[base]'
    ]
    cur = 'base'
    for idx, (pan, (bx, by, bw, bh), ddir) in enumerate(zip(panels, boxes, dirs)):
        _append_media_input_fc(pan, bw, bh, n_frames, grade_str, v_by_key, p_by_key, raw_dir, norm_dir, inputs, fc, f'nd{idx}', ctx_label=f'noir_diptych {sid} panels[{idx}]', drift=drift, drift_dir=ddir, head_s=head / FPS)
        fc.append(f'[{cur}][nd{idx}]overlay={bx}:{by}:eof_action=pass[ndm{idx}]')
        cur = f'ndm{idx}'
    fc.append(f'[{cur}]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[vo]')
    r = subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
         '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
         '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f'noir_diptych failed: {r.stderr.strip()}')


def render_rewind_burst_shot(
    shot: dict[str, Any],
    all_shots: list[dict[str, Any]],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    n_frames: int,
    out_path: str,
    work_dir: str,
    fdir: str,
    total_dur: float,
    tail: int = 0,
) -> None:
    """Rapid N->1 reverse rewind burst with optional speed_curve, focus, tail hold, and frame-accurate counter."""
    sid = shot['id']
    fpf = max(1, min(8, int(shot.get('frames_per_flash', 2))))
    speed_curve = str(shot.get('speed_curve') or 'flat').strip().lower()
    raw_fpf_rng = shot.get('fpf_range')
    reverse = bool(shot.get('reverse', True))
    sat = max(0.0, min(1.0, float(shot.get('saturation', 0.28))))
    matte_hex = str(shot.get('matte_color') or shot.get('bg_hex') or '#111014').strip()
    parse_hex_rgb(matte_hex, f'rewind_burst {sid} matte_color')
    fo = max(0.0, float(shot.get('fade_out', 0.22)))
    show_cnt = bool(shot.get('show_counter', True))
    prefix = str(shot.get('counter_prefix') or 'REW').strip().upper()
    cnt_start = float(shot.get('counter_start_s', max(float(total_dur), 12.0)))
    scrub_fx = bool(shot.get('scrub_fx', True))
    tail_f = max(0, min(n_frames - 1, int(tail)))
    active_f = max(1, n_frames - tail_f)

    raw_srcs = shot.get('srcs')
    items: list[dict[str, Any]] = []
    if isinstance(raw_srcs, list) and raw_srcs:
        for val in raw_srcs:
            if isinstance(val, str):
                items.append({'src': val})
            elif isinstance(val, dict) and val.get('src'):
                items.append(dict(val))
    else:
        for other in all_shots:
            if other is shot or other.get('id') == sid:
                continue
            okind = str(other.get('kind') or other.get('type') or '').strip()
            if okind in ('rewind_burst', 'knockout_text', 'print_stack', 'comic_spread', 'dual_cam', 'live_bento', 'noir_diptych'):
                continue
            if other.get('src'):
                ent: dict[str, Any] = {'src': other['src']}
                if other.get('ss') is not None:
                    ss_v = float(other['ss'])
                    se_v = float(other.get('se', ss_v))
                    ent['ss'] = 0.5 * (ss_v + se_v)
                if other.get('focus') is not None:
                    ent['focus'] = list(other['focus'])
                if other.get('focus_x') is not None:
                    ent['focus_x'] = other['focus_x']
                if other.get('focus_y') is not None:
                    ent['focus_y'] = other['focus_y']
                items.append(ent)
    if not items:
        die(f'rewind_burst shot {sid} found no source frames (provide srcs or add other video/photo shots)')
    if reverse:
        items = list(reversed(items))

    # Build slot_for_frame over active_f (supporting optional speed_curve / fpf_range), holding last slot on tail_f.
    if isinstance(raw_fpf_rng, list) and len(raw_fpf_rng) >= 3:
        f_s, f_p, f_e = max(0.5, float(raw_fpf_rng[0])), max(0.5, float(raw_fpf_rng[1])), max(0.5, float(raw_fpf_rng[2]))
    elif speed_curve == 'bell':
        f_s, f_p, f_e = max(3.0, fpf * 1.6), 1.0, max(3.0, fpf * 1.5)
    elif speed_curve == 'ramp_in':
        f_s, f_p, f_e = max(3.5, fpf * 1.8), max(1.0, fpf * 0.6), 1.0
    elif speed_curve == 'ramp_out':
        f_s, f_p, f_e = 1.0, max(1.0, fpf * 0.6), max(3.5, fpf * 1.8)
    else:
        f_s = f_p = f_e = float(fpf)

    slot_for_frame: list[int] = []
    if speed_curve == 'flat' and not (isinstance(raw_fpf_rng, list) and len(raw_fpf_rng) >= 3):
        for fi in range(active_f):
            slot_for_frame.append(fi // fpf)
    else:
        acc_slot = 0.0
        for fi in range(active_f):
            u = fi / max(1, active_f - 1)
            cur_fpf = (f_s + (f_p - f_s) * (u * 2.0)) if u <= 0.5 else (f_p + (f_e - f_p) * ((u - 0.5) * 2.0))
            slot_for_frame.append(int(acc_slot))
            acc_slot += 1.0 / max(1.0, cur_fpf)
    n_slots = max(1, (slot_for_frame[-1] + 1) if slot_for_frame else 1)
    last_slot = n_slots - 1
    slot_for_frame.extend([last_slot] * tail_f)

    # Distribute items monotonically across n_slots (no wrap-around modulo back to item 0).
    chosen: list[dict[str, Any]] = []
    for i in range(n_slots):
        if len(items) == 1:
            idx = 0
        elif len(items) >= n_slots:
            idx = int(round(i * (len(items) - 1) / max(1, n_slots - 1)))
        else:
            idx = min(len(items) - 1, int(i * len(items) / n_slots))
        chosen.append(items[idx])

    slot_counts = Counter(slot_for_frame[:active_f])
    mfont = pick_font(fdir, 'ShareTechMono-Regular.ttf')
    env = font_env(fdir)
    tmp = tempfile.mkdtemp(prefix=f'rew_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        slot_pngs = [os.path.join(tmp, f'sl_{i:03d}.png') for i in range(n_slots)]

        def _make_slot(i: int) -> None:
            it = chosen[i]
            fx, fy = _item_focus_xy(it)
            raw_p = os.path.join(tmp, f'raw_{i:03d}.png')
            _extract_media_still(it, v_by_key, p_by_key, raw_dir, norm_dir, raw_p, grade_str='', max_dim=1920)
            scrub = ''
            if scrub_fx and speed_curve != 'flat' and slot_counts.get(i, 2) == 1:
                jy = 2 if (i % 2 == 0) else -2
                scrub = f',boxblur=lr=2:lp=1,chromashift=cbh=-4:crh=4:edge=smear,scroll=v={jy / OUT_H:.6f}'
            wash = (
                f'scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase:flags=lanczos:in_range=auto:out_range=tv,'
                f"crop={OUT_W}:{OUT_H}:x='(iw-{OUT_W})*{fx:.3f}':y='(ih-{OUT_H})*{fy:.3f}',"
                'setsar=1,format=yuv420p,'
                f'eq=saturation={sat:.3f}:contrast=0.96:brightness=0.03,'
                'colorbalance=rs=-0.05:gs=0.01:bs=0.06:rm=-0.03:gm=0.01:bm=0.05:rh=-0.02:gh=0.01:bh=0.04,'
                "curves=master='0/0.07 0.5/0.52 1/0.92'"
                f'{scrub},scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24,setparams=range=pc'
            )
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-i', raw_p, '-vf', wash, '-frames:v', '1', '-color_range', 'pc', '-colorspace', 'rgb', slot_pngs[i]],
                capture_output=True, text=True,
            )
            if r.returncode != 0:
                raise RuntimeError(r.stderr.strip())

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, n_slots)) as ex:
            list(ex.map(_make_slot, range(n_slots)))

        seq_dir = os.path.join(tmp, 'seq')
        os.makedirs(seq_dir, exist_ok=True)
        for fi in range(n_frames):
            si = slot_for_frame[fi]
            os.symlink(slot_pngs[si], os.path.join(seq_dir, f'rf_{fi:04d}.png'))

        dur = n_frames / FPS
        vf_ops = [
            'scale=in_range=pc:out_range=tv:out_color_matrix=bt709',
            f'settb=1/{FPS}', f'setpts=N/{FPS}/TB',
        ]
        if round(fo, 4) > 0:
            fo_c = min(dur, fo)
            fo_d = max(1e-4, fo_c - 1.0 / FPS)
            fo_st = max(0.0, (n_frames - 1) / FPS - fo_d)
            vf_ops.append(f'fade=t=out:st={fo_st:.6f}:d={fo_d:.6f}:color=0x{matte_hex[1:]}')
        vf_ops += [
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
            'format=yuv420p', 'setsar=1',
        ]
        if show_cnt:
            # Frame-accurate << REW MM:SS:FF counter rendered as lightweight transparent PNG sequence (no JPEG re-encode).
            cnt_dir = os.path.join(tmp, 'cnt')
            os.makedirs(cnt_dir, exist_ok=True)
            cnt_w, cnt_h = 504, 82
            def _make_cnt(fi: int) -> None:
                u = min(1.0, fi / max(1, active_f - 1))
                rem_f_cnt = max(0, int(round(cnt_start * FPS * (1.0 - u))))
                sec_tot, ff_c = divmod(rem_f_cnt, FPS)
                mm, ss_c = divmod(sec_tot, 60)
                lbl = f'<< {prefix} {mm:02d}:{ss_c:02d}:{ff_c:02d}'
                cp = os.path.join(cnt_dir, f'c_{fi:04d}.png')
                subprocess.run([
                    'magick', '-size', f'{cnt_w}x{cnt_h}', 'xc:none', '-gravity', 'NorthWest',
                    '-fill', 'rgba(14,15,20,0.88)', '-stroke', 'rgba(240,245,250,0.42)', '-strokewidth', '2',
                    '-draw', f'roundrectangle 0,0 {cnt_w - 1},{cnt_h - 1} 12,12', '-stroke', 'none',
                    '-font', mfont, '-pointsize', '42', '-kerning', '2',
                    '-fill', 'rgba(248,250,253,0.98)', '-annotate', '+24+18', esc_magick(lbl),
                    f'PNG32:{cp}',
                ], env=env, check=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, n_frames)) as ex_c:
                list(ex_c.map(_make_cnt, range(n_frames)))
            fc_r = (
                f"[0:v]{','.join(vf_ops)}[rb];"
                f'[1:v]format=rgba,settb=1/{FPS},setpts=N/{FPS}/TB[rc];'
                '[rb][rc]overlay=64:284:eof_action=pass,'
                'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p[vo]'
            )
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-framerate', str(FPS), '-i', os.path.join(seq_dir, 'rf_%04d.png'),
                 '-framerate', str(FPS), '-i', os.path.join(cnt_dir, 'c_%04d.png'),
                 '-filter_complex', fc_r, '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
                capture_output=True, text=True,
            )
        else:
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-framerate', str(FPS), '-i', os.path.join(seq_dir, 'rf_%04d.png'),
                 '-vf', ','.join(vf_ops), *_inter_enc_args(n_frames), out_path],
                capture_output=True, text=True,
            )
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def render_knockout_text_shot(
    shot: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    head: int,
    tail: int,
    base_frames: int,
    grade_str: str,
    out_path: str,
    work_dir: str,
    fdir: str,
) -> None:
    """Render moving graded clip (or photo) masked inside ultra-bold display letters on dark matte via alphamerge."""
    sid = shot['id']
    n_frames = base_frames + head + tail
    dur = n_frames / FPS
    sk = str(shot.get('src') or '').strip()
    if not sk:
        die(f'knockout_text shot {sid} requires src')
    text = _norm_nl(shot.get('text', ''))
    if bool(shot.get('uppercase', True)):
        text = text.upper()
    if not text.strip():
        die(f'knockout_text shot {sid} requires non-empty text')
    bg_hex = str(shot.get('bg_hex') or shot.get('bg') or '#0D0C0F').strip()
    parse_hex_rgb(bg_hex, f'knockout_text {sid} bg_hex')
    font_p = pick_font(fdir, str(shot.get('font') or 'ArchivoBlack-Regular.ttf'))
    base_sz = int(shot.get('size', 280))
    kern = int(shot.get('kerning', -6))
    y_center = int(shot.get('y', 910))
    lh_mult = float(shot.get('line_spacing', 0.90))
    eyebrow = _norm_nl(shot.get('eyebrow', '')).upper()
    accent = str(shot.get('accent_ink') or '#FF5A36')
    fi = max(0.0, float(shot.get('fade_in', 0.0)))
    fo = max(0.0, float(shot.get('fade_out', 0.0)))
    env = font_env(fdir)

    tmp = tempfile.mkdtemp(prefix=f'ko_{sid}_', dir=os.path.join(work_dir, 'work'))
    try:
        # 1) Render grayscale knockout letter mask strictly inside safe zone (x<=915 when y>=780).
        max_w = 750 if y_center >= SAFE_RIGHT_TOP - 160 else 860
        max_h = 880
        sz = base_sz
        ptmp = os.path.join(tmp, 'ko_txt.png')
        while sz > 48:
            fd = _pango_esc(_pango_font_desc(font_p, sz))
            mk = (
                f"<span font_desc='{fd}' foreground='#FFFFFF' letter_spacing='{int(round(kern * 1024))}' "
                f"line_height='{lh_mult:.2f}'>{_pango_esc(text)}</span>"
            )
            tw, th = _render_pango_png(ptmp, mk, 'center', env)
            if tw <= max_w and th <= max_h:
                break
            sz = max(48, sz - 6)
        fd = _pango_esc(_pango_font_desc(font_p, sz))
        mk = (
            f"<span font_desc='{fd}' foreground='#FFFFFF' letter_spacing='{int(round(kern * 1024))}' "
            f"line_height='{lh_mult:.2f}'>{_pango_esc(text)}</span>"
        )
        tw, th = _render_pango_png(ptmp, mk, 'center', env)
        y_top = max(SAFE_TOP + 20, min(OUT_H - SAFE_BOTTOM - th - 20, y_center - th // 2))
        px_m = (OUT_W - tw) // 2
        mask_png = os.path.join(tmp, 'ko_mask.png')
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black',
                ptmp, '-gravity', 'NorthWest', '-geometry', f'+{px_m}+{y_top}', '-composite',
                '-colorspace', 'Gray', '-type', 'Grayscale', f'PNG8:{mask_png}',
            ],
            env=env, check=True,
        )
        eye_png = ''
        if eyebrow:
            efont = pick_font(fdir, 'SpaceMono-Bold.ttf')
            e_req = max(14, min(32, int(shot.get('eyebrow_size', 28))))
            e_sz, e_k = fit_text_and_kerning(efont, eyebrow, e_req, 5, max_w, 12, 1, env)
            elines, eh = _layout_lines_pen(efont, eyebrow, e_sz, e_k, max(SAFE_TOP + 12, y_top - eh_est) if (eh_est := e_sz + 24) else y_top - 40, env)
            eye_png = os.path.join(tmp, 'ko_eye.png')
            ops = []
            for ln, ex, ey, _, _ in elines:
                if ln.strip():
                    ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_k),
                            '-fill', accent, '-annotate', _fmt_pen(ex, ey), esc_magick(ln)]
            _compose_text_png(eye_png, ops, [], 0.0, '0x3', [], env)

        # 2) Render underlying graded 1080x1920 full-bleed clip or photo.
        clip_mp4 = os.path.join(tmp, 'clip.mp4')
        sh_copy = dict(shot, fit='cover', entry_fx='none')
        if sk in p_by_key:
            np_p = resolve_inside(norm_dir, p_by_key[sk]['norm'])
            sh_copy.setdefault('motion', 'zoom_in')
            sh_copy.setdefault('zoom', 0.05)
            render_photo_shot(sh_copy, np_p, n_frames, grade_str, clip_mp4, work_dir, fdir, head=head)
        elif sk in v_by_key:
            vi = v_by_key[sk]
            vp = resolve_inside(raw_dir, vi['name'])
            sh_copy.setdefault('ss', 0.0)
            sh_copy.setdefault('se', min(float(vi['dur']), float(sh_copy['ss']) + base_frames / FPS))
            render_video_shot(sh_copy, vp, vi, head, tail, base_frames, grade_str, clip_mp4)
        else:
            die(f'knockout_text shot {sid} references unknown source {sk!r}')

        # 3) Composite via alphamerge over bg_hex matte.
        inputs = ['-i', clip_mp4, '-i', mask_png]
        bg_ff = '0x' + bg_hex[1:]
        fc = [
            f'color=c={bg_ff}:s={OUT_W}x{OUT_H}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
            'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[bg]',
            f'[0:v]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB[src]',
            f'[1:v]format=gray,loop=loop={n_frames + 2}:size=1:start=0,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[mk]',
            '[src][mk]alphamerge[fg]',
            '[bg][fg]overlay=0:0:eof_action=pass[comp]',
        ]
        cur_v = 'comp'
        if eye_png:
            inputs += ['-i', eye_png]
            fc.append(
                f'[2:v]format=rgba,loop=loop={n_frames + 2}:size=1:start=0,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB[ey]'
            )
            fc.append(f'[{cur_v}][ey]overlay=0:0:eof_action=pass[comp2]')
            cur_v = 'comp2'
        tail_ops = shot_fx_filters(OUT_W, OUT_H, str(shot.get('entry_fx') or 'none'), bool(shot.get('gate_weave', False)), head=head)
        if round(fi, 4) > 0:
            fi_c = min(dur, fi)
            tail_ops.append(f'fade=t=in:st=0:d={fi_c:.4f}:color={bg_ff}')
        if round(fo, 4) > 0:
            fo_c = min(dur, fo)
            tail_ops.append(f'fade=t=out:st={max(0.0, dur - fo_c):.4f}:d={fo_c:.4f}:color={bg_ff}')
        tail_ops += [
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
            'format=yuv420p', 'setsar=1',
        ]
        fc.append(f"[{cur_v}]{','.join(tail_ops)}[vo]")
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
             '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _render_transition_masks(
    tr_type: str,
    n_frames: int,
    out_dir: str,
    cfg: dict[str, Any],
) -> tuple[list[str], list[str | None]]:
    """Render deterministic grayscale alpha masks (+ optional RGBA hairline overlays) for a boundary transition."""
    os.makedirs(out_dir, exist_ok=True)
    mask_cache: dict[int, str] = {}
    bord_cache: dict[int, str | None] = {}

    if tr_type == 'stagger_bento':
        # Aligned cleanly with live_bento grid (x=44..1036, y=290..1440, symmetric 18px even gutter, 2x inset borders).
        rad = max(0, int(cfg.get('radius', 18)))
        bpx = max(0, int(cfg.get('border_px', 2)))
        bcol = str(cfg.get('border_color') or '#F2EFE9')
        parse_hex_rgb(bcol, 'transition.border_color')
        g_sb = max(4, (int(cfg.get('gutter', 18)) // 2) * 2)
        bx0, by0 = 44, 290
        bw_tot, bh_tot = OUT_W - 2 * bx0, 1150
        lw_sb = int((bw_tot - g_sb) * 0.54) // 2 * 2
        th_sb = int((bh_tot - g_sb) * 0.52) // 2 * 2
        tiles = [
            (bx0, by0, bx0 + lw_sb - 1, by0 + bh_tot - 1),
            (bx0 + lw_sb + g_sb, by0, bx0 + bw_tot - 1, by0 + th_sb - 1),
            (bx0 + lw_sb + g_sb, by0 + th_sb + g_sb, bx0 + bw_tot - 1, by0 + bh_tot - 1),
        ]
        n_states = 4  # 1 tile, 2 tiles, 3 tiles, full bleed
        def _build_state(st: int) -> tuple[str, str | None]:
            mp = os.path.join(out_dir, f'm_{st}.png')
            if st >= 3:
                subprocess.run(['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:white', '-colorspace', 'Gray', '-depth', '8', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp], check=True)
                return mp, None
            m_ops = ['magick', '-size', f'{OUT_W * 2}x{OUT_H * 2}', 'xc:black', '-fill', 'white']
            b_ops = ['magick', '-size', f'{OUT_W * 2}x{OUT_H * 2}', 'xc:none', '-fill', 'none', '-stroke', bcol, '-strokewidth', str(bpx * 2)]
            ins = float(bpx)
            r_in = max(0.0, rad * 2.0 - ins)
            for x0, y0, x1, y1 in tiles[:st + 1]:
                m_ops += ['-draw', f'roundrectangle {x0 * 2},{y0 * 2} {x1 * 2 + 1},{y1 * 2 + 1} {rad * 2},{rad * 2}']
                b_ops += ['-draw', f'roundrectangle {x0 * 2 + ins:.1f},{y0 * 2 + ins:.1f} {x1 * 2 + 1 - ins:.1f},{y1 * 2 + 1 - ins:.1f} {r_in:.1f},{r_in:.1f}']
            subprocess.run([*m_ops, '-filter', 'Lanczos', '-resize', f'{OUT_W}x{OUT_H}!', '-colorspace', 'Gray', '-depth', '8', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp], check=True)
            bp: str | None = None
            if bpx > 0:
                bp = os.path.join(out_dir, f'b_{st}.png')
                subprocess.run([*b_ops, '-filter', 'Lanczos', '-resize', f'{OUT_W}x{OUT_H}!', f'PNG32:{bp}'], check=True)
            return mp, bp
        def _state_for(fi: int) -> int:
            return min(n_states - 1, int(fi * n_states / max(1, n_frames)))
    elif tr_type == 'tile_grid_2x4':
        # 2x4 diagonal progressive hairline tile-reveal (1px white 22% lines).
        cols, rows = 2, 4
        tw, th = OUT_W // cols, OUT_H // rows
        n_states = cols + rows - 1  # r+c in 0..4
        def _build_state(st: int) -> tuple[str, str | None]:
            mp = os.path.join(out_dir, f'm_{st}.png')
            if st >= n_states - 1:
                subprocess.run(['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:white', '-depth', '8', '-colorspace', 'Gray', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp], check=True)
                return mp, None
            m_ops = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black', '+antialias', '-fill', 'white']
            for r in range(rows):
                for c in range(cols):
                    if r + c <= st:
                        x0, y0 = c * tw, r * th
                        m_ops += ['-draw', f'rectangle {x0},{y0} {x0 + tw - 1},{y0 + th - 1}']
            subprocess.run([*m_ops, '-depth', '8', '-colorspace', 'Gray', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp], check=True)
            bp = os.path.join(out_dir, f'b_{st}.png')
            b_ops = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
                     '-stroke', 'rgba(255,255,255,0.22)', '-strokewidth', '1',
                     '-draw', f'line {tw},0 {tw},{OUT_H - 1}']
            for r in range(1, rows):
                b_ops += ['-draw', f'line 0,{r * th} {OUT_W - 1},{r * th}']
            subprocess.run([*b_ops, f'PNG32:{bp}'], check=True)
            return mp, bp
        def _state_for(fi: int) -> int:
            return min(n_states - 1, int(fi * n_states / max(1, n_frames)))
    elif tr_type in ('slice_blinds', 'slice_bands', 'slice_chevron'):
        # 8fps stepped geometric mask transitions (4f/step default) across full 1080x1920.
        step_f = max(1, int(cfg.get('step_frames', 4)))
        n_states = max(2, math.ceil(n_frames / step_f))
        def _build_state(st: int) -> tuple[str, str | None]:
            mp = os.path.join(out_dir, f'm_{st}.png')
            u = (st + 1) / (n_states + 1)
            edge_col = str(cfg.get('edge_color') or '').strip()
            if edge_col:
                parse_hex_rgb(edge_col, 'slice edge_color')
            m_ops = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black', '-fill', 'white']
            b_ops = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-fill', 'none', '-stroke', edge_col, '-strokewidth', '2'] if edge_col else []
            if tr_type == 'slice_blinds':
                n_cols = 6
                cw = OUT_W // n_cols
                sw = max(2, min(cw, int(round((cw * u) / 2.0)) * 2))
                m_ops.append('+antialias')
                if b_ops:
                    b_ops.append('+antialias')
                for ci in range(n_cols):
                    x0 = max(0, min(OUT_W - sw, int(round((ci * cw + (cw - sw) / 2.0) / 2.0)) * 2))
                    x1 = min(OUT_W - 1, x0 + sw - 1)
                    m_ops += ['-draw', f'rectangle {x0},0 {x1},{OUT_H - 1}']
                    if b_ops:
                        b_ops += ['-draw', f'line {x0},0 {x0},{OUT_H - 1}', '-draw', f'line {x1},0 {x1},{OUT_H - 1}']
            elif tr_type == 'slice_bands':
                n_rows = 8
                rh = OUT_H // n_rows
                bw = max(4, min(OUT_W, int(round((OUT_W * u) / 2.0)) * 2))
                m_ops.append('+antialias')
                if b_ops:
                    b_ops.append('+antialias')
                for ri in range(n_rows):
                    y0 = ri * rh
                    y1 = (OUT_H - 1) if ri == n_rows - 1 else (y0 + rh - 1)
                    if ri % 2 == 0:
                        m_ops += ['-draw', f'rectangle 0,{y0} {bw - 1},{y1}']
                        if b_ops:
                            b_ops += ['-draw', f'line {bw - 1},{y0} {bw - 1},{y1}']
                    else:
                        m_ops += ['-draw', f'rectangle {OUT_W - bw},{y0} {OUT_W - 1},{y1}']
                        if b_ops:
                            b_ops += ['-draw', f'line {OUT_W - bw},{y0} {OUT_W - bw},{y1}']
            else:  # slice_chevron
                cy = OUT_H // 2
                hh = int(round((OUT_H * 0.72) * u))
                tip = int(round(340 * (1.0 - 0.35 * u)))
                pts = [
                    (0, cy - hh - tip),
                    (OUT_W // 2, cy - hh + tip),
                    (OUT_W, cy - hh - tip),
                    (OUT_W, cy + hh - tip),
                    (OUT_W // 2, cy + hh + tip),
                    (0, cy + hh - tip),
                ]
                poly = ' '.join(f'{x},{y}' for x, y in pts)
                m_ops += ['-draw', f'polygon {poly}']
                if b_ops:
                    b_ops += ['-draw', f'polygon {poly}']
            subprocess.run([*m_ops, '-colorspace', 'Gray', '-depth', '8', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp], check=True)
            bp: str | None = None
            if b_ops:
                bp = os.path.join(out_dir, f'b_{st}.png')
                subprocess.run([*b_ops, f'PNG32:{bp}'], check=True)
            return mp, bp
        def _state_for(fi: int) -> int:
            return min(n_states - 1, fi // step_f)
    elif tr_type == 'paper_rip':
        # 4-frame jagged torn-paper white-edge wipe revealing incoming clip B.
        seed_r = int(cfg.get('seed', 202))
        edge_col = str(cfg.get('edge_color') or '#F7F3EC').strip()
        parse_hex_rgb(edge_col, 'paper_rip edge_color')
        direction = str(cfg.get('direction') or 'right').strip().lower()
        n_states = max(2, n_frames)
        rng = random.Random(seed_r)
        teeth = [rng.uniform(-26.0, 26.0) for _ in range(72)]
        teeth_edge = [rng.uniform(10.0, 22.0) for _ in range(72)]

        def _build_state(st: int) -> tuple[str, str | None]:
            mp = os.path.join(out_dir, f'm_{st}.png')
            bp = os.path.join(out_dir, f'b_{st}.png')
            u = (st + 1) / (n_states + 0.35)
            pts_l: list[tuple[float, float]] = []
            pts_r: list[tuple[float, float]] = []
            n_t = len(teeth)
            if direction == 'down':
                base_y = u * OUT_H
                for ti in range(n_t):
                    xx = (OUT_W * ti) / (n_t - 1)
                    yy = max(0.0, min(float(OUT_H), base_y + teeth[(ti + st * 5) % n_t]))
                    pts_l.append((xx, yy))
                    pts_r.append((xx, min(float(OUT_H), yy + teeth_edge[(ti + st * 3) % n_t])))
                m_poly = f'0,0 {OUT_W},0 ' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in reversed(pts_l))
            else:
                base_x = u * OUT_W
                for ti in range(n_t):
                    yy = (OUT_H * ti) / (n_t - 1)
                    xx = max(0.0, min(float(OUT_W), base_x + teeth[(ti + st * 5) % n_t]))
                    pts_l.append((xx, yy))
                    pts_r.append((min(float(OUT_W), xx + teeth_edge[(ti + st * 3) % n_t]), yy))
                m_poly = '0,0 ' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts_l) + f' 0,{OUT_H}'
            strip_poly = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts_l) + ' ' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in reversed(pts_r))
            strip_sh = ' '.join(f'{x + 5:.1f},{y + 3:.1f}' for x, y in pts_l) + ' ' + ' '.join(f'{x + 5:.1f},{y + 3:.1f}' for x, y in reversed(pts_r))
            subprocess.run([
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:black', '-fill', 'white',
                '-draw', f'polygon {m_poly}', '-depth', '8', '-colorspace', 'Gray', '-define', 'png:color-type=0', '-define', 'png:bit-depth=8', mp,
            ], check=True)
            subprocess.run([
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '-fill', 'rgba(0,0,0,0.42)', '-draw', f'polygon {strip_sh}',
                '-fill', edge_col, '-draw', f'polygon {strip_poly}',
                f'PNG32:{bp}',
            ], check=True)
            return mp, bp

        def _state_for(fi: int) -> int:
            return min(n_states - 1, fi)
    else:
        die(f"Unknown transition type {tr_type!r}. Options: {', '.join(TRANSITION_TYPES)}")
        return [], []

    masks: list[str] = []
    bords: list[str | None] = []
    for fi in range(n_frames):
        st = _state_for(fi)
        if st not in mask_cache:
            mp, bp = _build_state(st)
            mask_cache[st] = mp
            bord_cache[st] = bp
        masks.append(mask_cache[st])
        bords.append(bord_cache[st])
    return masks, bords


def render_mask_transition(
    clip_a: str,
    clip_b: str,
    n_frames: int,
    tr_type: str,
    tr_cfg: dict[str, Any],
    out_path: str,
    work_dir: str,
    bg_frame_png: str = '',
    window_rect: tuple[int, int, int, int, str] | None = None,
) -> None:
    """Composite mask-revealed or motion/blend transition over last n_frames of clip_a and first n_frames of clip_b."""
    if tr_type in ('push_up', 'push_left', 'gate_slip', 'double_exp'):
        a_total = count_frames(clip_a)
        a_start = max(0, a_total - n_frames)
        fc = [
            f'[0:v]trim=start_frame={a_start}:end_frame={a_start + n_frames},'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,format=yuv420p[va]',
            f'[1:v]trim=start_frame=0:end_frame={n_frames},'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,format=yuv420p[vb]',
        ]
        if tr_type == 'double_exp':
            # Warm screen-blend double-exposure dissolve where outgoing clip lingers over incoming clip.
            d_s = max(1.0 / FPS, n_frames / FPS)
            d_out = max(1.0 / FPS, d_s * 0.92)
            st_out = max(0.0, d_s - d_out)
            d_in = max(1.0 / FPS, d_s * 0.85)
            fc += [
                '[va]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=gbrp,'
                f'fade=t=out:st={st_out:.4f}:d={d_out:.4f}[vag]',
                '[vb]scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=gbrp,'
                f'fade=t=in:st=0:d={d_in:.4f}[vbg]',
                '[vag][vbg]blend=all_mode=screen:all_opacity=1.0,'
                'colorbalance=rm=0.03:gm=0.01:bm=-0.03,'
                'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,'
                'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
                'format=yuv420p,setsar=1[vo]',
            ]
        else:
            # Smooth cubic-eased push/gate-slip using floor(t*30+0.5) (never VAR_N).
            denom = max(1, n_frames)
            u = f'clip((floor(t*{FPS}+0.5)+0.5)/{denom},0,1)'
            e = f'(1-pow(1-{u},3))' if tr_type == 'push_up' else f'({u}*{u}*(3-2*{u}))'
            fc.append(
                f'color=c=black:s={OUT_W}x{OUT_H}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
                f'format=yuv420p,settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[tbg]'
            )
            if tr_type == 'push_left':
                if window_rect is not None:
                    wx, wy, ww, wh, wbg = window_rect
                    wbg_ff = '0x' + wbg.lstrip('#')
                    fc[-1] = (
                        f'color=c={wbg_ff}:s={OUT_W}x{OUT_H}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
                        'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
                        f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[tbg]'
                    )
                    fc.append(
                        f'color=c={wbg_ff}:s={ww}x{wh}:r={FPS}:d={(n_frames + 2) / FPS:.4f},'
                        'format=rgb24,scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
                        f'settb=1/{FPS},setpts=N/{FPS}/TB,trim=end_frame={n_frames}[wbg]'
                    )
                    fc.append(f'[va]crop={ww}:{wh}:{wx}:{wy}[vac]')
                    fc.append(f'[vb]crop={ww}:{wh}:{wx}:{wy}[vbc]')
                    fc.append(f"[wbg][vac]overlay=x='-round({ww}*{e})':y=0:eof_action=pass[wt1]")
                    fc.append(f"[wt1][vbc]overlay=x='round({ww}*(1-{e}))':y=0:eof_action=pass[wt2]")
                    fc.append(f'[tbg][wt2]overlay=x={wx}:y={wy}:eof_action=pass[t2]')
                else:
                    fc.append(f"[tbg][va]overlay=x='-round({OUT_W}*{e})':y=0:eof_action=pass[t1]")
                    fc.append(f"[t1][vb]overlay=x='round({OUT_W}*(1-{e}))':y=0:eof_action=pass[t2]")
            elif tr_type == 'push_up':
                fc.append(f"[tbg][va]overlay=x=0:y='-round({OUT_H}*{e})':eof_action=pass[t1]")
                fc.append(f"[t1][vb]overlay=x=0:y='round({OUT_H}*(1-{e}))':eof_action=pass[t2]")
            else:  # gate_slip: vertical 35mm slip w/ slight vertical blur & 28px black frameline bar
                bar_h = 28
                fc.append('[va]gblur=sigma=0.4:sigmaV=14[vab]')
                fc.append('[vb]gblur=sigma=0.4:sigmaV=14[vbb]')
                fc.append(f"[tbg][vab]overlay=x=0:y='-round({OUT_H + bar_h}*{e})':eof_action=pass[t1]")
                fc.append(f"[t1][vbb]overlay=x=0:y='round({OUT_H + bar_h}*(1-{e}))':eof_action=pass[t2]")
            fc.append('[t2]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,format=yuv420p,setsar=1[vo]')
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', '-i', clip_a, '-i', clip_b,
             '-filter_complex', ';'.join(fc), '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f'{tr_type} transition failed: {r.stderr.strip()}')
        return
    tmp = tempfile.mkdtemp(prefix=f'tr_{tr_type}_', dir=os.path.join(work_dir, 'work'))
    try:
        a_total = count_frames(clip_a)
        a_start = max(0, a_total - n_frames)
        masks, bords = _render_transition_masks(tr_type, n_frames, os.path.join(tmp, 'm'), tr_cfg)
        mseq = os.path.join(tmp, 'mseq')
        os.makedirs(mseq, exist_ok=True)
        for fi, mp in enumerate(masks):
            os.symlink(mp, os.path.join(mseq, f'm_{fi:04d}.png'))
        has_bord = any(b is not None for b in bords)
        bseq = os.path.join(tmp, 'bseq')
        if has_bord:
            os.makedirs(bseq, exist_ok=True)
            empty_b = os.path.join(tmp, 'b_empty.png')
            subprocess.run(['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', f'PNG32:{empty_b}'], check=True)
            for fi, bp in enumerate(bords):
                os.symlink(bp if bp is not None else empty_b, os.path.join(bseq, f'b_{fi:04d}.png'))

        inputs = [
            '-i', clip_a,
            '-i', clip_b,
            '-framerate', str(FPS), '-i', os.path.join(mseq, 'm_%04d.png'),
        ]
        n_in = 3
        fc = [
            f'[0:v]trim=start_frame={a_start}:end_frame={a_start + n_frames},'
            f'settb=1/{FPS},setpts=N/{FPS}/TB,format=yuv420p[va]',
            f'[1:v]trim=start_frame=0:end_frame={n_frames},'
            f'scale=in_range=tv:out_range=pc:in_color_matrix=bt709,format=rgb24,'
            f'settb=1/{FPS},setpts=N/{FPS}/TB[vb]',
            f'[2:v]format=gray,settb=1/{FPS},setpts=N/{FPS}/TB[vm]',
        ]
        cur_a = 'va'
        if bg_frame_png:
            f_idx = n_in
            inputs += ['-i', bg_frame_png]
            n_in += 1
            fc.append(
                f'[{f_idx}:v]format=rgba,loop=loop={n_frames + 2}:size=1:start=0,'
                f'settb=1/{FPS},setpts=N/{FPS}/TB[vf]'
            )
            fc.append(f'[{cur_a}][vf]overlay=0:0:eof_action=pass[vaf]')
            cur_a = 'vaf'
        fc.append('[vb][vm]alphamerge[vba]')
        fc.append(f'[{cur_a}][vba]overlay=0:0:eof_action=pass[vmix]')
        cur_v = 'vmix'
        if has_bord:
            b_idx = n_in
            inputs += ['-framerate', str(FPS), '-i', os.path.join(bseq, 'b_%04d.png')]
            n_in += 1
            fc.append(f'[{b_idx}:v]format=rgba,settb=1/{FPS},setpts=N/{FPS}/TB[vbd]')
            fc.append(f'[{cur_v}][vbd]overlay=0:0:eof_action=pass[vmix2]')
            cur_v = 'vmix2'
        fc.append(
            f'[{cur_v}]setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709,'
            'format=yuv420p,setsar=1[vo]'
        )
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-reinit_filter', '0', *inputs, '-filter_complex', ';'.join(fc),
             '-map', '[vo]', *_inter_enc_args(n_frames), out_path],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _spans_to_enable_expr(total_frames: int, excluded: list[tuple[int, int]]) -> str:
    """Return '+'-joined between(n,a,b) covering [0, total_frames-1] minus excluded [a, b) spans."""
    if total_frames <= 0:
        return ''
    merged: list[tuple[int, int]] = []
    for a, b in sorted(excluded):
        a = max(0, int(a))
        b = min(total_frames, int(b))
        if b <= a:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    keep: list[tuple[int, int]] = []
    cur = 0
    for a, b in merged:
        if a > cur:
            keep.append((cur, a - 1))
        cur = max(cur, b)
    if cur < total_frames:
        keep.append((cur, total_frames - 1))
    return '+'.join(f'between(n,{a},{b})' for a, b in keep)


def render_video_shot(
    shot: dict[str, Any],
    src_path: str,
    vinfo: dict[str, Any],
    head: int,
    tail: int,
    base_frames: int,
    grade_str: str,
    out_path: str,
    matte_color: str = '',
    smooth_retimes: bool = True,
) -> float:
    n_frames = base_frames + head + tail
    out_dur = n_frames / FPS
    base_dur = base_frames / FPS
    ss = float(shot['ss'])
    se = float(shot['se'])
    if se <= ss:
        die(f"Shot {shot.get('id', '?')} has invalid bounds ss={ss}..se={se}; require se > ss")
    speed = (se - ss) / base_dur
    ss_adj = max(0.0, ss - (head / FPS) * speed)
    se_adj = min(float(vinfo['dur']), se + (tail / FPS) * speed)
    actual_src_dur = max(0.05, se_adj - ss_adj)
    pts_factor = out_dur / actual_src_dur

    pre_seek = max(0.0, ss_adj - 0.5)
    rel_ss = ss_adj - pre_seek
    fit = str(shot.get('fit', 'cover'))
    if fit not in VIDEO_FITS:
        die(f"Unknown video fit mode {fit!r}. Options: {', '.join(VIDEO_FITS)}")
    fx, fy = shot.get('focus', [0.5, 0.5])
    fx, fy = max(0.0, min(1.0, float(fx))), max(0.0, min(1.0, float(fy)))
    crop_expr = shot.get('crop', '')
    hflip = bool(shot.get('hflip', False))
    entry_fx = str(shot.get('entry_fx') or 'none')
    gate_weave = bool(shot.get('gate_weave', False))
    interp = bool(shot.get('interp', False))
    hdr = bool(vinfo.get('hdr', False))
    low_res = min(int(vinfo.get('w', 1080)), int(vinfo.get('h', 1920))) < 1000

    pre = [f'trim=start={rel_ss:.4f}:duration={actual_src_dur:.4f}', 'setpts=PTS-STARTPTS']
    if hflip:
        pre.append('hflip')
    if crop_expr:
        pre.append(crop_expr)
    if hdr:
        pre.append(hdr_tonemap_filter())

    matte_bg_ff = ''
    frame_box: tuple[int, int, str] | None = None
    fx_w: int | None = OUT_W
    fx_h: int | None = OUT_H
    if fit == 'blur_pad':
        pre_s = ','.join(pre)
        fc = (
            f'[0:v]{pre_s},format=yuv420p,split=2[b0][f0];'
            f'[b0]scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase:in_range=auto:out_range=tv,'
            f'crop={OUT_W}:{OUT_H},boxblur=28:4,eq=brightness=-0.08:saturation=0.9[bg];'
            f'[f0]scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=decrease:force_divisible_by=2:'
            f'flags=lanczos:in_range=auto:out_range=tv[fg];'
            f'[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p'
        )
    elif fit in FRAME_WINDOWS:
        fw, fh, fx_left, frame_y_top, bg_hex = FRAME_WINDOWS[fit]
        if fit == 'frame_16x9' and (shot.get('frame_height') or shot.get('frame_aspect')):
            fh, frame_y_top = _resolve_neon_scope_box(shot)
        raw_mc = matte_color or str(shot.get('matte_color') or '').strip()
        if fit in ('frame_4x3', 'frame_16x9') and raw_mc:
            parse_hex_rgb(raw_mc, f'{fit} matte_color')
            bg_hex = raw_mc
        frame_box = (fx_left, frame_y_top, '0x' + bg_hex[1:])
        fx_w, fx_h = fw, fh
        # Cover-crop into 4:3, 16:9, or zine window using focus; grade & FX run BEFORE pad.
        fc = (
            '[0:v]' + ','.join(pre) + ','
            f'scale={fw}:{fh}:force_original_aspect_ratio=increase:'
            f'flags=lanczos:in_range=auto:out_range=tv,'
            f"crop={fw}:{fh}:x='(iw-{fw})*{fx:.3f}':y='(ih-{fh})*{fy:.3f}',"
            'setsar=1,format=yuv420p'
        )
    elif fit in ('matte_dark', 'matte_cream'):
        matte_hex = resolve_matte_color(fit, matte_color or shot.get('matte_color'))
        matte_bg_ff = '0x' + matte_hex[1:]
        fx_w, fx_h = None, None
        iw = int(OUT_W * 0.90) // 2 * 2
        ih = int(OUT_H * 0.78) // 2 * 2
        # Pad AFTER grading (below) so the matte stays clean and untinted.
        fc = (
            '[0:v]' + ','.join(pre) + ','
            f'scale={iw}:{ih}:force_original_aspect_ratio=decrease:force_divisible_by=2:'
            f'flags=lanczos:in_range=auto:out_range=tv,setsar=1,format=yuv420p'
        )
    else:  # cover (validated against VIDEO_FITS above)
        fc = (
            '[0:v]' + ','.join(pre) + ','
            f'scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase:'
            f'flags=lanczos:in_range=auto:out_range=tv,'
            f"crop={OUT_W}:{OUT_H}:x='(iw-{OUT_W})*{fx:.3f}':y='(ih-{OUT_H})*{fy:.3f}',"
            'setsar=1,format=yuv420p'
        )

    post = []
    if abs(pts_factor - 1.0) > 0.005:
        post.append(f'setpts={pts_factor:.6f}*PTS')
    if interp and pts_factor > 1.15:
        post.append(f'minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1')
    elif smooth_retimes and abs(pts_factor - 1.0) > 0.005 and abs(pts_factor - 1.0) <= 0.15:
        post.append(f'minterpolate=fps={FPS}:mi_mode=blend')
    else:
        if 1.005 < pts_factor <= 1.15 or pts_factor > 1.15:
            print(
                f"  WARN: shot {shot.get('id', '?')} pts_factor={pts_factor:.4f} falls back to fps={FPS} "
                f"frame cloning (enable smooth_retimes or interp, or match se-ss={actual_src_dur:.3f}s to {out_dur:.3f}s)"
            )
        post.append(f'fps={FPS}')
    post += [
        'tpad=stop_mode=clone:stop_duration=0.35',
        f'fps={FPS}',
        f'settb=1/{FPS}',
        f'setpts=N/{FPS}/TB',
        f'trim=end_frame={n_frames}',
    ]
    if low_res and 'hqdn3d' not in grade_str:
        post.append('hqdn3d=1.2:1.0:2.0:1.8')
    post.append(grade_str)
    if low_res and 'unsharp' not in grade_str:
        post.append('unsharp=5:5:0.45:5:5:0.0')
    is_sp = bool(shot.get('step_print', False))
    if is_sp:
        post += _step_print_ops(n_frames)
    raw_trail = shot.get('trail', False)
    if raw_trail:
        dec = (0.28 if is_sp else 0.50) if isinstance(raw_trail, bool) else max(0.10, min(0.85, float(raw_trail)))
        post.append(f'lagfun=decay={dec:.3f}')
    post += shot_fx_filters(fx_w, fx_h, entry_fx, gate_weave, head=head)
    post += [
        'scale=in_range=auto:out_range=tv',
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
        'format=yuv420p',
    ]
    if frame_box is not None:
        post += _pad_frame_ops(frame_box[1], frame_box[2], fx_left=frame_box[0])
    elif matte_bg_ff:
        post += [
            f'pad={OUT_W}:{OUT_H}:(ow-iw)/2:(oh-ih)/2:{matte_bg_ff}',
            'setsar=1',
            'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
            'format=yuv420p',
        ]

    full_fc = fc + ',' + ','.join(post) + '[vo]'
    r = subprocess.run(
        [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-ss', f'{pre_seek:.4f}', '-i', src_path,
            '-filter_complex', full_fc, '-map', '[vo]', *_inter_enc_args(n_frames),
            out_path,
        ],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return 1.0 / pts_factor
