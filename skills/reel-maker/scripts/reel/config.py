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


FPS = 30


SR = 48000


OUT_W = 1080


OUT_H = 1920


SAFE_TOP = 269       # 14% top header / status bar / top cutout


SAFE_BOTTOM = 480    # 25% bottom handle / caption / audio marquee (y=1440..1920)


SAFE_RIGHT = 162     # 15% right action rail (x=918..1080)


SAFE_RIGHT_TOP = 780 # right action rail vertical start (y=780..1440)


SAFE_LEFT = 65       # left gutter


GRID_3X4_TOP = 240   # 3:4 profile grid crop keeps y=240..1680 (1080x1440)


GRID_3X4_BOT = 1680


VIDEO_EXTS = {'.mov', '.mp4', '.m4v', '.webm', '.mkv', '.avi', '.3gp', '.mts'}


PHOTO_EXTS = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.webp', '.avif', '.dng', '.tif', '.tiff'}


AUDIO_EXTS = {'.mp3', '.wav', '.m4a', '.aac', '.flac', '.ogg'}


HDR_TRANSFERS = {'arib-std-b67', 'smpte2084'}


HDR_TONEMAP = (
    'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,'
    'tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'
)


FONT_FILES: dict[str, str] = {
    'InstrumentSerif-Regular.ttf': 'ofl/instrumentserif/InstrumentSerif-Regular.ttf',
    'InstrumentSerif-Italic.ttf': 'ofl/instrumentserif/InstrumentSerif-Italic.ttf',
    'PlayfairDisplay-Regular.ttf': 'ofl/playfairdisplay/statics/PlayfairDisplay-Regular.ttf',
    'PlayfairDisplay-Italic.ttf': 'ofl/playfairdisplay/statics/PlayfairDisplay-Italic.ttf',
    'PlayfairDisplay-Bold.ttf': 'ofl/playfairdisplay/statics/PlayfairDisplay-Bold.ttf',
    'PlayfairDisplay-BoldItalic.ttf': 'ofl/playfairdisplay/statics/PlayfairDisplay-BoldItalic.ttf',
    'BebasNeue-Regular.ttf': 'ofl/bebasneue/BebasNeue-Regular.ttf',
    'Anton-Regular.ttf': 'ofl/anton/Anton-Regular.ttf',
    'DMMono-Regular.ttf': 'ofl/dmmono/DMMono-Regular.ttf',
    'DMMono-Medium.ttf': 'ofl/dmmono/DMMono-Medium.ttf',
    'SpaceMono-Regular.ttf': 'ofl/spacemono/SpaceMono-Regular.ttf',
    'SpaceMono-Bold.ttf': 'ofl/spacemono/SpaceMono-Bold.ttf',
    'Lato-Regular.ttf': 'ofl/lato/Lato-Regular.ttf',
    'Lato-Italic.ttf': 'ofl/lato/Lato-Italic.ttf',
    'Lato-Bold.ttf': 'ofl/lato/Lato-Bold.ttf',
    'Poppins-Regular.ttf': 'ofl/poppins/Poppins-Regular.ttf',
    'Poppins-Italic.ttf': 'ofl/poppins/Poppins-Italic.ttf',
    'Poppins-Medium.ttf': 'ofl/poppins/Poppins-Medium.ttf',
    'Poppins-SemiBold.ttf': 'ofl/poppins/Poppins-SemiBold.ttf',
    'Poppins-Bold.ttf': 'ofl/poppins/Poppins-Bold.ttf',
    'Jost[wght].ttf': 'ofl/jost/Jost[wght].ttf',
    'Jost-Italic[wght].ttf': 'ofl/jost/Jost-Italic[wght].ttf',
    'Prata-Regular.ttf': 'ofl/prata/Prata-Regular.ttf',
    'ArchivoBlack-Regular.ttf': 'ofl/archivoblack/ArchivoBlack-Regular.ttf',
    'LibreCaslonText-Bold.ttf': 'ofl/librecaslontext/LibreCaslonText-Bold.ttf',
    'SpecialElite-Regular.ttf': 'apache/specialelite/SpecialElite-Regular.ttf',
    'NothingYouCouldDo.ttf': 'ofl/nothingyoucoulddo/NothingYouCouldDo.ttf',
    'PinyonScript-Regular.ttf': 'ofl/pinyonscript/PinyonScript-Regular.ttf',
    'CaveatBrush-Regular.ttf': 'ofl/caveatbrush/CaveatBrush-Regular.ttf',
    'DMSerifDisplay-Regular.ttf': 'ofl/dmserifdisplay/DMSerifDisplay-Regular.ttf',
    'DMSerifDisplay-Italic.ttf': 'ofl/dmserifdisplay/DMSerifDisplay-Italic.ttf',
    'BeVietnamPro-Regular.ttf': 'ofl/bevietnampro/BeVietnamPro-Regular.ttf',
    'BeVietnamPro-Medium.ttf': 'ofl/bevietnampro/BeVietnamPro-Medium.ttf',
    'BeVietnamPro-SemiBold.ttf': 'ofl/bevietnampro/BeVietnamPro-SemiBold.ttf',
    # Static OFL additions (styles 06-10)
    'VT323-Regular.ttf': 'ofl/vt323/VT323-Regular.ttf',
    'ShareTechMono-Regular.ttf': 'ofl/sharetechmono/ShareTechMono-Regular.ttf',
    'BarlowCondensed-Bold.ttf': 'ofl/barlowcondensed/BarlowCondensed-Bold.ttf',
    'BarlowCondensed-ExtraBold.ttf': 'ofl/barlowcondensed/BarlowCondensed-ExtraBold.ttf',
    'CormorantSC-SemiBold.ttf': 'ofl/cormorantsc/CormorantSC-SemiBold.ttf',
    'CormorantSC-Bold.ttf': 'ofl/cormorantsc/CormorantSC-Bold.ttf',
    'CourierPrime-Regular.ttf': 'ofl/courierprime/CourierPrime-Regular.ttf',
    'CourierPrime-Italic.ttf': 'ofl/courierprime/CourierPrime-Italic.ttf',
    # Static OFL addition (style 20 comic_freeze & comic_cover)
    'Bangers-Regular.ttf': 'ofl/bangers/Bangers-Regular.ttf',
}


OFL_FONTS = FONT_FILES  # Backward-compatible alias.


FC_FALLBACKS: dict[str, str] = {
    'Jost-Bold': 'Poppins-Bold.ttf',
    'Jost-ExtraBold': 'Poppins-Bold.ttf',
    'Jost-Black': 'Poppins-Bold.ttf',
    'Jost-SemiBold': 'Poppins-SemiBold.ttf',
    'Jost-Medium': 'Poppins-Medium.ttf',
    'Jost-Regular': 'Poppins-Regular.ttf',
    'Jost': 'Poppins-Regular.ttf',
    'Jost-Italic': 'Poppins-Italic.ttf',
    'Jost-Bold-Italic': 'Poppins-Italic.ttf',
}


STATIC_FALLBACKS: dict[str, str] = {
    'Prata-Regular.ttf': 'PlayfairDisplay-Regular.ttf',
}


GRADES: dict[str, str] = {
    # 8 signature-style grades (v2)
    'sunlit_postcard': (
        'eq=contrast=1.10:brightness=-0.01:saturation=1.22,'
        'colorbalance=rs=-0.04:gs=0.01:bs=0.05:rm=0.03:gm=0.02:bm=-0.03:rh=0.04:gh=0.04:bh=-0.06,'
        "curves=r='0/0 0.25/0.22 0.75/0.78 1/0.94':g='0/0.01 0.5/0.52 1/0.95'"
        ":b='0/0.02 0.5/0.49 0.85/0.80 1/0.86',"
        "selectivecolor=blues='0.25 -0.15 -0.10 0':yellows='-0.05 0.05 0.15 0'"
    ),
    'sunlit_postcard_night': (
        'hqdn3d=1.6:1.3:2.8:2.2,'
        'eq=contrast=1.08:brightness=0.01:saturation=1.15:gamma=1.05,'
        'colorbalance=rs=-0.04:gs=0.01:bs=0.05:rm=0.03:gm=0.02:bm=-0.02:rh=0.04:gh=0.03:bh=-0.05,'
        "curves=r='0/0.01 0.25/0.24 0.75/0.79 1/0.94':g='0/0.015 0.5/0.53 1/0.95'"
        ":b='0/0.025 0.5/0.50 0.85/0.81 1/0.87',"
        "selectivecolor=blues='0.20 -0.12 -0.08 0':yellows='-0.05 0.05 0.12 0'"
    ),
    'vivid_natural': (
        'eq=contrast=1.05:saturation=1.08:brightness=0.0,'
        'colorbalance=rm=0.02:bm=-0.02,'
        'unsharp=5:5:0.35:5:5:0.0'
    ),
    'teal_amber': (
        "curves=r='0/0.03 0.25/0.22 0.55/0.58 0.85/0.88 1/0.98'"
        ":g='0/0.04 0.25/0.24 0.55/0.58 0.85/0.89 1/0.99'"
        ":b='0/0.04 0.25/0.25 0.55/0.49 0.85/0.74 1/0.86',"
        'colorbalance=rs=-0.05:gs=0.02:bs=0.04:rm=0.04:gm=0.01:bm=-0.06:rh=0.04:gh=0.05:bh=-0.10,'
        "selectivecolor=blues='0.35 -0.15 -0.10 0':cyans='0.20 -0.10 0.05 0'"
        ":yellows='-0.05 0.08 0.20 0':greens='0.15 -0.05 -0.15 0.05',"
        'eq=contrast=1.08:saturation=1.05'
    ),
    'teal_amber_night': (
        'hqdn3d=1.6:1.3:2.8:2.2,'
        "curves=r='0/0.03 0.25/0.24 0.55/0.59 0.85/0.88 1/0.97'"
        ":g='0/0.04 0.25/0.26 0.55/0.59 0.85/0.89 1/0.98'"
        ":b='0/0.045 0.25/0.27 0.55/0.51 0.85/0.76 1/0.87',"
        'colorbalance=rs=-0.05:gs=0.02:bs=0.05:rm=0.03:gm=0.01:bm=-0.05:rh=0.04:gh=0.04:bh=-0.08,'
        "selectivecolor=blues='0.28 -0.12 -0.08 0':cyans='0.16 -0.08 0.04 0'"
        ":yellows='-0.04 0.06 0.16 0',"
        'eq=contrast=1.07:brightness=0.01:saturation=1.04:gamma=1.05'
    ),
    'faded_memory': (
        'eq=contrast=0.88:brightness=0.01:saturation=0.80:gamma=1.04,'
        'colorbalance=rs=0.04:gs=0.02:bs=-0.05:rm=0.05:gm=0.02:bm=-0.06:rh=0.03:gh=0.04:bh=-0.04,'
        "curves=r='0/0.12 0.5/0.52 1/0.86':g='0/0.11 0.5/0.51 1/0.85':b='0/0.08 0.5/0.46 1/0.78'"
    ),
    'camera_roll': (
        'eq=contrast=1.04:saturation=1.08:gamma=1.01,'
        "curves=master='0/0.0 0.20/0.19 0.50/0.51 0.85/0.86 1/1.0',"
        'unsharp=3:3:0.35:3:3:0.0'
    ),
    'camera_roll_night': (
        'hqdn3d=1.2:1.0:2.0:1.8,'
        'eq=contrast=1.04:saturation=1.08:gamma=1.04,'
        "curves=master='0/0.0 0.20/0.19 0.50/0.51 0.85/0.86 1/1.0',"
        'unsharp=3:3:0.35:3:3:0.0'
    ),
    # 15 classic/custom grades (kept for per-shot and custom-vibe overrides)
    'clean_natural': (
        'eq=contrast=1.03:saturation=1.05:gamma=1.01,'
        "curves=master='0/0.01 0.5/0.51 1/0.99'"
    ),
    'warm_film': (
        'eq=contrast=1.05:saturation=1.09:gamma=1.01,'
        "curves=master='0/0.018 0.18/0.17 0.50/0.52 0.84/0.84 1/0.98'"
        ":r='0/0.01 0.5/0.51 1/0.99':b='0/0.02 0.5/0.50 1/0.96',"
        'colorbalance=rs=-0.02:gs=0.00:bs=0.02:rh=0.03:gh=0.01:bh=-0.03'
    ),
    'warm_film_night': (
        'hqdn3d=1.8:1.4:3.0:2.5,'
        'eq=contrast=1.07:brightness=0.01:saturation=1.06:gamma=1.05,'
        "curves=master='0/0.022 0.20/0.20 0.50/0.53 0.85/0.855 1/0.97',"
        'colorbalance=rs=-0.02:gs=0.00:bs=0.03:rm=0.01:rh=0.03:gh=0.01:bh=-0.02'
    ),
    'warm_film_golden': (
        'eq=contrast=1.06:saturation=1.10:gamma=1.02,'
        "curves=master='0/0.02 0.20/0.195 0.50/0.52 0.84/0.845 1/0.98'"
        ":r='0/0.01 0.5/0.52 1/1.0':b='0/0.03 0.5/0.49 1/0.94',"
        'colorbalance=rs=-0.01:bs=0.03:rh=0.04:gh=0.015:bh=-0.04'
    ),
    'warm_film_water': (
        'eq=contrast=1.05:saturation=1.12:gamma=1.04,'
        "curves=master='0/0.018 0.20/0.21 0.50/0.525 0.85/0.845 1/0.98',"
        'colorbalance=rs=0.00:gs=0.00:bs=-0.01:rh=0.02:gh=0.01:bh=-0.02'
    ),
    'warm_film_falls': (
        'eq=contrast=1.06:saturation=1.10:gamma=1.00,'
        "curves=master='0/0.02 0.18/0.175 0.50/0.51 0.82/0.805 1/0.96',"
        'colorbalance=rs=-0.02:gs=0.01:bs=0.01:rh=0.02:gh=0.01:bh=-0.02'
    ),
    'hype_fast': (
        'eq=contrast=1.10:saturation=1.14:gamma=1.00,'
        "curves=master='0/0.01 0.20/0.17 0.50/0.52 0.82/0.86 1/0.99',"
        'colorbalance=rs=-0.02:bs=0.02:rh=0.02:bh=-0.02'
    ),
    'hype_fast_night': (
        'hqdn3d=1.6:1.2:2.8:2.2,'
        'eq=contrast=1.11:brightness=0.01:saturation=1.12:gamma=1.04,'
        "curves=master='0/0.015 0.20/0.18 0.50/0.53 0.84/0.87 1/0.98',"
        'colorbalance=rs=-0.03:bs=0.04:rh=0.03:bh=-0.02'
    ),
    'funny_vlog': (
        'eq=contrast=1.04:saturation=1.06:gamma=1.03,'
        "curves=master='0/0.015 0.22/0.22 0.50/0.52 0.85/0.85 1/0.98',"
        'colorbalance=rh=0.015:bh=-0.015'
    ),
    'funny_vlog_night': (
        'hqdn3d=1.8:1.4:3.0:2.5,'
        'eq=contrast=1.05:brightness=0.015:saturation=1.05:gamma=1.06,'
        "curves=master='0/0.02 0.22/0.23 0.50/0.54 0.85/0.86 1/0.98'"
    ),
    'dreamy_nostalgic': (
        'eq=contrast=0.99:saturation=1.04:gamma=1.03,'
        "curves=master='0/0.04 0.22/0.23 0.50/0.53 0.80/0.83 1/0.955'"
        ":r='0/0.02 0.5/0.52 1/0.99':b='0/0.04 0.5/0.49 1/0.93',"
        'colorbalance=rs=0.00:bs=0.02:rh=0.04:gh=0.02:bh=-0.04'
    ),
    'moody_city': (
        'hqdn3d=1.5:1.2:2.5:2.0,'
        'eq=contrast=1.09:saturation=1.03:gamma=1.00,'
        "curves=master='0/0.02 0.18/0.155 0.50/0.50 0.84/0.85 1/0.97'"
        ":r='0/0.00 0.5/0.49 1/1.0':b='0/0.04 0.5/0.52 1/0.96',"
        'colorbalance=rs=-0.04:gs=0.01:bs=0.05:rh=0.04:gh=0.01:bh=-0.03'
    ),
    'moody_city_day': (
        'eq=contrast=1.07:saturation=0.96:gamma=1.00,'
        "curves=master='0/0.02 0.20/0.175 0.50/0.505 0.85/0.85 1/0.975',"
        'colorbalance=rs=-0.03:gs=0.005:bs=0.035:rh=0.025:bh=-0.02'
    ),
    'photo_dump': (
        'eq=contrast=1.06:saturation=1.07:gamma=1.01,'
        "curves=master='0/0.028 0.20/0.19 0.50/0.52 0.85/0.855 1/0.975'"
        ":r='0/0.015 0.5/0.51 1/0.99':g='0/0.02 0.5/0.505 1/0.98':b='0/0.025 0.5/0.49 1/0.95'"
    ),
    'bw_film': (
        'hue=s=0,eq=contrast=1.14:gamma=1.00,'
        "curves=master='0/0.025 0.20/0.16 0.50/0.52 0.82/0.86 1/0.97'"
    ),
    # 7 signature-style grades (styles 06-10)
    'analog_tape': (
        'eq=contrast=0.96:brightness=0.01:saturation=1.12:gamma=1.03,'
        'colorbalance=rs=0.04:gs=0.01:bs=-0.04:rm=0.03:gm=0.01:bm=-0.03:rh=0.04:gh=0.02:bh=-0.05,'
        "curves=master='0/0.05 0.25/0.25 0.55/0.56 0.85/0.82 1/0.90'"
        ":r='0/0 0.5/0.52 1/0.98':b='0/0.02 0.5/0.48 1/0.91',"
        'chromashift=cbh=-3:crh=3:edge=smear,'
        'gblur=sigma=0.45'
    ),
    'silver_gelatin': (
        'scale=in_range=auto:out_range=pc:in_color_matrix=bt709:sws_dither=ed,format=rgb24,'
        'colorchannelmixer=rr=0.52:rg=0.36:rb=0.12:gr=0.52:gg=0.36:gb=0.12:br=0.52:bg=0.36:bb=0.12,'
        'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:sws_dither=ed,format=yuv420p,'
        'eq=contrast=1.20:brightness=-0.005:saturation=0.0,'
        "curves=master='0/0.015 0.25/0.20 0.55/0.58 0.85/0.91 1/0.99',"
        'hue=s=0,lutyuv=u=128:v=128'
    ),
    'silver_gelatin_night': (
        'hqdn3d=1.8:1.4:3.0:2.4,'
        'scale=in_range=auto:out_range=pc:in_color_matrix=bt709:sws_dither=ed,format=rgb24,'
        'colorchannelmixer=rr=0.52:rg=0.36:rb=0.12:gr=0.52:gg=0.36:gb=0.12:br=0.52:bg=0.36:bb=0.12,'
        'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:sws_dither=ed,format=yuv420p,'
        'eq=contrast=1.16:brightness=0.01:saturation=0.0:gamma=1.06,'
        "curves=master='0/0.02 0.25/0.23 0.55/0.60 0.85/0.91 1/0.99',"
        'hue=s=0,lutyuv=u=128:v=128'
    ),
    'editorial_warm': (
        'eq=contrast=1.06:brightness=0.01:saturation=0.94:gamma=1.02,'
        'colorbalance=rs=0.01:gs=0.01:bs=-0.01:rm=0.025:gm=0.015:bm=-0.025:rh=0.035:gh=0.025:bh=-0.045,'
        "curves=master='0/0.03 0.25/0.25 0.55/0.57 0.85/0.87 1/0.96'"
    ),
    'club_punch': (
        'eq=contrast=1.16:brightness=0.0:saturation=1.22:gamma=0.99,'
        'colorbalance=rs=-0.03:gs=0.00:bs=0.05:rm=0.00:gm=0.00:bm=0.01:rh=0.02:gh=0.01:bh=-0.01,'
        "curves=master='0/0.005 0.22/0.17 0.52/0.53 0.84/0.89 1/1.0',"
        'unsharp=5:5:0.5:5:5:0.0'
    ),
    'tungsten_800t': (
        'hqdn3d=1.4:1.1:2.4:2.0,'
        'eq=contrast=1.12:brightness=0.0:saturation=1.14:gamma=1.01,'
        'colorbalance=rs=-0.08:gs=0.04:bs=0.02:rm=-0.03:gm=0.03:bm=0.01:rh=0.08:gh=-0.02:bh=0.02,'
        "curves=master='0/0.02 0.22/0.18 0.52/0.51 0.84/0.88 1/0.99'"
    ),
    'tungsten_800t_day': (
        'eq=contrast=1.12:brightness=-0.05:saturation=1.10:gamma=0.92,'
        'colorbalance=rs=-0.08:gs=0.04:bs=0.02:rm=-0.03:gm=0.03:bm=0.01:rh=0.08:gh=-0.02:bh=0.02,'
        "curves=master='0/0.02 0.22/0.18 0.52/0.50 0.84/0.86 1/0.98'"
    ),
    # 11 signature-style & reusable grades (styles 11-19)
    'letterpress_warm': (
        'eq=contrast=1.08:brightness=0.0:saturation=1.08:gamma=1.02,'
        'colorbalance=rs=-0.02:gs=0.01:bs=-0.01:rm=0.03:gm=0.015:bm=-0.035:rh=0.06:gh=0.025:bh=-0.065,'
        "curves=r='0/0.02 0.25/0.24 0.72/0.78 1/0.98':g='0/0.022 0.25/0.245 0.72/0.76 1/0.96'"
        ":b='0/0.02 0.25/0.23 0.72/0.69 1/0.88'"
    ),
    'letterpress_warm_night': (
        'hqdn3d=1.6:1.3:2.8:2.2,'
        'eq=contrast=1.06:brightness=0.01:saturation=1.04:gamma=1.05,'
        'colorbalance=rs=-0.02:gs=0.01:bs=-0.01:rm=0.025:gm=0.012:bm=-0.028:rh=0.05:gh=0.02:bh=-0.05,'
        "curves=r='0/0.025 0.25/0.25 0.72/0.78 1/0.97':g='0/0.026 0.25/0.25 0.72/0.76 1/0.95'"
        ":b='0/0.024 0.25/0.235 0.72/0.70 1/0.88'"
    ),
    'slate_amber': (
        'eq=contrast=1.09:brightness=0.0:saturation=1.03:gamma=1.00,'
        'colorbalance=rs=-0.05:gs=-0.01:bs=0.04:rm=0.025:gm=0.01:bm=-0.025:rh=0.045:gh=0.02:bh=-0.045,'
        "curves=master='0/0.015 0.24/0.21 0.55/0.56 0.85/0.88 1/0.98',"
        'unsharp=3:3:0.30:3:3:0.0'
    ),
    'slate_amber_night': (
        'hqdn3d=1.6:1.3:2.8:2.2,'
        'eq=contrast=1.08:brightness=0.01:saturation=1.01:gamma=1.05,'
        'colorbalance=rs=-0.045:gs=-0.01:bs=0.045:rm=0.02:gm=0.01:bm=-0.02:rh=0.04:gh=0.02:bh=-0.035,'
        "curves=master='0/0.02 0.24/0.23 0.55/0.57 0.85/0.88 1/0.97'"
    ),
    'coastal_slate': (
        'eq=contrast=1.10:brightness=0.0:saturation=0.96:gamma=1.01,'
        'colorbalance=rs=-0.06:gs=-0.01:bs=0.055:rm=0.02:gm=0.005:bm=-0.015:rh=0.045:gh=0.025:bh=-0.04,'
        "curves=master='0/0.035 0.22/0.20 0.54/0.55 0.84/0.86 1/0.93',"
        'unsharp=3:3:0.35:3:3:0.0'
    ),
    'coastal_slate_night': (
        'hqdn3d=1.6:1.3:2.8:2.2,'
        'eq=contrast=1.08:brightness=0.01:saturation=0.95:gamma=1.05,'
        'colorbalance=rs=-0.055:gs=-0.01:bs=0.055:rm=0.018:gm=0.005:bm=-0.015:rh=0.04:gh=0.02:bh=-0.035,'
        "curves=master='0/0.038 0.22/0.22 0.54/0.56 0.84/0.86 1/0.93'"
    ),
    'sunwashed_print': (
        'eq=contrast=0.98:brightness=0.015:saturation=0.92:gamma=1.03,'
        'colorbalance=rs=0.02:gs=0.01:bs=-0.015:rm=0.02:gm=0.01:bm=-0.02:rh=0.03:gh=0.02:bh=-0.035,'
        "curves=r='0/0.06 0.50/0.53 1/0.95':g='0/0.055 0.50/0.525 1/0.94':b='0/0.045 0.50/0.50 1/0.90'"
    ),
    'horizon_coastal': (
        'eq=contrast=1.10:brightness=0.0:saturation=0.84:gamma=1.01,'
        'colorbalance=rs=-0.065:gs=0.015:bs=0.045:rm=0.01:gm=0.005:bm=-0.015:rh=0.075:gh=0.03:bh=-0.065,'
        "curves=master='0/0.025 0.22/0.195 0.55/0.56 0.85/0.88 1/0.97'"
    ),
    'obsidian_punch': (
        'eq=contrast=1.18:brightness=-0.01:saturation=1.20:gamma=0.99,'
        'colorbalance=rs=-0.055:gs=-0.01:bs=0.085:rm=0.01:gm=0.0:bm=-0.01:rh=0.065:gh=0.025:bh=-0.055,'
        "curves=master='0/0.01 0.20/0.16 0.52/0.53 0.84/0.90 1/0.995',"
        'unsharp=5:5:0.45:5:5:0.0'
    ),
    'golden_memoir': (
        'eq=contrast=1.01:brightness=0.01:saturation=0.98:gamma=1.03,'
        'colorbalance=rs=0.04:gs=0.015:bs=-0.04:rm=0.035:gm=0.02:bm=-0.045:rh=0.05:gh=0.03:bh=-0.055,'
        "curves=r='0/0.045 0.28/0.29 0.72/0.76 1/0.97':g='0/0.038 0.28/0.28 0.72/0.74 1/0.95'"
        ":b='0/0.028 0.28/0.25 0.72/0.68 1/0.87'"
    ),
    'selenium_bw': (
        'colorchannelmixer=rr=0.40:rg=0.45:rb=0.15:gr=0.40:gg=0.45:gb=0.15:br=0.40:bg=0.45:bb=0.15,'
        'eq=contrast=1.14:brightness=0.0:gamma=1.02,'
        "curves=r='0/0.025 0.25/0.22 0.55/0.57 0.85/0.89 1/0.97'"
        ":g='0/0.022 0.25/0.21 0.55/0.555 0.85/0.88 1/0.96'"
        ":b='0/0.026 0.25/0.215 0.55/0.54 0.85/0.855 1/0.935'"
    ),
    # 5 signature-style & accent grades (style 20 + hooks)
    'comic_pop': (
        'eq=contrast=1.10:brightness=0.00:saturation=1.14:gamma=1.00,'
        'colorbalance=rs=-0.015:gs=0.0:bs=0.015:rm=0.015:gm=0.008:bm=-0.015:rh=0.02:gh=0.012:bh=-0.02,'
        "curves=master='0/0.01 0.18/0.16 0.50/0.51 0.80/0.84 1/0.95',"
        'unsharp=5:5:0.30:5:5:0.0'
    ),
    'walnut_8mm': (
        'eq=contrast=0.96:brightness=0.01:saturation=0.90:gamma=1.04,'
        'colorbalance=rs=0.05:gs=0.02:bs=-0.06:rm=0.055:gm=0.02:bm=-0.065:rh=0.05:gh=0.03:bh=-0.06,'
        "curves=r='0/0.09 0.30/0.31 0.72/0.76 1/0.91':g='0/0.075 0.30/0.29 0.72/0.74 1/0.89'"
        ":b='0/0.05 0.30/0.24 0.72/0.66 1/0.81'"
    ),
    'noir_selective_amber': (
        'eq=saturation=1.12:contrast=1.04,'
        'scale=in_range=auto:out_range=pc:in_color_matrix=bt709:sws_dither=ed,format=rgb24,'
        'colorhold=color=0xE86A24:similarity=0.20:blend=0.12,'
        'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:sws_dither=ed,format=yuv420p,'
        'eq=contrast=1.08:brightness=0.01:saturation=1.04,'
        "curves=master='0/0.03 0.24/0.22 0.55/0.57 0.85/0.89 1/0.97'"
    ),
    'noir_selective_teal': (
        'eq=saturation=1.12:contrast=1.04,'
        'scale=in_range=auto:out_range=pc:in_color_matrix=bt709:sws_dither=ed,format=rgb24,'
        'colorhold=color=0x16B8C4:similarity=0.20:blend=0.12,'
        'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:sws_dither=ed,format=yuv420p,'
        'eq=contrast=1.08:brightness=0.01:saturation=1.04,'
        "curves=master='0/0.03 0.24/0.22 0.55/0.57 0.85/0.89 1/0.97'"
    ),
    'letterpress_amber_mono': (
        'colorchannelmixer=rr=0.42:rg=0.46:rb=0.12:gr=0.42:gg=0.46:gb=0.12:br=0.42:bg=0.46:bb=0.12,'
        'eq=contrast=1.10:brightness=0.0:gamma=1.02,'
        "curves=r='0/0.03 0.30/0.33 0.72/0.78 1/0.96'"
        ":g='0/0.022 0.30/0.27 0.72/0.69 1/0.89'"
        ":b='0/0.014 0.30/0.19 0.72/0.55 1/0.75'"
    ),
}


