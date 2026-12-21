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
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

from .config import (
    APERTURE_MODES,
    FC_FALLBACKS,
    FONT_FILES,
    FPS,
    HDR_TONEMAP,
    HDR_TRANSFERS,
    OUT_H,
    OUT_W,
    STATIC_FALLBACKS,
    STYLE_FAMILIES,
)


_LAST_FC_CONF: str = ''


_FC_FONT_CACHE: dict[str, set[str]] = {}


def die(msg: str) -> None:
    print(f'ERROR: {msg}', file=sys.stderr)
    sys.exit(1)


def safe_filename(name: str) -> str:
    base = os.path.basename(name.replace('\\', '/'))
    base = re.sub(r'[\x00-\x1f\x7f]', '_', base).strip()
    if not base or base in ('.', '..'):
        return 'unnamed_file'
    return base


def resolve_inside(root: str, rel: str) -> str:
    root_rp = os.path.realpath(root)
    cand = os.path.realpath(os.path.join(root_rp, rel))
    if not cand.startswith(root_rp + os.sep):
        die(f'Path escapes allowed directory ({rel!r} not inside {root_rp})')
    return cand


def esc_magick(text: str) -> str:
    """Escape text for ImageMagick -annotate (prevent % format and @file reads)."""
    s = text.replace('\\', '\\\\').replace('%', '%%')
    if s.startswith('@'):
        s = '\\' + s
    return s


def esc_drawtext(text: str) -> str:
    return (
        text.replace('\\', '\\\\')
        .replace(':', '\\:')
        .replace("'", "\\'")
        .replace('%', '\\%')
    )


def esc_ass(text: str) -> str:
    """Prevent ASS override-tag injection while supporting explicit newlines."""
    s = text.replace('\r\n', '\n').replace('\r', '\n')
    s = s.replace('\\', '/').replace('{', '(').replace('}', ')')
    return s.replace('\n', '\\N')


def esc_filter_path(path: str) -> str:
    return path.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'")


def parse_hex_rgb(color: str, label: str = 'color') -> tuple[int, int, int]:
    """Parse '#RRGGBB' (or '#RGB') into (r, g, b), calling die() if invalid."""
    s = str(color).strip()
    m6 = re.fullmatch(r'#([0-9A-Fa-f]{6})', s)
    if m6:
        h = m6.group(1)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    m3 = re.fullmatch(r'#([0-9A-Fa-f]{3})', s)
    if m3:
        h = m3.group(1)
        return int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16)
    die(f'Invalid hex {label} {color!r}; expected #RRGGBB')
    return 255, 255, 255


def hex_to_rgba(color: str, alpha: float, label: str = 'color') -> str:
    """Convert '#RRGGBB' (or 'rgb(a)(...)') to an ImageMagick rgba() string."""
    s = str(color).strip()
    a = max(0.0, min(1.0, float(alpha)))
    if s.startswith('#'):
        r, g, b = parse_hex_rgb(s, label)
        return f'rgba({r},{g},{b},{a:.3f})'
    m = re.fullmatch(r'rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*[\d.]+)?\s*\)', s)
    if m:
        return f'rgba({int(m.group(1))},{int(m.group(2))},{int(m.group(3))},{a:.3f})'
    return s


def hex_to_ass(color: str, label: str = 'color') -> str:
    """Convert '#RRGGBB' (or CSS '#RRGGBBAA' / '&HAABBGGRR') to ASS '&HAABBGGRR'."""
    s = str(color).strip()
    if re.fullmatch(r'&H[0-9A-Fa-f]{8}&?', s, re.IGNORECASE):
        return '&H' + s[2:10].upper()
    m8 = re.fullmatch(r'#([0-9A-Fa-f]{8})', s)
    if m8:
        # CSS #RRGGBBAA uses opacity (FF=opaque); ASS uses transparency (00=opaque).
        h = m8.group(1)
        r, g, b, a = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
        return f'&H{255 - a:02X}{b:02X}{g:02X}{r:02X}'
    r, g, b = parse_hex_rgb(s, label)
    return f'&H00{b:02X}{g:02X}{r:02X}'


