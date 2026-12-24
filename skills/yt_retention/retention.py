#!/usr/bin/env python3
"""Analisis CSV dua kolom: posisi lalu retensi dalam persen."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'yt_edit'))
from deadair import load, parse_ts


def load_csv(path, axis):
    rows = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        first = f.readline()
        delim = ';' if ';' in first else '\t' if '\t' in first else ','
        f.seek(0)
        for i, row in enumerate(csv.reader(f, delimiter=delim), 1):
            if not row:
                continue
            if len(row) != 2:
                raise ValueError(f'Baris {i}: pilih dua kolom saja (posisi dan retensi)')
            x, y = (s.strip().replace(',', '.') for s in row)
            if i == 1 and re.search('[a-z]', x, re.I) and not re.match(r'^[+\-.0-9]', x):
                if axis == 'auto':
                    if re.search('%|persen|percent|relative', x, re.I):
                        axis = 'percent'
                    elif re.search(r'detik|second|sec\b|\bs\b|mm:ss', x, re.I):
                        axis = 'seconds'
                continue
            if axis == 'auto':
                if '%' in x or ':' in x:
                    axis = 'percent' if '%' in x else 'seconds'
                else:
                    raise ValueError('Satuan ambigu. Pilih --axis seconds atau --axis percent')
            if ('%' in x and axis != 'percent') or (':' in x and axis != 'seconds'):
                raise ValueError(f'Satuan bertentangan di baris {i}')
            pos = parse_ts(x) if ':' in x else float(x.removesuffix('%'))
            val = float(y.removesuffix('%'))
            if not (0 <= pos < math.inf and 0 <= val < math.inf) or (rows and pos <= rows[-1][0]):
                raise ValueError(f'Baris {i}: posisi harus naik, nilai harus nonnegatif')
            if axis == 'percent' and pos > 100:
                raise ValueError('Posisi melebihi 100%')
            rows.append((pos, val))
    if len(rows) < 2:
        raise ValueError('Minimal dua titik data')
    return rows, axis


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv')
    p.add_argument('--axis', choices=['seconds', 'percent', 'auto'], default='auto')
    p.add_argument('--duration', type=float)
    p.add_argument('--transcript')
    p.add_argument('--json', action='store_true')
    args = p.parse_args()
    dur = args.duration
    if dur is not None and not 0 < dur < math.inf:
        p.error('--duration harus detik positif')
    try:
        rows, axis = load_csv(args.csv, args.axis)
        cues = load(args.transcript) if args.transcript else []
    except (ValueError, TypeError, OSError, OverflowError, csv.Error) as err:
        p.error(str(err))
    if axis == 'seconds' and dur and rows[-1][0] > dur:
        p.error('Posisi melebihi durasi video')
    if axis == 'percent' and cues and not dur:
        p.error('Tambahkan --duration dalam detik untuk menyelaraskan transkrip')
    scale = 1 if axis == 'seconds' else dur / 100 if dur else None
    cutoff = 30 / scale + 1e-9 if scale else 10
    opening = [(x, y) for x, y in rows if x <= cutoff]
    if not opening:
        p.error('Tidak ada sampel pembukaan')
    x0, start = rows[0]
    x1, y1 = opening[-1]
    leak = round(start - y1, 3)
    end, last = rows[-1]
    slide = round((y1 - last) / (end - x1), 4) if end > x1 else None
    seconds = {round(x * scale, 6): y for x, y in rows} if scale else {}
    windows = {str(t): round(seconds[0] - seconds[t], 3) if 0 in seconds and t in seconds else None
               for t in (5, 10, 30)}
    short = dur is not None and dur <= 60
    focus = next((t for t in ((10, 5) if short else (30, 10, 5)) if windows[str(t)] is not None), None)
    drops, intervals = [], []
    for (a, high), (b, low) in zip(rows, rows[1:]):
        delta = round(low - high, 3)
        intervals.append(dict(start=a, end=b, change_pp=delta))
        if high - low > .8:
            drops.append(((high - low) / (b - a), a, b, high - low))
    cliffs, said = [], {}
    for _, a, b, loss in sorted(drops, key=lambda d: (-d[0], -d[1]))[:5]:
        t = round(a * scale, 3) if scale else None
        cliffs.append({'from': a, 'to': b, 'lost': round(loss, 3), 'at_seconds': t})
        if cues:
            said[str(a)] = ' '.join(text for s, e, text in cues if s < b * scale and e > a * scale)[:140]
    if args.json:
        print(json.dumps(dict(points=len(rows), axis=axis, start=start, hook_range=[x0, x1], hook_leak=leak,
                              drop_pp=windows, focus_seconds=focus, intervals=intervals,
                              end=last, cliffs=cliffs, slide_per_unit=slide, said=said)))
        return
    unit = 'detik' if axis == 'seconds' else '% durasi'
    print(f'Penurunan {x0:g}–{x1:g} {unit}: {leak:g} poin persentase. Retensi akhir: {last:g}%.')
    for t, loss in windows.items():
        if loss is not None:
            print(f'0–{t} detik: {loss:g} poin penurunan' + (' (fokus)' if int(t) == focus else ''))
    if slide is not None:
        print(f'Setelah pembukaan: turun {slide:g} poin per {unit}.')
    for c in cliffs:
        print(f"{c['from']:g}–{c['to']:g} {unit}: turun {c['lost']:g} poin. {said.get(str(c['from']), '')}")


if __name__ == '__main__':
    main()
