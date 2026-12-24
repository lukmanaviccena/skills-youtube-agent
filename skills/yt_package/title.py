#!/usr/bin/env python3
"""Periksa judul dan teks thumbnail. Nilai editorial, bukan prediksi CTR."""
import argparse
import json
from pathlib import Path
import re

DESKTOP, MOBILE, HARD = 60, 40, 100
VAGUE = {"amazing","incredible","insane","crazy","huge","massive","ultimate","best","powerful",
         "secret","revolutionary","mindblowing","epic","perfect","complete","everything"}
STOP = {"the","a","an","of","for","to","in","on","and","or","is","are","with","your","you","my","i",
        "this","that","it","how","what","why"}

STOP.update('dan atau yang untuk dari ke ini itu pada adalah di dengan kamu anda'.split())
VAGUE.update('hebat terbaik fantastis dahsyat rahasia terhebat tergila spektakuler'.split())

def words(t): return re.findall(r"[\w']+", t.lower())

def check(title, thumb=None):
    t = title.strip()
    n = len(t)
    issues, good = [], []
    if len(words(t)) < 2: issues.append(('subject', 'Periksa apakah topik cukup jelas'))
    if n > HARD: issues.append(('length', f'Melebihi batas {HARD} karakter'))
    elif n > DESKTOP: issues.append(('length', 'Judul mungkin terpotong di hasil pencarian'))
    else: good.append('Judul ringkas')
    if n > MOBILE: issues.append(('mobile', f'Periksa awal judul di ponsel: {t[:MOBILE]}…'))
    if sum(w.isupper() and len(w) > 2 for w in t.split()) > 2:
        issues.append(('shouting', 'Periksa penggunaan huruf kapital'))
    vague = sorted(set(words(t)) & VAGUE)
    if vague: issues.append(('vague', 'Ganti klaim umum dengan detail: ' + ', '.join(vague)))
    if re.search(r'\b(?:dijamin|pasti berhasil|tanpa suara robot|hilang total|selamanya|guaranteed|never fails)\b|100%', t + ' ' + (thumb or ''), re.I):
        issues.append(('promise', 'Cek bukti untuk janji mutlak pada judul atau thumbnail'))
    if re.search(r'\d', t): good.append('Cek angka dengan sumber')
    if t.endswith('?'): good.append('Pertanyaan terbuka')
    front = [w for w in words(t)[:3] if w not in STOP]
    if not front: issues.append(("front-load", "Letakkan topik di awal judul"))
    if thumb:
        tw, hw = set(words(t)) - STOP, set(words(thumb)) - STOP
        shared = tw & hw
        if shared:
            issues.append(('duplicate', 'Thumbnail mengulang kata: ' + ', '.join(sorted(shared))))
        else:
            good.append('Teks thumbnail melengkapi judul')
        if len(words(thumb)) > 4:
            issues.append(('thumb-length', 'Coba ringkas thumbnail menjadi 2–4 kata'))
    score = 0 if n > HARD else max(0, min(100, 100 - 14 * len(issues) + 4 * len(good)))
    return dict(title=t, chars=n, preview_30=t[:30], preview_40=t[:40], score=score, issues=issues, good=good)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('file', nargs='?', type=Path)
    source.add_argument('--title')
    p.add_argument('--thumb')
    p.add_argument('--json', action='store_true')
    args = p.parse_args()
    try:
        lines = [args.title] if args.file is None else args.file.read_text(encoding='utf-8-sig').splitlines()
    except (ValueError, OSError) as err:
        p.error(str(err))
    if args.file and any(re.match(r'^\s*(?:thumbnail|komentar(?: simulasi)?|comment)\s*:', t, re.I) for t in lines):
        p.error('Pisahkan judul, thumbnail dan komentar. Gunakan --thumb untuk teks thumbnail.')
    rows = [check(t, args.thumb) for t in lines if t.strip()]
    if not rows:
        p.error('Judul kosong')
    rows.sort(key=lambda r: -r['score'])
    if args.json:
        print(json.dumps(rows))
        return
    for row in rows:
        print('{score}/100 | {chars} karakter | {title}'.format(**row))
        for _, message in row['issues']:
            print('  ' + message)


if __name__ == '__main__':
    main()
