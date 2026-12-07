"""Identify the song in clips by comparing audio against reference clips of known songs.
Chroma (CENS) + subsequence DTW: windows of the query are matched inside each reference clip;
a song's score = best (lowest) median cost over its reference clips. Candidates are limited to
songs VIINX was performing on the clip's event date (ERAS, from title-tagged clips).
Leave-one-out: a clip is never compared with itself, so reference/test clips measure accuracy.
Usage: python -I scripts/fancam_songs_audio.py <audio_dir>
  dir: <cid>.wav (mono 22.05 kHz, first ~2 min), refs.json {song: [cid,...]}, list.tsv (cid<TAB>url)
"""
import json, sys, pathlib, warnings
import numpy as np, librosa

warnings.filterwarnings('ignore')
sys.stdout.reconfigure(encoding='utf-8')
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = pathlib.Path(sys.argv[1])
refs = json.loads((D / 'refs.json').read_text(encoding='utf-8'))
ERAS = {  # song: (first, last) event date it can appear
    'Aiyaa (อายอะ)': ('2026-01-01', '2099-12-31'),
    'Kanpeki Shugi de☆ (Cover)': ('2026-01-01', '2026-09-30'),
    'Future Tense (Cover)': ('2026-08-01', '2026-08-02'),
    'Altair': ('2026-09-10', '2099-12-31'),
    'VIINX102': ('2026-10-10', '2099-12-31'),
    'Vacation': ('2026-10-15', '2099-12-31'),
}
ev_date = {e['slug']: e['date'] for e in json.loads((ROOT / '_research' / 'viinx_events.json').read_text(encoding='utf-8'))}
clip_ev = {c['cid']: c['event'] for c in json.loads((ROOT / '_research' / 'fancams.json').read_text(encoding='utf-8'))['clips']}
SR, HOP = 22050, 2048
WIN = int(20 * SR / HOP)


def feat(path):
    y, _ = librosa.load(path, sr=SR, mono=True)
    return librosa.feature.chroma_cens(y=y, sr=SR, hop_length=HOP)


cache = {}
def F(cid):
    if cid not in cache:
        cache[cid] = feat(D / f'{cid}.wav')
    return cache[cid]


def cost(q_all, ref):
    starts = list(range(int(8 * SR / HOP), max(q_all.shape[1] - WIN, 1), WIN // 2))[:8] or [0]
    cs = []
    for s in starts:
        q = q_all[:, s:s + WIN]
        if q.shape[1] < 20:
            continue
        Dm, _ = librosa.sequence.dtw(X=q, Y=ref, subseq=True, metric='cosine')
        cs.append(Dm[-1, :].min() / q.shape[1])
    return float(np.median(cs)) if cs else 9.0


ids = [l.split('\t')[0] for l in (D / 'list.tsv').read_text(encoding='utf-8').splitlines() if l.strip()]
truth = {cid: v['song'] for cid, v in json.loads((ROOT / '_research' / 'fancam_songs.json').read_text(encoding='utf-8')).items()
         if v['how'] == 'title' and v['song'] in ERAS}
truth.update({cid: song for song, cids in refs.items() for cid in cids})
res, ok, n = {}, 0, 0
for cid in dict.fromkeys(ids):
    if not (D / f'{cid}.wav').exists():
        continue
    date = ev_date.get(clip_ev.get(cid), '')
    cands = [s for s, (a, b) in ERAS.items() if not date or a <= date <= b]
    q = F(cid)
    scores = {}
    for song in cands:
        rs = [r for r in refs.get(song, []) if r != cid and (D / f'{r}.wav').exists()]
        if rs:
            scores[song] = min(cost(q, F(r)) for r in rs)
    best = sorted(scores.items(), key=lambda kv: kv[1])
    margin = best[1][1] - best[0][1] if len(best) > 1 else 1.0
    res[cid] = {'best': best[0][0], 'cost': round(best[0][1], 4), 'margin': round(margin, 4), 'date': date,
                'all': {k: round(v, 4) for k, v in best}}
    mark = ''
    if cid in truth:
        n += 1; ok += truth[cid] == best[0][0]
        mark = 'OK ' if truth[cid] == best[0][0] else f'WRONG(true={truth[cid]}) '
    print(f"{mark}{cid} {date}: {best[0][0]} cost={best[0][1]:.4f} 2nd={best[1][0] if len(best)>1 else '-'} margin={margin:.4f}", flush=True)
print(f'leave-one-out accuracy on reference clips: {ok}/{n}')
(D / 'audio_match.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
