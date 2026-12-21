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
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time

from .config import AUDIO_EXTS, PHOTO_EXTS, VIDEO_EXTS
from .core import (
    check_safe_workdir,
    die,
    ensure_fonts,
    esc_filter_path,
    esc_magick,
    hdr_tonemap_filter,
    is_hdr_video,
    parse_exif_gps,
    pick_font,
    safe_filename,
)


def probe_video(path: str) -> dict[str, Any]:
    """Probe strictly allowlisted technical + date/GPS metadata (IPI-safe)."""
    cmd = [
        'ffprobe', '-v', 'error',
        '-show_entries',
        'stream=index,codec_name,codec_type,pix_fmt,width,height,r_frame_rate,'
        'avg_frame_rate,color_space,color_transfer,color_primaries,sample_rate,'
        'channels,duration:stream_side_data=rotation:format=duration,size:'
        'format_tags=creation_time,com.apple.quicktime.creationdate,'
        'com.apple.quicktime.location.ISO6709',
        '-of', 'json', path,
    ]
    d = json.loads(subprocess.check_output(cmd, text=True))
    vs = [s for s in d.get('streams', []) if s.get('codec_type') == 'video']
    aus = [s for s in d.get('streams', []) if s.get('codec_type') == 'audio']
    v = vs[0] if vs else {}
    a = aus[0] if aus else {}
    rot = 0
    for sd in v.get('side_data_list', []):
        if 'rotation' in sd:
            rot = int(round(float(sd['rotation'])))
    w, h = int(v.get('width', 0)), int(v.get('height', 0))
    dw, dh = (h, w) if abs(rot) in (90, 270) else (w, h)
    tags = d.get('format', {}).get('tags') or {}
    cdate = (
        tags.get('com.apple.quicktime.creationdate')
        or tags.get('creation_time')
        or ''
    )
    loc = tags.get('com.apple.quicktime.location.ISO6709', '')
    dur = float(d.get('format', {}).get('duration') or v.get('duration') or 0.0)
    orient = 'V' if dh > dw * 1.05 else ('H' if dw > dh * 1.05 else 'SQ')
    info = {
        'kind': 'video',
        'name': os.path.basename(path),
        'dur': round(dur, 3),
        'w': dw,
        'h': dh,
        'orient': orient,
        'rot': rot,
        'codec': v.get('codec_name', ''),
        'pix_fmt': v.get('pix_fmt', ''),
        'fps': v.get('avg_frame_rate', ''),
        'r_fps': v.get('r_frame_rate', ''),
        'color_space': v.get('color_space', ''),
        'color_transfer': v.get('color_transfer', ''),
        'color_primaries': v.get('color_primaries', ''),
        'has_audio': bool(aus),
        'a_sr': a.get('sample_rate'),
        'a_ch': a.get('channels'),
        'date': cdate[:25],
        'gps': loc[:40],
        'size': os.path.getsize(path),
    }
    info['hdr'] = is_hdr_video(info)
    return info


def probe_and_normalize_photo(src: str, norm_dir: str) -> dict[str, Any]:
    """Read EXIF date/GPS and convert (incl. HEIC/DNG/EXIF rotation) to sRGB JPG."""
    name = os.path.basename(src)
    fmt = (
        '%w|%h|%[EXIF:DateTimeOriginal]|%[EXIF:GPSLatitude]|'
        '%[EXIF:GPSLatitudeRef]|%[EXIF:GPSLongitude]|%[EXIF:GPSLongitudeRef]'
    )
    r = subprocess.run(
        ['magick', 'identify', '-format', fmt, f'{src}[0]'],
        capture_output=True, text=True,
    )
    cdate, gps = '', ''
    if r.returncode == 0 and '|' in r.stdout:
        parts = (r.stdout.strip().split('|') + [''] * 7)[:7]
        raw_dt = parts[2].strip()
        if re.match(r'^\d{4}:\d{2}:\d{2} \d{2}:\d{2}:\d{2}', raw_dt):
            cdate = raw_dt[:10].replace(':', '-') + 'T' + raw_dt[11:19]
        lat = parse_exif_gps(parts[3], parts[4])
        lon = parse_exif_gps(parts[5], parts[6])
        if lat is not None and lon is not None:
            gps = f'{lat:+.5f}{lon:+.5f}/'

    stem_hash = hashlib.sha256(name.encode()).hexdigest()[:8]
    stem = re.sub(r'[^A-Za-z0-9_-]', '_', os.path.splitext(name)[0])[:24]
    norm_path = os.path.join(norm_dir, f'{stem}_{stem_hash}.jpg')
    if not os.path.exists(norm_path):
        # Cap longest edge at 4096px for fast, crisp slow drift while keeping full quality.
        subprocess.run(
            [
                'magick', f'{src}[0]', '-auto-orient', '-colorspace', 'sRGB',
                '-resize', '4096x4096>', '-strip', '-quality', '94', norm_path,
            ],
            check=True, capture_output=True,
        )
    wh = subprocess.check_output(
        ['magick', 'identify', '-format', '%w %h', norm_path], text=True
    ).strip().split()
    w, h = int(wh[0]), int(wh[1])
    orient = 'V' if h > w * 1.05 else ('H' if w > h * 1.05 else 'SQ')
    return {
        'kind': 'photo',
        'name': name,
        'norm': os.path.basename(norm_path),
        'w': w,
        'h': h,
        'orient': orient,
        'date': cdate,
        'gps': gps,
        'size': os.path.getsize(src),
    }