STYLE_ORDER: tuple[str, ...] = (
    'sunlit_postcard',
    'burst_vlog',
    'indie_cinema',
    'faded_memory',
    'core_memories',
    'camcorder_98',
    'bw_noir',
    'magazine_editorial',
    'hype_kinetic',
    'midnight_dream',
    'letterpress_reel',
    'aperture_split',
    'cinema_grid',
    'print_toss',
    'horizon_invert',
    'rewind_capsule',
    'closing_credits',
    'epilogue_roll',
    'stencil_slice',
    'comic_freeze',
)


STYLE_FAMILIES: dict[str, dict[str, Any]] = {
    'warm_nostalgic': {
        'label': 'Warm & Nostalgic',
        'tagline': 'Sunlit film grain, keepsake frames, and reflective story arcs',
        'keywords': (
            'warm', 'nostalgic', 'nostalgia', 'vintage', 'film', 'golden',
            'sentimental', 'dreamy', 'postcard', 'keepsake', 'memories',
            'memoir', 'epilogue', 'cozy', 'sunset', 'autumn', 'summer',
        ),
        'styles': ('sunlit_postcard', 'faded_memory', 'letterpress_reel', 'epilogue_roll'),
    },
    'fast_hype': {
        'label': 'Fast & Hype',
        'tagline': 'Punchy beat drops, rapid flashes, rewind hooks, and kinetic cuts',
        'keywords': (
            'fast', 'hype', 'energy', 'energetic', 'punchy', 'club', 'party',
            'nightlife', 'action', 'adventure', 'rewind', 'blitz', 'vlog',
            'upbeat', 'bold', 'graphics', 'stencil', 'kinetic', 'quick',
            'montage',
        ),
        'styles': ('burst_vlog', 'hype_kinetic', 'rewind_capsule', 'stencil_slice'),
    },
    'editorial_design': {
        'label': 'Editorial & Design',
        'tagline': 'Magazine grids, split windows, viewfinder HUDs, and rolling credits',
        'keywords': (
            'editorial', 'design', 'magazine', 'zine', 'clean', 'modern',
            'minimal', 'minimalist', 'architectural', 'grid', 'split', 'bento',
            'viewfinder', 'credits', 'rolling credits', 'movie credits',
            'fashion', 'aesthetic', 'curated', 'typography', 'sleek', 'city',
        ),
        'styles': ('magazine_editorial', 'aperture_split', 'cinema_grid', 'closing_credits'),
    },
    'moody_cinematic': {
        'label': 'Moody & Cinematic',
        'tagline': 'Widescreen cinema, neon nights, monochrome noir, and epic builds',
        'keywords': (
            'moody', 'cinematic', 'cinema', 'movie', 'epic', 'dramatic',
            'dark', 'night', 'neon', 'noir', 'black and white', 'bw',
            'monochrome', 'indie', 'road trip', 'coastal', 'widescreen',
            'large-format', 'anthem', 'slow', 'atmospheric', 'horizon',
        ),
        'styles': ('indie_cinema', 'bw_noir', 'midnight_dream', 'horizon_invert'),
    },
    'candid_retro': {
        'label': 'Candid & Scrapbook',
        'tagline': 'Camera-roll dumps, taped print stacks, comic freezes, and home-video warmth',
        'keywords': (
            'candid', 'retro', 'scrapbook', 'photo dump', 'dump', 'collage',
            'instant print', 'prints', 'friends', 'raw', 'casual', 'home video',
            'analog tape', 'camcorder', '90s', 'camera roll', 'authentic',
            'unfiltered', 'core memories', 'family', 'fun',
            'comic', 'comic book', 'superhero', 'pop art', 'halftone', 'freeze frame',
        ),
        'styles': ('core_memories', 'camcorder_98', 'print_toss', 'comic_freeze'),
    },
}


STYLE_LABELS: dict[str, tuple[str, str, str]] = {
    'sunlit_postcard': (
        'Sunlit Postcard',
        'sunlit_postcard  ·  20-35s  ·  116-122 BPM',
        'Jost Bold · word pop · 2x2 peel · film gate',
    ),
    'burst_vlog': (
        'Font-Roulette Burst Vlog',
        'burst_vlog  ·  15-25s  ·  98-112 BPM',
        'Sticker-pop pills · paper-rip · push-up · blitz',
    ),
    'indie_cinema': (
        'Indie Road-Trip Cinema',
        'indie_cinema  ·  20-35s  ·  80-88 BPM',
        '35mm sprocket · teal-amber · gate-slip · foley',
    ),
    'faded_memory': (
        '4:3 Nostalgic Memory',
        'faded_memory  ·  11-25s  ·  138-146 BPM',
        'Walnut 4:3 · 8mm · double-exp · bar caption',
    ),
    'core_memories': (
        'Core Memories Match-Cut',
        'core_memories  ·  18-30s  ·  152-166 BPM',
        'Clean camera roll · match-cut · micro-caption',
    ),
    'camcorder_98': (
        "'90s Tape Camcorder",
        'camcorder_98  ·  22-30s  ·  86-96 BPM',
        'Retro tape chroma · scanlines · timecode · date stamp',
    ),
    'bw_noir': (
        'Monochrome 35mm Noir',
        'bw_noir  ·  22-30s  ·  68-78 BPM',
        'Red-filter B&W · crimson rule · slow dissolves',
    ),
    'magazine_editorial': (
        'Print Magazine Editorial',
        'magazine_editorial  ·  20-28s  ·  102-114 BPM',
        'Cream matte · masthead · 3-up triptych · FIG.',
    ),
    'hype_kinetic': (
        'Kinetic Club Hype',
        'hype_kinetic  ·  14-20s  ·  126-134 BPM',
        'Kinetic echo · beat-bounce · RGB/zoom · loop',
    ),
    'midnight_dream': (
        'Midnight Neon Cinema',
        'midnight_dream  ·  20-28s  ·  92-100 BPM',
        'Neon 16:9 · tungsten · anamorphic flare · step-print',
    ),
    'letterpress_reel': (
        'Letterpress Spell-Out',
        'letterpress_reel  ·  18-32s  ·  108-124 BPM',
        'Ghost spell-out · rounded gate · day-to-night',
    ),
    'aperture_split': (
        'Aperture Split-Window',
        'aperture_split  ·  16-28s  ·  96-112 BPM',
        'Staggered bento · charcoal pause · whip cut',
    ),
    'cinema_grid': (
        'Viewfinder Tile-Grid',
        'cinema_grid  ·  16-30s  ·  118-132 BPM',
        'Hourglass pace · 2x4 tile wipe · amber HUD',
    ),
    'print_toss': (
        'Scrapbook Print-Toss',
        'print_toss  ·  14-26s  ·  116-136 BPM',
        'Layered prints · dive zoom · espresso matte',
    ),
    'horizon_invert': (
        'Horizon Invert Anthem',
        'horizon_invert  ·  20-34s  ·  104-120 BPM',
        '2.39-to-full pop · exclusion type · half-time',
    ),
    'rewind_capsule': (
        'Memory Rewind Capsule',
        'rewind_capsule  ·  18-32s  ·  122-140 BPM',
        'Reverse burst · 3-tier bridge · ritardando',
    ),
    'closing_credits': (
        'After the Credits',
        'closing_credits  ·  20-36s  ·  94-114 BPM',
        'Film-slate open · left-rail crawl · FIN.',
    ),
    'epilogue_roll': (
        'Epilogue Roll',
        'epilogue_roll  ·  20-34s  ·  76-94 BPM',
        '3:2 rounded inset · bottom roll · selenium B&W',
    ),
    'stencil_slice': (
        'Stencil Slice Hype',
        'stencil_slice  ·  14-24s  ·  124-142 BPM',
        'Knockout text · 8fps slices · luma erode',
    ),
    'comic_freeze': (
        'Comic Book Freeze-Frame',
        'comic_freeze  ·  16-28s  ·  114-130 BPM',
        'Ink freeze · halftone · starburst · comic spread',
    ),
}


