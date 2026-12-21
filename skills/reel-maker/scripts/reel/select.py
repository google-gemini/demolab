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
import argparse
import itertools
import json
import math
import os

from .config import (
    SIGNAL_KEYS,
    STYLE_ORDER,
    STYLE_SELECTION_PROFILES,
    TAG_VOCAB,
    _LIGHTING_DUSK_ORDER,
    _TAG_ENTRY_KEYS,
    _TAG_LIST_FIELDS,
    _TAG_SCALAR_FIELDS,
)
from .core import check_safe_workdir, die
from .ingest import _clamp, _default_signals, _parse_fps


def _normalize_tag_entry(
    entry_id: str,
    raw: dict[str, Any],
    base_raw: dict[str, Any] | None,
    warnings: list[str],
) -> dict[str, Any]:
    """Validate and merge a tag dict against TAG_VOCAB (unknown values warn, never crash)."""
    merged: dict[str, Any] = {}
    if base_raw:
        for k, v in base_raw.items():
            if k not in ('asset', 'ss', 'se', 'usable_dur_s'):
                merged[k] = list(v) if isinstance(v, list) else v
    for k, v in raw.items():
        if k not in _TAG_ENTRY_KEYS:
            warnings.append(f'asset_tags[{entry_id!r}]: unknown key {k!r} (ignored)')
            continue
        merged[k] = list(v) if isinstance(v, list) else v

    norm: dict[str, Any] = {}
    for field in _TAG_LIST_FIELDS:
        allowed = set(TAG_VOCAB[field])
        vals = merged.get(field)
        if vals is None:
            norm[field] = []
            continue
        if isinstance(vals, str):
            vals = [vals]
        if not isinstance(vals, list):
            warnings.append(f'asset_tags[{entry_id!r}].{field}: expected list (ignored)')
            norm[field] = []
            continue
        cleaned: list[str] = []
        for val in vals:
            sv = str(val).strip()
            if not sv:
                continue
            if sv not in allowed:
                warnings.append(f'asset_tags[{entry_id!r}].{field}: unknown tag {sv!r} (ignored)')
                continue
            if sv not in cleaned:
                cleaned.append(sv)
        norm[field] = cleaned

    for field in _TAG_SCALAR_FIELDS:
        allowed = set(TAG_VOCAB[field])
        val = merged.get(field)
        if val is None or val == '':
            norm[field] = 'none' if field == 'face_anchor' else ('clean' if field == 'hygiene' else '')
            continue
        sv = str(val).strip()
        if sv not in allowed:
            warnings.append(f'asset_tags[{entry_id!r}].{field}: unknown value {sv!r} (ignored)')
            norm[field] = 'none' if field == 'face_anchor' else ('clean' if field == 'hygiene' else '')
        else:
            norm[field] = sv

    q_raw = merged.get('quality', 3)
    try:
        q = int(round(float(q_raw)))
    except (TypeError, ValueError):
        warnings.append(f'asset_tags[{entry_id!r}].quality: invalid value {q_raw!r} (defaulting to 3)')
        q = 3
    if q < 1 or q > 5:
        warnings.append(f'asset_tags[{entry_id!r}].quality: {q} clamped to 1..5')
        q = max(1, min(5, q))
    norm['quality'] = q
    norm['has_readable_text'] = bool(merged.get('has_readable_text', False))
    norm['mirrored'] = bool(merged.get('mirrored', False))
    norm['skip_reason'] = str(merged.get('skip_reason') or '').strip()
    norm['date_override'] = str(merged.get('date_override') or '').strip()
    norm['usable_dur_s'] = None
    if merged.get('usable_dur_s') is not None:
        try:
            ud = float(merged['usable_dur_s'])
            if math.isfinite(ud) and ud >= 0.0:
                norm['usable_dur_s'] = ud
        except (TypeError, ValueError):
            warnings.append(f'asset_tags[{entry_id!r}].usable_dur_s: invalid float (ignored)')
    return norm


def _empty_tags() -> dict[str, Any]:
    return {
        'subjects': [],
        'mood': [],
        'audio_tags': [],
        'framing': '',
        'camera': '',
        'lighting': '',
        'face_anchor': 'none',
        'hygiene': 'clean',
        'quality': 3,
        'has_readable_text': False,
        'mirrored': False,
        'skip_reason': '',
        'date_override': '',
        'usable_dur_s': None,
    }