def resolve_matte_color(fit: str, matte_color: str | None = None) -> str:
    """Return a validated '#RRGGBB' matte color for matte_dark / matte_cream."""
    if matte_color:
        r, g, b = parse_hex_rgb(matte_color, 'matte_color')
        return f'#{r:02X}{g:02X}{b:02X}'
    return '#11100F' if fit == 'matte_dark' else '#F4EFE6'


def f_of(t: float) -> int:
    return int(round(t * FPS))


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def count_frames(path: str) -> int:
    """Count video packets safely (avoids FFmpeg 9 csv=p=0 trailing comma bug)."""
    raw = subprocess.check_output(
        [
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-count_packets', '-show_entries', 'stream=nb_read_packets',
            '-of', 'default=noprint_wrappers=1:nokey=1', path,
        ],
        text=True,
    ).strip()
    if not raw:
        return 0
    return int(raw.splitlines()[0].strip().rstrip(','))


def parse_exif_gps(val: str, ref: str) -> float | None:
    """Convert EXIF rational DMS ('18/1, 27/1, 5292/100') + ref ('N') to decimal."""
    if not val:
        return None
    parts = [p.strip() for p in val.split(',')]
    if len(parts) != 3:
        return None
    nums = []
    for p in parts:
        try:
            if '/' in p:
                a, b = p.split('/', 1)
                nums.append(float(a) / float(b))
            else:
                nums.append(float(p))
        except (ValueError, ZeroDivisionError):
            return None
    deg = nums[0] + nums[1] / 60.0 + nums[2] / 3600.0
    if ref.strip().upper() in ('S', 'W'):
        deg = -deg
    return round(deg, 5)


def is_hdr_video(info: dict[str, Any]) -> bool:
    return (
        info.get('color_transfer') in HDR_TRANSFERS
        or info.get('color_primaries') == 'bt2020'
    )


def _xml_esc(s: str) -> str:
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def font_env(fdir: str | None = None) -> dict[str, str] | None:
    """Return a subprocess env with FONTCONFIG_FILE pointing at {work}/fonts.conf."""
    conf = ''
    if fdir:
        cand = os.path.join(os.path.dirname(os.path.abspath(fdir)), 'fonts.conf')
        if os.path.isfile(cand):
            conf = cand
    if not conf and _LAST_FC_CONF and os.path.isfile(_LAST_FC_CONF):
        conf = _LAST_FC_CONF
    if not conf:
        return None
    env = dict(os.environ)
    env['FONTCONFIG_FILE'] = conf
    return env


def _fc_available_fonts(fdir: str) -> set[str]:
    """Return ImageMagick fontconfig font names registered via {work}/fonts.conf."""
    conf = os.path.join(os.path.dirname(os.path.abspath(fdir)), 'fonts.conf')
    if not os.path.isfile(conf):
        return set()
    if conf in _FC_FONT_CACHE:
        return _FC_FONT_CACHE[conf]
    env = font_env(fdir)
    names: set[str] = set()
    r = subprocess.run(['magick', '-list', 'font'], env=env, capture_output=True, text=True)
    if r.returncode == 0:
        for ln in r.stdout.splitlines():
            s = ln.strip()
            if s.startswith('Font:'):
                names.add(s.split(':', 1)[1].strip())
    _FC_FONT_CACHE[conf] = names
    return names


