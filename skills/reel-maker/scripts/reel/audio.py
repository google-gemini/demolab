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
import json
import math
import os
import re
import struct
import subprocess

from .config import (
    OUT_H,
    OUT_W,
    SAFE_BOTTOM,
    SAFE_RIGHT,
    SAFE_TOP,
    SFX_TYPES,
    SR,
    SUB_ALIGNS,
)
from .core import (
    check_safe_workdir,
    die,
    ensure_fonts,
    esc_ass,
    esc_filter_path,
    hdr_tonemap_filter,
    hex_to_ass,
    pick_font,
    resolve_sub_family,
    run_loudnorm_measure,
)
from .ingest import probe_video


def cmd_filmstrip(args: argparse.Namespace) -> None:
    work = check_safe_workdir(args.work_dir)
    fdir = ensure_fonts(work)
    mono = pick_font(fdir, 'DMMono-Medium.ttf')
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    pre = f'{args.crop},' if args.crop else ''
    info = probe_video(args.video)
    tm = f'{hdr_tonemap_filter()},' if info['hdr'] else ''
    n = max(1, int(math.ceil(args.dur * args.fps)))
    cols = args.cols
    rows = max(1, int(math.ceil(n / cols)))
    vf = (
        f'fps={args.fps},{pre}'
        'scale=180:320:force_original_aspect_ratio=increase,crop=180:320,setsar=1,'
        f'{tm}'
        f"drawtext=fontfile='{esc_filter_path(mono)}':"
        f"text='%{{eif\\:{args.start}+t\\:d}}.%{{eif\\:mod(({args.start}+t)*100\\,100)\\:d\\:2}}':"
        'x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.75,'
        f'tile={cols}x{rows}:padding=2:color=black'
    )
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
         '-ss', str(args.start), '-t', str(args.dur), '-i', args.video,
         '-vf', vf, '-frames:v', '1', '-q:v', '3', args.out],
        check=True,
    )
    print(f'Wrote {args.out} ({cols}x{rows}, {args.fps} fps, {args.start}..{args.start + args.dur:.2f}s)')