VIBES: dict[str, dict[str, Any]] = {
    'sunlit_postcard': {
        'grade': 'sunlit_postcard',
        'title_layout': 'postcard_stack',
        'title_font': 'fc:Jost-Bold',
        'eyebrow_font': 'fc:Jost-Bold',
        'subtitle_font': 'fc:Jost-Regular',
        'meta_font': 'fc:Jost-Regular',
        'meta_italic_font': 'fc:Jost-Italic',
        'title_size': 168,
        'title_upper': True,
        'title_kerning': -2,
        'title_y': 740,
        'ink': '#FEE172',
        'eyebrow_ink': '#FDFEFE',
        'scrim': 0.0,
        'title_shadow': 0.34,
        'title_anim': 'none',
        'chapter_layout': 'serif_place',
        'chapter_font': 'Prata-Regular.ttf',
        'chapter_ink': '#FEE170',
        'sub_family': 'Jost',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 46,
        'sub_color': '#FEE172',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': '',
        'halation': 0.0,
        'flash': 'burn_amber',
        'frame': 'none',
        'default_fit': 'cover',
        'target_lufs': -14.5,
    },
    'burst_vlog': {
        'grade': 'vivid_natural',
        'title_layout': 'sticker_pop',
        'title_font': 'ArchivoBlack-Regular.ttf',
        'eyebrow_font': 'LibreCaslonText-Bold.ttf',
        'subtitle_font': 'DMMono-Medium.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 132,
        'title_upper': True,
        'title_kerning': 0,
        'title_y': 920,
        'ink': '#FFFFFF',
        'eyebrow_ink': '#FAFEFF',
        'accent_ink': '#FF2E88',
        'scrim': 0.0,
        'title_shadow': 0.18,
        'title_anim': 'none',
        'cycle_fonts': [
            'ArchivoBlack-Regular.ttf',
            'PlayfairDisplay-BoldItalic.ttf',
            'SpecialElite-Regular.ttf',
            'NothingYouCouldDo.ttf',
            'PinyonScript-Regular.ttf',
            'CaveatBrush-Regular.ttf',
        ],
        'cycle_step': 0.25,
        'cycle_step_end': 0.12,
        'chapter_layout': 'minimal',
        'sub_family': 'Poppins',
        'sub_bold': 1,
        'sub_italic': 0,
        'sub_size': 46,
        'sub_color': '#FFFFFF',
        'sub_align': 'bottom',
        'grain': 0,
        'vignette': '',
        'halation': 0.0,
        'flash': 'white',
        'frame': 'none',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
    'indie_cinema': {
        'grade': 'teal_amber',
        'title_layout': 'cinema_sprocket',
        'title_font': 'InstrumentSerif-Italic.ttf',
        'eyebrow_font': 'DMMono-Medium.ttf',
        'subtitle_font': 'DMMono-Medium.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 148,
        'title_upper': False,
        'title_kerning': 2,
        'title_y': 800,
        'ink': '#F4EFE6',
        'eyebrow_ink': '#E87A3E',
        'accent_ink': '#E87A3E',
        'scrim': 0.0,
        'title_shadow': 0.20,
        'title_anim': 'slam',
        'chapter_layout': 'minimal',
        'sub_family': 'Lato',
        'sub_bold': 0,
        'sub_italic': 1,
        'sub_size': 46,
        'sub_color': '#FCF8F0',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': '',
        'halation': 0.16,
        'flash': 'cream',
        'frame': 'filmstrip_35mm',
        'default_fit': 'cover',
        'target_lufs': -14.5,
    },
    'faded_memory': {
        'grade': 'walnut_8mm',
        'title_layout': 'bar_caption',
        'title_font': 'BeVietnamPro-SemiBold.ttf',
        'eyebrow_font': 'BeVietnamPro-Medium.ttf',
        'subtitle_font': 'BeVietnamPro-Medium.ttf',
        'meta_font': 'BeVietnamPro-Medium.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 40,
        'title_upper': False,
        'title_kerning': 0,
        'title_y': 455,
        'ink': '#FFFFFF',
        'eyebrow_ink': '#FFFFFF',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'sub_family': 'Be Vietnam Pro',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 42,
        'sub_color': '#FFFFFF',
        'sub_align': 'bottom',
        'grain': 2,
        'vignette': '',
        'halation': 0.15,
        'flash': 'burn_amber',
        'frame': 'letterbox_4x3',
        'matte_color': '#120D09',
        'fade_out_color': '#120D09',
        'default_fit': 'frame_4x3',
        'target_lufs': -15.0,
    },
    'core_memories': {
        'grade': 'camera_roll',
        'title_layout': 'micro_center',
        'title_font': 'Lato-Bold.ttf',
        'eyebrow_font': 'Lato-Bold.ttf',
        'subtitle_font': 'Lato-Bold.ttf',
        'meta_font': 'Lato-Bold.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 38,
        'title_upper': False,
        'title_kerning': 0,
        'title_y': 960,
        'ink': '#FFFFFF',
        'eyebrow_ink': '#FFFFFF',
        'scrim': 0.0,
        'title_shadow': 0.55,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'sub_family': 'Lato',
        'sub_bold': 1,
        'sub_italic': 0,
        'sub_size': 38,
        'sub_color': '#FFFFFF',
        'sub_outline': 0.6,
        'sub_shadow': 1.5,
        'sub_back_color': '#000000',
        'sub_back_alpha': 0.53,
        'sub_blur': 1.5,
        'sub_align': 'center',
        'sub_fade_ms': 0,
        'grain': 0,
        'vignette': '',
        'halation': 0.0,
        'flash': 'none',
        'frame': 'none',
        'default_fit': 'cover',
        'target_lufs': -14.5,
    },
    'camcorder_98': {
        'grade': 'analog_tape',
        'title_layout': 'tape_osd',
        'title_font': 'VT323-Regular.ttf',
        'eyebrow_font': 'ShareTechMono-Regular.ttf',
        'subtitle_font': 'ShareTechMono-Regular.ttf',
        'meta_font': 'ShareTechMono-Regular.ttf',
        'meta_italic_font': 'ShareTechMono-Regular.ttf',
        'title_size': 132,
        'title_upper': True,
        'title_kerning': 2,
        'title_y': 740,
        'ink': '#F6F5EE',
        'eyebrow_ink': '#FF8C1A',
        'scrim': 0.0,
        'title_shadow': 0.85,
        'title_anim': 'none',
        'chapter_layout': 'date_stamp',
        'chapter_font': 'ShareTechMono-Regular.ttf',
        'chapter_ink': '#FF8C1A',
        'sub_family': 'Share Tech Mono',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 40,
        'sub_color': '#F6F5EE',
        'sub_align': 'bottom',
        'grain': 4,
        'vignette': '',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.11,
        'flash': 'tape_static',
        'frame': 'camcorder_hud',
        'timecode': True,
        'default_fit': 'cover',
        'target_lufs': -15.0,
    },
    'bw_noir': {
        'grade': 'silver_gelatin',
        'title_layout': 'noir_editorial',
        'title_font': 'CormorantSC-SemiBold.ttf',
        'eyebrow_font': 'CourierPrime-Regular.ttf',
        'subtitle_font': 'InstrumentSerif-Italic.ttf',
        'meta_font': 'CourierPrime-Regular.ttf',
        'meta_italic_font': 'CourierPrime-Italic.ttf',
        'title_size': 112,
        'title_upper': True,
        'title_kerning': 10,
        'title_y': 760,
        'ink': '#FFFFFF',
        'eyebrow_ink': '#EAEAE6',
        'accent_ink': '#D62828',
        'scrim': 0.22,
        'title_shadow': 0.35,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'sub_family': 'Instrument Serif',
        'sub_bold': 0,
        'sub_italic': 1,
        'sub_size': 50,
        'sub_color': '#F4F4F0',
        'sub_align': 'bottom',
        'grain': 3,
        'vignette': 'PI/6.5',
        'halation': 0.10,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'black',
        'frame': 'none',
        'default_fit': 'cover',
        'target_lufs': -15.5,
    },
    'magazine_editorial': {
        'grade': 'editorial_warm',
        'title_layout': 'magazine_masthead',
        'title_font': 'DMSerifDisplay-Regular.ttf',
        'eyebrow_font': 'DMMono-Medium.ttf',
        'subtitle_font': 'DMMono-Medium.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'CourierPrime-Italic.ttf',
        'title_size': 128,
        'title_upper': True,
        'title_kerning': 1,
        'title_y': 382,
        'ink': '#141312',
        'eyebrow_ink': '#141312',
        'accent_ink': '#B84A27',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'zine_caption',
        'chapter_ink': '#2A2622',
        'sub_family': 'Courier Prime',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 38,
        'sub_color': '#F6F4EF',
        'sub_align': 'bottom',
        'sub_margin_v': 590,
        'grain': 1,
        'vignette': '',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'warm',
        'frame': 'zine_cream',
        'default_fit': 'frame_zine',
        'target_lufs': -15.0,
    },
    'hype_kinetic': {
        'grade': 'club_punch',
        'title_layout': 'kinetic_echo',
        'title_font': 'Anton-Regular.ttf',
        'eyebrow_font': 'BarlowCondensed-ExtraBold.ttf',
        'subtitle_font': 'BarlowCondensed-ExtraBold.ttf',
        'meta_font': 'BarlowCondensed-ExtraBold.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 168,
        'title_upper': True,
        'title_kerning': 1,
        'title_y': 860,
        'ink': '#FFFFFF',
        'eyebrow_ink': '#0B0B0D',
        'accent_ink': '#C8FF00',
        'scrim': 0.0,
        'title_shadow': 0.65,
        'title_anim': 'slam',
        'chapter_layout': 'kinetic_stamp',
        'chapter_font': 'Anton-Regular.ttf',
        'chapter_ink': '#FFFFFF',
        'sub_family': 'Barlow Condensed',
        'sub_bold': 1,
        'sub_italic': 0,
        'sub_size': 50,
        'sub_color': '#FFFFFF',
        'sub_align': 'bottom',
        'grain': 0,
        'vignette': 'PI/8',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'white',
        'frame': 'none',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
    'midnight_dream': {
        'grade': 'tungsten_800t',
        'title_layout': 'neon_glow',
        'title_font': 'InstrumentSerif-Italic.ttf',
        'eyebrow_font': 'CourierPrime-Regular.ttf',
        'subtitle_font': 'CourierPrime-Regular.ttf',
        'meta_font': 'CourierPrime-Regular.ttf',
        'meta_italic_font': 'CourierPrime-Italic.ttf',
        'title_size': 108,
        'title_upper': False,
        'title_kerning': 1,
        'title_y': 538,
        'ink': '#FFF2F5',
        'eyebrow_ink': '#A8E6CF',
        'accent_ink': '#FF4D79',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_ink': '#A8E6CF',
        'chapter_scrim': 0.0,
        'sub_family': 'Instrument Serif',
        'sub_bold': 0,
        'sub_italic': 1,
        'sub_size': 46,
        'sub_color': '#FFF2F5',
        'sub_align': 'bottom',
        'grain': 3,
        'vignette': 'PI/5.5',
        'halation': 0.28,
        'halation_tint': 'red',
        'scanlines': 0.0,
        'flash': 'light_leak',
        'frame': 'neon_scope_169',
        'matte_color': '#070914',
        'fade_out_color': '#070914',
        'default_fit': 'frame_16x9',
        'target_lufs': -15.0,
    },
    'letterpress_reel': {
        'grade': 'letterpress_warm',
        'title_layout': 'spellout_title',
        'title_font': 'DMSerifDisplay-Regular.ttf',
        'eyebrow_font': 'DMMono-Medium.ttf',
        'subtitle_font': 'DMMono-Medium.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'InstrumentSerif-Italic.ttf',
        'title_size': 124,
        'title_upper': True,
        'title_kerning': 4,
        'title_y': 780,
        'ink': '#F6EFE2',
        'eyebrow_ink': '#F6EFE2',
        'accent_ink': '#E06D3B',
        'scrim': 0.24,
        'title_shadow': 0.48,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'DMMono-Medium.ttf',
        'chapter_ink': '#F6EFE2',
        'sub_family': 'Instrument Serif',
        'sub_bold': 0,
        'sub_italic': 1,
        'sub_size': 48,
        'sub_color': '#F6EFE2',
        'sub_align': 'bottom',
        'grain': 2,
        'vignette': 'PI/8',
        'halation': 0.14,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'amber_cream',
        'frame': 'letterpress_gate',
        'matte_color': '#11100E',
        'default_fit': 'cover',
        'target_lufs': -14.5,
    },
    'aperture_split': {
        'grade': 'slate_amber',
        'title_layout': 'aperture_opener',
        'title_font': 'BarlowCondensed-ExtraBold.ttf',
        'eyebrow_font': 'SpaceMono-Regular.ttf',
        'subtitle_font': 'SpaceMono-Regular.ttf',
        'meta_font': 'SpaceMono-Regular.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 158,
        'title_upper': True,
        'title_kerning': 2,
        'title_y': 720,
        'ink': '#F2EFE9',
        'eyebrow_ink': '#E85D3F',
        'accent_ink': '#E85D3F',
        'scrim': 0.22,
        'title_shadow': 0.58,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'SpaceMono-Regular.ttf',
        'chapter_ink': '#F2EFE9',
        'sub_family': 'Space Mono',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 38,
        'sub_color': '#F2EFE9',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': '',
        'halation': 0.06,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'amber_cream',
        'frame': 'none',
        'matte_color': '#111315',
        'default_fit': 'cover',
        'target_lufs': -14.5,
    },
    'cinema_grid': {
        'grade': 'coastal_slate',
        'title_layout': 'editorial',
        'title_font': 'BarlowCondensed-Bold.ttf',
        'eyebrow_font': 'ShareTechMono-Regular.ttf',
        'subtitle_font': 'ShareTechMono-Regular.ttf',
        'meta_font': 'ShareTechMono-Regular.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 138,
        'title_upper': True,
        'title_kerning': 4,
        'title_y': 760,
        'ink': '#E6DFD3',
        'eyebrow_ink': '#F2A93B',
        'accent_ink': '#F2A93B',
        'scrim': 0.22,
        'title_shadow': 0.45,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'ShareTechMono-Regular.ttf',
        'chapter_ink': '#E6DFD3',
        'sub_family': 'Share Tech Mono',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 38,
        'sub_color': '#E6DFD3',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': 'PI/7.5',
        'halation': 0.08,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'amber_cream',
        'frame': 'viewfinder_split',
        'matte_color': '#0E141B',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
    'print_toss': {
        'grade': 'sunwashed_print',
        'title_layout': 'print_stamp',
        'title_font': 'InstrumentSerif-Italic.ttf',
        'eyebrow_font': 'CourierPrime-Regular.ttf',
        'subtitle_font': 'CourierPrime-Regular.ttf',
        'meta_font': 'CourierPrime-Regular.ttf',
        'meta_italic_font': 'CourierPrime-Italic.ttf',
        'title_size': 78,
        'title_upper': False,
        'title_kerning': 0,
        'title_y': 330,
        'ink': '#F7F3EC',
        'eyebrow_ink': '#D4C7B4',
        'accent_ink': '#D99B66',
        'scrim': 0.0,
        'title_shadow': 0.55,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'CourierPrime-Regular.ttf',
        'chapter_ink': '#F7F3EC',
        'sub_family': 'Courier Prime',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 38,
        'sub_color': '#F7F3EC',
        'sub_align': 'bottom',
        'grain': 2,
        'vignette': '',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'espresso',
        'frame': 'none',
        'matte_color': '#171412',
        'default_fit': 'cover',
        'target_lufs': -14.5,
    },
    'horizon_invert': {
        'grade': 'horizon_coastal',
        'title_layout': 'invert_word',
        'title_font': 'ArchivoBlack-Regular.ttf',
        'eyebrow_font': 'SpaceMono-Regular.ttf',
        'subtitle_font': 'SpaceMono-Regular.ttf',
        'meta_font': 'SpaceMono-Regular.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 152,
        'title_upper': True,
        'title_kerning': -1,
        'title_y': 960,
        'ink': '#F2E6D0',
        'eyebrow_ink': '#D8CFC0',
        'accent_ink': '#E65A3E',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'SpaceMono-Regular.ttf',
        'chapter_ink': '#F2E6D0',
        'sub_family': 'Space Mono',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 38,
        'sub_color': '#F2E6D0',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': 'PI/8',
        'halation': 0.10,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'amber_cream',
        'frame': 'aperture_scope',
        'default_aperture': '2.39',
        'matte_color': '#0F1110',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
    'rewind_capsule': {
        'grade': 'vivid_natural',
        'title_layout': 'rewind_stack',
        'title_font': 'DMSerifDisplay-Regular.ttf',
        'eyebrow_font': 'DMMono-Medium.ttf',
        'subtitle_font': 'NothingYouCouldDo.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'NothingYouCouldDo.ttf',
        'title_size': 132,
        'title_upper': False,
        'title_kerning': 0,
        'title_y': 800,
        'ink': '#F5EFE4',
        'eyebrow_ink': '#D7D0C5',
        'accent_ink': '#E8A598',
        'scrim': 0.0,
        'title_shadow': 0.48,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'DMMono-Medium.ttf',
        'chapter_ink': '#F5EFE4',
        'sub_family': 'Lato',
        'sub_bold': 0,
        'sub_italic': 0,
        'sub_size': 42,
        'sub_color': '#F5EFE4',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': '',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'ink_plum',
        'frame': 'none',
        'matte_color': '#111014',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
    'closing_credits': {
        'grade': 'warm_film',
        'title_layout': 'film_slate',
        'title_font': 'DMSerifDisplay-Regular.ttf',
        'eyebrow_font': 'DMMono-Medium.ttf',
        'subtitle_font': 'DMMono-Regular.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'InstrumentSerif-Italic.ttf',
        'title_size': 92,
        'title_upper': False,
        'title_kerning': 0,
        'title_y': 820,
        'ink': '#F3EDE2',
        'eyebrow_ink': '#E87A48',
        'accent_ink': '#E87A48',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'DMMono-Medium.ttf',
        'chapter_ink': '#F3EDE2',
        'sub_family': 'Instrument Serif',
        'sub_bold': 0,
        'sub_italic': 1,
        'sub_size': 46,
        'sub_color': '#F3EDE2',
        'sub_align': 'bottom',
        'grain': 2,
        'vignette': 'PI/7.5',
        'halation': 0.08,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'charcoal',
        'frame': 'none',
        'matte_color': '#0B0D12',
        'default_fit': 'cover',
        'target_lufs': -15.0,
    },
    'epilogue_roll': {
        'grade': 'golden_memoir',
        'title_layout': 'epilogue_header',
        'title_font': 'CormorantSC-Bold.ttf',
        'eyebrow_font': 'DMMono-Medium.ttf',
        'subtitle_font': 'DMMono-Regular.ttf',
        'meta_font': 'DMMono-Medium.ttf',
        'meta_italic_font': 'InstrumentSerif-Italic.ttf',
        'title_size': 76,
        'title_upper': True,
        'title_kerning': 6,
        'title_y': 334,
        'ink': '#F1EAE0',
        'eyebrow_ink': '#D4A373',
        'accent_ink': '#D4A373',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'DMMono-Medium.ttf',
        'chapter_ink': '#F1EAE0',
        'sub_family': 'Instrument Serif',
        'sub_bold': 0,
        'sub_italic': 1,
        'sub_size': 42,
        'sub_color': '#F1EAE0',
        'sub_align': 'bottom',
        'sub_margin_v': 500,
        'grain': 2,
        'vignette': '',
        'halation': 0.10,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'burn_amber',
        'frame': 'epilogue_matte',
        'matte_color': '#111315',
        'fade_out_color': '#111315',
        'default_fit': 'frame_epilogue',
        'target_lufs': -15.0,
    },
    'stencil_slice': {
        'grade': 'obsidian_punch',
        'title_layout': 'stencil_callout',
        'title_font': 'ArchivoBlack-Regular.ttf',
        'eyebrow_font': 'SpaceMono-Bold.ttf',
        'subtitle_font': 'SpaceMono-Regular.ttf',
        'meta_font': 'SpaceMono-Bold.ttf',
        'meta_italic_font': 'Lato-Italic.ttf',
        'title_size': 126,
        'title_upper': True,
        'title_kerning': -1,
        'title_y': 910,
        'ink': '#E9DECE',
        'eyebrow_ink': '#FF5A36',
        'accent_ink': '#FF5A36',
        'scrim': 0.0,
        'title_shadow': 0.72,
        'title_anim': 'none',
        'chapter_layout': 'stencil_callout',
        'chapter_font': 'ArchivoBlack-Regular.ttf',
        'chapter_ink': '#E9DECE',
        'sub_family': 'Barlow Condensed',
        'sub_bold': 1,
        'sub_italic': 0,
        'sub_size': 48,
        'sub_color': '#E9DECE',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': 'PI/8.5',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'charcoal',
        'frame': 'none',
        'matte_color': '#0D0C0F',
        'fade_out_color': '#0D0C0F',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
    'comic_freeze': {
        'grade': 'comic_pop',
        'title_layout': 'comic_cover',
        'title_font': 'Bangers-Regular.ttf',
        'eyebrow_font': 'SpaceMono-Bold.ttf',
        'subtitle_font': 'Bangers-Regular.ttf',
        'meta_font': 'SpaceMono-Bold.ttf',
        'meta_italic_font': 'Poppins-Bold.ttf',
        'title_size': 162,
        'title_upper': True,
        'title_kerning': 3,
        'title_y': 420,
        'ink': '#FFE14D',
        'eyebrow_ink': '#0B0B0D',
        'accent_ink': '#FF2E43',
        'scrim': 0.0,
        'title_shadow': 0.0,
        'title_anim': 'none',
        'chapter_layout': 'minimal',
        'chapter_font': 'Bangers-Regular.ttf',
        'chapter_ink': '#FFE14D',
        'sub_family': 'Poppins',
        'sub_bold': 1,
        'sub_italic': 0,
        'sub_size': 46,
        'sub_color': '#FFE14D',
        'sub_align': 'bottom',
        'grain': 1,
        'vignette': '',
        'halation': 0.0,
        'halation_tint': 'warm',
        'scanlines': 0.0,
        'flash': 'white',
        'frame': 'none',
        'matte_color': '#F6EFE0',
        'default_fit': 'cover',
        'target_lufs': -14.0,
    },
}


SIGNAL_KEYS: tuple[str, ...] = (
    'mean_luma',
    'p10_luma',
    'p90_luma',
    'contrast_span',
    'mean_sat',
    'brightness_bucket',
    'motion_score',
    'motion_bucket',
    'symmetry_score',
    'aspect_ratio',
    'orientation',
    'audio_rms_db',
    'audio_peak_db',
    'audio_dynamic_db',
)


TAG_VOCAB: dict[str, tuple[str, ...]] = {
    'subjects': (
        'scenic', 'architecture', 'water_beach', 'nature_falls', 'food_coffee',
        'portrait_solo', 'selfie_05x', 'friends_group', 'action_jump',
        'nightlife_street', 'transit_pov', 'detail_texture', 'silhouette',
        'sunset_golden', 'neon_lights', 'rain_reflection', 'sky_horizon',
        'city_street', 'mountains', 'wildlife', 'interior_cozy',
        'product_object', 'event_stage', 'fitness_sport',
        'workspace_craft', 'pet_animal', 'fashion_outfit',
    ),
    'mood': (
        'serene', 'joyful', 'chaotic', 'romantic', 'moody', 'epic',
        'nostalgic', 'candid', 'cinematic', 'high_energy', 'playful', 'minimal',
    ),
    'framing': (
        'wide', 'medium', 'closeup', 'flatlay', 'pov', 'over_shoulder', 'detail',
    ),
    'camera': (
        'locked_off', 'slow_pan', 'handheld', 'tracking', 'whip_pan', 'still', 'drone',
    ),
    'lighting': (
        'bright_sun', 'golden_hour', 'overcast', 'dusk_blue', 'night_warm',
        'night_neon', 'backlit_silhouette', 'harsh_shadow', 'indoor_warm', 'indoor_flat',
    ),
    'audio_tags': (
        'clean_waves', 'clean_water', 'clean_breeze', 'clean_birds', 'room_tone',
        'live_music', 'laugh', 'quote_hook', 'chatter', 'wind_noise',
        'profanity', 'silent', 'motor_noise',
    ),
    'face_anchor': ('none', 'left', 'center', 'right'),
    'hygiene': ('clean', 'trim_hazard', 'skip'),
}


_TAG_LIST_FIELDS: frozenset[str] = frozenset({'subjects', 'mood', 'audio_tags'})


_TAG_SCALAR_FIELDS: frozenset[str] = frozenset({'framing', 'camera', 'lighting', 'face_anchor', 'hygiene'})


_TAG_ENTRY_KEYS: frozenset[str] = frozenset({
    *TAG_VOCAB.keys(),
    'asset', 'ss', 'se', 'has_readable_text', 'mirrored',
    'quality', 'skip_reason', 'date_override', 'usable_dur_s',
})


_LIGHTING_DUSK_ORDER: dict[str, int] = {
    'bright_sun': 0,
    'overcast': 1,
    'harsh_shadow': 1,
    'indoor_flat': 2,
    'golden_hour': 3,
    'backlit_silhouette': 4,
    'dusk_blue': 5,
    'indoor_warm': 6,
    'night_warm': 7,
    'night_neon': 8,
}


STYLE_SELECTION_PROFILES: dict[str, dict[str, Any]] = {
    'sunlit_postcard': {
        'photo_ratio': (0.0, 0.15, 0.30),
        'target_count': (8, 15, 22),
        'pool_fraction': (0.35, 0.50, 0.65),
        'sort_mode': 'arc',
        'min_score_threshold': 3.0,
        'signals_only_threshold': 0.8,
        'quality_step': 1.3,
        'low_quality_penalty': 2.0,
        'diversity_weight': 0.55,
        'base_weights': {
            'subjects': {
                'architecture': 3.4, 'scenic': 2.4, 'water_beach': 1.8,
                'sky_horizon': 1.8, 'food_coffee': 2.2, 'detail_texture': 1.2,
                'nightlife_street': -3.0, 'action_jump': -2.6, 'selfie_05x': -2.4,
                'neon_lights': -2.8,
            },
            'mood': {
                'serene': 2.0, 'minimal': 2.4, 'playful': 2.0, 'joyful': 0.8,
                'chaotic': -4.0, 'high_energy': -1.8, 'moody': -1.8,
            },
            'framing': {
                'wide': 2.2, 'flatlay': 1.5, 'detail': 0.8, 'pov': -1.2,
            },
            'camera': {
                'locked_off': 3.0, 'still': 1.2, 'slow_pan': 0.8,
                'whip_pan': -4.2, 'handheld': -1.8, 'tracking': -0.8,
            },
            'lighting': {
                'bright_sun': 2.4, 'golden_hour': 2.0, 'overcast': 0.4,
                'night_neon': -3.8, 'night_warm': -2.0, 'indoor_flat': -2.6,
                'dusk_blue': -1.2, 'harsh_shadow': -0.8,
            },
            'audio_tags': {'clean_breeze': 0.6, 'clean_waves': 0.5, 'chatter': -0.4},
            'orientation': {'portrait': 0.4, 'square': 0.6, 'landscape': 0.3},
            'media_type': {'video': 0.8, 'photo': -0.2},
            'brightness_bucket': {'bright_vivid': 2.2, 'day': 1.4, 'dusk_moody': -1.4, 'night': -3.4},
            'motion_bucket': {'locked_off': 2.4, 'still': 0.8, 'gentle': 1.0, 'handheld': -1.2, 'high_action': -3.4},
            'continuous': {
                'symmetry_score': 5.2,
                'mean_sat': 2.2,
                'mean_luma_high': 1.6,
                'mean_luma_low': -2.0,
            },
        },
        'slots': [
            {
                'name': 'opener_title_hold', 'count': (1, 1, 1), 'min_dur_s': 3.5, 'allow_photo': False,
                'prefer': {'camera': {'locked_off': 2.5}, 'framing': {'wide': 2.5},
                           'subjects': {'architecture': 2.0, 'scenic': 2.0, 'water_beach': 1.4},
                           'continuous': {'symmetry_score': 4.0}},
                'avoid': {'camera': {'whip_pan': 3.0, 'handheld': 2.0}, 'mood': {'chaotic': 3.0}},
            },
            {
                'name': 'grid4_tiles', 'count': (4, 4, 4), 'min_dur_s': 0.4, 'allow_photo': True,
                'prefer': {'subjects': {'food_coffee': 1.6, 'architecture': 1.6, 'water_beach': 1.4, 'detail_texture': 1.2},
                           'continuous': {'mean_sat': 1.8, 'symmetry_score': 1.5}},
                'avoid': {'lighting': {'indoor_flat': 2.0}},
                'diversify': True,
            },
            {
                'name': 'place_reveal', 'count': (1, 1, 1), 'min_dur_s': 1.2, 'allow_photo': True,
                'prefer': {'framing': {'wide': 3.0}, 'subjects': {'scenic': 2.2, 'architecture': 2.2, 'sky_horizon': 1.8},
                           'camera': {'locked_off': 1.8, 'slow_pan': 1.2}},
                'avoid': {'framing': {'closeup': 2.0, 'detail': 2.0}},
            },
            {
                'name': 'montage_main', 'count': (6, 9, 12), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'subjects': {'architecture': 1.4, 'scenic': 1.2, 'food_coffee': 1.2, 'water_beach': 1.0},
                           'continuous': {'symmetry_score': 2.0}},
                'avoid': {'mood': {'chaotic': 2.5}},
                'diversify': True,
            },
            {
                'name': 'outro_film_gate', 'count': (3, 3, 4), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'lighting': {'golden_hour': 3.0, 'night_warm': 1.2},
                           'subjects': {'sunset_golden': 2.8, 'sky_horizon': 1.8, 'water_beach': 1.2},
                           'mood': {'serene': 1.6, 'romantic': 1.4}},
                'avoid': {'mood': {'chaotic': 2.5}},
            },
        ],
    },
    'burst_vlog': {
        'photo_ratio': (0.10, 0.35, 0.55),
        'target_count': (12, 22, 36),
        'pool_fraction': (0.55, 0.72, 0.85),
        'sort_mode': 'arc',
        'min_score_threshold': -0.5,
        'signals_only_threshold': -0.8,
        'quality_step': 1.4,
        'low_quality_penalty': 2.4,
        'diversity_weight': 1.15,
        'base_weights': {
            'subjects': {
                'food_coffee': 2.6, 'city_street': 2.4, 'friends_group': 2.8,
                'nightlife_street': 2.2, 'water_beach': 1.8, 'selfie_05x': 1.4,
                'scenic': 1.0, 'action_jump': 1.2, 'detail_texture': -0.8,
                'silhouette': -1.0,
            },
            'mood': {
                'joyful': 3.0, 'playful': 2.8, 'high_energy': 2.4, 'candid': 2.4,
                'chaotic': 1.0, 'minimal': -2.0, 'serene': -1.5, 'moody': -2.4,
                'romantic': -1.2,
            },
            'framing': {
                'flatlay': 2.6, 'medium': 1.0, 'pov': 1.2, 'wide': 0.8,
            },
            'camera': {
                'handheld': 1.4, 'still': 1.0, 'tracking': 1.0, 'locked_off': -0.4,
            },
            'lighting': {
                'bright_sun': 2.0, 'night_warm': 1.8, 'golden_hour': 1.4, 'night_neon': 1.0,
                'overcast': -2.2, 'indoor_flat': -2.4, 'dusk_blue': -0.8,
            },
            'audio_tags': {'laugh': 1.2, 'live_music': 1.0, 'quote_hook': 1.0},
            'orientation': {'portrait': 1.0, 'square': 0.5, 'landscape': -0.3},
            'media_type': {'photo': 1.4, 'video': 0.4},
            'brightness_bucket': {'bright_vivid': 1.8, 'day': 1.0, 'dusk_moody': -0.6, 'night': -0.6},
            'motion_bucket': {'still': 1.0, 'handheld': 1.2, 'high_action': 1.0, 'gentle': 0.4, 'locked_off': -0.6},
            'continuous': {
                'mean_sat': 2.6,
                'contrast_span': 1.0,
                'mean_luma_high': 1.0,
            },
        },
        'slots': [
            {
                'name': 'hook_blitz', 'count': (8, 10, 12), 'min_dur_s': 0.25, 'allow_photo': True,
                'prefer': {'media_type': {'photo': 1.4}, 'mood': {'joyful': 1.8, 'playful': 1.6, 'high_energy': 1.6},
                           'subjects': {'food_coffee': 1.4, 'friends_group': 1.4, 'city_street': 1.2},
                           'continuous': {'mean_sat': 2.0}},
                'avoid': {'lighting': {'overcast': 1.8}},
                'diversify': True,
            },
            {
                'name': 'hero_title_hold', 'count': (1, 1, 1), 'min_dur_s': 3.0, 'allow_photo': False,
                'prefer': {'framing': {'wide': 2.8}, 'camera': {'locked_off': 2.4, 'slow_pan': 2.2},
                           'subjects': {'scenic': 2.0, 'water_beach': 1.8, 'city_street': 1.6}},
                'avoid': {'camera': {'whip_pan': 3.0}, 'mood': {'chaotic': 2.5}},
            },
            {
                'name': 'curtain_burst', 'count': (6, 8, 10), 'min_dur_s': 0.25, 'allow_photo': True,
                'prefer': {'media_type': {'photo': 1.2}, 'mood': {'playful': 1.4, 'candid': 1.4}},
                'avoid': {'mood': {'moody': 1.8}},
                'diversify': True,
            },
            {
                'name': 'montage_main', 'count': (8, 12, 18), 'min_dur_s': 0.4, 'allow_photo': True,
                'prefer': {'mood': {'joyful': 1.4, 'candid': 1.2}},
                'avoid': {'lighting': {'indoor_flat': 1.6}},
                'diversify': True,
            },
            {
                'name': 'closing_button', 'count': (1, 1, 1), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {'mood': {'joyful': 3.0, 'playful': 2.2},
                           'subjects': {'friends_group': 2.8, 'portrait_solo': 1.4, 'selfie_05x': 1.2},
                           'audio_tags': {'laugh': 2.2}},
                'avoid': {'mood': {'moody': 2.5}},
            },
        ],
    },
    'indie_cinema': {
        'photo_ratio': (0.0, 0.08, 0.20),
        'target_count': (10, 15, 24),
        'pool_fraction': (0.35, 0.52, 0.70),
        'sort_mode': 'arc',
        'min_score_threshold': 4.0,
        'signals_only_threshold': 2.2,
        'quality_step': 1.3,
        'low_quality_penalty': 1.8,
        'diversity_weight': 0.4,
        'base_weights': {
            'subjects': {
                'scenic': 2.8, 'mountains': 3.2, 'nature_falls': 3.2,
                'water_beach': 2.0, 'transit_pov': 2.6, 'sunset_golden': 2.6,
                'silhouette': 2.0, 'sky_horizon': 1.6, 'wildlife': 1.4,
                'food_coffee': -2.8, 'selfie_05x': -3.6, 'nightlife_street': -2.0,
                'detail_texture': -1.4, 'neon_lights': -1.8,
            },
            'mood': {
                'epic': 3.4, 'cinematic': 3.2, 'serene': 1.6, 'nostalgic': 1.2,
                'chaotic': -3.0, 'playful': -2.0,
            },
            'framing': {
                'wide': 2.8, 'over_shoulder': 1.4, 'pov': 1.0,
                'flatlay': -4.0, 'detail': -2.0, 'closeup': -1.2,
            },
            'camera': {
                'slow_pan': 2.6, 'locked_off': 1.8, 'tracking': 2.0, 'drone': 3.2,
                'still': -2.2, 'whip_pan': -2.8,
            },
            'lighting': {
                'golden_hour': 2.8, 'dusk_blue': 2.2, 'backlit_silhouette': 2.6,
                'overcast': 1.0, 'bright_sun': 0.8,
                'indoor_flat': -3.2, 'night_neon': -2.0,
            },
            'audio_tags': {
                'clean_waves': 2.4, 'clean_water': 2.4, 'clean_birds': 2.2,
                'clean_breeze': 2.0, 'room_tone': 1.4, 'wind_noise': -0.8,
            },
            'orientation': {'landscape': 2.4, 'portrait': -0.4, 'square': -1.0},
            'media_type': {'video': 2.2, 'photo': -2.4},
            'brightness_bucket': {'day': 1.4, 'dusk_moody': 1.2, 'bright_vivid': 0.2, 'night': -2.2},
            'motion_bucket': {'gentle': 2.6, 'locked_off': 1.6, 'handheld': 0.2, 'high_action': -1.6, 'still': -2.0},
            'continuous': {
                'contrast_span': 1.4,
                'mean_sat': 0.8,
            },
        },
        'slots': [
            {
                'name': 'ambient_cold_open', 'count': (1, 1, 1), 'min_dur_s': 3.0, 'allow_photo': False,
                'prefer': {'audio_tags': {'clean_waves': 3.2, 'clean_water': 3.2, 'clean_birds': 3.0,
                                          'clean_breeze': 2.8, 'room_tone': 2.0},
                           'framing': {'wide': 2.4}, 'mood': {'serene': 2.2, 'cinematic': 1.8},
                           'camera': {'locked_off': 2.0, 'slow_pan': 1.8}},
                'avoid': {'mood': {'chaotic': 3.0}, 'camera': {'whip_pan': 3.0}},
            },
            {
                'name': 'boom_title', 'count': (1, 1, 1), 'min_dur_s': 1.5, 'allow_photo': False,
                'prefer': {'mood': {'epic': 3.2, 'cinematic': 2.4}, 'framing': {'wide': 2.8},
                           'subjects': {'sunset_golden': 2.6, 'mountains': 2.4, 'nature_falls': 2.4, 'scenic': 2.0}},
                'avoid': {'framing': {'closeup': 2.0, 'flatlay': 3.0}},
            },
            {
                'name': 'foley_holds', 'count': (3, 4, 5), 'min_dur_s': 1.2, 'allow_photo': False,
                'prefer': {'audio_tags': {'clean_waves': 2.6, 'clean_water': 2.6, 'clean_birds': 2.4,
                                          'clean_breeze': 2.2, 'room_tone': 1.6},
                           'camera': {'slow_pan': 1.6, 'locked_off': 1.4}},
                'avoid': {'audio_tags': {'silent': 1.5}},
            },
            {
                'name': 'riff_bursts', 'count': (6, 8, 12), 'min_dur_s': 0.4, 'allow_photo': True,
                'prefer': {'subjects': {'transit_pov': 2.0, 'action_jump': 1.6, 'water_beach': 1.2},
                           'camera': {'tracking': 1.6, 'handheld': 1.0},
                           'mood': {'high_energy': 1.4, 'joyful': 1.2}},
                'avoid': {'framing': {'flatlay': 2.5}},
                'diversify': True,
            },
            {
                'name': 'chorus_payoff', 'count': (4, 5, 7), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'mood': {'epic': 2.6, 'joyful': 2.2, 'cinematic': 2.0},
                           'subjects': {'mountains': 2.0, 'nature_falls': 2.0, 'sunset_golden': 1.8}},
                'avoid': {'lighting': {'indoor_flat': 2.5}},
            },
            {
                'name': 'final_stop', 'count': (1, 1, 1), 'min_dur_s': 1.2, 'allow_photo': True,
                'prefer': {'lighting': {'golden_hour': 2.4, 'dusk_blue': 2.2, 'backlit_silhouette': 2.2},
                           'subjects': {'sunset_golden': 2.4, 'silhouette': 2.0, 'sky_horizon': 1.8},
                           'mood': {'serene': 2.0, 'nostalgic': 1.8}},
                'avoid': {'mood': {'chaotic': 2.5}},
            },
        ],
    },
    'faded_memory': {
        'photo_ratio': (0.05, 0.25, 0.45),
        'target_count': (10, 15, 22),
        'pool_fraction': (0.35, 0.50, 0.65),
        'sort_mode': 'arc',
        'min_score_threshold': 0.5,
        'signals_only_threshold': 0.2,
        'quality_step': 1.1,
        'low_quality_penalty': 1.2,
        'diversity_weight': 0.45,
        'base_weights': {
            'subjects': {
                'friends_group': 2.6, 'portrait_solo': 2.4, 'water_beach': 2.0,
                'sunset_golden': 2.6, 'action_jump': 1.8, 'scenic': 1.0,
                'architecture': -2.6, 'detail_texture': -2.0, 'neon_lights': -3.0,
                'city_street': -1.4,
            },
            'mood': {
                'nostalgic': 3.4, 'candid': 2.6, 'romantic': 2.6, 'joyful': 2.2,
                'serene': 1.2, 'playful': 1.0,
                'minimal': -1.8, 'chaotic': -1.4, 'moody': -0.8,
            },
            'framing': {
                'pov': 2.0, 'medium': 1.4, 'closeup': 1.2, 'over_shoulder': 1.4,
                'flatlay': -2.0, 'detail': -1.6,
            },
            'camera': {
                'handheld': 2.0, 'tracking': 1.2, 'still': 0.8,
                'whip_pan': -3.2, 'drone': -1.4,
            },
            'lighting': {
                'golden_hour': 3.0, 'backlit_silhouette': 2.2, 'overcast': 0.8,
                'indoor_warm': 1.0, 'bright_sun': 0.4,
                'indoor_flat': -3.2, 'harsh_shadow': -3.0, 'night_neon': -3.4,
            },
            'audio_tags': {'laugh': 1.2, 'clean_waves': 1.0, 'clean_breeze': 0.8},
            'orientation': {'landscape': 2.8, 'square': 2.4, 'portrait': -1.2},
            'media_type': {'video': 0.8, 'photo': 0.4},
            'brightness_bucket': {'day': 1.2, 'dusk_moody': 1.0, 'bright_vivid': 0.2, 'night': -2.0},
            'motion_bucket': {'handheld': 1.6, 'gentle': 1.4, 'still': 0.6, 'locked_off': -0.4, 'high_action': -0.8},
            'continuous': {
                'mean_sat': 0.6,
                'contrast_span': -0.6,
            },
        },
        'slots': [
            {
                'name': 'kinetic_hook', 'count': (1, 1, 1), 'min_dur_s': 1.5, 'allow_photo': False,
                'prefer': {'subjects': {'action_jump': 3.2, 'friends_group': 1.8},
                           'mood': {'joyful': 2.6, 'high_energy': 1.8},
                           'camera': {'tracking': 2.4, 'handheld': 1.4}},
                'avoid': {'camera': {'locked_off': 2.0}},
            },
            {
                'name': 'intro_run', 'count': (3, 4, 5), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'mood': {'nostalgic': 2.0, 'joyful': 1.6, 'candid': 1.6},
                           'lighting': {'golden_hour': 1.8}},
                'avoid': {'lighting': {'harsh_shadow': 2.0}},
            },
            {
                'name': 'pre_burn_closeup', 'count': (1, 1, 1), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {'framing': {'closeup': 3.2},
                           'subjects': {'portrait_solo': 2.6, 'friends_group': 2.4},
                           'mood': {'nostalgic': 1.8, 'romantic': 1.6}},
                'avoid': {'framing': {'wide': 2.2}},
            },
            {
                'name': 'memory_montage', 'count': (6, 8, 12), 'min_dur_s': 0.4, 'allow_photo': True,
                'prefer': {'mood': {'nostalgic': 1.8, 'candid': 1.6, 'romantic': 1.4},
                           'orientation': {'landscape': 1.4, 'square': 1.2}},
                'avoid': {'subjects': {'architecture': 1.8}},
                'diversify': True,
            },
            {
                'name': 'tail_flashes', 'count': (2, 2, 3), 'min_dur_s': 0.3, 'allow_photo': True,
                'prefer': {'subjects': {'sunset_golden': 2.6, 'water_beach': 1.4, 'friends_group': 1.6},
                           'lighting': {'golden_hour': 2.2, 'backlit_silhouette': 1.8}},
                'avoid': {'lighting': {'indoor_flat': 2.0}},
            },
        ],
    },
    'core_memories': {
        'photo_ratio': (0.0, 0.05, 0.15),
        'target_count': (10, 16, 23),
        'pool_fraction': (0.40, 0.55, 0.70),
        'sort_mode': 'scramble_contrast',
        'min_score_threshold': 4.0,
        'signals_only_threshold': 2.4,
        'quality_step': 1.1,
        'low_quality_penalty': 1.4,
        'diversity_weight': 0.35,
        'base_weights': {
            'subjects': {
                'selfie_05x': 4.2, 'portrait_solo': 3.2, 'friends_group': 3.2,
                'water_beach': 1.4, 'sunset_golden': 1.4, 'silhouette': 1.2,
                'food_coffee': -3.4, 'detail_texture': -3.4, 'architecture': -3.2,
                'interior_cozy': -2.2, 'nightlife_street': -1.0,
            },
            'mood': {
                'joyful': 2.6, 'nostalgic': 2.8, 'candid': 3.0, 'playful': 1.4,
                'romantic': 1.2, 'minimal': -2.4,
            },
            'framing': {
                'pov': 2.2, 'medium': 1.6, 'closeup': 1.6,
                'flatlay': -4.2, 'detail': -3.4, 'wide': -0.6,
            },
            'camera': {
                'handheld': 2.4, 'tracking': 1.2,
                'still': -2.4, 'locked_off': -1.6, 'drone': -2.8,
            },
            'lighting': {
                'golden_hour': 1.8, 'bright_sun': 1.2, 'night_warm': 1.4,
                'dusk_blue': 1.2, 'backlit_silhouette': 1.4, 'indoor_flat': -1.6,
            },
            'audio_tags': {'laugh': 1.8, 'quote_hook': 1.2, 'chatter': 0.6},
            'orientation': {'portrait': 3.4, 'square': -1.0, 'landscape': -3.0},
            'media_type': {'video': 2.2, 'photo': -2.6},
            'brightness_bucket': {'bright_vivid': 1.2, 'day': 1.0, 'dusk_moody': 0.6, 'night': -1.0},
            'motion_bucket': {'handheld': 2.2, 'gentle': 0.8, 'high_action': 0.8, 'locked_off': -1.8, 'still': -2.2},
            'continuous': {
                'contrast_span': 0.6,
            },
        },
        'slots': [
            {
                'name': 'bookend_opener', 'count': (1, 1, 1), 'min_dur_s': 0.8, 'allow_photo': False,
                'prefer': {'lighting': {'dusk_blue': 3.0, 'backlit_silhouette': 3.0, 'night_warm': 2.6, 'golden_hour': 2.0},
                           'subjects': {'sunset_golden': 3.0, 'silhouette': 3.0},
                           'continuous': {'mean_luma_low': 2.5}},
                'avoid': {'lighting': {'bright_sun': 2.5}},
            },
            {
                'name': 'act1_slow_captions', 'count': (5, 6, 7), 'min_dur_s': 1.0, 'allow_photo': False,
                'prefer': {'mood': {'nostalgic': 2.2, 'serene': 1.4, 'candid': 1.6},
                           'subjects': {'portrait_solo': 2.0, 'selfie_05x': 2.0, 'friends_group': 1.8}},
                'avoid': {'mood': {'chaotic': 2.5}},
                'prefer_face_anchor_match': 3.0,
            },
            {
                'name': 'act2_drop_montage', 'count': (8, 10, 14), 'min_dur_s': 0.35, 'allow_photo': True,
                'prefer': {'mood': {'joyful': 1.6, 'candid': 1.4, 'nostalgic': 1.2}},
                'avoid': {'framing': {'flatlay': 3.0}},
                'scramble_contrast': True,
            },
            {
                'name': 'bookend_outro', 'count': (1, 1, 1), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'lighting': {'dusk_blue': 2.8, 'backlit_silhouette': 2.8, 'night_warm': 2.6, 'golden_hour': 2.0},
                           'subjects': {'sunset_golden': 2.8, 'silhouette': 2.8},
                           'continuous': {'mean_luma_low': 2.5}},
                'avoid': {'lighting': {'bright_sun': 2.5}},
            },
        ],
    },
    'camcorder_98': {
        'photo_ratio': (0.0, 0.05, 0.15),
        'target_count': (8, 14, 20),
        'pool_fraction': (0.35, 0.50, 0.65),
        'sort_mode': 'chronological',
        'min_score_threshold': 4.0,
        'signals_only_threshold': 1.8,
        'quality_step': 0.9,
        'low_quality_penalty': 0.8,
        'diversity_weight': 0.3,
        'base_weights': {
            'subjects': {
                'friends_group': 2.8, 'portrait_solo': 2.0, 'interior_cozy': 3.4,
                'nightlife_street': 2.6, 'water_beach': 1.2, 'food_coffee': 2.4,
                'detail_texture': -3.2, 'architecture': -2.0, 'mountains': -1.2,
                'selfie_05x': -1.8, 'action_jump': -1.2,
            },
            'mood': {
                'candid': 3.0, 'nostalgic': 3.0, 'playful': 2.4, 'joyful': 1.6,
                'minimal': -3.2, 'epic': -1.6, 'cinematic': -1.4,
            },
            'framing': {
                'medium': 1.6, 'closeup': 1.2, 'pov': 1.2, 'over_shoulder': 1.0,
                'flatlay': -3.6, 'detail': -2.6,
            },
            'camera': {
                'handheld': 3.2, 'tracking': 1.2,
                'still': -2.6, 'drone': -4.0, 'locked_off': -2.6,
            },
            'lighting': {
                'night_warm': 2.6, 'indoor_warm': 2.6, 'golden_hour': 2.0,
                'bright_sun': 0.6, 'overcast': -0.6, 'night_neon': -0.6,
            },
            'audio_tags': {
                'laugh': 3.2, 'quote_hook': 3.4, 'live_music': 2.6,
                'clean_waves': 1.8, 'chatter': 1.2, 'room_tone': 0.8,
                'silent': -1.8, 'motor_noise': -0.8,
            },
            'orientation': {'portrait': 0.2, 'square': 1.4, 'landscape': 1.4},
            'media_type': {'video': 2.4, 'photo': -2.8},
            'brightness_bucket': {'dusk_moody': 2.2, 'night': 1.6, 'day': 0.2, 'bright_vivid': -1.6},
            'motion_bucket': {'handheld': 2.8, 'gentle': 0.8, 'high_action': 0.2, 'locked_off': -2.4, 'still': -2.4},
            'continuous': {
                'audio_dynamic_db': 2.8,
                'symmetry_score': -1.8,
            },
        },
        'slots': [
            {
                'name': 'cold_open_or_title', 'count': (1, 1, 2), 'min_dur_s': 1.8, 'allow_photo': False,
                'prefer': {'audio_tags': {'quote_hook': 3.6, 'laugh': 2.2},
                           'subjects': {'scenic': 2.0, 'water_beach': 1.4, 'friends_group': 1.6}},
                'avoid': {'audio_tags': {'silent': 1.6}},
            },
            {
                'name': 'live_mic_moments', 'count': (1, 2, 3), 'min_dur_s': 1.0, 'allow_photo': False,
                'prefer': {'audio_tags': {'quote_hook': 3.6, 'laugh': 3.4, 'live_music': 3.0, 'clean_waves': 2.4},
                           'continuous': {'audio_dynamic_db': 2.5}},
                'avoid': {'audio_tags': {'silent': 3.0, 'wind_noise': 2.0}},
            },
            {
                'name': 'day_chronological', 'count': (6, 9, 12), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'mood': {'candid': 1.6, 'nostalgic': 1.6}, 'camera': {'handheld': 1.4}},
                'avoid': {'framing': {'flatlay': 2.5}},
                'chronological': True,
            },
            {
                'name': 'closing_tape', 'count': (1, 1, 1), 'min_dur_s': 1.0, 'allow_photo': True,
                'prefer': {'lighting': {'night_warm': 2.4, 'golden_hour': 2.0, 'indoor_warm': 1.8},
                           'subjects': {'friends_group': 2.0, 'sunset_golden': 1.8},
                           'mood': {'nostalgic': 2.4}},
                'avoid': {'mood': {'chaotic': 2.0}},
            },
        ],
    },
    'bw_noir': {
        'photo_ratio': (0.10, 0.30, 0.50),
        'target_count': (6, 11, 16),
        'pool_fraction': (0.25, 0.38, 0.52),
        'sort_mode': 'day_to_night_acts',
        'min_score_threshold': 3.0,
        'signals_only_threshold': 1.0,
        'quality_step': 1.4,
        'low_quality_penalty': 2.2,
        'diversity_weight': 0.45,
        'base_weights': {
            'subjects': {
                'silhouette': 3.6, 'architecture': 3.0, 'city_street': 2.8,
                'rain_reflection': 3.4, 'water_beach': 1.4, 'portrait_solo': 2.4,
                'scenic': 1.0, 'food_coffee': -3.8, 'action_jump': -4.0,
                'selfie_05x': -3.8, 'friends_group': -2.0, 'wildlife': -1.0,
            },
            'mood': {
                'moody': 3.4, 'cinematic': 2.8, 'serene': 2.0, 'minimal': 2.4,
                'romantic': 1.0, 'chaotic': -4.2, 'playful': -4.0, 'joyful': -2.4,
                'high_energy': -2.4,
            },
            'framing': {
                'wide': 1.8, 'medium': 0.8, 'closeup': 1.0,
                'flatlay': -4.0, 'pov': -1.2,
            },
            'camera': {
                'locked_off': 2.4, 'slow_pan': 2.2, 'still': 1.8,
                'whip_pan': -4.0, 'handheld': -1.6, 'tracking': -0.4,
            },
            'lighting': {
                'backlit_silhouette': 3.6, 'harsh_shadow': 3.4, 'night_warm': 2.4,
                'dusk_blue': 2.4, 'night_neon': 1.0, 'bright_sun': 0.8,
                'indoor_flat': -3.4, 'overcast': -2.4,
            },
            'audio_tags': {'clean_waves': 0.8, 'room_tone': 0.8, 'laugh': -1.2},
            'orientation': {'portrait': 0.6, 'landscape': 0.8, 'square': 0.6},
            'media_type': {'photo': 2.2, 'video': 0.0},
            'brightness_bucket': {'dusk_moody': 1.8, 'night': 1.4, 'day': 0.4, 'bright_vivid': -2.4},
            'motion_bucket': {'still': 1.6, 'locked_off': 2.2, 'gentle': 1.4, 'handheld': -1.4, 'high_action': -3.0},
            'continuous': {
                'contrast_span': 4.8,
                'mean_luma_low': 1.6,
                'mean_sat': -1.6,
            },
        },
        'slots': [
            {
                'name': 'noir_opener_title', 'count': (1, 1, 1), 'min_dur_s': 2.2, 'allow_photo': False,
                'prefer': {'framing': {'wide': 2.6}, 'subjects': {'silhouette': 3.0, 'architecture': 2.6, 'city_street': 2.0},
                           'lighting': {'bright_sun': 1.8, 'harsh_shadow': 2.2, 'backlit_silhouette': 2.4},
                           'continuous': {'contrast_span': 3.0}},
                'avoid': {'camera': {'whip_pan': 3.0}, 'mood': {'chaotic': 3.0}},
            },
            {
                'name': 'act1_coast_day', 'count': (3, 4, 5), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {'lighting': {'bright_sun': 2.4, 'harsh_shadow': 2.8, 'backlit_silhouette': 2.0},
                           'brightness_bucket': {'day': 2.4, 'bright_vivid': 1.2},
                           'subjects': {'water_beach': 1.8, 'architecture': 1.8, 'city_street': 1.4},
                           'continuous': {'contrast_span': 2.5}},
                'avoid': {'brightness_bucket': {'night': 2.8}},
            },
            {
                'name': 'act2_after_dark', 'count': (3, 4, 5), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {'lighting': {'night_warm': 2.8, 'dusk_blue': 2.6, 'night_neon': 2.0, 'backlit_silhouette': 1.8},
                           'brightness_bucket': {'night': 2.8, 'dusk_moody': 2.2},
                           'subjects': {'rain_reflection': 2.4, 'city_street': 1.8, 'silhouette': 1.8},
                           'continuous': {'mean_luma_low': 2.5}},
                'avoid': {'brightness_bucket': {'bright_vivid': 3.0}},
            },
            {
                'name': 'epilogue_silhouette', 'count': (1, 1, 1), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'subjects': {'silhouette': 3.6, 'sunset_golden': 2.4},
                           'lighting': {'backlit_silhouette': 3.0, 'night_warm': 2.2, 'dusk_blue': 2.0},
                           'mood': {'serene': 1.8, 'moody': 1.8}},
                'avoid': {'mood': {'chaotic': 3.0}},
            },
        ],
    },
    'magazine_editorial': {
        'photo_ratio': (0.25, 0.55, 0.75),
        'target_count': (8, 14, 20),
        'pool_fraction': (0.30, 0.45, 0.60),
        'sort_mode': 'arc',
        'min_score_threshold': 3.0,
        'signals_only_threshold': 1.0,
        'quality_step': 1.6,
        'low_quality_penalty': 3.0,
        'diversity_weight': 0.4,
        'base_weights': {
            'subjects': {
                'architecture': 3.2, 'food_coffee': 3.4, 'detail_texture': 3.6,
                'interior_cozy': 2.8, 'scenic': 2.4, 'water_beach': 1.4,
                'sky_horizon': 1.4, 'portrait_solo': 0.8,
                'action_jump': -4.6, 'nightlife_street': -3.6, 'selfie_05x': -4.2,
                'neon_lights': -2.6,
            },
            'mood': {
                'serene': 3.0, 'minimal': 3.4, 'cinematic': 2.2, 'romantic': 2.4,
                'nostalgic': 1.0, 'chaotic': -4.8, 'high_energy': -3.2, 'playful': -1.0,
            },
            'framing': {
                'flatlay': 3.4, 'detail': 3.0, 'wide': 1.8, 'medium': 0.6,
                'pov': -1.4,
            },
            'camera': {
                'still': 2.6, 'locked_off': 2.4, 'slow_pan': 2.0,
                'whip_pan': -4.8, 'handheld': -2.8, 'tracking': -1.2,
            },
            'lighting': {
                'golden_hour': 2.6, 'overcast': 2.0, 'indoor_warm': 2.4,
                'bright_sun': 1.0, 'night_neon': -2.8, 'harsh_shadow': -1.4,
                'indoor_flat': -1.6,
            },
            'audio_tags': {'clean_waves': 0.4, 'room_tone': 0.4},
            'orientation': {'square': 2.8, 'landscape': 2.4, 'portrait': -1.0},
            'media_type': {'photo': 4.0, 'video': -1.4},
            'brightness_bucket': {'day': 1.4, 'bright_vivid': 0.8, 'dusk_moody': 0.2, 'night': -2.6},
            'motion_bucket': {'still': 2.8, 'locked_off': 2.0, 'gentle': 1.0, 'handheld': -2.4, 'high_action': -4.2},
            'continuous': {
                'symmetry_score': 2.0,
                'mean_sat': 0.4,
            },
        },
        'slots': [
            {
                'name': 'cover_plate', 'count': (1, 1, 1), 'min_dur_s': 0.5, 'allow_photo': True,
                'min_quality': 4,
                'prefer': {'subjects': {'scenic': 2.8, 'architecture': 2.8, 'food_coffee': 2.4},
                           'media_type': {'photo': 1.6}, 'mood': {'serene': 1.8, 'minimal': 1.8}},
                'avoid': {'mood': {'chaotic': 4.0}},
            },
            {
                'name': 'hero_plates', 'count': (5, 6, 9), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'subjects': {'architecture': 1.8, 'interior_cozy': 1.8, 'food_coffee': 1.6, 'scenic': 1.6},
                           'mood': {'minimal': 1.6, 'serene': 1.6, 'cinematic': 1.4}},
                'avoid': {'mood': {'chaotic': 3.5}},
            },
            {
                'name': 'triptych_spreads', 'count': (6, 6, 9), 'min_dur_s': 0.4, 'allow_photo': True,
                'group_size': 3,
                'prefer': {'orientation': {'landscape': 2.4, 'square': 1.2},
                           'framing': {'wide': 2.0, 'detail': 2.2, 'flatlay': 1.8},
                           'subjects': {'detail_texture': 2.4, 'water_beach': 2.0,
                                        'sky_horizon': 2.0, 'food_coffee': 2.2, 'architecture': 1.4}},
                'avoid': {'mood': {'chaotic': 3.5}},
            },
            {
                'name': 'closing_plate', 'count': (1, 1, 1), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'subjects': {'sunset_golden': 3.2, 'sky_horizon': 1.8, 'water_beach': 1.4},
                           'mood': {'serene': 2.8, 'romantic': 1.8},
                           'lighting': {'golden_hour': 2.4, 'dusk_blue': 1.4}},
                'avoid': {'mood': {'chaotic': 3.5}},
            },
        ],
    },
    'hype_kinetic': {
        'photo_ratio': (0.10, 0.30, 0.45),
        'target_count': (12, 18, 30),
        'pool_fraction': (0.45, 0.62, 0.80),
        'sort_mode': 'arc',
        'min_score_threshold': 0.5,
        'signals_only_threshold': 0.2,
        'quality_step': 1.1,
        'low_quality_penalty': 1.4,
        'diversity_weight': 0.8,
        'base_weights': {
            'subjects': {
                'action_jump': 3.8, 'nightlife_street': 3.2, 'friends_group': 2.6,
                'water_beach': 1.8, 'transit_pov': 2.6, 'neon_lights': 3.0,
                'city_street': 2.4, 'detail_texture': -3.6, 'food_coffee': -2.2,
                'interior_cozy': -2.4,
            },
            'mood': {
                'high_energy': 3.6, 'joyful': 2.6, 'chaotic': 2.8, 'playful': 1.4,
                'epic': 1.4, 'serene': -3.8, 'minimal': -4.0, 'romantic': -3.4,
            },
            'framing': {
                'pov': 2.4, 'wide': 1.0, 'medium': 0.8,
                'flatlay': -3.0, 'detail': -2.4,
            },
            'camera': {
                'tracking': 2.8, 'handheld': 2.0, 'whip_pan': 2.0, 'drone': 1.0,
                'locked_off': -3.2, 'still': -1.6,
            },
            'lighting': {
                'bright_sun': 2.0, 'night_neon': 3.0, 'night_warm': 1.4,
                'golden_hour': 0.8, 'overcast': -3.0, 'indoor_flat': -3.4,
            },
            'audio_tags': {'live_music': 1.8, 'laugh': 1.6, 'chatter': 0.6, 'silent': -0.8},
            'orientation': {'portrait': 1.2, 'square': 0.0, 'landscape': -0.4},
            'media_type': {'video': 2.0, 'photo': -1.0},
            'brightness_bucket': {'bright_vivid': 2.0, 'night': 1.4, 'day': 0.8, 'dusk_moody': 0.2},
            'motion_bucket': {'high_action': 3.8, 'handheld': 1.8, 'gentle': -0.8, 'still': -1.8, 'locked_off': -3.4},
            'continuous': {
                'motion_score': 4.4,
                'contrast_span': 2.6,
                'mean_sat': 2.8,
            },
        },
        'slots': [
            {
                'name': 'build_blitz', 'count': (6, 8, 12), 'min_dur_s': 0.25, 'allow_photo': True,
                'prefer': {'mood': {'high_energy': 2.4, 'chaotic': 1.8, 'joyful': 1.6},
                           'subjects': {'transit_pov': 1.8, 'city_street': 1.6, 'neon_lights': 1.6},
                           'continuous': {'motion_score': 2.5}},
                'avoid': {'mood': {'serene': 3.0}},
                'diversify': True,
            },
            {
                'name': 'drop1_title_slam', 'count': (1, 1, 1), 'min_dur_s': 0.8, 'allow_photo': False,
                'prefer': {'framing': {'wide': 2.4}, 'mood': {'epic': 2.8, 'high_energy': 2.4},
                           'subjects': {'action_jump': 3.0, 'nightlife_street': 2.0, 'scenic': 1.6},
                           'continuous': {'contrast_span': 2.5}},
                'avoid': {'mood': {'serene': 3.5}},
            },
            {
                'name': 'stamp_heroes', 'count': (2, 3, 3), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {'subjects': {'action_jump': 3.0, 'nightlife_street': 2.8, 'friends_group': 2.6},
                           'mood': {'high_energy': 2.2, 'joyful': 1.8}},
                'avoid': {'mood': {'minimal': 3.0}},
            },
            {
                'name': 'velocity_montage', 'count': (6, 9, 16), 'min_dur_s': 0.35, 'allow_photo': True,
                'prefer': {'camera': {'tracking': 2.0, 'handheld': 1.4},
                           'continuous': {'motion_score': 3.0}},
                'avoid': {'camera': {'locked_off': 2.5}},
                'diversify': True,
            },
            {
                'name': 'loop_closer', 'count': (1, 1, 1), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'mood': {'joyful': 3.0, 'high_energy': 1.8},
                           'subjects': {'portrait_solo': 2.4, 'friends_group': 2.6, 'selfie_05x': 1.4}},
                'avoid': {'mood': {'serene': 2.5}},
            },
        ],
    },
    'midnight_dream': {
        'photo_ratio': (0.0, 0.15, 0.30),
        'target_count': (8, 12, 17),
        'pool_fraction': (0.28, 0.42, 0.58),
        'sort_mode': 'dusk_to_midnight',
        'min_score_threshold': 5.0,
        'signals_only_threshold': 1.2,
        'quality_step': 1.2,
        'low_quality_penalty': 1.6,
        'diversity_weight': 0.35,
        'base_weights': {
            'subjects': {
                'neon_lights': 3.8, 'rain_reflection': 3.8, 'nightlife_street': 3.4,
                'city_street': 2.6, 'silhouette': 3.0, 'sunset_golden': 2.6,
                'interior_cozy': 2.4, 'water_beach': 0.6,
                'food_coffee': -3.6, 'selfie_05x': -2.8, 'action_jump': -1.8,
            },
            'mood': {
                'moody': 3.2, 'romantic': 3.0, 'cinematic': 2.8, 'serene': 2.0,
                'nostalgic': 1.2, 'playful': -3.4, 'joyful': -1.6, 'chaotic': -1.2,
            },
            'framing': {
                'wide': 1.4, 'medium': 1.0, 'over_shoulder': 1.2, 'closeup': 0.8,
                'flatlay': -4.2,
            },
            'camera': {
                'tracking': 2.0, 'slow_pan': 2.2, 'handheld': 1.4, 'locked_off': 0.8,
                'whip_pan': -2.2, 'still': -0.4,
            },
            'lighting': {
                'night_neon': 4.6, 'night_warm': 4.0, 'dusk_blue': 3.8,
                'backlit_silhouette': 3.0, 'golden_hour': 2.2, 'indoor_warm': 2.2,
                'bright_sun': -9.5, 'indoor_flat': -4.8, 'overcast': -3.0,
            },
            'audio_tags': {'live_music': 1.2, 'room_tone': 0.8, 'clean_waves': 0.6},
            'orientation': {'landscape': 2.0, 'square': 1.4, 'portrait': -0.6},
            'media_type': {'video': 2.0, 'photo': -0.8},
            'brightness_bucket': {'night': 4.8, 'dusk_moody': 3.2, 'day': -4.2, 'bright_vivid': -8.5},
            'motion_bucket': {'gentle': 1.8, 'handheld': 1.6, 'locked_off': 0.4, 'still': -0.8, 'high_action': -1.4},
            'continuous': {
                'mean_luma_low': 5.8,
                'mean_luma_high': -6.5,
                'contrast_span': 1.4,
            },
        },
        'slots': [
            {
                'name': 'twilight_open', 'count': (2, 2, 3), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'subjects': {'sunset_golden': 3.2, 'sky_horizon': 1.4},
                           'lighting': {'dusk_blue': 3.2, 'golden_hour': 3.0, 'backlit_silhouette': 2.0}},
                'avoid': {'lighting': {'bright_sun': 4.0, 'night_neon': 3.5}},
            },
            {
                'name': 'dusk_bar_descent', 'count': (2, 2, 3), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'lighting': {'night_warm': 3.4, 'indoor_warm': 2.8},
                           'subjects': {'interior_cozy': 3.4, 'nightlife_street': 1.4}},
                'avoid': {'lighting': {'bright_sun': 4.0, 'night_neon': 3.5}},
            },
            {
                'name': 'step_print_heroes', 'count': (3, 3, 4), 'min_dur_s': 1.0, 'allow_photo': False,
                'min_fps': 20.0,
                'prefer': {'camera': {'handheld': 2.4, 'tracking': 2.8},
                           'subjects': {'nightlife_street': 2.8, 'water_beach': 2.0, 'neon_lights': 2.2, 'city_street': 1.8},
                           'lighting': {'night_neon': 2.2, 'night_warm': 1.8}},
                'avoid': {'camera': {'locked_off': 1.8}, 'lighting': {'bright_sun': 4.5},
                          'subjects': {'interior_cozy': 2.8}},
            },
            {
                'name': 'midnight_peak', 'count': (3, 4, 5), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {'lighting': {'night_neon': 3.6, 'night_warm': 2.6},
                           'subjects': {'neon_lights': 3.0, 'city_street': 2.4, 'rain_reflection': 2.6, 'nightlife_street': 2.2},
                           'continuous': {'mean_luma_low': 3.0}},
                'avoid': {'lighting': {'bright_sun': 4.5, 'golden_hour': 2.8}},
            },
            {
                'name': 'closing_drift', 'count': (1, 1, 2), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {'subjects': {'silhouette': 3.4, 'rain_reflection': 2.0},
                           'lighting': {'dusk_blue': 3.0, 'night_warm': 2.8, 'backlit_silhouette': 2.4},
                           'mood': {'serene': 2.2, 'romantic': 2.0}},
                'avoid': {'lighting': {'bright_sun': 4.0, 'night_neon': 3.5}},
            },
        ],
    },
    'letterpress_reel': {
        'photo_ratio': (0.0, 0.15, 0.35),
        'target_count': (10, 17, 28),
        'pool_fraction': (0.50, 0.60, 0.78),
        'sort_mode': 'day_to_night',
        'min_score_threshold': 2.0,
        'signals_only_threshold': 0.3,
        'quality_step': 1.2,
        'low_quality_penalty': 1.8,
        'diversity_weight': 0.90,
        'base_weights': {
            'subjects': {
                'sunset_golden': 3.8, 'architecture': 3.4, 'food_coffee': 2.8,
                'detail_texture': 2.4, 'interior_cozy': 1.8, 'scenic': 2.0,
                'water_beach': 1.4, 'sky_horizon': 1.4, 'city_street': 1.2,
                'selfie_05x': -3.2, 'neon_lights': -3.0, 'action_jump': -2.6,
            },
            'mood': {
                'nostalgic': 3.2, 'serene': 2.6, 'romantic': 2.2, 'cinematic': 1.6,
                'candid': 1.0, 'chaotic': -4.0, 'high_energy': -2.4,
            },
            'framing': {'wide': 2.0, 'detail': 1.4, 'medium': 0.8, 'pov': -0.8},
            'camera': {
                'slow_pan': 2.4, 'locked_off': 2.0, 'still': 0.8, 'tracking': 0.4,
                'whip_pan': -3.8, 'handheld': -0.8,
            },
            'lighting': {
                'golden_hour': 3.8, 'bright_sun': 2.4, 'dusk_blue': 1.6,
                'backlit_silhouette': 1.6, 'night_warm': 1.2,
                'night_neon': -3.4, 'indoor_flat': -2.8, 'overcast': -0.8,
            },
            'audio_tags': {
                'clean_waves': 1.8, 'clean_birds': 1.8, 'clean_breeze': 1.4,
                'clean_water': 1.2, 'wind_noise': -1.2, 'motor_noise': -1.0,
            },
            'orientation': {'portrait': 1.2, 'square': 0.4, 'landscape': -0.2},
            'media_type': {'video': 1.4, 'photo': -0.3},
            'brightness_bucket': {'bright_vivid': 2.2, 'day': 1.8, 'dusk_moody': 0.8, 'night': -2.4},
            'motion_bucket': {'gentle': 2.0, 'locked_off': 1.8, 'still': 0.4, 'handheld': -0.8, 'high_action': -2.8},
            'continuous': {'mean_luma_high': 2.4, 'mean_sat': 1.8, 'symmetry_score': 1.2},
        },
        'slots': [
            {
                'name': 'spellout_hits', 'count': (4, 6, 10), 'min_dur_s': 0.25, 'allow_photo': True,
                'prefer': {
                    'subjects': {'architecture': 2.0, 'detail_texture': 2.0, 'food_coffee': 1.6, 'water_beach': 1.4},
                    'lighting': {'bright_sun': 2.2, 'golden_hour': 2.0},
                    'continuous': {'mean_luma_high': 1.8},
                },
                'avoid': {'lighting': {'night_neon': 3.0, 'night_warm': 2.0}},
                'diversify': True,
            },
            {
                'name': 'exhale_hero', 'count': (1, 1, 1), 'min_dur_s': 3.0, 'allow_photo': False,
                'prefer': {
                    'framing': {'wide': 3.2}, 'camera': {'slow_pan': 2.6, 'locked_off': 2.4},
                    'subjects': {'scenic': 2.4, 'water_beach': 2.0, 'sunset_golden': 2.2, 'sky_horizon': 2.0},
                    'mood': {'serene': 2.0, 'epic': 1.6},
                },
                'avoid': {'camera': {'whip_pan': 3.5, 'handheld': 2.0}, 'mood': {'chaotic': 3.5}},
            },
            {
                'name': 'body_rhythm', 'count': (4, 8, 13), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {
                    'audio_tags': {'clean_waves': 1.4, 'clean_birds': 1.4, 'clean_water': 1.2},
                    'lighting': {'bright_sun': 1.4, 'golden_hour': 1.8},
                },
                'avoid': {'mood': {'chaotic': 2.5}},
                'diversify': True,
            },
            {
                'name': 'dusk_closer', 'count': (1, 2, 3), 'min_dur_s': 1.2, 'allow_photo': True,
                'prefer': {
                    'lighting': {'dusk_blue': 3.6, 'golden_hour': 2.8, 'night_warm': 2.8, 'backlit_silhouette': 2.2},
                    'subjects': {'sunset_golden': 3.2, 'silhouette': 2.4, 'sky_horizon': 1.8},
                    'continuous': {'mean_luma_low': 2.6},
                },
                'avoid': {'lighting': {'bright_sun': 3.0}},
            },
        ],
    },
    'aperture_split': {
        'photo_ratio': (0.0, 0.10, 0.25),
        'target_count': (9, 15, 24),
        'pool_fraction': (0.42, 0.55, 0.68),
        'sort_mode': 'arc',
        'min_score_threshold': 1.6,
        'signals_only_threshold': 0.2,
        'quality_step': 1.4,
        'low_quality_penalty': 2.2,
        'diversity_weight': 1.10,
        'base_weights': {
            'subjects': {
                'architecture': 3.8, 'city_street': 3.6, 'transit_pov': 3.2,
                'detail_texture': 2.4, 'scenic': 1.6, 'rain_reflection': 1.8,
                'selfie_05x': -3.6, 'food_coffee': -1.8, 'wildlife': -1.4,
                'action_jump': -1.2, 'friends_group': -0.8,
            },
            'mood': {
                'minimal': 3.4, 'cinematic': 2.8, 'moody': 1.4, 'serene': 1.2,
                'playful': -2.8, 'chaotic': -3.2, 'romantic': -1.0,
            },
            'framing': {
                'over_shoulder': 2.6, 'pov': 2.0, 'wide': 1.8, 'detail': 1.8,
                'flatlay': -2.6, 'closeup': -0.6,
            },
            'camera': {
                'tracking': 2.8, 'slow_pan': 2.4, 'locked_off': 1.6, 'drone': 1.2,
                'whip_pan': -2.0, 'still': -0.6,
            },
            'lighting': {
                'overcast': 2.8, 'harsh_shadow': 2.6, 'dusk_blue': 2.4,
                'backlit_silhouette': 1.6, 'night_warm': 0.8,
                'bright_sun': -1.0, 'indoor_flat': -2.4, 'golden_hour': -0.4,
            },
            'audio_tags': {'room_tone': 1.4, 'clean_breeze': 1.0, 'laugh': -1.0},
            'orientation': {'portrait': 1.4, 'landscape': 0.6, 'square': 0.2},
            'media_type': {'video': 2.0, 'photo': -1.2},
            'brightness_bucket': {'dusk_moody': 2.2, 'day': 1.2, 'night': 0.4, 'bright_vivid': -2.2},
            'motion_bucket': {'gentle': 2.2, 'locked_off': 1.6, 'handheld': 0.4, 'still': -1.0, 'high_action': -2.0},
            'continuous': {'symmetry_score': 3.2, 'contrast_span': 2.6, 'mean_sat': -1.8},
        },
        'slots': [
            {
                'name': 'opener_hero', 'count': (1, 1, 1), 'min_dur_s': 2.0, 'allow_photo': False,
                'prefer': {
                    'framing': {'wide': 2.8, 'over_shoulder': 2.0},
                    'subjects': {'architecture': 2.8, 'city_street': 2.6, 'scenic': 2.0},
                    'camera': {'slow_pan': 2.2, 'tracking': 2.0, 'locked_off': 1.8},
                },
                'avoid': {'camera': {'whip_pan': 3.0}, 'mood': {'chaotic': 3.0}},
            },
            {
                'name': 'bento_bridges', 'count': (2, 4, 6), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {
                    'subjects': {'architecture': 2.0, 'transit_pov': 2.0, 'detail_texture': 1.8, 'city_street': 1.8},
                    'continuous': {'contrast_span': 2.0, 'symmetry_score': 2.0},
                },
                'avoid': {'framing': {'flatlay': 2.5}},
                'diversify': True,
            },
            {
                'name': 'body_cuts', 'count': (4, 8, 14), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {'camera': {'tracking': 1.4, 'slow_pan': 1.2}, 'mood': {'minimal': 1.4, 'cinematic': 1.2}},
                'avoid': {'mood': {'chaotic': 2.5}},
                'diversify': True,
            },
            {
                'name': 'closing_walkoff', 'count': (1, 2, 3), 'min_dur_s': 1.4, 'allow_photo': False,
                'prefer': {
                    'framing': {'over_shoulder': 3.2, 'wide': 2.0},
                    'subjects': {'transit_pov': 2.4, 'city_street': 2.0, 'silhouette': 2.0},
                    'camera': {'tracking': 2.4, 'slow_pan': 1.6},
                },
                'avoid': {'camera': {'whip_pan': 3.0}},
            },
        ],
    },
    'cinema_grid': {
        'photo_ratio': (0.0, 0.10, 0.25),
        'target_count': (12, 20, 32),
        'pool_fraction': (0.50, 0.64, 0.78),
        'sort_mode': 'energy_hourglass',
        'min_score_threshold': 0.8,
        'signals_only_threshold': -0.2,
        'quality_step': 1.6,
        'low_quality_penalty': 2.8,
        'diversity_weight': 0.90,
        'base_weights': {
            'subjects': {
                'water_beach': 3.2, 'mountains': 3.6, 'nature_falls': 3.4,
                'scenic': 2.6, 'action_jump': 3.2, 'transit_pov': 2.8,
                'sky_horizon': 2.0, 'city_street': 1.8, 'sunset_golden': 1.2,
                'food_coffee': -3.4, 'selfie_05x': -3.6, 'interior_cozy': -3.0,
                'portrait_solo': -2.0,
            },
            'mood': {
                'epic': 3.6, 'cinematic': 2.8, 'high_energy': 2.8, 'joyful': 0.8,
                'chaotic': -1.0, 'playful': -2.0, 'romantic': -2.4, 'nostalgic': -2.2,
            },
            'framing': {'wide': 2.6, 'pov': 1.8, 'medium': 0.8, 'flatlay': -3.2, 'closeup': -0.8},
            'camera': {
                'drone': 3.4, 'tracking': 2.8, 'handheld': 1.8, 'slow_pan': 1.6,
                'still': -1.4, 'whip_pan': 0.4,
            },
            'lighting': {
                'bright_sun': 2.2, 'golden_hour': 2.2, 'overcast': 1.2,
                'dusk_blue': 1.4, 'harsh_shadow': 1.2,
                'indoor_flat': -3.6, 'night_neon': -1.0,
            },
            'audio_tags': {'clean_waves': 0.8, 'clean_water': 0.8, 'chatter': -0.6},
            'orientation': {'portrait': 1.0, 'landscape': 1.0, 'square': -0.4},
            'media_type': {'video': 2.6, 'photo': -1.6},
            'brightness_bucket': {'day': 2.0, 'bright_vivid': 1.8, 'dusk_moody': 1.0, 'night': -1.6},
            'motion_bucket': {'handheld': 2.2, 'gentle': 2.0, 'high_action': 1.8, 'locked_off': 0.2, 'still': -1.8},
            'continuous': {'contrast_span': 3.0, 'motion_score': 2.0, 'mean_sat': 1.0},
        },
        'slots': [
            {
                'name': 'hook_open', 'count': (2, 3, 4), 'min_dur_s': 1.0, 'allow_photo': False,
                'prefer': {
                    'framing': {'wide': 2.4}, 'subjects': {'scenic': 2.2, 'water_beach': 2.0, 'mountains': 2.2},
                    'camera': {'drone': 2.4, 'slow_pan': 2.0},
                },
                'avoid': {'mood': {'chaotic': 2.5}},
            },
            {
                'name': 'grid_bridge_pair', 'count': (2, 2, 2), 'min_dur_s': 0.8, 'min_fps': 20.0, 'allow_photo': False,
                'prefer': {
                    'framing': {'wide': 2.2}, 'continuous': {'contrast_span': 2.8},
                    'subjects': {'water_beach': 2.0, 'nature_falls': 2.0, 'scenic': 1.8},
                },
                'avoid': {'lighting': {'indoor_flat': 3.0}},
                'diversify': True,
            },
            {
                'name': 'predrop_burst', 'count': (4, 7, 12), 'min_dur_s': 0.3, 'min_fps': 20.0, 'allow_photo': True,
                'prefer': {
                    'mood': {'high_energy': 2.4, 'epic': 1.8},
                    'subjects': {'action_jump': 2.6, 'transit_pov': 2.0},
                    'continuous': {'motion_score': 3.0},
                },
                'avoid': {'mood': {'serene': 2.2}},
                'diversify': True,
            },
            {
                'name': 'payoff_heroes', 'count': (3, 6, 10), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {
                    'mood': {'epic': 2.6, 'cinematic': 2.4},
                    'subjects': {'nature_falls': 2.2, 'mountains': 2.2, 'water_beach': 2.0, 'action_jump': 1.8},
                },
                'avoid': {'lighting': {'indoor_flat': 3.0}},
                'diversify': True,
            },
            {
                'name': 'sunset_hold', 'count': (1, 2, 3), 'min_dur_s': 1.2, 'allow_photo': True,
                'prefer': {
                    'lighting': {'golden_hour': 3.4, 'dusk_blue': 2.4, 'backlit_silhouette': 2.0},
                    'subjects': {'sunset_golden': 3.6, 'sky_horizon': 2.4, 'silhouette': 2.0},
                    'mood': {'serene': 2.0, 'epic': 1.6},
                },
                'avoid': {'mood': {'chaotic': 3.0}},
            },
        ],
    },
    'print_toss': {
        'photo_ratio': (0.35, 0.70, 0.95),
        'target_count': (12, 22, 40),
        'pool_fraction': (0.60, 0.74, 0.95),
        'sort_mode': 'contrast_alternate',
        'min_score_threshold': -1.0,
        'signals_only_threshold': -1.5,
        'quality_step': 1.1,
        'low_quality_penalty': 1.6,
        'diversity_weight': 1.35,
        'base_weights': {
            'subjects': {
                'food_coffee': 3.4, 'friends_group': 3.2, 'portrait_solo': 2.8,
                'detail_texture': 2.6, 'interior_cozy': 2.4, 'selfie_05x': 2.0,
                'architecture': 1.4, 'water_beach': 1.2, 'scenic': 1.0,
                'neon_lights': -1.8, 'action_jump': -1.6, 'transit_pov': -1.2,
            },
            'mood': {
                'candid': 3.2, 'nostalgic': 2.8, 'joyful': 2.6, 'playful': 2.4,
                'romantic': 1.4, 'moody': -2.0, 'chaotic': -1.4, 'epic': -1.0,
            },
            'framing': {'flatlay': 3.4, 'closeup': 2.4, 'detail': 2.4, 'medium': 1.6, 'pov': -1.0},
            'camera': {'still': 3.6, 'locked_off': 0.8, 'handheld': 0.2, 'whip_pan': -3.4, 'drone': -2.4},
            'lighting': {
                'bright_sun': 2.0, 'golden_hour': 2.2, 'indoor_warm': 2.2,
                'overcast': 1.0, 'night_warm': 1.0,
                'night_neon': -2.8, 'dusk_blue': -0.8,
            },
            'audio_tags': {'laugh': 0.8, 'silent': 0.4},
            'orientation': {'square': 1.8, 'landscape': 1.2, 'portrait': 0.4},
            'media_type': {'photo': 4.8, 'video': -0.8},
            'brightness_bucket': {'bright_vivid': 1.8, 'day': 1.6, 'dusk_moody': 0.2, 'night': -2.2},
            'motion_bucket': {'still': 3.8, 'locked_off': 0.8, 'gentle': 0.4, 'handheld': -0.8, 'high_action': -3.0},
            'continuous': {'mean_luma_high': 1.6, 'mean_sat': 1.0, 'motion_score': -2.2},
        },
        'slots': [
            {
                'name': 'pass1_base', 'count': (5, 10, 18), 'min_dur_s': 0.1, 'allow_photo': True,
                'prefer': {
                    'media_type': {'photo': 2.2}, 'framing': {'wide': 1.6, 'flatlay': 1.6, 'medium': 1.2},
                    'subjects': {'scenic': 1.4, 'architecture': 1.4, 'food_coffee': 1.4, 'water_beach': 1.2},
                },
                'avoid': {'camera': {'whip_pan': 2.5}},
                'diversify': True,
            },
            {
                'name': 'pass2_overlap', 'count': (6, 12, 20), 'min_dur_s': 0.1, 'allow_photo': True,
                'prefer': {
                    'media_type': {'photo': 2.4}, 'framing': {'closeup': 2.0, 'detail': 2.0, 'flatlay': 1.8},
                    'subjects': {'friends_group': 2.0, 'portrait_solo': 2.0, 'selfie_05x': 1.6, 'food_coffee': 1.6},
                },
                'avoid': {'camera': {'whip_pan': 2.5}},
                'diversify': True,
            },
            {
                'name': 'living_hero', 'count': (1, 2, 2), 'min_dur_s': 1.5, 'allow_photo': False,
                'prefer': {
                    'mood': {'joyful': 2.6, 'candid': 2.4, 'nostalgic': 2.0},
                    'subjects': {'friends_group': 2.6, 'portrait_solo': 2.2, 'water_beach': 1.4},
                    'camera': {'locked_off': 1.6, 'slow_pan': 1.4, 'handheld': 1.0},
                },
                'avoid': {'camera': {'whip_pan': 3.5}, 'mood': {'chaotic': 2.5}},
            },
        ],
    },
    'horizon_invert': {
        'photo_ratio': (0.0, 0.08, 0.25),
        'target_count': (8, 9, 18),
        'pool_fraction': (0.40, 0.46, 0.68),
        'sort_mode': 'arc',
        'min_score_threshold': 4.8,
        'signals_only_threshold': 1.0,
        'quality_step': 1.4,
        'low_quality_penalty': 2.2,
        'diversity_weight': 0.55,
        'base_weights': {
            'subjects': {
                'scenic': 4.0, 'sky_horizon': 4.4, 'water_beach': 3.4,
                'mountains': 4.0, 'nature_falls': 3.2, 'silhouette': 2.6,
                'sunset_golden': 2.2, 'architecture': 0.4,
                'selfie_05x': -5.0, 'food_coffee': -4.6, 'interior_cozy': -4.2,
                'nightlife_street': -4.0, 'portrait_solo': -2.8, 'friends_group': -1.4,
                'detail_texture': -2.0,
            },
            'mood': {
                'epic': 4.8, 'cinematic': 3.2, 'serene': 2.6, 'minimal': 1.8, 'moody': 1.0,
                'chaotic': -4.2, 'playful': -4.0, 'candid': -2.4, 'nostalgic': -0.8,
            },
            'framing': {
                'wide': 5.2, 'over_shoulder': 1.2,
                'closeup': -4.8, 'flatlay': -4.8, 'detail': -3.4, 'pov': 0.4, 'medium': -0.4,
            },
            'camera': {
                'drone': 3.8, 'slow_pan': 3.2, 'locked_off': 2.6, 'tracking': 1.2,
                'whip_pan': -4.2, 'handheld': -2.2, 'still': -0.8,
            },
            'lighting': {
                'dusk_blue': 3.2, 'golden_hour': 3.0, 'backlit_silhouette': 2.8,
                'overcast': 1.8, 'bright_sun': 0.6,
                'indoor_flat': -4.5, 'indoor_warm': -2.8, 'night_neon': -2.6,
            },
            'audio_tags': {'clean_waves': 1.6, 'clean_breeze': 1.4, 'chatter': -1.2, 'laugh': -1.2},
            'orientation': {'landscape': 2.8, 'square': 0.8, 'portrait': -0.8},
            'media_type': {'video': 2.8, 'photo': -1.8},
            'brightness_bucket': {'dusk_moody': 2.4, 'day': 1.2, 'night': -0.4, 'bright_vivid': -1.2},
            'motion_bucket': {'locked_off': 2.4, 'gentle': 2.4, 'still': -1.2, 'handheld': -1.8, 'high_action': -2.8},
            'continuous': {'symmetry_score': 2.4, 'contrast_span': 2.2, 'mean_sat': -1.2, 'mean_luma_low': 1.2},
        },
        'slots': [
            {
                'name': 'establishing_opener', 'count': (1, 1, 1), 'min_dur_s': 3.0, 'allow_photo': False,
                'prefer': {
                    'framing': {'wide': 4.0}, 'camera': {'locked_off': 3.0, 'slow_pan': 3.0, 'drone': 3.0},
                    'subjects': {'sky_horizon': 3.2, 'scenic': 3.0, 'water_beach': 2.8, 'mountains': 2.8},
                    'orientation': {'landscape': 2.4},
                },
                'avoid': {'camera': {'whip_pan': 4.0, 'handheld': 3.0}, 'framing': {'closeup': 4.0}},
            },
            {
                'name': 'anthem_montage', 'count': (6, 10, 17), 'min_dur_s': 0.75, 'allow_photo': True,
                'prefer': {
                    'mood': {'epic': 2.6, 'cinematic': 2.2},
                    'framing': {'wide': 2.4},
                    'subjects': {'water_beach': 2.0, 'mountains': 2.0, 'nature_falls': 2.0, 'scenic': 2.0},
                },
                'avoid': {'framing': {'closeup': 3.0, 'flatlay': 3.5}},
                'diversify': True,
            },
            {
                'name': 'reprise_closer', 'count': (1, 2, 2), 'min_dur_s': 1.8, 'allow_photo': False,
                'prefer': {
                    'subjects': {'silhouette': 3.2, 'sunset_golden': 3.0, 'sky_horizon': 2.6},
                    'lighting': {'dusk_blue': 3.0, 'backlit_silhouette': 2.8, 'golden_hour': 2.4},
                    'mood': {'serene': 2.6, 'epic': 1.8},
                    'camera': {'locked_off': 2.2, 'slow_pan': 2.0},
                },
                'avoid': {'mood': {'chaotic': 3.5}},
            },
        ],
    },
    'rewind_capsule': {
        'photo_ratio': (0.15, 0.38, 0.65),
        'target_count': (16, 36, 60),
        'pool_fraction': (0.72, 0.88, 1.00),
        'sort_mode': 'chronological',
        'min_score_threshold': -2.0,
        'signals_only_threshold': -2.5,
        'quality_step': 1.0,
        'low_quality_penalty': 1.4,
        'diversity_weight': 1.25,
        'base_weights': {
            'subjects': {
                'friends_group': 2.6, 'water_beach': 2.0, 'city_street': 2.0,
                'food_coffee': 2.0, 'transit_pov': 2.0, 'scenic': 1.8,
                'selfie_05x': 1.8, 'portrait_solo': 1.6, 'nightlife_street': 1.6,
                'sunset_golden': 1.8, 'action_jump': 1.4, 'detail_texture': 0.8,
            },
            'mood': {
                'joyful': 2.6, 'nostalgic': 2.6, 'candid': 2.4, 'playful': 2.0,
                'high_energy': 1.6, 'chaotic': 0.8, 'moody': -1.2, 'minimal': -0.8,
            },
            'framing': {'medium': 1.0, 'wide': 1.0, 'pov': 1.0, 'flatlay': 1.0, 'closeup': 0.8},
            'camera': {'handheld': 1.2, 'still': 1.2, 'tracking': 1.0, 'slow_pan': 0.8, 'locked_off': 0.6},
            'lighting': {
                'bright_sun': 1.8, 'golden_hour': 2.0, 'night_warm': 1.4,
                'indoor_warm': 1.2, 'night_neon': 0.8, 'indoor_flat': -1.4,
            },
            'audio_tags': {'laugh': 1.2, 'quote_hook': 1.0, 'live_music': 0.8},
            'orientation': {'portrait': 1.0, 'square': 0.8, 'landscape': 0.4},
            'media_type': {'photo': 1.6, 'video': 0.6},
            'brightness_bucket': {'bright_vivid': 1.6, 'day': 1.4, 'dusk_moody': 0.6, 'night': 0.0},
            'motion_bucket': {'still': 1.4, 'handheld': 1.2, 'gentle': 1.0, 'high_action': 0.8, 'locked_off': 0.4},
            'continuous': {'mean_sat': 2.2, 'mean_luma_high': 1.0},
        },
        'slots': [
            {
                'name': 'rewind_source_pool', 'count': (4, 10, 18), 'min_dur_s': 0.15, 'allow_photo': True,
                'prefer': {'continuous': {'mean_sat': 1.8, 'contrast_span': 1.4}},
                'avoid': {'lighting': {'indoor_flat': 1.5}},
                'diversify': True,
            },
            {
                'name': 'bridge_openers', 'count': (4, 7, 10), 'min_dur_s': 0.3, 'allow_photo': True,
                'prefer': {
                    'mood': {'joyful': 2.0, 'high_energy': 1.6, 'nostalgic': 1.6},
                    'lighting': {'bright_sun': 1.8, 'golden_hour': 1.8},
                    'continuous': {'mean_sat': 2.2},
                },
                'avoid': {'lighting': {'indoor_flat': 2.0}},
                'diversify': True,
            },
            {
                'name': 'capsule_main', 'count': (6, 17, 30), 'min_dur_s': 0.25, 'allow_photo': True,
                'prefer': {'mood': {'candid': 1.4, 'joyful': 1.4, 'nostalgic': 1.4}},
                'diversify': True,
            },
            {
                'name': 'ritardando_pair', 'count': (2, 2, 2), 'min_dur_s': 1.4, 'allow_photo': True,
                'prefer': {
                    'mood': {'nostalgic': 3.0, 'serene': 2.6, 'romantic': 2.0},
                    'subjects': {'sunset_golden': 2.8, 'friends_group': 2.4, 'silhouette': 2.0},
                    'lighting': {'golden_hour': 2.8, 'dusk_blue': 2.2, 'night_warm': 1.8},
                },
                'avoid': {'mood': {'chaotic': 3.0}},
            },
        ],
    },
    'closing_credits': {
        'photo_ratio': (0.0, 0.12, 0.30),
        'target_count': (10, 18, 28),
        'pool_fraction': (0.50, 0.64, 0.78),
        'sort_mode': 'chronological',
        'min_score_threshold': 0.6,
        'signals_only_threshold': -0.3,
        'quality_step': 1.3,
        'low_quality_penalty': 1.8,
        'diversity_weight': 0.95,
        'base_weights': {
            'subjects': {
                'friends_group': 3.4, 'scenic': 2.4, 'nightlife_street': 2.4,
                'water_beach': 2.2, 'city_street': 2.2, 'sunset_golden': 2.4,
                'interior_cozy': 1.8, 'food_coffee': 1.2, 'portrait_solo': 1.2,
                'detail_texture': -1.4, 'selfie_05x': -1.0,
            },
            'mood': {
                'joyful': 3.0, 'nostalgic': 3.0, 'cinematic': 2.2, 'romantic': 1.8,
                'candid': 1.8, 'minimal': -1.8, 'chaotic': -1.6,
            },
            'framing': {'wide': 2.4, 'medium': 2.0, 'over_shoulder': 1.2, 'flatlay': -2.2, 'detail': -1.8},
            'camera': {'slow_pan': 2.0, 'handheld': 1.4, 'locked_off': 1.4, 'tracking': 1.2, 'whip_pan': -2.4},
            'lighting': {
                'golden_hour': 2.8, 'night_warm': 2.8, 'indoor_warm': 2.4,
                'dusk_blue': 1.8, 'bright_sun': 1.0, 'night_neon': 1.0,
                'indoor_flat': -2.4, 'overcast': -1.2,
            },
            'audio_tags': {'live_music': 2.2, 'laugh': 2.0, 'chatter': 0.6, 'wind_noise': -1.0},
            'orientation': {'portrait': 1.2, 'landscape': 0.8, 'square': 0.2},
            'media_type': {'video': 2.0, 'photo': -0.8},
            'brightness_bucket': {'dusk_moody': 1.8, 'day': 1.2, 'night': 1.0, 'bright_vivid': 0.2},
            'motion_bucket': {'gentle': 2.0, 'handheld': 1.6, 'locked_off': 1.2, 'still': -0.8, 'high_action': -1.2},
            'continuous': {'mean_sat': 1.2, 'audio_dynamic_db': 1.8, 'mean_luma_low': 0.8},
        },
        'slots': [
            {
                'name': 'opener_slate', 'count': (1, 1, 1), 'min_dur_s': 2.0, 'allow_photo': False,
                'prefer': {
                    'camera': {'slow_pan': 2.8, 'locked_off': 2.6},
                    'framing': {'wide': 2.6},
                    'mood': {'cinematic': 2.4, 'nostalgic': 2.0, 'serene': 1.8},
                    'subjects': {'scenic': 2.2, 'city_street': 2.0, 'water_beach': 1.8},
                },
                'avoid': {'camera': {'whip_pan': 3.5}, 'mood': {'chaotic': 3.0}},
            },
            {
                'name': 'montage_main', 'count': (8, 15, 25), 'min_dur_s': 0.6, 'allow_photo': True,
                'prefer': {
                    'subjects': {'friends_group': 2.0, 'nightlife_street': 1.6, 'scenic': 1.4, 'sunset_golden': 1.4},
                    'mood': {'joyful': 1.8, 'nostalgic': 1.8, 'candid': 1.4},
                },
                'avoid': {'mood': {'chaotic': 2.5}},
                'diversify': True,
            },
            {
                'name': 'closing_button', 'count': (1, 2, 2), 'min_dur_s': 1.2, 'allow_photo': True,
                'prefer': {
                    'mood': {'joyful': 3.0, 'nostalgic': 2.6, 'playful': 1.8},
                    'subjects': {'friends_group': 3.0, 'portrait_solo': 2.2, 'sunset_golden': 2.2},
                    'audio_tags': {'laugh': 2.4, 'live_music': 1.6},
                    'lighting': {'night_warm': 2.2, 'golden_hour': 2.2},
                },
                'avoid': {'mood': {'minimal': 2.0}},
            },
        ],
    },
    'epilogue_roll': {
        'photo_ratio': (0.15, 0.38, 0.60),
        'target_count': (9, 16, 24),
        'pool_fraction': (0.45, 0.58, 0.72),
        'sort_mode': 'arc',
        'min_score_threshold': 1.4,
        'signals_only_threshold': 0.0,
        'quality_step': 1.3,
        'low_quality_penalty': 2.0,
        'diversity_weight': 0.80,
        'base_weights': {
            'subjects': {
                'portrait_solo': 3.4, 'friends_group': 3.0, 'interior_cozy': 3.2,
                'sunset_golden': 3.0, 'silhouette': 2.8, 'detail_texture': 2.4,
                'food_coffee': 1.8, 'scenic': 1.6, 'water_beach': 1.0,
                'action_jump': -3.6, 'neon_lights': -2.8, 'selfie_05x': -2.4,
                'transit_pov': -1.4, 'nightlife_street': -1.2,
            },
            'mood': {
                'romantic': 3.6, 'nostalgic': 3.6, 'serene': 3.0, 'candid': 2.2,
                'moody': 1.4, 'chaotic': -4.2, 'high_energy': -3.4, 'playful': -1.4,
            },
            'framing': {'closeup': 2.6, 'medium': 2.4, 'detail': 2.0, 'wide': 1.2, 'pov': -1.8},
            'camera': {
                'locked_off': 2.4, 'still': 2.4, 'slow_pan': 2.2, 'handheld': -0.8,
                'whip_pan': -4.0, 'tracking': -1.0, 'drone': -1.0,
            },
            'lighting': {
                'golden_hour': 3.4, 'indoor_warm': 3.4, 'night_warm': 2.8,
                'backlit_silhouette': 2.8, 'dusk_blue': 2.4, 'overcast': 0.8,
                'bright_sun': -2.0, 'night_neon': -3.2, 'indoor_flat': -2.8,
            },
            'audio_tags': {'room_tone': 1.4, 'clean_waves': 1.2, 'clean_birds': 1.0, 'motor_noise': -1.6},
            'orientation': {'landscape': 2.2, 'square': 1.2, 'portrait': -0.6},
            'media_type': {'photo': 2.0, 'video': 0.2},
            'brightness_bucket': {'dusk_moody': 2.8, 'day': 0.6, 'night': 0.8, 'bright_vivid': -3.2},
            'motion_bucket': {'still': 2.6, 'locked_off': 2.2, 'gentle': 1.6, 'handheld': -1.4, 'high_action': -3.8},
            'continuous': {'mean_luma_low': 2.8, 'mean_luma_high': -2.6, 'motion_score': -2.4},
        },
        'slots': [
            {
                'name': 'opener_hero', 'count': (1, 1, 1), 'min_dur_s': 1.8, 'allow_photo': False,
                'prefer': {
                    'mood': {'nostalgic': 2.6, 'romantic': 2.6, 'serene': 2.2},
                    'framing': {'wide': 2.0, 'medium': 2.0},
                    'subjects': {'sunset_golden': 2.6, 'scenic': 2.0, 'friends_group': 2.0},
                    'camera': {'slow_pan': 2.2, 'locked_off': 2.0},
                },
                'avoid': {'mood': {'chaotic': 3.5}, 'camera': {'whip_pan': 3.5}},
            },
            {
                'name': 'inset_montage', 'count': (7, 13, 21), 'min_dur_s': 0.4, 'allow_photo': True,
                'prefer': {
                    'orientation': {'landscape': 1.8, 'square': 1.0},
                    'subjects': {'portrait_solo': 2.0, 'friends_group': 2.0, 'interior_cozy': 2.0, 'detail_texture': 1.6},
                    'mood': {'nostalgic': 2.0, 'romantic': 1.8, 'serene': 1.6},
                },
                'avoid': {'mood': {'high_energy': 3.0, 'chaotic': 3.5}},
                'diversify': True,
            },
            {
                'name': 'mono_epilogue', 'count': (1, 2, 2), 'min_dur_s': 1.4, 'allow_photo': True,
                'prefer': {
                    'subjects': {'silhouette': 3.8, 'portrait_solo': 3.0, 'sunset_golden': 2.4},
                    'lighting': {'backlit_silhouette': 3.4, 'dusk_blue': 2.8, 'night_warm': 2.2},
                    'mood': {'serene': 2.8, 'nostalgic': 2.4, 'romantic': 2.2},
                    'continuous': {'contrast_span': 2.4},
                },
                'avoid': {'mood': {'playful': 2.5, 'chaotic': 3.5}},
            },
        ],
    },
    'stencil_slice': {
        'photo_ratio': (0.0, 0.08, 0.20),
        'target_count': (8, 10, 22),
        'pool_fraction': (0.42, 0.48, 0.70),
        'sort_mode': 'energy_asc',
        'min_score_threshold': 3.6,
        'signals_only_threshold': 0.8,
        'quality_step': 1.3,
        'low_quality_penalty': 2.0,
        'diversity_weight': 0.70,
        'base_weights': {
            'subjects': {
                'action_jump': 4.4, 'nightlife_street': 4.2, 'neon_lights': 4.0,
                'transit_pov': 3.8, 'city_street': 3.0, 'architecture': 1.4,
                'nature_falls': 2.0, 'rain_reflection': 2.4, 'water_beach': 0.8,
                'food_coffee': -4.2, 'interior_cozy': -3.8, 'detail_texture': -2.4,
                'wildlife': -2.2, 'selfie_05x': -3.0, 'sunset_golden': -1.8,
            },
            'mood': {
                'high_energy': 4.4, 'epic': 3.4, 'chaotic': 3.2, 'moody': 2.8,
                'serene': -4.4, 'minimal': -2.4, 'romantic': -3.8,
                'nostalgic': -2.6, 'playful': -1.8,
            },
            'framing': {'pov': 2.6, 'wide': 1.8, 'medium': 1.0, 'flatlay': -4.2, 'detail': -2.4},
            'camera': {
                'tracking': 3.4, 'whip_pan': 3.2, 'handheld': 2.8, 'drone': 1.8,
                'still': -3.2, 'locked_off': -2.8, 'slow_pan': -1.0,
            },
            'lighting': {
                'night_neon': 3.4, 'night_warm': 2.4, 'harsh_shadow': 2.8,
                'bright_sun': 1.4, 'backlit_silhouette': 1.6,
                'overcast': -2.8, 'indoor_flat': -4.0, 'indoor_warm': -1.2,
            },
            'audio_tags': {'live_music': 1.6, 'laugh': 1.0, 'clean_birds': -1.2, 'room_tone': -1.2},
            'orientation': {'square': 1.4, 'portrait': 1.0, 'landscape': 0.6},
            'media_type': {'video': 2.8, 'photo': -2.0},
            'brightness_bucket': {'night': 2.2, 'dusk_moody': 1.4, 'bright_vivid': 1.2, 'day': -0.8},
            'motion_bucket': {'high_action': 4.2, 'handheld': 2.8, 'gentle': -0.4, 'locked_off': -3.0, 'still': -3.6},
            'continuous': {'motion_score': 4.6, 'contrast_span': 4.2, 'mean_sat': 2.2},
        },
        'slots': [
            {
                'name': 'knockout_opener', 'count': (1, 1, 1), 'min_dur_s': 1.5, 'allow_photo': False,
                'prefer': {
                    'mood': {'high_energy': 3.0, 'epic': 2.8},
                    'continuous': {'contrast_span': 3.4, 'mean_sat': 2.4, 'motion_score': 2.4},
                    'subjects': {'water_beach': 2.4, 'neon_lights': 2.4, 'action_jump': 2.6, 'city_street': 2.0},
                },
                'avoid': {'mood': {'serene': 3.5}, 'lighting': {'indoor_flat': 3.5}},
            },
            {
                'name': 'curtain_build', 'count': (2, 3, 5), 'min_dur_s': 0.4, 'allow_photo': True,
                'prefer': {
                    'subjects': {'transit_pov': 2.4, 'city_street': 2.0, 'nightlife_street': 2.0},
                    'continuous': {'motion_score': 2.2, 'contrast_span': 2.0},
                },
                'avoid': {'mood': {'serene': 3.0}},
                'diversify': True,
            },
            {
                'name': 'slice_drop_hits', 'count': (5, 9, 15), 'min_dur_s': 0.5, 'allow_photo': False,
                'prefer': {
                    'subjects': {'action_jump': 3.0, 'nightlife_street': 2.8, 'neon_lights': 2.6, 'water_beach': 2.2},
                    'camera': {'tracking': 2.4, 'whip_pan': 2.4, 'handheld': 2.0},
                    'continuous': {'motion_score': 3.4, 'contrast_span': 2.8},
                },
                'avoid': {'camera': {'locked_off': 3.0}, 'mood': {'serene': 3.5}},
                'diversify': True,
            },
            {
                'name': 'erode_closer', 'count': (1, 2, 3), 'min_dur_s': 1.5, 'allow_photo': False,
                'prefer': {
                    'subjects': {'neon_lights': 3.0, 'silhouette': 2.8, 'nightlife_street': 2.4},
                    'lighting': {'night_neon': 3.2, 'backlit_silhouette': 2.8, 'night_warm': 2.2, 'harsh_shadow': 2.2},
                    'continuous': {'contrast_span': 3.6, 'mean_luma_low': 2.2},
                },
                'avoid': {'lighting': {'overcast': 3.0, 'indoor_flat': 3.5}},
            },
        ],
    },
    'comic_freeze': {
        'photo_ratio': (0.0, 0.25, 0.55),
        'target_count': (9, 14, 24),
        'pool_fraction': (0.48, 0.62, 0.78),
        'sort_mode': 'arc',
        'min_score_threshold': 2.8,
        'signals_only_threshold': 0.7,
        'quality_step': 1.8,
        'low_quality_penalty': 3.4,
        'diversity_weight': 0.72,
        'base_weights': {
            'subjects': {
                'action_jump': 4.4, 'friends_group': 4.0, 'water_beach': 3.2,
                'nightlife_street': 3.0, 'neon_lights': 2.8, 'selfie_05x': 2.6,
                'portrait_solo': 2.2, 'city_street': 2.2, 'wildlife': 2.0,
                'transit_pov': 1.4, 'nature_falls': 1.6, 'architecture': 1.0,
                'detail_texture': -3.6, 'interior_cozy': -3.2, 'food_coffee': -2.2,
                'silhouette': -2.4, 'sky_horizon': -1.6,
            },
            'mood': {
                'playful': 4.2, 'joyful': 3.6, 'high_energy': 3.6, 'chaotic': 2.8,
                'epic': 2.6, 'candid': 1.8,
                'serene': -4.0, 'minimal': -3.4, 'moody': -2.2, 'nostalgic': -1.8,
                'romantic': -2.0,
            },
            'framing': {
                'medium': 2.4, 'wide': 1.8, 'pov': 2.0, 'closeup': 1.4,
                'flatlay': -3.4, 'detail': -3.0,
            },
            'camera': {
                'handheld': 2.6, 'tracking': 2.8, 'whip_pan': 2.2, 'drone': 1.6,
                'still': 1.2, 'locked_off': -2.0, 'slow_pan': -1.0,
            },
            'lighting': {
                'bright_sun': 3.0, 'night_neon': 2.8, 'harsh_shadow': 2.0,
                'golden_hour': 1.6, 'night_warm': 1.2,
                'overcast': -3.4, 'indoor_flat': -3.8, 'dusk_blue': -1.4,
            },
            'audio_tags': {'laugh': 1.8, 'live_music': 1.4, 'quote_hook': 1.2, 'room_tone': -1.4},
            'orientation': {'portrait': 1.6, 'square': 1.0, 'landscape': 0.4},
            'media_type': {'video': 1.4, 'photo': 0.8},
            'brightness_bucket': {'bright_vivid': 3.2, 'night': 1.4, 'day': 1.0, 'dusk_moody': -2.4},
            'motion_bucket': {'high_action': 3.8, 'handheld': 2.4, 'gentle': 0.2, 'still': 0.4, 'locked_off': -2.6},
            'continuous': {'mean_sat': 4.2, 'contrast_span': 3.2, 'motion_score': 2.8, 'mean_luma_low': -2.0},
        },
        'slots': [
            {
                'name': 'cover_freeze', 'count': (1, 1, 1), 'min_dur_s': 0.8, 'allow_photo': True,
                'prefer': {
                    'subjects': {'friends_group': 3.4, 'action_jump': 3.2, 'water_beach': 2.6, 'portrait_solo': 2.4},
                    'mood': {'playful': 3.2, 'joyful': 3.0, 'epic': 2.4},
                    'continuous': {'mean_sat': 3.6, 'contrast_span': 2.8},
                },
                'avoid': {'lighting': {'overcast': 3.5, 'indoor_flat': 4.0}, 'mood': {'serene': 3.5}},
            },
            {
                'name': 'hero_freezes', 'count': (2, 3, 4), 'min_dur_s': 1.2, 'allow_photo': True,
                'prefer': {
                    'subjects': {'action_jump': 3.8, 'friends_group': 3.2, 'water_beach': 2.6, 'nightlife_street': 2.4, 'selfie_05x': 2.4},
                    'mood': {'playful': 3.0, 'high_energy': 3.0, 'joyful': 2.6, 'chaotic': 2.2},
                    'continuous': {'mean_sat': 3.2, 'contrast_span': 2.8, 'motion_score': 2.4},
                },
                'avoid': {'mood': {'serene': 3.5, 'minimal': 3.5}},
                'diversify': True,
            },
            {
                'name': 'action_panels', 'count': (4, 7, 14), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {
                    'subjects': {'action_jump': 2.6, 'water_beach': 2.4, 'city_street': 2.2, 'nightlife_street': 2.4, 'transit_pov': 2.0, 'friends_group': 2.2},
                    'mood': {'high_energy': 2.4, 'playful': 2.4, 'joyful': 2.0, 'chaotic': 2.0},
                    'continuous': {'motion_score': 2.6, 'mean_sat': 2.4},
                },
                'avoid': {'mood': {'serene': 3.2, 'minimal': 3.0}},
                'diversify': True,
            },
            {
                'name': 'spread_trio', 'count': (2, 3, 3), 'min_dur_s': 0.5, 'allow_photo': True,
                'prefer': {
                    'subjects': {'friends_group': 2.6, 'city_street': 2.4, 'neon_lights': 2.4, 'water_beach': 2.2, 'wildlife': 2.0},
                    'continuous': {'mean_sat': 2.8, 'contrast_span': 2.4},
                },
                'avoid': {'lighting': {'indoor_flat': 3.5}},
                'diversify': True,
            },
            {
                'name': 'closer_freeze', 'count': (1, 1, 1), 'min_dur_s': 1.0, 'allow_photo': True,
                'prefer': {
                    'subjects': {'friends_group': 3.4, 'action_jump': 3.2, 'neon_lights': 2.6, 'sunset_golden': 2.2},
                    'mood': {'joyful': 3.2, 'epic': 3.0, 'playful': 2.8},
                    'continuous': {'mean_sat': 3.0, 'contrast_span': 2.6},
                },
                'avoid': {'lighting': {'indoor_flat': 3.5}},
            },
        ],
    },
}


