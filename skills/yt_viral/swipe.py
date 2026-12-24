#!/usr/bin/env python3
"""Bandingkan penayangan dengan median kanal dari JSON lokal atau ekspor playlist yt-dlp."""
import argparse
import json
import math
from pathlib import Path
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'yt_script'))
from hookscore import classify


def collect(data):
    parent = {}
    if isinstance(data, dict):
        parent = data
        data = data.get('videos', data.get('entries'))
    if not isinstance(data, list) or not data:
        raise ValueError('Perlu daftar video, videos atau entries')
    seen = set()
    groups = {}
    skipped = 0
    for item in data:
        if not isinstance(item, dict):
            skipped += 1
            continue
        title = item.get('title')
        channel = item.get('channel') or item.get('uploader') or item.get('channel_id') or parent.get('channel') or parent.get('channel_id')
        views = item.get('views', item.get('view_count'))
        url = item.get('webpage_url') or item.get('url') or ''
        if not all(isinstance(s, str) and s.strip() for s in (channel, title)) or not isinstance(url, str):
            skipped += 1
            continue
        if not str(views).isdecimal():
            skipped += 1
            continue
        ident = item.get('id') or url
        if ident and str(ident) in seen:
            skipped += 1
            continue
        if ident:
            seen.add(str(ident))
        groups.setdefault(channel.strip(), []).append((title.strip(), int(views), url))
    if not groups:
        raise ValueError('Tidak ada video dengan kanal, judul dan jumlah tayangan yang valid')
    return groups, skipped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--min', type=float, default=1.5)
    p.add_argument('--json', action='store_true')
    args = p.parse_args()
    if not 0 < args.min < math.inf:
        p.error('--min harus angka positif')
    try:
        groups, skipped = collect(json.loads(args.source.read_text(encoding='utf-8-sig')))
    except (OSError, ValueError) as err:
        p.error(str(err))
    out, thin, zero = [], [], []
    for channel, videos in groups.items():
        if len(videos) < 4:
            thin.append((channel, len(videos)))
            continue
        median = statistics.median(v for _, v, _ in videos)
        if not median:
            zero.append(channel)
            continue
        for title, views, url in videos:
            multiple = views / median
            if multiple >= args.min:
                out.append(dict(channel=channel, title=title, views=views, median=median,
                                multiple=round(multiple, 3), formula=classify(title)[0], url=url))
    out.sort(key=lambda r: -r['multiple'])
    if args.json:
        print(json.dumps(dict(outliers=out, skipped_thin_channels=thin, zero_median=zero, skipped_rows=skipped)))
        return
    print(f'{len(out)} video mencapai {args.min:g}× median. Entri tidak lengkap atau duplikat: {skipped}.')
    for r in out[:25]:
        print('{multiple:.2f}× | {channel} | {title} | {views} / {median} | {formula} | {url}'.format(**r))
    for channel, n in thin:
        print(f'{channel}: hanya {n} video, minimal 4.')
    for channel in zero:
        print(f'{channel}: median nol, rasio tidak tersedia.')


if __name__ == '__main__':
    main()
