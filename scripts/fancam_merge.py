"""Stage 2 prep: merge harvested candidates, pre-bucket them by event date, download images.

Reads  _research/fancam_work/cand_*.jsonl, events.json, cards.json
Writes _research/fancam_work/candidates.json  (deduped, with id 'c###', date hints, nearby events)
       _research/fancam_work/img/<cid>.jpg      (clip thumbnails)
       _research/fancam_work/img/x_<media>.jpg  (card photos, small size)
"""
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "_research" / "fancam_work"
IMG = WORK / "img"
IMG.mkdir(exist_ok=True)

events = json.loads((WORK / "events.json").read_text(encoding="utf-8"))
cards = json.loads((WORK / "cards.json").read_text(encoding="utf-8"))
ev_dates = sorted({e["date"] for e in events})

DATE_PATS = [
    (re.compile(r"\b(26)(0[7-9]|1[0-2])([0-3]\d)\b"), lambda m: f"20{m[1]}-{m[2]}-{m[3]}"),          # 261114
    (re.compile(r"\b(2026)[-./]?(0[7-9]|1[0-2])[-./]?([0-3]\d)\b"), lambda m: f"{m[1]}-{m[2]}-{m[3]}"),  # 20261114
    (re.compile(r"\b([0-3]?\d)[/.-](0?[7-9]|1[0-2])[/.-](2026|26)\b"),
     lambda m: f"2026-{int(m[2]):02d}-{int(m[1]):02d}"),                                            # 14/11/2026
]


def title_dates(text):
    out = set()
    for pat, fmt in DATE_PATS:
        for m in pat.finditer(text):
            try:
                d = fmt(m)
                dt.date.fromisoformat(d)
                out.add(d)
            except ValueError:
                pass
    return sorted(out)


def nearby_events(date_hint, upload):
    """events on a title date, else events within 10 days before the upload date."""
    if date_hint:
        return [e["slug"] for e in events if e["date"] in date_hint]
    if not upload:
        return []
    up = dt.date(int(upload[:4]), int(upload[4:6]), int(upload[6:8]))
    return [e["slug"] for e in events if 0 <= (up - dt.date.fromisoformat(e["date"])).days <= 10]


def fetch(url, path):
    if path.exists() or not url:
        return
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=20).read())
    except Exception as e:  # noqa: BLE001
        print("  img fail", path.name, e)


seen, cands = {}, []
for f in sorted(WORK.glob("cand_*.jsonl")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        key = r["url"].split("&")[0]
        if key in seen:
            seen[key]["queries"].append(r["query"])
            continue
        r["queries"] = [r.pop("query")]
        r["source_file"] = f.name
        seen[key] = r
        cands.append(r)

tt_thumbs = json.loads((WORK / "tiktok_thumbs.json").read_text(encoding="utf-8")) if (WORK / "tiktok_thumbs.json").exists() else {}
for r in cands:
    if not r.get("thumbnail") and r["url"] in tt_thumbs:
        r["thumbnail"] = tt_thumbs[r["url"]]

# keep cids stable across runs: reuse the cid already given to a URL, number new URLs after the max
prev_p = WORK / "candidates.json"
prev = {c["url"].split("&")[0]: c["cid"] for c in json.loads(prev_p.read_text(encoding="utf-8"))} if prev_p.exists() else {}
next_n = max([int(c[1:]) for c in prev.values()] or [0]) + 1
# a renamed TikTok handle gives a new URL for the same video: drop such new URLs, never a known cid
vid = lambda u: u.split("/video/")[1].split("?")[0] if "/video/" in u else u
seen_vids, kept = {vid(u) for u in prev}, []
for r in cands:
    key = r["url"].split("&")[0]
    if key not in prev and vid(key) in seen_vids:
        continue
    seen_vids.add(vid(key))
    kept.append(r)
if len(kept) < len(cands):
    print(f"same TikTok video under another handle, dropped: {len(cands) - len(kept)}")
cands = kept
for r in cands:
    key = r["url"].split("&")[0]
    if key in prev:
        r["cid"] = prev[key]
    else:
        r["cid"] = f"c{next_n:03d}"
        next_n += 1
cands.sort(key=lambda r: int(r["cid"][1:]))
for r in cands:
    r["title_dates"] = title_dates(r["title"] + " " + r["description"][:200])
    r["nearby_events"] = nearby_events(r["title_dates"], r["upload_date"])
    r["thumb_file"] = f"img/{r['cid']}.jpg" if r.get("thumbnail") else None

(WORK / "candidates.json").write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")

jobs = [(r["thumbnail"], IMG / f"{r['cid']}.jpg") for r in cands]
for c in cards:
    for p in c["photos"]:
        media = p["photo"].split("/media/")[1].split("?")[0]
        p["file"] = f"img/x_{media}.jpg"
        jobs.append((p["photo"].replace("name=large", "name=small"), IMG / f"x_{media}.jpg"))
(WORK / "cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=1), encoding="utf-8")
with cf.ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda j: fetch(*j), jobs))

by_plat = {}
for r in cands:
    by_plat[r["platform"]] = by_plat.get(r["platform"], 0) + 1
print(f"candidates {len(cands)} {by_plat}; no nearby event: {sum(not r['nearby_events'] for r in cands)}")