def _clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def _parse_fps(val: Any, fallback: Any = None, default: float = 30.0) -> float:
    """Parse an ffprobe rational or numeric frame-rate string (e.g. '50/3', '29.97')."""
    for raw in (val, fallback):
        if raw is None or raw == '':
            continue
        try:
            if isinstance(raw, (int, float)):
                fv = float(raw)
            else:
                s = str(raw).strip()
                if '/' in s:
                    num_s, den_s = s.split('/', 1)
                    den = float(den_s)
                    if den <= 0.0:
                        continue
                    fv = float(num_s) / den
                else:
                    fv = float(s)
            if math.isfinite(fv) and fv > 0.0:
                return fv
        except (ValueError, ZeroDivisionError):
            continue
    return default


def _classify_brightness(mean_luma: float, mean_sat: float) -> str:
    if mean_luma < 52.0:
        return 'night'
    if mean_luma < 98.0:
        return 'dusk_moody'
    if mean_luma >= 162.0 or (mean_luma >= 135.0 and mean_sat >= 95.0):
        return 'bright_vivid'
    return 'day'


def _classify_motion(motion_score: float, is_photo: bool) -> str:
    if is_photo:
        return 'still'
    if motion_score < 6.0:
        return 'locked_off'
    if motion_score < 20.0:
        return 'gentle'
    if motion_score < 38.0:
        return 'handheld'
    return 'high_action'


def _classify_orientation(aspect_ratio: float) -> str:
    if aspect_ratio < 0.9:
        return 'portrait'
    if aspect_ratio > 1.1:
        return 'landscape'
    return 'square'


def _audio_signal_fields(
    has_audio: bool, mean_db: Any, max_db: Any,
) -> tuple[float | None, float | None, float | None]:
    if not has_audio or mean_db is None or max_db is None:
        return None, None, None
    try:
        rms = float(mean_db)
        peak = float(max_db)
    except (TypeError, ValueError):
        return None, None, None
    if not (math.isfinite(rms) and math.isfinite(peak)):
        return None, None, None
    return round(rms, 2), round(peak, 2), round(max(0.0, peak - rms), 2)


def _default_signals(item: dict[str, Any]) -> dict[str, Any]:
    """Safe neutral fallback signals when media analysis or legacy manifest data is absent."""
    is_photo = item.get('kind') == 'photo'
    w = int(item.get('w') or 0)
    h = int(item.get('h') or 0)
    if w > 0 and h > 0:
        ar = round(w / h, 3)
    else:
        ori_code = str(item.get('orient') or '')
        ar = 0.562 if ori_code == 'V' else (1.778 if ori_code == 'H' else 1.0)
    rms, peak, dyn = _audio_signal_fields(
        bool(item.get('has_audio')) and not is_photo,
        item.get('mean_db'),
        item.get('max_db'),
    )
    return {
        'mean_luma': 120.0,
        'p10_luma': 65.0,
        'p90_luma': 175.0,
        'contrast_span': 110.0,
        'mean_sat': 24.0,
        'brightness_bucket': 'day',
        'motion_score': 0.0 if is_photo else 18.0,
        'motion_bucket': 'still' if is_photo else 'gentle',
        'symmetry_score': 0.78,
        'aspect_ratio': ar,
        'orientation': _classify_orientation(ar),
        'audio_rms_db': rms,
        'audio_peak_db': peak,
        'audio_dynamic_db': dyn,
    }