def cmd_envelope(args: argparse.Namespace) -> None:
    sr = 16000
    raw = subprocess.check_output(
        ['ffmpeg', '-nostdin', '-v', 'error', '-i', args.input, '-vn', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-']
    )
    n = len(raw) // 2
    samples = struct.unpack(f'<{n}h', raw)
    end = min(args.end, n / sr) if args.end is not None else n / sr
    lines = []
    t = args.start
    while t < end and int(t * sr) < n:
        seg = samples[int(t * sr):int((t + args.step) * sr)]
        if not seg:
            break
        rms = math.sqrt(sum(x * x for x in seg) / len(seg)) / 32768.0
        db = 20.0 * math.log10(max(rms, 1e-6))
        bar = '#' * max(0, int((db + 50) / 3))
        lines.append(f'{t:5.2f}s {db:6.1f} {bar}')
        t += args.step
    for i in range(0, len(lines), 4):
        print('  |  '.join(f'{x:28s}' for x in lines[i:i + 4]))


def cmd_beats(args: argparse.Namespace) -> None:
    sr = 22050
    def load(af: str = '') -> tuple[int, ...]:
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-i', args.audio, '-ac', '1', '-ar', str(sr)]
        if af:
            cmd += ['-af', af]
        cmd += ['-f', 's16le', '-']
        raw = subprocess.check_output(cmd)
        return struct.unpack(f'<{len(raw) // 2}h', raw)

    s = load()
    slo = load('lowpass=f=150')
    shi = load('highpass=f=1800')
    n = min(len(s), len(slo), len(shi))
    dur = n / sr
    print(f'File: {args.audio}  duration={dur:.3f}s')

    profile = []
    for sec in range(int(dur) + 1):
        a, b = sec * sr, min((sec + 1) * sr, n)
        if b <= a:
            break
        def _db(arr: tuple[int, ...]) -> float:
            r = math.sqrt(sum(x * x for x in arr[a:b]) / (b - a)) / 32768.0
            return round(20.0 * math.log10(max(r, 1e-6)), 1)
        d, dl, dh = _db(s), _db(slo), _db(shi)
        profile.append({'t': sec, 'rms': d, 'lo': dl, 'hi': dh})
        bar = '#' * max(0, int(d + 42))
        print(f'{sec:3d}s: {d:5.1f} (lo {dl:5.1f} hi {dh:5.1f}) {bar}')

    hop = sr // 100  # 10ms
    env = [math.sqrt(sum(x * x for x in s[i:i + hop]) / hop) / 32768.0 for i in range(0, n - hop, hop)]
    env_lo = [math.sqrt(sum(x * x for x in slo[i:i + hop]) / hop) / 32768.0 for i in range(0, n - hop, hop)]
    flux = [0.0] + [max(0.0, env[i] - env[i - 1]) for i in range(1, len(env))]
    flux_lo = [0.0] + [max(0.0, env_lo[i] - env_lo[i - 1]) for i in range(1, len(env_lo))]

    if args.grid_start is None:
        t0 = min(1.0, dur * 0.1) if dur < 20.0 else 8.0
    else:
        t0 = max(0.0, args.grid_start)
    default_end = dur * 0.95 if dur < 20.0 else dur * 0.85
    t1 = min(dur - 0.5, args.grid_end if args.grid_end is not None else default_end)
    if t1 <= t0 + 0.5:
        t0 = 0.0
        t1 = max(0.1, dur - 0.1)
    best = (0.0, 100.0, t0)
    bmin, bmax = int(args.bpm_min * 10), int(args.bpm_max * 10)
    for bx in range(bmin, bmax + 1, 2):
        period = 60.0 / (bx / 10.0)
        for ph_i in range(0, int(period * 100), 2):
            ph = t0 + ph_i / 100.0
            sc = 0.0
            cnt = 0
            t = ph
            while t < t1:
                idx = int(round(t * 100))
                if idx + 2 < len(flux_lo):
                    sc += max(flux_lo[max(0, idx - 2):idx + 3]) + 0.4 * max(flux[max(0, idx - 2):idx + 3])
                    cnt += 1
                t += period
            if cnt > 0:
                # Normalize by beat count (slight 0.85 exponent avoids both fast-BPM inflation and half-time lock).
                norm_sc = sc / (cnt ** 0.85)
                if norm_sc > best[0]:
                    best = (norm_sc, bx / 10.0, ph)

    bpm = best[1]
    period = 60.0 / bpm
    beats = []
    t = best[2]
    while t >= period:
        t -= period
    while t < dur:
        beats.append(round(t, 3))
        t += period

    # Strongest distinct onset peaks (normalized by p99 envelope so quiet clips still emit peaks).
    env_scale = sorted(env)[int(0.99 * (len(env) - 1))] if env else 0.0
    norm_flux = [x / env_scale for x in flux] if env_scale > 1e-5 else [0.0] * len(flux)
    pks = []
    for i in range(1, len(norm_flux) - 1):
        if norm_flux[i] > norm_flux[i - 1] and norm_flux[i] >= norm_flux[i + 1] and norm_flux[i] >= 0.12:
            pks.append((norm_flux[i], i / 100.0))
    pks.sort(reverse=True)
    top = []
    for val, pt in pks:
        if all(abs(pt - ot) >= 0.45 for ot, _ in top):
            top.append((round(pt, 2), round(val, 3)))
        if len(top) >= 32:
            break
    top.sort()

    ln = run_loudnorm_measure(args.audio)
    print(f"\nEstimated BPM ({t0:.1f}-{t1:.1f}s): {bpm:.1f} (beat={period:.4f}s, bar={period * 4:.3f}s)")
    print(f"LUFS: I={ln['input_i']}  TP={ln['input_tp']}  LRA={ln['input_lra']}")
    print('Top onset peaks (t, strength):', top)
    if args.out:
        with open(args.out, 'w') as f:
            json.dump({
                'duration': round(dur, 3), 'bpm': bpm, 'period': round(period, 5),
                'beats': beats, 'top_peaks': top, 'lufs': ln, 'profile': profile,
            }, f, indent=2)
        print(f'Wrote {args.out}')


def eval_env(t: float, pts: list[list[float]]) -> float:
    if not pts:
        return -5.0
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        t0, g0 = pts[i]
        t1, g1 = pts[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            u = 0.5 - 0.5 * math.cos(math.pi * u)
            return g0 + (g1 - g0) * u
    return pts[-1][1]


def load_pcm_stereo(cmd_args: list[str]) -> array.array:
    raw = subprocess.check_output(
        ['ffmpeg', '-nostdin', '-v', 'error', *cmd_args, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    )
    arr = array.array('f')
    arr.frombytes(raw)
    return arr


def rms_db_arr(buf: array.array) -> float:
    if not buf:
        return -120.0
    s = 0.0
    k = 0
    for i in range(0, len(buf), 4):
        v = buf[i]
        s += v * v
        k += 1
    return 20.0 * math.log10(max(math.sqrt(s / max(k, 1)), 1e-7))


def synth_sfx(sfx_type: str, dur: float | None = None) -> array.array:
    """Synthesize a clean 48kHz stereo SFX via FFmpeg."""
    if sfx_type == 'sub_hit':
        expr = (
            '(0.88*sin(2*PI*(42*t+68*0.09*(1-exp(-t/0.09))))'
            '+0.18*sin(4*PI*(42*t+68*0.09*(1-exp(-t/0.09))))*exp(-t/0.08))'
            '*exp(-t/0.28)'
        )
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f"aevalsrc='{expr}':s={SR}:d=0.95",
            '-af', 'lowpass=f=180,afade=t=in:st=0:d=0.006,afade=t=out:st=0.70:d=0.25',
        ])
    if sfx_type == 'whoosh':
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f'anoisesrc=d=0.65:c=pink:r={SR}:a=0.65:s=42',
            '-af', (
                'asplit=2[lo][hi];'
                '[lo]highpass=f=140,lowpass=f=850,afade=t=in:st=0:d=0.26:curve=exp,'
                'afade=t=out:st=0.30:d=0.35:curve=exp[l];'
                '[hi]highpass=f=550,lowpass=f=3200,volume=0.55,'
                'afade=t=in:st=0.06:d=0.24:curve=exp,afade=t=out:st=0.30:d=0.28:curve=exp[h];'
                '[l][h]amix=inputs=2:normalize=0'
            ),
        ])
    if sfx_type == 'riser':
        # Sleek filtered pink/white noise tension riser with subtle dark sub-octave swell (peaks at end).
        d = max(0.10, min(6.0, float(dur if dur is not None else 0.9)))
        fi_1 = max(0.01, d * 0.90)
        st_2, fi_2 = d * 0.16, max(0.01, d * 0.78)
        st_3, fi_3 = d * 0.36, max(0.01, d * 0.58)
        st_4, fi_4 = d * 0.56, max(0.01, d * 0.40)
        fo = max(0.008, min(0.018, d * 0.12))
        fi_m = max(0.006, min(0.015, d * 0.10))
        sub_swell = f'0.09*sin(2*PI*65*{d:.4f}/log(3.5)*(exp(log(3.5)*t/{d:.4f})-1))*pow(t/{d:.4f},2.2)'
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f'anoisesrc=d={d:.4f}:c=pink:r={SR}:a=0.95:s=91',
            '-f', 'lavfi', '-i', f'anoisesrc=d={d:.4f}:c=white:r={SR}:a=0.70:s=137',
            '-f', 'lavfi', '-i', f"aevalsrc='{sub_swell}':s={SR}:d={d:.4f}",
            '-filter_complex', (
                '[0:a]asplit=2[n1][n2];'
                '[1:a]asplit=2[n3][n4];'
                f'[n1]highpass=f=220,lowpass=f=900,afade=t=in:st=0:d={fi_1:.4f}:curve=exp[a1];'
                f'[n2]highpass=f=700,lowpass=f=2800,volume=0.95,afade=t=in:st={st_2:.4f}:d={fi_2:.4f}:curve=exp[a2];'
                f'[n3]highpass=f=2200,lowpass=f=6800,volume=0.80,afade=t=in:st={st_3:.4f}:d={fi_3:.4f}:curve=exp[a3];'
                f'[n4]highpass=f=4800,lowpass=f=13500,volume=0.75,afade=t=in:st={st_4:.4f}:d={fi_4:.4f}:curve=exp[a4];'
                f'[a1][a2][a3][a4][2:a]amix=inputs=5:normalize=0,highpass=f=60,'
                f'afade=t=in:st=0:d={fi_m:.4f},afade=t=out:st={max(0.0, d - fo):.4f}:d={fo:.4f}[ao]'
            ),
            '-map', '[ao]',
        ])
    if sfx_type == 'shutter':
        # Crisp ~0.12s dual mechanical shutter click (sample-accurate noise + metallic impulse).
        ping = (
            '0.48*sin(2*PI*2400*t)*exp(-t/0.004)'
            '+0.34*gte(t,0.052)*sin(2*PI*3100*(t-0.052))*exp(-(t-0.052)/0.0035)'
        )
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f'anoisesrc=d=0.14:c=white:r={SR}:a=0.90:s=17',
            '-f', 'lavfi', '-i', f"aevalsrc='{ping}':s={SR}:d=0.14",
            '-filter_complex', (
                "[0:a]highpass=f=1200,lowpass=f=9500,"
                "aeval='val(0)*(exp(-t/0.006)+0.72*gte(t,0.052)*exp(-(t-0.052)/0.005))':c=same[n];"
                '[n][1:a]amix=inputs=2:normalize=0,afade=t=out:st=0.115:d=0.025[ao]'
            ),
            '-map', '[ao]',
        ])
    if sfx_type == 'rewind_whoosh':
        # High-speed cassette rewind chirp + bandpass flutter noise braking sharply at the end.
        d = max(0.15, min(6.0, float(dur if dur is not None else 0.85)))
        fi = max(0.01, min(0.08, d * 0.15))
        fo = max(0.015, min(0.09, d * 0.14))
        whistle = (
            f'(0.28*sin(2*PI*(520*t+1100*t*t/{d:.4f}))+0.14*sin(2*PI*(1280*t+1900*t*t/{d:.4f})))'
            f'*(0.55+0.45*sin(2*PI*28*t))*pow(min(1,t/{d:.4f}),0.6)'
        )
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f'anoisesrc=d={d:.4f}:c=pink:r={SR}:a=0.75:s=63',
            '-f', 'lavfi', '-i', f"aevalsrc='{whistle}':s={SR}:d={d:.4f}",
            '-filter_complex', (
                "[0:a]highpass=f=600,lowpass=f=5200,aeval='val(0)*(0.6+0.4*sin(2*PI*22*t))':c=same[n];"
                f'[n][1:a]amix=inputs=2:normalize=0,afade=t=in:st=0:d={fi:.4f},'
                f'afade=t=out:st={max(0.0, d - fo):.4f}:d={fo:.4f}[ao]'
            ),
            '-map', '[ao]',
        ])
    if sfx_type == 'tape_click':
        # Crisp ~0.16s mechanical cassette deck stop clunk (low resonant thud + dual metallic clicks).
        d = 0.16
        clunk = (
            '0.58*sin(2*PI*(72*t+115*0.018*(1-exp(-t/0.018))))*exp(-t/0.028)'
            '+0.42*sin(2*PI*1950*t)*exp(-t/0.0045)'
            '+0.38*gte(t,0.062)*sin(2*PI*2650*(t-0.062))*exp(-(t-0.062)/0.004)'
        )
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f'anoisesrc=d={d:.4f}:c=white:r={SR}:a=0.80:s=31',
            '-f', 'lavfi', '-i', f"aevalsrc='{clunk}':s={SR}:d={d:.4f}",
            '-filter_complex', (
                "[0:a]highpass=f=500,lowpass=f=4800,"
                "aeval='val(0)*(exp(-t/0.007)+0.65*gte(t,0.062)*exp(-(t-0.062)/0.006))':c=same[n];"
                '[n][1:a]amix=inputs=2:normalize=0,afade=t=out:st=0.130:d=0.030[ao]'
            ),
            '-map', '[ao]',
        ])
    if sfx_type == 'comic_pop':
        # Punchy ~0.18s comic snap-pop / pitch-drop thump via FFmpeg aevalsrc + anoisesrc.
        d = 0.18
        pop_tone = (
            '0.68*sin(2*PI*(95*t+425*0.022*(1-exp(-t/0.022))))*exp(-t/0.036)'
            '+0.42*sin(2*PI*(55*t+115*0.035*(1-exp(-t/0.035))))*exp(-t/0.055)'
        )
        return load_pcm_stereo([
            '-f', 'lavfi', '-i', f'anoisesrc=d={d:.4f}:c=white:r={SR}:a=0.85:s=20',
            '-f', 'lavfi', '-i', f"aevalsrc='{pop_tone}':s={SR}:d={d:.4f}",
            '-filter_complex', (
                "[0:a]highpass=f=1800,lowpass=f=8500,aeval='val(0)*exp(-t/0.006)':c=same[sn];"
                '[sn][1:a]amix=inputs=2:normalize=0,afade=t=in:st=0:d=0.003,afade=t=out:st=0.145:d=0.035[ao]'
            ),
            '-map', '[ao]',
        ])
    die(f"Unknown sfx type {sfx_type!r}. Options: {', '.join(SFX_TYPES)}")
    return array.array('f')