FLASH_COLORS: dict[str, tuple[str, str]] = {
    'warm': ('#FFE2B5', '#FFF6E5'),
    'amber': ('#FFC882', '#FFE9C7'),
    'white': ('#FFFFFF', '#F7F7F7'),
    'cool': ('#CBE4FF', '#F0F7FF'),
    'black': ('#000000', '#000000'),
    'cream': ('#FBFDD5', '#FFFDF0'),
    'burn_amber': ('#F6EB78', '#BF2200'),
    'burn_red': ('#140201', '#BA1403'),
    'light_leak': ('#FF7A2F', '#E8321A'),
    'tape_static': ('#E8ECEF', '#202428'),
    'amber_cream': ('#FFE8C2', '#FFF6E8'),
    'charcoal': ('#111315', '#111315'),
    'espresso': ('#171412', '#171412'),
    'ink_plum': ('#111014', '#111014'),
}


FRAME_TYPES = (
    'none', 'letterbox_4x3', 'letterbox_16x9', 'film_gate_rounded', 'camcorder_hud', 'zine_cream',
    'letterpress_gate', 'viewfinder_split', 'aperture_scope', 'epilogue_matte', 'float_square',
    'filmstrip_35mm', 'neon_scope_169',
)


FRAME_WINDOWS: dict[str, tuple[int, int, int, int, str]] = {
    'frame_4x3': (1080, 810, 0, 555, '#000000'),         # y=555..1364 (555px top/bottom bars)
    'frame_16x9': (1080, 608, 0, 656, '#000000'),        # y=656..1263 (656px top/bottom bars)
    'frame_zine': (968, 890, 56, 470, '#F5F0E6'),        # x=56..1023, y=470..1359 (archival cream matte)
    'frame_epilogue': (960, 640, 60, 410, '#111315'),    # x=60..1019, y=410..1049 (3:2 slate-charcoal matte)
    'frame_square': (1000, 1000, 40, 410, '#0D0C0F'),    # x=40..1039, y=410..1409 (warm-obsidian matte)
    'frame_scope_239': (1080, 452, 0, 734, '#0F1110'),   # y=734..1185 (2.39:1 scope matte)
    'frame_scope_45': (1080, 1350, 0, 285, '#0F1110'),   # y=285..1634 (4:5 scope matte)
    'frame_scope_169': (1080, 608, 0, 656, '#0F1110'),   # y=656..1263 (16:9 scope matte)
}


