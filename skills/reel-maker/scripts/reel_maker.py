#!/usr/bin/env python3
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

"""Zero-pip-dependency CLI for turning mixed photos and videos into vertical social reels.

Subcommands:
  doctor          Verify Python, FFmpeg, ImageMagick 7, and fonts.
  setup-fonts     Install the 43 OFL/Apache Google Fonts into the local cache.
  ingest          Probe videos & photos (incl. HEIC/HDR), build sheets, proxies, signals.
  select          Curate per-style asset subsets and assign named structural slots.
  filmstrip       Render a fine-grained timestamped filmstrip for a video window.
  envelope        Print a compact RMS dB envelope for dialogue cut timing.
  beats           Analyze a music track's energy, LUFS, BPM, and beat grid.
  fonts           Stage open-source OFL/Apache fonts + fonts.conf into work/.
  list-styles     List all 20 signature styles grouped into 5 mood families (--json).
  describe-style  Print one style's playbook for on-demand low-context loading.
  preview-styles  Render a labeled preview grid (up to 5x4) of signature styles on one frame.
  validate-edl    Validate edl.json against manifest.json without rendering.
  render          Validate edl.json and render a vertical 1080x1920 MP4 + 3:4 cover.
  qa              Verify specs, LUFS, hook, contrast, 360px mobile strip, and safe zones.
"""

from __future__ import annotations

import argparse
import os
import sys

# Ensure sibling package `reel` is importable regardless of current working directory.
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from reel.audio import cmd_beats, cmd_envelope, cmd_filmstrip  # noqa: E402
from reel.config import PLATFORM_SAFE_ZONES, STYLE_ORDER  # noqa: E402
from reel.core import cmd_fonts, cmd_setup_fonts  # noqa: E402
from reel.doctor import cmd_doctor  # noqa: E402
from reel.ingest import cmd_ingest  # noqa: E402
from reel.preview import cmd_describe_style, cmd_list_styles, cmd_preview_styles  # noqa: E402
from reel.qa import cmd_qa  # noqa: E402
from reel.render import cmd_render, cmd_validate_edl  # noqa: E402
from reel.select import cmd_select  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('doctor', help='Check FFmpeg, ImageMagick 7, and fonts')
    p.add_argument('--json', action='store_true', help='Emit machine-readable JSON')
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser('setup-fonts', help='Download or copy the 43 OFL/Apache Google Fonts into cache')
    p.add_argument('--cache-dir', default='', help='Destination folder (default ~/.cache/reel-maker/fonts)')
    p.add_argument('--from-dir', default='', help='Copy offline from an existing flat or google/fonts folder')
    p.add_argument('--force', action='store_true', help='Overwrite existing cached font files')
    p.set_defaults(func=cmd_setup_fonts)

    p = sub.add_parser('ingest', help='Probe videos & photos, build sheets, proxies, mp3s, signals')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--input-dir', default='', help='Local folder of photos/videos (defaults to {work-dir}/raw)')
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--signals-only', action='store_true', help='Recompute signals on existing manifest.json')
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser('select', help='Curate per-style asset subsets and assign named structural slots')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--vibe', required=True, choices=[*STYLE_ORDER, 'all'])
    p.add_argument('--tags', default='', help='Path to asset_tags.json (defaults to {work-dir}/asset_tags.json)')
    p.add_argument('--min-assets', type=int, default=None)
    p.add_argument('--max-assets', type=int, default=None)
    p.add_argument('--out', default='')
    p.set_defaults(func=cmd_select)

    p = sub.add_parser('filmstrip', help='Render a fine-grained timestamped filmstrip')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--video', required=True)
    p.add_argument('--start', type=float, required=True)
    p.add_argument('--dur', type=float, required=True)
    p.add_argument('--fps', type=float, default=4.0)
    p.add_argument('--cols', type=int, default=8)
    p.add_argument('--crop', default='')
    p.add_argument('--out', required=True)
    p.set_defaults(func=cmd_filmstrip)

    p = sub.add_parser('envelope', help='Print RMS dB audio envelope for dialogue timing')
    p.add_argument('--input', required=True)
    p.add_argument('--start', type=float, default=0.0)
    p.add_argument('--end', type=float, default=None)
    p.add_argument('--step', type=float, default=0.2)
    p.set_defaults(func=cmd_envelope)

    p = sub.add_parser('beats', help='Analyze music energy, LUFS, BPM, and beat grid')
    p.add_argument('--audio', required=True)
    p.add_argument('--grid-start', type=float, default=None)
    p.add_argument('--grid-end', type=float, default=None)
    p.add_argument('--bpm-min', type=float, default=75.0)
    p.add_argument('--bpm-max', type=float, default=145.0)
    p.add_argument('--out', default='')
    p.set_defaults(func=cmd_beats)

    p = sub.add_parser('fonts', help='Stage open-source OFL/Apache fonts and fonts.conf into work/')
    p.add_argument('--work-dir', required=True)
    p.set_defaults(func=cmd_fonts)

    p = sub.add_parser('list-styles', help='List all 20 styles grouped into 5 mood families')
    p.add_argument('--json', action='store_true')
    p.set_defaults(func=cmd_list_styles)

    p = sub.add_parser('describe-style', help='Print one style playbook (on-demand context loading)')
    p.add_argument('vibe', choices=list(STYLE_ORDER))
    p.set_defaults(func=cmd_describe_style)

    p = sub.add_parser('preview-styles', help='Render a labeled preview grid (up to 5x4) of signature styles')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--input', required=True, help='Source image or video frame')
    p.add_argument('--ss', type=float, default=1.0, help='Timestamp (s) when --input is a video')
    p.add_argument('--title', default='Coastline')
    p.add_argument('--subtitle', default='AUTUMN 2026')
    p.add_argument('--styles', default='all')
    p.add_argument('--out', default='')
    p.add_argument('--out-dir', default='')
    p.set_defaults(func=cmd_preview_styles)

    p = sub.add_parser('validate-edl', help='Validate edl.json against manifest.json without rendering')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--edl', required=True)
    p.set_defaults(func=cmd_validate_edl)

    p = sub.add_parser('render', help='Render a vertical 9:16 social-video MP4 from edl.json')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--edl', required=True)
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--preset', default='slow', choices=['ultrafast', 'veryfast', 'fast', 'medium', 'slow'])
    p.add_argument('--max-mb', type=float, default=29.2)
    p.add_argument('--also-nomusic', action='store_true')
    p.add_argument('--force', action='store_true')
    p.set_defaults(func=cmd_render)

    p = sub.add_parser('qa', help='Run video spec checks, contrast/hook checks, 360px preview, and safe zones')
    p.add_argument('--work-dir', required=True)
    p.add_argument('--video', required=True)
    p.add_argument('--edl', default='')
    p.add_argument('--max-mb', type=float, default=250.0)
    p.add_argument('--platform', default='reels', choices=sorted(PLATFORM_SAFE_ZONES))
    p.set_defaults(func=cmd_qa)

    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