def pick_font(fdir: str, name: str) -> str:
    """Resolve a staged font filename or 'fc:<Name>' variable-font instance."""
    if name.startswith('fc:'):
        fc_name = name[3:].strip()
        if fc_name and fc_name in _fc_available_fonts(fdir):
            return fc_name
        fb = FC_FALLBACKS.get(fc_name)
        if not fb:
            low = fc_name.lower()
            fb = (
                'Poppins-Italic.ttf' if 'italic' in low
                else 'Poppins-Bold.ttf' if 'bold' in low
                else 'Poppins-Regular.ttf'
            )
        return pick_font(fdir, fb)
    p = os.path.join(fdir, name)
    if os.path.exists(p):
        return p
    if name in STATIC_FALLBACKS:
        fp = os.path.join(fdir, STATIC_FALLBACKS[name])
        if os.path.exists(fp):
            return fp
    for cand in sorted(os.listdir(fdir)):
        if cand.lower().endswith(('.ttf', '.otf')):
            return os.path.join(fdir, cand)
    die(f'No usable fonts found in {fdir}')
    return ''


def resolve_sub_family(fdir: str | None, family: str) -> str:
    """Fall back from variable Jost to static Poppins if fontconfig lacks Jost."""
    if fdir and family == 'Jost':
        avail = _fc_available_fonts(fdir)
        if 'Jost-Regular' not in avail and 'Jost' not in avail:
            return 'Poppins'
    return family


_PANGO_DESC_CACHE: dict[str, str] = {}


_PANGO_DESC_FALLBACK: dict[str, str] = {
    'DMSerifDisplay-Regular.ttf': 'DM Serif Display Regular',
    'DMSerifDisplay-Italic.ttf': 'DM Serif Display Italic',
    'PlayfairDisplay-Regular.ttf': 'Playfair Display Regular',
    'PlayfairDisplay-Bold.ttf': 'Playfair Display Bold',
    'PlayfairDisplay-Italic.ttf': 'Playfair Display Italic',
    'PlayfairDisplay-BoldItalic.ttf': 'Playfair Display Bold Italic',
    'InstrumentSerif-Regular.ttf': 'Instrument Serif Regular',
    'InstrumentSerif-Italic.ttf': 'Instrument Serif Italic',
    'ArchivoBlack-Regular.ttf': 'Archivo Black Regular',
    'Anton-Regular.ttf': 'Anton Regular',
    'BarlowCondensed-Bold.ttf': 'Barlow Condensed Bold',
    'BarlowCondensed-ExtraBold.ttf': 'Barlow Condensed ExtraBold',
    'CormorantSC-SemiBold.ttf': 'Cormorant SC SemiBold',
    'CormorantSC-Bold.ttf': 'Cormorant SC Bold',
    'DMMono-Regular.ttf': 'DM Mono Regular',
    'DMMono-Medium.ttf': 'DM Mono Medium',
    'SpaceMono-Regular.ttf': 'Space Mono Regular',
    'SpaceMono-Bold.ttf': 'Space Mono Bold',
    'ShareTechMono-Regular.ttf': 'Share Tech Mono Regular',
    'CourierPrime-Regular.ttf': 'Courier Prime Regular',
    'CourierPrime-Italic.ttf': 'Courier Prime Italic',
    'NothingYouCouldDo.ttf': 'Nothing You Could Do Regular',
    'Lato-Regular.ttf': 'Lato Regular',
    'Lato-Bold.ttf': 'Lato Bold',
    'Lato-Italic.ttf': 'Lato Italic',
    'Poppins-Regular.ttf': 'Poppins Regular',
    'Poppins-Medium.ttf': 'Poppins Medium',
    'Poppins-SemiBold.ttf': 'Poppins SemiBold',
    'Poppins-Bold.ttf': 'Poppins Bold',
    'Bangers-Regular.ttf': 'Bangers Regular',
}


def _pango_esc(s: str) -> str:
    # Use numeric XML entities: ImageMagick 7 pango: double-unescapes &amp; and expands % escapes.
    return (
        s.replace('&', '&#38;')
        .replace('<', '&#60;')
        .replace('>', '&#62;')
        .replace('"', '&#34;')
        .replace("'", '&#39;')
    )