APERTURE_MODES: tuple[str, ...] = ('2.39', '4:5', '16:9', 'full')


APERTURE_TO_FIT: dict[str, str] = {
    '2.39': 'frame_scope_239',
    '4:5': 'frame_scope_45',
    '16:9': 'frame_scope_169',
    'full': 'cover',
}


HALATION_TINTS = ('warm', 'red')


TITLE_LAYOUTS = (
    'editorial', 'postcard_stack', 'font_cycle', 'stacked_cinema', 'bar_caption', 'micro_center',
    'tape_osd', 'noir_editorial', 'magazine_masthead', 'kinetic_poster', 'neon_glow',
    'spellout_title', 'aperture_opener', 'print_stamp', 'invert_word',
    'rewind_stack', 'film_slate', 'epilogue_header', 'stencil_callout',
    'comic_cover', 'frosted_whisper', 'sticker_pop', 'cinema_sprocket', 'noir_vertical', 'kinetic_echo',
)


CHAPTER_LAYOUTS = (
    'minimal', 'serif_place', 'micro_credit', 'date_stamp', 'zine_caption', 'kinetic_stamp',
    'stencil_callout', 'postage_stamp', 'ff_badge',
    'sticker_pop', 'frosted_whisper', 'noir_vertical', 'kinetic_echo',
)


