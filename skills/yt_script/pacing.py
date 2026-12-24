#!/usr/bin/env python3
"""Periksa waktu narasi per adegan setelah demo dan jeda tanpa narasi."""
import argparse
import json
import math
from pathlib import Path


def measure(scenes, wpm):
    if not isinstance(scenes, list) or not scenes:
        raise ValueError('Butuh daftar adegan')
    rows = []
    for i, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict) or not {'seconds', 'text'} <= scene.keys() <= {'seconds', 'text', 'demo', 'pause'}:
            raise ValueError(f'Adegan {i}: gunakan seconds, text, demo dan pause')
        total, demo, pause = (scene.get(k, 0) for k in ('seconds', 'demo', 'pause'))
        if not all(type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in (total, demo, pause)) or not total:
            raise ValueError(f'Adegan {i}: durasi tidak valid')
        available = round(total - demo - pause, 6)
        if available < 0 or not isinstance(scene['text'], str):
            raise ValueError(f'Adegan {i}: cek teks dan durasi demo/jeda')
        words = sum(any(c.isalnum() for c in w) for w in scene['text'].split())
        speech = words * 60 / wpm
        rows.append(dict(scene=i, seconds=total, words=words, demo=demo, pause=pause,
                         available=available, speech=round(speech, 3),
                         required_wpm=round(words * 60 / available, 1) if available else None,
                         overrun=round(max(0, speech - available), 6)))
    return dict(wpm=wpm, seconds=sum(r['seconds'] for r in rows), words=sum(r['words'] for r in rows),
                review=[r['scene'] for r in rows if r['overrun']], scenes=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--wpm', type=float, default=150)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.wpm <= 1000:
        parser.error('WPM harus 1–1000')
    try:
        result = measure(json.loads(args.file.read_text(encoding='utf-8-sig')), args.wpm)
        if args.json:
            print(json.dumps(result, allow_nan=False))
        else:
            for row in result['scenes']:
                print('{scene}: {words} kata, {available:g}s tersedia, WPM {required_wpm}, kelebihan {overrun:g}s'.format(**row))
    except (ValueError, OSError, OverflowError) as err:
        parser.error(str(err))
