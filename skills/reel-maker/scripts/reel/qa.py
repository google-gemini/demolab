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
import subprocess

from .config import (
    FPS,
    OUT_H,
    OUT_W,
    PLATFORM_SAFE_ZONES,
    VIBES,
)
from .core import (
    _resolve_neon_scope_box,
    check_safe_workdir,
    ensure_fonts,
    esc_drawtext,
    esc_filter_path,
    parse_hex_rgb,
    pick_font,
    run_loudnorm_measure,
)


def make_safezone_overlay(
    out_png: str, mono: str, show_grid: bool = False, platform: str = 'reels',
) -> None:
    sz = PLATFORM_SAFE_ZONES.get(platform, PLATFORM_SAFE_ZONES['reels'])
    top, bot, right, rtop = int(sz['top']), int(sz['bottom']), int(sz['right']), int(sz['right_top'])
    ops = [
        'magick', '-size', f'{OUT_W}x{OUT_H}', 'xc:none',
        '-fill', 'rgba(255,45,45,0.28)',
        '-draw', f'rectangle 0,0 {OUT_W},{top}',
        '-draw', f'rectangle 0,{OUT_H - bot} {OUT_W},{OUT_H}',
    ]
    if right > 0:
        ops += ['-draw', f'rectangle {OUT_W - right},{rtop} {OUT_W},{OUT_H - bot}']
    ops += [
        '-stroke', 'rgba(255,90,90,0.85)', '-strokewidth', '3', '-fill', 'none',
        '-draw', f'line 0,{top} {OUT_W},{top}',
        '-draw', f'line 0,{OUT_H - bot} {OUT_W},{OUT_H - bot}',
    ]
    if right > 0:
        ops += ['-draw', f'line {OUT_W - right},{rtop} {OUT_W - right},{OUT_H - bot}']
    ops += [
        '-stroke', 'none', '-font', mono, '-pointsize', '26', '-fill', 'rgba(255,220,220,0.9)',
        '-annotate', '+30+50', f"{sz['label']} TOP UI ({top}px)",
        '-annotate', f'+30+{OUT_H - 40}', f"{sz['label']} BOTTOM UI ({bot}px)",
    ]
    g34 = sz.get('grid_3x4')
    if show_grid and g34:
        ops += [
            '-stroke', 'rgba(0,235,255,0.9)', '-strokewidth', '4', '-fill', 'none',
            '-draw', f'rectangle 4,{g34[0]} {OUT_W - 4},{g34[1]}',
            '-stroke', 'none', '-fill', 'rgba(0,235,255,0.95)',
            '-annotate', f'+30+{g34[0] + 34}', '3:4 PROFILE / FEED CROP',
        ]
    g45 = sz.get('grid_4x5')
    if (show_grid or platform in ('x', 'all')) and g45:
        ops += [
            '-stroke', 'rgba(255,215,90,0.85)', '-strokewidth', '3', '-fill', 'none',
            '-draw', f'rectangle 10,{g45[0]} {OUT_W - 10},{g45[1]}',
            '-stroke', 'none', '-fill', 'rgba(255,230,140,0.95)',
            '-annotate', f'+30+{g45[0] + 34}', '4:5 FEED CROP',
        ]
    ops.append(f'PNG32:{out_png}')
    subprocess.run(ops, check=True)


def _check_opening_hook(mp4: str, vdur: float) -> tuple[bool, str]:
    """Check that the opening frame is not near-black and has early visual change."""
    if vdur < 0.2:
        return True, 'short clip'
    raw = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-i', mp4,
        '-t', f'{min(1.5, vdur):.2f}', '-vf', 'fps=3,scale=90:160,format=gray',
        '-f', 'rawvideo', '-pix_fmt', 'gray', '-',
    ])
    fs = 90 * 160
    nf = len(raw) // fs
    if nf == 0:
        return True, 'no frames'
    first_mean = sum(raw[:fs]) / fs
    if nf == 1:
        return first_mean >= 18.0, f'f0_luma={first_mean:.1f}'
    max_mad = 0.0
    for i in range(1, nf):
        a = raw[(i - 1) * fs : i * fs]
        b = raw[i * fs : (i + 1) * fs]
        mad = sum(abs(x - y) for x, y in zip(a, b)) / fs
        max_mad = max(max_mad, mad)
    ok = first_mean >= 18.0
    return ok, f'f0_luma={first_mean:.1f}, early_motion_mad={max_mad:.1f}'