ENTRY_FX = (
    'none', 'shake_in', 'blur_in', 'whip_v', 'rgb_punch', 'zoom_snap', 'flash_warm', 'negate_spike',
    'tape_glitch', 'beat_bounce', 'rgb_echo', 'anamorphic_flare', 'shutter_frame', 'prism_strip',
)


SFX_TYPES = ('sub_hit', 'whoosh', 'riser', 'shutter', 'rewind_whoosh', 'tape_click', 'comic_pop')


TRANSITION_TYPES = (
    'stagger_bento', 'tile_grid_2x4', 'slice_blinds', 'slice_bands', 'slice_chevron',
    'paper_rip', 'push_up', 'push_left', 'gate_slip', 'double_exp',
)


OUTRO_TYPES = ('none', 'luma_erode')


SHOT_KINDS = (
    'video', 'photo', 'split2', 'grid4_peel', 'triptych_v', 'print_stack', 'rewind_burst', 'knockout_text',
    'comic_freeze', 'comic_spread', 'dual_cam', 'live_bento', 'noir_diptych',
)


SORT_MODES = (
    'arc', 'chronological', 'scramble_contrast', 'dusk_to_midnight', 'day_to_night_acts',
    'day_to_night', 'energy_hourglass', 'contrast_alternate', 'energy_asc',
)


