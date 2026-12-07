"""Tag each approved clip with the song(s) it shows.
Inputs: _research/fancams.json, songs/input.json (title/desc/duration from harvest),
songs/meta/<cid>.json (full yt-dlp metadata), songs/manual.json (hand decisions, win over rules).
Output: _research/fancam_songs.json {cid: {"song": str, "how": str}} and prints undecided clips.
Labels: a song name, "A + B", "ทั้งเซ็ต" (full set), "Booth" (walk-back / after-booth / cheki, per Master).
Usage: python -I scripts/fancam_songs.py [--show]
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
W = ROOT / '_research' / 'fancam_work' / 'songs'
SONGS = [  # (label, regex) - order matters only for display order inside "A + B"
    ('Aiyaa (อายอะ)', r'aiyaa|อายอะ|อายว่ะ'),
    ('Altair', r'\ba[il]t?air\b|altair|aitair'),
    ('VIINX102', r'v\W?i{0,2}\W?nx\s*10[12]'),   # current lineup: fan titles saying V!NX101 are 102
    ('Vacation', r'vacation'),
    ('Kanpeki Shugi de☆ (Cover)', r'kanpeki|完璧主義'),
    ('Future Tense (Cover)', r'future tense'),
    ('Zen Zen Zense (Cover)', r'zen ?zen ?zense'),
    ('We Are! (Cover)', r'we are!'),
    ('Ikkyu San (Cover)', r'ikkyu'),
    ("A Cruel Angel's Thesis (Cover)", r'cruel angel'),
    ('Only My Railgun (Cover)', r'railgun'),
    ('Senbonzakura (Cover)', r'senbonzakura'),
    ('Fuwa Fuwa Time (Cover)', r'fuwa fuwa'),
    ('Bling-Bang-Bang-Born (Cover)', r'bling.?bang'),
    ('Yume wo Kanaete Doraemon (Cover)', r'doraemon'),
    ('La.La.Rebirth (Cover)', r'la\.?la\.?rebirth'),
    ('Just On The Way (Cover)', r'just on the way'),
]
BOOTH = r'เดินกลับ|cheki|เช็กิ|เชกิ|หลังบูท|after booth|walk ?back'
FULL_SET_SEC = 400


def find_songs(text):
    t = text.lower()
    return [lab for lab, rx in SONGS if re.search(rx, t, re.I)]


def main():
    clips = [c for c in json.loads((ROOT / '_research' / 'fancams.json').read_text(encoding='utf-8'))['clips']
             if c['status'] != 'rejected']
    inp = {r['cid']: r for r in json.loads((W / 'input.json').read_text(encoding='utf-8'))}
    manual = json.loads((W / 'manual.json').read_text(encoding='utf-8')) if (W / 'manual.json').exists() else {}
    out, undecided = {}, []
    for c in clips:
        cid = c['cid']
        r = inp.get(cid, {})
        mf = W / 'meta' / f'{cid}.json'
        m = json.loads(mf.read_text(encoding='utf-8')) if mf.exists() else {}
        title = c['title']
        desc = (m.get('description') or r.get('desc') or '')
        dur = m.get('duration') or r.get('dur') or 0
        chapters = m.get('chapters') or []
        if cid in manual:
            out[cid] = {'song': manual[cid], 'how': 'manual'}
            continue
        if re.search(BOOTH, title + ' ' + desc[:200], re.I):
            out[cid] = {'song': 'Booth', 'how': 'booth-word'}
            continue
        in_title = find_songs(title)
        if dur >= FULL_SET_SEC:
            out[cid] = {'song': 'ทั้งเซ็ต', 'how': f'dur {dur}s'}
            continue
        if in_title:
            out[cid] = {'song': ' + '.join(in_title), 'how': 'title'}
            continue
        in_desc = find_songs(desc[:600] + ' ' + ' '.join(chapters))
        if len(in_desc) == 1:
            out[cid] = {'song': in_desc[0], 'how': 'desc'}
            continue
        undecided.append({'cid': cid, 'dur': dur, 'kind': c['kind'], 'title': title[:100],
                          'desc': re.sub(r'\s+', ' ', desc)[:220], 'desc_songs': in_desc, 'url': c['url']})
    (ROOT / '_research' / 'fancam_songs.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    (W / 'undecided.json').write_text(json.dumps(undecided, ensure_ascii=False, indent=1), encoding='utf-8')
    from collections import Counter
    print('tagged', len(out), 'undecided', len(undecided))
    print(Counter(v['how'].split()[0] for v in out.values()))
    if '--show' in sys.argv:
        sys.stdout.reconfigure(encoding='utf-8')
        for u in undecided:
            print(f"{u['cid']} {u['dur']}s {u['kind']} | {u['title']} || {u['desc']} {u['desc_songs']}")


if __name__ == '__main__':
    main()