def write_master_wav(
    mix_l: array.array,
    mix_r: array.array,
    work_dir: str,
    tag: str,
    total_dur: float,
    target_lufs: float,
    fade_out: float,
    fade_in: float = 0.04,
    fade_in_curve: str = 'hsin',
    fade_out_curve: str = 'hsin',
) -> str:
    n_samp = len(mix_l)
    inter = array.array('f', [0.0]) * (2 * n_samp)
    inter[0::2] = mix_l
    inter[1::2] = mix_r
    raw_wav = os.path.join(work_dir, 'work', f'{tag}_raw.wav')
    pre_wav = os.path.join(work_dir, 'work', f'{tag}_pre.wav')
    out_wav = os.path.join(work_dir, 'work', f'{tag}_master.wav')

    p = subprocess.Popen(
        ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error',
         '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-',
         '-c:a', 'pcm_f32le', raw_wav],
        stdin=subprocess.PIPE,
    )
    p.communicate(inter.tobytes())
    if p.returncode != 0:
        die(f'Failed writing {raw_wav}')

    # If nearly silent (e.g. nomusic export on a photo-only reel), emit clean silence.
    if rms_db_arr(inter) < -65.0:
        subprocess.run(
            ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
             '-i', raw_wav, '-c:a', 'pcm_s24le', out_wav],
            check=True,
        )
        return out_wav

    # Pre-limit peaks so two-pass loudnorm stays linear (zero dynamic pumping).
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
         '-i', raw_wav, '-af', 'alimiter=limit=0.78:attack=5:release=60:level=false',
         '-c:a', 'pcm_f32le', pre_wav],
        check=True,
    )
    ln = run_loudnorm_measure(pre_wav, target_i=target_lufs, tp=-1.8, lra=12.0)
    print(f"  [{tag}] loudnorm pass1: I={ln['input_i']} TP={ln['input_tp']} LRA={ln['input_lra']}")
    fi_c = str(fade_in_curve or 'hsin').strip()
    fo_c = str(fade_out_curve or 'hsin').strip()
    fi_str = f',afade=t=in:st=0:d={fade_in:.3f}:curve={fi_c}' if round(fade_in, 3) > 0 else ''
    fo_str = (
        f',afade=t=out:st={max(0.0, total_dur - fade_out):.3f}:d={fade_out:.3f}:curve={fo_c}'
        if round(fade_out, 3) > 0 else ''
    )
    af = (
        f'loudnorm=I={target_lufs}:TP=-1.8:LRA=12:'
        f"measured_I={ln['input_i']}:measured_TP={ln['input_tp']}:"
        f"measured_LRA={ln['input_lra']}:measured_thresh={ln['input_thresh']}:"
        f"offset={ln['target_offset']}:linear=true"
        f'{fi_str}{fo_str},'
        'alimiter=limit=0.80:level=false'
    )
    subprocess.run(
        ['ffmpeg', '-nostdin', '-y', '-hide_banner', '-loglevel', 'error',
         '-i', pre_wav, '-af', af, '-ar', str(SR), '-ac', '2',
         '-c:a', 'pcm_s24le', out_wav],
        check=True,
    )
    return out_wav


