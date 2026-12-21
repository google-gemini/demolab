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
import hashlib
import math
import os
import random
import re
import shutil
import subprocess

from .config import (
    APERTURE_TO_FIT,
    CHAPTER_LAYOUTS,
    FLASH_COLORS,
    FPS,
    FRAME_TYPES,
    FRAME_WINDOWS,
    OUT_H,
    OUT_W,
    SAFE_BOTTOM,
    SAFE_LEFT,
    SAFE_RIGHT,
    SAFE_RIGHT_TOP,
    SAFE_TOP,
    TITLE_LAYOUTS,
)
from .core import (
    _norm_nl,
    _normalize_aperture,
    _pango_esc,
    _pango_font_desc,
    _render_pango_png,
    _resolve_neon_scope_box,
    _system_fallback_font,
    _wcag_contrast_ratio,
    _wrap_text_to_width,
    die,
    esc_magick,
    f_of,
    find_font_source,
    font_env,
    hex_to_rgba,
    measure_text,
    parse_hex_rgb,
    pick_font,
)


def measure_pen_bbox(
    font: str,
    text: str,
    size: int,
    kerning: int = 0,
    env: dict[str, str] | None = None,
) -> tuple[int, int, int, int] | None:
    """Measure single-line ink bbox (dx0, dy0, w, h) relative to -gravity None pen origin."""
    if not text or not text.strip():
        return (0, 0, 0, 0)
    ox = max(240, int(max(size, 16) * 1.4))
    cw = max(1400, int(len(text) * max(size, 16) * 1.25) + ox * 2)
    ch = max(400, int(max(size, 16) * 3.0))
    oy = int(ch * 0.68)
    r = subprocess.run(
        [
            'magick', '-size', f'{cw}x{ch}', 'xc:none', '-gravity', 'None',
            '-font', font, '-pointsize', str(size), '-kerning', str(kerning),
            '-fill', 'white', '-annotate', f'+{ox}+{oy}', esc_magick(text),
            '-trim', '-format', '%w %h %X %Y', 'info:',
        ],
        env=env if env is not None else font_env(),
        capture_output=True, text=True,
    )
    if r.returncode == 0:
        parts = r.stdout.strip().split()
        if len(parts) == 4 and parts[0].isdigit() and parts[1].isdigit():
            try:
                w, h = int(parts[0]), int(parts[1])
                x = int(parts[2].lstrip('+'))
                y = int(parts[3].lstrip('+'))
                return (x - ox, y - oy, w, h)
            except ValueError:
                return None
    return None


def _measure_trimmed_ink_w(
    font: str,
    text: str,
    size: int,
    kerning: int = 0,
    env: dict[str, str] | None = None,
) -> int | None:
    """Measure exact trimmed ink width (-trim +repage -format '%w') for a single line."""
    if not text or not text.strip():
        return 0
    ox = max(260, int(max(size, 16) * 1.5))
    cw = max(1600, int(len(text) * max(size, 16) * 1.35) + ox * 2)
    ch = max(420, int(max(size, 16) * 3.0))
    oy = int(ch * 0.68)
    r = subprocess.run(
        [
            'magick', '-size', f'{cw}x{ch}', 'xc:none', '-gravity', 'None',
            '-font', font, '-pointsize', str(size), '-kerning', str(kerning),
            '-fill', 'white', '-annotate', f'+{ox}+{oy}', esc_magick(text),
            '-trim', '+repage', '-format', '%w', 'info:',
        ],
        env=env if env is not None else font_env(),
        capture_output=True, text=True,
    )
    if r.returncode == 0 and r.stdout.strip().isdigit():
        return int(r.stdout.strip())
    return None


def fit_title_size(
    font: str,
    text: str,
    base_size: int,
    kerning: int,
    max_w: int = 740,
    min_size: int = 36,
    step: int = 6,
    env: dict[str, str] | None = None,
) -> int:
    """Shrink pointsize smoothly so long text stays inside safe-zone margins."""
    if not text or not text.strip():
        return base_size
    run_env = env if env is not None else font_env()
    sz = base_size
    floor = min(base_size, min_size)
    while sz > floor:
        wh = measure_text(font, text, sz, kerning, env=run_env)
        if wh is None or wh[0] <= max_w:
            return sz
        sz = max(floor, sz - step)
    return sz


def fit_text_and_kerning(
    font: str,
    text: str,
    base_size: int,
    base_kerning: int,
    max_w: int,
    min_size: int = 14,
    step: int = 2,
    env: dict[str, str] | None = None,
) -> tuple[int, int]:
    """Shrink pointsize (then positive kerning if still wide) to fit within max_w."""
    if not text or not text.strip():
        return base_size, base_kerning
    run_env = env if env is not None else font_env()
    sz = fit_title_size(
        font, text, base_size, base_kerning,
        max_w=max_w, min_size=min_size, step=step, env=run_env,
    )
    kern = base_kerning
    while kern > 0:
        wh = measure_text(font, text, sz, kern, env=run_env)
        if wh is None or wh[0] <= max_w:
            break
        kern -= 1
    return sz, kern


def _scrim_ops(
    y_top: float,
    y_bot: float,
    alpha: float,
    rx: int = 440,
    cx: float | None = None,
    color: str = '8,12,18',
    sigma: float = 34.0,
) -> list[str]:
    """Build fast 1/4-res wide-feathered dithered elliptical scrim ops (avoids bruise ovals & banding)."""
    if alpha <= 0:
        return []
    scrim_cx = (OUT_W / 2.0) if cx is None else float(cx)
    scrim_cy = (y_top + y_bot) / 2.0
    scrim_ry = max(160, int((y_bot - y_top) * 0.85))
    return [
        '(', '-size', f'{OUT_W // 4}x{OUT_H // 4}', 'xc:none',
        '-fill', f'rgba({color},{alpha:.3f})',
        '-draw', f'ellipse {scrim_cx / 4:.1f},{scrim_cy / 4:.1f} {rx / 4:.1f},{scrim_ry / 4:.1f} 0,360',
        '-blur', f'0x{sigma:.2f}', '-resize', f'{OUT_W}x{OUT_H}!',
        '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel', ')', '-composite',
    ]


def _compose_text_png(
    out: str,
    fg_ops: list[str],
    shadow_ops: list[str],
    shadow_alpha: float,
    shadow_blur: str,
    scrim_ops: list[str],
    env: dict[str, str] | None,
    bg_ops: list[str] | None = None,
) -> None:
    cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *scrim_ops]
    if bg_ops:
        cmd += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *bg_ops, ')', '-composite']
    if shadow_alpha > 0 and shadow_ops:
        cmd += [
            '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *shadow_ops,
            '-blur', shadow_blur, ')', '-composite',
        ]
    cmd += [*fg_ops, f'PNG32:{out}']
    subprocess.run(cmd, env=env, check=True)


def _resolve_title_cfg(
    cfg: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
    is_end: bool = False,
) -> dict[str, Any]:
    default_layout = 'editorial' if is_end else str(vibe.get('title_layout', 'editorial'))
    layout = str(cfg.get('layout') or default_layout).strip()
    if layout not in TITLE_LAYOUTS:
        die(f"Unknown title layout {layout!r}. Options: {', '.join(TITLE_LAYOUTS)}")

    tfont = pick_font(fdir, str(cfg.get('font') or vibe['title_font']))
    mfont = pick_font(fdir, str(vibe['meta_font']))
    efont = pick_font(fdir, str(cfg.get('eyebrow_font') or vibe.get('eyebrow_font') or vibe['meta_font']))
    sfont = pick_font(fdir, str(cfg.get('subtitle_font') or vibe.get('subtitle_font') or vibe['meta_font']))
    ink = str(cfg.get('ink') or cfg.get('color') or vibe['ink'])
    eyebrow_ink = str(cfg.get('eyebrow_ink') or (ink if layout == 'editorial' else vibe.get('eyebrow_ink') or ink))
    accent_ink = str(cfg.get('accent_ink') or vibe.get('accent_ink') or '')

    text = _norm_nl(cfg.get('text', ''))
    if cfg.get('uppercase') is not None:
        use_upper = bool(cfg['uppercase'])
    elif cfg.get('upper') is not None:
        use_upper = bool(cfg['upper'])
    elif is_end:
        use_upper = bool(vibe.get('end_upper', vibe.get('title_upper', False)))
    else:
        use_upper = bool(vibe.get('title_upper', False))
    if use_upper:
        text = text.upper()

    eyebrow = _norm_nl(cfg.get('eyebrow', ''))
    subtitle = _norm_nl(cfg.get('subtitle', ''))
    end_mult = 1.0 if layout == 'neon_glow' else 0.68
    base_sz = int(cfg.get('size') or (int(round(vibe['title_size'] * end_mult)) if is_end else vibe['title_size']))
    if cfg.get('kerning') is not None:
        kern = int(cfg['kerning'])
    elif is_end:
        kern = int(vibe.get('end_kerning', vibe.get('title_kerning', 0)))
    else:
        kern = int(vibe.get('title_kerning', 0))

    if cfg.get('y') is not None:
        y_center = int(cfg['y'])
    elif is_end:
        y_center = 650
    else:
        y_center = int(vibe.get('title_y', 740))

    if cfg.get('scrim') is not None:
        scrim_alpha = float(cfg['scrim'])
    elif layout == 'editorial' and not vibe.get('_scrim_override') and float(vibe.get('scrim', 0.0)) == 0.0:
        scrim_alpha = 0.24 if is_end else 0.28
    else:
        scrim_alpha = float(vibe.get('end_scrim' if is_end else 'title_scrim', vibe.get('scrim', 0.0)))

    if cfg.get('shadow') is not None:
        shadow_alpha = float(cfg['shadow'])
    elif layout == 'editorial' and not vibe.get('_shadow_override'):
        shadow_alpha = 0.52
    else:
        shadow_alpha = float(vibe.get('title_shadow', 0.25))

    return {
        'layout': layout, 'tfont': tfont, 'mfont': mfont, 'efont': efont, 'sfont': sfont,
        'ink': ink, 'eyebrow_ink': eyebrow_ink, 'accent_ink': accent_ink,
        'text': text, 'use_upper': use_upper,
        'eyebrow': eyebrow, 'subtitle': subtitle, 'base_sz': base_sz, 'kern': kern,
        'y_center': y_center, 'y_explicit': cfg.get('y') is not None,
        'scrim_alpha': max(0.0, min(1.0, scrim_alpha)),
        'shadow_alpha': max(0.0, min(1.0, shadow_alpha)),
    }


def _fit_centered_title(
    font: str,
    text: str,
    base_sz: int,
    kern: int,
    y_center: int,
    env: dict[str, str] | None,
    min_size: int = 36,
    step: int = 6,
) -> tuple[int, int, int, int]:
    """Fit centered title respecting SAFE_RIGHT_TOP; returns (sz, tw, th, max_w)."""
    n_lines = max(1, text.count('\n') + 1)
    est_bot = y_center + int(base_sz * 0.65 * n_lines) + 20
    max_w = 740 if est_bot >= SAFE_RIGHT_TOP else 860
    sz = fit_title_size(font, text, base_sz, kern, max_w=max_w, min_size=min_size, step=step, env=env)
    if not text:
        return sz, 0, 0, max_w
    wh = measure_text(font, text, sz, kern, trim=True, env=env)
    tw, th = wh if wh else (0, int(sz * n_lines))
    y_title = y_center - th // 2
    if max_w > 740 and (y_title + th + 12) >= SAFE_RIGHT_TOP:
        max_w = 740
        sz = fit_title_size(font, text, base_sz, kern, max_w=max_w, min_size=min_size, step=step, env=env)
        wh = measure_text(font, text, sz, kern, trim=True, env=env)
        tw, th = wh if wh else (0, int(sz * n_lines))
    return sz, tw, th, max_w


def _warn_title_y(text: str, y_top: int, y_bot: int) -> None:
    if y_top < SAFE_TOP:
        print(f'  WARN: title {text!r} top y={y_top} enters top UI safe zone ({SAFE_TOP}px)')
    if y_bot > OUT_H - SAFE_BOTTOM:
        print(f'  WARN: title {text!r} bottom y={y_bot} enters bottom UI safe zone (y>={OUT_H - SAFE_BOTTOM})')


def _fmt_pen(x: int, y: int) -> str:
    return f'{x:+d}{y:+d}'


def _layout_lines_pen(
    font: str,
    text: str,
    sz: int,
    kern: int,
    y_top: int,
    env: dict[str, str] | None,
    cx: int = OUT_W // 2,
    line_gap: int | None = None,
) -> tuple[list[tuple[str, int, int, int, int]], int]:
    """Compute exact (line, pen_x, pen_y, w, h) for each line and total ink height."""
    lines = text.split('\n') if text else []
    if not lines:
        return [], 0
    gap = max(8, int(round(sz * 0.18))) if line_gap is None else line_gap
    out: list[tuple[str, int, int, int, int]] = []
    cur_y = y_top
    for i, ln in enumerate(lines):
        if not ln.strip():
            out.append((ln, cx, cur_y, 0, 0))
            cur_y += max(12, sz // 2)
            continue
        bb = measure_pen_bbox(font, ln, sz, kern, env=env)
        if bb is None:
            wh = measure_text(font, ln, sz, kern, trim=True, env=env) or (0, sz)
            dx0, dy0, w, h = 0, -wh[1], wh[0], wh[1]
        else:
            dx0, dy0, w, h = bb
        pen_x = int(round(cx - w / 2.0 - dx0))
        pen_y = int(round(cur_y - dy0))
        out.append((ln, pen_x, pen_y, w, h))
        cur_y += h + (gap if i < len(lines) - 1 else 0)
    return out, max(0, cur_y - y_top)


def _clamp_box_safe(x: int, y: int, w: int, h: int) -> tuple[int, int]:
    """Clamp top-left (x, y) of a (w, h) overlay strictly inside 9:16 vertical social video safe zones."""
    cy = max(SAFE_TOP + 2, min(OUT_H - SAFE_BOTTOM - h - 2, int(round(y))))
    right_lim = (OUT_W - SAFE_RIGHT - 6) if (cy + h) >= SAFE_RIGHT_TOP else (OUT_W - SAFE_LEFT - 2)
    cx = max(SAFE_LEFT + 2, min(max(SAFE_LEFT + 2, right_lim - w), int(round(x))))
    return cx, cy


def _draw_starburst_png(
    out_png: str,
    text: str,
    font: str,
    bg_hex: str = '#FF2E43',
    ink_hex: str = '#FFFFFF',
    angle: float = -8.0,
    scale: float = 1.0,
    max_w: int = 440,
    env: dict[str, str] | None = None,
) -> tuple[int, int]:
    """Render a jagged comic-book starburst polygon badge with Bangers text & hard black shadow."""
    parse_hex_rgb(bg_hex, 'starburst bg')
    parse_hex_rgb(ink_hex, 'starburst ink')
    lbl = _norm_nl(text).strip().upper() or 'POW!'
    sc = max(0.55, min(1.65, float(scale)))
    # Fit text size inside the inner safe ellipse of the starburst.
    base_sz = int(round(68 * sc))
    inner_max_w = max(140, int(round(max_w * 0.56)))
    sz, kern = fit_text_and_kerning(font, lbl, base_sz, 2, inner_max_w, min_size=24, step=2, env=env)
    lines, th = _layout_lines_pen(font, lbl, sz, kern, 0, env, cx=0, line_gap=max(4, int(round(sz * 0.08))))
    tw = max((ln[3] for ln in lines), default=sz * 2)
    rx_in = max(tw * 0.62 + 30, 88)
    ry_in = max(th * 0.72 + 28, 66)
    n_pts = 16
    rng = random.Random(int(hashlib.sha256(lbl.encode()).hexdigest()[:8], 16))
    pts: list[tuple[float, float]] = []
    for i in range(n_pts * 2):
        theta = (2.0 * math.pi * i) / (n_pts * 2) - math.pi / 2.0
        if i % 2 == 0:
            mult = rng.uniform(1.32, 1.56)
        else:
            mult = rng.uniform(0.86, 1.00)
        pts.append((rx_in * mult * math.cos(theta), ry_in * mult * math.sin(theta)))
    pad = 28
    min_x = min(p[0] for p in pts)
    max_x = max(p[0] for p in pts)
    min_y = min(p[1] for p in pts)
    max_y = max(p[1] for p in pts)
    cw = int(math.ceil(max_x - min_x)) + pad * 2 + 12
    ch = int(math.ceil(max_y - min_y)) + pad * 2 + 12
    ox = -min_x + pad
    oy = -min_y + pad
    poly_sh = ' '.join(f'{ox + px + 9:.1f},{oy + py + 10:.1f}' for px, py in pts)
    poly_fg = ' '.join(f'{ox + px:.1f},{oy + py:.1f}' for px, py in pts)
    y_text_top = int(round(oy - th / 2.0))
    tlines, _ = _layout_lines_pen(font, lbl, sz, kern, y_text_top, env, cx=int(round(ox)), line_gap=max(4, int(round(sz * 0.08))))
    txt_ops: list[str] = []
    for ln, px, py, _, _ in tlines:
        if not ln.strip():
            continue
        el = esc_magick(ln)
        txt_ops += [
            '-gravity', 'None', '-font', font, '-pointsize', str(sz), '-kerning', str(kern),
            '-fill', '#0B0B0D', '-stroke', '#0B0B0D', '-strokewidth', '7',
            '-annotate', _fmt_pen(px + 3, py + 4), el,
            '-annotate', _fmt_pen(px, py), el,
            '-stroke', 'none', '-fill', ink_hex,
            '-annotate', _fmt_pen(px, py), el,
        ]
    cmd = [
        'magick', '-size', f'{cw}x{ch}', 'xc:none',
        '-fill', '#0B0B0D', '-stroke', '#0B0B0D', '-strokewidth', '7',
        '-draw', f'polygon {poly_sh}',
        '-fill', bg_hex, '-stroke', '#0B0B0D', '-strokewidth', '7',
        '-draw', f'polygon {poly_fg}',
        '-stroke', 'none',
        *txt_ops,
        '-background', 'none', '-virtual-pixel', 'transparent',
        '+distort', 'SRT', f'{float(angle):.2f}', '+repage',
        '-trim', '+repage',
    ]
    subprocess.run([*cmd, f'PNG32:{out_png}'], env=env, check=True)
    wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', out_png], text=True).strip().split()
    rw, rh = int(wh[0]), int(wh[1])
    if rw > max_w:
        subprocess.run(['magick', out_png, '-resize', f'{max_w}x', '+repage', f'PNG32:{out_png}'], check=True)
        wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', out_png], text=True).strip().split()
        rw, rh = int(wh[0]), int(wh[1])
    return rw, rh


def _sample_swatch_colors(src_png: str, n: int = 4) -> list[str]:
    """Sample n visually distinct dominant hex colors from an image via ImageMagick quantization."""
    fallback = ['#B84A27', '#2F5D62', '#D4A373', '#2A2622']
    try:
        out = subprocess.check_output(
            ['magick', src_png, '-resize', '140x140', '-colors', str(max(5, n + 2)),
             '-unique-colors', 'txt:-'],
            text=True, stderr=subprocess.DEVNULL,
        )
    except Exception:  # noqa: BLE001
        return fallback[:n]
    found: list[tuple[int, int, int]] = []
    for line in out.splitlines():
        m = re.search(r'#([0-9A-Fa-f]{6})', line)
        if m:
            hx = m.group(1)
            found.append((int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)))
    if not found:
        return fallback[:n]
    # Prefer rich/distinct colors over near-cream matte pixels (reject CR < 1.5 vs #F5F0E6 paper).
    paper_rgb = (245, 240, 230)
    def _sat_score(rgb: tuple[int, int, int]) -> float:
        r, g, b = rgb
        mx, mn = max(r, g, b), min(r, g, b)
        sat = (mx - mn) / max(1.0, float(mx))
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        cr = _wcag_contrast_ratio(rgb, paper_rgb)
        too_light = 1.0 if cr < 1.5 else (0.5 if (luma > 230 and sat < 0.12) else 0.0)
        return sat * 2.0 + (1.0 - abs(luma - 128.0) / 140.0) - too_light * 5.0
    valid_found = [rgb for rgb in found if _wcag_contrast_ratio(rgb, paper_rgb) >= 1.5]
    ranked = sorted(valid_found if valid_found else found, key=_sat_score, reverse=True)
    picked: list[tuple[int, int, int]] = []
    for rgb in ranked:
        if all(((rgb[0] - p[0]) ** 2 + (rgb[1] - p[1]) ** 2 + (rgb[2] - p[2]) ** 2) >= 2200 for p in picked):
            picked.append(rgb)
        if len(picked) >= n:
            break
    for rgb in ranked:
        if len(picked) >= n:
            break
        if rgb not in picked:
            picked.append(rgb)
    # Sort picked dark-to-light for clean editorial swatch presentation.
    picked.sort(key=lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])
    res = [f'#{r:02X}{g:02X}{b:02X}' for r, g, b in picked[:n]]
    while len(res) < n:
        res.append(fallback[len(res) % len(fallback)])
    return res


