"""python3 check.py [folder-custom-skills]"""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'skills'
folders = 'audit chapters comment edit package plan retention script seo shorts viral'.split()
for name in folders:
    folder = root / ('yt_' + name)
    assert (folder / 'SKILL.md').read_text(encoding='utf8').startswith('# '), folder
    meta = (folder / 'skill.yaml').read_text(encoding='utf8').splitlines()
    assert f'name: yt_{name}' in meta and 'include_in_prompt: false' in meta, folder
assert (root / 'yt_script/templates/voice.md').is_file()
notice = (root / 'yt_script/NOTICE.txt').read_text(encoding='utf8')
assert 'Jake Schincariol' in notice and 'Permission is hereby granted' in notice and 'THE SOFTWARE IS PROVIDED' in notice
hooks = json.loads((root / 'yt_script/hooks.json').read_text(encoding='utf8'))['hooks']
assert len(hooks) == 21
for item in hooks:
    assert any(re.search(pattern, item['contoh'], re.I) for pattern in item['match']), item['nama']


def run(name, *args, invalid=False):
    script = next(root.glob(f'yt_*/{name}.py'))
    result = subprocess.run([sys.executable, '-B', script, *args, '--json'], cwd=tmp, capture_output=True, text=True, encoding='utf8')
    if invalid:
        assert result.returncode and 'Traceback' not in result.stderr, result
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as tmp:
    def save(name, content):
        path = Path(tmp) / name
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf8')
        return path

    srt = save('tes.srt', ''.join(f'{i+1}\n00:00:{i*5:02},000 --> 00:00:{i*5+4:02},000\nTopik video nomor {i}\n\n' for i in range(8)))
    edits = run('deadair', srt)
    assert len(edits['cuts']) == 7 and all(c['kind'] == 'DEAD' for c in edits['cuts'])
    assert run('deadair', save('tes.vtt', 'WEBVTT\n\n00:01.000 --> 00:02.000\n123'))['duration'] == 2
    for row in [dict(text='Halo', start=0, end=1), dict(word='Halo', t0=0, t1=1), dict(t=0, e=1, x='Halo'), dict(s=0, e=1, w='Halo'), ['Halo', 0, 1]]:
        assert run('deadair', save('kata.json', [row]))['out'] == 1
    assert run('deadair', save('kata.json', {'words': [['eee', 0, 1]]}))['removed'] == 1
    segment = dict(text='Ini uji rekaman', start=0, end=2)
    repeated = save('seg.json', {'segments': [segment, dict(segment, start=2, end=4)]})
    assert run('deadair', repeated)['cuts'][0]['kind'] == 'REPEAT'
    run('deadair', save('buruk.json', [['Hai', 4, 3]]), invalid=True)
    chapters = run('chapters', srt, '--target', '8')
    assert chapters['valid'] and chapters['chapters'][0]['label'] == '00:00'
    assert not run('chapters', repeated)['valid']
    csv = save('pendek.csv', 'seconds,retention\n' + ''.join(f'{i},{100-i}\n' for i in range(0, 41, 5)))
    r = run('retention', csv, '--duration', '40', '--transcript', srt)
    assert r['hook_leak'] == 30 and r['said'] and any(c['at_seconds'] == 35 for c in r['cliffs'])
    pct = save('persen.csv', 'Posisi (%);Retensi\n0;100\n50;70,5\n100;30')
    assert run('retention', pct, '--duration', '60')['hook_leak'] == 29.5
    run('retention', pct, '--transcript', srt, invalid=True)
    run('retention', save('ambigu.csv', '0,100\n10,90'), invalid=True)
    examples = save('contoh.txt', '\n'.join(h['contoh'] for h in hooks))
    ratings = run('hookscore', examples)
    assert {r['hook']: r['formula'] for r in ratings} == {h['contoh']: h['nama'] for h in hooks}
    assert run('title', '--title', 'a' * 101)[0]['score'] == 0
    assert 'duplicate' in dict(run('title', '--title', 'Cara potong video', '--thumb', 'Video')[0]['issues'])
    for hook in ['Kenapa kamu kehilangan waktu?', 'Why are you losing time?']:
        assert run('hookscore', '--hook', hook)[0]['properties']['ADDRESS'] > 60
    videos = [dict(title='Kenapa telat?', channel='A', views=v) for v in (20, 40, 60, 400)]
    assert run('swipe', save('v.json', videos))['outliers'][0]['multiple'] == 8
    export = dict(channel='A', entries=[dict(title='Uji', view_count=v['views']) for v in videos] + [None])
    r = run('swipe', save('playlist.json', export))
    assert r['skipped_rows'] == 1 and r['outliers'][0]['median'] == 50
    sample = save('audit.csv', 'seconds,retention\n0,100\n5,78\n10,70\n15,66\n20,60\n25,59\n30,52\n35,47\n40,43')
    result = run('retention', sample, '--duration', '40')
    assert result['drop_pp'] == {'5': 22, '10': 30, '30': 48} and result['focus_seconds'] == 10
    assert result['intervals'][0]['change_pp'] == -22
    assert run('retention', pct, '--duration', '60')['drop_pp']['5'] is None
    assert run('retention', pct)['focus_seconds'] is None
    cue = save('review.json', [['Ehm, kali ini', 7, 11], ['Jadi juara', 12, 14], ['Well, hello', 14, 16]])
    result = run('deadair', cue)
    assert [x['token'] for x in result['review']] == ['Ehm', 'Well'] and result['removed'] == .55
    assert run('deadair', save('ok.json', [['OK', 0, 1]]))['cuts'] == []
    assert chapters['chapters'][0]['context'].startswith('Topik video nomor 0')
    for text in ('Dengarkan sebelum dibersihkan, lalu sesudahnya', 'Coba bandingkan dua rekaman ini', 'Dengar bedanya?'):
        hook = run('hookscore', '--hook', text)[0]
        assert hook['formula'] == 'Sebelum dan sesudah' and hook['weakest'] in hook['properties'], hook
    run('title', save('mix.txt', 'Judul\nThumbnail: HASIL'), invalid=True)
    t = run('title', '--title', 'Desis Rekaman Berkurang di Audacity, Tanpa Suara Robot')[0]
    assert len(t['preview_30']) == 30 and len(t['preview_40']) == 40 and any(i[0] == 'promise' for i in t['issues'])
    scenes = [dict(seconds=6, demo=3, text='Dengarkan desis ini sebelum dibersihkan, lalu sesudahnya — tanpa membuat suara kamu seperti robot.'),
              dict(seconds=6, demo=6, text=''), dict(seconds=5, text='Desis masih terdengar? Jauhkan mikrofon dari kipas saat merekam. Bagian mana yang paling membantu kamu?')]
    pace = run('pacing', save('scenes.json', scenes))
    assert pace['review'] == [1, 3] and [s['required_wpm'] for s in pace['scenes']] == [260, None, 180]
    for bad in [[], [dict(seconds=1, text='x', pause=2)], [dict(seconds=True, text='')]]:
        run('pacing', save('bad.json', bad), invalid=True)

print('OK: 11 skill, 21 formula, 7 helper Python')
