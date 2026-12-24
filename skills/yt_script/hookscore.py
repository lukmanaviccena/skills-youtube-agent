#!/usr/bin/env python3
"""Nilai editorial untuk pembukaan Indonesia dan Inggris, bukan prediksi performa."""
import argparse
import json
from pathlib import Path
import re

FORMULAS = json.loads(Path(__file__).with_name('hooks.json').read_text(encoding='utf-8'))['hooks']

FILLER = {"basically","actually","literally","just","really","very","so","kind","sort","like",
          "halo","hai","sebenarnya","banget","guys","hey","welcome","today","video","subscribe","channel"}
VAGUE = {"terbaik","hebat","dahsyat","terhebat","rahasia","amazing","incredible","insane","crazy","huge","massive","game","changer","secret",
         "powerful","ultimate","best","revolutionary","mind","blowing","unbelievable"}
CONCRETE = re.compile(r"\b(\d[\d,.]*\s?(%|k|m|x|s|m|h)?|\$\d|\d+\s?(second|minute|hour|day|week|month|year)s?)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|youre|yourself|kamu|anda|kalian|lo|lu)\b", re.I)
STAKE = re.compile(r"\b(lose|lost|wasting|waste|quit|fail|broke|cost|risk|before|stop|never|die|dying|dead|kehilangan|gagal|rugi|risiko|sebelum|jangan|berhenti|habis|buang|terbuang|hilang)\b", re.I)
CURIOSITY = re.compile(r"\b(why|how|what|which|until|before|but|nobody|almost|except|reason|actually|kenapa|mengapa|bagaimana|apa|siapa|kok|tapi|ternyata|sebelum|sampai|alasan)\b", re.I)

def words(t): return re.findall(r"[\w'%$.]+", t.lower())

def specificity(t):
    w = words(t)
    if not w: return 0
    nums = len(CONCRETE.findall(t))
    vague = sum(1 for x in w if x in VAGUE)
    filler = sum(1 for x in w if x in FILLER)
    s = 34 + nums * 22 - vague * 16 - filler * 5
    s += min(18, 6 * sum(1 for x in t.split()[1:] if x[:1].isupper()))
    return max(0, min(100, s))

def address(t):
    n = len(YOU.findall(t))
    first = 30 if YOU.search(" ".join(t.split()[:6])) else 0
    return max(0, min(100, 26 + n * 20 + first))

def stakes(t):
    n = len(STAKE.findall(t))
    return max(0, min(100, 22 + n * 26 + (14 if CONCRETE.search(t) else 0)))

def curiosity(t):
    n = len(CURIOSITY.findall(t))
    q = 18 if t.strip().endswith("?") else 0
    closed = -18 if re.search(r"\b(because|so that|which means|karena|artinya)\b", t, re.I) else 0
    return max(0, min(100, 24 + n * 17 + q + closed))

def brevity(t):
    n = len(words(t))
    if n == 0: return 0
    if 9 <= n <= 24: return 100
    if n < 9:  return max(30, 100 - (9 - n) * 11)
    return max(10, 100 - (n - 24) * 7)

PROPS = [("SPECIFICITY", specificity), ("ADDRESS", address), ("STAKES", stakes),
         ("CURIOSITY", curiosity), ("BREVITY", brevity)]

def classify(t):
    best, hits = None, 0
    for f in FORMULAS:
        n = sum(1 for p in f["match"] if re.search(p, t, re.I))
        if n > hits or (n == hits and best and best['nama'] == 'Pertanyaan'):
            best, hits = f, n
    return (best["nama"] if best else "Belum terklasifikasi"), hits

def score(t):
    parts = {n: fn(t) for n, fn in PROPS}
    vals = list(parts.values())
    verdict = round(0.6 * (sum(vals) / len(vals)) + 0.4 * min(vals))
    name, hits = classify(t)
    return parts, verdict, name, hits

def band(v): return "STRONG" if v >= 72 else "WORKABLE" if v >= 55 else "WEAK"

def main():
    p = argparse.ArgumentParser(description='Nilai draf pembukaan YouTube, satu per baris')
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('file', nargs='?', type=Path)
    source.add_argument('--hook')
    p.add_argument('--json', action='store_true')
    args = p.parse_args()
    try:
        lines = [args.hook] if args.file is None else args.file.read_text(encoding='utf-8-sig').splitlines()
    except (OSError, ValueError) as err:
        p.error(str(err))
    out = []
    for t in lines:
        if t.strip():
            parts, verdict, name, hits = score(t)
            weakest = min(parts, key=parts.get)
            out.append(dict(weakest=weakest, hook=t.strip(), properties=parts, verdict=verdict, band=band(verdict), formula=name, matched=hits))
    if not out:
        p.error('Pembukaan kosong')
    out.sort(key=lambda r: -r['verdict'])
    if args.json:
        print(json.dumps(out, ensure_ascii=False))
        return
    labels = dict(SPECIFICITY='Kekonkretan', ADDRESS='Sapaan', STAKES='Konsekuensi', CURIOSITY='Rasa penasaran', BREVITY='Keringkasan')
    tips = ['Sebutkan detail yang bisa dicek.', 'Sapa penonton bila relevan.', 'Jelaskan dampak bagi penonton.', 'Sisakan pertanyaan untuk dijawab.', 'Coba 9–24 kata.']
    for row in out:
        print(f"{row['verdict']}/100 | {row['formula']} | {row['hook']}")
        parts = row['properties']
        print(', '.join(f'{labels[k]}: {v}' for k, v in parts.items()))
        print(tips[list(labels).index(min(parts, key=parts.get))])


if __name__ == '__main__':
    main()
