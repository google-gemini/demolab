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

"""Offline end-to-end smoke test for reel-maker using synthetic FFmpeg media."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(SKILL_DIR, 'scripts', 'reel_maker.py')
PY = sys.executable


def run(args: list[str], env: dict[str, str] | None = None, check: bool = True) -> subprocess.CompletedProcess:
    cmd = [PY, '-B', CLI, *args]
    r = subprocess.run(cmd, env=env, text=True, capture_output=True)
    if check and r.returncode != 0:
        print(f'FAILED: {" ".join(cmd)}', file=sys.stderr)
        print('STDOUT:\n', r.stdout, file=sys.stderr)
        print('STDERR:\n', r.stderr, file=sys.stderr)
        sys.exit(r.returncode)
    return r


def make_synthetic_media(raw_dir: str) -> str:
    os.makedirs(raw_dir, exist_ok=True)
    # 2 short vertical videos with moving testsrc2 + stereo tone
    for idx, dur in ((1, '2.5'), (2, '2.5')):
        out = os.path.join(raw_dir, f'clip_{idx:02d}.mp4')
        subprocess.run([
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-f', 'lavfi', '-i', f'testsrc2=size=540x960:rate=30:duration={dur}',
            '-f', 'lavfi', '-i', f'sine=frequency={330 + idx * 110}:sample_rate=48000:duration={dur}',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-ac', '2', '-ar', '48000', out,
        ], check=True)
    # 2 crisp vertical gradient photos
    for idx, grad in ((1, 'gradient:#1D5B79-#EFAA6A'), (2, 'gradient:#2D4F3E-#E9C46A')):
        out = os.path.join(raw_dir, f'photo_{idx:02d}.jpg')
        subprocess.run(['magick', '-size', '1080x1920', grad, '-quality', '90', out], check=True)
    # 6s synthetic 120 BPM beat track (2 beats/sec pulse)
    beat_wav = os.path.join(raw_dir, 'beat_120.wav')
    expr = '0.6*sin(2*PI*90*t)*exp(-mod(t,0.5)/0.06)+0.15*sin(2*PI*220*t)'
    subprocess.run([
        'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
        '-f', 'lavfi', '-i', f"aevalsrc='{expr}':s=48000:d=6.0",
        '-ac', '2', '-ar', '48000', beat_wav,
    ], check=True)
    return beat_wav


def main() -> None:
    env = dict(os.environ)
    keep_dir = os.environ.get('SMOKE_OUT_DIR', '').strip()
    tmp_ctx = None
    if keep_dir:
        os.makedirs(keep_dir, exist_ok=True)
        root = keep_dir
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix='reel_maker_smoke_')
        root = tmp_ctx.name

    try:
        raw_dir = os.path.join(root, 'raw')
        work_dir = os.path.join(root, 'work')
        beat_wav = make_synthetic_media(raw_dir)
        print('[OK] generated synthetic media')

        # 1. doctor
        dr = run(['doctor', '--json'], env=env)
        djson = json.loads(dr.stdout)
        assert djson['ok'], f'doctor failed: {djson}'
        print('[OK] doctor')

        # 2. list-styles & describe-style
        ls = run(['list-styles', '--json'], env=env)
        styles = json.loads(ls.stdout)
        assert len(styles.get('styles', styles)) >= 5
        ds = run(['describe-style', 'sunlit_postcard'], env=env)
        assert 'sunlit_postcard' in ds.stdout and 'Matching Soundtrack Prompt' in ds.stdout
        print('[OK] list-styles & describe-style')

        # 3. ingest
        run(['ingest', '--input-dir', raw_dir, '--work-dir', work_dir, '--workers', '2'], env=env)
        man = json.load(open(os.path.join(work_dir, 'manifest.json'), encoding='utf-8'))
        assert len(man['videos']) == 2 and len(man['photos']) == 2
        print('[OK] ingest')

        # 4. select
        run(['select', '--work-dir', work_dir, '--vibe', 'sunlit_postcard'], env=env)
        assert os.path.isfile(os.path.join(work_dir, 'selection_sunlit_postcard.json'))
        print('[OK] select')

        # 5. beats
        beats_json = os.path.join(work_dir, 'beats.json')
        run(['beats', '--audio', beat_wav, '--bpm-min', '100', '--bpm-max', '140', '--out', beats_json], env=env)
        assert os.path.isfile(beats_json)
        print('[OK] beats')

        # 6. preview-styles (3 cards for speed)
        prev_jpg = os.path.join(work_dir, 'out', 'preview_3.jpg')
        run([
            'preview-styles', '--work-dir', work_dir,
            '--input', os.path.join(raw_dir, 'photo_01.jpg'),
            '--styles', 'sunlit_postcard,print_toss,comic_freeze',
            '--title', 'Weekend', '--subtitle', '2026',
            '--out', prev_jpg,
        ], env=env)
        assert os.path.isfile(prev_jpg) and os.path.getsize(prev_jpg) > 5000
        print('[OK] preview-styles')

        # 7. validate-edl (valid + expected failure on unknown vibe)
        edl = {
            'slug': 'smoke',
            'vibe': 'sunlit_postcard',
            'music': {'path': beat_wav, 'src_start': 0.0, 'offset': 0.0, 'envelope': [[0.0, -4.0], [3.5, -4.0]]},
            'shots': [
                {'src': 'V01', 't0': 0.0, 't1': 1.5, 'ss': 0.2, 'se': 1.7, 'vol': 0.0},
                {'src': 'P01', 't0': 1.5, 't1': 2.5, 'motion': 'zoom_in'},
                {'src': 'V02', 't0': 2.5, 't1': 4.0, 'ss': 0.2, 'se': 1.7, 'vol': 0.0},
            ],
            'title': {'text': 'WEEKEND', 'subtitle': 'CITY ESCAPE', 't0': 0.1, 't1': 1.4},
            'subtitles': [{'text': 'Golden hour starts here', 't0': 1.6, 't1': 3.6}],
            'cover_time': 0.8,
        }
        edl_path = os.path.join(work_dir, 'edl.json')
        with open(edl_path, 'w', encoding='utf-8') as f:
            json.dump(edl, f, indent=2)
        run(['validate-edl', '--work-dir', work_dir, '--edl', edl_path], env=env)

        bad_edl = os.path.join(work_dir, 'bad_edl.json')
        with open(bad_edl, 'w', encoding='utf-8') as f:
            json.dump({'vibe': 'nonexistent_style', 'shots': []}, f)
        r_bad = run(['validate-edl', '--work-dir', work_dir, '--edl', bad_edl], env=env, check=False)
        assert r_bad.returncode != 0
        print('[OK] validate-edl (valid + negative check)')

        # 8. render
        run([
            'render', '--work-dir', work_dir, '--edl', edl_path,
            '--preset', 'ultrafast', '--workers', '2', '--also-nomusic',
        ], env=env)
        mp4 = os.path.join(work_dir, 'out', 'smoke_reel.mp4')
        cov = os.path.join(work_dir, 'out', 'smoke_cover.jpg')
        nm = os.path.join(work_dir, 'out', 'smoke_reel_nomusic.mp4')
        for p in (mp4, cov, nm):
            assert os.path.isfile(p) and os.path.getsize(p) > 5000, f'Missing output: {p}'
        print(f'[OK] render ({os.path.getsize(mp4):,} B)')

        # 9. qa (--platform x and --platform all)
        for plat in ('x', 'all'):
            run(['qa', '--work-dir', work_dir, '--video', mp4, '--edl', edl_path, '--platform', plat], env=env)
        for fn in ('safezone_check.jpg', 'mobile_360px.jpg', 'storyboard.jpg', 'review_proxy.mp4'):
            p = os.path.join(work_dir, 'out', 'qa', fn)
            assert os.path.isfile(p) and os.path.getsize(p) > 1000, f'Missing QA output: {p}'
        print('[OK] qa (x + all, incl. mobile_360px.jpg)')
        print('ALL REEL-MAKER SMOKE TESTS PASSED!')
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


if __name__ == '__main__':
    main()