def _pango_font_desc(font_path: str, size_pt: int) -> str:
    key = os.path.abspath(font_path) if os.path.sep in font_path else font_path
    base = _PANGO_DESC_CACHE.get(key)
    if base is None:
        bn = os.path.basename(font_path)
        if os.path.isfile(font_path) and shutil.which('fc-query'):
            r = subprocess.run(
                ['fc-query', '--format=%{family[0]}|%{style[0]}', font_path],
                capture_output=True, text=True,
            )
            if r.returncode == 0 and '|' in r.stdout:
                fam, sty = r.stdout.strip().split('|', 1)
                fam, sty = fam.strip(), sty.strip()
                if fam:
                    base = f'{fam} {sty}'.strip()
        if not base:
            base = _PANGO_DESC_FALLBACK.get(bn, font_path)
        _PANGO_DESC_CACHE[key] = base
    return f'{base} {int(size_pt)}'


def _normalize_aperture(val: Any, default: str = '2.39') -> str:
    if val is None or str(val).strip() == '':
        return default
    raw = str(val).strip().lower()
    alias = {
        '2.39:1': '2.39', '239': '2.39', 'scope': '2.39',
        '4:5': '4:5', '4x5': '4:5', '0.8': '4:5',
        '16:9': '16:9', '16x9': '16:9',
        'full': 'full', '9:16': 'full', '9x16': 'full', 'none': 'full',
    }
    norm = alias.get(raw, raw)
    if norm not in APERTURE_MODES:
        die(f"Unknown aperture {val!r}. Options: {', '.join(APERTURE_MODES)}")
    return norm


def _parse_bitrate_mbps(val: Any, default: float = 14.0) -> float:
    """Parse an FFmpeg bitrate string like '6.8M', '5800k', or '6000000' into Mbps."""
    s = str(val or '').strip().lower()
    if not s:
        return default
    try:
        if s.endswith('m'):
            return max(0.2, float(s[:-1]))
        if s.endswith('k'):
            return max(0.2, float(s[:-1]) / 1000.0)
        v = float(s)
        return max(0.2, v / 1e6 if v > 1000 else v)
    except ValueError:
        return default


def _fmt_bitrate_m(mbps: float) -> str:
    v = max(0.5, float(mbps))
    if abs(v - round(v)) < 0.01:
        return f'{int(round(v))}M'
    return f'{v:.2f}M'


