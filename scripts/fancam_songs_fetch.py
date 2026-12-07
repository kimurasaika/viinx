"""Fetch full metadata (description, duration, chapters) for approved YouTube clips that are
missing it, for song tagging. Metadata only, no video download. Cached per clip in
_research/fancam_work/songs/meta/<cid>.json; already-cached clips are skipped.
Usage: python -I scripts/fancam_songs_fetch.py
"""
import json, subprocess, time, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
W = ROOT / '_research' / 'fancam_work' / 'songs'
META = W / 'meta'
META.mkdir(parents=True, exist_ok=True)

clips = [c for c in json.loads((ROOT / '_research' / 'fancams.json').read_text(encoding='utf-8'))['clips']
         if c['status'] != 'rejected' and c['platform'] == 'youtube']
todo = [c for c in clips if not (META / f"{c['cid']}.json").exists()]
print(f'{len(todo)} to fetch of {len(clips)} youtube clips', flush=True)
for i, c in enumerate(todo, 1):
    try:
        r = subprocess.run(['yt-dlp', '-j', '--skip-download', '--no-warnings', c['url']],
                           capture_output=True, text=True, encoding='utf-8', timeout=90)
        j = json.loads(r.stdout) if r.stdout.strip() else {}
        out = {'cid': c['cid'], 'title': j.get('title'), 'description': j.get('description'),
               'duration': j.get('duration'), 'chapters': [ch.get('title') for ch in (j.get('chapters') or [])]}
        if not j:
            out['error'] = (r.stderr or '')[-300:]
        (META / f"{c['cid']}.json").write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
        print(i, c['cid'], 'ok' if j else 'ERR', flush=True)
    except Exception as e:
        print(i, c['cid'], 'EXC', e, flush=True)
    time.sleep(1.5)
print('done', flush=True)