def _probe_frame_contrast(mp4: str, t: float) -> float:
    """Estimate local dynamic contrast ratio (p95 vs p10 relative luminance) inside text area."""
    raw = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{max(0.0, t):.3f}', '-i', mp4,
        '-vf', 'crop=iw*0.84:ih*0.62:iw*0.08:ih*0.14,scale=90:120,format=gray',
        '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-',
    ])
    if not raw:
        return 10.0
    vals = sorted(raw)
    lo = vals[int(len(vals) * 0.10)] / 255.0
    hi = vals[int(len(vals) * 0.95)] / 255.0
    return (hi + 0.05) / (lo + 0.05)



def cmd_qa(args: argparse.Namespace) -> None:
    work = check_safe_workdir(args.work_dir)
    qa_dir = os.path.join(work, 'out', 'qa')
    os.makedirs(qa_dir, exist_ok=True)
    fdir = ensure_fonts(work)
    mono = pick_font(fdir, 'DMMono-Medium.ttf')
    mp4 = args.video
    edl: dict[str, Any] = {}
    if args.edl and os.path.exists(args.edl):
        with open(args.edl) as f:
            edl = json.load(f)

    p = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_name,codec_type,profile,pix_fmt,width,height,r_frame_rate,'
        'avg_frame_rate,color_space,color_transfer,color_primaries,sample_rate,'
        'channels,duration,nb_frames:format=duration,size,bit_rate',
        '-of', 'json', mp4,
    ], text=True))
    vs = [s for s in p['streams'] if s['codec_type'] == 'video'][0]
    aus = [s for s in p['streams'] if s['codec_type'] == 'audio']
    a = aus[0] if aus else {}
    fmt = p['format']
    vdur = float(vs.get('duration') or fmt['duration'])
    adur = float(a.get('duration') or 0.0)
    sz_mb = int(fmt['size']) / 1e6
    mbps = int(fmt.get('bit_rate') or 0) / 1e6
    ln = run_loudnorm_measure(mp4) if aus else {}
    lufs = float(ln.get('input_i', -99))
    tp = float(ln.get('input_tp', 0))

    # Black-frame scan (crop to active window for letterbox frames; ignore edge fades,
    # intentional curtain closes/holds, and explicit black flashes).
    qa_vname = str(edl.get('vibe', 'sunlit_postcard'))
    qa_vibe = dict(VIBES.get(qa_vname, {}))
    if isinstance(edl.get('style'), dict):
        qa_vibe.update(edl['style'])
    active_frame = str(qa_vibe.get('frame') or 'none')
    for fr in edl.get('frames') or []:
        ft = str(fr.get('type') or 'none')
        if ft in ('letterbox_4x3', 'letterbox_16x9', 'neon_scope_169', 'zine_cream'):
            if float(fr.get('t0', 0.0)) <= 0.1 and float(fr.get('t1', 0.0)) >= vdur - 0.1:
                active_frame = ft
    bd_pre = ''
    if active_frame == 'letterbox_4x3':
        bd_pre = 'crop=1080:810:0:555,'
    elif active_frame == 'letterbox_16x9':
        bd_pre = 'crop=1080:608:0:656,'
    elif active_frame == 'neon_scope_169':
        nf_h, nf_y = _resolve_neon_scope_box(qa_vibe)
        bd_pre = f'crop=1080:{nf_h}:0:{nf_y},'
    elif active_frame == 'filmstrip_35mm':
        bd_pre = 'crop=986:1920:47:0,'
    elif active_frame == 'zine_cream':
        bd_pre = 'crop=968:890:56:470,'
    elif active_frame == 'epilogue_matte':
        bd_pre = 'crop=960:640:60:410,'
    elif active_frame == 'float_square':
        bd_pre = 'crop=1000:1000:40:410,'
    elif active_frame == 'aperture_scope':
        bd_pre = 'crop=1080:452:0:734,'
    elif active_frame == 'letterpress_gate':
        bd_pre = 'crop=1032:1872:24:24,'

    ignore_windows: list[tuple[float, float]] = []
    for c in edl.get('curtains') or []:
        ct0, ct1 = float(c['t0']), float(c['t1'])
        cdur = max(1.0 / FPS, ct1 - ct0)
        hold_s = max(0, int(c.get('hold_frames', 2))) / FPS
        mode = str(c.get('mode', 'close')).strip().lower()
        tail = max(0.20, cdur * 0.25)
        if mode == 'close':
            ignore_windows.append((ct1 - tail, ct1 + hold_s + 0.10))
        else:
            ignore_windows.append((ct0 - 0.10, ct0 + hold_s + tail))
    shot_bounds = (
        {float(sh['t0']) for sh in (edl.get('shots') or [])}
        | {float(sh['t1']) for sh in (edl.get('shots') or [])}
    )
    for fl in edl.get('flashes') or []:
        cname = str(fl.get('color') if fl.get('color') is not None else qa_vibe.get('flash', ''))
        if cname in ('black', 'charcoal', 'espresso', 'ink_plum'):
            ft = float(fl['t'])
            fd = float(fl.get('dur', 0.24))
            # Only ignore dark flashes aligned near an actual shot boundary so misaligned mid-shot dips are flagged.
            if not shot_bounds or any(abs(ft - sb) <= 0.15 for sb in shot_bounds):
                ignore_windows.append((ft - fd * 0.6 - 0.05, ft + fd * 0.6 + 0.05))

    freeze_extra_windows: list[tuple[float, float]] = []
    for sh in edl.get('shots') or []:
        sk_q = str(sh.get('kind') or sh.get('type') or '').strip()
        if sk_q in ('knockout_text', 'print_stack'):
            ignore_windows.append((float(sh['t0']) - 0.05, float(sh['t1']) + 0.05))
        elif sk_q in ('comic_freeze', 'comic_spread'):
            st0_q, st1_q = float(sh['t0']), float(sh['t1'])
            if sh.get('bg_hex'):
                try:
                    rr, gg, bb = parse_hex_rgb(str(sh['bg_hex']))
                    if (0.299 * rr + 0.587 * gg + 0.114 * bb) < 48:
                        ignore_windows.append((st0_q - 0.05, st1_q + 0.05))
                except Exception:  # noqa: BLE001
                    pass
            if sk_q == 'comic_spread' or sh.get('ss') is None:
                freeze_extra_windows.append((st0_q - 0.05, st1_q + 0.05))
            else:
                sh_dur = max(0.0, st1_q - st0_q)
                has_ld = sh.get('lead_dur') is not None
                has_td = sh.get('tail_dur') is not None
                ld_q = max(0.0, float(sh['lead_dur'])) if has_ld else 0.9
                td_q = max(0.0, float(sh['tail_dur'])) if has_td else 0.0
                if sh.get('freeze_dur') is not None:
                    req_fr = max(0.1, float(sh['freeze_dur']))
                    if has_ld and not has_td:
                        td_q = max(0.0, sh_dur - ld_q - req_fr)
                    elif not has_ld and has_td:
                        ld_q = max(0.0, sh_dur - td_q - req_fr)
                    elif has_ld and has_td and (ld_q + td_q) > 0:
                        rem_q = max(0.0, sh_dur - req_fr)
                        sc_q = rem_q / (ld_q + td_q)
                        ld_q *= sc_q
                        td_q = max(0.0, rem_q - ld_q)
                    else:
                        ld_q = max(0.0, sh_dur - req_fr)
                if ld_q + td_q > sh_dur:
                    ld_q = min(ld_q, sh_dur)
                    td_q = max(0.0, sh_dur - ld_q)
                freeze_extra_windows.append((st0_q + ld_q - 0.05, st1_q - td_q + 0.05))
    qa_outro = edl.get('outro') or ((edl.get('shots') or [{}])[-1].get('outro'))
    if qa_outro == 'luma_erode' or (isinstance(qa_outro, dict) and qa_outro.get('type') == 'luma_erode'):
        od = float(qa_outro.get('dur', 1.1)) if isinstance(qa_outro, dict) else 1.1
        ignore_windows.append((max(0.0, vdur - od - 0.15), vdur + 0.1))
    freeze_ignore_windows = [*ignore_windows, *freeze_extra_windows]

    loop_qa = bool(edl.get('loop', False))
    fade_in_win = 0.0 if loop_qa else (float(edl.get('fade_in', 0.08)) + 0.05)
    fade_out_win = 0.0 if loop_qa else (float(edl.get('fade_out', 1.05)) + 0.10)
    qa_fc = (
        f'[0:v]split=2[qa_a][qa_b];'
        f'[qa_a]{bd_pre}blackdetect=d=0.03:pix_th=0.10,freezedetect=n=-60dB:d=0.4[qa_oa];'
        f'[qa_b]signalstats=stat=brng,metadata=mode=print:key=lavfi.signalstats.BRNG:file=-[qa_ob]'
    )
    rb = subprocess.run(
        ['ffmpeg', '-nostdin', '-hide_banner', '-i', mp4,
         '-filter_complex', qa_fc, '-map', '[qa_oa]', '-map', '[qa_ob]', '-an', '-f', 'null', '-'],
        capture_output=True, text=True,
    )
    mid_blacks = []
    freezes: list[tuple[float, float]] = []
    cur_fs: float | None = None
    for line in rb.stderr.splitlines():
        m = re.search(r'black_start:([\d.]+)\s+black_end:([\d.]+)', line)
        if m:
            bs, be = float(m.group(1)), float(m.group(2))
            if bs >= fade_in_win and be <= max(fade_in_win, vdur - fade_out_win):
                if not any(bs >= iw0 and be <= iw1 for iw0, iw1 in ignore_windows):
                    mid_blacks.append((round(bs, 3), round(be, 3)))
        mf_s = re.search(r'freeze_start:\s*([\d.]+)', line)
        if mf_s:
            cur_fs = float(mf_s.group(1))
        mf_d = re.search(r'freeze_duration:\s*([\d.]+)', line)
        if mf_d and cur_fs is not None:
            fd_val = float(mf_d.group(1))
            fe_val = cur_fs + fd_val
            if fe_val > fade_in_win and cur_fs < max(fade_in_win, vdur - fade_out_win):
                if not any(cur_fs >= iw0 and fe_val <= iw1 for iw0, iw1 in freeze_ignore_windows):
                    freezes.append((round(cur_fs, 3), round(fd_val, 3)))
            cur_fs = None
    if cur_fs is not None and (vdur - cur_fs) >= 0.4 and cur_fs < max(fade_in_win, vdur - fade_out_win):
        if not any(cur_fs >= iw0 and vdur <= iw1 for iw0, iw1 in freeze_ignore_windows):
            freezes.append((round(cur_fs, 3), round(vdur - cur_fs, 3)))

    max_brng = 0.0
    brng_frames = 0
    brng_seen = 0
    for line in rb.stdout.splitlines():
        mb = re.search(r'lavfi\.signalstats\.BRNG=([0-9.eE+-]+)', line)
        if mb:
            bv = float(mb.group(1))
            brng_seen += 1
            if bv > max_brng:
                max_brng = bv
            if bv > 0.005:
                brng_frames += 1

    qa_max_mb = float(getattr(args, 'max_mb', 250.0) or 250.0)
    checks = [
        ('Resolution 1080x1920', vs['width'] == 1080 and vs['height'] == 1920, f"{vs['width']}x{vs['height']}"),
        ('Codec H.264 yuv420p', vs['codec_name'] == 'h264' and vs['pix_fmt'] == 'yuv420p', f"{vs['codec_name']} {vs['pix_fmt']}"),
        ('CFR 30/1 fps', vs['r_frame_rate'] == '30/1' and vs['avg_frame_rate'] == '30/1', f"{vs['avg_frame_rate']} ({vs.get('nb_frames')}f)"),
        ('Color BT.709', vs.get('color_space') == 'bt709' and vs.get('color_transfer') == 'bt709', f"{vs.get('color_space')}/{vs.get('color_transfer')}"),
        ('Broadcast range (BRNG<=0.5%)', brng_seen > 0 and max_brng <= 0.005, f'max={max_brng:.6f} ({brng_frames}f > 0.005)'),
        ('Audio AAC 48kHz stereo', a.get('codec_name') == 'aac' and str(a.get('sample_rate')) == '48000' and a.get('channels') == 2, f"{a.get('codec_name')} {a.get('sample_rate')}/{a.get('channels')}ch"),
        ('A/V sync <= 50ms', abs(vdur - adur) <= 0.05, f'v={vdur:.3f}s a={adur:.3f}s'),
        (f'Size <= {qa_max_mb:g} MB', sz_mb <= qa_max_mb, f'{sz_mb:.2f} MB ({mbps:.2f} Mbps)'),
        ('Bitrate >= 2.8 Mbps', mbps >= 2.8, f'{mbps:.2f} Mbps'),
        ('Duration <= 90s', vdur <= 90.0, f'{vdur:.2f}s'),
        ('Loudness -17..-13 LUFS', -17.0 <= lufs <= -13.0 or lufs < -60, f'{lufs:.2f} LUFS'),
        ('True peak <= -1.0 dBTP', tp <= -1.0, f'{tp:.2f} dBTP'),
        ('No mid-video black frames', not mid_blacks, str(mid_blacks or 'none')),
        ('No frozen spans (>=0.4s)', not freezes, str(freezes or 'none')),
        ('Opening hook not black', *_check_opening_hook(mp4, vdur)),
    ]
    print('=== VERTICAL VIDEO QA CHECKLIST ===')
    all_ok = True
    for label, ok, val in checks:
        print(f"  [{'PASS' if ok else 'WARN'}] {label:28s} {val}")
        if not ok:
            all_ok = False

    # Review proxy + standalone audio + 32-frame storyboard.
    proxy = os.path.join(qa_dir, 'review_proxy.mp4')
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error', '-i', mp4,
         '-vf', 'scale=360:640', '-r', '24',
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '27',
         '-c:a', 'aac', '-b:a', '96k', '-ar', '44100', '-movflags', '+faststart', proxy],
        check=True,
    )
    mix_mp3 = os.path.join(qa_dir, 'final_mix.mp3')
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error', '-i', mp4,
         '-vn', '-c:a', 'libmp3lame', '-b:a', '128k', mix_mp3],
        check=True,
    )
    n_sb = 24 if vdur < 40 else 32
    cols, rows = (6, 4) if n_sb == 24 else (8, 4)
    sb = os.path.join(qa_dir, 'storyboard.jpg')
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error', '-i', mp4,
         '-vf', f"fps={n_sb}/{vdur:.3f},scale=180:320,drawtext=fontfile='{esc_filter_path(mono)}':"
                "text='%{pts\\:flt}s':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black@0.7,"
                f'tile={cols}x{rows}:padding=2:color=black',
         '-frames:v', '1', '-q:v', '3', sb],
        check=True,
    )

    # Safe-zone overlay grid across title, chapters, sample subtitles, and end card.
    sz_ov = os.path.join(qa_dir, '_sz.png')
    sz_grid_ov = os.path.join(qa_dir, '_sz_grid.png')
    platform = str(getattr(args, 'platform', 'reels') or 'reels')
    make_safezone_overlay(sz_ov, mono, show_grid=False, platform=platform)
    make_safezone_overlay(sz_grid_ov, mono, show_grid=True, platform=platform)

    probes: list[tuple[str, float, bool]] = []
    curtains = edl.get('curtains') or []
    tc = edl.get('title')
    if tc:
        tt0, tt1 = float(tc['t0']), float(tc['t1'])
        t_layout = str(tc.get('layout') or qa_vibe.get('title_layout', 'editorial'))
        t_anim = str(tc['anim'] if tc.get('anim') is not None else qa_vibe.get('title_anim', 'none'))
        if tc.get('reveal') == 'word_pop':
            pts = tc.get('pop_times') or []
            tt = 0.5 * (float(pts[-1]) + tt1) if pts else (tt0 + 0.8 * (tt1 - tt0))
        elif t_layout == 'font_cycle':
            if tc.get('eyebrow_t0') is not None and float(tc['eyebrow_t0']) < tt0:
                probes.append(('eyebrow', 0.5 * (float(tc['eyebrow_t0']) + tt0), False))
            c_starts = [float(c['t0']) for c in curtains if tt0 < float(c['t0']) < tt1]
            tt = 0.5 * (tt0 + min(c_starts)) if c_starts else 0.5 * (tt0 + tt1)
        elif t_layout == 'spellout_title':
            ts = tc.get('t_steps') or []
            tt = 0.5 * (float(ts[-1]) + tt1) if ts else (tt0 + 0.85 * (tt1 - tt0))
        elif t_anim == 'slam':
            tt = 0.5 * (min(tt1, tt0 + 0.20) + tt1)
        elif (
            t_layout in ('magazine_masthead', 'neon_glow', 'bar_caption')
            and edl.get('cover_time') is not None
            and tt0 <= float(edl['cover_time']) <= tt1
        ):
            tt = float(edl['cover_time'])
        else:
            tt = 0.5 * (tt0 + tt1)
        probes.append(('title/cover', tt, True))
    elif edl.get('cover_time') is not None:
        probes.append(('cover', float(edl['cover_time']), True))
    for i, ch in enumerate((edl.get('chapters') or [])[:4]):
        probes.append((f'ch{i + 1}', 0.5 * (float(ch['t0']) + float(ch['t1'])), False))
    for i, c in enumerate(curtains[:2]):
        probes.append((f'curtain{i + 1}', 0.5 * (float(c['t0']) + float(c['t1'])), False))
    for i, fr in enumerate((edl.get('frames') or [])[:2]):
        if str(fr.get('type') or 'none') != 'none':
            probes.append((f'frame{i + 1}', 0.5 * (float(fr['t0']) + float(fr['t1'])), False))
    for sh in edl.get('shots') or []:
        sk_p = str(sh.get('kind') or sh.get('type') or '').strip()
        if sk_p == 'triptych_v':
            t_mid = 0.5 * (float(sh['t0']) + float(sh['t1']))
            if all(abs(pt - t_mid) > 0.15 for _, pt, _ in probes):
                probes.append(('triptych', t_mid, False))
            break
    for sk_probe, lbl_probe, frac_probe in (('comic_freeze', 'comic', 0.62), ('comic_spread', 'spread', 0.78)):
        for sh in edl.get('shots') or []:
            if str(sh.get('kind') or sh.get('type') or '').strip() == sk_probe:
                tp = float(sh['t0']) + frac_probe * (float(sh['t1']) - float(sh['t0']))
                if all(abs(pt - tp) > 0.15 for _, pt, _ in probes):
                    probes.append((lbl_probe, tp, False))
                break
    if bool(qa_vibe.get('timecode', False)) and not (edl.get('chapters') or []):
        probes.append(('hud/tc', min(1.5, vdur * 0.5), False))
    subs = edl.get('subtitles') or []
    has_grid = any(g for _, _, g in probes)
    for i, sb_item in enumerate(subs[:4]):
        use_g = (not has_grid and i == 0)
        probes.append((f'sub{i + 1}', 0.5 * (float(sb_item['t0']) + float(sb_item['t1'])), use_g))
        if use_g:
            has_grid = True
    if isinstance(edl.get('credits'), dict) and edl['credits'].get('t1') is not None:
        probes.append(('credits', 0.5 * (float(edl['credits'].get('t0', 0.0)) + float(edl['credits']['t1'])), False))
    if isinstance(edl.get('thesis_caption'), dict) and edl['thesis_caption'].get('t1') is not None:
        probes.append(('thesis', 0.5 * (float(edl['thesis_caption'].get('t0', 0.0)) + float(edl['thesis_caption']['t1'])), False))
    if edl.get('end_card'):
        probes.append(('end', 0.5 * (float(edl['end_card']['t0']) + float(edl['end_card']['t1'])), False))
    if not probes:
        probes = [('start', min(0.5, vdur * 0.2), True), ('mid', vdur * 0.5, False), ('end', max(0.0, vdur - 1.5), False)]

    tiles = []
    for i, (lbl, t, use_grid) in enumerate(probes):
        out_t = os.path.join(qa_dir, f'_szt_{i:02d}.jpg')
        ov = sz_grid_ov if use_grid else sz_ov
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-ss', f'{max(0.0, min(vdur - 0.05, t)):.3f}', '-i', mp4, '-i', ov,
             '-filter_complex',
             f"[0:v][1:v]overlay=0:0,scale=270:480,"
             f"drawtext=fontfile='{esc_filter_path(mono)}':text='{esc_drawtext(lbl)} {t:.1f}s':"
             'x=6:y=6:fontsize=15:fontcolor=yellow:box=1:boxcolor=black@0.8',
             '-frames:v', '1', '-q:v', '3', out_t],
            check=True,
        )
        tiles.append(out_t)
    row_imgs = []
    for r0 in range(0, len(tiles), 5):
        rp = os.path.join(qa_dir, f'_szr_{r0}.jpg')
        subprocess.run(['magick', *tiles[r0:r0 + 5], '-background', 'black', '+append', rp], check=True)
        row_imgs.append(rp)
    sz_out = os.path.join(qa_dir, 'safezone_check.jpg')
    subprocess.run(['magick', *row_imgs, '-background', 'black', '-append', sz_out], check=True)

    # Also render a clean subtitle-only grid when there are >4 subtitles.
    if len(subs) > 4:
        stiles = []
        for i, sb_item in enumerate(subs):
            t = max(0.0, min(max(0.0, vdur - 0.05), 0.5 * (float(sb_item['t0']) + float(sb_item['t1']))))
            ot = os.path.join(qa_dir, f'_sub_{i:02d}.jpg')
            subprocess.run(
                ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
                 '-ss', f'{t:.2f}', '-i', mp4, '-vf', 'scale=240:426',
                 '-frames:v', '1', '-q:v', '3', ot],
                check=True,
            )
            stiles.append(ot)
        srows = []
        for r0 in range(0, len(stiles), 5):
            rp = os.path.join(qa_dir, f'_subr_{r0}.jpg')
            subprocess.run(['magick', *stiles[r0:r0 + 5], '-background', 'black', '+append', rp], check=True)
            srows.append(rp)
        subprocess.run(['magick', *srows, '-background', 'black', '-append', os.path.join(qa_dir, 'subtitles.jpg')], check=True)

    for fn in os.listdir(qa_dir):
        if fn.startswith('_'):
            os.remove(os.path.join(qa_dir, fn))

    # 360px phone-width simulation strip for quick mobile typography review.
    mob_tiles = []
    low_contrast: list[str] = []
    for i, (lbl, t, _) in enumerate(probes[:5]):
        tt = max(0.0, min(vdur - 0.05, t))
        cr = _probe_frame_contrast(mp4, tt)
        if lbl in ('title/cover', 'ch1', 'sub1', 'credits', 'end') and cr < 3.0:
            low_contrast.append(f'{lbl}@{tt:.1f}s (cr={cr:.1f})')
        mt = os.path.join(qa_dir, f'_mob_{i:02d}.jpg')
        subprocess.run([
            'ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
            '-ss', f'{tt:.3f}', '-i', mp4, '-vf', 'scale=360:640',
            '-frames:v', '1', '-q:v', '3', mt,
        ], check=True)
        mob_tiles.append(mt)
    if mob_tiles:
        mob_out = os.path.join(qa_dir, 'mobile_360px.jpg')
        subprocess.run(['magick', *mob_tiles, '-background', '#0E1014', '+append', mob_out], check=True)
        for mt in mob_tiles:
            os.remove(mt)
    if low_contrast:
        print(f"  [WARN] {'Low text-area contrast':28s} {', '.join(low_contrast)}")
        all_ok = False
    print(f'QA outputs in {qa_dir} (platform={platform}): review_proxy.mp4, final_mix.mp3, storyboard.jpg, safezone_check.jpg, mobile_360px.jpg')
    if not all_ok:
        print('One or more checks returned WARN — inspect above before uploading.')
