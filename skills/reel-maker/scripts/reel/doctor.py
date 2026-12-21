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

"""Environment and dependency preflight checker for reel-maker."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

from .config import FONT_FILES
from .core import find_font_source, has_ffmpeg_filter


def _first_line(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        out = (r.stdout or r.stderr or '').strip()
        return out.splitlines()[0] if out else ''
    except Exception:  # noqa: BLE001
        return ''


def _has_ffmpeg_encoder(name: str) -> bool:
    if not shutil.which('ffmpeg'):
        return False
    r = subprocess.run(
        ['ffmpeg', '-nostdin', '-hide_banner', '-encoders'],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return False
    return bool(re.search(rf'^\s*[VAS][A-Z.]{{3,}}\s+{re.escape(name)}\b', r.stdout, re.M))


def _check_im7() -> tuple[bool, str]:
    if not shutil.which('magick'):
        if shutil.which('convert'):
            return False, 'only ImageMagick 6 (convert) found; ImageMagick 7 (magick) is required'
        return False, 'magick not found on PATH'
    ver = _first_line(['magick', '-version'])
    m = re.search(r'ImageMagick\s+(\d+)\.(\d+)', ver)
    if m and int(m.group(1)) >= 7:
        return True, ver
    return False, f'expected ImageMagick 7+, got: {ver or "unknown"}'


def _check_ffmpeg() -> tuple[bool, str]:
    if not shutil.which('ffmpeg'):
        return False, 'ffmpeg not found on PATH'
    ver = _first_line(['ffmpeg', '-nostdin', '-version'])
    m = re.search(r'ffmpeg version\s+n?(\d+)\.(\d+)', ver)
    if m:
        maj, minor = int(m.group(1)), int(m.group(2))
        if (maj, minor) < (5, 1):
            return False, f'{ver} (requires >= 5.1 for -fps_mode)'
    return True, ver or 'ffmpeg present'


def run_doctor() -> dict:
    py_ok = sys.version_info >= (3, 10)
    ff_ok, ff_msg = _check_ffmpeg()
    fp_ok = bool(shutil.which('ffprobe'))
    fp_msg = _first_line(['ffprobe', '-version']) if fp_ok else 'ffprobe not found on PATH'
    x264_ok = _has_ffmpeg_encoder('libx264')
    aac_ok = _has_ffmpeg_encoder('aac')
    mp3_ok = _has_ffmpeg_encoder('libmp3lame')
    zscale_ok = has_ffmpeg_filter('zscale') and has_ffmpeg_filter('tonemap')
    ass_ok = has_ffmpeg_filter('subtitles')
    dt_ok = has_ffmpeg_filter('drawtext')
    im_ok, im_msg = _check_im7()

    present_fonts = [fn for fn in FONT_FILES if find_font_source(fn)]
    fonts_ok = len(present_fonts) == len(FONT_FILES)

    checks = [
        {'name': 'python>=3.10', 'required': True, 'ok': py_ok, 'detail': sys.version.split()[0]},
        {'name': 'ffmpeg>=5.1', 'required': True, 'ok': ff_ok, 'detail': ff_msg},
        {'name': 'ffprobe', 'required': True, 'ok': fp_ok, 'detail': fp_msg},
        {'name': 'ffmpeg:libx264', 'required': True, 'ok': x264_ok, 'detail': 'installed' if x264_ok else 'missing'},
        {'name': 'ffmpeg:aac', 'required': True, 'ok': aac_ok, 'detail': 'installed' if aac_ok else 'missing'},
        {'name': 'ffmpeg:drawtext', 'required': True, 'ok': dt_ok, 'detail': 'installed' if dt_ok else 'missing (needs libfreetype)'},
        {'name': 'ffmpeg:subtitles', 'required': False, 'ok': ass_ok, 'detail': 'installed' if ass_ok else 'missing (needed for ASS captions)'},
        {'name': 'ffmpeg:zscale+tonemap', 'required': False, 'ok': zscale_ok, 'detail': 'installed' if zscale_ok else 'missing (HDR clips will use basic matrix fallback)'},
        {'name': 'ffmpeg:libmp3lame', 'required': False, 'ok': mp3_ok, 'detail': 'installed' if mp3_ok else 'missing (needed for MP3 preview/QA export)'},
        {'name': 'imagemagick>=7', 'required': True, 'ok': im_ok, 'detail': im_msg},
        {'name': 'fonts', 'required': False, 'ok': fonts_ok, 'detail': f'{len(present_fonts)}/{len(FONT_FILES)} staged/cached'},
    ]

    hints: list[str] = []
    if not (ff_ok and fp_ok and im_ok and x264_ok and dt_ok):
        hints.append('macOS:   brew install ffmpeg imagemagick')
        hints.append('Linux:   install FFmpeg >= 5.1 (with libx264, freetype, libass, libzimg) and ImageMagick 7 (magick)')
        hints.append('Windows: run inside WSL2 (Ubuntu/Debian) or install FFmpeg + ImageMagick 7 on PATH')
    if not fonts_ok:
        hints.append('Fonts:   python3 scripts/reel_maker.py setup-fonts  (downloads 43 OFL/Apache Google Fonts to ~/.cache/reel-maker/fonts)')

    req_ok = all(c['ok'] for c in checks if c['required'])
    return {'ok': req_ok, 'checks': checks, 'hints': hints}


def cmd_doctor(args: argparse.Namespace) -> None:
    report = run_doctor()
    if getattr(args, 'json', False):
        print(json.dumps(report, indent=2))
    else:
        print('=== REEL-MAKER DOCTOR ===')
        for c in report['checks']:
            tag = 'PASS' if c['ok'] else ('FAIL' if c['required'] else 'WARN')
            print(f"  [{tag}] {c['name']:24s} {c['detail']}")
        if report['hints']:
            print('\nRecommended next steps:')
            for h in report['hints']:
                print(f'  {h}')
        print(f"\nStatus: {'READY' if report['ok'] else 'MISSING REQUIRED DEPENDENCIES'}")
    if not report['ok']:
        sys.exit(1)
