"""Prepare photo -> event matching (Sonnet/Opus) -> _research/fancam_work/photos/.

photos.json : every member photo (pid, member, status, post_date, file, caption, candidate events 0-21 days before post)
refs.json   : per event, approved clips (cid, kind, members, thumb file) = outfit/stage reference
"""
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FW = ROOT / "_research" / "fancam_work"
OUT = FW / "photos"
OUT.mkdir(exist_ok=True)
IMG = FW / "img"

events = json.loads((FW / "events.json").read_text(encoding="utf-8"))
members = json.loads((ROOT / "src" / "data" / "members.json").read_text(encoding="utf-8"))
texts_p = ROOT / "_research" / "x_post_text.json"
texts = json.loads(texts_p.read_text(encoding="utf-8")) if texts_p.exists() else {}
clips = json.loads((ROOT / "_research" / "fancams.json").read_text(encoding="utf-8"))["clips"]

photos, jobs = [], []
for m in members:
    for p in m["photos"]:
        media = p["src"].split("/media/")[1].split("?")[0]
        sid = p["post"].rsplit("/", 1)[1]
        post = dt.date.fromisoformat(p["date"])
        cands = [e["slug"] for e in events if 0 <= (post - dt.date.fromisoformat(e["date"])).days <= 21]
        f = f"img/x_{media}.jpg"
        jobs.append((p["src"].replace("name=large", "name=small"), IMG / f"x_{media}.jpg"))
        photos.append({
            "pid": f"{m['slug']}:{media}", "member": m["slug"], "status": sid, "post_url": p["post"],
            "post_date": p["date"], "file": f, "caption": (texts.get(sid) or {}).get("text", ""),
            "candidate_events": cands,
        })


def fetch(url, path):
    if path.exists():
        return
    try:
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
    except Exception as e:  # noqa: BLE001
        print("img fail", path.name, e)


with cf.ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda j: fetch(*j), jobs))

refs = {}
for c in clips:
    if c["status"] == "rejected":
        continue
    refs.setdefault(c["event"], []).append({"cid": c["cid"], "kind": c["kind"], "members": c["members"],
                                            "thumb": f"img/{c['cid']}.jpg", "title": c["title"][:100]})
(OUT / "photos.json").write_text(json.dumps(photos, ensure_ascii=False, indent=1), encoding="utf-8")
(OUT / "refs.json").write_text(json.dumps(refs, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"photos {len(photos)}, with caption {sum(bool(p['caption']) for p in photos)}, events with refs {len(refs)}/{len(events)}")
