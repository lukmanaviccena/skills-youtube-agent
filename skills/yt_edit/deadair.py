#!/usr/bin/env python3
"""Daftar usulan potong dari SRT, VTT, JSON Whisper atau kata bertimestamp Muse."""
import argparse
import json
import math
from pathlib import Path
import re

FILLER = re.compile(r'(?:um+|uh+|e+h?m+|e{2,}|h+m+|er+|ah+|eh|anu)\b', re.I)
CONTEXT = re.compile(r'(?:so|okay|ok|right|yeah|like|anyway|basically|actually|well|you know|i mean|let me see|hold on|gimana ya|apa namanya|maksudnya|jadi|nah|sebenarnya)\b', re.I)


def parse_ts(s):
    parts = s.replace(',', '.').split(':')
    if len(parts) not in (2, 3):
        raise ValueError(f'Waktu tidak valid: {s}')
    h, m, sec = (['0'] + parts)[-3:]
    if not (0 <= int(m) < 60 and 0 <= float(sec) < 60):
        raise ValueError(f'Waktu tidak valid: {s}')
    return int(h) * 3600 + int(m) * 60 + float(sec)


def records(raw, is_json):
    if is_json:
        data = json.loads(raw)
        if isinstance(data, dict):
            data = data.get('segments') or data.get('words')
        if not isinstance(data, list):
            raise ValueError('JSON perlu array, segments atau words')
        for item in data:
            if isinstance(item, list) and len(item) == 3:
                text, start, end = item
            elif isinstance(item, dict):
                for a, b, key in [('start','end','text'), ('start','end','word'), ('t0','t1','word'), ('t0','t1','text'), ('s','e','w'), ('t','e','x')]:
                    if {a, b, key} <= item.keys():
                        start, end, text = item[a], item[b], item[key]
                        break
                else:
                    raise ValueError('Field waktu atau teks JSON tidak dikenal')
            else:
                raise ValueError('Format entri JSON tidak dikenal')
            yield float(start), float(end), text
        return
    for block in re.split(r'\n[ \t]*\n', raw.strip()):
        lines = block.splitlines()
        if lines[0].startswith(('NOTE ', 'STYLE', 'REGION')):
            continue
        for i, line in enumerate(lines[:2]):
            if '-->' in line:
                left, right = line.split('-->', 1)
                yield parse_ts(left.strip()), parse_ts(right.strip().split(' ')[0]), ' '.join(lines[i+1:])
                break
        else:
            if not lines[0].startswith(('WEBVTT', 'NOTE')):
                raise ValueError('Blok subtitle tanpa timestamp')


def load(path):
    path = Path(path)
    raw = path.read_text(encoding='utf-8-sig')
    cues = []
    for i, (s, e, text) in enumerate(records(raw, path.suffix.lower() == '.json'), 1):
        if not (0 <= s <= e and math.isfinite(e)) or (cues and s < cues[-1][0]):
            raise ValueError(f'Waktu tidak valid atau tidak urut di entri {i}')
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f'Teks kosong di entri {i}')
        cues.append((s, e, text.strip()))
    if not cues or max(e for _, e, _ in cues) <= 0:
        raise ValueError('Transkrip kosong atau tanpa durasi')
    return cues


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source')
    p.add_argument('--floor', type=float, default=.45)
    p.add_argument('--json', action='store_true')
    args = p.parse_args()
    if not math.isfinite(args.floor) or args.floor < 0:
        p.error('--floor harus angka nonnegatif')
    try:
        cues = load(args.source)
    except (ValueError, TypeError, OSError, OverflowError) as err:
        p.error(str(err))
    cuts, review = [], []
    previous = None
    end = 0
    for i, (s, e, text) in enumerate(cues):
        gap = s - end
        if i and gap > args.floor:
            cuts.append(('DEAD', end + args.floor / 2, s - args.floor / 2, f'jeda {gap:.2f}s'))
        end = max(end, e)
        spoken = text.strip(' ,.…!?-')
        if FILLER.fullmatch(spoken):
            cuts.append(('FILLER', s, e, text[:48]))
            continue
        prefix = FILLER.match(spoken) or CONTEXT.match(spoken)
        if prefix and (FILLER.match(spoken) or re.match(r'^(?:$|[,.:;…!?-])', spoken[prefix.end():])):
            review.append(dict(cue_start=s, cue_end=e, token=prefix.group(), text=text[:140]))
        words = re.findall(r'\w+', text.casefold())
        if previous and len(words) >= 3 and words == previous[2] and s - previous[1] <= 5:
            cuts.append(('REPEAT', previous[0], previous[1], text[:48]))
        previous = s, e, words
    edits = []
    removed = last = 0
    for kind, s, e, why in sorted(cuts, key=lambda c: c[1]):
        if e <= s:
            continue
        removed += max(0, e - max(s, last))
        last = max(last, e)
        edits.append(dict(kind=kind, start=round(s, 3), end=round(e, 3), why=why))
    if args.json:
        print(json.dumps(dict(source=args.source, duration=end, cuts=edits, review=review, removed=round(removed, 3), out=round(end-removed, 3))))
    else:
        for item in review:
            print('REVIEW  cue {cue_start:.3f}–{cue_end:.3f}  {text}'.format(**item))
        for cut in edits:
            print('{kind:7} {start:.3f}–{end:.3f}  {why}'.format(**cut))
        print(f'{len(edits)} usulan, hemat {removed:.2f}s dari {end:.2f}s transkrip. Tinjau sebelum memotong.')


if __name__ == '__main__':
    main()