def render_title_png(out: str, cfg: dict[str, Any], vibe: dict[str, Any], fdir: str, is_end: bool = False) -> None:
    """Render a title or end-card PNG32 overlay across all 25 TITLE_LAYOUTS."""
    env = font_env(fdir)
    rc = _resolve_title_cfg(cfg, vibe, fdir, is_end=is_end)
    layout = rc['layout']
    tfont, mfont, efont, sfont = rc['tfont'], rc['mfont'], rc['efont'], rc['sfont']
    ink, eye_ink, accent_ink = rc['ink'], rc['eyebrow_ink'], rc['accent_ink']
    text, eyebrow, subtitle = rc['text'], rc['eyebrow'], rc['subtitle']
    base_sz, kern, y_center = rc['base_sz'], rc['kern'], rc['y_center']
    scrim_alpha, sh_a = rc['scrim_alpha'], rc['shadow_alpha']
    sh_col = f'rgba(0,0,0,{sh_a:.3f})'

    if layout == 'bar_caption':
        parts = [p for p in (eyebrow, text, subtitle) if p]
        full = '\n'.join(parts)
        if vibe.get('frame') == 'neon_scope_169':
            _, _nfy = _resolve_neon_scope_box(vibe)
            bot_anchor = max(360, _nfy - 40)
        else:
            bot_anchor = 616 if vibe.get('frame') == 'letterbox_16x9' else 515
        top_min = 285
        max_h = bot_anchor - top_min
        max_w = 820
        interline = int(cfg.get('line_spacing', 4))
        sz = fit_title_size(tfont, full, base_sz, kern, max_w=max_w, min_size=20, step=2, env=env)
        wh = measure_text(tfont, full, sz, kern, trim=True, env=env, interline=interline) or (0, sz)
        while sz > 20 and wh[1] > max_h:
            sz = max(20, sz - 2)
            wh = measure_text(tfont, full, sz, kern, trim=True, env=env, interline=interline) or (0, sz)
        th = wh[1]
        if rc['y_explicit']:
            y_title = max(top_min, min(bot_anchor - th, y_center - th // 2))
        else:
            y_title = max(top_min, bot_anchor - th)
        _warn_title_y(full, y_title, y_title + th)
        ft = esc_magick(full)
        shadow_ops = (
            ['-gravity', 'North', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
             '-interline-spacing', str(interline), '-fill', sh_col, '-annotate', f'+0+{y_title + 2}', ft]
            if full and sh_a > 0 else []
        )
        fg_ops = (
            ['-gravity', 'North', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
             '-interline-spacing', str(interline), '-fill', ink, '-annotate', f'+0+{y_title}', ft]
            if full else []
        )
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x4', _scrim_ops(y_title, y_title + th, scrim_alpha), env)
        return

    if layout == 'micro_center':
        parts = [p for p in (eyebrow, text, subtitle) if p]
        full = '\n'.join(parts)
        sz, _, th, _ = _fit_centered_title(tfont, full, base_sz, kern, y_center, env, min_size=20, step=2)
        y_title = y_center - th // 2
        _warn_title_y(full, y_title, y_title + th)
        ft = esc_magick(full)
        halo_col = f'rgba(0,0,0,{min(1.0, sh_a * 0.65):.3f})'
        shadow_ops = (
            ['-gravity', 'North', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
             '-stroke', halo_col, '-strokewidth', '1.4', '-fill', sh_col,
             '-annotate', f'+0+{y_title + 1}', ft, '-stroke', 'none']
            if full and sh_a > 0 else []
        )
        fg_ops = (
            ['-gravity', 'North', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
             '-fill', ink, '-annotate', f'+0+{y_title}', ft]
            if full else []
        )
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x3.5', _scrim_ops(y_title, y_title + th, scrim_alpha, rx=340), env)
        return

    if layout == 'postcard_stack':
        sz, _, th, title_max_w = _fit_centered_title(tfont, text, base_sz, kern, y_center, env)
        y_title = y_center - th // 2
        gap = int(cfg.get('gap', 8))
        eye_sz, eye_kern, eye_h = 48, -1, 0
        if eyebrow:
            eye_base = int(cfg['eyebrow_size']) if cfg.get('eyebrow_size') else max(38, min(70, int(round(sz * 0.44))))
            eye_kern_b = int(cfg.get('eyebrow_kerning', -1))
            eye_sz, eye_kern = fit_text_and_kerning(efont, eyebrow, eye_base, eye_kern_b, title_max_w, min_size=22, step=2, env=env)
            eye_h = (measure_text(efont, eyebrow, eye_sz, eye_kern, trim=True, env=env) or (0, eye_sz))[1]
        y_eye = y_title - eye_h - gap
        sub_sz, sub_kern, sub_h = 24, 5, 0
        y_sub = y_title + th + 22
        if subtitle:
            sub_max_w = 740 if (y_sub + 40) >= SAFE_RIGHT_TOP else title_max_w
            sub_sz, sub_kern = fit_text_and_kerning(
                mfont, subtitle, int(cfg.get('subtitle_size', 24)),
                int(cfg.get('subtitle_kerning', 5)), sub_max_w, min_size=14, step=2, env=env,
            )
            sub_h = (measure_text(mfont, subtitle, sub_sz, sub_kern, trim=True, env=env) or (0, sub_sz))[1]
        y_top = y_eye if eyebrow else y_title
        y_bot = (y_sub + sub_h) if subtitle else (y_title + th)
        _warn_title_y(text, y_top, y_bot)
        shadow_ops = ['-gravity', 'North']
        fg_ops = ['-gravity', 'North']
        if eyebrow:
            et = esc_magick(eyebrow)
            shadow_ops += ['-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_eye + 2}', et]
            fg_ops += ['-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', eye_ink, '-annotate', f'+0+{y_eye}', et]
        if text:
            tt = esc_magick(text)
            shadow_ops += ['-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_title + 2}', tt]
            fg_ops += ['-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', f'+0+{y_title}', tt]
        if subtitle:
            st = esc_magick(subtitle)
            shadow_ops += ['-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_sub + 2}', st]
            fg_ops += ['-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                       '-fill', eye_ink, '-annotate', f'+0+{y_sub}', st]
        if sh_a > 0:
            amb_scrim = list(_scrim_ops(y_top, y_bot, scrim_alpha))
            amb_a = min(0.55, sh_a * 0.40)
            amb_scrim += [
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *shadow_ops,
                '-channel', 'A', '-evaluate', 'multiply', f'{amb_a / max(sh_a, 0.01):.3f}', '+channel',
                '-blur', '0x16', ')', '-geometry', '+0+4', '-composite',
            ]
        else:
            amb_scrim = _scrim_ops(y_top, y_bot, scrim_alpha)
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x6', amb_scrim, env)
        return

    if layout == 'font_cycle':
        # Single-frame render (used by preview-styles and end_card); cmd_render uses render_font_cycle_pngs.
        n_lines = max(1, text.count('\n') + 1)
        title_max_w = 720 if (y_center + int(base_sz * 0.65 * n_lines) + 20) >= SAFE_RIGHT_TOP else 860
        sz = fit_title_size(tfont, text, base_sz, kern, max_w=title_max_w, min_size=28, step=4, env=env)
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env)
        if title_max_w > 720 and (y_center + th // 2 + 12) >= SAFE_RIGHT_TOP:
            title_max_w = 720
        while sz > 28:
            over = any(ln[3] > title_max_w for ln in lines)
            if not over:
                for ln in text.split('\n'):
                    if ln.strip():
                        tw_i = _measure_trimmed_ink_w(tfont, ln, sz, kern, env=env)
                        if tw_i is not None and tw_i > title_max_w:
                            over = True
                            break
            if not over:
                break
            sz = max(28, sz - (2 if sz <= 64 else 4))
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env)
        y_title = y_center - th // 2
        lines, th = _layout_lines_pen(tfont, text, sz, kern, y_title, env)
        eye_sz, eye_kern, eye_h = 42, 0, 0
        if eyebrow:
            eye_sz, eye_kern = fit_text_and_kerning(
                efont, eyebrow, int(cfg.get('eyebrow_size', 42)),
                int(cfg.get('eyebrow_kerning', 0)), title_max_w, min_size=20, step=2, env=env,
            )
            eye_h = (measure_text(efont, eyebrow, eye_sz, eye_kern, trim=True, env=env) or (0, eye_sz))[1]
        y_eye = y_title - eye_h - int(cfg.get('gap', 34))
        sub_sz, sub_kern, sub_h = 26, 4, 0
        y_sub = y_title + th + 28
        if subtitle:
            sub_sz, sub_kern = fit_text_and_kerning(
                mfont, subtitle, int(cfg.get('subtitle_size', 26)),
                int(cfg.get('subtitle_kerning', 4)), 720 if y_sub + 40 >= SAFE_RIGHT_TOP else title_max_w,
                min_size=14, step=2, env=env,
            )
            sub_h = (measure_text(mfont, subtitle, sub_sz, sub_kern, trim=True, env=env) or (0, sub_sz))[1]
        y_top = y_eye if eyebrow else y_title
        y_bot = (y_sub + sub_h) if subtitle else (y_title + th)
        _warn_title_y(text, y_top, y_bot)
        shadow_ops: list[str] = []
        fg_ops: list[str] = []
        if eyebrow:
            et = esc_magick(eyebrow)
            shadow_ops += ['-gravity', 'North', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_eye + 2}', et]
            fg_ops += ['-gravity', 'North', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', eye_ink, '-annotate', f'+0+{y_eye}', et]
        for ln, px, py, _, _ in lines:
            if not ln.strip():
                continue
            el = esc_magick(ln)
            shadow_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el]
            fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        if subtitle:
            st = esc_magick(subtitle)
            shadow_ops += ['-gravity', 'North', '-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_sub + 2}', st]
            fg_ops += ['-gravity', 'North', '-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                       '-fill', eye_ink, '-annotate', f'+0+{y_sub}', st]
        if sh_a > 0:
            amb_scrim = list(_scrim_ops(y_top, y_bot, scrim_alpha))
            amb_a = min(0.55, sh_a * 0.40)
            amb_scrim += [
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *shadow_ops,
                '-channel', 'A', '-evaluate', 'multiply', f'{amb_a / max(sh_a, 0.01):.3f}', '+channel',
                '-blur', '0x16', ')', '-geometry', '+0+4', '-composite',
            ]
        else:
            amb_scrim = _scrim_ops(y_top, y_bot, scrim_alpha)
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x6', amb_scrim, env)
        return

    if layout == 'stacked_cinema':
        # Line 1: italic serif Title Case; Line 2: bold ALL-CAPS sans (~1:2 height, ~10px gap, no rule).
        sz, tw, th, title_max_w = _fit_centered_title(tfont, text, base_sz, kern, y_center, env)
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        gap = int(cfg.get('gap', 10))
        sub_sz, sub_kern, sub_h = 0, 2, 0
        if sub_txt:
            sub_base = int(cfg['subtitle_size']) if cfg.get('subtitle_size') else max(30, int(round(sz * 0.50)))
            sub_kern_b = int(cfg.get('subtitle_kerning', 2))
            sub_cap_w = min(title_max_w, max(int(round(tw * 1.12)), 360)) if tw > 0 else title_max_w
            if y_center + th // 2 + sub_base + gap >= SAFE_RIGHT_TOP:
                sub_cap_w = min(sub_cap_w, 740)
            sub_sz, sub_kern = fit_text_and_kerning(
                sfont, sub_txt, sub_base, sub_kern_b, sub_cap_w, min_size=22, step=2, env=env,
            )
            sub_h = (measure_text(sfont, sub_txt, sub_sz, sub_kern, trim=True, env=env) or (0, sub_sz))[1]
        block_h = th + (gap + sub_h if sub_txt and text else sub_h)
        y_title = y_center - block_h // 2
        y_sub = y_title + th + (gap if text else 0)
        eye_sz, eye_kern, eye_h = 22, 5, 0
        if eyebrow:
            eye_sz, eye_kern = fit_text_and_kerning(
                mfont, eyebrow, int(cfg.get('eyebrow_size', 22)),
                int(cfg.get('eyebrow_kerning', 5)), title_max_w, min_size=14, step=2, env=env,
            )
            eye_h = (measure_text(mfont, eyebrow, eye_sz, eye_kern, trim=True, env=env) or (0, eye_sz))[1]
        y_eye = y_title - eye_h - 20
        y_top = y_eye if eyebrow else y_title
        y_bot = (y_sub + sub_h) if sub_txt else (y_title + th)
        _warn_title_y(text, y_top, y_bot)
        shadow_ops = ['-gravity', 'North']
        fg_ops = ['-gravity', 'North']
        if eyebrow:
            et = esc_magick(eyebrow)
            shadow_ops += ['-font', mfont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_eye + 2}', et]
            fg_ops += ['-font', mfont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', eye_ink, '-annotate', f'+0+{y_eye}', et]
        if text:
            tt = esc_magick(text)
            shadow_ops += ['-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_title + 2}', tt]
            fg_ops += ['-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', f'+0+{y_title}', tt]
        if sub_txt:
            st = esc_magick(sub_txt)
            shadow_ops += ['-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-fill', sh_col, '-annotate', f'+0+{y_sub + 2}', st]
            fg_ops += ['-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                       '-fill', ink, '-annotate', f'+0+{y_sub}', st]
        if sh_a > 0:
            amb_scrim = list(_scrim_ops(y_top, y_bot, scrim_alpha))
            amb_a = min(0.55, sh_a * 0.40)
            amb_scrim += [
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *shadow_ops,
                '-channel', 'A', '-evaluate', 'multiply', f'{amb_a / max(sh_a, 0.01):.3f}', '+channel',
                '-blur', '0x16', ')', '-geometry', '+0+4', '-composite',
            ]
        else:
            amb_scrim = _scrim_ops(y_top, y_bot, scrim_alpha)
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x6', amb_scrim, env)
        return

    if layout == 'tape_osd':
        # '90s camcorder OSD: orange mono eyebrow, crisp VT323 white title, mono subtitle, hard CRT shadow.
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        sub_ink = str(cfg.get('subtitle_ink') or ink)
        n_lines = max(1, text.count('\n') + 1)
        title_max_w = 720 if (y_center + int(base_sz * 0.55 * n_lines) + 24) >= SAFE_RIGHT_TOP else 840
        sz = fit_title_size(tfont, text, base_sz, kern, max_w=title_max_w, min_size=40, step=4, env=env)
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(10, int(round(sz * 0.14))))
        if title_max_w > 720 and (y_center + th // 2 + 12) >= SAFE_RIGHT_TOP:
            title_max_w = 720
        while sz > 40 and any(ln[3] > title_max_w for ln in lines):
            sz = max(40, sz - 4)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(10, int(round(sz * 0.14))))
        eye_sz, eye_kern, eye_lines, eye_h = 30, 3, [], 0
        if eye_txt:
            eye_sz, eye_kern = fit_text_and_kerning(
                efont, eye_txt, int(cfg.get('eyebrow_size', 34)),
                int(cfg.get('eyebrow_kerning', 3)), title_max_w, min_size=16, step=2, env=env,
            )
            eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, 0, env)
        sub_sz, sub_kern, sub_lines, sub_h = 32, 4, [], 0
        if sub_txt:
            sub_cap = 720 if (y_center + th // 2 + 48) >= SAFE_RIGHT_TOP else title_max_w
            sub_sz, sub_kern = fit_text_and_kerning(
                sfont, sub_txt, int(cfg.get('subtitle_size', 32)),
                int(cfg.get('subtitle_kerning', 4)), sub_cap, min_size=16, step=2, env=env,
            )
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, 0, env)
        gap_e = int(cfg.get('gap', 22)) if (eye_txt and text) else 0
        gap_s = int(cfg.get('subtitle_gap', cfg.get('gap', 22))) if (sub_txt and text) else 0
        block_h = eye_h + gap_e + th + gap_s + sub_h
        y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - block_h - 12, y_center - block_h // 2))
        cur_y = y_top
        if eye_txt:
            eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, cur_y, env)
            cur_y += eye_h + gap_e
        lines, th = _layout_lines_pen(tfont, text, sz, kern, cur_y, env, line_gap=max(10, int(round(sz * 0.14))))
        cur_y += th + gap_s
        if sub_txt:
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, cur_y, env)
        _warn_title_y(text, y_top, y_top + block_h)
        shadow_ops: list[str] = []
        fg_ops: list[str] = []
        meta_sh_stroke = f'rgba(0,0,0,{min(1.0, sh_a * 0.92):.3f})'
        for lspecs, fp, fsz, fk, col, ox_s, oy_s, is_meta in (
            (eye_lines, efont, eye_sz, eye_kern, eye_ink, 3, 3, True),
            (lines, tfont, sz, kern, ink, 5, 5, False),
            (sub_lines, sfont, sub_sz, sub_kern, sub_ink, 3, 3, True),
        ):
            for ln, px, py, _, _ in lspecs:
                if not ln.strip():
                    continue
                el = esc_magick(ln)
                if is_meta:
                    shadow_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                                   '-stroke', meta_sh_stroke, '-strokewidth', '2.0', '-fill', sh_col,
                                   '-annotate', _fmt_pen(px + ox_s, py + oy_s), el, '-stroke', 'none']
                else:
                    shadow_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                                   '-fill', sh_col, '-annotate', _fmt_pen(px + ox_s, py + oy_s), el]
                fg_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                           '-fill', col, '-annotate', _fmt_pen(px, py), el]
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x2.0', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env)
        return

    if layout == 'noir_editorial':
        # Wide-tracked small-caps serif + crisp 64x4px crimson accent bar + delicate italic serif subtitle.
        bar_col = accent_ink or '#D62828'
        sub_ink = str(cfg.get('subtitle_ink') or eye_ink)
        n_lines = max(1, text.count('\n') + 1)
        title_max_w = 720 if (y_center + int(base_sz * 0.60 * n_lines) + 24) >= SAFE_RIGHT_TOP else 840
        sz, tkern = fit_text_and_kerning(tfont, text, base_sz, kern, title_max_w, min_size=40, step=4, env=env)
        lines, th = _layout_lines_pen(tfont, text, sz, tkern, 0, env)
        if title_max_w > 720 and (y_center + th // 2 + 12) >= SAFE_RIGHT_TOP:
            title_max_w = 720
        while (sz > 40 or tkern > 0) and any(ln[3] > title_max_w for ln in lines):
            if sz > 44:
                sz = max(44, sz - 4)
            elif tkern > 0:
                tkern -= 1
            else:
                sz = max(32, sz - 2)
                if sz == 32:
                    break
            lines, th = _layout_lines_pen(tfont, text, sz, tkern, 0, env)
        eye_sz, eye_kern, eye_lines, eye_h = 22, 6, [], 0
        if eyebrow:
            eye_sz, eye_kern = fit_text_and_kerning(
                efont, eyebrow, int(cfg.get('eyebrow_size', 22)),
                int(cfg.get('eyebrow_kerning', 6)), title_max_w, min_size=14, step=2, env=env,
            )
            eye_lines, eye_h = _layout_lines_pen(efont, eyebrow, eye_sz, eye_kern, 0, env)
        show_rule = bool(text and cfg.get('rule', True))
        bar_h = 4 if show_rule else 0
        gap_e = 26 if (eyebrow and text) else 0
        gap_b1 = max(24, int(round(sz * 0.24))) if show_rule else 0
        gap_b2 = 24 if (subtitle and show_rule) else (22 if (subtitle and text) else 0)
        sub_sz, sub_kern, sub_lines, sub_h = 52, 1, [], 0
        if subtitle:
            sub_cap = 720 if (y_center + th // 2 + gap_b1 + bar_h + gap_b2 + 44) >= SAFE_RIGHT_TOP else title_max_w
            sub_sz, sub_kern = fit_text_and_kerning(
                sfont, subtitle, int(cfg.get('subtitle_size', 52)),
                int(cfg.get('subtitle_kerning', 1)), sub_cap, min_size=22, step=2, env=env,
            )
            sub_lines, sub_h = _layout_lines_pen(sfont, subtitle, sub_sz, sub_kern, 0, env)
        block_h = eye_h + gap_e + th + gap_b1 + bar_h + gap_b2 + sub_h
        y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - block_h - 12, y_center - block_h // 2))
        cur_y = y_top
        if eyebrow:
            eye_lines, eye_h = _layout_lines_pen(efont, eyebrow, eye_sz, eye_kern, cur_y, env)
            cur_y += eye_h + gap_e
        lines, th = _layout_lines_pen(tfont, text, sz, tkern, cur_y, env)
        cur_y += th + gap_b1
        y_bar = cur_y
        cur_y += bar_h + gap_b2
        if subtitle:
            sub_lines, sub_h = _layout_lines_pen(sfont, subtitle, sub_sz, sub_kern, cur_y, env)
        _warn_title_y(text, y_top, y_top + block_h)
        noir_meta_sh = f'rgba(0,0,0,{min(1.0, sh_a * 2.0):.3f})'
        noir_meta_st = f'rgba(0,0,0,{min(1.0, sh_a * 1.4):.3f})'
        shadow_ops = []
        fg_ops = []
        for lspecs, fp, fsz, fk, col, is_meta in (
            (eye_lines, efont, eye_sz, eye_kern, eye_ink, True),
            (lines, tfont, sz, tkern, ink, False),
            (sub_lines, sfont, sub_sz, sub_kern, sub_ink, True),
        ):
            for ln, px, py, _, _ in lspecs:
                if not ln.strip():
                    continue
                el = esc_magick(ln)
                if is_meta:
                    shadow_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                                   '-stroke', noir_meta_st, '-strokewidth', '2.0', '-fill', noir_meta_sh,
                                   '-annotate', _fmt_pen(px, py + 3), el, '-stroke', 'none']
                else:
                    shadow_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                                   '-fill', noir_meta_sh, '-annotate', _fmt_pen(px, py + 3), el]
                fg_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                           '-fill', col, '-annotate', _fmt_pen(px, py), el]
        if show_rule:
            bx0, bx1 = OUT_W // 2 - 32, OUT_W // 2 + 31  # exact 64x4px crimson bar
            shadow_ops += ['-gravity', 'None', '+antialias', '-fill', noir_meta_sh,
                           '-draw', f'rectangle {bx0 - 1},{y_bar + 1} {bx1 + 1},{y_bar + 6}', '-antialias']
            fg_ops += ['-gravity', 'None', '+antialias', '-fill', bar_col,
                       '-draw', f'rectangle {bx0},{y_bar} {bx1},{y_bar + 3}', '-antialias']
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x10', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env)
        return

    if layout == 'magazine_masthead':
        # Print editorial masthead strictly inside top cream margin y=278..452 (above 968x890 window at y=470).
        x_left, x_right = 56, 1024
        sub_col = str(cfg.get('subtitle_ink') or accent_ink or '#B84A27')
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        fg_ops = []
        shadow_ops = []
        meta_max_w = 456 if (eye_txt and sub_txt) else (x_right - x_left)
        if eye_txt:
            e_sz, e_kern = fit_text_and_kerning(
                efont, eye_txt, int(cfg.get('eyebrow_size', 30)),
                int(cfg.get('eyebrow_kerning', 2)), meta_max_w, min_size=16, step=1, env=env,
            )
            eb = measure_pen_bbox(efont, eye_txt, e_sz, e_kern, env=env) or (0, -e_sz, 0, e_sz)
            epx = x_left - eb[0]
            epy = 278 + max(0, (28 - eb[3]) // 2) - eb[1]
            fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_kern),
                       '-fill', eye_ink, '-annotate', _fmt_pen(epx, epy), esc_magick(eye_txt)]
        if sub_txt:
            s_sz, s_kern = fit_text_and_kerning(
                sfont, sub_txt, int(cfg.get('subtitle_size', 30)),
                int(cfg.get('subtitle_kerning', 2)), meta_max_w, min_size=16, step=1, env=env,
            )
            sb = measure_pen_bbox(sfont, sub_txt, s_sz, s_kern, env=env) or (0, -s_sz, 0, s_sz)
            spx = x_right - sb[2] - sb[0]
            spy = 278 + max(0, (28 - sb[3]) // 2) - sb[1]
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(s_sz), '-kerning', str(s_kern),
                       '-fill', sub_col, '-annotate', _fmt_pen(spx, spy), esc_magick(sub_txt)]
        # Crisp 2px horizontal hairline rule at y=308..309 spanning x=56..1024.
        fg_ops += ['-gravity', 'None', '+antialias', '-fill', eye_ink,
                   '-draw', f'rectangle {x_left},314 {x_right - 1},316', '-antialias']
        issue_num = str(cfg.get('issue_num') or '').strip()
        title_x0 = x_left
        if issue_num:
            dc_font = pick_font(fdir, str(cfg.get('issue_font') or 'DMSerifDisplay-Regular.ttf'))
            dc_col = str(cfg.get('issue_color') or sub_col or '#B84A27')
            dc_sz, dc_k = fit_text_and_kerning(dc_font, issue_num, 138, -4, 190, min_size=56, step=4, env=env)
            dcb = measure_pen_bbox(dc_font, issue_num, dc_sz, dc_k, env=env) or (0, -dc_sz, 120, dc_sz)
            while dc_sz > 56 and (dcb[3] > 124 or dcb[2] > 190):
                dc_sz = max(56, dc_sz - 4)
                dcb = measure_pen_bbox(dc_font, issue_num, dc_sz, dc_k, env=env) or (0, -dc_sz, 120, dc_sz)
            dc_px = x_left - dcb[0]
            dc_py = 316 + max(0, (132 - dcb[3]) // 2) - dcb[1]
            fg_ops += ['-gravity', 'None', '-font', dc_font, '-pointsize', str(dc_sz), '-kerning', str(dc_k),
                       '-fill', dc_col, '-annotate', _fmt_pen(dc_px, dc_py), esc_magick(issue_num)]
            gap_sep = 24
            sep_x = x_left + dcb[2] + gap_sep
            fg_ops += ['-gravity', 'None', '+antialias', '-fill', hex_to_rgba(eye_ink, 0.35, 'issue rule'),
                       '-draw', f'rectangle {sep_x},322 {sep_x + 1},442', '-antialias']
            title_x0 = sep_x + 2 + gap_sep
        if not text and cfg.get('header'):
            text = _norm_nl(cfg.get('header', ''))
        if text:
            box_y0, box_y1 = 316, 448
            max_h = box_y1 - box_y0
            avail_w = (x_right - title_x0)
            max_w = max(220, avail_w) if issue_num else (x_right - x_left)
            cx_t = (title_x0 + x_right) // 2 if issue_num else (x_left + x_right) // 2
            # Start slightly bold for short mastheads unless explicitly sized lower.
            start_sz = int(cfg['size']) if cfg.get('size') else max(base_sz, 144 if not issue_num else 116)
            sz, tkern = fit_text_and_kerning(tfont, text, start_sz, kern, max_w, min_size=28, step=2, env=env)
            lines, th = _layout_lines_pen(tfont, text, sz, tkern, 0, env, cx=cx_t, line_gap=max(6, int(round(sz * 0.10))))
            while sz > 28 and (any(ln[3] > max_w for ln in lines) or th > max_h):
                sz = max(28, sz - 2)
                lines, th = _layout_lines_pen(tfont, text, sz, tkern, 0, env, cx=cx_t, line_gap=max(6, int(round(sz * 0.10))))
            y_title = box_y0 + max(0, (max_h - th) // 2)
            lines, th = _layout_lines_pen(tfont, text, sz, tkern, y_title, env, cx=cx_t, line_gap=max(6, int(round(sz * 0.10))))
            for ln, px, py, _, _ in lines:
                if not ln.strip():
                    continue
                el = esc_magick(ln)
                if sh_a > 0:
                    shadow_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(tkern),
                                   '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el]
                fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(tkern),
                           '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x4', _scrim_ops(278, 452, scrim_alpha), env)
        return

    if layout == 'kinetic_poster':
        # Acid-volt solid eyebrow badge stacked above massive stark white Anton title (max_w=720, y=860).
        badge_col = accent_ink or '#C8FF00'
        max_w = 720
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        pad_x, pad_y = 24, 12
        eye_sz, eye_kern, eb, bw, bh = 38, 3, (0, 0, 0, 0), 0, 0
        if eye_txt:
            eye_sz, eye_kern = fit_text_and_kerning(
                efont, eye_txt, int(cfg.get('eyebrow_size', 38)),
                int(cfg.get('eyebrow_kerning', 3)), max_w - 2 * pad_x, min_size=18, step=2, env=env,
            )
            eb = measure_pen_bbox(efont, eye_txt, eye_sz, eye_kern, env=env) or (0, -eye_sz, 0, eye_sz)
            while eye_sz > 18 and eb[2] > (max_w - 2 * pad_x):
                eye_sz = max(18, eye_sz - 2)
                eb = measure_pen_bbox(efont, eye_txt, eye_sz, eye_kern, env=env) or (0, -eye_sz, 0, eye_sz)
            bw, bh = eb[2] + 2 * pad_x, eb[3] + 2 * pad_y
        sub_sz, sub_kern, sub_lines, sub_h = 34, 4, [], 0
        if sub_txt:
            sub_sz, sub_kern = fit_text_and_kerning(
                sfont, sub_txt, int(cfg.get('subtitle_size', 34)),
                int(cfg.get('subtitle_kerning', 4)), max_w, min_size=16, step=2, env=env,
            )
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, 0, env)
        gap_e = int(cfg.get('gap', 24)) if (eye_txt and text) else 0
        gap_s = 24 if (sub_txt and text) else 0
        max_total_h = OUT_H - SAFE_BOTTOM - SAFE_TOP - 32
        sz = base_sz
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(8, int(round(sz * 0.14))))
        while sz > 40 and (
            any(ln[3] > max_w for ln in lines)
            or (bh + gap_e + th + gap_s + sub_h) > max_total_h
        ):
            sz = max(40, sz - 4)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(8, int(round(sz * 0.14))))
        block_h = bh + gap_e + th + gap_s + sub_h
        y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - block_h - 12, y_center - block_h // 2))
        cur_y = y_top
        shadow_ops = []
        fg_ops = []
        if eye_txt:
            bx0 = (OUT_W - bw) // 2
            bx1 = bx0 + bw - 1
            by0, by1 = cur_y, cur_y + bh - 1
            if sh_a > 0:
                shadow_ops += ['-gravity', 'None', '+antialias', '-fill', sh_col,
                               '-draw', f'rectangle {bx0 + 6},{by0 + 8} {bx1 + 6},{by1 + 8}', '-antialias']
            fg_ops += ['-gravity', 'None', '+antialias', '-fill', badge_col,
                       '-draw', f'rectangle {bx0},{by0} {bx1},{by1}', '-antialias']
            epx = bx0 + pad_x - eb[0]
            epy = by0 + pad_y - eb[1]
            fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', eye_ink, '-annotate', _fmt_pen(epx, epy), esc_magick(eye_txt)]
            cur_y += bh + gap_e
        lines, th = _layout_lines_pen(tfont, text, sz, kern, cur_y, env, line_gap=max(8, int(round(sz * 0.14))))
        for ln, px, py, _, _ in lines:
            if not ln.strip():
                continue
            el = esc_magick(ln)
            if sh_a > 0:
                shadow_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                               '-fill', sh_col, '-annotate', _fmt_pen(px + 6, py + 8), el]
            fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        cur_y += th + gap_s
        if sub_txt:
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, cur_y, env)
            for ln, px, py, _, _ in sub_lines:
                if not ln.strip():
                    continue
                el = esc_magick(ln)
                if sh_a > 0:
                    shadow_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                                   '-fill', sh_col, '-annotate', _fmt_pen(px + 4, py + 5), el]
                fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        _warn_title_y(text, y_top, y_top + block_h)
        _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x7', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env)
        return

    if layout == 'neon_glow':
        # Glowing italic serif title anchored in the top obsidian bar (adapts to neon_scope_169 height/aspect).
        glow_col = accent_ink or '#FF4D79'
        sub_col = str(cfg.get('subtitle_ink') or eye_ink or '#A8E6CF')
        max_w = 880 if not (rc['y_explicit'] and y_center >= SAFE_RIGHT_TOP - 80) else 740
        _, _n_fy = _resolve_neon_scope_box({**vibe, **cfg}) if vibe.get('frame') == 'neon_scope_169' else (608, 656)
        if rc['y_explicit'] and y_center > _n_fy:
            box_y0, box_y1 = SAFE_TOP + 12, OUT_H - SAFE_BOTTOM - 12
        else:
            box_y0 = SAFE_TOP + 12
            box_y1 = max(SAFE_TOP + 220, _n_fy - 22)
        max_h = max(220, box_y1 - box_y0)
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        eye_sz, eye_kern, eye_lines, eye_h = 24, 5, [], 0
        if eye_txt:
            eye_sz, eye_kern = fit_text_and_kerning(
                efont, eye_txt, int(cfg.get('eyebrow_size', 24)),
                int(cfg.get('eyebrow_kerning', 5)), max_w, min_size=14, step=1, env=env,
            )
            eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, 0, env)
        sub_sz, sub_kern, sub_lines, sub_h = 24, 5, [], 0
        if sub_txt:
            sub_sz, sub_kern = fit_text_and_kerning(
                sfont, sub_txt, int(cfg.get('subtitle_size', 24)),
                int(cfg.get('subtitle_kerning', 5)), max_w, min_size=14, step=1, env=env,
            )
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, 0, env)
        gap_e = 16 if (eye_txt and text) else 0
        gap_s = 22 if (sub_txt and text) else 0
        sz = base_sz
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.12))))
        while sz > 32 and (
            any(ln[3] > max_w for ln in lines)
            or (eye_h + gap_e + th + gap_s + sub_h) > max_h
        ):
            sz = max(32, sz - 2)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.12))))
        block_h = eye_h + gap_e + th + gap_s + sub_h
        target_cy = y_center if rc['y_explicit'] else (box_y0 + box_y1) // 2
        y_top = max(box_y0, min(box_y1 - block_h, target_cy - block_h // 2))
        cur_y = y_top
        if eye_txt:
            eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, cur_y, env)
            cur_y += eye_h + gap_e
        lines, th = _layout_lines_pen(tfont, text, sz, kern, cur_y, env, line_gap=max(6, int(round(sz * 0.12))))
        cur_y += th + gap_s
        if sub_txt:
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, cur_y, env)

        def _draw_lines(lspecs: list[tuple[str, int, int, int, int]], fp: str, fsz: int, fk: int, fill: str) -> list[str]:
            ops: list[str] = []
            for ln, px, py, _, _ in lspecs:
                if not ln.strip():
                    continue
                ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(fsz), '-kerning', str(fk),
                        '-fill', fill, '-annotate', _fmt_pen(px, py), esc_magick(ln)]
            return ops

        cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *_scrim_ops(y_top, y_top + block_h, scrim_alpha)]
        if lines:
            # Layered rose-magenta outer neon halo (wide bloom -> mid glow -> tight hot rim).
            cmd += [
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                *_draw_lines(lines, tfont, sz, kern, hex_to_rgba(glow_col, 0.58, 'neon glow')),
                '-blur', '0x20', ')', '-composite',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                *_draw_lines(lines, tfont, sz, kern, hex_to_rgba(glow_col, 0.90, 'neon glow')),
                '-blur', '0x8', ')', '-composite',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '-stroke', hex_to_rgba(glow_col, 0.95, 'neon glow'), '-strokewidth', '1.6',
                *_draw_lines(lines, tfont, sz, kern, hex_to_rgba(glow_col, 0.95, 'neon glow')),
                '-stroke', 'none', '-blur', '0x2.2', ')', '-composite',
            ]
        meta_glow = hex_to_rgba(sub_col, 0.40, 'neon subtitle')
        if eye_lines or sub_lines:
            cmd += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
            cmd += _draw_lines(eye_lines, efont, eye_sz, eye_kern, meta_glow)
            cmd += _draw_lines(sub_lines, sfont, sub_sz, sub_kern, meta_glow)
            cmd += ['-blur', '0x3', ')', '-composite']
        cmd += _draw_lines(lines, tfont, sz, kern, ink)
        cmd += _draw_lines(eye_lines, efont, eye_sz, eye_kern, sub_col)
        cmd += _draw_lines(sub_lines, sfont, sub_sz, sub_kern, sub_col)
        cmd.append(f'PNG32:{out}')
        subprocess.run(cmd, env=env, check=True)
        return

    if layout == 'spellout_title':
        # Pixel-locked progressive letterpress spell-out via Pango fgalpha (100% revealed vs ~22% ghost).
        accent = accent_ink or '#E06D3B'
        ghost_a = max(0.0, min(0.95, float(cfg.get('ghost_alpha', 0.22))))
        ghost_pct = int(round(ghost_a * 100))
        non_ws_idx = [i for i, ch in enumerate(text) if not ch.isspace()]
        rev_raw = cfg.get('revealed')
        revealed = len(non_ws_idx) if rev_raw is None else max(0, min(len(non_ws_idx), int(rev_raw)))
        cut_pos = (non_ws_idx[revealed - 1] + 1) if revealed > 0 else 0
        rev_part = text[:cut_pos]
        ghost_part = text[cut_pos:]

        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        show_rule = bool(cfg.get('rule', True))
        max_w = 740 if y_center >= SAFE_RIGHT_TOP - 80 else 860
        max_h = 460
        if bool(cfg.get('flap_cards', False)):
            # Split-flap translucent dark-charcoal mechanical letter tiles (100% pixel-locked across steps).
            raw_lines = text.split('\n') if text else ['']
            gap_x = 10
            gap_y = 18
            tile_h = min(132, max(64, int(round(base_sz * 1.06))))
            tile_w = int(round(tile_h * 0.72))
            def _line_units(ln: str) -> float:
                u = 0.0
                for ci, ch in enumerate(ln):
                    u += 0.48 if ch.isspace() else 1.0
                    if ci < len(ln) - 1:
                        u += gap_x / max(1.0, float(tile_w))
                return u
            max_chars = max((len(ln) for ln in raw_lines), default=1)
            while tile_w > 34 and (
                max((_line_units(ln) * tile_w for ln in raw_lines), default=0.0) > max_w
                or (len(raw_lines) * tile_h + max(0, len(raw_lines) - 1) * gap_y) > max_h
                or (max_chars > 0 and max((sum(int(round(tile_w * (0.48 if c.isspace() else 1.0))) for c in ln) + max(0, len(ln) - 1) * gap_x for ln in raw_lines), default=0) > max_w)
            ):
                tile_w -= 4
                tile_h = int(round(tile_w / 0.72))
            g_sz = max(24, int(round(tile_h * 0.66)))
            th = len(raw_lines) * tile_h + max(0, len(raw_lines) - 1) * gap_y
            eye_sz, eye_kern, eye_lines, eye_h = 22, 6, [], 0
            if eye_txt:
                eye_sz, eye_kern = fit_text_and_kerning(efont, eye_txt, int(cfg.get('eyebrow_size', 22)), 6, max_w, 14, 1, env)
                eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, 0, env)
            sub_sz, sub_kern, sub_lines, sub_h = 21, 6, [], 0
            if sub_txt:
                sub_sz, sub_kern = fit_text_and_kerning(sfont, sub_txt, int(cfg.get('subtitle_size', 21)), 6, 740, 13, 1, env)
                sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, 0, env)
            gap_e = 26 if (eye_txt and text) else 0
            gap_r1 = 22 if (show_rule and text) else 0
            gap_r2 = 22 if (show_rule and sub_txt) else (24 if sub_txt else 0)
            block_h = eye_h + gap_e + th + gap_r1 + (2 if show_rule else 0) + gap_r2 + sub_h
            y_top = max(SAFE_TOP + 16, min(OUT_H - SAFE_BOTTOM - block_h - 16, y_center - block_h // 2))
            cur_y = y_top
            fg_ops: list[str] = []
            sh_ops: list[str] = []
            if eye_txt:
                eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, cur_y, env)
                for ln, px, py, _, _ in eye_lines:
                    if ln.strip():
                        el = esc_magick(ln)
                        sh_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                                   '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el]
                        fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                                   '-fill', eye_ink, '-annotate', _fmt_pen(px, py), el]
                cur_y += eye_h + gap_e
            tile_bg = str(cfg.get('flap_bg') or 'rgba(20,19,18,0.88)')
            eff_ghost_a = ghost_a
            ghost_col = hex_to_rgba(ink, eff_ghost_a, 'flap ghost')
            pos_global = 0
            ref_bb = measure_pen_bbox(tfont, 'H', g_sz, 0, env=env) or (0, -int(g_sz * 0.72), int(g_sz * 0.6), int(g_sz * 0.72))
            for li, ln in enumerate(raw_lines):
                widths = [int(round(tile_w * 0.48)) if ch.isspace() else tile_w for ch in ln]
                row_w = sum(widths) + max(0, len(ln) - 1) * gap_x
                rx = (OUT_W - row_w) // 2
                ry = cur_y + li * (tile_h + gap_y)
                for ch, cw_c in zip(ln, widths):
                    if not ch.isspace():
                        is_rev = pos_global < cut_pos
                        sh_ops += ['-gravity', 'None', '-fill', 'rgba(0,0,0,0.68)',
                                   '-draw', f'roundrectangle {rx + 3},{ry + 5} {rx + cw_c + 2},{ry + tile_h + 4} 8,8']
                        fg_ops += [
                            '-gravity', 'None', '-fill', tile_bg,
                            '-stroke', 'rgba(255,255,255,0.32)', '-strokewidth', '1.2',
                            '-draw', f'roundrectangle {rx},{ry} {rx + cw_c - 1},{ry + tile_h - 1} 8,8',
                            '-stroke', 'none',
                        ]
                        cbb = measure_pen_bbox(tfont, ch, g_sz, 0, env=env) or ref_bb
                        gx = rx + (cw_c - cbb[2]) // 2 - cbb[0]
                        gy = ry + (tile_h - ref_bb[3]) // 2 - ref_bb[1]
                        fg_ops += [
                            '-font', tfont, '-pointsize', str(g_sz), '-kerning', '0',
                            '-fill', ink if is_rev else ghost_col,
                            '-annotate', _fmt_pen(gx, gy), esc_magick(ch),
                        ]
                        mid_y = ry + tile_h // 2
                        fg_ops += [
                            '+antialias',
                            '-fill', 'rgba(0,0,0,0.58)',
                            '-draw', f'rectangle {rx + 1},{mid_y - 1} {rx + cw_c - 2},{mid_y}',
                            '-fill', 'rgba(255,255,255,0.10)',
                            '-draw', f'rectangle {rx + 1},{mid_y + 1} {rx + cw_c - 2},{mid_y + 1}',
                            '-antialias',
                        ]
                    rx += cw_c + gap_x
                    pos_global += 1
                pos_global += 1  # account for '\n'
            cur_y += th + gap_r1
            if show_rule:
                rw_r = 96
                fg_ops += ['-gravity', 'None', '+antialias', '-fill', accent,
                           '-draw', f'rectangle {OUT_W // 2 - rw_r // 2},{cur_y} {OUT_W // 2 + rw_r // 2},{cur_y + 1}', '-antialias']
                cur_y += 2 + gap_r2
            if sub_txt:
                sub_lines, _ = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, cur_y, env)
                for ln, px, py, _, _ in sub_lines:
                    if ln.strip():
                        el = esc_magick(ln)
                        sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                                   '-stroke', 'rgba(0,0,0,0.78)', '-strokewidth', '2.0',
                                   '-fill', 'rgba(0,0,0,0.90)', '-annotate', _fmt_pen(px, py + 2), el, '-stroke', 'none']
                        fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                                   '-fill', hex_to_rgba(eye_ink, 0.95, 'subtitle ink'), '-annotate', _fmt_pen(px, py), el]
            _warn_title_y(text, y_top, y_top + block_h)
            _compose_text_png(out, fg_ops, sh_ops, max(0.35, sh_a), '0x7', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env)
            return
        sz = base_sz
        ls_units = int(round(kern * 1024))
        tmp_dir = os.path.dirname(os.path.abspath(out)) or '/tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        pango_tmp = os.path.join(tmp_dir, f'_sp_{os.getpid()}_{os.path.basename(out)}')

        def _sp_markup(sz_v: int, rev_s: str, gho_s: str, g_pct: int, col: str) -> str:
            fd = _pango_esc(_pango_font_desc(tfont, sz_v))
            inner = ''
            if rev_s:
                inner += f"<span fgalpha='100%'>{_pango_esc(rev_s)}</span>"
            if gho_s:
                inner += f"<span fgalpha='{g_pct}%'>{_pango_esc(gho_s)}</span>"
            return (
                f"<span font_desc='{fd}' foreground='{col}' letter_spacing='{ls_units}' "
                f"line_height='1.06'>{inner or ' '}</span>"
            )

        try:
            if cfg.get('_fixed_size') is not None:
                sz = int(cfg['_fixed_size'])
                tw, th = _render_pango_png(pango_tmp, _sp_markup(sz, rev_part, ghost_part, ghost_pct, ink), 'center', env)
            else:
                tw, th = _render_pango_png(pango_tmp, _sp_markup(sz, text, '', 100, ink), 'center', env)
                while sz > 36 and (tw > max_w or th > max_h):
                    sz = max(36, sz - 4)
                    tw, th = _render_pango_png(pango_tmp, _sp_markup(sz, text, '', 100, ink), 'center', env)
                if revealed < len(non_ws_idx):
                    tw, th = _render_pango_png(pango_tmp, _sp_markup(sz, rev_part, ghost_part, ghost_pct, ink), 'center', env)

            eye_sz, eye_kern, eye_lines, eye_h = 22, 6, [], 0
            if eye_txt:
                eye_sz, eye_kern = fit_text_and_kerning(
                    efont, eye_txt, int(cfg.get('eyebrow_size', 22)),
                    int(cfg.get('eyebrow_kerning', 6)), max_w, min_size=14, step=1, env=env,
                )
                eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, 0, env)
            sub_sz, sub_kern, sub_lines, sub_h = 21, 6, [], 0
            if sub_txt:
                sub_sz, sub_kern = fit_text_and_kerning(
                    sfont, sub_txt, int(cfg.get('subtitle_size', 21)),
                    int(cfg.get('subtitle_kerning', 6)), 740, min_size=13, step=1, env=env,
                )
                sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, 0, env)

            gap_e = 26 if (eye_txt and text) else 0
            gap_r1 = 22 if (show_rule and text) else 0
            gap_r2 = 22 if (show_rule and sub_txt) else (24 if sub_txt else 0)
            block_h = eye_h + gap_e + th + gap_r1 + (2 if show_rule else 0) + gap_r2 + sub_h
            y_top = max(SAFE_TOP + 16, min(OUT_H - SAFE_BOTTOM - block_h - 16, y_center - block_h // 2))
            cur_y = y_top
            fg_ops: list[str] = []
            sh_ops: list[str] = []
            if eye_txt:
                eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, cur_y, env)
                for ln, px, py, _, _ in eye_lines:
                    if not ln.strip():
                        continue
                    el = esc_magick(ln)
                    sh_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                               '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el]
                    fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                               '-fill', eye_ink, '-annotate', _fmt_pen(px, py), el]
                cur_y += eye_h + gap_e
            y_main = cur_y
            cur_y += th + gap_r1
            if show_rule:
                rw = max(68, min(140, tw // 5))
                rx0, rx1 = OUT_W // 2 - rw // 2, OUT_W // 2 + rw // 2
                fg_ops += ['-gravity', 'None', '+antialias', '-fill', accent,
                           '-draw', f'rectangle {rx0},{cur_y} {rx1},{cur_y + 1}', '-antialias']
                cur_y += 2 + gap_r2
            if sub_txt:
                sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, cur_y, env)
                for ln, px, py, _, _ in sub_lines:
                    if not ln.strip():
                        continue
                    el = esc_magick(ln)
                    sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                               '-stroke', 'rgba(0,0,0,0.78)', '-strokewidth', '2.0',
                               '-fill', 'rgba(0,0,0,0.90)', '-annotate', _fmt_pen(px, py + 2), el, '-stroke', 'none']
                    fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                               '-fill', hex_to_rgba(eye_ink, 0.95, 'subtitle ink'), '-annotate', _fmt_pen(px, py), el]
            _warn_title_y(text, y_top, y_top + block_h)
            px_main = (OUT_W - tw) // 2
            cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *_scrim_ops(y_top, y_top + block_h, scrim_alpha)]
            if sh_a > 0 or sub_txt:
                if sh_ops:
                    cmd += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *sh_ops, '-blur', '0x2.5', ')', '-composite',
                            '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *sh_ops, '-blur', '0x7', ')', '-composite']
                if sh_a > 0:
                    cmd += [
                        '(', pango_tmp, '-bordercolor', 'none', '-border', '28x28',
                        '-fill', '#000000', '-colorize', '100',
                        '-channel', 'A', '-evaluate', 'multiply', f'{sh_a:.3f}', '+channel',
                        '-blur', '0x7', ')', '-gravity', 'NorthWest', '-geometry', f'{px_main - 28:+d}{y_main + 3 - 28:+d}', '-composite',
                    ]
            cmd += [pango_tmp, '-gravity', 'NorthWest', '-geometry', f'+{px_main}+{y_main}', '-composite']
            cmd += [*fg_ops, f'PNG32:{out}']
            subprocess.run(cmd, env=env, check=True)
        finally:
            if os.path.exists(pango_tmp):
                os.remove(pango_tmp)
        return

    if layout == 'aperture_opener':
        # Bold BarlowCondensed-ExtraBold hero + SpaceMono persimmon kicker + subtle translucent echo.
        accent = accent_ink or '#E85D3F'
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        max_w = 720 if y_center >= SAFE_RIGHT_TOP - 80 else 860
        sz, _, _, max_w = _fit_centered_title(tfont, text, base_sz, kern, y_center, env, min_size=40, step=4)
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.10))))
        while sz > 40 and (any(ln[3] > max_w for ln in lines) or th > 480):
            sz = max(40, sz - 4)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.10))))
        eye_sz, eye_kern, eye_lines, eye_h = 22, 4, [], 0
        if eye_txt:
            eye_sz, eye_kern = fit_text_and_kerning(
                efont, eye_txt, int(cfg.get('eyebrow_size', 22)),
                int(cfg.get('eyebrow_kerning', 4)), max_w, min_size=14, step=1, env=env,
            )
            eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, 0, env)
        sub_sz, sub_kern, sub_lines, sub_h = 20, 4, [], 0
        if sub_txt:
            sub_sz, sub_kern = fit_text_and_kerning(
                sfont, sub_txt, int(cfg.get('subtitle_size', 20)),
                int(cfg.get('subtitle_kerning', 4)), 720, min_size=13, step=1, env=env,
            )
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, 0, env)
        gap_e = 24 if (eye_txt and text) else 0
        gap_s = 28 if (sub_txt and text) else 0
        block_h = eye_h + gap_e + th + gap_s + sub_h
        y_top = max(SAFE_TOP + 16, min(OUT_H - SAFE_BOTTOM - block_h - 16, y_center - block_h // 2))
        cur_y = y_top
        fg_ops, sh_ops = [], []
        if eye_txt:
            eye_lines, eye_h = _layout_lines_pen(efont, eye_txt, eye_sz, eye_kern, cur_y, env)
            eye_fill = str(cfg.get('eyebrow_ink') or vibe.get('eyebrow_ink') or accent)
            for ln, px, py, _, _ in eye_lines:
                if not ln.strip():
                    continue
                el = esc_magick(ln)
                sh_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                           '-stroke', 'rgba(0,0,0,0.65)', '-strokewidth', '1.8',
                           '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el, '-stroke', 'none']
                fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                           '-fill', eye_fill, '-annotate', _fmt_pen(px, py), el]
            if bool(cfg.get('ticks', True)):
                ew = max((ln[3] for ln in eye_lines), default=0)
                ym = cur_y + eye_h // 2
                x_l = max(SAFE_LEFT + 8, OUT_W // 2 - ew // 2 - 40)
                x_r = min(OUT_W - SAFE_LEFT - 8, OUT_W // 2 + ew // 2 + 40)
                sh_ops += ['-gravity', 'None', '+antialias', '-fill', 'rgba(0,0,0,0.75)',
                           '-draw', f'rectangle {x_l},{ym + 2} {x_l + 22},{ym + 4}',
                           '-draw', f'rectangle {x_r - 22},{ym + 2} {x_r},{ym + 4}', '-antialias']
                fg_ops += ['-gravity', 'None', '+antialias', '-fill', eye_fill,
                           '-draw', f'rectangle {x_l},{ym} {x_l + 22},{ym + 2}',
                           '-draw', f'rectangle {x_r - 22},{ym} {x_r},{ym + 2}', '-antialias']
            cur_y += eye_h + gap_e
        lines, th = _layout_lines_pen(tfont, text, sz, kern, cur_y, env, line_gap=max(6, int(round(sz * 0.10))))
        ghost_col = hex_to_rgba(ink, 0.14, 'aperture echo')
        for ln, px, py, _, _ in lines:
            if not ln.strip():
                continue
            el = esc_magick(ln)
            fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ghost_col, '-annotate', _fmt_pen(px + 10, py + 12), el]
            sh_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', sh_col, '-annotate', _fmt_pen(px, py + 4), el]
            fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        cur_y += th + gap_s
        if sub_txt:
            sub_lines, sub_h = _layout_lines_pen(sfont, sub_txt, sub_sz, sub_kern, cur_y, env)
            for ln, px, py, _, _ in sub_lines:
                if not ln.strip():
                    continue
                el = esc_magick(ln)
                sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el]
                fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-fill', hex_to_rgba(ink, 0.90, 'subtitle ink'), '-annotate', _fmt_pen(px, py), el]
        _warn_title_y(text, y_top, y_top + block_h)
        _compose_text_png(out, fg_ops, sh_ops, sh_a, '0x8', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env)
        return

    if layout == 'print_stamp':
        # Minimal stamped InstrumentSerif-Italic + CourierPrime corner title pinned inside safe zone.
        accent = accent_ink or '#D99B66'
        pos = str(cfg.get('pos', 'top')).strip().lower()
        x0 = max(SAFE_LEFT + 8, int(cfg.get('x', 76)))
        max_w = min(900, (OUT_W - SAFE_LEFT - 20) - x0) if pos == 'top' else min(760, (OUT_W - SAFE_RIGHT - 20) - x0)
        sz = base_sz
        lines_t = _wrap_text_to_width(text, tfont, sz, kern, max_w, env) if text else []
        while sz > 32 and len(lines_t) > 2:
            sz = max(32, sz - 4)
            lines_t = _wrap_text_to_width(text, tfont, sz, kern, max_w, env)
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        e_sz, e_kern = (18, 3)
        if eye_txt:
            e_sz, e_kern = fit_text_and_kerning(efont, eye_txt, int(cfg.get('eyebrow_size', 18)), 3, max_w, 12, 1, env)
        s_sz, s_kern = (20, 3)
        if sub_txt:
            s_sz, s_kern = fit_text_and_kerning(sfont, sub_txt, int(cfg.get('subtitle_size', 20)), 3, max_w, 12, 1, env)
        # Measure stacked block left-aligned.
        eh = (measure_pen_bbox(efont, eye_txt, e_sz, e_kern, env=env) or (0, -e_sz, 0, e_sz))[3] if eye_txt else 0
        t_boxes = [measure_pen_bbox(tfont, ln, sz, kern, env=env) or (0, -sz, 0, sz) for ln in lines_t]
        lgap = max(6, int(round(sz * 0.14)))
        th = sum(b[3] for b in t_boxes) + lgap * max(0, len(t_boxes) - 1)
        sh_h = (measure_pen_bbox(sfont, sub_txt, s_sz, s_kern, env=env) or (0, -s_sz, 0, s_sz))[3] if sub_txt else 0
        block_h = eh + (10 if eh and th else 0) + th + (14 if (th or eh) and sh_h else 0) + sh_h
        if rc['y_explicit']:
            y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - block_h - 14, y_center - block_h // 2))
        elif pos == 'bottom':
            y_top = max(SAFE_TOP + 12, OUT_H - SAFE_BOTTOM - block_h - 28)
        else:
            y_top = SAFE_TOP + 22
        fg_ops, sh_ops, bg_ops = [], [], []
        use_pill = bool(cfg.get('pill', True))
        # Subtle archival pill backing rendered via bg_ops (UNDER sh_ops so text shadow stays visible).
        if use_pill:
            max_bw = max(
                [b[2] for b in t_boxes]
                + ([(measure_pen_bbox(efont, eye_txt, e_sz, e_kern, env=env) or (0, 0, 0, 0))[2]] if eye_txt else [])
                + ([(measure_pen_bbox(sfont, sub_txt, s_sz, s_kern, env=env) or (0, 0, 0, 0))[2]] if sub_txt else [])
                + [120]
            )
            px0, py0 = x0 - 18, y_top - 14
            px1, py1 = min(OUT_W - SAFE_RIGHT - 12 if pos == 'bottom' else OUT_W - SAFE_LEFT - 12, x0 + max_bw + 22), y_top + block_h + 16
            p_bg_hex = str(cfg.get('pill_bg') or '#171412').strip()
            p_alpha = max(0.0, min(1.0, float(cfg.get('pill_alpha', 0.62))))
            p_rad = max(0, int(cfg.get('pill_radius', 8)))
            p_fill = p_bg_hex if p_bg_hex.startswith('rgba(') else hex_to_rgba(p_bg_hex, p_alpha, 'stamp pill_bg')
            show_border = bool(cfg.get('pill_border', cfg.get('border', True)))
            bg_ops += ['-gravity', 'None', '-fill', p_fill]
            if show_border:
                bg_ops += ['-stroke', hex_to_rgba(accent, 0.35, 'stamp border'), '-strokewidth', '1']
            else:
                bg_ops += ['-stroke', 'none']
            bg_ops += ['-draw', f'roundrectangle {px0},{py0} {px1},{py1} {p_rad},{p_rad}', '-stroke', 'none']
        eff_sh_a = max(sh_a, 0.68 if not use_pill else sh_a)
        eff_sh_col = f'rgba(0,0,0,{max(0.0, min(1.0, eff_sh_a)):.3f})'
        cur_y = y_top
        if eye_txt:
            eb = measure_pen_bbox(efont, eye_txt, e_sz, e_kern, env=env) or (0, -e_sz, 0, e_sz)
            ee = esc_magick(eye_txt)
            if eff_sh_a > 0:
                sh_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_kern),
                           '-fill', eff_sh_col, '-annotate', _fmt_pen(x0 - eb[0] + 1, cur_y - eb[1] + 2), ee]
            fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_kern),
                       '-fill', accent, '-annotate', _fmt_pen(x0 - eb[0], cur_y - eb[1]), ee]
            cur_y += eh + 10
        for ln, bb in zip(lines_t, t_boxes):
            if ln.strip():
                el = esc_magick(ln)
                if eff_sh_a > 0:
                    sh_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                               '-fill', eff_sh_col, '-annotate', _fmt_pen(x0 - bb[0] + 1, cur_y - bb[1] + 2), el]
                fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', ink, '-annotate', _fmt_pen(x0 - bb[0], cur_y - bb[1]), el]
            cur_y += bb[3] + lgap
        if lines_t:
            cur_y -= lgap
        if sub_txt:
            cur_y += 14
            sb = measure_pen_bbox(sfont, sub_txt, s_sz, s_kern, env=env) or (0, -s_sz, 0, s_sz)
            es = esc_magick(sub_txt)
            if eff_sh_a > 0:
                sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(s_sz), '-kerning', str(s_kern),
                           '-fill', eff_sh_col, '-annotate', _fmt_pen(x0 - sb[0] + 1, cur_y - sb[1] + 2), es]
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(s_sz), '-kerning', str(s_kern),
                       '-fill', eye_ink, '-annotate', _fmt_pen(x0 - sb[0], cur_y - sb[1]), es]
        _warn_title_y(text, y_top, y_top + block_h)
        ps_scrim_a = (
            float(cfg['scrim']) if cfg.get('scrim') is not None
            else (0.28 if not use_pill else 0.0)
        )
        ps_scrim = _scrim_ops(y_top - 10, y_top + block_h + 10, ps_scrim_a, rx=420, cx=min(OUT_W * 0.5, x0 + 260)) if ps_scrim_a > 0 else []
        _compose_text_png(out, fg_ops, sh_ops, eff_sh_a, '0x5', ps_scrim, env, bg_ops=bg_ops)
        return

    if layout == 'invert_word':
        # Giant centered ArchivoBlack word (warm cream #F2E6D0 for exclusion blend, or solid_color coral).
        use_col = str(cfg.get('solid_color') or ink or '#F2E6D0')
        max_w = 740
        sz = base_sz
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.10))))
        while sz > 40 and (any(ln[3] > max_w for ln in lines) or th > 420):
            sz = max(40, sz - 4)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.10))))
        y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - th - 12, y_center - th // 2))
        lines, th = _layout_lines_pen(tfont, text, sz, kern, y_top, env, line_gap=max(6, int(round(sz * 0.10))))
        fg_ops: list[str] = []
        for ln, px, py, _, _ in lines:
            if ln.strip():
                fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', use_col, '-annotate', _fmt_pen(px, py), esc_magick(ln)]
        _warn_title_y(text, y_top, y_top + th)
        _compose_text_png(out, fg_ops, [], 0.0, '0x4', [], env)
        return

    if layout == 'rewind_stack':
        # Asymmetric 3-tier lockup: tracked DMMono eyebrow + DMSerifDisplay hero + NothingYouCouldDo script.
        script_col = str(cfg.get('subtitle_ink') or accent_ink or '#E8A598')
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle
        max_w = 860
        sz, _, _, _ = _fit_centered_title(tfont, text, base_sz, kern, y_center, env, min_size=40, step=4)
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.12))))
        while sz > 40 and (any(ln[3] > max_w for ln in lines) or th > 380):
            sz = max(40, sz - 4)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.12))))
        hero_w = max((ln[3] for ln in lines), default=320)
        eye_sz, eye_kern, eh = 22, 6, 0
        if eye_txt:
            eye_sz, eye_kern = fit_text_and_kerning(efont, eye_txt, int(cfg.get('eyebrow_size', 22)), 6, max_w, 13, 1, env)
            eh = (measure_pen_bbox(efont, eye_txt, eye_sz, eye_kern, env=env) or (0, -eye_sz, 0, eye_sz))[3]
        sub_sz, sub_h = int(cfg.get('subtitle_size', 58)), 0
        if sub_txt:
            sub_sz = fit_title_size(sfont, sub_txt, sub_sz, 0, max_w=min(560, max_w), min_size=26, step=2, env=env)
            sub_h = (measure_pen_bbox(sfont, sub_txt, sub_sz, 0, env=env) or (0, -sub_sz, 0, sub_sz))[3]
        gap_e = 18 if (eye_txt and text) else 0
        gap_s = max(4, int(round(sz * 0.04))) if (sub_txt and text) else 0
        block_h = eh + gap_e + th + gap_s + sub_h
        y_top = max(SAFE_TOP + 16, min(OUT_H - SAFE_BOTTOM - block_h - 16, y_center - block_h // 2))
        fg_ops, sh_ops = [], []
        cur_y = y_top
        if eye_txt:
            eb = measure_pen_bbox(efont, eye_txt, eye_sz, eye_kern, env=env) or (0, -eye_sz, 0, eye_sz)
            ex = max(SAFE_LEFT + 20, OUT_W // 2 - hero_w // 2 - eb[0] + 6)
            ey = cur_y - eb[1]
            sh_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', sh_col, '-annotate', _fmt_pen(ex, ey + 2), esc_magick(eye_txt)]
            fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', eye_ink, '-annotate', _fmt_pen(ex, ey), esc_magick(eye_txt)]
            cur_y += eh + gap_e
        lines, th = _layout_lines_pen(tfont, text, sz, kern, cur_y, env, line_gap=max(6, int(round(sz * 0.12))))
        for ln, px, py, _, _ in lines:
            if ln.strip():
                el = esc_magick(ln)
                sh_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', sh_col, '-annotate', _fmt_pen(px, py + 3), el]
                fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        cur_y += th + gap_s
        if sub_txt:
            sb = measure_pen_bbox(sfont, sub_txt, sub_sz, 0, env=env) or (0, -sub_sz, 0, sub_sz)
            sx_right = min(OUT_W - SAFE_RIGHT - 24, OUT_W // 2 + hero_w // 2 + 12)
            sx = max(SAFE_LEFT + 20, sx_right - sb[2] - sb[0])
            sy = cur_y - sb[1]
            sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz),
                       '-fill', sh_col, '-annotate', _fmt_pen(sx, sy + 2), esc_magick(sub_txt)]
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(sub_sz),
                       '-fill', script_col, '-annotate', _fmt_pen(sx, sy), esc_magick(sub_txt)]
        _warn_title_y(text, y_top, y_top + block_h)
        _compose_text_png(out, fg_ops, sh_ops, sh_a, '0x8', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env)
        return

    if layout == 'film_slate':
        # Thin-ruled 35mm film-slate card (x=180..900, 720px wide, strictly safe below y=780).
        accent = accent_ink or '#E87A48'
        rule_col = hex_to_rgba(ink, 0.58, 'slate rule')
        dim_a = max(0.0, min(0.85, float(cfg.get('dim_alpha', 0.45))))
        card_a = max(0.0, min(0.95, float(cfg.get('card_alpha', 0.42))))
        card_w, card_h = 840, 470
        x0 = (OUT_W - card_w) // 2  # 120..960 (above SAFE_RIGHT_TOP=780)
        x1 = x0 + card_w
        y0 = max(SAFE_TOP + 20, min(OUT_H - SAFE_BOTTOM - card_h - 24, y_center - card_h // 2))
        y1 = y0 + card_h
        r1_y = y0 + 92
        r2_y = y1 - 96
        mid_x = OUT_W // 2

        roll_tag = str(cfg.get('roll') or 'ROLL 01 //').strip().upper()
        eye_txt = (eyebrow or 'TRAVEL ARCHIVE').upper()
        sub_txt = (subtitle or '2026').upper()
        meta_r = str(cfg.get('meta_right') or cfg.get('location') or '35MM · 24FPS').strip().upper()
        pad_x = 32

        fg_ops: list[str] = []
        if dim_a > 0:
            fg_ops += ['-gravity', 'None', '-fill', f'rgba(11,13,18,{dim_a:.3f})',
                       '-draw', f'rectangle 0,0 {OUT_W - 1},{OUT_H - 1}']
        fg_ops += [
            '-gravity', 'None', '-fill', f'rgba(11,13,18,{card_a:.3f})',
            '-stroke', rule_col, '-strokewidth', '1.5',
            '-draw', f'rectangle {x0},{y0} {x1},{y1}',
            '-draw', f'line {x0},{r1_y} {x1},{r1_y}',
            '-draw', f'line {x0},{r2_y} {x1},{r2_y}',
            '-draw', f'line {mid_x},{r2_y} {mid_x},{y1}',
            '-stroke', 'none',
        ]
        # Top row: ROLL 01 // + eyebrow
        rb = measure_pen_bbox(efont, roll_tag, 30, 3, env=env) or (0, -24, 170, 26)
        ry_pen = y0 + (92 - rb[3]) // 2 - rb[1]
        fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', '30', '-kerning', '3',
                   '-fill', accent, '-annotate', _fmt_pen(x0 + pad_x - rb[0], ry_pen), esc_magick(roll_tag)]
        e_max = card_w - 2 * pad_x - rb[2] - 18
        e_sz, e_k = fit_text_and_kerning(efont, eye_txt, 30, 3, max(80, e_max), 16, 1, env)
        eb = measure_pen_bbox(efont, eye_txt, e_sz, e_k, env=env) or (0, -e_sz, 0, e_sz)
        fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_k),
                   '-fill', ink, '-annotate', _fmt_pen(x0 + pad_x + rb[2] + 16 - eb[0], y0 + (92 - eb[3]) // 2 - eb[1]),
                   esc_magick(eye_txt)]
        # Center row: hero title
        box_h = r2_y - r1_y - 36
        sz = base_sz
        lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.12))))
        while sz > 30 and (any(ln[3] > card_w - 2 * pad_x for ln in lines) or th > box_h):
            sz = max(30, sz - 3)
            lines, th = _layout_lines_pen(tfont, text, sz, kern, 0, env, line_gap=max(6, int(round(sz * 0.12))))
        yt = r1_y + ((r2_y - r1_y) - th) // 2
        lines, _ = _layout_lines_pen(tfont, text, sz, kern, yt, env, line_gap=max(6, int(round(sz * 0.12))))
        for ln, px, py, _, _ in lines:
            if ln.strip():
                fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', ink, '-annotate', _fmt_pen(px, py), esc_magick(ln)]
        # Bottom row: 2 cells
        cell_w = card_w // 2 - 2 * pad_x
        for cx0, txt_c, col_c in ((x0 + pad_x, sub_txt, ink), (mid_x + pad_x, meta_r, '#E8E3DA')):
            csz, ck = fit_text_and_kerning(sfont, txt_c, 28, 2, max(80, cell_w), 16, 1, env)
            cb = measure_pen_bbox(sfont, txt_c, csz, ck, env=env) or (0, -csz, 0, csz)
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(csz), '-kerning', str(ck),
                       '-fill', col_c, '-annotate', _fmt_pen(cx0 - cb[0], r2_y + (96 - cb[3]) // 2 - cb[1]),
                       esc_magick(txt_c)]
        _compose_text_png(out, fg_ops, [], 0.0, '0x4', [], env)
        return

    if layout == 'epilogue_header':
        # Archival header anchored strictly in y=278..390 above the 960x640 rounded inset at y=410.
        accent = accent_ink or '#D4A373'
        box_y0, box_y1 = 266, 398
        max_w = 900
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        sub_txt = subtitle.upper() if (subtitle and cfg.get('subtitle_upper', True)) else subtitle
        e_sz, e_k, eh = 17, 5, 0
        if eye_txt:
            e_sz, e_k = fit_text_and_kerning(efont, eye_txt, int(cfg.get('eyebrow_size', 17)), 5, max_w, 11, 1, env)
            eh = (measure_pen_bbox(efont, eye_txt, e_sz, e_k, env=env) or (0, -e_sz, 0, e_sz))[3]
        gap_e = 10 if (eye_txt and text) else 0
        s_sz, s_k, sh_h = 15, 4, 0
        if sub_txt:
            s_sz, s_k = fit_text_and_kerning(sfont, sub_txt, int(cfg.get('subtitle_size', 15)), 4, max_w, 11, 1, env)
            sh_h = (measure_pen_bbox(sfont, sub_txt, s_sz, s_k, env=env) or (0, -s_sz, 0, s_sz))[3]
        gap_s = 8 if (sub_txt and text) else 0
        avail_h = max(28, (box_y1 - box_y0) - eh - gap_e - sh_h - gap_s)
        sz = base_sz
        tkern = kern
        lines, th = _layout_lines_pen(tfont, text, sz, tkern, 0, env, line_gap=4)
        while sz > 24 and (any(ln[3] > max_w for ln in lines) or th > avail_h):
            sz = max(24, sz - 2)
            lines, th = _layout_lines_pen(tfont, text, sz, tkern, 0, env, line_gap=4)
        block_h = eh + gap_e + th + gap_s + sh_h
        y_top = box_y0 + max(0, ((box_y1 - box_y0) - block_h) // 2)
        cur_y = y_top
        fg_ops: list[str] = []
        if eye_txt:
            elines, _ = _layout_lines_pen(efont, eye_txt, e_sz, e_k, cur_y, env)
            for ln, px, py, _, _ in elines:
                if ln.strip():
                    fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_k),
                               '-fill', accent, '-annotate', _fmt_pen(px, py), esc_magick(ln)]
            cur_y += eh + gap_e
        lines, _ = _layout_lines_pen(tfont, text, sz, tkern, cur_y, env, line_gap=4)
        for ln, px, py, _, _ in lines:
            if ln.strip():
                fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz), '-kerning', str(tkern),
                           '-fill', ink, '-annotate', _fmt_pen(px, py), esc_magick(ln)]
        cur_y += th + gap_s
        if sub_txt:
            slines, _ = _layout_lines_pen(sfont, sub_txt, s_sz, s_k, cur_y, env)
            for ln, px, py, _, _ in slines:
                if ln.strip():
                    fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(s_sz), '-kerning', str(s_k),
                               '-fill', '#D4CFC5', '-annotate', _fmt_pen(px, py), esc_magick(ln)]
        _compose_text_png(out, fg_ops, [], 0.0, '0x4', [], env)
        return

    if layout == 'stencil_callout':
        # Bold punch callout in ivory #E9DECE with optional coral-orange #FF5A36 hero word highlight.
        accent = str(cfg.get('accent_ink') or accent_ink or '#FF5A36')
        accent_word = str(cfg.get('accent_word') or '').strip().lower()
        accent_line = cfg.get('accent_line')
        accent_last = bool(cfg.get('accent_last', False))
        if not eyebrow and cfg.get('kicker'):
            eyebrow = _norm_nl(cfg.get('kicker', ''))
        eye_txt = eyebrow.upper() if (eyebrow and cfg.get('eyebrow_upper', True)) else eyebrow
        max_w = 840
        max_h = 540
        raw_lines = text.split('\n') if text else []
        last_li = max((i for i, l in enumerate(raw_lines) if l.strip()), default=-1)
        last_tok = raw_lines[last_li].split()[-1] if (last_li >= 0 and raw_lines[last_li].split()) else ''

        def _sc_markup(sz_v: int) -> str:
            fd = _pango_esc(_pango_font_desc(tfont, sz_v))
            ls_u = int(round(kern * 1024))
            parts_m: list[str] = []
            for li, ln in enumerate(raw_lines):
                if accent_line is not None and li == int(accent_line):
                    parts_m.append(f"<span foreground='{accent}'>{_pango_esc(ln)}</span>")
                    continue
                if not accent_word and not accent_last:
                    parts_m.append(_pango_esc(ln))
                    continue
                toks = re.split(r'(\s+)', ln)
                l_out: list[str] = []
                for ti, tok in enumerate(toks):
                    if not tok or tok.isspace():
                        l_out.append(_pango_esc(tok))
                        continue
                    clean = re.sub(r'[^a-z0-9]', '', tok.lower())
                    is_hit = (accent_word and clean == re.sub(r'[^a-z0-9]', '', accent_word)) or (
                        accent_last and li == last_li and tok == last_tok and ti == max(
                            j for j, x in enumerate(toks) if x and not x.isspace()
                        )
                    )
                    if is_hit:
                        l_out.append(f"<span foreground='{accent}'>{_pango_esc(tok)}</span>")
                    else:
                        l_out.append(_pango_esc(tok))
                parts_m.append(''.join(l_out))
            body = '\n'.join(parts_m) or ' '
            return f"<span font_desc='{fd}' foreground='{ink}' letter_spacing='{ls_u}' line_height='0.96'>{body}</span>"

        sz = base_sz
        tmp_dir = os.path.dirname(os.path.abspath(out)) or '/tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        ptmp = os.path.join(tmp_dir, f'_stc_{os.getpid()}_{os.path.basename(out)}')
        try:
            tw, th = _render_pango_png(ptmp, _sc_markup(sz), 'center', env)
            while sz > 36 and (tw > max_w or th > max_h):
                sz = max(36, sz - 4)
                tw, th = _render_pango_png(ptmp, _sc_markup(sz), 'center', env)
            e_sz, e_k, eh = 22, 5, 0
            if eye_txt:
                e_sz, e_k = fit_text_and_kerning(efont, eye_txt, int(cfg.get('eyebrow_size', 22)), 5, max_w, 13, 1, env)
                eh = (measure_pen_bbox(efont, eye_txt, e_sz, e_k, env=env) or (0, -e_sz, 0, e_sz))[3]
            gap_e = 18 if (eye_txt and text) else 0
            block_h = eh + gap_e + th
            y_top = max(SAFE_TOP + 16, min(OUT_H - SAFE_BOTTOM - block_h - 16, y_center - block_h // 2))
            cur_y = y_top
            fg_ops, sh_ops = [], []
            if eye_txt:
                elines, _ = _layout_lines_pen(efont, eye_txt, e_sz, e_k, cur_y, env)
                for ln, px, py, _, _ in elines:
                    if ln.strip():
                        el = esc_magick(ln)
                        sh_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_k),
                                   '-fill', sh_col, '-annotate', _fmt_pen(px + 2, py + 3), el]
                        fg_ops += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(e_k),
                                   '-fill', accent, '-annotate', _fmt_pen(px, py), el]
                cur_y += eh + gap_e
            px_m = (OUT_W - tw) // 2
            _warn_title_y(text, y_top, y_top + block_h)
            cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *_scrim_ops(y_top, y_top + block_h, scrim_alpha)]
            if sh_a > 0:
                if sh_ops:
                    cmd += [
                        '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *sh_ops,
                        '-channel', 'A', '-evaluate', 'multiply', '0.55', '+channel',
                        '-blur', '0x5', ')', '-geometry', '+0+0', '-composite',
                        '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *sh_ops,
                        '-channel', 'A', '-evaluate', 'multiply', '0.45', '+channel',
                        '-blur', '0x18', ')', '-geometry', '+0+5', '-composite',
                    ]
                cmd += [
                    '(', ptmp, '-bordercolor', 'none', '-border', '56x56',
                    '-fill', '#000000', '-colorize', '100',
                    '-channel', 'A', '-evaluate', 'multiply', f'{sh_a * 0.55:.3f}', '+channel',
                    '-blur', '0x5', ')', '-gravity', 'NorthWest', '-geometry', f'{px_m + 2 - 56:+d}{cur_y + 3 - 56:+d}', '-composite',
                    '(', ptmp, '-bordercolor', 'none', '-border', '56x56',
                    '-fill', '#000000', '-colorize', '100',
                    '-channel', 'A', '-evaluate', 'multiply', f'{sh_a * 0.45:.3f}', '+channel',
                    '-blur', '0x18', ')', '-gravity', 'NorthWest', '-geometry', f'{px_m - 56:+d}{cur_y + 8 - 56:+d}', '-composite',
                ]
            cmd += [ptmp, '-gravity', 'NorthWest', '-geometry', f'+{px_m}+{cur_y}', '-composite']
            cmd += [*fg_ops, f'PNG32:{out}']
            subprocess.run(cmd, env=env, check=True)
        finally:
            if os.path.exists(ptmp):
                os.remove(ptmp)
        return

    if layout == 'comic_cover':
        # Superhero comic-book cover masthead: top-left corner-box eyebrow, skewed Bangers 3D-extruded title,
        # optional spiky starburst subtitle badge. Zero trademarked publisher logos; strictly safe-zone.
        bfont = pick_font(fdir, str(cfg.get('font') or 'Bangers-Regular.ttf'))
        cfont = pick_font(fdir, str(cfg.get('eyebrow_font') or 'SpaceMono-Bold.ttf'))
        main_ink = str(cfg.get('ink') or cfg.get('color') or '#FFE14D')
        extrude_col = str(cfg.get('extrude_color') or '#00D1FF')
        burst_bg = str(cfg.get('subtitle_bg') or accent_ink or '#FF2E43')
        burst_ink = str(cfg.get('subtitle_ink') or '#FFFFFF')
        corner_bg = str(cfg.get('corner_bg') or '#FFFDF6')
        title_txt = _norm_nl(cfg.get('text', '')).strip().upper()
        eye_txt = eyebrow.upper() if eyebrow else ''
        sub_txt = subtitle.upper() if subtitle else ''
        tmp_dir = os.path.dirname(os.path.abspath(out)) or '/tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        tmps: list[str] = []
        try:
            cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
            corner_right = SAFE_LEFT + 6
            if eye_txt:
                elns = [x.strip() for x in eye_txt.split('\n') if x.strip()][:2]
                es1 = 30
                ebs = [measure_pen_bbox(cfont, ln, es1, 1, env=env) or (0, -es1, len(ln) * 18, es1) for ln in elns]
                box_w = max(140, min(252, max(b[2] for b in ebs) + 34))
                box_h = 30 + sum(b[3] for b in ebs) + (18 if len(elns) == 2 else 0)
                bx0, by0 = _clamp_box_safe(74, 286, box_w + 8, box_h + 8)
                bx1, by1 = bx0 + box_w, by0 + box_h
                corner_right = bx1 + 22
                cmd += [
                    '-gravity', 'None', '+antialias',
                    '-fill', '#0B0B0D', '-draw', f'rectangle {bx0 + 6},{by0 + 6} {bx1 + 6},{by1 + 6}',
                    '-fill', corner_bg, '-stroke', '#0B0B0D', '-strokewidth', '5',
                    '-draw', f'rectangle {bx0},{by0} {bx1},{by1}',
                    '-stroke', 'none', '-antialias',
                ]
                cy_e = by0 + 13
                for li, (ln, bb) in enumerate(zip(elns, ebs)):
                    epx = bx0 + (box_w - bb[2]) // 2 - bb[0]
                    epy = cy_e - bb[1]
                    cmd += ['-font', cfont, '-pointsize', str(es1), '-kerning', '1',
                            '-fill', '#0B0B0D', '-annotate', _fmt_pen(epx, epy), esc_magick(ln)]
                    cy_e += bb[3] + 8
                    if li == 0 and len(elns) == 2:
                        cmd += ['+antialias', '-fill', '#0B0B0D',
                                '-draw', f'rectangle {bx0 + 10},{cy_e - 1} {bx1 - 10},{cy_e + 1}', '-antialias']
                        cy_e += 8
            mast_bot = 430
            if title_txt:
                mast_tmp = os.path.join(tmp_dir, f'_cc_m_{os.getpid()}_{os.path.basename(out)}')
                tmps.append(mast_tmp)
                in_rail = (y_center + 90) >= SAFE_RIGHT_TOP
                x_left_lim = corner_right if (eye_txt and y_center < 470 and not in_rail) else (SAFE_LEFT + 8)
                x_right_lim = (OUT_W - SAFE_RIGHT - 10) if in_rail else (OUT_W - SAFE_LEFT - 10)
                max_mw = max(340, x_right_lim - x_left_lim - 20)
                sz = int(cfg.get('size') or base_sz or 162)
                mlines, mth = _layout_lines_pen(bfont, title_txt, sz, 3, 0, env, cx=0, line_gap=max(6, int(round(sz * 0.08))))
                while sz > 48 and (max((ln[3] for ln in mlines), default=0) > max_mw * 0.90 or mth > 300):
                    sz = max(48, sz - 6)
                    mlines, mth = _layout_lines_pen(bfont, title_txt, sz, 3, 0, env, cx=0, line_gap=max(6, int(round(sz * 0.08))))
                mtw = max((ln[3] for ln in mlines), default=sz * 2)
                cw_m, ch_m = mtw + 140, mth + 120
                mlines, _ = _layout_lines_pen(bfont, title_txt, sz, 3, 52, env, cx=cw_m // 2, line_gap=max(6, int(round(sz * 0.08))))
                m_ops = ['magick', '-size', f'{cw_m}x{ch_m}', 'xc:none', '-gravity', 'None',
                         '-font', bfont, '-pointsize', str(sz), '-kerning', '3']
                for dx, dy, col, sw in ((16, 17, '#0B0B0D', 10), (11, 12, extrude_col, 9), (6, 6, '#0B0B0D', 9)):
                    m_ops += ['-fill', col, '-stroke', col, '-strokewidth', str(sw)]
                    for ln, px, py, _, _ in mlines:
                        if ln.strip():
                            m_ops += ['-annotate', _fmt_pen(px + dx, py + dy), esc_magick(ln)]
                for ln, px, py, _, _ in mlines:
                    if ln.strip():
                        el = esc_magick(ln)
                        m_ops += ['-fill', '#0B0B0D', '-stroke', '#0B0B0D', '-strokewidth', '9', '-annotate', _fmt_pen(px, py), el,
                                  '-stroke', 'none', '-fill', main_ink, '-annotate', _fmt_pen(px, py), el]
                m_ops += ['-background', 'none', '-virtual-pixel', 'transparent',
                          '-shear', '-7x0', '-rotate', '-2.2', '+repage', '-trim', '+repage', f'PNG32:{mast_tmp}']
                subprocess.run(m_ops, env=env, check=True)
                wh_m = subprocess.check_output(['magick', 'identify', '-format', '%w %h', mast_tmp], text=True).strip().split()
                mw, mh = int(wh_m[0]), int(wh_m[1])
                if mw > max_mw:
                    subprocess.run(['magick', mast_tmp, '-resize', f'{max_mw}x', '+repage', f'PNG32:{mast_tmp}'], check=True)
                    wh_m = subprocess.check_output(['magick', 'identify', '-format', '%w %h', mast_tmp], text=True).strip().split()
                    mw, mh = int(wh_m[0]), int(wh_m[1])
                mx = x_left_lim + (x_right_lim - x_left_lim - mw) // 2
                my = y_center - mh // 2 if rc['y_explicit'] else 292
                mx, my = _clamp_box_safe(mx, my, mw, mh)
                cmd += [mast_tmp, '-gravity', 'NorthWest', '-geometry', f'+{mx}+{my}', '-composite']
                mast_bot = my + mh
            if sub_txt:
                sb_tmp = os.path.join(tmp_dir, f'_cc_s_{os.getpid()}_{os.path.basename(out)}')
                tmps.append(sb_tmp)
                sw_b, sh_b = _draw_starburst_png(sb_tmp, sub_txt, bfont, bg_hex=burst_bg, ink_hex=burst_ink, angle=-6.0, scale=1.02, max_w=470, env=env)
                sx_b, sy_b = _clamp_box_safe(OUT_W - SAFE_LEFT - sw_b - 24, mast_bot + 6, sw_b, sh_b)
                cmd += [sb_tmp, '-gravity', 'NorthWest', '-geometry', f'+{sx_b}+{sy_b}', '-composite']
            cmd.append(f'PNG32:{out}')
            subprocess.run(cmd, env=env, check=True)
        finally:
            for tp in tmps:
                if os.path.exists(tp):
                    os.remove(tp)
        return

    if layout == 'frosted_whisper':
        # Soft translucent frosted-glass pill with delicate italic lowercase line, strictly inside safe zones.
        wfont = pick_font(fdir, str(cfg.get('font') or 'InstrumentSerif-Italic.ttf'))
        raw_t = _norm_nl(cfg.get('text', '')).strip()
        if cfg.get('uppercase') is True or cfg.get('upper') is True:
            raw_t = raw_t.upper()
        elif cfg.get('lowercase') is True:
            raw_t = raw_t.lower()
        eye_txt = eyebrow.upper() if eyebrow else ''
        pill_bg = str(cfg.get('pill_bg') or cfg.get('bg') or 'rgba(18,20,26,0.48)')
        pill_ink = str(cfg.get('ink') or cfg.get('color') or '#FFFFFF')
        max_tw = 820
        sz = int(cfg.get('size') or 50)
        lines, th = _layout_lines_pen(wfont, raw_t, sz, 1, 0, env, cx=0, line_gap=max(6, int(round(sz * 0.14))))
        while sz > 24 and (max((ln[3] for ln in lines), default=0) > max_tw or th > 260):
            sz = max(24, sz - 2)
            lines, th = _layout_lines_pen(wfont, raw_t, sz, 1, 0, env, cx=0, line_gap=max(6, int(round(sz * 0.14))))
        tw = max((ln[3] for ln in lines), default=120)
        e_sz, e_lines, eh = int(cfg.get('eyebrow_size', 18)), [], 0
        if eye_txt:
            e_sz, ek = fit_text_and_kerning(efont, eye_txt, int(cfg.get('eyebrow_size', 18)), 4, max_tw, 12, 1, env)
            e_lines, eh = _layout_lines_pen(efont, eye_txt, e_sz, ek, 0, env, cx=0)
            tw = max(tw, max((ln[3] for ln in e_lines), default=0))
        else:
            ek = 4
        gap_e = 10 if (eye_txt and raw_t) else 0
        pad_x, pad_y = 44, 24
        pw = tw + 2 * pad_x
        ph = eh + gap_e + th + 2 * pad_y
        rad = min(44, ph // 2)
        px0, py0 = _clamp_box_safe((OUT_W - pw) // 2, y_center - ph // 2, pw, ph)
        cx_p = px0 + pw // 2
        cur_y = py0 + pad_y
        # Render soft drop shadow with DstOut interior cutout so shadow never bleeds through translucent pill.
        fw_cmd = [
            'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
            '(',
            '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None',
            '-fill', 'rgba(0,0,0,0.40)',
            '-draw', f'roundrectangle {px0},{py0 + 8} {px0 + pw - 1},{py0 + ph + 7} {rad},{rad}',
            '-blur', '0x18', ')',
            '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None', '-fill', 'white',
            '-draw', f'roundrectangle {px0},{py0} {px0 + pw - 1},{py0 + ph - 1} {rad},{rad}', ')',
            '-compose', 'DstOut', '-composite',
            ')', '-compose', 'Over', '-composite',
            '-gravity', 'None', '-fill', pill_bg,
            '-stroke', 'rgba(255,255,255,0.42)', '-strokewidth', '1.4',
            '-draw', f'roundrectangle {px0},{py0} {px0 + pw - 1},{py0 + ph - 1} {rad},{rad}',
            '-fill', 'none', '-stroke', 'rgba(255,255,255,0.16)', '-strokewidth', '1.0',
            '-draw', f'roundrectangle {px0 + 1.5},{py0 + 1.5} {px0 + pw - 2.5},{py0 + ph - 2.5} {max(0, rad - 1)},{max(0, rad - 1)}',
            '-stroke', 'none',
        ]
        txt_sh: list[str] = []
        txt_fg: list[str] = []
        if eye_txt:
            el_p, _ = _layout_lines_pen(efont, eye_txt, e_sz, ek, cur_y, env, cx=cx_p)
            for ln, lpx, lpy, _, _ in el_p:
                if ln.strip():
                    el = esc_magick(ln)
                    txt_sh += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(ek),
                               '-fill', 'rgba(0,0,0,0.65)', '-annotate', _fmt_pen(lpx, lpy + 1), el]
                    txt_fg += ['-gravity', 'None', '-font', efont, '-pointsize', str(e_sz), '-kerning', str(ek),
                               '-fill', hex_to_rgba(pill_ink, 0.84, 'whisper eye'),
                               '-annotate', _fmt_pen(lpx, lpy), el]
            cur_y += eh + gap_e
        if raw_t:
            tl_p, _ = _layout_lines_pen(wfont, raw_t, sz, 1, cur_y, env, cx=cx_p, line_gap=max(6, int(round(sz * 0.14))))
            for ln, lpx, lpy, _, _ in tl_p:
                if ln.strip():
                    el = esc_magick(ln)
                    txt_sh += ['-gravity', 'None', '-font', wfont, '-pointsize', str(sz), '-kerning', '1',
                               '-fill', 'rgba(0,0,0,0.65)', '-annotate', _fmt_pen(lpx, lpy + 2), el]
                    txt_fg += ['-gravity', 'None', '-font', wfont, '-pointsize', str(sz), '-kerning', '1',
                               '-fill', pill_ink, '-annotate', _fmt_pen(lpx, lpy), el]
        if txt_sh:
            fw_cmd += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *txt_sh, '-blur', '0x3', ')', '-composite']
        fw_cmd += [*txt_fg, f'PNG32:{out}']
        subprocess.run(fw_cmd, env=env, check=True)
        return

    if layout == 'sticker_pop':
        # Bold slightly-tilted colored sticker pills per word (NO yellow!), hard dark shadow, varied fonts.
        palette = cfg.get('palette') or ['#FF2E88', '#00D1FF', '#FFF8EB', '#FF6B4A', '#C8FF00']
        ink_for = {'#FF2E88': '#FFFFFF', '#FF6B4A': '#FFFFFF', '#00D1FF': '#0B0B0D', '#FFF8EB': '#0B0B0D', '#C8FF00': '#0B0B0D'}
        font_cycle_names = cfg.get('fonts') or [
            'ArchivoBlack-Regular.ttf', 'PlayfairDisplay-BoldItalic.ttf',
            'BarlowCondensed-ExtraBold.ttf', 'Bangers-Regular.ttf',
            'Poppins-Bold.ttf', 'SpaceMono-Bold.ttf',
        ]
        tilts = (-4.5, 3.8, -3.2, 4.6, -2.5, 3.4)
        raw_t = _norm_nl(cfg.get('text', '')).strip()
        if cfg.get('uppercase') is not False and cfg.get('upper') is not False:
            raw_t = raw_t.upper()
        word_rows: list[list[str]] = []
        for para in (raw_t.split('\n') if raw_t else []):
            ws = para.split()
            if not ws:
                continue
            if len(ws) <= 2:
                word_rows.append(ws)
            else:
                for k_i in range(0, len(ws), 2):
                    word_rows.append(ws[k_i:k_i + 2])
        if not word_rows:
            word_rows = [['HELLO']]
        in_rail = (y_center + 100) >= SAFE_RIGHT_TOP
        max_w = 730 if in_rail else 840
        sz = int(cfg.get('size') or 82)
        tmp_dir = os.path.dirname(os.path.abspath(out)) or '/tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        tmps: list[str] = []
        try:
            pill_rows: list[list[tuple[str, int, int]]] = []
            wi = 0
            while sz >= 30:
                for tp in tmps:
                    if os.path.exists(tp):
                        os.remove(tp)
                tmps.clear()
                pill_rows = []
                wi = 0
                for ri, row in enumerate(word_rows):
                    pr: list[tuple[str, int, int]] = []
                    for w_txt in row:
                        bg_c = str(palette[wi % len(palette)])
                        parse_hex_rgb(bg_c, 'sticker palette')
                        r_c, g_c, b_c = parse_hex_rgb(bg_c)
                        fg_c = ink_for.get(bg_c.upper(), '#FFFFFF' if (0.299 * r_c + 0.587 * g_c + 0.114 * b_c) < 150 else '#0B0B0D')
                        wf = pick_font(fdir, str(font_cycle_names[wi % len(font_cycle_names)]))
                        ang = tilts[wi % len(tilts)]
                        bb = measure_pen_bbox(wf, w_txt, sz, 1, env=env) or (0, -sz, len(w_txt) * sz // 2, sz)
                        px_pad = max(20, int(round(sz * 0.34)))
                        py_pad = max(12, int(round(sz * 0.22)))
                        bw_p, bh_p = bb[2] + 2 * px_pad, bb[3] + 2 * py_pad
                        rad_p = min(22, bh_p // 3)
                        pp = os.path.join(tmp_dir, f'_stk_{os.getpid()}_{wi}_{os.path.basename(out)}')
                        tmps.append(pp)
                        rim = 6
                        ss_s = 2
                        bb2 = measure_pen_bbox(wf, w_txt, sz * ss_s, ss_s, env=env) or (bb[0] * ss_s, bb[1] * ss_s, bb[2] * ss_s, bb[3] * ss_s)
                        px_pad2 = max(20, int(round(sz * 0.34))) * ss_s
                        py_pad2 = max(12, int(round(sz * 0.22))) * ss_s
                        bw_p2, bh_p2 = bb2[2] + 2 * px_pad2, bb2[3] + 2 * py_pad2
                        rad_p2 = min(22 * ss_s, bh_p2 // 3)
                        rim2 = rim * ss_s
                        cw_p2, ch_p2 = bw_p2 + 2 * rim2 + 24, bh_p2 + 2 * rim2 + 24
                        ox_p = 12 + rim2
                        oy_p = 12 + rim2
                        subprocess.run([
                            'magick', '-size', f'{cw_p2}x{ch_p2}', 'xc:none', '-gravity', 'None',
                            '-fill', '#FFFFFF', '-stroke', 'none',
                            '-draw', f'roundrectangle {ox_p - rim2},{oy_p - rim2} {ox_p + bw_p2 + rim2 - 1},{oy_p + bh_p2 + rim2 - 1} {rad_p2 + rim2},{rad_p2 + rim2}',
                            '-fill', bg_c, '-stroke', '#0B0B0D', '-strokewidth', '3',
                            '-draw', f'roundrectangle {ox_p},{oy_p} {ox_p + bw_p2 - 1},{oy_p + bh_p2 - 1} {rad_p2},{rad_p2}',
                            '-stroke', 'none', '-font', wf, '-pointsize', str(sz * ss_s), '-kerning', str(ss_s),
                            '-fill', fg_c, '-annotate', _fmt_pen(ox_p + px_pad2 - bb2[0], oy_p + py_pad2 - bb2[1]), esc_magick(w_txt),
                            '-background', 'none', '-virtual-pixel', 'transparent',
                            '+distort', 'SRT', f'{ang:.1f}', '+repage',
                            '-filter', 'Lanczos', '-resize', '50%', '+repage',
                            '(', '+clone', '-background', 'rgba(0,0,0,0.88)', '-shadow', '48x8+0+6', ')',
                            '+swap', '-background', 'none', '-layers', 'merge', '+repage',
                            '-trim', '+repage', f'PNG32:{pp}',
                        ], env=env, check=True)
                        wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', pp], text=True).strip().split()
                        pr.append((pp, int(wh[0]), int(wh[1])))
                        wi += 1
                    pill_rows.append(pr)
                gap_r = 16
                gap_v = 12
                widest = max((sum(p[1] for p in r) + max(0, len(r) - 1) * gap_r for r in pill_rows), default=0)
                tot_h = sum(max(p[2] for p in r) for r in pill_rows) + max(0, len(pill_rows) - 1) * gap_v
                if widest <= max_w and tot_h <= 560:
                    break
                sz -= 6
            eye_png = ''
            ew = eh = 0
            if eyebrow:
                et = eyebrow.upper()
                ef = pick_font(fdir, 'SpaceMono-Bold.ttf')
                ebb = measure_pen_bbox(ef, et, 24, 2, env=env) or (0, -24, len(et) * 14, 24)
                ebw, ebh = ebb[2] + 34, ebb[3] + 18
                eye_png = os.path.join(tmp_dir, f'_stk_e_{os.getpid()}_{os.path.basename(out)}')
                tmps.append(eye_png)
                subprocess.run([
                    'magick', '-size', f'{ebw + 18}x{ebh + 18}', 'xc:none', '-gravity', 'None',
                    '-fill', '#0B0B0D', '-draw', f'roundrectangle 11,11 {ebw + 10},{ebh + 10} 10,10',
                    '-fill', '#FFF8EB', '-stroke', '#0B0B0D', '-strokewidth', '3',
                    '-draw', f'roundrectangle 6,6 {ebw + 5},{ebh + 5} 10,10',
                    '-stroke', 'none', '-font', ef, '-pointsize', '24', '-kerning', '2',
                    '-fill', '#0B0B0D', '-annotate', _fmt_pen(6 + 17 - ebb[0], 6 + 9 - ebb[1]), esc_magick(et),
                    '-trim', '+repage', f'PNG32:{eye_png}',
                ], env=env, check=True)
                wh_e = subprocess.check_output(['magick', 'identify', '-format', '%w %h', eye_png], text=True).strip().split()
                ew, eh = int(wh_e[0]), int(wh_e[1])
            gap_r, gap_v = 16, 12
            row_hs = [max(p[2] for p in r) for r in pill_rows]
            tot_h = (eh + 18 if eye_png else 0) + sum(row_hs) + max(0, len(row_hs) - 1) * gap_v
            y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - tot_h - 12, y_center - tot_h // 2))
            cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
            cur_y = y_top
            if eye_png:
                ex, ey = _clamp_box_safe((OUT_W - ew) // 2, cur_y, ew, eh)
                cmd += [eye_png, '-gravity', 'NorthWest', '-geometry', f'+{ex}+{ey}', '-composite']
                cur_y += eh + 18
            for pr, rh in zip(pill_rows, row_hs):
                rw = sum(p[1] for p in pr) + max(0, len(pr) - 1) * gap_r
                cx0 = max(SAFE_LEFT + 6, (OUT_W - rw) // 2)
                if (cur_y + rh) >= SAFE_RIGHT_TOP and (cx0 + rw) > (OUT_W - SAFE_RIGHT - 8):
                    cx0 = max(SAFE_LEFT + 6, OUT_W - SAFE_RIGHT - 8 - rw)
                for pp, pw_i, ph_i in pr:
                    py_i = cur_y + (rh - ph_i) // 2
                    cmd += [pp, '-gravity', 'NorthWest', '-geometry', f'+{cx0}+{py_i}', '-composite']
                    cx0 += pw_i + gap_r
                cur_y += rh + gap_v
            cmd.append(f'PNG32:{out}')
            subprocess.run(cmd, check=True)
        finally:
            for tp in tmps:
                if os.path.exists(tp):
                    os.remove(tp)
        return

    if layout == 'cinema_sprocket':
        # Translucent warm-ivory #F4EFE6 tracked InstrumentSerif-Italic + burned-orange counter + hairline (NO yellow!).
        cfont = pick_font(fdir, str(cfg.get('font') or 'InstrumentSerif-Italic.ttf'))
        mfont_c = pick_font(fdir, str(cfg.get('eyebrow_font') or 'DMMono-Medium.ttf'))
        iv_ink = str(cfg.get('ink') or cfg.get('color') or '#F4EFE6')
        if iv_ink.upper() in ('#E9C236', '#FEE172', '#ECCE16') and not cfg.get('ink') and not cfg.get('color'):
            iv_ink = '#F4EFE6'
        org_ink = str(cfg.get('eyebrow_ink') or cfg.get('accent_ink') or '#E87A3E')
        raw_t = _norm_nl(cfg.get('text', '')).strip()
        if cfg.get('uppercase') is True or cfg.get('upper') is True:
            raw_t = raw_t.upper()
        ctr = (eyebrow or str(cfg.get('counter') or 'REEL · 01A')).strip().upper()
        sub_txt = subtitle.upper() if subtitle else ''
        max_w = 720 if y_center >= SAFE_RIGHT_TOP - 80 else 840
        sz = int(cfg.get('size') or base_sz or 148)
        tk = int(cfg.get('kerning') if cfg.get('kerning') is not None else 2)
        lines, th = _layout_lines_pen(cfont, raw_t, sz, tk, 0, env, line_gap=max(6, int(round(sz * 0.10))))
        while sz > 40 and (max((ln[3] for ln in lines), default=0) > max_w or th > 380):
            sz = max(40, sz - 4)
            lines, th = _layout_lines_pen(cfont, raw_t, sz, tk, 0, env, line_gap=max(6, int(round(sz * 0.10))))
        tw = max((ln[3] for ln in lines), default=200)
        c_sz, c_k = fit_text_and_kerning(mfont_c, ctr, 24, 5, max_w, 13, 1, env)
        cb = measure_pen_bbox(mfont_c, ctr, c_sz, c_k, env=env) or (0, -c_sz, len(ctr) * 14, c_sz)
        s_sz, s_k, sh_t = 20, 6, 0
        if sub_txt:
            s_sz, s_k = fit_text_and_kerning(mfont_c, sub_txt, 20, 6, max_w, 12, 1, env)
            sh_t = (measure_pen_bbox(mfont_c, sub_txt, s_sz, s_k, env=env) or (0, -s_sz, 0, s_sz))[3]
        block_h = cb[3] + 18 + th + 24 + 2 + (20 + sh_t if sub_txt else 0)
        y_top = max(SAFE_TOP + 16, min(OUT_H - SAFE_BOTTOM - block_h - 16, y_center - block_h // 2))
        cur_y = y_top
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        sh_a_c = max(0.65, sh_a)
        sh_c = f'rgba(0,0,0,{sh_a_c:.3f})'
        # Tiny burned-orange counter + small flanking hairline ticks.
        cpx = (OUT_W - cb[2]) // 2 - cb[0]
        cpy = cur_y - cb[1]
        sh_ops += ['-gravity', 'None', '-font', mfont_c, '-pointsize', str(c_sz), '-kerning', str(c_k),
                   '-fill', sh_c, '-annotate', _fmt_pen(cpx, cpy + 2), esc_magick(ctr)]
        fg_ops += ['-gravity', 'None', '-font', mfont_c, '-pointsize', str(c_sz), '-kerning', str(c_k),
                   '-fill', org_ink, '-annotate', _fmt_pen(cpx, cpy), esc_magick(ctr)]
        cur_y += cb[3] + 18
        lines, _ = _layout_lines_pen(cfont, raw_t, sz, tk, cur_y, env, line_gap=max(6, int(round(sz * 0.10))))
        for ln, lpx, lpy, _, _ in lines:
            if ln.strip():
                el = esc_magick(ln)
                sh_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(tk),
                           '-fill', sh_c, '-annotate', _fmt_pen(lpx, lpy + 4), el]
                fg_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(tk),
                           '-fill', hex_to_rgba(iv_ink, 0.94, 'cinema ivory'), '-annotate', _fmt_pen(lpx, lpy), el]
        cur_y += th + 24
        rw = max(140, min(max_w, int(round(tw * 0.85))))
        fg_ops += ['-gravity', 'None', '+antialias', '-fill', hex_to_rgba(iv_ink, 0.55, 'cinema rule'),
                   '-draw', f'rectangle {OUT_W // 2 - rw // 2},{cur_y} {OUT_W // 2 + rw // 2},{cur_y}',
                   '-fill', org_ink, '-draw', f'rectangle {OUT_W // 2 - 18},{cur_y - 1} {OUT_W // 2 + 18},{cur_y + 1}',
                   '-antialias']
        cur_y += 22
        if sub_txt:
            slines, _ = _layout_lines_pen(mfont_c, sub_txt, s_sz, s_k, cur_y, env)
            for ln, lpx, lpy, _, _ in slines:
                if ln.strip():
                    el = esc_magick(ln)
                    sh_ops += ['-gravity', 'None', '-font', mfont_c, '-pointsize', str(s_sz), '-kerning', str(s_k),
                               '-fill', sh_c, '-annotate', _fmt_pen(lpx, lpy + 2), el]
                    fg_ops += ['-gravity', 'None', '-font', mfont_c, '-pointsize', str(s_sz), '-kerning', str(s_k),
                               '-fill', hex_to_rgba(iv_ink, 0.86, 'cinema sub'), '-annotate', _fmt_pen(lpx, lpy), el]
        _compose_text_png(out, fg_ops, sh_ops, sh_a_c, '0x10', _scrim_ops(y_top, y_top + block_h, max(scrim_alpha, 0.24)), env)
        return

    if layout == 'noir_vertical':
        # Bold rotated vertical serif along left safe rail x=72..180, y=340..1360 + crimson #D62828 bar.
        nfont = pick_font(fdir, str(cfg.get('font') or 'CormorantSC-SemiBold.ttf'))
        v_ink = str(cfg.get('ink') or cfg.get('color') or '#FFFFFF')
        bar_col = str(cfg.get('accent_ink') or accent_ink or '#D62828')
        raw_t = ' '.join(_norm_nl(cfg.get('text', '')).split()).upper()
        rot_deg = 90 if str(cfg.get('direction') or 'up').strip().lower() == 'down' else -90
        max_len = 960
        max_thick = 84
        sz = int(cfg.get('size') or 92)
        tk = int(cfg.get('kerning') if cfg.get('kerning') is not None else 10)
        bb = measure_pen_bbox(nfont, raw_t, sz, tk, env=env) or (0, -sz, len(raw_t) * sz // 2, sz)
        while sz > 28 and (bb[2] > max_len or bb[3] > max_thick):
            sz = max(28, sz - 4)
            tk = max(2, min(tk, sz // 8))
            bb = measure_pen_bbox(nfont, raw_t, sz, tk, env=env) or (0, -sz, len(raw_t) * sz // 2, sz)
        tmp_dir = os.path.dirname(os.path.abspath(out)) or '/tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        vtmp = os.path.join(tmp_dir, f'_nv_{os.getpid()}_{os.path.basename(out)}')
        try:
            subprocess.run([
                'magick', '-size', f'{bb[2] + 40}x{bb[3] + 40}', 'xc:none', '-gravity', 'None',
                '-font', nfont, '-pointsize', str(sz), '-kerning', str(tk),
                '-fill', v_ink, '-annotate', _fmt_pen(20 - bb[0], 20 - bb[1]), esc_magick(raw_t),
                '-trim', '+repage', '-rotate', str(rot_deg), '+repage', f'PNG32:{vtmp}',
            ], env=env, check=True)
            wh_v = subprocess.check_output(['magick', 'identify', '-format', '%w %h', vtmp], text=True).strip().split()
            vw, vh = int(wh_v[0]), int(wh_v[1])
            bar_x = 72
            txt_x = min(180 - vw, bar_x + 18)
            txt_x = max(bar_x + 12, txt_x)
            txt_y = max(340, min(1360 - vh, 850 - vh // 2))
            nv_sc_a = max(0.0, min(0.85, float(cfg.get('scrim', 0.46) if cfg.get('scrim') is not None else 0.46)))
            cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
            if nv_sc_a > 0:
                sw_g = min(380, txt_x + vw + 160)
                cmd += [
                    '(',
                    '(', '-size', f'1x{sw_g}', f'gradient:rgba(0,0,0,{nv_sc_a:.3f})-rgba(0,0,0,0.0)',
                    '-rotate', '-90', '-resize', f'{sw_g}x{OUT_H}!', ')',
                    '-background', 'none', '-extent', f'{OUT_W}x{OUT_H}',
                    '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel',
                    ')', '-compose', 'Over', '-composite',
                ]
            cmd += [
                '(', vtmp, '-bordercolor', 'none', '-border', '18x18',
                '-fill', '#000000', '-colorize', '100',
                '-channel', 'A', '-evaluate', 'multiply', '0.72', '+channel',
                '-blur', '0x6', ')', '-gravity', 'NorthWest', '-geometry', f'{txt_x + 3 - 18:+d}{txt_y + 3 - 18:+d}', '-composite',
                vtmp, '-gravity', 'NorthWest', '-geometry', f'+{txt_x}+{txt_y}', '-composite',
                '-gravity', 'None', '+antialias', '-fill', bar_col,
                '-draw', f'rectangle {bar_x},{txt_y} {bar_x + 4},{txt_y + vh}', '-antialias',
            ]
            if subtitle:
                s_t = subtitle.upper()
                sf = pick_font(fdir, 'CourierPrime-Regular.ttf')
                s_sz, s_k = fit_text_and_kerning(sf, s_t, int(cfg.get('subtitle_size', 22)), 4, 420, 12, 1, env)
                sb = measure_pen_bbox(sf, s_t, s_sz, s_k, env=env) or (0, -s_sz, 0, s_sz)
                sy = min(1418 - sb[3], txt_y + vh + 24)
                es_t = esc_magick(s_t)
                cmd += [
                    '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None',
                    '-font', sf, '-pointsize', str(s_sz), '-kerning', str(s_k),
                    '-stroke', 'rgba(0,0,0,0.80)', '-strokewidth', '2.0',
                    '-fill', 'rgba(0,0,0,0.88)', '-annotate', _fmt_pen(bar_x - sb[0] + 1, sy - sb[1] + 2), es_t,
                    '-blur', '0x3', ')', '-gravity', 'NorthWest', '-geometry', '+0+0', '-compose', 'Over', '-composite',
                    '-gravity', 'None', '-font', sf, '-pointsize', str(s_sz), '-kerning', str(s_k),
                    '-stroke', 'none', '-fill', 'rgba(248,248,244,0.95)', '-annotate', _fmt_pen(bar_x - sb[0], sy - sb[1]), es_t,
                ]
            cmd.append(f'PNG32:{out}')
            subprocess.run(cmd, env=env, check=True)
        finally:
            if os.path.exists(vtmp):
                os.remove(vtmp)
        return

    if layout == 'kinetic_echo':
        # 3 stacked oversized ghost-repeated typography lines in #C8FF00 lime, #FFFFFF hero, #00F0FF cyan.
        kfont = pick_font(fdir, str(cfg.get('font') or 'Anton-Regular.ttf'))
        c_top = str(cfg.get('echo_top_color') or '#C8FF00')
        c_bot = str(cfg.get('echo_bot_color') or '#00F0FF')
        c_mid = str(cfg.get('ink') or cfg.get('color') or '#FFFFFF')
        raw_t = _norm_nl(cfg.get('text', '')).strip().upper()
        eye_txt = eyebrow.upper() if eyebrow else ''
        max_w = int(cfg.get('max_w', 920))
        sz = int(cfg.get('size') or base_sz or 168)
        tk = int(cfg.get('kerning') if cfg.get('kerning') is not None else 2)
        lines, th = _layout_lines_pen(kfont, raw_t, sz, tk, 0, env, line_gap=max(6, int(round(sz * 0.08))))
        while sz > 44 and (max((ln[3] for ln in lines), default=0) > max_w or th * 2.3 > 760):
            sz = max(44, sz - 6)
            lines, th = _layout_lines_pen(kfont, raw_t, sz, tk, 0, env, line_gap=max(6, int(round(sz * 0.08))))
        dy_echo = max(44, int(round(th * 0.68)))
        dx_echo = 14
        e_sz, ek, eh, eb = 30, 3, 0, (0, 0, 0, 0)
        if eye_txt:
            e_sz, ek = fit_text_and_kerning(efont, eye_txt, 30, 3, max_w - 36, 16, 2, env)
            eb = measure_pen_bbox(efont, eye_txt, e_sz, ek, env=env) or (0, -e_sz, 0, e_sz)
            eh = eb[3] + 20
        gap_e = 26 if eye_txt else 0
        block_h = eh + gap_e + th + 2 * dy_echo
        y_top = max(SAFE_TOP + 14, min(OUT_H - SAFE_BOTTOM - block_h - 14, y_center - block_h // 2))
        cur_y = y_top
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        bg_ops: list[str] = []
        if eye_txt:
            bw_e = eb[2] + 40
            bx0 = (OUT_W - bw_e) // 2
            bg_ops += ['-gravity', 'None', '+antialias', '-fill', c_top,
                       '-draw', f'rectangle {bx0},{cur_y} {bx0 + bw_e - 1},{cur_y + eh - 1}', '-antialias',
                       '-font', efont, '-pointsize', str(e_sz), '-kerning', str(ek),
                       '-fill', '#0B0B0D', '-annotate', _fmt_pen(bx0 + 20 - eb[0], cur_y + 10 - eb[1]), esc_magick(eye_txt)]
            cur_y += eh + gap_e
        y_mid = cur_y + dy_echo
        mlines, _ = _layout_lines_pen(kfont, raw_t, sz, tk, y_mid, env, line_gap=max(6, int(round(sz * 0.08))))
        # Composite echoes in bg_ops so hero white text's dark shadow sits ABOVE the lime/cyan echoes.
        for ln, lpx, lpy, _, _ in mlines:
            if not ln.strip():
                continue
            el = esc_magick(ln)
            bg_ops += [
                '-gravity', 'None', '-font', kfont, '-pointsize', str(sz), '-kerning', str(tk),
                '-fill', hex_to_rgba(c_top, 0.34, 'echo top'),
                '-stroke', hex_to_rgba(c_top, 0.88, 'echo top'), '-strokewidth', '3',
                '-annotate', _fmt_pen(lpx - dx_echo, lpy - dy_echo), el,
                '-fill', hex_to_rgba(c_bot, 0.34, 'echo bot'),
                '-stroke', hex_to_rgba(c_bot, 0.88, 'echo bot'), '-strokewidth', '3',
                '-annotate', _fmt_pen(lpx + dx_echo, lpy + dy_echo), el,
                '-stroke', 'none',
            ]
            sh_ops += [
                '-gravity', 'None', '-font', kfont, '-pointsize', str(sz), '-kerning', str(tk),
                '-stroke', 'rgba(0,0,0,0.85)', '-strokewidth', '8',
                '-fill', 'rgba(0,0,0,0.92)', '-annotate', _fmt_pen(lpx + 5, lpy + 7), el,
                '-stroke', 'none',
            ]
        for ln, lpx, lpy, _, _ in mlines:
            if not ln.strip():
                continue
            fg_ops += [
                '-gravity', 'None', '-font', kfont, '-pointsize', str(sz), '-kerning', str(tk),
                '-fill', c_mid, '-annotate', _fmt_pen(lpx, lpy), esc_magick(ln),
            ]
        _compose_text_png(out, fg_ops, sh_ops, 0.90, '0x10', _scrim_ops(y_top, y_top + block_h, scrim_alpha), env, bg_ops=bg_ops)
        return

    # layout == 'editorial'
    rule_color = hex_to_rgba(ink, 0.70, 'title ink')
    sz, _, th, title_max_w = _fit_centered_title(tfont, text, base_sz, kern, y_center, env)
    y_title = y_center - th // 2

    eye_sz, eye_kern, eye_h = 24, 6, 0
    if eyebrow:
        eye_sz, eye_kern = fit_text_and_kerning(
            mfont, eyebrow, int(cfg.get('eyebrow_size', 24)),
            int(cfg.get('eyebrow_kerning', 6)), title_max_w, min_size=14, step=2, env=env,
        )
        eye_h = (measure_text(mfont, eyebrow, eye_sz, eye_kern, trim=True, env=env) or (0, eye_sz))[1]
    y_eye = y_title - eye_h - 22

    show_rule = bool(subtitle and cfg.get('rule', not is_end))
    y_rule = y_title + th + max(24, int(round(sz * 0.24)))
    y_sub = (y_rule + 18) if show_rule else (y_title + th + max(20, int(round(sz * 0.20))))
    sub_sz, sub_kern, sub_h = 25, 7, 0
    if subtitle:
        sub_base_sz = int(cfg.get('subtitle_size', 25))
        sub_base_kern = int(cfg.get('subtitle_kerning', 7))
        sub_lines = max(1, subtitle.count('\n') + 1)
        sub_max_w = 740 if (y_sub + sub_base_sz * sub_lines + 16) >= SAFE_RIGHT_TOP else title_max_w
        sub_sz, sub_kern = fit_text_and_kerning(
            mfont, subtitle, sub_base_sz, sub_base_kern, sub_max_w, min_size=14, step=2, env=env,
        )
        sub_h = (measure_text(mfont, subtitle, sub_sz, sub_kern, trim=True, env=env) or (0, sub_sz))[1]

    y_top = y_eye if eyebrow else y_title
    y_bot = (y_sub + sub_h) if subtitle else (y_title + th)
    _warn_title_y(text, y_top, y_bot)

    meta_sh = f'rgba(0,0,0,{min(1.0, max(sh_a, 0.55) * 1.15):.3f})'
    meta_st = f'rgba(0,0,0,{min(1.0, max(sh_a, 0.55) * 0.85):.3f})'
    shadow_ops = ['-gravity', 'North']
    meta_tight_ops = ['-gravity', 'North']
    fg_ops = ['-gravity', 'North']
    if eyebrow:
        et = esc_magick(eyebrow)
        shadow_ops += ['-font', mfont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                       '-fill', meta_sh, '-annotate', f'+0+{y_eye + 2}', et]
        meta_tight_ops += ['-font', mfont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                           '-stroke', meta_st, '-strokewidth', '1.8', '-fill', meta_sh,
                           '-annotate', f'+0+{y_eye + 1}', et, '-stroke', 'none']
        fg_ops += ['-font', mfont, '-pointsize', str(eye_sz), '-kerning', str(eye_kern),
                   '-fill', eye_ink, '-annotate', f'+0+{y_eye}', et]
    if text:
        tt = esc_magick(text)
        shadow_ops += ['-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', sh_col, '-annotate', f'+0+{y_title + 2}', tt]
        fg_ops += ['-font', tfont, '-pointsize', str(sz), '-kerning', str(kern),
                   '-fill', ink, '-annotate', f'+0+{y_title}', tt]
    if subtitle:
        st = esc_magick(subtitle)
        if show_rule:
            shadow_ops += ['-stroke', meta_sh, '-strokewidth', '2.5',
                           '-draw', f'line 495,{y_rule + 2} 585,{y_rule + 2}', '-stroke', 'none']
            meta_tight_ops += ['-stroke', meta_sh, '-strokewidth', '2.0',
                               '-draw', f'line 495,{y_rule + 1} 585,{y_rule + 1}', '-stroke', 'none']
            fg_ops += ['-stroke', rule_color, '-strokewidth', '1.5',
                       '-draw', f'line 495,{y_rule} 585,{y_rule}', '-stroke', 'none']
        shadow_ops += ['-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                       '-fill', meta_sh, '-annotate', f'+0+{y_sub + 2}', st]
        meta_tight_ops += ['-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                           '-stroke', meta_st, '-strokewidth', '1.8', '-fill', meta_sh,
                           '-annotate', f'+0+{y_sub + 1}', st, '-stroke', 'none']
        fg_ops += ['-font', mfont, '-pointsize', str(sub_sz), '-kerning', str(sub_kern),
                   '-fill', ink, '-annotate', f'+0+{y_sub}', st]
    ed_scrim = list(_scrim_ops(y_top, y_bot, scrim_alpha))
    if sh_a > 0 and len(meta_tight_ops) > 2:
        ed_scrim += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *meta_tight_ops, '-blur', '0x2.5', ')', '-composite']
    _compose_text_png(out, fg_ops, shadow_ops, sh_a, '0x10', ed_scrim, env)


def _chunk_prefixes(full: str, chunks: list[str]) -> list[str]:
    """Map progressive chunks onto exact character prefixes of `full` (preserving spaces/newlines)."""
    if not full or not chunks:
        return []
    low = full.lower()
    pos = 0
    prefixes: list[str] = []
    for ch in chunks:
        cs = str(ch).strip()
        if not cs:
            continue
        idx = low.find(cs.lower(), pos)
        if idx < 0:
            # Fallback: match ignoring whitespace for multi-word chunks spanning a newline.
            pat = r'\s*'.join(re.escape(tok) for tok in cs.lower().split())
            m = re.search(pat, low[pos:]) if pat else None
            if not m:
                die(f'word_pop chunk {ch!r} does not match remaining title text {full[pos:]!r}')
            pos = pos + m.end()
        else:
            pos = idx + len(cs)
        prefixes.append(full[:pos])
    if prefixes and prefixes[-1] != full:
        prefixes[-1] = full
    return prefixes


def render_word_pop_pngs(
    gfx_dir: str,
    cfg: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
) -> tuple[list[str], list[float]]:
    """Render progressive word_pop PNGs at exact fixed final pen origins (0px x/y shift)."""
    env = font_env(fdir)
    rc = _resolve_title_cfg(cfg, vibe, fdir, is_end=False)
    tfont, mfont, efont = rc['tfont'], rc['mfont'], rc['efont']
    ink, eye_ink = rc['ink'], rc['eyebrow_ink']
    text, eyebrow, subtitle = rc['text'], rc['eyebrow'], rc['subtitle']
    base_sz, kern, y_center = rc['base_sz'], rc['kern'], rc['y_center']
    scrim_alpha, sh_a = rc['scrim_alpha'], rc['shadow_alpha']
    sh_col = f'rgba(0,0,0,{sh_a:.3f})'
    t0, t1 = float(cfg['t0']), float(cfg['t1'])

    def _squash(s: str) -> str:
        return re.sub(r'\s+', '', s).lower()

    raw_chunks = [str(c) for c in (cfg.get('text_chunks') or []) if str(c).strip()]
    raw_times = [float(x) for x in cfg['pop_times']] if cfg.get('pop_times') is not None else None
    eye_static = False
    if raw_chunks:
        joined = _squash(''.join(raw_chunks))
        if eyebrow and joined == _squash(eyebrow + text):
            split_k = -1
            acc = ''
            target_e = _squash(eyebrow)
            for k, c in enumerate(raw_chunks, 1):
                acc += _squash(c)
                if acc == target_e:
                    split_k = k
                    break
            if split_k < 0:
                die('title.text_chunks cannot split a single chunk across eyebrow and text')
            eye_chunks, main_chunks = raw_chunks[:split_k], raw_chunks[split_k:]
        elif joined == _squash(text):
            main_chunks = raw_chunks
            if eyebrow and raw_times is not None and len(raw_times) == len(main_chunks):
                eye_chunks = []
                eye_static = True
            else:
                eye_chunks = eyebrow.split() if eyebrow else []
        else:
            die(
                f'title.text_chunks {raw_chunks!r} must concatenate to text {text!r} '
                f'(or eyebrow + text)'
            )
            eye_chunks, main_chunks = [], []
    else:
        eye_chunks = eyebrow.split() if eyebrow else []
        main_chunks = text.split() if text else []

    eye_prefs = _chunk_prefixes(eyebrow, eye_chunks)
    main_prefs = _chunk_prefixes(text, main_chunks)
    states: list[tuple[str, str, bool]] = []  # (visible_eyebrow, visible_text, show_sub)
    for ep in eye_prefs:
        states.append((ep, '', False))
    for i, mp in enumerate(main_prefs):
        states.append((eyebrow if (eyebrow and (eye_prefs or eye_static)) else '', mp, i == len(main_prefs) - 1))
    if not states:
        states.append((eyebrow, text, True))

    k_tot = len(states)
    if raw_times is not None:
        if len(raw_times) != k_tot:
            die(f'title.pop_times has {len(raw_times)} entries, expected {k_tot} for chunks {eye_chunks + main_chunks!r}')
        for i in range(k_tot - 1):
            if raw_times[i] > raw_times[i + 1]:
                die(f'title.pop_times must be non-decreasing (got {raw_times})')
        pop_times = raw_times
    else:
        span = max(0.0, (t1 - t0) * 0.60)
        pop_times = [t0 + (i * span / max(1, k_tot - 1)) for i in range(k_tot)]

    # Compute exact final pen origins once so every revealed prefix sits at its final pixel.
    sz, _, _, title_max_w = _fit_centered_title(tfont, text, base_sz, kern, y_center, env)
    _, th_tmp = _layout_lines_pen(tfont, text, sz, kern, 0, env)
    y_title = y_center - th_tmp // 2
    main_lines, th = _layout_lines_pen(tfont, text, sz, kern, y_title, env)

    is_postcard = rc['layout'] == 'postcard_stack'
    use_efont = efont if is_postcard else mfont
    gap = int(cfg.get('gap', 8 if is_postcard else 22))
    eye_sz, eye_kern, eye_lines, eye_h = 24, 6, [], 0
    if eyebrow:
        if is_postcard:
            eb = int(cfg['eyebrow_size']) if cfg.get('eyebrow_size') else max(38, min(70, int(round(sz * 0.44))))
            ek = int(cfg.get('eyebrow_kerning', -1))
            eye_sz, eye_kern = fit_text_and_kerning(use_efont, eyebrow, eb, ek, title_max_w, min_size=22, step=2, env=env)
        else:
            eye_sz, eye_kern = fit_text_and_kerning(
                use_efont, eyebrow, int(cfg.get('eyebrow_size', 24)),
                int(cfg.get('eyebrow_kerning', 6)), title_max_w, min_size=14, step=2, env=env,
            )
        _, eh_tmp = _layout_lines_pen(use_efont, eyebrow, eye_sz, eye_kern, 0, env)
        y_eye = y_title - eh_tmp - gap
        eye_lines, eye_h = _layout_lines_pen(use_efont, eyebrow, eye_sz, eye_kern, y_eye, env)
    else:
        y_eye = y_title

    sub_sz, sub_kern, sub_h = 24, 5, 0
    y_sub = y_title + th + 22
    if subtitle:
        sub_sz, sub_kern = fit_text_and_kerning(
            mfont, subtitle, int(cfg.get('subtitle_size', 24)),
            int(cfg.get('subtitle_kerning', 5)),
            740 if y_sub + 40 >= SAFE_RIGHT_TOP else title_max_w,
            min_size=14, step=2, env=env,
        )
        sub_h = (measure_text(mfont, subtitle, sub_sz, sub_kern, trim=True, env=env) or (0, sub_sz))[1]

    y_top = y_eye if eyebrow else y_title
    y_bot = (y_sub + sub_h) if subtitle else (y_title + th)
    _warn_title_y(text, y_top, y_bot)
    scrim = _scrim_ops(y_top, y_bot, scrim_alpha)

    def _emit_prefix_ops(
        vis: str,
        line_specs: list[tuple[str, int, int, int, int]],
        font: str,
        fsz: int,
        fkern: int,
        color: str,
        sh_ops: list[str],
        fg_ops: list[str],
    ) -> None:
        if not vis:
            return
        vis_lines = vis.split('\n')
        for li, vln in enumerate(vis_lines):
            if li >= len(line_specs) or not vln.strip():
                continue
            _, px, py, _, _ = line_specs[li]
            ev = esc_magick(vln)
            sh_ops += ['-gravity', 'None', '-font', font, '-pointsize', str(fsz),
                       '-kerning', str(fkern), '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), ev]
            fg_ops += ['-gravity', 'None', '-font', font, '-pointsize', str(fsz),
                       '-kerning', str(fkern), '-fill', color, '-annotate', _fmt_pen(px, py), ev]

    paths: list[str] = []
    for si, (ve, vm, show_sub) in enumerate(states):
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        _emit_prefix_ops(ve, eye_lines, use_efont, eye_sz, eye_kern, eye_ink, sh_ops, fg_ops)
        _emit_prefix_ops(vm, main_lines, tfont, sz, kern, ink, sh_ops, fg_ops)
        if show_sub and subtitle:
            st = esc_magick(subtitle)
            sh_ops += ['-gravity', 'North', '-font', mfont, '-pointsize', str(sub_sz),
                       '-kerning', str(sub_kern), '-fill', sh_col, '-annotate', f'+0+{y_sub + 2}', st]
            fg_ops += ['-gravity', 'North', '-font', mfont, '-pointsize', str(sub_sz),
                       '-kerning', str(sub_kern), '-fill', eye_ink, '-annotate', f'+0+{y_sub}', st]
        p = os.path.join(gfx_dir, f'title_pop_{si:02d}.png')
        _compose_text_png(p, fg_ops, sh_ops, sh_a, '0x6' if is_postcard else '0x10', scrim, env)
        paths.append(p)
    shutil.copyfile(paths[-1], os.path.join(gfx_dir, 'title_main.png'))
    return paths, pop_times


def render_font_cycle_pngs(
    gfx_dir: str,
    cfg: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
) -> tuple[str, list[str], str]:
    """Render static eyebrow PNG + 1 centered PNG per cycling font + optional subtitle PNG."""
    env = font_env(fdir)
    rc = _resolve_title_cfg(cfg, vibe, fdir, is_end=False)
    efont, mfont = rc['efont'], rc['mfont']
    ink, eye_ink = rc['ink'], rc['eyebrow_ink']
    text, eyebrow, subtitle = rc['text'], rc['eyebrow'], rc['subtitle']
    base_sz, kern, y_center = rc['base_sz'], rc['kern'], rc['y_center']
    scrim_alpha, sh_a = rc['scrim_alpha'], rc['shadow_alpha']
    sh_col = f'rgba(0,0,0,{sh_a:.3f})'

    raw_fonts = cfg.get('cycle_fonts') or vibe.get('cycle_fonts') or [cfg.get('font') or vibe['title_font']]
    if not isinstance(raw_fonts, list) or not raw_fonts:
        die('title.cycle_fonts must be a non-empty list of font names')
    n_lines = max(1, text.count('\n') + 1)
    max_w = 720 if (y_center + int(base_sz * 0.65 * n_lines) + 20) >= SAFE_RIGHT_TOP else 860

    def _fit_cycle_font(fp: str, cap_w: int) -> tuple[int, list[tuple[str, int, int, int, int]], int]:
        sz = fit_title_size(fp, text, base_sz, kern, max_w=cap_w, min_size=28, step=4, env=env)
        lines, th = _layout_lines_pen(fp, text, sz, kern, 0, env)
        while sz > 28:
            over = any(ln[3] > cap_w for ln in lines)
            if not over:
                for ln in text.split('\n'):
                    if ln.strip():
                        # Measure exact trimmed ink width (-trim +repage -format '%w') for swash/brush scripts.
                        tw_i = _measure_trimmed_ink_w(fp, ln, sz, kern, env=env)
                        if tw_i is not None and tw_i > cap_w:
                            over = True
                            break
            if not over:
                break
            sz = max(28, sz - (2 if sz <= 68 else 4))
            lines, th = _layout_lines_pen(fp, text, sz, kern, 0, env)
        return sz, lines, th

    font_specs: list[tuple[str, int, list[tuple[str, int, int, int, int]], int]] = []
    max_th = 0
    for fn in raw_fonts:
        fp = pick_font(fdir, str(fn))
        sz, lines, th = _fit_cycle_font(fp, max_w)
        if max_w > 720 and (y_center + th // 2 + 12) >= SAFE_RIGHT_TOP:
            max_w = 720
            sz, lines, th = _fit_cycle_font(fp, max_w)
        y_t = y_center - th // 2
        lines, th = _layout_lines_pen(fp, text, sz, kern, y_t, env)
        font_specs.append((fp, sz, lines, th))
        max_th = max(max_th, th)
    # If a later font crossed SAFE_RIGHT_TOP and lowered max_w to 720, refit any wider earlier font.
    for fi, (fp, sz, lines, th) in enumerate(font_specs):
        if any(ln[3] > max_w for ln in lines):
            sz, _, th = _fit_cycle_font(fp, max_w)
            lines, th = _layout_lines_pen(fp, text, sz, kern, y_center - th // 2, env)
            font_specs[fi] = (fp, sz, lines, th)
            max_th = max(max_th, th)

    font_pngs: list[str] = []
    scrim = _scrim_ops(y_center - max_th // 2, y_center + max_th // 2, scrim_alpha)
    for fi, (fp, sz, lines, _) in enumerate(font_specs):
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        for ln, px, py, _, _ in lines:
            if not ln.strip():
                continue
            el = esc_magick(ln)
            sh_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(sz),
                       '-kerning', str(kern), '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), el]
            fg_ops += ['-gravity', 'None', '-font', fp, '-pointsize', str(sz),
                       '-kerning', str(kern), '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        op = os.path.join(gfx_dir, f'title_cycle_{fi:02d}.png')
        _compose_text_png(op, fg_ops, sh_ops, sh_a, '0x6', scrim, env)
        font_pngs.append(op)

    eye_png = ''
    if eyebrow:
        eye_sz, eye_kern = fit_text_and_kerning(
            efont, eyebrow, int(cfg.get('eyebrow_size', 42)),
            int(cfg.get('eyebrow_kerning', 0)), max_w, min_size=20, step=2, env=env,
        )
        eye_h = (measure_text(efont, eyebrow, eye_sz, eye_kern, trim=True, env=env) or (0, eye_sz))[1]
        y_eye = y_center - max_th // 2 - eye_h - int(cfg.get('gap', 34))
        _warn_title_y(eyebrow, y_eye, y_center + max_th // 2)
        et = esc_magick(eyebrow)
        eye_png = os.path.join(gfx_dir, 'title_eyebrow.png')
        _compose_text_png(
            eye_png,
            ['-gravity', 'North', '-font', efont, '-pointsize', str(eye_sz),
             '-kerning', str(eye_kern), '-fill', eye_ink, '-annotate', f'+0+{y_eye}', et],
            ['-gravity', 'North', '-font', efont, '-pointsize', str(eye_sz),
             '-kerning', str(eye_kern), '-fill', sh_col, '-annotate', f'+0+{y_eye + 2}', et],
            sh_a, '0x6', [], env,
        )
    else:
        _warn_title_y(text, y_center - max_th // 2, y_center + max_th // 2)

    sub_png = ''
    if subtitle:
        y_sub = y_center + max_th // 2 + 28
        sub_sz, sub_kern = fit_text_and_kerning(
            mfont, subtitle, int(cfg.get('subtitle_size', 26)),
            int(cfg.get('subtitle_kerning', 4)),
            720 if y_sub + 40 >= SAFE_RIGHT_TOP else max_w,
            min_size=14, step=2, env=env,
        )
        st = esc_magick(subtitle)
        sub_png = os.path.join(gfx_dir, 'title_cycle_sub.png')
        _compose_text_png(
            sub_png,
            ['-gravity', 'North', '-font', mfont, '-pointsize', str(sub_sz),
             '-kerning', str(sub_kern), '-fill', eye_ink, '-annotate', f'+0+{y_sub}', st],
            ['-gravity', 'North', '-font', mfont, '-pointsize', str(sub_sz),
             '-kerning', str(sub_kern), '-fill', sh_col, '-annotate', f'+0+{y_sub + 2}', st],
            sh_a, '0x6', [], env,
        )
    return eye_png, font_pngs, sub_png


def render_slam_pngs(
    base_png: str,
    gfx_dir: str,
    y_center: int,
    prefix: str = 'title_slam',
    clip_x: int = 0,
    max_w: int = OUT_W,
) -> list[str]:
    """Pre-render 4 zoom-slam settle frames (2.4x -> 1.65x -> 1.22x -> 1.06x) around (540, y_center)."""
    steps = [(2.40, 9.0), (1.65, 5.0), (1.22, 2.5), (1.06, 1.0)]
    cx0 = max(0, min(OUT_W - 1, int(clip_x)))
    cw_m = max(1, min(OUT_W - cx0, int(max_w)))
    need_clip = cx0 > 0 or (cx0 + cw_m) < OUT_W
    out_paths: list[str] = []
    for i, (scale, sigma) in enumerate(steps):
        op = os.path.join(gfx_dir, f'{prefix}_{i:02d}.png')
        cmd = [
            'magick', base_png, '-virtual-pixel', 'transparent',
            '-distort', 'SRT', f'{OUT_W // 2},{y_center} {scale:.2f} 0',
            '-blur', f'0x{sigma:.1f}',
        ]
        if need_clip:
            cmd += [
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-fill', 'white',
                '-draw', f'rectangle {cx0},0 {cx0 + cw_m - 1},{OUT_H - 1}', ')',
                '-compose', 'DstIn', '-composite',
            ]
        cmd.append(f'PNG32:{op}')
        subprocess.run(cmd, check=True)
        out_paths.append(op)
    return out_paths


def render_spellout_pngs(
    gfx_dir: str,
    cfg: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
    shot_starts: list[float] | None = None,
) -> tuple[list[str], list[float]]:
    """Render pixel-locked progressive spellout_title PNGs (ghosted -> 100% per step)."""
    rc = _resolve_title_cfg(cfg, vibe, fdir, is_end=False)
    text = rc['text']
    t0, t1 = float(cfg['t0']), float(cfg['t1'])
    non_ws = [ch for ch in text if not ch.isspace()]
    n_chars = len(non_ws)
    if n_chars == 0:
        p = os.path.join(gfx_dir, 'title_spell_00.png')
        render_title_png(p, cfg, vibe, fdir, is_end=False)
        return [p], [t0]

    raw_steps = cfg.get('steps')
    raw_t_steps = cfg.get('t_steps')
    counts: list[int] = []
    times: list[float] = []

    if isinstance(raw_steps, list) and raw_steps:
        explicit_t: list[float | None] = []
        for idx, st in enumerate(raw_steps):
            if isinstance(st, dict):
                if st.get('chars') is not None:
                    counts.append(max(0, min(n_chars, int(st['chars']))))
                elif st.get('count') is not None:
                    counts.append(max(0, min(n_chars, int(st['count']))))
                elif st.get('revealed') is not None:
                    counts.append(max(0, min(n_chars, int(st['revealed']))))
                elif st.get('text') is not None:
                    counts.append(max(0, min(n_chars, sum(1 for c in str(st['text']) if not c.isspace()))))
                else:
                    counts.append(min(n_chars, idx + 1))
                tv = st.get('t0') if st.get('t0') is not None else st.get('t')
                explicit_t.append(float(tv) if tv is not None else None)
            elif isinstance(st, int):
                counts.append(max(0, min(n_chars, st)))
                explicit_t.append(None)
            else:
                counts.append(max(0, min(n_chars, sum(1 for c in str(st) if not c.isspace()))))
                explicit_t.append(None)
        if all(tv is not None for tv in explicit_t):
            times = [float(tv) for tv in explicit_t]  # type: ignore[arg-type]
        elif isinstance(raw_t_steps, list) and len(raw_t_steps) == len(counts):
            times = [float(x) for x in raw_t_steps]
        else:
            span = max(0.0, (t1 - t0) * 0.72)
            times = [t0 + i * span / max(1, len(counts) - 1) for i in range(len(counts))]
    elif isinstance(raw_t_steps, list) and raw_t_steps:
        times = [float(x) for x in raw_t_steps]
        k = len(times)
        if k == 1:
            counts = [n_chars]
        else:
            counts = [max(1, min(n_chars, int(round((i + 1) * n_chars / k)))) for i in range(k)]
            counts[-1] = n_chars
    elif bool(cfg.get('reveal_by_cuts', False)) and shot_starts:
        cuts = sorted(s for s in shot_starts if t0 - 1e-4 <= s < t1 - 1e-4)
        if not cuts or cuts[0] > t0 + 1e-3:
            cuts = [t0] + cuts
        k = min(len(cuts), n_chars)
        times = cuts[:k]
        counts = [max(1, min(n_chars, int(round((i + 1) * n_chars / k)))) for i in range(k)]
        counts[-1] = n_chars
    else:
        counts = list(range(1, n_chars + 1))
        span = max(0.0, (t1 - t0) * 0.72)
        times = [t0 + i * span / max(1, len(counts) - 1) for i in range(len(counts))]

    if counts and counts[-1] < n_chars and bool(cfg.get('ensure_full', False)):
        counts[-1] = n_chars
    for i in range(len(times) - 1):
        if times[i] > times[i + 1]:
            die(f'title.t_steps must be non-decreasing (got {times})')

    # Measure final locked font size once so every step shares identical glyph metrics.
    env = font_env(fdir)
    max_w = 740 if rc['y_center'] >= SAFE_RIGHT_TOP - 80 else 860
    ls_u = int(round(rc['kern'] * 1024))
    sz = rc['base_sz']
    probe = os.path.join(gfx_dir, '_spell_probe.png')
    try:
        while sz > 36:
            fd = _pango_esc(_pango_font_desc(rc['tfont'], sz))
            mk = (
                f"<span font_desc='{fd}' foreground='{rc['ink']}' letter_spacing='{ls_u}' "
                f"line_height='1.06'>{_pango_esc(text)}</span>"
            )
            tw, th = _render_pango_png(probe, mk, 'center', env)
            if tw <= max_w and th <= 460:
                break
            sz = max(36, sz - 4)
    finally:
        if os.path.exists(probe):
            os.remove(probe)

    paths: list[str] = []
    cache_by_cnt: dict[int, str] = {}
    for si, cnt in enumerate(counts):
        if cnt in cache_by_cnt:
            paths.append(cache_by_cnt[cnt])
            continue
        p = os.path.join(gfx_dir, f'title_spell_{si:02d}.png')
        scfg = dict(cfg, revealed=cnt, _fixed_size=sz)
        render_title_png(p, scfg, vibe, fdir, is_end=False)
        cache_by_cnt[cnt] = p
        paths.append(p)
    shutil.copyfile(paths[-1], os.path.join(gfx_dir, 'title_main.png'))
    return paths, times


def render_credits_assets(
    gfx_dir: str,
    cfg: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
) -> dict[str, Any] | None:
    """Render credits strip PNG, vertical alpha-feather mask PNG, and optional side_scrim PNG."""
    entries = cfg.get('entries') or cfg.get('lines') or cfg.get('items') or []
    if not isinstance(entries, list) or not entries:
        return None
    env = font_env(fdir)
    is_epilogue = str(vibe.get('frame') or '') == 'epilogue_matte'
    mode = str(cfg.get('mode') or ('bottom_window' if is_epilogue else 'side_rail')).strip().lower()
    if mode not in ('side_rail', 'bottom_window'):
        die(f"Unknown credits.mode {mode!r}. Options: side_rail, bottom_window")

    if mode == 'side_rail':
        win_x, win_y, win_w, win_h = 84, 280, 456, 1140  # x=84..540, y=280..1420 (wider for mobile credits)
        feather_px = int(cfg.get('feather_px', 84))
        align = str(cfg.get('align') or 'left').strip().lower()
        def_role_col, def_val_col = '#E87A48', '#F3EDE2'
        def_role_sz, def_val_sz = 19, 38
        def_scrim = True
    else:
        win_x, win_y, win_w, win_h = 140, 1090, 760, 340  # x=140..900, y=1090..1430 (strictly safe!)
        feather_px = int(cfg.get('feather_px', 54))
        align = str(cfg.get('align') or 'center').strip().lower()
        def_role_col, def_val_col = '#D4A373', '#F1EAE0'
        def_role_sz, def_val_sz = 18, 32
        def_scrim = False
    if align not in ('left', 'center', 'right'):
        align = 'left'

    role_col = str(cfg.get('role_color') or def_role_col)
    val_col = str(cfg.get('value_color') or def_val_col)
    meta_col = str(cfg.get('meta_color') or '#9E9A90')
    rule_col = str(cfg.get('rule_color') or role_col)
    parse_hex_rgb(role_col, 'credits.role_color')
    parse_hex_rgb(val_col, 'credits.value_color')
    parse_hex_rgb(meta_col, 'credits.meta_color')
    role_font = pick_font(fdir, str(cfg.get('role_font') or 'DMMono-Medium.ttf'))
    val_font = pick_font(fdir, str(cfg.get('value_font') or 'InstrumentSerif-Italic.ttf'))
    meta_font = pick_font(fdir, str(cfg.get('meta_font') or 'DMMono-Regular.ttf'))
    role_sz = int(cfg.get('role_size', def_role_sz))
    val_sz = int(cfg.get('value_size', def_val_sz))
    meta_sz = int(cfg.get('meta_size', max(12, role_sz - 2)))
    entry_gap = int(cfg.get('entry_gap', 30 if mode == 'side_rail' else 22))
    r_fd = _pango_esc(_pango_font_desc(role_font, role_sz))
    v_fd = _pango_esc(_pango_font_desc(val_font, val_sz))
    m_fd = _pango_esc(_pango_font_desc(meta_font, meta_sz))

    # Build Pango markup for the complete strip with wrapped lines and clean spacing.
    markup_blocks: list[str] = []
    for raw in entries:
        if isinstance(raw, str):
            markup_blocks.append(f"<span font_desc='{v_fd}' foreground='{val_col}'>{_pango_esc(raw)}</span>")
            continue
        if not isinstance(raw, dict):
            continue
        if raw.get('spacer') is not None:
            sp_pt = max(6, int(raw['spacer']) // 2)
            markup_blocks.append(f"<span size='{sp_pt * 1024}'> </span>")
            continue
        if raw.get('heading'):
            hd = _pango_esc(str(raw['heading']).upper())
            markup_blocks.append(
                f"<span font_desc='{r_fd}' foreground='{role_col}' letter_spacing='3072'>· {hd} ·</span>"
                if align == 'center'
                else f"<span font_desc='{r_fd}' foreground='{role_col}' letter_spacing='3072'>{hd}</span>"
            )
            continue
        role = str(raw.get('role') or '').strip()
        val = raw.get('value') if raw.get('value') is not None else (
            raw.get('values') if raw.get('values') is not None else raw.get('text')
        )
        meta = str(raw.get('meta') or '').strip()
        lines_b: list[str] = []
        if role:
            lines_b.append(
                f"<span font_desc='{r_fd}' foreground='{role_col}' letter_spacing='2048'>"
                f"{_pango_esc(role.upper())}</span>"
            )
        if val is not None:
            v_list = val if isinstance(val, list) else str(val).split('\n')
            for v_item in v_list:
                vs = str(v_item).strip()
                if vs:
                    lines_b.append(f"<span font_desc='{v_fd}' foreground='{val_col}'>{_pango_esc(vs)}</span>")
        if meta:
            lines_b.append(
                f"<span font_desc='{m_fd}' foreground='{meta_col}' letter_spacing='1536'>"
                f"{_pango_esc(meta.upper())}</span>"
            )
        if lines_b:
            markup_blocks.append('\n'.join(lines_b))
    if not markup_blocks:
        return None
    spacer_tag = f"\n<span size='{max(8, entry_gap // 2) * 1024}'> </span>\n"
    full_markup = f"<span line_height='1.12'>{spacer_tag.join(markup_blocks)}</span>"

    strip_png = os.path.join(gfx_dir, f'credits_strip_{mode}.png')
    raw_strip = os.path.join(gfx_dir, f'_credits_raw_{mode}.png')
    try:
        sw, sh = _render_pango_png(raw_strip, full_markup, align, env, width=win_w - 8)
        if align == 'center':
            # Trim slack so IM7 pango: DPI-width offset never shifts centered text off canvas center.
            bb = subprocess.check_output(['magick', raw_strip, '-format', '%@', 'info:'], text=True).strip()
            m_bb = re.match(r'^(\d+)x(\d+)\+(\d+)\+(\d+)$', bb)
            if m_bb and int(m_bb.group(1)) > 0 and int(m_bb.group(2)) > 0:
                subprocess.run(['magick', raw_strip, '-trim', '+repage', f'PNG32:{raw_strip}'], check=True)
                sw, sh = int(m_bb.group(1)), int(m_bb.group(2))
        pad_top = 12
        pad_bot = 16
        strip_h = max(32, sh + pad_top + pad_bot)
        # Ensure exact win_w width (even for clean overlay/alpha math).
        if align == 'left':
            gx = 4
        elif align == 'center':
            if mode == 'bottom_window':
                gx = max(4, min(win_w - sw - 4, (OUT_W // 2 - win_x) - sw // 2))
            else:
                gx = max(0, (win_w - sw) // 2)
        else:
            gx = max(0, win_w - sw - 4)
        cmd = ['magick', '-size', f'{win_w}x{strip_h}', 'xc:none']
        if mode == 'side_rail':
            cmd += [
                '(', raw_strip, '-bordercolor', 'none', '-border', '12x12',
                '-fill', '#000000', '-colorize', '100',
                '-channel', 'A', '-evaluate', 'multiply', '0.55', '+channel',
                '-blur', '0x3', ')', '-gravity', 'NorthWest', '-geometry', f'{gx - 12:+d}{pad_top + 2 - 12:+d}', '-composite',
            ]
        cmd += [raw_strip, '-gravity', 'NorthWest', '-geometry', f'+{gx}+{pad_top}', '-composite', f'PNG32:{strip_png}']
        subprocess.run(cmd, env=env, check=True)
    finally:
        if os.path.exists(raw_strip):
            os.remove(raw_strip)

    # Vertical alpha-feather mask (white center, smooth black fade at top/bottom feather_px).
    fp = max(4, min(win_h // 3, feather_px))
    mid_h = max(1, win_h - 2 * fp)
    mask_png = os.path.join(gfx_dir, f'credits_mask_{mode}.png')
    subprocess.run(
        [
            'magick',
            '(', '-size', f'1x{fp}', 'gradient:black-white', ')',
            '(', '-size', f'1x{mid_h}', 'xc:white', ')',
            '(', '-size', f'1x{fp}', 'gradient:white-black', ')',
            '-append', '-resize', f'{win_w}x{win_h}!',
            '-colorspace', 'Gray', '-type', 'Grayscale', f'PNG8:{mask_png}',
        ],
        check=True,
    )

    scrim_png = ''
    rule_png = ''
    use_scrim = bool(cfg.get('scrim', def_scrim))
    if use_scrim:
        sc_a = max(0.0, min(1.0, float(cfg.get('scrim_alpha', 0.78 if mode == 'side_rail' else 0.88))))
        sc_hex = str(cfg.get('scrim_color') or '#0B0D12')
        sr, sg, sb = parse_hex_rgb(sc_hex, 'credits.scrim_color')
        scrim_png = os.path.join(gfx_dir, f'credits_side_scrim_{mode}.png')
        if mode == 'side_rail':
            # Left dithered smoothstep/cosine fade from sc_a to 0.0 (no banding or visible knee; rule is separate).
            solid_w = 210
            fade_w = 480
            rest_w = OUT_W - solid_w - fade_w
            c_solid = f'rgba({sr},{sg},{sb},{sc_a:.3f})'
            c_zero = f'rgba({sr},{sg},{sb},0.0)'
            subprocess.run(
                [
                    'magick',
                    '(', '-size', f'{solid_w}x1', f'xc:{c_solid}', ')',
                    '(', '-size', f'1x{fade_w}', f'gradient:{c_solid}-{c_zero}',
                    '-channel', 'A', '-sigmoidal-contrast', '4.5x50%', '+channel', '-rotate', '-90', ')',
                    '(', '-size', f'{rest_w}x1', f'xc:{c_zero}', ')',
                    '+append', '-virtual-pixel', 'edge', '-channel', 'RGBA', '-blur', '0x56', '+channel',
                    '-resize', f'{OUT_W}x{OUT_H}!',
                    '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel',
                    f'PNG32:{scrim_png}',
                ],
                check=True,
            )
        else:
            c_solid = f'rgba({sr},{sg},{sb},{sc_a:.3f})'
            c_zero = f'rgba({sr},{sg},{sb},0.0)'
            subprocess.run(
                [
                    'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                    '(', '-size', f'{OUT_W}x{win_h + 120}', f'gradient:{c_zero}-{c_solid}', ')',
                    '-gravity', 'NorthWest', '-geometry', f'+0+{max(0, win_y - 60)}', '-composite',
                    '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel',
                    f'PNG32:{scrim_png}',
                ],
                check=True,
            )
    if mode == 'side_rail' and bool(cfg.get('rule', True)):
        # Separate vertically feathered 2px hairline at x=68..69, y=280..1419 matching mask_png taper.
        rule_png = os.path.join(gfx_dir, f'credits_rule_{mode}.png')
        rule_a = max(0.0, min(1.0, float(cfg.get('rule_alpha', 0.48))))
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '+antialias', '-fill', hex_to_rgba(rule_col, rule_a, 'credits rule'),
                '-draw', f'rectangle 68,{win_y} 69,{win_y + win_h - 1}', '-antialias',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '(', '-size', f'16x{win_h}', 'xc:white', '(', mask_png, '-resize', f'16x{win_h}!', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
                '-gravity', 'NorthWest', '-geometry', f'+61+{win_y}', '-compose', 'Over', '-composite',
                ')', '-geometry', '+0+0', '-compose', 'DstIn', '-composite', f'PNG32:{rule_png}',
            ],
            check=True,
        )

    return {
        'mode': mode,
        'strip_png': strip_png,
        'strip_h': strip_h,
        'mask_png': mask_png,
        'scrim_png': scrim_png,
        'rule_png': rule_png,
        'win_x': win_x,
        'win_y': win_y,
        'win_w': win_w,
        'win_h': win_h,
    }


def render_thesis_caption_png(
    out: str,
    cfg: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
) -> None:
    """Render lower-third left-aligned InstrumentSerif-Italic + DMMono tag strictly in x=72..860, y=1240..1420."""
    text = _norm_nl(cfg.get('text', ''))
    tag = _norm_nl(cfg.get('tag', '')).upper()
    if not text and not tag:
        subprocess.run(['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', f'PNG32:{out}'], check=True)
        return
    env = font_env(fdir)
    tfont = pick_font(fdir, str(cfg.get('font') or 'InstrumentSerif-Italic.ttf'))
    gfont = pick_font(fdir, str(cfg.get('tag_font') or 'DMMono-Regular.ttf'))
    ink = str(cfg.get('ink') or cfg.get('color') or '#F6EFE4')
    tag_ink = str(cfg.get('tag_ink') or '#E6DBC8')
    scrim_a = max(0.0, min(0.85, float(cfg.get('scrim_alpha', cfg.get('scrim', 0.32)))))
    x0 = 72
    max_w = 788  # x=72..860 (< 918 safe right!)
    y_min, y_max = 1240, min(1420, int(cfg.get('y_bottom', 1412)))
    max_h = max(60, y_max - y_min)

    g_sz, g_k, gh = 19, 4, 0
    if tag:
        g_sz, g_k = fit_text_and_kerning(gfont, tag, int(cfg.get('tag_size', 19)), 4, max_w, 12, 1, env)
        gh = (measure_pen_bbox(gfont, tag, g_sz, g_k, env=env) or (0, -g_sz, 0, g_sz))[3]
    gap = 12 if (text and tag) else 0
    sz = int(cfg.get('size', 48))
    while sz > 24:
        wlines = _wrap_text_to_width(text, tfont, sz, 0, max_w, env) if text else []
        boxes = [measure_pen_bbox(tfont, ln, sz, 0, env=env) or (0, -sz, 0, sz) for ln in wlines]
        lg = max(4, int(round(sz * 0.14)))
        th = sum(b[3] for b in boxes) + lg * max(0, len(boxes) - 1)
        if th + gap + gh <= max_h and all(b[2] <= max_w for b in boxes):
            break
        sz = max(24, sz - 2)
    wlines = _wrap_text_to_width(text, tfont, sz, 0, max_w, env) if text else []
    boxes = [measure_pen_bbox(tfont, ln, sz, 0, env=env) or (0, -sz, 0, sz) for ln in wlines]
    lg = max(4, int(round(sz * 0.14)))
    th = sum(b[3] for b in boxes) + lg * max(0, len(boxes) - 1)
    total_h = th + gap + gh
    y_top = max(y_min, y_max - total_h)

    cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
    if scrim_a > 0:
        qw, qh = OUT_W // 4, OUT_H // 4
        cmd += [
            '(', '-size', f'{qw}x{qh}', 'xc:none',
            '-fill', f'rgba(10,9,8,{scrim_a:.3f})',
            '-draw', f'ellipse {int(qw * 0.44)},{int(qh * 0.70)} {int(qw * 0.62)},{int(qh * 0.09)} 0,360',
            '-blur', '0x28', '-resize', f'{OUT_W}x{OUT_H}!', ')', '-composite',
        ]
    fg_ops, sh_ops = [], []
    cur_y = y_top
    for ln, bb in zip(wlines, boxes):
        if ln.strip():
            el = esc_magick(ln)
            sh_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz),
                       '-fill', 'rgba(0,0,0,0.55)', '-annotate', _fmt_pen(x0 - bb[0] + 1, cur_y - bb[1] + 2), el]
            fg_ops += ['-gravity', 'None', '-font', tfont, '-pointsize', str(sz),
                       '-fill', ink, '-annotate', _fmt_pen(x0 - bb[0], cur_y - bb[1]), el]
        cur_y += bb[3] + lg
    if wlines:
        cur_y -= lg
    if tag:
        cur_y += gap
        gb = measure_pen_bbox(gfont, tag, g_sz, g_k, env=env) or (0, -g_sz, 0, g_sz)
        et = esc_magick(tag)
        sh_ops += ['-gravity', 'None', '-font', gfont, '-pointsize', str(g_sz), '-kerning', str(g_k),
                   '-fill', 'rgba(0,0,0,0.55)', '-annotate', _fmt_pen(x0 - gb[0] + 1, cur_y - gb[1] + 2), et]
        fg_ops += ['-gravity', 'None', '-font', gfont, '-pointsize', str(g_sz), '-kerning', str(g_k),
                   '-fill', hex_to_rgba(tag_ink, 0.88, 'thesis tag'), '-annotate', _fmt_pen(x0 - gb[0], cur_y - gb[1]), et]
    if sh_ops:
        cmd += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *sh_ops, '-blur', '0x5', ')', '-composite']
    cmd += [*fg_ops, f'PNG32:{out}']
    subprocess.run(cmd, env=env, check=True)


def _apply_hide_ranges(
    ovs: list[tuple[str, float, float, float, float, float, str | None]],
    hide_ranges: list[Any] | None,
    hide_fade: float = 0.16,
) -> list[tuple[str, float, float, float, float, float, str | None]]:
    """Subtract [h0, h1] hide ranges from title overlays with optional quick fade out/in."""
    if not hide_ranges:
        return ovs
    cuts: list[tuple[float, float]] = []
    for hr in hide_ranges:
        if isinstance(hr, (list, tuple)) and len(hr) >= 2:
            a, b = float(hr[0]), float(hr[1])
        elif isinstance(hr, dict) and hr.get('t0') is not None and hr.get('t1') is not None:
            a, b = float(hr['t0']), float(hr['t1'])
        else:
            continue
        if b > a:
            cuts.append((a, b))
    if not cuts:
        return ovs
    cuts.sort()
    merged: list[tuple[float, float]] = []
    for a, b in cuts:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    hf = max(0.0, float(hide_fade))
    out: list[tuple[str, float, float, float, float, float, str | None]] = []
    for pp, ts, te, fi, fo, ma, en_expr in ovs:
        segs: list[tuple[float, float, float, float]] = [(ts, te, fi, fo)]
        for ha, hb in merged:
            nxt_segs: list[tuple[float, float, float, float]] = []
            for sa, sb, sfi, sfo in segs:
                if hb <= sa or ha >= sb:
                    nxt_segs.append((sa, sb, sfi, sfo))
                else:
                    if ha > sa + 1e-3:
                        nxt_segs.append((sa, ha, sfi, min(hf, (ha - sa) * 0.45)))
                    if hb < sb - 1e-3:
                        nxt_segs.append((hb, sb, min(hf, (sb - hb) * 0.45), sfo))
            segs = nxt_segs
        for sa, sb, sfi, sfo in segs:
            fa, fb = f_of(sa), f_of(sb)
            if fb <= fa:
                continue
            new_en = f'between(n,{fa},{fb - 1})' if en_expr is None else f'({en_expr})*between(n,{fa},{fb - 1})'
            out.append((pp, fa / FPS, fb / FPS, sfi, sfo, ma, new_en))
    return out


def build_title_overlays(
    gfx_dir: str,
    tc: dict[str, Any],
    vibe: dict[str, Any],
    fdir: str,
    total_dur: float,
    shot_starts: list[float] | None = None,
    extra_hide_ranges: list[tuple[float, float]] | None = None,
) -> tuple[list[tuple[str, float, float, float, float, float, str | None]], float]:
    """Build overlay tuples for edl['title'] and return (overlays, suggested_cover_t)."""
    layout = str(tc.get('layout') or vibe.get('title_layout', 'editorial')).strip()
    if layout not in TITLE_LAYOUTS:
        die(f"Unknown title layout {layout!r}. Options: {', '.join(TITLE_LAYOUTS)}")
    reveal = str(tc.get('reveal') or 'none').strip()
    if reveal not in ('none', 'word_pop'):
        die(f"Unknown title reveal {reveal!r}. Options: none, word_pop")
    anim = str(tc['anim'] if tc.get('anim') is not None else vibe.get('title_anim', 'none')).strip()
    if anim not in ('none', 'slam'):
        die(f"Unknown title anim {anim!r}. Options: none, slam")

    t0 = max(0.0, float(tc['t0']))
    t1 = min(total_dur, float(tc['t1']))
    if t1 <= t0:
        die(f'title must have t1 > t0 (got {t0}..{t1})')
    def_fade = (
        0.6 if layout == 'noir_editorial'
        else 0.45 if layout in ('editorial', 'neon_glow')
        else 0.0
    )
    fi = float(tc['fade_in']) if tc.get('fade_in') is not None else def_fade
    fo = float(tc['fade_out']) if tc.get('fade_out') is not None else def_fade
    y_center = int(tc['y']) if tc.get('y') is not None else int(vibe.get('title_y', 740))
    ovs: list[tuple[str, float, float, float, float, float, str | None]] = []

    if layout == 'font_cycle':
        if anim == 'slam':
            print('  WARN: title anim="slam" ignored on layout="font_cycle"')
        eye_png, font_pngs, sub_png = render_font_cycle_pngs(gfx_dir, tc, vibe, fdir)
        f0, f1 = f_of(t0), max(f_of(t0) + 1, f_of(t1))
        if eye_png:
            et0 = max(0.0, float(tc['eyebrow_t0'])) if tc.get('eyebrow_t0') is not None else t0
            ef0 = f_of(et0)
            if ef0 < f1:
                ovs.append((eye_png, ef0 / FPS, f1 / FPS, fi, fo, 1.0, f'between(n,{ef0},{f1 - 1})'))
        step0 = max(1.0 / FPS, float(tc.get('cycle_step', vibe.get('cycle_step', 0.25))))
        step1 = max(1.0 / FPS, float(tc.get('cycle_step_end', vibe.get('cycle_step_end', step0))))
        accel_t0 = (
            float(tc['cycle_accel_t0']) if tc.get('cycle_accel_t0') is not None
            else (t0 + 0.5 * (t1 - t0))
        )
        buckets: list[list[tuple[int, int]]] = [[] for _ in font_pngs]
        cur_f = f0
        idx = 0
        while cur_f < f1:
            cur_t = cur_f / FPS
            if cur_t < accel_t0 or step1 == step0:
                cs = step0
            else:
                u = max(0.0, min(1.0, (cur_t - accel_t0) / max(0.01, t1 - accel_t0)))
                cs = step0 + (step1 - step0) * u
            nxt_f = min(f1, cur_f + max(1, int(round(cs * FPS))))
            buckets[idx % len(font_pngs)].append((cur_f, nxt_f - 1))
            cur_f = nxt_f
            idx += 1
        for fp, spans in zip(font_pngs, buckets):
            if not spans:
                continue
            expr = '+'.join(f'between(n,{a},{b})' for a, b in spans)
            ovs.append((fp, f0 / FPS, f1 / FPS, 0.0, 0.0, 1.0, expr))
        if sub_png:
            ovs.append((sub_png, f0 / FPS, f1 / FPS, fi, fo, 1.0, f'between(n,{f0},{f1 - 1})'))
        hr_all = list(tc.get('hide_ranges') or []) + list(extra_hide_ranges or [])
        return _apply_hide_ranges(ovs, hr_all, float(tc.get('hide_fade', 0.16))), min(t1 - 0.02, t0 + min(0.10, 0.5 * (t1 - t0)))

    if layout == 'spellout_title':
        sp_pngs, sp_times = render_spellout_pngs(gfx_dir, tc, vibe, fdir, shot_starts=shot_starts)
        f_end = max(f_of(t0) + 1, f_of(t1))
        smooth_flip = bool(tc.get('smooth_flip', True))
        for i, (pp, pt) in enumerate(zip(sp_pngs, sp_times)):
            a = max(0, f_of(pt))
            b = f_of(sp_times[i + 1]) if i + 1 < len(sp_times) else f_end
            b = min(b, f_end)
            if b <= a:
                continue
            is_last = (i == len(sp_pngs) - 1)
            hold_a = a
            if smooth_flip and i > 0 and (b - a) >= 2:
                # 1-frame 50% opacity/micro-settle bridge PNG so each newly flipped letter settles over 2f cleanly.
                tr_p = os.path.join(gfx_dir, f'title_spell_tr_{i:02d}.png')
                subprocess.run([
                    'magick', sp_pngs[i - 1],
                    '(', pp, '-virtual-pixel', 'transparent', '-distort', 'SRT', f'{OUT_W // 2},{y_center} 1.008 0', ')',
                    '-define', 'compose:args=50', '-compose', 'Blend', '-composite',
                    f'PNG32:{tr_p}',
                ], check=True)
                ovs.append((tr_p, a / FPS, (a + 1) / FPS, 0.0, 0.0, 1.0, f'between(n,{a},{a})'))
                hold_a = a + 1
            if hold_a < b:
                ovs.append((pp, hold_a / FPS, b / FPS, 0.0, fo if is_last else 0.0, 1.0, f'between(n,{hold_a},{b - 1})'))
        last_pt = min(t1, max(t0, sp_times[-1]))
        hr_all = list(tc.get('hide_ranges') or []) + list(extra_hide_ranges or [])
        return _apply_hide_ranges(ovs, hr_all, float(tc.get('hide_fade', 0.16))), 0.5 * (last_pt + t1)

    tc_render = tc
    if layout == 'rewind_stack':
        bt0_raw = tc.get('bridge_scrim_t0') if tc.get('bridge_scrim_t0') is not None else tc.get('bridge_t0')
        if bt0_raw is not None:
            bt0 = max(t0, min(t1, float(bt0_raw)))
            base_sa = float(tc['scrim']) if tc.get('scrim') is not None else float(vibe.get('scrim', 0.0))
            bfi = float(tc.get('bridge_scrim_fade', 0.16))
            # Strip scrim from title_main.png so base & bridge scrims NEVER double-stack into a dark bruise.
            tc_render = dict(tc, scrim=0.0)
            if base_sa > 0 and bt0 > t0 + 1e-3:
                sp_b = os.path.join(gfx_dir, 'title_rewind_base_scrim.png')
                _compose_text_png(sp_b, [], [], 0.0, '0x4', _scrim_ops(y_center - 160, y_center + 160, base_sa, rx=460), font_env(fdir))
                ovs.append((sp_b, t0, bt0, fi, min(bfi, bt0 - t0), 1.0, None))
            if t1 > bt0:
                ba = max(0.0, min(0.85, float(tc.get('bridge_scrim_alpha', 0.28))))
                if bt0 <= t0 + 1e-3 and base_sa > 0:
                    ba = min(0.58, max(ba, base_sa))
                sp = os.path.join(gfx_dir, 'title_rewind_scrim.png')
                if y_center <= 480:
                    # Single clean soft top-feathered scrim behind upper rewind_stack lockup.
                    grad_h = min(OUT_H, max(480, y_center + 320))
                    subprocess.run([
                        'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                        '(', '-size', f'{OUT_W}x{grad_h}', f'gradient:rgba(10,10,14,{ba:.3f})-rgba(10,10,14,0.0)',
                        '-channel', 'A', '-sigmoidal-contrast', '4.0x55%', '+channel', ')',
                        '-gravity', 'North', '-compose', 'Over', '-composite',
                        '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel',
                        f'PNG32:{sp}',
                    ], check=True)
                else:
                    _compose_text_png(sp, [], [], 0.0, '0x4', _scrim_ops(y_center - 160, y_center + 160, ba, rx=460), font_env(fdir))
                ovs.append((sp, bt0, t1, bfi, fo, 1.0, None))

    if reveal == 'word_pop':
        if anim == 'slam':
            print('  WARN: title anim="slam" ignored when reveal="word_pop"')
        pop_pngs, pop_times = render_word_pop_pngs(gfx_dir, tc, vibe, fdir)
        f_end = max(f_of(t0) + 1, f_of(t1))
        for i, (pp, pt) in enumerate(zip(pop_pngs, pop_times)):
            a = max(0, f_of(pt))
            b = f_of(pop_times[i + 1]) if i + 1 < len(pop_times) else f_end
            b = min(b, f_end)
            if b <= a:
                continue
            is_last = (i == len(pop_pngs) - 1)
            ovs.append((pp, a / FPS, b / FPS, 0.0, fo if is_last else 0.0, 1.0, f'between(n,{a},{b - 1})'))
        last_pt = min(t1, max(t0, pop_times[-1]))
        hr_all = list(tc.get('hide_ranges') or []) + list(extra_hide_ranges or [])
        return _apply_hide_ranges(ovs, hr_all, float(tc.get('hide_fade', 0.16))), 0.5 * (last_pt + t1)

    tp = os.path.join(gfx_dir, 'title_main.png')
    render_title_png(tp, tc_render, vibe, fdir, is_end=False)
    if anim == 'slam':
        f0, f1 = f_of(t0), max(f_of(t0) + 1, f_of(t1))
        def_cx, def_mw = (47, 986) if str(vibe.get('frame') or '') == 'filmstrip_35mm' else (0, OUT_W)
        sl_cx = int(tc.get('clip_x', def_cx))
        sl_mw = int(tc.get('max_w', def_mw)) if tc.get('clip_x') is not None or def_cx > 0 else OUT_W
        slam_pngs = render_slam_pngs(tp, gfx_dir, y_center, clip_x=sl_cx, max_w=sl_mw)
        for i, sp in enumerate(slam_pngs):
            sf = f0 + i
            if sf < f1:
                ovs.append((sp, sf / FPS, (sf + 1) / FPS, 0.0, 0.0, 1.0, f'between(n,{sf},{sf})'))
        hold_f0 = f0 + len(slam_pngs)
        if hold_f0 < f1:
            ovs.append((tp, hold_f0 / FPS, f1 / FPS, 0.0, fo, 1.0, f'between(n,{hold_f0},{f1 - 1})'))
        hr_all = list(tc.get('hide_ranges') or []) + list(extra_hide_ranges or [])
        return _apply_hide_ranges(ovs, hr_all, float(tc.get('hide_fade', 0.16))), 0.5 * (min(t1, t0 + 0.20) + t1)

    ovs.append((tp, t0, t1, fi, fo, 1.0, None))
    hr_all = list(tc.get('hide_ranges') or []) + list(extra_hide_ranges or [])
    return _apply_hide_ranges(ovs, hr_all, float(tc.get('hide_fade', 0.16))), 0.5 * (t0 + t1)


def render_chapter_png(
    out: str,
    ch: dict[str, Any] | str,
    vibe: dict[str, Any],
    fdir: str,
    y: int | None = None,
) -> None:
    """Render a chapter/place/credit PNG32 tag clamped inside 9:16 vertical social video safe-zone margins."""
    env = font_env(fdir)
    cfg = {'text': ch} if isinstance(ch, str) else dict(ch)
    layout = str(cfg.get('layout') or vibe.get('chapter_layout', 'minimal')).strip()
    if layout not in CHAPTER_LAYOUTS:
        die(f"Unknown chapter layout {layout!r}. Options: {', '.join(CHAPTER_LAYOUTS)}")
    text = _norm_nl(cfg.get('text', ''))
    rail_edge = OUT_W - SAFE_RIGHT - 8

    if layout == 'serif_place':
        prefix = _norm_nl(cfg.get('prefix', ''))
        if cfg.get('uppercase') is not None:
            use_up = bool(cfg['uppercase'])
        elif cfg.get('upper') is not None:
            use_up = bool(cfg['upper'])
        else:
            use_up = True
        if use_up:
            text = text.upper()
        cfont = pick_font(fdir, str(cfg.get('font') or vibe.get('chapter_font') or 'Prata-Regular.ttf'))
        ink = str(cfg.get('color') or cfg.get('ink') or vibe.get('chapter_ink') or '#FEE170')
        base_sz = int(cfg.get('size', 112))
        kern = int(cfg.get('kerning', 1))
        scrim_alpha = float(cfg['scrim']) if cfg.get('scrim') is not None else 0.0
        sh_a = float(cfg['shadow']) if cfg.get('shadow') is not None else 0.28
        cy = int(y if y is not None else cfg.get('y', 620))
        if cy < SAFE_TOP:
            print(f'  WARN: chapter {text!r} y={cy} overlaps top UI safe zone ({SAFE_TOP}px); clamping to {SAFE_TOP}')
            cy = SAFE_TOP
        x_exp = int(cfg['x']) if cfg.get('x') is not None else None
        if x_exp is not None and x_exp < SAFE_LEFT:
            print(f'  WARN: chapter {text!r} x={x_exp} enters left gutter ({SAFE_LEFT}px); clamping to {SAFE_LEFT}')
            x_exp = SAFE_LEFT

        def _measure_sp(sz_v: int) -> tuple[int, int, int, int, tuple[int, int, int, int], tuple[int, int, int, int]]:
            psz = max(18, int(round(sz_v * 0.44)))
            gap_v = max(10, int(round(sz_v * 0.12))) if (prefix and text) else 0
            pb = measure_pen_bbox(cfont, prefix, psz, 0, env=env) or (0, 0, 0, 0) if prefix else (0, 0, 0, 0)
            tb = measure_pen_bbox(cfont, text, sz_v, kern, env=env) or (0, -sz_v, 0, sz_v) if text else (0, 0, 0, 0)
            top_off = int(round(sz_v * 0.04)) if (prefix and text) else 0
            tw_v = pb[2] + gap_v + tb[2]
            th_v = max(tb[3], top_off + pb[3])
            return psz, gap_v, tw_v, th_v, pb, tb

        in_rail = (cy + base_sz + 16) >= SAFE_RIGHT_TOP
        right_edge = rail_edge if in_rail else (OUT_W - SAFE_LEFT)
        max_w = (max(160, right_edge - x_exp) if x_exp is not None else (740 if in_rail else 860))
        sz = base_sz
        psz, gap_v, tw, th, pb, tb = _measure_sp(sz)
        while sz > 32 and tw > max_w:
            sz = max(32, sz - 4)
            psz, gap_v, tw, th, pb, tb = _measure_sp(sz)
        max_y = max(SAFE_TOP, OUT_H - SAFE_BOTTOM - th - 4)
        if cy > max_y:
            print(f'  WARN: chapter {text!r} y={cy} enters bottom UI safe zone (y>={OUT_H - SAFE_BOTTOM}); clamping to {max_y}')
            cy = max_y
        if not in_rail and (cy + th + 10) >= SAFE_RIGHT_TOP:
            right_edge = rail_edge
            max_w = max(160, right_edge - x_exp) if x_exp is not None else 740
            while sz > 32 and tw > max_w:
                sz = max(32, sz - 4)
                psz, gap_v, tw, th, pb, tb = _measure_sp(sz)
        x_start = (OUT_W - tw) // 2 if x_exp is None else max(SAFE_LEFT, min(right_edge - tw, x_exp))
        top_off = int(round(sz * 0.04)) if (prefix and text) else 0
        sh_col = f'rgba(0,0,0,{sh_a:.3f})'
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        if prefix:
            px, py = x_start - pb[0], cy + top_off - pb[1]
            ep = esc_magick(prefix)
            sh_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(psz),
                       '-fill', sh_col, '-annotate', _fmt_pen(px, py + 2), ep]
            fg_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(psz),
                       '-fill', ink, '-annotate', _fmt_pen(px, py), ep]
        if text:
            tx, ty = x_start + pb[2] + gap_v - tb[0], cy - tb[1]
            et = esc_magick(text)
            sh_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', sh_col, '-annotate', _fmt_pen(tx, ty + 2), et]
            fg_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(tx, ty), et]
        _compose_text_png(out, fg_ops, sh_ops, sh_a, '0x6', _scrim_ops(cy, cy + th, scrim_alpha, rx=max(220, tw // 2 + 80)), env)
        return

    if layout == 'micro_credit':
        italic = _norm_nl(cfg.get('italic', ''))
        if cfg.get('uppercase') or cfg.get('upper'):
            text = text.upper()
            italic = italic.upper()
        ufont = pick_font(fdir, str(cfg.get('font') or vibe.get('meta_font') or 'fc:Jost-Regular'))
        ifont = pick_font(fdir, str(cfg.get('italic_font') or vibe.get('meta_italic_font') or 'fc:Jost-Italic'))
        ink = str(cfg.get('color') or cfg.get('ink') or vibe.get('eyebrow_ink') or '#F5FBFE')
        base_sz = int(cfg.get('size', 28))
        kern = int(cfg.get('kerning', 3))
        is_thin_serif = 'instrumentserif' in os.path.basename(ifont).lower()
        scrim_alpha = float(cfg['scrim']) if cfg.get('scrim') is not None else 0.22
        sh_a = float(cfg['shadow']) if cfg.get('shadow') is not None else 0.62
        cy = int(y if y is not None else cfg.get('y', 295))
        if cy < SAFE_TOP:
            print(f'  WARN: chapter {text!r} y={cy} overlaps top UI ({SAFE_TOP}px); clamping to {SAFE_TOP}')
            cy = SAFE_TOP
        x_exp = int(cfg['x']) if cfg.get('x') is not None else None
        if x_exp is not None and x_exp < SAFE_LEFT:
            x_exp = SAFE_LEFT

        def _italic_sz(sz_v: int) -> int:
            # InstrumentSerif-Italic runs optically narrow & hairline-thin; bump ~1.25x for crisp parity.
            return max(20, int(round(sz_v * 1.28))) if is_thin_serif else sz_v

        def _measure_mc(sz_v: int) -> tuple[int, int, int, int, tuple[int, int, int, int], tuple[int, int, int, int]]:
            isz_v = _italic_sz(sz_v)
            gap_v = max(8, int(round(sz_v * 0.34))) if (text and italic) else 0
            b1 = measure_pen_bbox(ufont, text, sz_v, kern, env=env) or (0, 0, 0, 0) if text else (0, 0, 0, 0)
            b2 = measure_pen_bbox(ifont, italic, isz_v, max(0, kern - 1) if is_thin_serif else kern, env=env) or (0, 0, 0, 0) if italic else (0, 0, 0, 0)
            active = [b for b, s in ((b1, text), (b2, italic)) if s]
            min_dy = min((b[1] for b in active), default=0)
            max_bot = max((b[1] + b[3] for b in active), default=0)
            return gap_v, b1[2] + gap_v + b2[2], max(1, max_bot - min_dy), min_dy, b1, b2

        in_rail = (cy + base_sz + 12) >= SAFE_RIGHT_TOP
        right_edge = rail_edge if in_rail else (OUT_W - SAFE_LEFT)
        max_w = max(120, right_edge - x_exp) if x_exp is not None else (740 if in_rail else 860)
        sz = base_sz
        gap_v, tw, th, min_dy, b1, b2 = _measure_mc(sz)
        while sz > 16 and tw > max_w:
            sz = max(16, sz - 2)
            gap_v, tw, th, min_dy, b1, b2 = _measure_mc(sz)
        max_y = max(SAFE_TOP, OUT_H - SAFE_BOTTOM - th - 4)
        if cy > max_y:
            print(f'  WARN: chapter {text!r} y={cy} enters bottom UI safe zone (y>={OUT_H - SAFE_BOTTOM}); clamping to {max_y}')
            cy = max_y
        x_start = (OUT_W - tw) // 2 if x_exp is None else max(SAFE_LEFT, min(right_edge - tw, x_exp))
        pen_y = cy - min_dy
        sh_col = f'rgba(0,0,0,{sh_a:.3f})'
        sh_ops = []
        fg_ops = []
        if text:
            px1 = x_start - b1[0]
            et = esc_magick(text)
            sh_ops += ['-gravity', 'None', '-font', ufont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', sh_col, '-annotate', _fmt_pen(px1, pen_y + 2), et]
            fg_ops += ['-gravity', 'None', '-font', ufont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(px1, pen_y), et]
        if italic:
            isz = _italic_sz(sz)
            ikern = max(0, kern - 1) if is_thin_serif else kern
            px2 = x_start + b1[2] + gap_v - b2[0]
            ei = esc_magick(italic)
            sh_ops += ['-gravity', 'None', '-font', ifont, '-pointsize', str(isz), '-kerning', str(ikern),
                       '-stroke', 'rgba(0,0,0,0.65)', '-strokewidth', '1.6',
                       '-fill', sh_col, '-annotate', _fmt_pen(px2, pen_y + 2), ei, '-stroke', 'none']
            fg_ops += ['-gravity', 'None', '-font', ifont, '-pointsize', str(isz), '-kerning', str(ikern),
                       '-fill', ink, '-annotate', _fmt_pen(px2, pen_y), ei]
        _compose_text_png(out, fg_ops, sh_ops, sh_a, '0x5', _scrim_ops(cy, cy + th, scrim_alpha, rx=max(180, tw // 2 + 60)), env)
        return

    if layout == 'date_stamp':
        # Glowing retro camcorder bottom-left quartz date stamp (x=82, y=1358, strictly above y=1440).
        use_up = True if (cfg.get('uppercase') is None and cfg.get('upper') is None) else bool(
            cfg.get('uppercase') if cfg.get('uppercase') is not None else cfg.get('upper')
        )
        if use_up:
            text = text.upper()
        cfont = pick_font(fdir, str(cfg.get('font') or vibe.get('chapter_font') or 'ShareTechMono-Regular.ttf'))
        ink = str(cfg.get('color') or cfg.get('ink') or vibe.get('chapter_ink') or '#FF8C1A')
        base_sz = int(cfg.get('size', 40))
        base_kern = int(cfg.get('kerning', 2))
        x = max(SAFE_LEFT, int(cfg.get('x', 82)))
        cy = int(y if y is not None else cfg.get('y', 1358))
        if cy < SAFE_TOP:
            cy = SAFE_TOP
        max_w = max(120, rail_edge - x)
        sz, kern = fit_text_and_kerning(cfont, text, base_sz, base_kern, max_w, min_size=18, step=2, env=env)
        bb = measure_pen_bbox(cfont, text, sz, kern, env=env) or (0, -sz, 0, sz) if text else (0, 0, 0, 0)
        while sz > 18 and bb[2] > max_w:
            sz = max(18, sz - 2)
            bb = measure_pen_bbox(cfont, text, sz, kern, env=env) or (0, -sz, 0, sz)
        th = bb[3]
        max_y = max(SAFE_TOP, OUT_H - SAFE_BOTTOM - th - 4)
        if cy > max_y:
            print(f'  WARN: chapter {text!r} y={cy} enters bottom UI safe zone (y>={OUT_H - SAFE_BOTTOM}); clamping to {max_y}')
            cy = max_y
        px, py = x - bb[0], cy - bb[1]
        et = esc_magick(text)
        sh_a = float(cfg['shadow']) if cfg.get('shadow') is not None else 0.85
        glow_col = hex_to_rgba(ink, 0.48, 'date_stamp ink')
        cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
        if text:
            if sh_a > 0:
                cmd += [
                    '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None',
                    '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                    '-stroke', f'rgba(0,0,0,{max(0.0, min(1.0, max(sh_a, 0.88))):.3f})', '-strokewidth', '3.0',
                    '-fill', f'rgba(0,0,0,{max(0.0, min(1.0, sh_a)):.3f})',
                    '-annotate', _fmt_pen(px + 2, py + 2), et, '-blur', '0x2.5', ')', '-composite',
                    '-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                    '-stroke', 'rgba(0,0,0,0.88)', '-strokewidth', '2.4', '-fill', 'rgba(0,0,0,0.88)',
                    '-annotate', _fmt_pen(px, py), et, '-stroke', 'none',
                ]
            cmd += [
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None',
                '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                '-fill', glow_col, '-annotate', _fmt_pen(px, py), et, '-blur', '0x4', ')', '-composite',
                '-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                '-fill', ink, '-annotate', _fmt_pen(px, py), et,
            ]
        cmd.append(f'PNG32:{out}')
        subprocess.run(cmd, env=env, check=True)
        return

    if layout == 'zine_caption':
        # Print editorial bottom cream margin caption (x=68, y=1382, max_w=820; clears x=918 & y=1440).
        raw_pref = cfg.get('prefix')
        if raw_pref is None and cfg.get('number') is not None:
            raw_pref = f"FIG. {cfg['number']}"
        prefix = _norm_nl(raw_pref).upper()
        pfont = pick_font(fdir, str(cfg.get('prefix_font') or vibe.get('meta_font') or 'DMMono-Medium.ttf'))
        cfont = pick_font(fdir, str(cfg.get('font') or vibe.get('meta_italic_font') or 'CourierPrime-Italic.ttf'))
        p_ink = str(cfg.get('prefix_color') or cfg.get('accent_ink') or vibe.get('accent_ink') or '#B84A27')
        ink = str(cfg.get('color') or cfg.get('ink') or vibe.get('chapter_ink') or '#2A2622')
        # Align flush with frame_zine photo left edge (x=56) and use readable editorial default size.
        x = max(56, int(cfg.get('x', 56)))
        cy = int(y if y is not None else cfg.get('y', 1380))
        if cy < SAFE_TOP:
            cy = SAFE_TOP
        max_w = min(820, max(120, rail_edge - x))
        base_sz = int(cfg.get('size', 28))
        p_delta = base_sz - int(cfg.get('prefix_size', max(14, base_sz - 3)))
        p_kern = int(cfg.get('prefix_kerning', 2))
        kern = int(cfg.get('kerning', 0))

        def _measure_zc(sz_v: int) -> tuple[int, int, int, int, int, tuple[int, int, int, int], tuple[int, int, int, int]]:
            psz_v = max(12, sz_v - p_delta)
            gap_v = max(12, int(round(sz_v * 0.72))) if (prefix and text) else 0
            b1 = measure_pen_bbox(pfont, prefix, psz_v, p_kern, env=env) or (0, 0, 0, 0) if prefix else (0, 0, 0, 0)
            b2 = measure_pen_bbox(cfont, text, sz_v, kern, env=env) or (0, 0, 0, 0) if text else (0, 0, 0, 0)
            active = [b for b, s in ((b1, prefix), (b2, text)) if s]
            min_dy = min((b[1] for b in active), default=0)
            max_bot = max((b[1] + b[3] for b in active), default=0)
            return psz_v, gap_v, b1[2] + gap_v + b2[2], max(1, max_bot - min_dy), min_dy, b1, b2

        sz = base_sz
        psz, gap_v, tw, th, min_dy, b1, b2 = _measure_zc(sz)
        while sz > 12 and tw > max_w:
            sz -= 1
            psz, gap_v, tw, th, min_dy, b1, b2 = _measure_zc(sz)
        max_y = max(SAFE_TOP, OUT_H - SAFE_BOTTOM - th - 4)
        if cy > max_y:
            print(f'  WARN: chapter {text!r} y={cy} enters bottom UI safe zone (y>={OUT_H - SAFE_BOTTOM}); clamping to {max_y}')
            cy = max_y
        pen_y = cy - min_dy
        sh_a = float(cfg['shadow']) if cfg.get('shadow') is not None else 0.0
        sh_col = f'rgba(0,0,0,{max(0.0, min(1.0, sh_a)):.3f})'
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        if prefix:
            px1 = x - b1[0]
            ep = esc_magick(prefix)
            if sh_a > 0:
                sh_ops += ['-gravity', 'None', '-font', pfont, '-pointsize', str(psz), '-kerning', str(p_kern),
                           '-fill', sh_col, '-annotate', _fmt_pen(px1, pen_y + 1), ep]
            fg_ops += ['-gravity', 'None', '-font', pfont, '-pointsize', str(psz), '-kerning', str(p_kern),
                       '-fill', p_ink, '-annotate', _fmt_pen(px1, pen_y), ep]
        if text:
            px2 = x + b1[2] + gap_v - b2[0]
            et = esc_magick(text)
            if sh_a > 0:
                sh_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', sh_col, '-annotate', _fmt_pen(px2, pen_y + 1), et]
            fg_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(px2, pen_y), et]
        _compose_text_png(out, fg_ops, sh_ops, sh_a, '0x3', [], env)
        return

    if layout in ('stencil_callout', 'sticker_pop', 'frosted_whisper', 'noir_vertical', 'kinetic_echo'):
        sc_cfg = dict(cfg, layout=layout)
        if y is not None:
            sc_cfg['y'] = int(y)
        if layout == 'stencil_callout' and sc_cfg.get('uppercase') is None and sc_cfg.get('upper') is None:
            sc_cfg['uppercase'] = True
        render_title_png(out, sc_cfg, vibe, fdir, is_end=False)
        return

    if layout == 'postage_stamp':
        # Scalloped-edge pastel-cream/coral vintage postage-stamp badge (2x supersampled +distort SRT, zero glyph collision).
        bg_c = str(cfg.get('bg') or '#FAF3E3')
        acc_c = str(cfg.get('accent_ink') or cfg.get('color') or '#E06D53')
        ink_c = str(cfg.get('ink') or '#2A2622')
        parse_hex_rgb(bg_c, 'postage_stamp bg')
        parse_hex_rgb(acc_c, 'postage_stamp accent')
        parse_hex_rgb(ink_c, 'postage_stamp ink')
        mfont_p = pick_font(fdir, str(cfg.get('font') or 'DMMono-Medium.ttf'))
        sfont_p = pick_font(fdir, str(cfg.get('serif_font') or 'PlayfairDisplay-BoldItalic.ttf'))
        eye_t = _norm_nl(cfg.get('eyebrow') or 'AIR MAIL').strip().upper()
        main_t = (text or "NOV '26").strip().upper()
        sub_t = _norm_nl(cfg.get('subtitle') or cfg.get('code') or '01¢').strip().upper()
        ang = float(cfg.get('angle', -4.5))
        sc_u = max(0.6, min(2.4, float(cfg.get('scale', 1.0))))
        if cfg.get('size') is not None:
            sc_u *= max(12, min(48, int(cfg['size']))) / 22.0
        ss_p = 2
        f_mult = sc_u * ss_p
        e_pt = max(10, int(round(16 * f_mult)))
        m_pt = max(14, int(round(24 * f_mult)))
        s_pt = max(12, int(round(21 * f_mult)))
        eb = measure_pen_bbox(mfont_p, eye_t, e_pt, max(1, int(round(3 * f_mult))), env=env) or (0, -e_pt, 80 * ss_p, e_pt)
        mb = measure_pen_bbox(mfont_p, main_t, m_pt, max(1, int(round(2 * f_mult))), env=env) or (0, -m_pt, 140 * ss_p, m_pt)
        sb = measure_pen_bbox(sfont_p, sub_t, s_pt, 0, env=env) or (0, -s_pt, 42 * ss_p, s_pt)
        pad_x = int(round(44 * f_mult))
        pad_top = int(round(34 * f_mult))
        gap_er = int(round(11 * f_mult))
        rule_h = max(2, int(round(2 * f_mult)))
        gap_rm = int(round(16 * f_mult))
        gap_ms = int(round(18 * f_mult))
        pad_bot = int(round(32 * f_mult))
        sw_s = max(int(round(216 * f_mult)), min(int(round(520 * f_mult)), max(eb[2], mb[2], sb[2]) + 2 * pad_x))
        sh_s = pad_top + eb[3] + gap_er + rule_h + gap_rm + mb[3] + gap_ms + sb[3] + pad_bot
        y_eye = pad_top - eb[1]
        y_rule = pad_top + eb[3] + gap_er
        y_main = y_rule + rule_h + gap_rm - mb[1]
        y_sub = y_rule + rule_h + gap_rm + mb[3] + gap_ms - sb[1]
        tmp_dir = os.path.dirname(os.path.abspath(out)) or '/tmp'
        os.makedirs(tmp_dir, exist_ok=True)
        stmp = os.path.join(tmp_dir, f'_ps_{os.getpid()}_{os.path.basename(out)}')
        try:
            hole_r = max(3.0, 6.0 * f_mult)
            step_h = max(10, int(round(18 * f_mult)))
            b1 = max(6, int(round(14 * f_mult)))
            b2 = max(10, int(round(20 * f_mult)))
            r_in = max(16, int(round(34 * f_mult)))
            holes: list[str] = []
            for hx in range(step_h // 2, sw_s, step_h):
                holes += ['-draw', f'circle {hx},0 {hx + hole_r:.1f},0',
                          '-draw', f'circle {hx},{sh_s} {hx + hole_r:.1f},{sh_s}']
            for hy in range(step_h // 2, sh_s, step_h):
                holes += ['-draw', f'circle 0,{hy} 0,{hy + hole_r:.1f}',
                          '-draw', f'circle {sw_s},{hy} {sw_s},{hy + hole_r:.1f}']
            subprocess.run([
                'magick', '-size', f'{sw_s}x{sh_s}', f'xc:{bg_c}', '-alpha', 'set',
                '(', '-size', f'{sw_s}x{sh_s}', 'xc:none', '-fill', 'white', *holes, ')',
                '-compose', 'DstOut', '-composite',
                '-compose', 'Over', '-fill', 'none',
                '-stroke', acc_c, '-strokewidth', f'{3.0 * f_mult:.1f}',
                '-draw', f'rectangle {b1},{b1} {sw_s - b1 - 1},{sh_s - b1 - 1}',
                '-strokewidth', f'{1.1 * f_mult:.1f}',
                '-draw', f'rectangle {b2},{b2} {sw_s - b2 - 1},{sh_s - b2 - 1}',
                '-stroke', 'none', '-gravity', 'None',
                '-font', mfont_p, '-pointsize', str(e_pt), '-kerning', str(max(1, int(round(3 * f_mult)))), '-fill', acc_c,
                '-annotate', _fmt_pen((sw_s - eb[2]) // 2 - eb[0], y_eye), esc_magick(eye_t),
                '-fill', hex_to_rgba(acc_c, 0.55, 'stamp rule'),
                '-draw', f'rectangle {r_in},{y_rule} {sw_s - r_in},{y_rule + rule_h - 1}',
                '-font', mfont_p, '-pointsize', str(m_pt), '-kerning', str(max(1, int(round(2 * f_mult)))), '-fill', ink_c,
                '-annotate', _fmt_pen((sw_s - mb[2]) // 2 - mb[0], y_main), esc_magick(main_t),
                '-font', sfont_p, '-pointsize', str(s_pt), '-kerning', '0', '-fill', acc_c,
                '-annotate', _fmt_pen((sw_s - sb[2]) // 2 - sb[0], y_sub), esc_magick(sub_t),
                '-background', 'none', '-virtual-pixel', 'transparent',
                '+distort', 'SRT', f'{ang:.2f}', '+repage',
                '-filter', 'Lanczos', '-resize', '50%', '+repage',
                '(', '+clone', '-background', 'rgba(0,0,0,0.88)', '-shadow', '48x3+1+2', ')',
                '+swap', '(', '+clone', '-background', 'rgba(0,0,0,0.75)', '-shadow', '30x12+2+7', ')',
                '+swap', '-background', 'none', '-layers', 'merge', '+repage',
                f'PNG32:{stmp}',
            ], env=env, check=True)
            wh_s = subprocess.check_output(['magick', 'identify', '-format', '%w %h', stmp], text=True).strip().split()
            rw_s, rh_s = int(wh_s[0]), int(wh_s[1])
            pos = str(cfg.get('pos') or 'top_right').strip().lower()
            def_x = 76 if pos == 'top_left' else (OUT_W - SAFE_LEFT - rw_s - 12)
            def_y = 290
            px = int(cfg['x']) if cfg.get('x') is not None else def_x
            py = int(y if y is not None else cfg.get('y', def_y))
            px, py = _clamp_box_safe(px, py, rw_s, rh_s)
            subprocess.run([
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                stmp, '-gravity', 'NorthWest', '-geometry', f'+{px}+{py}', '-composite',
                f'PNG32:{out}',
            ], check=True)
        finally:
            if os.path.exists(stmp):
                os.remove(stmp)
        return

    if layout == 'ff_badge':
        # Tiny crisp analog-tape 'FF >> 2x' OSD indicator inside top safe zone.
        vfont = pick_font(fdir, str(cfg.get('font') or 'VT323-Regular.ttf'))
        ink_f = str(cfg.get('ink') or cfg.get('color') or '#F6F5EE')
        acc_f = str(cfg.get('accent_ink') or '#FF8C1A')
        lbl = (text or 'FF 2x').strip().upper().replace('>>', '').strip()
        parts_f = lbl.split(None, 1)
        left_t = parts_f[0] if parts_f else 'FF'
        right_t = parts_f[1] if len(parts_f) > 1 else ''
        fsz = int(cfg.get('size', 44))
        lb = measure_pen_bbox(vfont, left_t, fsz, 2, env=env) or (0, -26, 42, 26)
        rb = measure_pen_bbox(vfont, right_t, fsz, 2, env=env) or (0, -26, 0, 26) if right_t else (0, 0, 0, 0)
        tri_h = max(14, int(round(lb[3] * 0.78)))
        tri_w = max(12, int(round(tri_h * 0.75)))
        chev_w = tri_w * 2 + 4
        bw_f = lb[2] + 12 + chev_w + (12 + rb[2] if right_t else 0) + 28
        bh_f = max(lb[3], rb[3], tri_h) + 18
        px = int(cfg['x']) if cfg.get('x') is not None else 82
        py = int(y if y is not None else cfg.get('y', 348))
        px, py = _clamp_box_safe(px, py, bw_f, bh_f)
        mid_y = py + bh_f // 2
        tx0 = px + 14 + lb[2] + 12
        ty0, ty1 = mid_y - tri_h // 2, mid_y + tri_h // 2
        cmd = [
            'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None',
            '-fill', 'rgba(10,12,16,0.82)', '-stroke', 'rgba(246,245,238,0.42)', '-strokewidth', '1.5',
            '-draw', f'roundrectangle {px},{py} {px + bw_f - 1},{py + bh_f - 1} 6,6',
            '-stroke', 'none', '-font', vfont, '-pointsize', str(fsz), '-kerning', '2',
            '-fill', 'rgba(0,0,0,0.85)', '-annotate', _fmt_pen(px + 14 - lb[0] + 2, mid_y - lb[3] // 2 - lb[1] + 2), esc_magick(left_t),
            '-fill', ink_f, '-annotate', _fmt_pen(px + 14 - lb[0], mid_y - lb[3] // 2 - lb[1]), esc_magick(left_t),
            '+antialias', '-fill', acc_f,
            '-draw', f'polygon {tx0},{ty0} {tx0 + tri_w},{mid_y} {tx0},{ty1}',
            '-draw', f'polygon {tx0 + tri_w + 4},{ty0} {tx0 + chev_w},{mid_y} {tx0 + tri_w + 4},{ty1}',
            '-antialias',
        ]
        if right_t:
            rx_t = tx0 + chev_w + 12 - rb[0]
            cmd += ['-fill', acc_f, '-annotate', _fmt_pen(rx_t, mid_y - rb[3] // 2 - rb[1]), esc_magick(right_t)]
        cmd.append(f'PNG32:{out}')
        subprocess.run(cmd, env=env, check=True)
        return

    if layout == 'kinetic_stamp':
        # Massive brief punch word (Anton-Regular, max_w=720, centered y=920, crisp dark shadow).
        use_up = True if (cfg.get('uppercase') is None and cfg.get('upper') is None) else bool(
            cfg.get('uppercase') if cfg.get('uppercase') is not None else cfg.get('upper')
        )
        if use_up:
            text = text.upper()
        cfont = pick_font(fdir, str(cfg.get('font') or vibe.get('chapter_font') or 'Anton-Regular.ttf'))
        ink = str(cfg.get('color') or cfg.get('ink') or vibe.get('chapter_ink') or '#FFFFFF')
        base_sz = int(cfg.get('size', 185))
        kern = int(cfg.get('kerning', 1))
        y_center = int(y if y is not None else cfg.get('y', 920))
        max_w = 720
        max_h = OUT_H - SAFE_BOTTOM - SAFE_TOP - 40
        sz = base_sz
        lines, th = _layout_lines_pen(cfont, text, sz, kern, 0, env, line_gap=max(8, int(round(sz * 0.14))))
        while sz > 44 and (any(ln[3] > max_w for ln in lines) or th > max_h):
            sz = max(44, sz - 4)
            lines, th = _layout_lines_pen(cfont, text, sz, kern, 0, env, line_gap=max(8, int(round(sz * 0.14))))
        y_top = max(SAFE_TOP + 12, min(OUT_H - SAFE_BOTTOM - th - 12, y_center - th // 2))
        lines, th = _layout_lines_pen(cfont, text, sz, kern, y_top, env, line_gap=max(8, int(round(sz * 0.14))))
        sh_a = float(cfg['shadow']) if cfg.get('shadow') is not None else 0.80
        sh_col = f'rgba(0,0,0,{max(0.0, min(1.0, sh_a)):.3f})'
        sh_ops = []
        fg_ops = []
        for ln, px, py, _, _ in lines:
            if not ln.strip():
                continue
            el = esc_magick(ln)
            if sh_a > 0:
                sh_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                           '-fill', sh_col, '-annotate', _fmt_pen(px + 6, py + 8), el]
            fg_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                       '-fill', ink, '-annotate', _fmt_pen(px, py), el]
        ks_scrim_a = float(cfg['scrim']) if cfg.get('scrim') is not None else 0.24
        ks_scrim = _scrim_ops(y_top, y_top + th, ks_scrim_a, rx=420) if ks_scrim_a > 0 else []
        if sh_a > 0:
            for ln, px, py, _, _ in lines:
                if ln.strip():
                    sh_ops += ['-gravity', 'None', '-font', cfont, '-pointsize', str(sz), '-kerning', str(kern),
                               '-stroke', 'rgba(0,0,0,0.82)', '-strokewidth', '6', '-fill', sh_col,
                               '-annotate', _fmt_pen(px, py), esc_magick(ln), '-stroke', 'none']
        _compose_text_png(out, fg_ops, sh_ops, sh_a, '0x9', ks_scrim, env)
        return

    # layout == 'minimal'
    if cfg.get('uppercase') or cfg.get('upper'):
        text = text.upper()
    mfont = pick_font(fdir, str(cfg.get('font') or vibe['meta_font']))
    ink = str(cfg.get('color') or cfg.get('ink') or vibe.get('chapter_ink') or vibe['ink'])
    rule_color = hex_to_rgba(ink, 0.75, 'chapter ink')
    show_rule = bool(cfg.get('rule', True))
    base_sz = int(cfg.get('size', 30))
    base_kern = int(cfg.get('kerning', 5))
    scrim_alpha = (
        float(cfg['scrim']) if cfg.get('scrim') is not None
        else float(vibe.get('chapter_scrim', 0.30))
    )

    x = int(cfg.get('x', 74))
    max_x = OUT_W - SAFE_RIGHT - 160
    if x < SAFE_LEFT:
        print(f'  WARN: chapter {text!r} x={x} enters left gutter ({SAFE_LEFT}px); clamping to {SAFE_LEFT}')
        x = SAFE_LEFT
    elif x > max_x:
        print(f'  WARN: chapter {text!r} x={x} too close to right rail; clamping to {max_x}')
        x = max_x

    cy = int(y if y is not None else cfg.get('y', 292))
    if cy < SAFE_TOP:
        print(f'  WARN: chapter {text!r} y={cy} overlaps top UI safe zone ({SAFE_TOP}px); clamping to {SAFE_TOP}')
        cy = SAFE_TOP

    n_lines = max(1, text.count('\n') + 1)
    right_edge = rail_edge if (cy + base_sz * n_lines + 30) >= SAFE_RIGHT_TOP else (OUT_W - SAFE_LEFT)
    max_w = max(120, right_edge - x)
    sz, kern = fit_text_and_kerning(mfont, text, base_sz, base_kern, max_w, min_size=16, step=2, env=env)
    wh = measure_text(mfont, text, sz, kern, trim=True, env=env)
    tw, th = wh if wh else (min(max_w, len(text) * 20), sz * n_lines)
    rule_off = th + 22
    total_h = (rule_off + 2) if show_rule else th

    max_y = max(SAFE_TOP, OUT_H - SAFE_BOTTOM - total_h - 4)
    if cy > max_y:
        print(
            f'  WARN: chapter {text!r} y={cy} enters bottom UI safe zone '
            f'(y>={OUT_H - SAFE_BOTTOM}); clamping to {max_y}'
        )
        cy = max_y

    if (cy + total_h) >= SAFE_RIGHT_TOP and right_edge > rail_edge:
        right_edge = rail_edge
        max_w = max(120, right_edge - x)
        sz, kern = fit_text_and_kerning(mfont, text, base_sz, base_kern, max_w, min_size=16, step=2, env=env)
        wh = measure_text(mfont, text, sz, kern, trim=True, env=env)
        tw, th = wh if wh else (min(max_w, len(text) * 20), sz * n_lines)
        rule_off = th + 22
        total_h = (rule_off + 2) if show_rule else th

    et = esc_magick(text)
    cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
    use_pill = bool(cfg.get('pill', False))
    if use_pill:
        px0, py0 = x - 18, cy - 10
        px1, py1 = min(OUT_W - SAFE_RIGHT - 8 if (cy + total_h) >= SAFE_RIGHT_TOP else OUT_W - SAFE_LEFT - 8, x + tw + 18), cy + total_h + 12
        p_bg = str(cfg.get('pill_bg') or 'rgba(10,12,16,0.58)')
        cmd += [
            '-gravity', 'None', '-fill', p_bg,
            '-stroke', 'rgba(255,255,255,0.20)', '-strokewidth', '1',
            '-draw', f'roundrectangle {px0},{py0} {px1},{py1} 8,8', '-stroke', 'none',
        ]
    elif scrim_alpha > 0:
        # Tight soft feathered edge scrim (replaces blurry 0x52 dirty smudge oval).
        rx_s = max(180, min(max_w // 2 + 110, tw // 2 + 95))
        cmd += _scrim_ops(cy - 10, cy + total_h + 10, min(0.55, scrim_alpha), rx=rx_s, cx=x + tw / 2.0, sigma=24.0)
    cmd += [
        '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'NorthWest',
        '-font', mfont, '-pointsize', str(sz), '-kerning', str(kern),
        '-stroke', 'rgba(0,0,0,0.82)', '-strokewidth', '2.0',
        '-fill', 'rgba(0,0,0,0.88)', '-annotate', f'+{x + 1}+{cy + 1}', et, '-stroke', 'none',
        '-blur', '0x2.2', ')', '-composite',
        '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'NorthWest',
        '-font', mfont, '-pointsize', str(sz), '-kerning', str(kern),
        '-fill', 'rgba(0,0,0,0.68)', '-annotate', f'+{x + 2}+{cy + 4}', et,
        '-blur', '0x10', ')', '-composite',
        '-gravity', 'NorthWest',
        '-font', mfont, '-pointsize', str(sz), '-kerning', str(kern),
        '-fill', ink, '-annotate', f'+{x}+{cy}', et,
    ]
    if show_rule:
        cmd += [
            '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-gravity', 'None',
            '-stroke', 'rgba(0,0,0,0.82)', '-strokewidth', '3.5',
            '-draw', f'line {x},{cy + rule_off + 2} {x + 74},{cy + rule_off + 2}',
            '-blur', '0x2.5', ')', '-composite',
            '-gravity', 'None', '-stroke', rule_color, '-strokewidth', '2',
            '-draw', f'line {x},{cy + rule_off} {x + 74},{cy + rule_off}', '-stroke', 'none',
        ]
    cmd.append(f'PNG32:{out}')
    subprocess.run(cmd, env=env, check=True)


def render_flash_png(out: str, color_name: str, seed: int = 98) -> None:
    """Render a flash, analog film-burn, or feathered edge light-leak PNG32 overlay."""
    if color_name not in FLASH_COLORS:
        die(f"Unknown flash color {color_name!r}. Options: {', '.join(FLASH_COLORS)}")
    qw, qh = OUT_W // 4, OUT_H // 4
    if color_name == 'burn_amber':
        subprocess.run(
            [
                'magick', '-size', f'{qw}x{qh}', 'xc:#BF2200',
                '-fill', '#E14400', '-draw', 'ellipse 150,240 200,260 0,360',
                '-fill', '#F6A800', '-draw', 'ellipse 115,215 155,200 0,360',
                '-fill', '#F6E001', '-draw', 'ellipse 95,195 115,145 0,360',
                '-fill', '#F6EB78', '-draw', 'ellipse 80,185 75,95 0,360',
                '-blur', '0x38', '-resize', f'{OUT_W}x{OUT_H}!',
                '-alpha', 'set', f'PNG32:{out}',
            ],
            check=True,
        )
        return
    if color_name == 'burn_red':
        subprocess.run(
            [
                'magick', '-size', f'{qw}x{qh}', 'xc:#140201',
                '-fill', '#8A0C02', '-draw', 'ellipse 140,250 220,270 0,360',
                '-fill', '#BA1403', '-draw', 'ellipse 175,230 175,220 0,360',
                '-fill', '#E03A08', '-draw', 'ellipse 215,210 95,135 0,360',
                '-blur', '0x38', '-resize', f'{OUT_W}x{OUT_H}!',
                '-alpha', 'set', f'PNG32:{out}',
            ],
            check=True,
        )
        return
    if color_name == 'light_leak':
        subprocess.run(
            [
                'magick', '-size', f'{qw}x{qh}', 'xc:none',
                '-fill', 'rgba(232,50,26,0.78)', '-draw', 'ellipse 264,240 62,240 0,360',
                '-fill', 'rgba(255,122,47,0.62)', '-draw', 'ellipse 268,215 38,160 0,360',
                '-fill', 'rgba(255,212,120,0.40)', '-draw', 'ellipse 270,200 18,95 0,360',
                '-fill', 'rgba(225,58,36,0.28)', '-draw', 'ellipse 210,255 110,30 0,360',
                '-blur', '0x30', '-resize', f'{OUT_W}x{OUT_H}!',
                f'PNG32:{out}',
            ],
            check=True,
        )
        return
    if color_name == 'tape_static':
        # Seeded horizontal analog tape-tracking snow burst with subtle RGB fringe bands.
        rng_ts = random.Random(int(seed))
        b1 = rng_ts.randint(60, 170)
        b2 = rng_ts.randint(250, 390)
        b3 = rng_ts.randint(150, 260)
        b4 = rng_ts.randint(330, 440)
        subprocess.run(
            [
                'magick', '-seed', str(int(seed)), '-size', f'{qw}x{qh}', 'xc:#585A5E',
                '-attenuate', '2.1', '+noise', 'Gaussian',
                '-colorspace', 'Gray', '-virtual-pixel', 'tile', '-motion-blur', '0x7+0',
                '-brightness-contrast', '6x48',
                '-colorspace', 'sRGB',
                '-fill', 'rgba(245,248,252,0.72)', '-draw', f'rectangle 0,{b1} 269,{b1 + rng_ts.randint(4, 8)}',
                '-fill', 'rgba(240,244,248,0.60)', '-draw', f'rectangle 0,{b2} 269,{b2 + rng_ts.randint(3, 6)}',
                '-fill', 'rgba(20,22,26,0.68)', '-draw', f'rectangle 0,{b1 + 8} 269,{b1 + 12}',
                '-fill', 'rgba(0,220,255,0.22)', '-draw', f'rectangle 0,{b3} 269,{b3 + 3}',
                '-fill', 'rgba(255,70,180,0.20)', '-draw', f'rectangle 0,{b4} 269,{b4 + 3}',
                '-resize', f'{OUT_W}x{OUT_H}!', '-alpha', 'set',
                f'PNG32:{out}',
            ],
            check=True,
        )
        return
    c1, c2 = FLASH_COLORS[color_name]
    subprocess.run(
        ['magick', '-size', f'{OUT_W}x{OUT_H}', f'gradient:{c1}-{c2}',
         '-alpha', 'set', f'PNG32:{out}'],
        check=True,
    )


def render_scanlines_png(out: str) -> None:
    """Render a reusable 1080x1920 CRT scanline PNG32 (1 dark line every 4px, scaled by alpha)."""
    subprocess.run(
        [
            'magick', '-size', '1x4', 'xc:none',
            '-fill', 'rgba(0,0,0,1.0)', '-draw', 'point 0,0',
            '-fill', 'rgba(0,0,0,0.20)', '-draw', 'point 0,1',
            '-write', 'mpr:sl', '+delete',
            '-size', f'{OUT_W}x{OUT_H}', 'tile:mpr:sl',
            f'PNG32:{out}',
        ],
        check=True,
    )


def _matte_grain_ops(w: int, h: int, bg_c: str, grain_amt: float = 0.022, seed: int = 17) -> list[str]:
    """Generate a subtle 1x monochrome-grained opaque matte layer (avoids dead std=0.00 plastic black)."""
    if grain_amt <= 0.001 or bg_c.upper() == '#000000':
        return ['-size', f'{w}x{h}', f'xc:{bg_c}']
    return [
        '-size', f'{w}x{h}', f'xc:{bg_c}',
        '(', '-seed', str(int(seed)), '-size', f'{w}x{h}', 'xc:#808080',
        '-attenuate', f'{grain_amt * 14.0:.4f}', '+noise', 'Gaussian', '-colorspace', 'Gray',
        '-colorspace', 'sRGB', ')',
        '-compose', 'SoftLight', '-composite', '-compose', 'Over',
    ]


def render_frame_png(out: str, frame_type: str, fdir: str = '', meta: dict[str, Any] | None = None) -> None:
    """Render a matte/letterbox/film-gate/HUD PNG32 overlay (composited after flashes, before titles)."""
    if frame_type not in FRAME_TYPES or frame_type == 'none':
        die(f"Unknown frame type {frame_type!r}. Options: {', '.join(FRAME_TYPES)}")
    if frame_type == 'letterbox_4x3':
        # Active 1080x810 window; hairline rows snapped to even y (554 & 1366) + subtle matte grain.
        m = meta or {}
        bg_c = str(m.get('matte_color') or '#000000').strip()
        parse_hex_rgb(bg_c, 'letterbox_4x3 matte_color')
        mg = float(m.get('matte_grain', 0.022)) if m.get('matte_grain') is not None else 0.022
        lb_cmd = [
            'magick', *_matte_grain_ops(OUT_W, OUT_H, bg_c, grain_amt=mg, seed=43),
            '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:white', '+antialias', '-fill', 'black',
            '-draw', f'rectangle 0,555 {OUT_W - 1},1364', ')',
            '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', '-compose', 'Over', '+antialias',
        ]
        if bg_c.upper() != '#000000':
            lb_cmd += [
                '-fill', 'rgba(212,163,115,0.28)',
                '-draw', f'rectangle 0,554 {OUT_W - 1},554',
                '-draw', f'rectangle 0,1366 {OUT_W - 1},1366',
            ]
        lb_cmd.append(f'PNG32:{out}')
        subprocess.run(lb_cmd, check=True)
    elif frame_type == 'letterbox_16x9':
        # Active 1080x608 window at y=656..1263; optional matte_color override (default #000000).
        m = meta or {}
        bg_c = str(m.get('matte_color') or '#000000').strip()
        parse_hex_rgb(bg_c, 'letterbox_16x9 matte_color')
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
                '-fill', bg_c,
                '-draw', f'rectangle 0,0 {OUT_W - 1},655',
                '-draw', f'rectangle 0,1264 {OUT_W - 1},{OUT_H - 1}',
                f'PNG32:{out}',
            ],
            check=True,
        )
    elif frame_type == 'film_gate_rounded':
        # Soft-feathered 16mm/8mm rounded-corner black gate (~58px L/R, ~84px T/B, r=64, blur 0x14).
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:#000000',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:white',
                '-fill', 'black',
                '-draw', f'roundrectangle 58,84 {OUT_W - 59},{OUT_H - 85} 64,64',
                '-virtual-pixel', 'white', '-blur', '0x14', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
                f'PNG32:{out}',
            ],
            check=True,
        )
    elif frame_type == 'zine_cream':
        # Archival warm-cream #F5F0E6 matte with sharp 968x890 cutout at x=56..1023, y=470..1359.
        # Optional meta['swatch_colors'] renders 4 crisp 24x24 swatches in the safe bottom cream margin.
        m = meta or {}
        cmd = [
            'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
            '-fill', '#F5F0E6',
            '-draw', f'rectangle 0,0 {OUT_W - 1},469',
            '-draw', f'rectangle 0,1360 {OUT_W - 1},{OUT_H - 1}',
            '-draw', 'rectangle 0,470 55,1359',
            '-draw', f'rectangle 1024,470 {OUT_W - 1},1359',
        ]
        swatches = m.get('swatch_colors')
        if isinstance(swatches, (list, tuple)) and swatches:
            cols_s = [str(c).strip() for c in swatches[:4] if str(c).strip()]
            # Drop swatches that fail CR >= 1.5 against #F5F0E6 archival paper unless none pass.
            filtered_s = [c for c in cols_s if _wcag_contrast_ratio(parse_hex_rgb(c, 'zine swatch_color'), (245, 240, 230)) >= 1.5]
            if filtered_s:
                cols_s = filtered_s
            sq = 24
            gap_s = 8
            tot_sw = len(cols_s) * sq + max(0, len(cols_s) - 1) * gap_s
            sx0 = 1024 - tot_sw  # flush with frame_zine photo right edge (x=56..1024)
            sy0 = 1384
            for si, sc in enumerate(cols_s):
                parse_hex_rgb(sc, 'zine swatch_color')
                x_i = sx0 + si * (sq + gap_s)
                cmd += ['-fill', sc, '-stroke', '#2A2622', '-strokewidth', '1',
                        '-draw', f'rectangle {x_i},{sy0} {x_i + sq - 1},{sy0 + sq - 1}']
        cmd.append(f'PNG32:{out}')
        subprocess.run(cmd, check=True)
    elif frame_type == 'camcorder_hud':
        # Symmetric '90s analog tape viewfinder top HUD at y=292 (below SAFE_TOP=269, above SAFE_RIGHT_TOP=780).
        m = meta or {}
        hide_play = bool(m.get('hide_play', False))
        env = font_env(fdir) if fdir else font_env()
        if fdir:
            vfont = pick_font(fdir, 'VT323-Regular.ttf')
        else:
            cand = find_font_source('VT323-Regular.ttf')
            vfont = cand or _system_fallback_font('VT323-Regular.ttf') or 'DejaVu-Sans-Mono'
        ink = '#F6F5EE'
        fsz = 66
        y_top = 286
        pb = measure_pen_bbox(vfont, 'PLAY', fsz, 2, env=env) or (0, -30, 88, 30)
        sb = measure_pen_bbox(vfont, 'SP', fsz, 2, env=env) or (0, -30, 44, 30)
        cap_h = max(pb[3], sb[3], 24)
        mid_y = y_top + cap_h // 2
        # Left: PLAY + crisp play triangle starting at x=82.
        px = 82 - pb[0]
        py = y_top + (cap_h - pb[3]) // 2 - pb[1]
        tri_h = max(16, int(round(cap_h * 0.78)))
        tri_w = max(14, int(round(tri_h * 0.85)))
        tx0 = 82 + pb[2] + 14
        ty0 = mid_y - tri_h // 2
        ty1 = ty0 + tri_h
        # Right: SP + 3-bar battery outline ending symmetrically at x=998 (1080 - 82).
        bat_w, bat_h, nub_w, nub_h = 46, 24, 4, 10
        bat_x1 = OUT_W - 82 - nub_w
        bat_x0 = bat_x1 - bat_w
        bat_y0 = mid_y - bat_h // 2
        bat_y1 = bat_y0 + bat_h
        sx = bat_x0 - 16 - sb[2] - sb[0]
        sy = y_top + (cap_h - sb[3]) // 2 - sb[1]

        def _hud_ops(col: str, dx: int, dy: int, stroke_w: float = 0.0) -> list[str]:
            ops = [
                '-gravity', 'None', '-font', vfont, '-pointsize', str(fsz), '-kerning', '2',
                '-fill', col,
                '-stroke', col if stroke_w > 0 else 'none',
                '-strokewidth', f'{stroke_w:.1f}',
            ]
            if not hide_play:
                ops += ['-annotate', _fmt_pen(px + dx, py + dy), 'PLAY']
            ops += ['-annotate', _fmt_pen(sx + dx, sy + dy), 'SP', '+antialias']
            if not hide_play:
                ops += ['-draw', f'polygon {tx0 + dx},{ty0 + dy} {tx0 + tri_w + dx},{mid_y + dy} {tx0 + dx},{ty1 + dy}']
            ops += [
                '-fill', 'none', '-stroke', col, '-strokewidth', f'{3.0 + stroke_w:.1f}',
                '-draw', f'rectangle {bat_x0 + dx},{bat_y0 + dy} {bat_x1 + dx},{bat_y1 + dy}',
                '-stroke', col if stroke_w > 0 else 'none', '-strokewidth', f'{stroke_w:.1f}', '-fill', col,
                '-draw', f'rectangle {bat_x1 + 1 + dx},{mid_y - nub_h // 2 + dy} {bat_x1 + nub_w + dx},{mid_y + nub_h // 2 + dy}',
            ]
            for bi in range(3):
                bx0 = bat_x0 + 5 + bi * 13 + dx
                ops += ['-draw', f'rectangle {bx0},{bat_y0 + 5 + dy} {bx0 + 9},{bat_y1 - 5 + dy}']
            ops += ['-stroke', 'none', '-antialias']
            return ops

        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *_hud_ops('rgba(0,0,0,0.88)', 2, 2, stroke_w=2.8),
                '-blur', '0x2.5', ')', '-composite',
                *_hud_ops('rgba(0,0,0,0.88)', 0, 0, stroke_w=2.2),
                *_hud_ops(ink, 0, 0, stroke_w=0.0),
                f'PNG32:{out}',
            ],
            env=env, check=True,
        )
    elif frame_type == 'letterpress_gate':
        # Warm-charcoal #11100E gate w/ subtle micro-grain, 28px rounded inset 1032x1872 at (24,24) + hairline.
        m = meta or {}
        mg = float(m.get('matte_grain', 0.022)) if m.get('matte_grain') is not None else 0.022
        subprocess.run(
            [
                'magick', *_matte_grain_ops(OUT_W, OUT_H, '#11100E', grain_amt=mg, seed=11),
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:white',
                '-fill', 'black', '-draw', 'roundrectangle 24,24 1055,1895 28,28', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
                '-compose', 'Over', '-fill', 'none',
                '-stroke', 'rgba(224,109,59,0.40)', '-strokewidth', '1.5',
                '-draw', 'roundrectangle 24,24 1055,1895 28,28',
                f'PNG32:{out}',
            ],
            check=True,
        )
    elif frame_type == 'epilogue_matte':
        # Slate-charcoal #111315 matte, 3:2 18px-rounded inset 960x640 at (60,410), 1.5px #2C3034 border, hairline y=1075.
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:#111315',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:white',
                '-fill', 'black', '-draw', 'roundrectangle 60,410 1019,1049 18,18', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
                '-compose', 'Over', '-fill', 'none',
                '-stroke', '#2C3034', '-strokewidth', '1.5',
                '-draw', 'roundrectangle 60,410 1019,1049 18,18',
                '+antialias', '-strokewidth', '1',
                '-stroke', 'rgba(44,48,52,0.90)', '-draw', 'line 180,1075 900,1075', '-antialias',
                f'PNG32:{out}',
            ],
            check=True,
        )
    elif frame_type == 'float_square':
        # Warm-obsidian #0D0C0F matte with sharp 1000x1000 cutout at (40,410) + 1px #2A2930 hairline.
        subprocess.run(
            [
                'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
                '-fill', '#0D0C0F',
                '-draw', f'rectangle 0,0 {OUT_W - 1},409',
                '-draw', f'rectangle 0,1410 {OUT_W - 1},{OUT_H - 1}',
                '-draw', 'rectangle 0,410 39,1409',
                '-draw', f'rectangle 1040,410 {OUT_W - 1},1409',
                '-fill', 'none', '-stroke', '#2A2930', '-strokewidth', '1',
                '-draw', 'rectangle 39,409 1040,1410',
                f'PNG32:{out}',
            ],
            check=True,
        )
    elif frame_type == 'aperture_scope':
        # Parameterized large-format aperture matte ('2.39'|'4:5'|'16:9'|'full') on #0F1110 + 1px #D8CFC0@25% rules.
        m = meta or {}
        ap = _normalize_aperture(m.get('aperture'), '2.39')
        env = font_env(fdir) if fdir else font_env()
        sfont = pick_font(fdir, 'SpaceMono-Regular.ttf') if fdir else 'DejaVu-Sans-Mono'
        kicker = str(m.get('kicker') or '').strip().upper()
        counter = str(m.get('counter') or '').strip().upper()
        reprise = str(m.get('reprise') or '').strip().upper()
        cmd = ['magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none']
        y_kicker = 300
        y_rep = 1218
        if ap in ('2.39', '4:5', '16:9'):
            _, fh, _, fy_top, bg_hex = FRAME_WINDOWS[APERTURE_TO_FIT[ap]]
            fy_bot = fy_top + fh - 1
            cmd += [
                '+antialias', '-fill', bg_hex,
                '-draw', f'rectangle 0,0 {OUT_W - 1},{fy_top - 1}',
                '-draw', f'rectangle 0,{fy_bot + 1} {OUT_W - 1},{OUT_H - 1}',
                '-fill', 'none', '-stroke', 'rgba(216,207,192,0.25)', '-strokewidth', '1',
                '-draw', f'line 0,{fy_top} {OUT_W - 1},{fy_top}',
                '-draw', f'line 0,{fy_bot} {OUT_W - 1},{fy_bot}',
                '-stroke', 'none', '-antialias',
            ]
            y_kicker = (fy_top - 42) if fy_top >= SAFE_TOP + 54 else (max(SAFE_TOP + 16, fy_top + 18))
            y_rep = min(OUT_H - SAFE_BOTTOM - 32, fy_bot + 26)
        ink_h = 'rgba(244,238,228,0.96)'
        sh_ops: list[str] = []
        fg_ops: list[str] = []
        need_sh = ap in ('4:5', 'full')
        if kicker:
            ks, kk = fit_text_and_kerning(sfont, kicker, 34, 3, 620, 18, 1, env)
            kb = measure_pen_bbox(sfont, kicker, ks, kk, env=env) or (0, -ks, 0, ks)
            if need_sh:
                sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(ks), '-kerning', str(kk),
                           '-fill', 'rgba(0,0,0,0.70)', '-annotate', _fmt_pen(72 - kb[0] + 1, y_kicker - kb[1] + 1), esc_magick(kicker)]
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(ks), '-kerning', str(kk),
                       '-fill', ink_h, '-annotate', _fmt_pen(72 - kb[0], y_kicker - kb[1]), esc_magick(kicker)]
        if counter:
            cs, ck = fit_text_and_kerning(sfont, counter, 34, 3, 300, 18, 1, env)
            cb = measure_pen_bbox(sfont, counter, cs, ck, env=env) or (0, -cs, 0, cs)
            rx = (OUT_W - SAFE_RIGHT - 18) if y_kicker >= SAFE_RIGHT_TOP - 24 else (OUT_W - 72)
            cx = rx - cb[2] - cb[0]
            if need_sh:
                sh_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(cs), '-kerning', str(ck),
                           '-fill', 'rgba(0,0,0,0.70)', '-annotate', _fmt_pen(cx + 1, y_kicker - cb[1] + 1), esc_magick(counter)]
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(cs), '-kerning', str(ck),
                       '-fill', ink_h, '-annotate', _fmt_pen(cx, y_kicker - cb[1]), esc_magick(counter)]
        if reprise and ap in ('2.39', '16:9'):
            rs, rk = fit_text_and_kerning(sfont, reprise, 34, 4, 820, 18, 1, env)
            rb = measure_pen_bbox(sfont, reprise, rs, rk, env=env) or (0, -rs, 0, rs)
            fg_ops += ['-gravity', 'None', '-font', sfont, '-pointsize', str(rs), '-kerning', str(rk),
                       '-fill', ink_h, '-annotate', _fmt_pen(OUT_W // 2 - rb[2] // 2 - rb[0], y_rep - rb[1]), esc_magick(reprise)]
        if sh_ops:
            cmd += ['(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', *sh_ops, '-blur', '0x3', ')', '-composite']
        cmd += [*fg_ops, f'PNG32:{out}']
        subprocess.run(cmd, env=env, check=True)
    elif frame_type == 'viewfinder_split':
        # Safe-zone HUD: top-left '01 / TITLE' + #F2A93B amber dot (y=278..330); bottom-left '24P · f/2.8' + bar track (y=1395..1430, x<=880).
        m = meta or {}
        env = font_env(fdir) if fdir else font_env()
        mfont = pick_font(fdir, 'ShareTechMono-Regular.ttf') if fdir else 'DejaVu-Sans-Mono'
        label = str(m.get('label') or '01 / REEL').strip().upper()
        specs = str(m.get('specs') or '24P · f/2.8').strip()
        static_prog = float(m.get('progress', -1.0))  # >=0 draws static fill (e.g. preview-styles)
        ink_v = '#E6DFD3'
        amber = '#F2A93B'
        ls, lk = fit_text_and_kerning(mfont, label, 44, 3, 780, 22, 1, env)
        lb = measure_pen_bbox(mfont, label, ls, lk, env=env) or (0, -ls, 0, ls)
        ss, sk = fit_text_and_kerning(mfont, specs, 36, 2, 780, 20, 1, env)
        sb = measure_pen_bbox(mfont, specs, ss, sk, env=env) or (0, -ss, 0, ss)
        top_y = 294
        dot_cx, dot_cy = 82, top_y + lb[3] // 2
        bot_y = 1368
        bar_y = 1418
        bar_x0, bar_x1 = 72, 880
        sh_ops = [
            '-gravity', 'None', '-font', mfont, '-pointsize', str(ls), '-kerning', str(lk),
            '-stroke', 'rgba(0,0,0,0.88)', '-strokewidth', '3.0',
            '-fill', 'rgba(0,0,0,0.92)', '-annotate', _fmt_pen(110 - lb[0] + 2, top_y - lb[1] + 2), esc_magick(label),
            '-pointsize', str(ss), '-kerning', str(sk),
            '-annotate', _fmt_pen(72 - sb[0] + 2, bot_y - sb[1] + 2), esc_magick(specs), '-stroke', 'none',
            '-fill', 'rgba(0,0,0,0.82)', '-draw', f'circle {dot_cx + 1},{dot_cy + 1} {dot_cx + 11},{dot_cy + 1}',
            '+antialias', '-fill', 'rgba(0,0,0,0.80)',
            '-draw', f'rectangle {bar_x0 - 1},{bar_y - 1} {bar_x1 + 1},{bar_y + 5}', '-antialias',
        ]
        fg_ops = [
            '-gravity', 'None', '-fill', amber, '-draw', f'circle {dot_cx},{dot_cy} {dot_cx + 9},{dot_cy}',
            '-font', mfont, '-pointsize', str(ls), '-kerning', str(lk),
            '-fill', '#F5F0E6', '-annotate', _fmt_pen(110 - lb[0], top_y - lb[1]), esc_magick(label),
            '-pointsize', str(ss), '-kerning', str(sk),
            '-fill', '#F5F0E6', '-annotate', _fmt_pen(72 - sb[0], bot_y - sb[1]), esc_magick(specs),
            '+antialias', '-fill', 'rgba(240,235,226,0.48)',
            '-draw', f'rectangle {bar_x0},{bar_y} {bar_x1},{bar_y + 3}',
            '-antialias',
        ]
        if static_prog >= 0.0:
            fw_bar = int(round((bar_x1 - bar_x0) * max(0.0, min(1.0, static_prog))))
            if fw_bar > 0:
                fg_ops += ['+antialias', '-fill', amber,
                           '-draw', f'rectangle {bar_x0},{bar_y} {bar_x0 + fw_bar},{bar_y + 3}', '-antialias']
        vf_sc_a = max(0.0, min(0.80, float(m.get('scrim', 0.34) if m.get('scrim') is not None else 0.34)))
        vf_scrim: list[str] = []
        if vf_sc_a > 0:
            vf_scrim = [
                '(', '-size', f'{OUT_W}x420', f'gradient:rgba(8,10,14,{vf_sc_a:.3f})-rgba(8,10,14,0.0)',
                '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel', ')',
                '-gravity', 'North', '-compose', 'Over', '-composite',
                '(', '-size', f'{OUT_W}x660', f'gradient:rgba(8,10,14,0.0)-rgba(8,10,14,{vf_sc_a:.3f})',
                '-attenuate', '0.008', '-channel', 'A', '+noise', 'Uniform', '+channel', ')',
                '-gravity', 'South', '-compose', 'Over', '-composite', '-gravity', 'None',
            ]
        _compose_text_png(out, fg_ops, sh_ops, 0.85, '0x3', vf_scrim, env)
    elif frame_type == 'filmstrip_35mm':
        # Dark vertical 35mm film side rails (0..46 & 1034..1080) w/ rounded sprocket holes & generic amber edge marks.
        env = font_env(fdir) if fdir else font_env()
        mfont_f = pick_font(fdir, 'DMMono-Medium.ttf') if fdir else 'DejaVu-Sans-Mono'
        cmd = [
            'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '+antialias',
            '-fill', '#0B0B0D',
            '-draw', f'rectangle 0,0 46,{OUT_H - 1}',
            '-draw', f'rectangle 1034,0 {OUT_W - 1},{OUT_H - 1}',
            '-fill', '#1E1D1B',
            '-draw', f'rectangle 46,0 46,{OUT_H - 1}',
            '-draw', f'rectangle 1034,0 1034,{OUT_H - 1}',
            '-antialias',
        ]
        # Rounded-rect sprocket holes down both rails.
        for sy in range(20, OUT_H - 20, 64):
            cmd += [
                '-fill', '#1E1D1B', '-stroke', '#5A544B', '-strokewidth', '1.4',
                '-draw', f'roundrectangle 13,{sy} 33,{sy + 28} 4,4',
                '-draw', f'roundrectangle 1047,{sy} 1067,{sy + 28} 4,4',
            ]
        # Subtle burned-amber generic edge markings placed in the gaps between sprocket holes (zero trademarks).
        cmd += ['-stroke', 'none', '-gravity', 'None', '-font', mfont_f, '-pointsize', '11',
                '-kerning', '1', '-fill', 'rgba(242,150,48,0.92)']
        marks_l = [(200, '35MM'), (520, '08A'), (840, '35MM'), (1160, '09A'), (1480, '30P')]
        marks_r = [(360, '08'), (680, '35MM'), (1000, '09'), (1320, '35MM'), (1640, '10A')]
        for my, txt in marks_l:
            cmd += ['-annotate', f'+8+{my}', esc_magick(txt)]
        for my, txt in marks_r:
            cmd += ['-annotate', f'+1042+{my}', esc_magick(txt)]
        cmd.append(f'PNG32:{out}')
        subprocess.run(cmd, env=env, check=True)
    elif frame_type == 'neon_scope_169':
        # Deep indigo-black matte (subtle mono grain) + double-neon border; configurable height/aspect; strokes stay outside active video rows.
        m = meta or {}
        bg_c = str(m.get('matte_color') or '#070914').strip()
        parse_hex_rgb(bg_c, 'neon_scope_169 matte_color')
        mg = float(m.get('matte_grain', 0.022)) if m.get('matte_grain') is not None else 0.022
        fh_n, fy_top = _resolve_neon_scope_box(m)
        fy_bot = fy_top + fh_n - 1
        y_in_t, y_out_t = fy_top - 2, fy_top - 8
        y_in_b, y_out_b = fy_bot + 2, fy_bot + 8
        subprocess.run(
            [
                'magick', *_matte_grain_ops(OUT_W, OUT_H, bg_c, grain_amt=mg, seed=10),
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-fill', 'none',
                '-stroke', 'rgba(255,46,99,0.88)', '-strokewidth', '6',
                '-draw', f'line 0,{y_out_t} {OUT_W - 1},{y_out_t}',
                '-draw', f'line 0,{y_out_b} {OUT_W - 1},{y_out_b}',
                '-blur', '0x12', ')', '-compose', 'Over', '-composite',
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:none', '-fill', 'none',
                '-stroke', 'rgba(8,217,214,0.88)', '-strokewidth', '4',
                '-draw', f'line 0,{y_in_t} {OUT_W - 1},{y_in_t}',
                '-draw', f'line 0,{y_in_b} {OUT_W - 1},{y_in_b}',
                '-blur', '0x7', ')', '-compose', 'Over', '-composite',
                '+antialias', '-fill', 'none',
                '-stroke', '#FF2E63', '-strokewidth', '2.5',
                '-draw', f'line 0,{y_out_t} {OUT_W - 1},{y_out_t}',
                '-draw', f'line 0,{y_out_b} {OUT_W - 1},{y_out_b}',
                '-stroke', '#08D9D6', '-strokewidth', '2.0',
                '-draw', f'line 0,{y_in_t} {OUT_W - 1},{y_in_t}',
                '-draw', f'line 0,{y_in_b} {OUT_W - 1},{y_in_b}',
                '-stroke', 'none',
                # Mask out active video window cleanly so zero blurred border pixels bleed onto video rows.
                '(', '-size', f'{OUT_W}x{OUT_H}', 'xc:white', '+antialias', '-fill', 'black',
                '-draw', f'rectangle 0,{fy_top} {OUT_W - 1},{fy_bot}', ')',
                '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
                f'PNG32:{out}',
            ],
            check=True,
        )
