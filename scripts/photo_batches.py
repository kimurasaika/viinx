"""Photo -> event, incremental: group photos with no decision yet by post date into Sonnet batches,
and (--opus) collect low-confidence post-date groups for the Opus recheck.
Usage: python -I -X utf8 scripts/photo_batches.py            -> photos/batch_<tag>_<i>.json
       python -I -X utf8 scripts/photo_batches.py --opus     -> photos/popus_input_<tag>.json
"""
import collections, datetime as dt, json, pathlib, sys
PW = pathlib.Path(__file__).resolve().parent.parent / "_research" / "fancam_work" / "photos"
tag = f"{dt.date.today():%Y%m%d}"
photos = {p["pid"]: p for p in json.loads((PW / "photos.json").read_text(encoding="utf-8"))}
dec = {}
for f in sorted(PW.glob("pmatch_*.json")) + sorted(PW.glob("popus_[0-9]*.json")):
    for m in json.loads(f.read_text(encoding="utf-8")):
        dec[m["pid"]] = m
if "--opus" not in sys.argv:
    todo = sorted((p for pid, p in photos.items() if pid not in dec), key=lambda p: (p["post_date"], p["member"]))
    out, cur = [], []
    for p in todo:
        if len(cur) >= 85 and p["post_date"] != cur[-1]["post_date"]:
            out.append(cur); cur = []
        cur.append(p)
    if cur:
        out.append(cur)
    for i, b in enumerate(out, 1):
        (PW / f"batch_{tag}_{i}.json").write_text(json.dumps([{k: p[k] for k in ("pid", "member", "post_date", "file",
            "candidate_events")} for p in b], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"undecided photos {len(todo)} -> batches: {' '.join(f'batch_{tag}_{i}' for i in range(1, len(out) + 1)) or '(none)'}")
else:
    new = {}
    for f in sorted(PW.glob(f"pmatch_{tag}_*.json")):
        for m in json.loads(f.read_text(encoding="utf-8")):
            new[m["pid"]] = m
    g = collections.defaultdict(list)
    for pid, m in new.items():
        g[photos[pid]["post_date"]].append(pid)
    groups = [{"post_date": d, "candidate_events": photos[ids[0]]["candidate_events"],
               "all_confident": all(new[i]["confidence"] >= 0.8 for i in ids),
               "photos": [{"pid": i, "member": photos[i]["member"], "file": photos[i]["file"], "sonnet": new[i]} for i in ids]}
              for d, ids in sorted(g.items())]
    (PW / f"popus_input_{tag}.json").write_text(json.dumps(groups, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"popus_input_{tag}.json: {sum(not x['all_confident'] for x in groups)} groups to recheck -> Opus writes popus_{tag}.json")