def _wcag_contrast_ratio(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    def _rel(c: tuple[int, int, int]) -> float:
        out_c = []
        for ch in c:
            x = ch / 255.0
            out_c.append(x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out_c[0] + 0.7152 * out_c[1] + 0.0722 * out_c[2]
    l1, l2 = _rel(rgb1), _rel(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _resolve_neon_scope_box(cfg: dict[str, Any] | None) -> tuple[int, int]:
    """Return (frame_h, fy_top) for neon_scope_169 (both even), honoring height/aspect."""
    m = cfg or {}
    h_raw = m.get('height') or m.get('frame_height')
    asp_raw = str(m.get('aspect') or m.get('frame_aspect') or '').strip().lower()
    fh = 608
    if h_raw is not None and str(h_raw).strip() != '':
        fh = int(round(float(h_raw)))
    elif asp_raw:
        asp_map = {
            '16:9': 608, '16x9': 608,
            '4:3': 810, '4x3': 810,
            '9:8': 960, '1080x960': 960,
            '1:1': 1080, '1x1': 1080,
            '5:4': 864, '4:5': 1350, '4x5': 1350,
        }
        if asp_raw in asp_map:
            fh = asp_map[asp_raw]
        elif ':' in asp_raw:
            a, b = asp_raw.split(':', 1)
            try:
                fh = int(round(OUT_W * float(b) / max(0.01, float(a))))
            except ValueError:
                pass
    fh = max(400, min(1400, (fh // 2) * 2))
    fy_top = ((OUT_H - fh) // 2) // 2 * 2
    return fh, fy_top


def _inter_enc_args(n_frames: int) -> list[str]:
    return [
        '-an', '-map_metadata', '-1',
        '-r', str(FPS), '-fps_mode', 'cfr', '-frames:v', str(n_frames),
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-bf', '0',
        '-threads', str(min(4, os.cpu_count() or 4)),
        '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p',
        '-color_range', 'tv', '-colorspace', 'bt709',
        '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-video_track_timescale', '15360',
    ]


def _style_family_of(style_key: str) -> str:
    for fkey, fdef in STYLE_FAMILIES.items():
        if style_key in fdef['styles']:
            return fkey
    return ''


def _wrap_text_to_width(
    text: str, font: str, size: int, kern: int, max_w: int, env: dict[str, str] | None,
) -> list[str]:
    out: list[str] = []
    for para in text.split('\n'):
        words = para.split()
        if not words:
            out.append('')
            continue
        cur = words[0]
        for w in words[1:]:
            cand = f'{cur} {w}'
            wh = measure_text(font, cand, size, kern, trim=True, env=env)
            if wh and wh[0] <= max_w:
                cur = cand
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def _render_pango_png(
    out_png: str,
    markup: str,
    align: str,
    env: dict[str, str] | None,
    width: int | None = None,
    ss: int = 1,
) -> tuple[int, int]:
    ss = max(1, min(4, int(ss)))
    cmd = ['magick', '-background', 'none', '-density', str(72 * ss)]
    if width is not None:
        cmd += ['-size', f'{int(width) * ss}x']
    cmd += [
        '-define', f'pango:align={align}',
        '-define', 'pango:wrap=word-char',
        f'pango:{markup}',
    ]
    if ss > 1:
        cmd += ['-filter', 'Lanczos', '-resize', f'{100.0 / ss:.4f}%', '+repage']
    cmd.append(f'PNG32:{out_png}')
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'magick pango render failed: {r.stderr.strip()}')
    wh = subprocess.check_output(['magick', 'identify', '-format', '%w %h', out_png], text=True).strip().split()
    return int(wh[0]), int(wh[1])


def _extract_media_still(
    item: dict[str, Any],
    v_by_key: dict[str, dict[str, Any]],
    p_by_key: dict[str, dict[str, Any]],
    raw_dir: str,
    norm_dir: str,
    out_png: str,
    grade_str: str = '',
    max_dim: int = 1600,
) -> None:
    sk = str(item['src'])
    hflip = bool(item.get('hflip', False))
    hf = 'hflip,' if hflip else ''
    crop_ex = str(item.get('crop') or '').strip()
    cr_pre = f'{crop_ex},' if crop_ex else ''
    if sk in p_by_key:
        pp = resolve_inside(norm_dir, p_by_key[sk]['norm'])
        vf_parts = [
            f'{hf}{cr_pre}scale=w={max_dim}:h={max_dim}:force_original_aspect_ratio=decrease:'
            'force_divisible_by=2:flags=lanczos:in_range=pc:out_range=tv',
            'format=yuv420p',
        ]
        if grade_str:
            vf_parts.append(grade_str)
        vf_parts += ['scale=in_range=auto:out_range=pc,format=rgb24']
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-i', pp, '-vf', ','.join(vf_parts), '-frames:v', '1', out_png],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f'photo still extract failed ({sk}): {r.stderr.strip()}')
    elif sk in v_by_key:
        vi = v_by_key[sk]
        vp = resolve_inside(raw_dir, vi['name'])
        dur = max(0.05, float(vi['dur']))
        ss = float(item['ss']) if item.get('ss') is not None else min(dur * 0.35, max(0.0, dur - 0.1))
        ss = max(0.0, min(max(0.0, dur - 0.04), ss))
        tm = f'{hdr_tonemap_filter()},' if vi.get('hdr') else ''
        vf_parts = [
            f'{hf}{cr_pre}{tm}scale=w={max_dim}:h={max_dim}:force_original_aspect_ratio=decrease:'
            'force_divisible_by=2:flags=lanczos:in_range=auto:out_range=tv',
            'format=yuv420p',
        ]
        if grade_str:
            vf_parts.append(grade_str)
        vf_parts += ['scale=in_range=auto:out_range=pc,format=rgb24']
        r = subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-ss', f'{ss:.4f}', '-i', vp, '-vf', ','.join(vf_parts), '-frames:v', '1', out_png],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f'video still extract failed ({sk}@{ss:.2f}s): {r.stderr.strip()}')
    else:
        die(f'Unknown media source {sk!r}')


def run_loudnorm_measure(path: str, target_i: float = -15.0, tp: float = -1.8, lra: float = 12.0) -> dict[str, Any]:
    r = subprocess.run(
        [
            'ffmpeg', '-nostdin', '-hide_banner', '-i', path,
            '-af', f'loudnorm=I={target_i}:TP={tp}:LRA={lra}:print_format=json',
            '-f', 'null', '-',
        ],
        capture_output=True,
        text=True,
    )
    i0 = r.stderr.rfind('{')
    i1 = r.stderr.rfind('}')
    if i0 < 0 or i1 < i0:
        die(f'Could not parse loudnorm output for {path}: {r.stderr[-400:]}')
    return json.loads(r.stderr[i0:i1 + 1])


def _norm_nl(s: Any) -> str:
    return str(s or '').replace('\r\n', '\n').replace('\r', '\n').strip()


def measure_text(
    font: str,
    text: str,
    size: int,
    kerning: int = 0,
    trim: bool = False,
    env: dict[str, str] | None = None,
    interline: int | None = None,
) -> tuple[int, int] | None:
    """Measure rendered (width, height) of single- or multi-line text via ImageMagick."""
    if not text or not text.strip():
        return (0, 0)
    cmd = [
        'magick', '-background', 'none', '-gravity', 'Center',
        '-font', font, '-pointsize', str(size), '-kerning', str(kerning),
    ]
    if interline is not None:
        cmd += ['-interline-spacing', str(interline)]
    cmd += ['-fill', 'white', f'label:{esc_magick(text)}']
    if trim:
        cmd += ['-trim', '+repage']
    cmd += ['-format', '%w %h', 'info:']
    r = subprocess.run(cmd, env=env if env is not None else font_env(), capture_output=True, text=True)
    if r.returncode == 0:
        parts = r.stdout.strip().split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            return int(parts[0]), int(parts[1])
    return None


_FONT_WARNED: bool = False
_FFMPEG_FILTERS_CACHE: set[str] | None = None
_ZSCALE_WARNED: bool = False


def skill_root_dir() -> str:
    """Return the root directory of the reel-maker skill (parent of scripts/)."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def default_font_cache_dir() -> str:
    """Return the per-user font cache directory (~/.cache/reel-maker/fonts)."""
    base = os.environ.get('XDG_CACHE_HOME') or os.path.join(os.path.expanduser('~'), '.cache')
    return os.path.join(base, 'reel-maker', 'fonts')


def check_safe_workdir(path: str, allow_gemini: bool = False) -> str:
    """Resolve and validate a writable working directory."""
    del allow_gemini
    rp = os.path.realpath(os.path.abspath(os.path.expanduser(path)))
    parent = os.path.dirname(rp)
    if rp == parent or rp == os.path.realpath(os.path.expanduser('~')):
        die(f'Refusing to use root or home directory as work dir ({rp}). Use a dedicated folder.')
    return rp


def has_ffmpeg_filter(name: str) -> bool:
    """Return True if the installed ffmpeg binary exposes filter `name`."""
    global _FFMPEG_FILTERS_CACHE
    if _FFMPEG_FILTERS_CACHE is None:
        found: set[str] = set()
        if shutil.which('ffmpeg'):
            r = subprocess.run(
                ['ffmpeg', '-nostdin', '-hide_banner', '-filters'],
                capture_output=True, text=True,
            )
            if r.returncode == 0:
                for ln in r.stdout.splitlines():
                    parts = ln.strip().split()
                    if len(parts) >= 3 and re.match(r'^[A-Z.]{2,4}$', parts[0]) and '->' in parts[2]:
                        found.add(parts[1])
        _FFMPEG_FILTERS_CACHE = found
    return name in _FFMPEG_FILTERS_CACHE


def hdr_tonemap_filter() -> str:
    """Return the HDR-to-BT.709 tonemap filter (with fallback if zscale is unavailable)."""
    global _ZSCALE_WARNED
    if has_ffmpeg_filter('zscale') and has_ffmpeg_filter('tonemap'):
        return HDR_TONEMAP
    if not _ZSCALE_WARNED:
        print(
            'WARN: ffmpeg lacks zscale/tonemap (libzimg); using basic bt2020->bt709 matrix '
            'conversion for HDR clips. Install ffmpeg with libzimg for optimal HDR tone mapping.',
            file=sys.stderr,
        )
        _ZSCALE_WARNED = True
    return 'scale=in_color_matrix=bt2020nc:out_color_matrix=bt709:out_range=tv,format=yuv420p'


def find_font_source(dst_name: str) -> str | None:
    """Locate a staged/cached/bundled open-source TTF/OTF file for `dst_name`."""
    rel = FONT_FILES.get(dst_name, '')
    roots = []
    env_dir = os.environ.get('REEL_MAKER_FONTS_DIR', '').strip()
    if env_dir:
        roots.append(os.path.expanduser(env_dir))
    roots.append(os.path.join(skill_root_dir(), 'assets', 'fonts'))
    roots.append(default_font_cache_dir())
    for root in roots:
        for cand in (
            os.path.join(root, dst_name),
            os.path.join(root, rel) if rel else '',
        ):
            if cand and os.path.isfile(cand) and os.path.getsize(cand) > 0:
                return cand
    return None


def _system_fallback_font(dst_name: str) -> str | None:
    """Best-effort system font fallback when open-source fonts have not been installed."""
    low = dst_name.lower()
    if any(k in low for k in ('mono', 'courier', 'vt323', 'silkscreen', 'specialelite')):
        fams = ('DejaVu Sans Mono', 'Menlo', 'Liberation Mono', 'Courier New')
    elif any(k in low for k in (
        'serif', 'playfair', 'prata', 'caslon', 'baskerville',
        'garamond', 'bodoni', 'cinzel', 'pinyon', 'cormorant',
    )):
        fams = ('DejaVu Serif', 'Georgia', 'Liberation Serif', 'Times New Roman')
    else:
        fams = ('DejaVu Sans', 'Helvetica Neue', 'Liberation Sans', 'Arial')
    if shutil.which('fc-match'):
        for fam in fams:
            r = subprocess.run(['fc-match', '-f', '%{file}', fam], capture_output=True, text=True)
            fb = r.stdout.strip()
            if r.returncode == 0 and fb and os.path.isfile(fb):
                return fb
    return None


def _write_fontconfig(work_dir: str, fdir: str) -> tuple[str, bool]:
    """Write {work_dir}/fonts.conf outside fonts/ so libass never scans XML."""
    cdir = os.path.join(work_dir, 'fc_cache')
    os.makedirs(cdir, exist_ok=True)
    inc = ''
    if os.path.isfile('/etc/fonts/fonts.conf'):
        inc = '  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n'
    conf = os.path.join(work_dir, 'fonts.conf')
    conf_xml = (
        '<?xml version="1.0"?>\n'
        '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n'
        '<fontconfig>\n'
        f'  <dir>{_xml_esc(os.path.abspath(fdir))}</dir>\n'
        f'  <cachedir>{_xml_esc(os.path.abspath(cdir))}</cachedir>\n'
        f'{inc}'
        '</fontconfig>\n'
    )
    existing = ''
    if os.path.isfile(conf):
        with open(conf, encoding='utf-8') as f:
            existing = f.read()
    wrote = existing != conf_xml
    if wrote:
        with open(conf, 'w', encoding='utf-8') as f:
            f.write(conf_xml)
    return os.path.abspath(conf), wrote


def ensure_fonts(work_dir: str) -> str:
    """Stage OFL/Apache fonts into {work}/fonts and write {work}/fonts.conf."""
    global _LAST_FC_CONF, _FONT_WARNED
    fdir = os.path.join(work_dir, 'fonts')
    os.makedirs(fdir, exist_ok=True)
    copied_any = False
    missing_names: list[str] = []
    for dst_name in FONT_FILES:
        dst = os.path.join(fdir, dst_name)
        if os.path.isfile(dst) and os.path.getsize(dst) > 0:
            continue
        src = find_font_source(dst_name)
        if src:
            shutil.copyfile(src, dst)
            copied_any = True
            continue
        missing_names.append(dst_name)
        fb = _system_fallback_font(dst_name)
        if fb:
            shutil.copyfile(fb, dst)
            copied_any = True

    if missing_names and not _FONT_WARNED:
        print(
            f'WARN: {len(missing_names)}/{len(FONT_FILES)} open-source fonts not found locally '
            '(using system fallback). For authentic typography across all 20 styles, run:\n'
            '  python3 scripts/reel_maker.py setup-fonts',
            file=sys.stderr,
        )
        _FONT_WARNED = True

    conf, wrote_conf = _write_fontconfig(work_dir, fdir)
    _LAST_FC_CONF = conf
    if copied_any or wrote_conf:
        _FC_FONT_CACHE.pop(_LAST_FC_CONF, None)
        if shutil.which('fc-cache'):
            subprocess.run(['fc-cache', fdir], env=font_env(fdir), capture_output=True, text=True)
    return fdir


def cmd_fonts(args: argparse.Namespace) -> None:
    work = check_safe_workdir(args.work_dir)
    fdir = ensure_fonts(work)
    n = sum(1 for fn in os.listdir(fdir) if fn.lower().endswith(('.ttf', '.otf')))
    print(f'Staged {n} fonts in {fdir}')


def _is_valid_font_bytes(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] in (b'\x00\x01\x00\x00', b'OTTO', b'true', b'ttcf')


def cmd_setup_fonts(args: argparse.Namespace) -> None:
    """Install the 43 OFL/Apache Google Fonts from a local folder or GitHub."""
    dest = os.path.abspath(os.path.expanduser(args.cache_dir or default_font_cache_dir()))
    os.makedirs(dest, exist_ok=True)
    from_dir = os.path.abspath(os.path.expanduser(args.from_dir)) if args.from_dir else ''
    installed = 0
    skipped = 0
    failed: list[str] = []

    for dst_name, rel in FONT_FILES.items():
        out_path = os.path.join(dest, dst_name)
        if not args.force and os.path.isfile(out_path) and os.path.getsize(out_path) > 0:
            skipped += 1
            continue
        if from_dir:
            src = None
            for cand in (os.path.join(from_dir, dst_name), os.path.join(from_dir, rel)):
                if os.path.isfile(cand) and os.path.getsize(cand) > 0:
                    src = cand
                    break
            if src:
                shutil.copyfile(src, out_path)
                installed += 1
            else:
                failed.append(dst_name)
            continue

        url = f'https://raw.githubusercontent.com/google/fonts/main/{urllib.parse.quote(rel)}'
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != 'https' or parsed.netloc != 'raw.githubusercontent.com':
            die(f'Refusing unexpected font URL: {url}')
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'reel-maker-setup-fonts/1.0'})
            with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
                data = resp.read()
            if not _is_valid_font_bytes(data):
                failed.append(f'{dst_name} (invalid font header)')
                continue
            with open(out_path, 'wb') as f:
                f.write(data)
            installed += 1
        except Exception as exc:  # noqa: BLE001
            failed.append(f'{dst_name} ({exc})')

    print(f'Font setup complete in {dest}: installed={installed}, already_present={skipped}, failed={len(failed)}')
    if failed:
        for item in failed[:15]:
            print(f'  MISSING: {item}', file=sys.stderr)
        sys.exit(1)