def ass_time(t: float) -> str:
    cs_total = max(0, int(round(t * 100)))
    s_total, cs = divmod(cs_total, 100)
    m_total, s = divmod(s_total, 60)
    h, m = divmod(m_total, 60)
    return f'{h}:{m:02d}:{s:02d}.{cs:02d}'


def write_ass_subtitles(
    ass_path: str,
    subs: list[dict[str, Any]],
    vibe: dict[str, Any],
    sub_margin_v: int = 500,
    fdir: str | None = None,
) -> None:
    """Write an ASS v4.00+ subtitle file with Reel (bottom), Top, and Center safe-zone styles."""
    sub_top_margin_v = 295
    max_bot_mv = OUT_H - SAFE_TOP - 120
    max_top_mv = OUT_H - SAFE_BOTTOM - 120
    min_ctr_y = SAFE_TOP + 60
    max_ctr_y = OUT_H - SAFE_BOTTOM - 60
    if sub_margin_v < SAFE_BOTTOM:
        print(
            f'  WARN: subtitle_margin_v={sub_margin_v} enters bottom UI safe zone '
            f'({SAFE_BOTTOM}px); clamping to {SAFE_BOTTOM}'
        )
        sub_margin_v = SAFE_BOTTOM
    elif sub_margin_v > max_bot_mv:
        print(
            f'  WARN: subtitle_margin_v={sub_margin_v} enters top UI safe zone; '
            f'clamping to {max_bot_mv}'
        )
        sub_margin_v = max_bot_mv

    default_align = str(vibe.get('sub_align') or 'bottom').strip().lower()
    if default_align not in SUB_ALIGNS:
        die(f"Unknown sub_align {default_align!r}. Options: {', '.join(SUB_ALIGNS)}")

    sub_family = resolve_sub_family(fdir, str(vibe['sub_family']))
    bold = -1 if vibe.get('sub_bold', False) else 0
    ital = -1 if vibe.get('sub_italic', False) else 0
    primary = hex_to_ass(str(vibe.get('sub_color') or '#FCF6EC'), label='sub_color')
    outline_col = hex_to_ass(
        str(vibe.get('sub_outline_color') or '#080808B2'), label='sub_outline_color'
    )
    raw_back = str(vibe.get('sub_back_color') or '#000000').strip()
    if vibe.get('sub_back_alpha') is not None:
        # ASS alpha is transparency: 0.0 = opaque (&H00), 1.0 = transparent (&HFF).
        ba = max(0.0, min(1.0, float(vibe['sub_back_alpha'])))
        base_ass = hex_to_ass(raw_back, label='sub_back_color')
        back_col = f'&H{int(round(ba * 255)):02X}{base_ass[4:]}'
    elif re.fullmatch(r'#[0-9A-Fa-f]{8}', raw_back) or raw_back.upper().startswith('&H'):
        back_col = hex_to_ass(raw_back, label='sub_back_color')
    else:
        base_ass = hex_to_ass(raw_back, label='sub_back_color')
        back_col = f'&H55{base_ass[4:]}'

    sub_outline = 2.4 if vibe.get('sub_outline') is None else float(vibe['sub_outline'])
    sub_shadow = 2.8 if vibe.get('sub_shadow') is None else float(vibe['sub_shadow'])
    sub_spacing = 0.4 if vibe.get('sub_spacing') is None else float(vibe['sub_spacing'])
    sub_upper = bool(vibe.get('sub_upper', False))
    sub_border_style = 1 if vibe.get('sub_border_style') is None else int(vibe['sub_border_style'])
    if sub_border_style not in (1, 3):
        die(f'Invalid sub_border_style {sub_border_style!r}; expected 1 (outline+shadow) or 3 (opaque box)')
    if vibe.get('sub_blur') is not None:
        sub_blur = max(0.0, float(vibe['sub_blur']))
    else:
        sub_blur = 0.4 if sub_border_style == 1 else 0.0
    blur_tag = f'\\blur{round(sub_blur, 2):g}' if sub_blur > 0 else ''

    style_common = (
        f"{sub_family},{vibe['sub_size']},"
        f'{primary},&H000000FF,{outline_col},{back_col},'
        f'{bold},{ital},0,0,100,100,{round(sub_spacing, 2):g},0,'
        f'{sub_border_style},{round(sub_outline, 2):g},{round(sub_shadow, 2):g}'
    )
    side_m = SAFE_RIGHT + 4
    with open(ass_path, 'w') as f:
        f.write(
            '[Script Info]\nScriptType: v4.00+\n'
            f'PlayResX: {OUT_W}\nPlayResY: {OUT_H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n'
            '[V4+ Styles]\n'
            'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, '
            'BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, '
            'BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
            f'Style: Reel,{style_common},2,{side_m},{side_m},{sub_margin_v},1\n'
            f'Style: Top,{style_common},8,{side_m},{side_m},{sub_top_margin_v},1\n'
            f'Style: Center,{style_common},5,{side_m},{side_m},0,1\n\n'
            '[Events]\n'
            'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
        )
        for sb in subs:
            a, b, txt = float(sb['t0']), float(sb['t1']), str(sb['text'])
            if sub_upper:
                txt = txt.upper()
            cps = len(txt.replace('\n', ' ')) / max(b - a, 0.1)
            if cps > 20.0:
                print(f'  WARN: subtitle {txt!r} is {cps:.1f} CPS (>20 CPS)')
            align = str(sb.get('align') or default_align).strip().lower()
            if align not in SUB_ALIGNS:
                die(f"Unknown subtitle align {sb.get('align')!r} for {txt!r}. Options: {', '.join(SUB_ALIGNS)}")
            style_name = 'Top' if align == 'top' else ('Center' if align == 'center' else 'Reel')
            line_mv = 0
            pos_tag = ''
            if sb.get('margin_v') is not None:
                mv = int(sb['margin_v'])
                if align == 'center':
                    if mv != 0:
                        cy = OUT_H // 2 + mv
                        if cy < min_ctr_y:
                            print(
                                f'  WARN: center subtitle {txt!r} offset margin_v={mv} enters top UI safe zone; '
                                f'clamping y to {min_ctr_y}'
                            )
                            cy = min_ctr_y
                        elif cy > max_ctr_y:
                            print(
                                f'  WARN: center subtitle {txt!r} offset margin_v={mv} enters bottom UI safe zone; '
                                f'clamping y to {max_ctr_y}'
                            )
                            cy = max_ctr_y
                        pos_tag = f'\\pos({OUT_W // 2},{cy})'
                elif align == 'top':
                    if mv < SAFE_TOP:
                        print(
                            f'  WARN: top subtitle {txt!r} margin_v={mv} enters top UI safe zone '
                            f'({SAFE_TOP}px); clamping to {SAFE_TOP}'
                        )
                        mv = SAFE_TOP
                    elif mv > max_top_mv:
                        print(
                            f'  WARN: top subtitle {txt!r} margin_v={mv} enters bottom UI safe zone; '
                            f'clamping to {max_top_mv}'
                        )
                        mv = max_top_mv
                    line_mv = mv
                else:
                    if mv < SAFE_BOTTOM:
                        print(
                            f'  WARN: subtitle {txt!r} margin_v={mv} enters bottom UI safe zone '
                            f'({SAFE_BOTTOM}px); clamping to {SAFE_BOTTOM}'
                        )
                        mv = SAFE_BOTTOM
                    elif mv > max_bot_mv:
                        print(
                            f'  WARN: subtitle {txt!r} margin_v={mv} enters top UI safe zone; '
                            f'clamping to {max_bot_mv}'
                        )
                        mv = max_bot_mv
                    line_mv = mv
            if sb.get('fade_ms') is not None:
                fm = max(0, int(sb['fade_ms']))
                fi_ms, fo_ms = fm, fm
            elif vibe.get('sub_fade_ms') is not None:
                fm = max(0, int(vibe['sub_fade_ms']))
                fi_ms, fo_ms = fm, fm
            else:
                fi_ms, fo_ms = 90, 110
            fad_tag = f'\\fad({fi_ms},{fo_ms})' if (fi_ms > 0 or fo_ms > 0) else ''
            tags = f'{pos_tag}{fad_tag}{blur_tag}'
            tag_str = f'{{{tags}}}' if tags else ''
            f.write(
                f'Dialogue: 0,{ass_time(a)},{ass_time(b)},{style_name},,0,0,{line_mv},,'
                f'{tag_str}{esc_ass(txt)}\n'
            )