def _tags_summary(tags: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {'quality': tags['quality'], 'hygiene': tags['hygiene']}
    for k in ('subjects', 'mood', 'audio_tags'):
        if tags[k]:
            out[k] = list(tags[k])
    for k in ('framing', 'camera', 'lighting'):
        if tags[k]:
            out[k] = tags[k]
    if tags['face_anchor'] != 'none':
        out['face_anchor'] = tags['face_anchor']
    if tags['has_readable_text']:
        out['has_readable_text'] = True
    if tags['mirrored']:
        out['mirrored'] = True
    if tags['date_override']:
        out['date_override'] = tags['date_override']
    if tags['skip_reason']:
        out['skip_reason'] = tags['skip_reason']
    return out


def _coerce_signals(item: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    raw = item.get('signals')
    default = _default_signals(item)
    if not isinstance(raw, dict) or not raw:
        return default, False
    out = dict(default)
    complete = True
    for k in SIGNAL_KEYS:
        if k not in raw:
            complete = False
            continue
        v = raw[k]
        if k in ('audio_rms_db', 'audio_peak_db', 'audio_dynamic_db'):
            if v is None:
                out[k] = None
            else:
                try:
                    fv = float(v)
                    out[k] = fv if math.isfinite(fv) else None
                except (TypeError, ValueError):
                    out[k] = None
        elif k in ('brightness_bucket', 'motion_bucket', 'orientation'):
            out[k] = str(v) if v else default[k]
        else:
            try:
                fv = float(v)
                out[k] = fv if math.isfinite(fv) else default[k]
            except (TypeError, ValueError):
                out[k] = default[k]
    return out, complete


def _build_candidates(
    manifest: dict[str, Any],
    raw_tags: dict[str, Any] | None,
    warnings: list[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build candidate units (base assets or sub-windows) from manifest + optional asset_tags."""
    videos = list(manifest.get('videos') or [])
    photos = list(manifest.get('photos') or [])
    by_tag: dict[str, dict[str, Any]] = {}
    photo_by_name: dict[str, str] = {}
    for v in videos:
        if v.get('tag'):
            by_tag[v['tag']] = v
    for p in photos:
        if p.get('tag'):
            by_tag[p['tag']] = p
            if p.get('name'):
                photo_by_name[p['name'].lower()] = p['tag']

    base_tag_map: dict[str, dict[str, Any]] = {}
    subwin_map: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    if isinstance(raw_tags, dict):
        for key, val in raw_tags.items():
            if key == '_meta':
                continue
            if not isinstance(val, dict):
                warnings.append(f'asset_tags[{key!r}]: expected object (ignored)')
                continue
            if '#' in key or (val.get('asset') and str(val.get('asset')) != key):
                parent = str(val.get('asset') or key.split('#', 1)[0]).strip()
                if parent not in by_tag:
                    warnings.append(f'asset_tags[{key!r}]: parent asset {parent!r} not in manifest (ignored)')
                    continue
                subwin_map.setdefault(parent, []).append((key, val))
            else:
                if key not in by_tag:
                    warnings.append(f'asset_tags[{key!r}]: asset not in manifest (ignored)')
                    continue
                base_tag_map[key] = val

    candidates: list[dict[str, Any]] = []
    signals_present = 0
    missing_signals = 0
    subwindow_count = 0
    live_pairs = 0

    for item in videos + photos:
        tag = item.get('tag')
        if not tag:
            continue
        is_photo = item.get('kind') == 'photo'
        sigs, has_sigs = _coerce_signals(item)
        if has_sigs:
            signals_present += 1
        else:
            missing_signals += 1

        live_partner: str | None = None
        if not is_photo and item.get('live_photo_of'):
            ref = str(item['live_photo_of']).strip()
            if ref in by_tag and by_tag[ref].get('kind') == 'photo':
                live_partner = ref
            elif ref.lower() in photo_by_name:
                live_partner = photo_by_name[ref.lower()]
            if live_partner:
                live_pairs += 1

        fps_val = 0.0 if is_photo else _parse_fps(item.get('fps'), item.get('r_fps'), default=30.0)
        raw_dur = float(item.get('dur') or 0.0) if not is_photo else 999.0
        capture_date = str(item.get('date') or '')

        if tag in subwin_map:
            base_raw = base_tag_map.get(tag)
            for sw_id, sw_raw in sorted(subwin_map[tag], key=lambda kv: kv[0]):
                tags = _normalize_tag_entry(sw_id, sw_raw, base_raw, warnings)
                ss = sw_raw.get('ss')
                se = sw_raw.get('se')
                ss_f = float(ss) if ss is not None else 0.0
                se_f = float(se) if se is not None else raw_dur
                sw_dur = max(0.0, se_f - ss_f) if (ss is not None and se is not None) else raw_dur
                if tags['usable_dur_s'] is not None:
                    sw_dur = min(sw_dur, tags['usable_dur_s']) if sw_dur > 0 else tags['usable_dur_s']
                candidates.append({
                    'id': sw_id,
                    'asset': tag,
                    'is_photo': is_photo,
                    'is_subwindow': True,
                    'ss': round(ss_f, 3) if ss is not None else None,
                    'se': round(se_f, 3) if se is not None else None,
                    'dur': round(sw_dur, 3),
                    'fps': fps_val,
                    'date': tags['date_override'] or capture_date,
                    'capture_date': capture_date,
                    'live_photo_partner': live_partner,
                    'signals': sigs,
                    'tags': tags,
                })
                subwindow_count += 1
        else:
            braw = base_tag_map.get(tag)
            tags = _normalize_tag_entry(tag, braw, None, warnings) if braw is not None else _empty_tags()
            eff_dur = raw_dur
            if not is_photo and tags['usable_dur_s'] is not None:
                eff_dur = min(raw_dur, tags['usable_dur_s']) if raw_dur > 0 else tags['usable_dur_s']
            candidates.append({
                'id': tag,
                'asset': tag,
                'is_photo': is_photo,
                'is_subwindow': False,
                'ss': None,
                'se': None,
                'dur': round(eff_dur, 3),
                'fps': fps_val,
                'date': tags['date_override'] or capture_date,
                'capture_date': capture_date,
                'live_photo_partner': live_partner,
                'signals': sigs,
                'tags': tags,
            })

    if missing_signals > 0:
        warnings.append(
            f"{missing_signals} asset(s) missing 'signals' in manifest.json; using fallback neutral "
            'defaults (run `ingest --signals-only` to populate).'
        )

    skipped = sum(1 for c in candidates if c['tags']['hygiene'] == 'skip')
    meta = {
        'pool_total': len(candidates),
        'pool_clean': len(candidates) - skipped,
        'videos': len(videos),
        'photos': len(photos),
        'skipped': skipped,
        'subwindows': subwindow_count,
        'live_photo_pairs': live_pairs,
        'signals_present': signals_present,
    }
    return candidates, meta


def _compute_dominant_face_anchor(candidates: list[dict[str, Any]]) -> str | None:
    counts = Counter(
        c['tags']['face_anchor']
        for c in candidates
        if c['tags']['hygiene'] != 'skip' and c['tags']['face_anchor'] in ('left', 'center', 'right')
    )
    if not counts:
        return None
    pref = {'center': 0, 'left': 1, 'right': 2}
    return sorted(counts.items(), key=lambda kv: (-kv[1], pref[kv[0]]))[0][0]


def _cont_signal_value(name: str, sigs: dict[str, Any]) -> tuple[float, str]:
    if name == 'symmetry_score':
        v = float(sigs['symmetry_score'])
        return _clamp((v - 0.65) / 0.35, 0.0, 1.0), f'symmetry={v:.2f}'
    if name == 'contrast_span':
        v = float(sigs['contrast_span'])
        return _clamp(v / 180.0, 0.0, 1.0), f'contrast={v:.0f}'
    if name == 'mean_sat':
        v = float(sigs['mean_sat'])
        return _clamp(v / 65.0, 0.0, 1.0), f'sat={v:.0f}'
    if name == 'mean_luma_low':
        v = float(sigs['mean_luma'])
        return _clamp((125.0 - v) / 115.0, 0.0, 1.0), f'low_luma={v:.0f}'
    if name == 'mean_luma_high':
        v = float(sigs['mean_luma'])
        return _clamp((v - 125.0) / 115.0, 0.0, 1.0), f'high_luma={v:.0f}'
    if name == 'motion_score':
        v = float(sigs['motion_score'])
        return _clamp(v / 45.0, 0.0, 1.0), f'motion={v:.1f}'
    if name == 'audio_dynamic_db':
        v = sigs.get('audio_dynamic_db')
        if v is None:
            return 0.0, 'audio_dyn=none'
        fv = float(v)
        return _clamp(fv / 24.0, 0.0, 1.0), f'audio_dyn={fv:.1f}dB'
    return 0.0, name


def _eval_weight_block(
    cand: dict[str, Any], block: dict[str, Any], sign: float = 1.0,
) -> tuple[float, list[tuple[float, str]]]:
    total = 0.0
    contribs: list[tuple[float, str]] = []
    tags = cand['tags']
    sigs = cand['signals']
    media_type = 'photo' if cand['is_photo'] else 'video'

    for field in ('subjects', 'mood', 'audio_tags'):
        wmap = block.get(field)
        if not wmap:
            continue
        for val in tags[field]:
            if val in wmap:
                d = sign * float(wmap[val])
                total += d
                contribs.append((d, val))

    for field in ('framing', 'camera', 'lighting'):
        wmap = block.get(field)
        val = tags[field]
        if wmap and val and val in wmap:
            d = sign * float(wmap[val])
            total += d
            contribs.append((d, val))

    sig_scalars = (
        ('orientation', sigs['orientation']),
        ('media_type', media_type),
        ('brightness_bucket', sigs['brightness_bucket']),
        ('motion_bucket', sigs['motion_bucket']),
    )
    for field, val in sig_scalars:
        wmap = block.get(field)
        if wmap and val in wmap:
            d = sign * float(wmap[val])
            total += d
            contribs.append((d, val))

    cmap = block.get('continuous')
    if cmap:
        for cname, cw in cmap.items():
            norm_v, lbl = _cont_signal_value(cname, sigs)
            if norm_v > 0.02:
                d = sign * float(cw) * norm_v
                total += d
                contribs.append((d, lbl))
    return total, contribs


def _score_candidate(
    cand: dict[str, Any],
    vibe: str,
    profile: dict[str, Any],
    dominant_face: str | None,
    tags_used: bool,
) -> tuple[float, list[tuple[float, str]]]:
    total, contribs = _eval_weight_block(cand, profile['base_weights'], sign=1.0)
    tags = cand['tags']
    sigs = cand['signals']

    if tags_used:
        q = tags['quality']
        q_delta = (q - 3) * float(profile.get('quality_step', 1.2))
        if q <= 2:
            q_delta -= float(profile.get('low_quality_penalty', 1.0))
        if abs(q_delta) > 1e-6:
            total += q_delta
            contribs.append((q_delta, f'quality={q}/5'))

    if tags['hygiene'] == 'trim_hazard':
        total -= 0.4
        contribs.append((-0.4, 'trim_hazard'))

    # Style-specific combo adjustments.
    if vibe == 'core_memories' and dominant_face:
        if tags['face_anchor'] == dominant_face:
            total += 3.2
            contribs.append((3.2, f'face_anchor={dominant_face} match'))
        elif tags['face_anchor'] in ('left', 'center', 'right'):
            total += 0.9
            contribs.append((0.9, f"face_anchor={tags['face_anchor']}"))
    elif vibe == 'midnight_dream':
        is_bright = tags['lighting'] == 'bright_sun' or sigs['brightness_bucket'] in ('bright_vivid', 'day')
        if 'action_jump' in tags['subjects'] and is_bright:
            total -= 3.4
            contribs.append((-3.4, 'bright-day action_jump'))
    elif vibe == 'bw_noir':
        if tags['lighting'] == 'overcast' and float(sigs['contrast_span']) < 95.0:
            total -= 2.6
            contribs.append((-2.6, 'flat overcast low-contrast'))
        if 'selfie_05x' in tags['subjects'] and ('playful' in tags['mood'] or 'chaotic' in tags['mood']):
            total -= 1.8
            contribs.append((-1.8, 'goofy selfie_05x'))
    elif vibe == 'sunlit_postcard':
        if float(sigs['symmetry_score']) >= 0.88 and (
            tags['camera'] in ('locked_off', 'still') or sigs['motion_bucket'] in ('locked_off', 'still')
        ):
            total += 1.6
            contribs.append((1.6, 'locked-off symmetry'))
    elif vibe == 'burst_vlog':
        if float(sigs['mean_sat']) < 12.0 and sigs['brightness_bucket'] == 'dusk_moody':
            total -= 1.4
            contribs.append((-1.4, 'dull low-sat tone'))
    elif vibe == 'magazine_editorial':
        if 'nightlife_street' in tags['subjects'] and ('chaotic' in tags['mood'] or tags['camera'] == 'handheld'):
            total -= 1.8
            contribs.append((-1.8, 'messy nightlife'))
    elif vibe == 'camcorder_98':
        if not cand['is_photo'] and sigs.get('audio_rms_db') is None:
            total -= 1.6
            contribs.append((-1.6, 'mute video'))
    elif vibe == 'indie_cinema':
        if not cand['is_photo'] and cand['dur'] >= 4.0 and sigs['motion_bucket'] in ('locked_off', 'gentle'):
            total += 1.0
            contribs.append((1.0, f"steady {cand['dur']:.1f}s hold"))
    elif vibe == 'hype_kinetic':
        if not cand['is_photo'] and cand['dur'] <= 3.0 and sigs['motion_bucket'] == 'high_action':
            total += 1.0
            contribs.append((1.0, 'punchy high-action clip'))
    elif vibe == 'closing_credits':
        fa = tags['face_anchor']
        if fa == 'right':
            total += 1.6
            contribs.append((1.6, 'face_anchor=right (clears left rail)'))
        elif fa == 'left':
            total -= 1.4
            contribs.append((-1.4, 'face_anchor=left (under credit rail)'))
        elif fa == 'none':
            total += 0.5
            contribs.append((0.5, 'open frame for credit rail'))
    elif vibe == 'horizon_invert':
        if not cand['is_photo'] and cand['dur'] >= 3.0 and (
            tags['camera'] in ('locked_off', 'slow_pan', 'drone')
            or sigs['motion_bucket'] in ('locked_off', 'gentle')
        ):
            total += 1.8
            contribs.append((1.8, f"expansive {cand['dur']:.1f}s hold"))
    elif vibe == 'cinema_grid':
        if not cand['is_photo']:
            if cand['fps'] < 20.0:
                total -= 1.8
                contribs.append((-1.8, f"sub-20fps ({cand['fps']:.1f})"))
            elif cand['fps'] >= 24.0:
                total += 0.6
                contribs.append((0.6, f"crisp {cand['fps']:.0f}fps"))
    elif vibe == 'print_toss':
        if cand['is_photo'] and tags['framing'] in ('flatlay', 'closeup', 'detail'):
            total += 1.2
            contribs.append((1.2, f"tactile {tags['framing']} print"))
    elif vibe == 'aperture_split':
        if tags['lighting'] in ('overcast', 'dusk_blue', 'harsh_shadow') and float(sigs['contrast_span']) >= 100.0:
            total += 1.4
            contribs.append((1.4, 'architectural contrast'))
    elif vibe == 'stencil_slice':
        if not cand['is_photo'] and float(sigs['contrast_span']) >= 120.0 and float(sigs['motion_score']) >= 18.0:
            total += 1.8
            contribs.append((1.8, 'high-contrast kinetic impact'))
    elif vibe == 'epilogue_roll':
        if sigs['orientation'] == 'landscape' and tags['lighting'] in ('golden_hour', 'indoor_warm', 'night_warm', 'dusk_blue'):
            total += 1.2
            contribs.append((1.2, 'warm 3:2 inset frame'))

    # Mild tie-breaker for longer usable video clips when everything else is equal.
    if not cand['is_photo'] and not tags_used and vibe in ('sunlit_postcard', 'indie_cinema', 'camcorder_98'):
        if cand['dur'] >= 3.5:
            total += 0.35
            contribs.append((0.35, f"dur={cand['dur']:.1f}s"))

    return round(total, 3), contribs


def _fmt_top_contribs(contribs: list[tuple[float, str]], positive: bool, limit: int = 3) -> str:
    items = [c for c in contribs if (c[0] > 0.15 if positive else c[0] < -0.15)]
    items.sort(key=lambda c: (-c[0] if positive else c[0]))
    if not items:
        return ''
    return ', '.join(f'{lbl} ({d:+.1f})' for d, lbl in items[:limit])


def _primary_signature(cand: dict[str, Any]) -> tuple[str, str, str]:
    tags = cand['tags']
    sigs = cand['signals']
    subj = tags['subjects'][0] if tags['subjects'] else sigs['motion_bucket']
    light = tags['lighting'] or sigs['brightness_bucket']
    return subj, light, sigs['orientation']


def _dedup_live_photos(
    clean_scored: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Keep the higher-scoring member of each mobile motion photo pair."""
    by_asset: dict[str, list[dict[str, Any]]] = {}
    for c in clean_scored:
        by_asset.setdefault(c['asset'], []).append(c)

    dropped_ids: set[str] = set()
    excluded: list[dict[str, Any]] = []
    for c in clean_scored:
        if c['id'] in dropped_ids or c['is_photo']:
            continue
        partner_tag = c.get('live_photo_partner')
        if not partner_tag or partner_tag not in by_asset:
            continue
        partners = [p for p in by_asset[partner_tag] if p['id'] not in dropped_ids]
        if not partners:
            continue
        partner = max(partners, key=lambda x: x['score'])
        if partner['score'] > c['score']:
            dropped_ids.add(c['id'])
            excluded.append({
                'id': c['id'],
                'asset': c['asset'],
                'is_photo': c['is_photo'],
                'score': c['score'],
                'reason': (
                    f"Motion photo duplicate of {partner['id']} "
                    f"(kept photo {partner['id']}, score {partner['score']:.2f} vs {c['score']:.2f})"
                ),
            })
        else:
            dropped_ids.add(partner['id'])
            excluded.append({
                'id': partner['id'],
                'asset': partner['asset'],
                'is_photo': partner['is_photo'],
                'score': partner['score'],
                'reason': (
                    f"Motion photo duplicate of {c['id']} "
                    f"(kept video {c['id']}, score {c['score']:.2f} vs {partner['score']:.2f})"
                ),
            })
    kept = [c for c in clean_scored if c['id'] not in dropped_ids]
    return kept, excluded


def _greedy_diverse_pick(
    pool: list[dict[str, Any]], k: int, div_w: float, already: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    if k <= 0 or not pool:
        return []
    if div_w <= 0.0:
        return pool[:k]
    rem = list(pool)
    chosen: list[dict[str, Any]] = []
    sig_counts: Counter[tuple[str, str, str]] = Counter()
    asset_counts: Counter[str] = Counter()
    for a in (already or []):
        sig_counts[_primary_signature(a)] += 1
        asset_counts[a['asset']] += 1
    while rem and len(chosen) < k:
        best_i = 0
        best_val = -1e9
        for i, c in enumerate(rem):
            pen = div_w * sig_counts[_primary_signature(c)] + 0.6 * asset_counts[c['asset']]
            val = c['score'] - pen
            if val > best_val:
                best_val = val
                best_i = i
        pick = rem.pop(best_i)
        chosen.append(pick)
        sig_counts[_primary_signature(pick)] += 1
        asset_counts[pick['asset']] += 1
    return chosen


def _slot_fit_score(
    cand: dict[str, Any], slot: dict[str, Any], dominant_face: str | None,
) -> tuple[float, list[tuple[float, str]]]:
    total = 0.0
    contribs: list[tuple[float, str]] = []
    if slot.get('prefer'):
        d, cs = _eval_weight_block(cand, slot['prefer'], sign=1.0)
        total += d
        contribs.extend(cs)
    if slot.get('avoid'):
        d, cs = _eval_weight_block(cand, slot['avoid'], sign=-1.0)
        total += d
        contribs.extend(cs)
    if slot.get('prefer_face_anchor_match') and dominant_face:
        if cand['tags']['face_anchor'] == dominant_face:
            bonus = float(slot['prefer_face_anchor_match'])
            total += bonus
            contribs.append((bonus, f'face_anchor={dominant_face}'))
    return round(total, 3), contribs


def _is_slot_eligible(
    cand: dict[str, Any],
    slot: dict[str, Any],
    *,
    strict_dur: bool = True,
    strict_fps: bool = True,
    strict_photo: bool = True,
    strict_quality: bool = True,
) -> bool:
    if strict_photo and cand['is_photo'] and not slot.get('allow_photo', True):
        return False
    if not cand['is_photo']:
        min_dur = float(slot.get('min_dur_s') or 0.0)
        if strict_dur and min_dur > 0.0 and cand['dur'] + 1e-6 < min_dur:
            return False
        min_fps = float(slot.get('min_fps') or 0.0)
        if strict_fps and min_fps > 0.0 and cand['fps'] + 1e-6 < min_fps:
            return False
    min_q = int(slot.get('min_quality') or 0)
    if strict_quality and min_q > 0 and cand['tags']['quality'] < min_q:
        return False
    return True


def _pick_subset(
    active: list[dict[str, Any]],
    profile: dict[str, Any],
    tags_used: bool,
    min_override: int | None,
    max_override: int | None,
    warnings: list[str],
    relax_notes: list[str],
) -> tuple[list[dict[str, Any]], dict[str, int], bool, set[str], float, float]:
    """Select the target subset respecting threshold, photo_ratio, and mandatory slot anchors."""
    n_clean = len(active)
    tc_min, _, tc_max = profile['target_count']
    pf_min, pf_ideal, pf_max = profile['pool_fraction']
    floor_min = max(1, min(n_clean, 4))
    frac_min = max(1, int(math.floor(n_clean * pf_min + 0.5)))
    frac_ideal = max(frac_min, int(math.floor(n_clean * pf_ideal + 0.5)))
    frac_max = max(frac_ideal, int(math.floor(n_clean * pf_max + 0.5)))

    eff_min = min(n_clean, max(floor_min, min(tc_min, frac_min) if n_clean >= tc_max else min(tc_max, frac_min)))
    eff_ideal = min(n_clean, max(eff_min, min(tc_max, frac_ideal)))
    eff_max = min(n_clean, max(eff_ideal, min(tc_max, frac_max)))

    if min_override is not None:
        if min_override < 1:
            warnings.append(f'--min-assets {min_override} clamped to 1')
            min_override = 1
        if min_override > n_clean:
            warnings.append(f'--min-assets {min_override} exceeds clean deduplicated pool ({n_clean}); clamped')
        eff_min = min(n_clean, max(1, min_override))
    if max_override is not None:
        if max_override < 1:
            warnings.append(f'--max-assets {max_override} clamped to 1')
            max_override = 1
        eff_max = min(n_clean, max(1, max_override))
    if eff_min > eff_max:
        if max_override is not None and min_override is None:
            eff_min = eff_max
        elif min_override is not None and max_override is None:
            eff_max = eff_min
        else:
            warnings.append(f'--min-assets ({eff_min}) > --max-assets ({eff_max}); clamping min to max')
            eff_min = eff_max
    eff_ideal = max(eff_min, min(eff_max, eff_ideal))
    target_info = {'min': eff_min, 'ideal': eff_ideal, 'max': eff_max}

    threshold = float(profile['min_score_threshold'] if tags_used else profile.get('signals_only_threshold', 0.0))
    passing = [c for c in active if c['score'] >= threshold]
    relaxed = False
    eff_threshold = threshold
    if len(passing) < eff_min:
        relaxed = True
        eff_threshold = active[eff_min - 1]['score']
        relax_notes.append(
            f'Relaxed min_score_threshold from {threshold:.2f} to {eff_threshold:.2f}: '
            f'only {len(passing)}/{n_clean} clean assets passed (needed >= {eff_min}).'
        )
        k = eff_min
    else:
        k = max(eff_min, min(eff_max, min(len(passing), eff_ideal)))

    pr_min, pr_ideal, pr_max = profile['photo_ratio']
    div_w = float(profile.get('diversity_weight', 0.0)) if tags_used else 0.0
    photos = [c for c in active if c['is_photo']]
    vids = [c for c in active if not c['is_photo']]
    ratio_dropped_ids: set[str] = set()

    if photos and vids:
        pass_p = [c for c in passing if c['is_photo']]
        pass_v = [c for c in passing if not c['is_photo']]
        if not relaxed:
            # Prefer a k in [eff_min, k] satisfiable strictly by passing assets within photo_ratio.
            found_k = None
            for cand_k in range(k, eff_min - 1, -1):
                c_lo = int(math.ceil(cand_k * pr_min - 1e-9))
                c_hi = int(math.floor(cand_k * pr_max + 1e-9))
                if c_lo > c_hi:
                    c_lo = c_hi = max(0, min(cand_k, int(round(cand_k * pr_ideal))))
                lo_ok = max(c_lo, cand_k - len(pass_v))
                hi_ok = min(c_hi, len(pass_p))
                if lo_ok <= hi_ok:
                    found_k = cand_k
                    break
            if found_k is not None:
                k = found_k
            else:
                k = eff_min
        p_lo = int(math.ceil(k * pr_min - 1e-9))
        p_hi = int(math.floor(k * pr_max + 1e-9))
        if p_lo > p_hi:
            p_lo = p_hi = max(0, min(k, int(round(k * pr_ideal))))
        initial = _greedy_diverse_pick(active, k, div_w)
        p_cur = sum(1 for c in initial if c['is_photo'])
        p_target = max(p_lo, min(p_hi, p_cur))
        if not relaxed:
            pass_lo = max(p_lo, k - len(pass_v))
            pass_hi = min(p_hi, len(pass_p))
            if pass_lo <= pass_hi:
                p_target = max(pass_lo, min(pass_hi, p_target))
        feas_lo = max(0, k - len(vids))
        feas_hi = min(k, len(photos))
        if p_target < feas_lo:
            relaxed = True
            relax_notes.append(
                f'Relaxed photo_ratio max {pr_max:.2f}: only {len(vids)} clean video(s) available '
                f'for {k} selected assets.'
            )
            p_target = feas_lo
        elif p_target > feas_hi:
            relaxed = True
            relax_notes.append(
                f'Relaxed photo_ratio min {pr_min:.2f}: only {len(photos)} clean photo(s) available '
                f'for {k} selected assets.'
            )
            p_target = feas_hi
        v_target = k - p_target
        if not relaxed and (p_target > len(pass_p) or v_target > len(pass_v)):
            relaxed = True
            relax_notes.append(
                f'Pulled below-threshold asset(s) to honor photo_ratio ({pr_min:.0%}-{pr_max:.0%}) '
                f'at minimum count {k} ({len(pass_p)} passing photo(s), {len(pass_v)} passing video(s)).'
            )
        if p_target >= v_target:
            picked_p = _greedy_diverse_pick(photos, p_target, div_w)
            picked_v = _greedy_diverse_pick(vids, v_target, div_w, already=picked_p)
        else:
            picked_v = _greedy_diverse_pick(vids, v_target, div_w)
            picked_p = _greedy_diverse_pick(photos, p_target, div_w, already=picked_v)
        chosen = picked_p + picked_v
        chosen_ids = {c['id'] for c in chosen}
        if p_cur > p_target:
            for c in photos:
                if c['id'] not in chosen_ids and c['score'] >= (chosen[-1]['score'] if chosen else -1e9):
                    ratio_dropped_ids.add(c['id'])
        elif p_cur < p_target:
            for c in vids:
                if c['id'] not in chosen_ids and c['score'] >= (chosen[-1]['score'] if chosen else -1e9):
                    ratio_dropped_ids.add(c['id'])
    else:
        if not photos and pr_min > 0.0:
            warnings.append(f'Pool is video-only; skipped photo_ratio min {pr_min:.2f}.')
        elif not vids and pr_max < 1.0:
            warnings.append(f'Pool is photo-only; skipped photo_ratio max {pr_max:.2f}.')
        chosen = _greedy_diverse_pick(active, k, div_w)
        chosen_ids = {c['id'] for c in chosen}

    # Ensure every strongly constrained video anchor slot has an eligible candidate if one exists.
    locked_ids: set[str] = set()
    for slot in profile['slots']:
        if slot.get('allow_photo', True):
            continue
        need_min = 1 if slot['count'][2] == 1 else min(slot['count'][0], 2)
        if not (float(slot.get('min_dur_s') or 0.0) >= 1.5 or float(slot.get('min_fps') or 0.0) > 0.0):
            continue
        elig_chosen = [c for c in chosen if c['id'] not in locked_ids and _is_slot_eligible(c, slot)]
        if len(elig_chosen) >= need_min:
            locked_ids.add(elig_chosen[0]['id'])
            continue
        elig_out = [c for c in vids if c['id'] not in chosen_ids and _is_slot_eligible(c, slot)]
        while len(elig_chosen) < need_min and elig_out:
            replace_pool = sorted(
                [c for c in chosen if not c['is_photo'] and c['id'] not in locked_ids and c not in elig_chosen],
                key=lambda x: x['score'],
            )
            if not replace_pool:
                break
            cand_in = elig_out.pop(0)
            cand_out = replace_pool[0]
            chosen.remove(cand_out)
            chosen_ids.remove(cand_out['id'])
            chosen.append(cand_in)
            chosen_ids.add(cand_in['id'])
            elig_chosen.append(cand_in)
            locked_ids.add(cand_in['id'])

    chosen.sort(key=lambda c: (-c['score'], -c['tags']['quality'], c['id']))
    cutoff = chosen[-1]['score'] if chosen else threshold
    return chosen, target_info, relaxed, ratio_dropped_ids, eff_threshold, cutoff


def _triptych_pair_cohesion(a: dict[str, Any], b: dict[str, Any]) -> tuple[float, list[str]]:
    score = 0.0
    notes: list[str] = []
    ta, tb = a['tags'], b['tags']
    sa, sb = a['signals'], b['signals']
    if ta['lighting'] and ta['lighting'] == tb['lighting']:
        score += 2.6
        notes.append(f"{ta['lighting']} lighting")
    elif sa['brightness_bucket'] == sb['brightness_bucket']:
        score += 1.0
        notes.append(f"{sa['brightness_bucket']} tone")
    shared_mood = sorted(set(ta['mood']) & set(tb['mood']))
    if shared_mood:
        score += 1.2 * len(shared_mood)
        notes.append(f'{shared_mood[0]} mood')
    shared_subj = sorted(set(ta['subjects']) & set(tb['subjects']))
    if shared_subj:
        score += 1.0
        notes.append(shared_subj[0])
    if sa['orientation'] == sb['orientation']:
        score += 0.8
    dl = abs(float(sa['mean_luma']) - float(sb['mean_luma']))
    if dl < 45.0:
        score += 0.9 * (1.0 - dl / 45.0)
    ds = abs(float(sa['mean_sat']) - float(sb['mean_sat']))
    if ds < 25.0:
        score += 0.5
    if a['asset'] == b['asset']:
        score -= 3.0
    return score, notes


def _pick_triptych_spreads(
    rem: list[dict[str, Any]],
    slot: dict[str, Any],
    n_triples: int,
    dominant_face: str | None,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Greedily pick cohesive triples of 3 for magazine_editorial triptych_spreads."""
    pool = list(rem)
    picked: list[dict[str, Any]] = []
    notes_by_id: dict[str, str] = {}
    for ti in range(1, n_triples + 1):
        if len(pool) < 3:
            break
        fits = {c['id']: _slot_fit_score(c, slot, dominant_face)[0] for c in pool}
        top = sorted(pool, key=lambda c: -(fits[c['id']] + 0.5 * c['score']))[:16]
        best_triple: tuple[dict[str, Any], dict[str, Any], dict[str, Any]] | None = None
        best_val = -1e9
        best_tags: list[str] = []
        for a, b, c in itertools.combinations(top, 3):
            if a['asset'] == b['asset'] == c['asset']:
                continue
            cab, nab = _triptych_pair_cohesion(a, b)
            cbc, nbc = _triptych_pair_cohesion(b, c)
            cac, nac = _triptych_pair_cohesion(a, c)
            val = fits[a['id']] + fits[b['id']] + fits[c['id']] + cab + cbc + cac
            if val > best_val:
                best_val = val
                best_triple = (a, b, c)
                best_tags = nab + nbc + nac
        if not best_triple:
            break
        common = [k for k, _ in Counter(best_tags).most_common(2)]
        label = ', '.join(common) if common else 'matched tone'
        for item in best_triple:
            picked.append(item)
            pool.remove(item)
            notes_by_id[item['id']] = f'triptych triple #{ti} ({label})'
    return picked, notes_by_id


def _energy_key(c: dict[str, Any]) -> float:
    mot = float(c['signals']['motion_score']) / 45.0
    sat = float(c['signals']['mean_sat']) / 65.0
    tags = c['tags']
    bonus = 0.0
    if 'high_energy' in tags['mood'] or 'chaotic' in tags['mood']:
        bonus += 0.8
    if 'action_jump' in tags['subjects'] or 'nightlife_street' in tags['subjects']:
        bonus += 0.6
    if 'serene' in tags['mood'] or 'minimal' in tags['mood']:
        bonus -= 0.5
    return mot + 0.4 * sat + bonus


def _dusk_stage(c: dict[str, Any]) -> tuple[int, float]:
    lt = c['tags']['lighting']
    if lt in _LIGHTING_DUSK_ORDER:
        return _LIGHTING_DUSK_ORDER[lt], -float(c['signals']['mean_luma'])
    bb = c['signals']['brightness_bucket']
    stage = {'bright_vivid': 0, 'day': 1, 'dusk_moody': 5, 'night': 7}.get(bb, 3)
    return stage, -float(c['signals']['mean_luma'])


def _order_slot_items(items: list[dict[str, Any]], slot: dict[str, Any], sort_mode: str) -> list[dict[str, Any]]:
    if len(items) <= 1 or slot.get('group_size'):
        return items
    if slot.get('chronological') or sort_mode == 'chronological':
        return sorted(items, key=lambda c: (c['date'] or '9999-99-99', c['asset'], c['ss'] or 0.0, c['id']))
    if slot.get('scramble_contrast') or (sort_mode == 'scramble_contrast' and len(items) >= 4):
        by_luma = sorted(items, key=lambda c: (float(c['signals']['mean_luma']), float(c['signals']['mean_sat'])))
        out: list[dict[str, Any]] = []
        lo, hi = 0, len(by_luma) - 1
        flip = True
        while lo <= hi:
            cand = by_luma[hi] if flip else by_luma[lo]
            if flip:
                hi -= 1
            else:
                lo += 1
            out.append(cand)
            flip = not flip
        # Light local swap to avoid adjacent items from the same source clip when possible.
        for i in range(1, len(out) - 1):
            if out[i]['asset'] == out[i - 1]['asset']:
                out[i], out[i + 1] = out[i + 1], out[i]
        return out
    if sort_mode == 'dusk_to_midnight':
        return sorted(items, key=lambda c: (*_dusk_stage(c), c['id']))
    if sort_mode == 'day_to_night_acts':
        return sorted(items, key=lambda c: (-float(c['signals']['mean_luma']), -float(c['signals']['contrast_span'])))
    if sort_mode == 'day_to_night':
        return sorted(items, key=lambda c: (*_dusk_stage(c), c['id']))
    if sort_mode == 'energy_hourglass':
        if len(items) <= 2:
            return sorted(items, key=lambda c: (-_energy_key(c), c['id']))
        by_e = sorted(items, key=lambda c: (_energy_key(c), c['id']))
        n = len(by_e)
        n_tail = max(1, n // 3)
        n_head = max(1, (n - n_tail) // 2)
        tail = list(reversed(by_e[:n_tail]))
        rest = by_e[n_tail:]
        head = rest[:n_head]
        mid = list(reversed(rest[n_head:]))
        out = head + mid + tail
        for i in range(1, len(out) - 1):
            if out[i]['asset'] == out[i - 1]['asset'] and out[i + 1]['asset'] != out[i - 1]['asset']:
                out[i], out[i + 1] = out[i + 1], out[i]
        return out
    if sort_mode == 'contrast_alternate':
        by_tone = sorted(
            items,
            key=lambda c: (float(c['signals']['mean_luma']) + 0.35 * float(c['signals']['mean_sat']), c['id']),
        )
        out: list[dict[str, Any]] = []
        lo, hi = 0, len(by_tone) - 1
        flip = True
        while lo <= hi:
            out.append(by_tone[hi] if flip else by_tone[lo])
            if flip:
                hi -= 1
            else:
                lo += 1
            flip = not flip
        for i in range(1, len(out) - 1):
            prev_s = _primary_signature(out[i - 1])
            cur_s = _primary_signature(out[i])
            if out[i]['asset'] == out[i - 1]['asset'] or (cur_s[0] == prev_s[0] and cur_s[2] == prev_s[2]):
                for j in range(i + 1, min(len(out), i + 4)):
                    js = _primary_signature(out[j])
                    if out[j]['asset'] != out[i - 1]['asset'] and (js[0] != prev_s[0] or js[2] != prev_s[2]):
                        out[i], out[j] = out[j], out[i]
                        break
        return out
    if sort_mode == 'energy_asc':
        out = sorted(items, key=lambda c: (_energy_key(c), float(c['signals']['contrast_span']), c['id']))
        for i in range(1, len(out) - 1):
            if out[i]['asset'] == out[i - 1]['asset'] and out[i + 1]['asset'] != out[i - 1]['asset']:
                out[i], out[i + 1] = out[i + 1], out[i]
        return out
    # Default 'arc': rising energy toward the last third, gentle finish.
    if len(items) >= 4:
        by_e = sorted(items, key=lambda c: (_energy_key(c), c['id']))
        tail = by_e.pop()
        out = by_e[:-1] + [tail, by_e[-1]]
        for i in range(1, len(out) - 1):
            if out[i]['asset'] == out[i - 1]['asset'] or _primary_signature(out[i])[0] == _primary_signature(out[i - 1])[0]:
                for j in range(i + 1, len(out)):
                    if out[j]['asset'] != out[i - 1]['asset']:
                        out[i], out[j] = out[j], out[i]
                        break
        return out
    return items


def _assign_slots(
    chosen: list[dict[str, Any]],
    profile: dict[str, Any],
    pool_clean: int,
    dominant_face: str | None,
    relax_notes: list[str],
    warnings: list[str],
    tags_used: bool = True,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, str], bool, bool, list[str]]:
    """Partition selected assets into named structural slots with graceful relaxation."""
    slot_defs = profile['slots']
    assigned: dict[str, list[dict[str, Any]]] = {s['name']: [] for s in slot_defs}
    slot_notes: dict[str, str] = {}
    relaxed = False
    reused = False
    reused_ids: list[str] = []

    if not chosen:
        return assigned, slot_notes, relaxed, reused, reused_ids

    rem = list(chosen)
    total_k = len(chosen)

    def _priority(s: dict[str, Any]) -> tuple[int, float, int]:
        if s['count'][2] == 1:
            return (0, -(float(s.get('min_fps') or 0.0) * 10 + float(s.get('min_dur_s') or 0.0) * 2 + int(s.get('min_quality') or 0)), 0)
        if s.get('group_size'):
            return (1, 0.0, 0)
        if float(s.get('min_fps') or 0.0) > 0.0:
            return (2, -float(s['min_fps']), 0)
        if not s.get('allow_photo', True):
            return (3, -float(s.get('min_dur_s') or 0.0), 0)
        return (4, -float(s.get('min_dur_s') or 0.0), -int(s['count'][0]))

    def _pick_best_for_slot(
        slot: dict[str, Any], count: int, max_per_source: int,
    ) -> list[dict[str, Any]]:
        nonlocal relaxed
        picked: list[dict[str, Any]] = []
        src_counts: Counter[str] = Counter()
        sig_counts: Counter[tuple[str, str, str]] = Counter()
        tiers = [
            (True, True, True, tags_used, ''),
            *(([(True, True, True, False, 'min_quality')] if tags_used else [])),
            (False, True, True, False, 'min_dur_s'),
            (False, False, True, False, 'min_fps'),
            (False, False, False, False, 'allow_photo'),
        ]
        for sdur, sfps, sphoto, sq, relax_label in tiers:
            if len(picked) >= count or not rem:
                break
            while len(picked) < count:
                elig = [
                    c for c in rem
                    if src_counts[c['asset']] < max_per_source
                    and _is_slot_eligible(c, slot, strict_dur=sdur, strict_fps=sfps, strict_photo=sphoto, strict_quality=sq)
                ]
                if not elig:
                    break
                if relax_label:
                    relaxed = True
                    msg = f"Slot '{slot['name']}': relaxed {relax_label} (no strictly eligible candidate left)."
                    if msg not in relax_notes:
                        relax_notes.append(msg)
                        warnings.append(msg)
                best_c = None
                best_v = -1e9
                best_cs: list[tuple[float, str]] = []
                for c in elig:
                    sf, scs = _slot_fit_score(c, slot, dominant_face)
                    dpen = 0.9 * sig_counts[_primary_signature(c)] if slot.get('diversify') else 0.0
                    v = sf + 0.08 * c['score'] - dpen
                    if v > best_v:
                        best_v = v
                        best_c = c
                        best_cs = scs
                assert best_c is not None
                rem.remove(best_c)
                picked.append(best_c)
                src_counts[best_c['asset']] += 1
                sig_counts[_primary_signature(best_c)] += 1
                why = _fmt_top_contribs(best_cs, positive=True, limit=2)
                dur_str = '' if best_c['is_photo'] else f"dur {best_c['dur']:.1f}s"
                bits = [b for b in (dur_str, why) if b]
                slot_notes[best_c['id']] = (
                    f"slot {slot['name']} ({'; '.join(bits)})" if bits else f"slot {slot['name']}"
                )
        return picked

    # 1. Assign single-asset anchor slots first (only if enough assets exist; prioritize opener/closer).
    single_slots = [s for s in slot_defs if s['count'][2] == 1]
    single_slots.sort(key=_priority)
    for s in single_slots:
        if not rem:
            break
        assigned[s['name']] = _pick_best_for_slot(s, 1, max_per_source=1)

    # 2. Compute budgets for multi-asset slots from remaining selected assets.
    multi_slots = [s for s in slot_defs if s['count'][2] > 1]
    rem_after_singles = len(rem)
    budgets: dict[str, int] = {s['name']: 0 for s in multi_slots}

    # Handle grouped slots (e.g. magazine_editorial triptych_spreads, multiples of 3).
    for s in multi_slots:
        gs = int(s.get('group_size') or 0)
        if gs > 1:
            if rem_after_singles >= 15 and s['count'][2] >= 9:
                budgets[s['name']] = 9
            elif rem_after_singles >= 7 and s['count'][2] >= 6:
                budgets[s['name']] = 6
            elif rem_after_singles >= 3 and s['count'][2] >= 3:
                budgets[s['name']] = 3
            else:
                budgets[s['name']] = 0
                if total_k >= 4:
                    relax_notes.append(
                        f"Slot '{s['name']}': fewer than {gs} assets remained for a cohesive triple."
                    )

    ungrouped = [s for s in multi_slots if not s.get('group_size')]
    leftover = max(0, rem_after_singles - sum(budgets.values()))
    if ungrouped and leftover > 0:
        # Preserve exact-count fixed slots (e.g. grid4_tiles = 4) when pool has room.
        for s in ungrouped:
            if s['count'][0] == s['count'][2] and leftover >= s['count'][0] + len(ungrouped) - 1:
                budgets[s['name']] = s['count'][0]
                leftover -= s['count'][0]
        flex = [s for s in ungrouped if budgets[s['name']] == 0]
        if flex and leftover > 0:
            # Give every flex slot at least 1 if leftover allows, then distribute by ideal count.
            for s in sorted(flex, key=_priority):
                if leftover <= 0:
                    break
                budgets[s['name']] = 1
                leftover -= 1
            while leftover > 0:
                progressed = False
                for s in sorted(flex, key=lambda x: -(x['count'][1] - budgets[x['name']])):
                    if leftover <= 0:
                        break
                    if budgets[s['name']] < s['count'][2]:
                        budgets[s['name']] += 1
                        leftover -= 1
                        progressed = True
                if not progressed:
                    # All flex slots hit max; put extra in the largest-cap flex slot.
                    biggest = max(flex, key=lambda x: x['count'][2])
                    budgets[biggest['name']] += leftover
                    leftover = 0

    # 3. Assign multi-asset slots in priority order.
    for s in sorted(multi_slots, key=_priority):
        b = budgets[s['name']]
        if b <= 0 or not rem:
            continue
        gs = int(s.get('group_size') or 0)
        if gs == 3:
            picked, tnotes = _pick_triptych_spreads(rem, s, b // 3, dominant_face)
            picked_ids = {c['id'] for c in picked}
            rem = [c for c in rem if c['id'] not in picked_ids]
            assigned[s['name']] = picked
            slot_notes.update(tnotes)
        else:
            max_src = 1 if b <= 4 else 2
            picked = _pick_best_for_slot(s, b, max_per_source=max_src)
            if len(picked) < b and rem:
                picked.extend(_pick_best_for_slot(s, b - len(picked), max_per_source=2))
            if len(picked) < b and rem:
                picked.extend(_pick_best_for_slot(s, b - len(picked), max_per_source=99))
            assigned[s['name']] = picked

    # Place any unallocated selected assets (e.g. if a triptych could only form fewer triples) into best slot.
    for c in list(rem):
        target_slot = max(
            slot_defs,
            key=lambda s: (
                0 if s.get('group_size') else (1 if s['count'][2] > 1 else 0),
                _slot_fit_score(c, s, dominant_face)[0] if _is_slot_eligible(c, s) else -50.0,
                s['count'][2],
            ),
        )
        assigned[target_slot['name']].append(c)
        rem.remove(c)
        slot_notes[c['id']] = f"slot {target_slot['name']} (overflow fill)"

    # Optional reuse_in_slots ONLY when pool_clean < sum(slot.min) and a slot is still empty.
    sum_slot_min = sum(s['count'][0] for s in slot_defs)
    if pool_clean < sum_slot_min:
        for s in slot_defs:
            if s.get('group_size') or assigned[s['name']]:
                continue
            elig = [c for c in chosen if _is_slot_eligible(c, s)]
            if not elig:
                elig = list(chosen)
            best = max(elig, key=lambda c: _slot_fit_score(c, s, dominant_face)[0] + 0.3 * c['score'])
            assigned[s['name']].append(best)
            reused = True
            if best['id'] not in reused_ids:
                reused_ids.append(best['id'])
        if reused:
            relaxed = True
            relax_notes.append(
                f'Pool has only {pool_clean} clean asset(s) (< sum of slot minimums {sum_slot_min}); '
                f'reused {", ".join(reused_ids)} to cover empty slot(s).'
            )

    # 4. Order items inside each slot according to sort_mode.
    sort_mode = profile['sort_mode']
    for s in slot_defs:
        assigned[s['name']] = _order_slot_items(assigned[s['name']], s, sort_mode)

    return assigned, slot_notes, relaxed, reused, reused_ids


def select_for_style(
    candidates: list[dict[str, Any]],
    pool_meta: dict[str, Any],
    vibe: str,
    tags_used: bool,
    base_warnings: list[str],
    min_override: int | None = None,
    max_override: int | None = None,
) -> dict[str, Any]:
    profile = STYLE_SELECTION_PROFILES[vibe]
    warnings = list(base_warnings)
    relax_notes: list[str] = []
    dominant_face = _compute_dominant_face_anchor(candidates)

    excluded: list[dict[str, Any]] = []
    clean_scored: list[dict[str, Any]] = []
    contribs_by_id: dict[str, list[tuple[float, str]]] = {}

    for c in candidates:
        if c['tags']['hygiene'] == 'skip':
            sr = c['tags']['skip_reason']
            excluded.append({
                'id': c['id'],
                'asset': c['asset'],
                'is_photo': c['is_photo'],
                'score': -99.0,
                'reason': f'skipped by hygiene ({sr})' if sr else 'skipped by hygiene',
            })
            continue
        sc, cs = _score_candidate(c, vibe, profile, dominant_face, tags_used)
        item = dict(c)
        item['score'] = sc
        clean_scored.append(item)
        contribs_by_id[c['id']] = cs

    active, lp_excluded = _dedup_live_photos(clean_scored)
    excluded.extend(lp_excluded)
    active.sort(key=lambda c: (-c['score'], -c['tags']['quality'], c['id']))

    if not active:
        return {
            'vibe': vibe,
            'pool_total': pool_meta['pool_total'],
            'pool_clean': 0,
            'tags_used': tags_used,
            'warnings': warnings,
            'target_count': {'min': 0, 'ideal': 0, 'max': 0},
            'selected_count': 0,
            'selected_ids': [],
            'photo_count': 0,
            'video_count': 0,
            'photo_ratio_actual': 0.0,
            'fallback_relaxed': True,
            'relax_notes': ['No clean assets available after hygiene filtering.'],
            'sort_mode': profile['sort_mode'],
            'dominant_face_anchor': dominant_face,
            'selected': [],
            'slots': {s['name']: [] for s in profile['slots']},
            'excluded': sorted(excluded, key=lambda x: (-x['score'], x['id'])),
        }

    chosen, target_info, relaxed_pick, ratio_dropped_ids, eff_thr, cutoff = _pick_subset(
        active, profile, tags_used, min_override, max_override, warnings, relax_notes,
    )
    assigned, slot_notes, relaxed_slots, reused, reused_ids = _assign_slots(
        chosen, profile, len(active), dominant_face, relax_notes, warnings, tags_used=tags_used,
    )

    chosen_ids = {c['id'] for c in chosen}
    pr_min, _, pr_max = profile['photo_ratio']
    raw_thr = float(profile['min_score_threshold'] if tags_used else profile.get('signals_only_threshold', 0.0))
    for c in active:
        if c['id'] in chosen_ids:
            continue
        cs = contribs_by_id[c['id']]
        negs = _fmt_top_contribs(cs, positive=False, limit=3)
        poss = _fmt_top_contribs(cs, positive=True, limit=2)
        if c['id'] in ratio_dropped_ids:
            media_lbl = 'photo' if c['is_photo'] else 'video'
            reason = (
                f'excluded by {vibe} photo_ratio cap ({pr_min:.0%}-{pr_max:.0%}; '
                f'{media_lbl} score {c["score"]:.2f})'
            )
            if negs:
                reason += f'; dragged by {negs}'
        elif c['score'] < raw_thr:
            reason = f'below {vibe} threshold ({c["score"]:.2f} < {raw_thr:.2f})'
            if negs:
                reason += f'; penalized by {negs}'
            elif poss:
                reason += f'; only modest match ({poss})'
        else:
            reason = f'outranked for {vibe} (score {c["score"]:.2f}, cutoff {cutoff:.2f})'
            if negs:
                reason += f'; offset by {negs}'
            elif poss:
                reason += f'; lower than top picks ({poss})'
        excluded.append({
            'id': c['id'],
            'asset': c['asset'],
            'is_photo': c['is_photo'],
            'score': c['score'],
            'reason': reason,
        })

    # Emit selected items once each in canonical slot order.
    seen_sel: set[str] = set()
    selected_out: list[dict[str, Any]] = []
    for s in profile['slots']:
        sname = s['name']
        for c in assigned[sname]:
            if c['id'] in seen_sel:
                continue
            seen_sel.add(c['id'])
            cs = contribs_by_id[c['id']]
            pos_str = _fmt_top_contribs(cs, positive=True, limit=4)
            neg_items = [x for x in cs if x[0] <= -1.5]
            neg_items.sort(key=lambda x: x[0])
            reasons: list[str] = []
            if pos_str:
                reasons.append(f'matched: {pos_str}')
            if neg_items:
                lbl_n, val_n = neg_items[0][1], neg_items[0][0]
                reasons.append(f'tradeoff: {lbl_n} ({val_n:+.1f})')
            if c['id'] in slot_notes:
                reasons.append(slot_notes[c['id']])
            if not reasons:
                reasons.append(f'selected for {vibe} (score {c["score"]:.2f}) in {sname}')
            entry: dict[str, Any] = {
                'id': c['id'],
                'asset': c['asset'],
                'is_photo': c['is_photo'],
                'score': c['score'],
                'slot': sname,
                'reasons': reasons,
                'signals': c['signals'],
                'tags_summary': _tags_summary(c['tags']),
            }
            if c['is_subwindow']:
                entry['ss'] = c['ss']
                entry['se'] = c['se']
            selected_out.append(entry)

    photo_count = sum(1 for x in selected_out if x['is_photo'])
    video_count = len(selected_out) - photo_count
    result: dict[str, Any] = {
        'vibe': vibe,
        'pool_total': pool_meta['pool_total'],
        'pool_clean': pool_meta['pool_clean'],
        'tags_used': tags_used,
        'warnings': warnings,
        'target_count': target_info,
        'selected_count': len(selected_out),
        'selected_ids': [x['id'] for x in selected_out],
        'photo_count': photo_count,
        'video_count': video_count,
        'photo_ratio_actual': round(photo_count / len(selected_out), 3) if selected_out else 0.0,
        'fallback_relaxed': bool(relaxed_pick or relaxed_slots),
        'relax_notes': relax_notes,
        'sort_mode': profile['sort_mode'],
        'dominant_face_anchor': dominant_face,
        'selected': selected_out,
        'slots': {s['name']: [c['id'] for c in assigned[s['name']]] for s in profile['slots']},
        'excluded': sorted(excluded, key=lambda x: (-x['score'], x['id'])),
    }
    if reused:
        result['reused'] = True
        result['reused_ids'] = reused_ids
    return result


def _compare_styles(
    styles: dict[str, dict[str, Any]], all_candidate_ids: list[str],
) -> dict[str, Any]:
    sets = {v: set(styles[v]['selected_ids']) for v in STYLE_ORDER}
    pairwise: dict[str, float] = {}
    for a, b in itertools.combinations(STYLE_ORDER, 2):
        union = sets[a] | sets[b]
        jac = len(sets[a] & sets[b]) / len(union) if union else 1.0
        pairwise[f'{a} vs {b}'] = round(jac, 4)
    vals = list(pairwise.values())
    avg_j = round(sum(vals) / len(vals), 4) if vals else 0.0
    min_j = round(min(vals), 4) if vals else 0.0
    max_j = round(max(vals), 4) if vals else 0.0

    counts = Counter()
    for s in sets.values():
        counts.update(s)
    unique_to = {v: sorted(i for i in sets[v] if counts[i] == 1) for v in STYLE_ORDER}
    n_styles = len(STYLE_ORDER)
    always = sorted(i for i, cnt in counts.items() if cnt == n_styles)
    never = sorted(i for i in all_candidate_ids if counts[i] == 0)
    return {
        'pairwise_jaccard': pairwise,
        'avg_jaccard': avg_j,
        'min_jaccard': min_j,
        'max_jaccard': max_j,
        'unique_to_style': unique_to,
        'always_selected': always,
        'never_selected': never,
    }


def _print_select_single(res: dict[str, Any], out_path: str) -> None:
    print(
        f"[{res['vibe']}] selected {res['selected_count']}/{res['pool_clean']} clean "
        f"(pool={res['pool_total']}, V={res['video_count']} P={res['photo_count']}, "
        f"photo_ratio={res['photo_ratio_actual']:.1%}, tags_used={res['tags_used']}, "
        f"relaxed={res['fallback_relaxed']}, sort={res['sort_mode']})"
    )
    if res['dominant_face_anchor']:
        print(f"  dominant_face_anchor: {res['dominant_face_anchor']}")
    for sname, ids in res['slots'].items():
        print(f"  {sname:22s} ({len(ids):2d}): {', '.join(ids) if ids else '-'}")
    for note in res['relax_notes']:
        print(f'  RELAX: {note}')
    for w in res['warnings']:
        print(f'  WARN: {w}')
    print(f'Wrote {out_path}')


def _print_select_all(payload: dict[str, Any], out_path: str) -> None:
    ps = payload['pool_summary']
    cmp_ = payload['comparison']
    print(
        f"Pool: {ps['pool_total']} units ({ps['pool_clean']} clean, {ps['skipped']} skipped, "
        f"{ps['videos']}V/{ps['photos']}P, {ps['subwindows']} sub-windows, "
        f"{ps['live_photo_pairs']} motion photo pairs, tags_used={ps['tags_used']})"
    )
    hdr = f"{'STYLE':20s} {'SEL':>5s} {'V/P':>7s} {'P%':>6s} {'REL':>4s} {'UNIQ':>4s} {'OPENER':>10s}  SLOTS"
    print(hdr)
    print('-' * len(hdr))
    for vibe in STYLE_ORDER:
        r = payload['styles'][vibe]
        first_slot = next(iter(r['slots'].values()), [])
        opener = first_slot[0] if first_slot else '-'
        uniq_n = len(cmp_['unique_to_style'][vibe])
        slot_str = ' '.join(f'{k}:{len(v)}' for k, v in r['slots'].items())
        vp_str = f"{r['video_count']}V/{r['photo_count']}P"
        print(
            f"{vibe:20s} {r['selected_count']:2d}/{r['pool_clean']:<2d} "
            f"{vp_str:>7s} "
            f"{r['photo_ratio_actual'] * 100:5.1f}% "
            f"{('yes' if r['fallback_relaxed'] else 'no'):>4s} "
            f"{uniq_n:4d} {opener:>10s}  {slot_str}"
        )
    pw = cmp_['pairwise_jaccard']
    min_pair = min(pw.items(), key=lambda kv: kv[1]) if pw else ('-', 0.0)
    max_pair = max(pw.items(), key=lambda kv: kv[1]) if pw else ('-', 0.0)
    print(
        f"Jaccard: avg={cmp_['avg_jaccard']:.3f}  "
        f"min={cmp_['min_jaccard']:.3f} ({min_pair[0]})  "
        f"max={cmp_['max_jaccard']:.3f} ({max_pair[0]})"
    )
    print(f"Always selected ({len(cmp_['always_selected'])}): {', '.join(cmp_['always_selected']) or 'none'}")
    print(f"Never selected  ({len(cmp_['never_selected'])}): {', '.join(cmp_['never_selected']) or 'none'}")
    seen_w: set[str] = set()
    for vibe in STYLE_ORDER:
        for w in payload['styles'][vibe]['warnings']:
            if w not in seen_w:
                seen_w.add(w)
                print(f'WARN: {w}')
    print(f'Wrote {out_path}')


def cmd_select(args: argparse.Namespace) -> None:
    work = check_safe_workdir(args.work_dir)
    mpath = os.path.join(work, 'manifest.json')
    if not os.path.isfile(mpath):
        die(f'manifest.json not found in {work}. Run `ingest` first.')
    with open(mpath, encoding='utf-8') as f:
        manifest = json.load(f)

    warnings: list[str] = []
    tags_path = os.path.realpath(args.tags) if args.tags else os.path.join(work, 'asset_tags.json')
    raw_tags: dict[str, Any] | None = None
    tags_used = False
    if os.path.isfile(tags_path):
        with open(tags_path, encoding='utf-8') as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            warnings.append(f'{tags_path}: expected top-level JSON object; running signals-only mode.')
        else:
            raw_tags = loaded
            tags_used = any(k != '_meta' for k in loaded.keys())
            if not tags_used:
                warnings.append(f'{tags_path}: contains no asset entries; running signals-only mode.')
    else:
        warnings.append(
            f'asset_tags.json not found at {tags_path}; running graceful signals-only selection '
            '(tags_used=false).'
        )

    candidates, pool_meta = _build_candidates(manifest, raw_tags, warnings)
    vibe = args.vibe
    out_path = args.out or os.path.join(work, f'selection_{vibe}.json')
    out_path = os.path.realpath(os.path.abspath(out_path))
    check_safe_workdir(os.path.dirname(out_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    if vibe == 'all':
        styles: dict[str, dict[str, Any]] = {}
        for st in STYLE_ORDER:
            styles[st] = select_for_style(
                candidates, pool_meta, st, tags_used, warnings,
                min_override=args.min_assets, max_override=args.max_assets,
            )
        pool_summary = {
            **pool_meta,
            'tags_used': tags_used,
            'dominant_face_anchor': _compute_dominant_face_anchor(candidates),
        }
        payload = {
            'pool_summary': pool_summary,
            'styles': styles,
            'comparison': _compare_styles(styles, [c['id'] for c in candidates]),
        }
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2)
        _print_select_all(payload, out_path)
    else:
        if vibe not in STYLE_SELECTION_PROFILES:
            die(f'Unknown vibe {vibe!r}; expected one of {", ".join(STYLE_ORDER)} or all.')
        res = select_for_style(
            candidates, pool_meta, vibe, tags_used, warnings,
            min_override=args.min_assets, max_override=args.max_assets,
        )
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(res, f, indent=2)
        _print_select_single(res, out_path)