def _probe_volumedetect(path: str) -> tuple[float | None, float | None]:
    r = subprocess.run(
        ['ffmpeg', '-nostdin', '-hide_banner', '-i', path, '-vn', '-af', 'volumedetect', '-f', 'null', '-'],
        capture_output=True, text=True,
    )
    mm = re.search(r'mean_volume:\s*([-\d.]+)', r.stderr)
    mx = re.search(r'max_volume:\s*([-\d.]+)', r.stderr)
    return (float(mm.group(1)) if mm else None), (float(mx.group(1)) if mx else None)


def _tv_luma_to_full(y: float) -> float:
    return _clamp((y - 16.0) * 255.0 / 219.0, 0.0, 255.0)


def _parse_signal_file(path: str, keys: tuple[str, ...]) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {k: [] for k in keys}
    if not os.path.exists(path):
        return out
    prefixes = {f'lavfi.signalstats.{k}=': k for k in keys}
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            for pref, k in prefixes.items():
                if line.startswith(pref):
                    try:
                        fv = float(line[len(pref):].strip())
                        if math.isfinite(fv):
                            out[k].append(fv)
                    except ValueError:
                        pass
                    break
    return out


def compute_asset_signals(
    item: dict[str, Any],
    media_path: str,
    *,
    using_proxy: bool = False,
    audio_fallback_path: str = '',
    scratch_dir: str = '',
) -> dict[str, Any]:
    """Compute fast, deterministic objective luma/sat/motion/symmetry/audio signals."""
    base = _default_signals(item)
    is_photo = item.get('kind') == 'photo'
    if not media_path or not os.path.isfile(media_path):
        return base

    own_tmp = not scratch_dir
    td = scratch_dir if scratch_dir else tempfile.mkdtemp(prefix='tr_sig_')
    tag = safe_filename(str(item.get('tag') or item.get('name') or 'asset'))
    f_luma = os.path.join(td, f'{tag}_luma.txt')
    f_mot = os.path.join(td, f'{tag}_mot.txt')
    f_sym = os.path.join(td, f'{tag}_sym.txt')
    try:
        pre_ops: list[str] = []
        if not is_photo:
            dur = float(item.get('dur') or 0.0)
            if 0.0 < dur < 2.0:
                sfps = _clamp(3.0 / max(dur, 0.25), 2.0, 4.0)
            else:
                sfps = 1.0
            pre_ops.append(f'fps={sfps:.3f}:start_time=0')
            pre_ops.append('trim=end_frame=12')
            pre_ops.append('setpts=PTS-STARTPTS')
            if using_proxy:
                w = int(item.get('w') or 0)
                h = int(item.get('h') or 0)
                if w > 0 and h > 0:
                    pw, ph = (360, 640) if item.get('orient') != 'H' else (640, 360)
                    sc = min(pw / w, ph / h)
                    cw = max(2, min(pw, int(round(w * sc)) & ~1))
                    ch = max(2, min(ph, int(round(h * sc)) & ~1))
                    if cw < pw - 2 or ch < ph - 2:
                        pre_ops.append(f'crop=min(iw\\,{cw}):min(ih\\,{ch}):(iw-ow)/2:(ih-oh)/2')
            elif item.get('hdr'):
                pre_ops.append(hdr_tonemap_filter())

        # Normalize to consistent BT.709 TV-range 96x96 so video and JPEG/PNG luma match.
        pre_ops.append('scale=96:96:flags=bilinear:out_range=tv')
        pre_ops.append('format=yuv420p')
        pre_str = ','.join(pre_ops)
        ef_luma = esc_filter_path(f_luma)
        ef_sym = esc_filter_path(f_sym)
        if is_photo:
            fc = (
                f'[0:v]{pre_str},split=2[s1][s3];'
                f"[s1]signalstats,metadata=mode=print:file='{ef_luma}',nullsink;"
                '[s3]scale=64:64:flags=bilinear,format=gray,split[a][b];'
                f"[b]hflip[bf];[a][bf]blend=all_mode=difference,signalstats,"
                f"metadata=mode=print:key=lavfi.signalstats.YAVG:file='{ef_sym}'[out]"
            )
            cmd = [
                'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error',
                '-i', media_path, '-frames:v', '1',
                '-filter_complex', fc, '-map', '[out]', '-f', 'null', '-',
            ]
        else:
            ef_mot = esc_filter_path(f_mot)
            fc = (
                f'[0:v]{pre_str},split=3[s1][s2][s3];'
                f"[s1]signalstats,metadata=mode=print:file='{ef_luma}',nullsink;"
                f"[s2]tblend=all_mode=difference,signalstats,"
                f"metadata=mode=print:key=lavfi.signalstats.YAVG:file='{ef_mot}',nullsink;"
                '[s3]scale=64:64:flags=bilinear,format=gray,split[a][b];'
                f"[b]hflip[bf];[a][bf]blend=all_mode=difference,signalstats,"
                f"metadata=mode=print:key=lavfi.signalstats.YAVG:file='{ef_sym}'[out]"
            )
            cmd = [
                'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error',
                '-i', media_path, '-an',
                '-filter_complex', fc, '-map', '[out]', '-f', 'null', '-',
            ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            ls = _parse_signal_file(f_luma, ('YAVG', 'YLOW', 'YHIGH', 'SATAVG'))
            if ls['YAVG']:
                mean_luma = round(_tv_luma_to_full(sum(ls['YAVG']) / len(ls['YAVG'])), 2)
                p10_luma = round(
                    _tv_luma_to_full(sum(ls['YLOW']) / len(ls['YLOW'])) if ls['YLOW'] else mean_luma, 2,
                )
                p90_luma = round(
                    _tv_luma_to_full(sum(ls['YHIGH']) / len(ls['YHIGH'])) if ls['YHIGH'] else mean_luma, 2,
                )
                mean_sat = round(
                    _clamp(sum(ls['SATAVG']) / len(ls['SATAVG']), 0.0, 255.0) if ls['SATAVG'] else 0.0, 2,
                )
                base['mean_luma'] = mean_luma
                base['p10_luma'] = p10_luma
                base['p90_luma'] = p90_luma
                base['contrast_span'] = round(max(0.0, p90_luma - p10_luma), 2)
                base['mean_sat'] = mean_sat
                base['brightness_bucket'] = _classify_brightness(mean_luma, mean_sat)
            if not is_photo:
                ms = _parse_signal_file(f_mot, ('YAVG',))['YAVG']
                mot = round(_clamp(sum(ms) / len(ms), 0.0, 255.0), 2) if ms else 0.0
                base['motion_score'] = mot
                base['motion_bucket'] = _classify_motion(mot, is_photo=False)
            ss = _parse_signal_file(f_sym, ('YAVG',))['YAVG']
            if ss:
                mid_mad = ss[len(ss) // 2]
                base['symmetry_score'] = round(_clamp(1.0 - mid_mad / 255.0, 0.0, 1.0), 4)
    finally:
        if own_tmp:
            shutil.rmtree(td, ignore_errors=True)

    if not is_photo and item.get('has_audio'):
        mean_db, max_db = item.get('mean_db'), item.get('max_db')
        if mean_db is None or max_db is None:
            ap = audio_fallback_path if audio_fallback_path and os.path.isfile(audio_fallback_path) else media_path
            mean_db, max_db = _probe_volumedetect(ap)
            if mean_db is not None and item.get('mean_db') is None:
                item['mean_db'] = mean_db
            if max_db is not None and item.get('max_db') is None:
                item['max_db'] = max_db
        rms, peak, dyn = _audio_signal_fields(True, mean_db, max_db)
        base['audio_rms_db'] = rms
        base['audio_peak_db'] = peak
        base['audio_dynamic_db'] = dyn
    return base


def _populate_manifest_signals(
    manifest: dict[str, Any], work: str, raw_dir: str, workers: int,
) -> list[str]:
    """Compute/refresh 'signals' on every video and photo in manifest using a thread pool."""
    errors: list[str] = []
    videos = manifest.get('videos') or []
    photos = manifest.get('photos') or []
    with tempfile.TemporaryDirectory(prefix='tr_sigs_') as td:
        def _do_video(v: dict[str, Any]) -> None:
            tag = v.get('tag', '')
            proxy = os.path.join(work, 'proxies', f'{tag}.mp4') if tag else ''
            raw = os.path.join(raw_dir, v['name']) if raw_dir and v.get('name') else ''
            aud = os.path.join(work, 'audio', f'{tag}.mp3') if tag else ''
            if proxy and os.path.isfile(proxy):
                v['signals'] = compute_asset_signals(
                    v, proxy, using_proxy=True,
                    audio_fallback_path=aud if os.path.isfile(aud) else (raw if os.path.isfile(raw) else proxy),
                    scratch_dir=td,
                )
            elif raw and os.path.isfile(raw):
                v['signals'] = compute_asset_signals(
                    v, raw, using_proxy=False,
                    audio_fallback_path=aud if os.path.isfile(aud) else raw,
                    scratch_dir=td,
                )
            else:
                v['signals'] = _default_signals(v)
                errors.append(f"signals {tag or v.get('name')}: media file missing; used defaults")

        def _do_photo(p: dict[str, Any]) -> None:
            tag = p.get('tag', '')
            norm = os.path.join(work, 'photos_norm', p['norm']) if p.get('norm') else ''
            raw = os.path.join(raw_dir, p['name']) if raw_dir and p.get('name') else ''
            if norm and os.path.isfile(norm):
                p['signals'] = compute_asset_signals(p, norm, using_proxy=False, scratch_dir=td)
            elif raw and os.path.isfile(raw):
                p['signals'] = compute_asset_signals(p, raw, using_proxy=False, scratch_dir=td)
            else:
                p['signals'] = _default_signals(p)
                errors.append(f"signals {tag or p.get('name')}: photo file missing; used defaults")

        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            futs = [*(ex.submit(_do_video, v) for v in videos), *(ex.submit(_do_photo, p) for p in photos)]
            for fut in futs:
                try:
                    fut.result()
                except Exception as exc:  # noqa: BLE001
                    errors.append(f'signals: {exc}')
    return errors


def cmd_ingest(args: argparse.Namespace) -> None:
    t_start = time.monotonic()
    work = check_safe_workdir(args.work_dir)
    if getattr(args, 'signals_only', False):
        mpath = os.path.join(work, 'manifest.json')
        if not os.path.isfile(mpath):
            die(f'--signals-only requires an existing manifest.json: {mpath}')
        with open(mpath, encoding='utf-8') as f:
            manifest = json.load(f)
        raw_dir = (
            os.path.realpath(args.input_dir)
            if args.input_dir
            else str(manifest.get('raw_dir') or os.path.join(work, 'raw'))
        )
        sig_errors = _populate_manifest_signals(manifest, work, raw_dir, args.workers)
        with open(mpath, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2)
        nv = len(manifest.get('videos') or [])
        np_ = len(manifest.get('photos') or [])
        print(
            f'Updated signals for {nv} videos and {np_} photos in {time.monotonic() - t_start:.2f}s '
            '(existing sheets/proxies/audio untouched).'
        )
        for e in sig_errors:
            print(f'WARN: {e}')
        return

    raw_dir = os.path.realpath(args.input_dir) if args.input_dir else os.path.join(work, 'raw')
    if not os.path.isdir(raw_dir):
        die(f'Input directory does not exist: {raw_dir}')

    for sub in ('proxies', 'sheets', 'audio', 'photos_norm', 'work', 'out'):
        os.makedirs(os.path.join(work, sub), exist_ok=True)
    fdir = ensure_fonts(work)
    mono = pick_font(fdir, 'DMMono-Medium.ttf')

    vid_files, pho_files, aud_files = [], [], []
    for fn in sorted(os.listdir(raw_dir)):
        if fn.startswith('.'):
            continue
        p = os.path.join(raw_dir, fn)
        if not os.path.isfile(p):
            continue
        ext = os.path.splitext(fn)[1].lower()
        if ext in VIDEO_EXTS:
            vid_files.append(p)
        elif ext in PHOTO_EXTS:
            pho_files.append(p)
        elif ext in AUDIO_EXTS:
            aud_files.append(fn)

    if not vid_files and not pho_files:
        die(f'No supported video or photo files found in {raw_dir}')

    videos: list[dict[str, Any]] = []
    photos: list[dict[str, Any]] = []
    errors: list[str] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        vfuts = {ex.submit(probe_video, p): p for p in vid_files}
        for fut, p in vfuts.items():
            try:
                videos.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                errors.append(f'video {os.path.basename(p)}: {exc}')
        pfuts = {
            ex.submit(probe_and_normalize_photo, p, os.path.join(work, 'photos_norm')): p
            for p in pho_files
        }
        for fut, p in pfuts.items():
            try:
                photos.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                errors.append(f'photo {os.path.basename(p)}: {exc}')

    videos.sort(key=lambda x: (x['date'] or '9999', x['name'].lower()))
    photos.sort(key=lambda x: (x['date'] or '9999', x['name'].lower()))

    # Flag mobile motion photo pairs (same stem photo + <= 3.5s video).
    photo_stems = {os.path.splitext(p['name'])[0].lower(): p['name'] for p in photos}
    for v in videos:
        st = os.path.splitext(v['name'])[0].lower()
        if st in photo_stems and v['dur'] <= 3.5:
            v['live_photo_of'] = photo_stems[st]

    for i, v in enumerate(videos, 1):
        v['tag'] = f'V{i:02d}'
    for i, p in enumerate(photos, 1):
        p['tag'] = f'P{i:02d}'

    # Build video proxies, contact sheets, and standalone mp3s in parallel.
    def prep_video(v: dict[str, Any]) -> dict[str, Any]:
        src = os.path.join(raw_dir, v['name'])
        tag = v['tag']
        dur = max(v['dur'], 0.2)
        tm = f'{hdr_tonemap_filter()},' if v['hdr'] else ''
        pw, ph = (360, 640) if v['orient'] != 'H' else (640, 360)
        proxy = os.path.join(work, 'proxies', f'{tag}.mp4')
        vf_p = (
            f'scale={pw}:{ph}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
            f'{tm}pad={pw}:{ph}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,format=yuv420p'
        )
        cmd_p = [
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-i', src, '-vf', vf_p, '-r', '24',
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '28',
        ]
        if v['has_audio']:
            cmd_p += ['-c:a', 'aac', '-b:a', '64k', '-ar', '24000', '-ac', '1']
        else:
            cmd_p += ['-an']
        cmd_p += ['-movflags', '+faststart', proxy]
        subprocess.run(cmd_p, check=True, capture_output=True)

        if dur <= 3.0:
            n, cols, rows = 6, 6, 1
        elif dur <= 10.0:
            n, cols, rows = 10, 5, 2
        elif dur <= 16.0:
            n, cols, rows = 12, 6, 2
        else:
            n, cols, rows = 16, 8, 2
        tw, th = (200, 356) if v['orient'] != 'H' else (280, 158)
        sheet = os.path.join(work, 'sheets', f'{tag}.jpg')
        vf_s = (
            f'fps={n / dur:.5f},'
            f'scale={tw}:{th}:force_original_aspect_ratio=decrease:force_divisible_by=2,'
            f'{tm}pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,'
            f"drawtext=fontfile='{esc_filter_path(mono)}':text='%{{pts\\:flt}}s':"
            'x=5:y=5:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.75,'
            f'tile={cols}x{rows}:padding=3:color=black'
        )
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-i', src, '-vf', vf_s, '-frames:v', '1', '-q:v', '3', sheet],
            check=True, capture_output=True,
        )

        v['mean_db'] = None
        v['max_db'] = None
        if v['has_audio']:
            rv = subprocess.run(
                ['ffmpeg', '-nostdin', '-hide_banner', '-i', src, '-vn', '-af', 'volumedetect', '-f', 'null', '-'],
                capture_output=True, text=True,
            )
            mm = re.search(r'mean_volume:\s*([-\d.]+)', rv.stderr)
            mx = re.search(r'max_volume:\s*([-\d.]+)', rv.stderr)
            v['mean_db'] = float(mm.group(1)) if mm else None
            v['max_db'] = float(mx.group(1)) if mx else None
            aud = os.path.join(work, 'audio', f'{tag}.mp3')
            subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-i', src, '-vn', '-c:a', 'libmp3lame', '-b:a', '64k', '-ac', '1', aud],
                check=True, capture_output=True,
            )
        return v

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(prep_video, v): v for v in videos}
        for fut, v in futs.items():
            try:
                fut.result()
            except Exception as exc:  # noqa: BLE001
                errors.append(f"prep {v['tag']} ({v['name']}): {exc}")

    # Build grouped 12-up (4x3) photo contact sheets.
    photo_sheets = []
    per_sheet = 12
    for si in range(0, len(photos), per_sheet):
        chunk = photos[si:si + per_sheet]
        tiles = []
        for p in chunk:
            np_path = os.path.join(work, 'photos_norm', p['norm'])
            tile = os.path.join(work, 'work', f"ptile_{p['tag']}.jpg")
            lbl = esc_magick(f"{p['tag']} [{p['orient']}] {p['date'][:10]}  {p['name'][:18]}")
            subprocess.run(
                [
                    'magick', np_path, '-resize', '300x380', '-background', '#141414',
                    '-gravity', 'center', '-extent', '300x380',
                    '-gravity', 'South', '-background', '#000000', '-splice', '0x28',
                    '-font', mono, '-pointsize', '14', '-fill', '#FFE66D',
                    '-annotate', '+0+6', lbl,
                    '-bordercolor', '#000000', '-border', '3x3', tile,
                ],
                check=True,
            )
            tiles.append(tile)
        rows = []
        for r0 in range(0, len(tiles), 4):
            rp = os.path.join(work, 'work', f'prow_{si}_{r0}.jpg')
            subprocess.run(['magick', *tiles[r0:r0 + 4], '-background', '#000000', '+append', rp], check=True)
            rows.append(rp)
        sname = f'photos_{si // per_sheet + 1:02d}.jpg'
        sout = os.path.join(work, 'sheets', sname)
        subprocess.run(['magick', *rows, '-background', '#000000', '-append', '-quality', '88', sout], check=True)
        photo_sheets.append(sname)

    dates = sorted(x['date'][:10] for x in videos + photos if x.get('date'))
    gps_list = sorted({x['gps'] for x in videos + photos if x.get('gps')})
    manifest = {
        'raw_dir': raw_dir,
        'date_range': [dates[0], dates[-1]] if dates else [],
        'gps_samples': gps_list[:20],
        'videos': videos,
        'photos': photos,
        'photo_sheets': photo_sheets,
        'audio_files': aud_files,
        'errors': errors,
    }
    errors.extend(_populate_manifest_signals(manifest, work, raw_dir, args.workers))
    with open(os.path.join(work, 'manifest.json'), 'w') as f:
        json.dump(manifest, f, indent=2)

    tot_v = sum(v['dur'] for v in videos)
    elapsed = time.monotonic() - t_start
    print(
        f'Ingested {len(videos)} videos ({tot_v:.1f}s total), {len(photos)} photos, '
        f'{len(aud_files)} audio files in {elapsed:.2f}s.'
    )
    if dates:
        print(f'Date range: {dates[0]} to {dates[-1]}')
    if gps_list:
        print(f'GPS tags found ({len(gps_list)}): {", ".join(gps_list[:6])}')
    for v in videos:
        flags = []
        if v['hdr']:
            flags.append('HDR')
        if v['pix_fmt'] == 'yuvj420p':
            flags.append('FULLRANGE')
        if not v['has_audio']:
            flags.append('MUTE')
        if v.get('live_photo_of'):
            flags.append(f"LIVE({v['live_photo_of']})")
        vol = f"{v['mean_db']:.1f}/{v['max_db']:.1f}dB" if v['mean_db'] is not None else 'no-aud'
        print(
            f"  {v['tag']} {v['name'][:36]:36s} {v['dur']:5.1f}s {v['w']}x{v['h']}[{v['orient']}] "
            f"fps={v['fps']:10s} {vol:>13s} {v['date'][:16]:16s} {' '.join(flags)}"
        )
    if photo_sheets:
        print(f"Photo sheets: {', '.join(photo_sheets)}")
    if aud_files:
        print(f"User audio files in folder: {', '.join(aud_files)}")
    for e in errors:
        print(f'WARN: {e}')