SUB_ALIGNS = ('bottom', 'top', 'center')


PHOTO_FITS = (
    'cover', 'blur_pad', 'matte_dark', 'matte_cream', 'instant_print',
    'frame_4x3', 'frame_16x9', 'frame_zine',
    'frame_epilogue', 'frame_square', 'frame_scope_239', 'frame_scope_45', 'frame_scope_169',
)


VIDEO_FITS = (
    'cover', 'blur_pad', 'matte_dark', 'matte_cream',
    'frame_4x3', 'frame_16x9', 'frame_zine',
    'frame_epilogue', 'frame_square', 'frame_scope_239', 'frame_scope_45', 'frame_scope_169',
)


AUDIO_EQ: dict[str, str] = {
    'raw': '',
    'voice': (
        'highpass=f=95,equalizer=f=2800:t=q:w=1.2:g=2.0,'
        'acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=1'
    ),
    'voice_tight': (
        'highpass=f=95,equalizer=f=2800:t=q:w=1.2:g=2.0,'
        'acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=1,'
        'alimiter=limit=0.65:level=false'
    ),
    'voice_over_noise': (
        'highpass=f=280,lowpass=f=4800,equalizer=f=1800:t=q:w=1.1:g=4.0'
    ),
    'laugh': 'highpass=f=130,lowpass=f=9000,acompressor=threshold=-18dB:ratio=3',
    'flute_tame': (
        'highpass=f=110,equalizer=f=3100:t=q:w=1.4:g=-4.5,'
        'equalizer=f=2100:t=q:w=1.5:g=-2.5,lowpass=f=9500,'
        'acompressor=threshold=-18dB:ratio=3.5:attack=5:release=100'
    ),
    'water': 'highpass=f=140,lowpass=f=7500,equalizer=f=3500:t=q:w=1.0:g=-3.0',
    'waves': 'highpass=f=120,lowpass=f=4500',
    'wake': 'highpass=f=320,lowpass=f=3800',
    'room': 'highpass=f=180,lowpass=f=2600',
    'crowd': 'highpass=f=140,lowpass=f=7000,acompressor=threshold=-18dB:ratio=2.5',
    'tape_mic': (
        'highpass=f=180,lowpass=f=5600,'
        'equalizer=f=900:t=q:w=1.0:g=2.5,equalizer=f=2400:t=q:w=1.2:g=1.5,'
        'acompressor=threshold=-20dB:ratio=3.5:attack=10:release=120:makeup=1.5'
    ),
}


PLATFORM_SAFE_ZONES: dict[str, dict[str, Any]] = {
    'reels': {
        'label': 'REELS',
        'top': 269, 'bottom': 480, 'left': 65, 'right': 162, 'right_top': 780,
        'grid_3x4': (240, 1680), 'grid_4x5': None,
    },
    'tiktok': {
        'label': 'TIKTOK',
        'top': 269, 'bottom': 480, 'left': 65, 'right': 162, 'right_top': 780,
        'grid_3x4': (240, 1680), 'grid_4x5': None,
    },
    'shorts': {
        'label': 'YT SHORTS',
        'top': 260, 'bottom': 520, 'left': 65, 'right': 162, 'right_top': 820,
        'grid_3x4': (240, 1680), 'grid_4x5': None,
    },
    'x': {
        'label': 'X',
        'top': 180, 'bottom': 300, 'left': 48, 'right': 0, 'right_top': 0,
        'grid_3x4': (240, 1680), 'grid_4x5': (285, 1635),
    },
    'all': {
        'label': 'ALL PLATFORMS',
        'top': 269, 'bottom': 520, 'left': 65, 'right': 162, 'right_top': 780,
        'grid_3x4': (240, 1680), 'grid_4x5': (285, 1635),
    },
}
