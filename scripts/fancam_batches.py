"""Split candidates that have no decision yet into Sonnet batch files (incremental runs).

Candidates uploaded before the first event are auto-rejected (matches_0pre_<date>.json).
Writes _research/fancam_work/batch_<tag>_<i>.json and prints the file names.
Usage: python -I -X utf8 scripts/fancam_batches.py [--size 80]
"""
import datetime as dt
import json
import pathlib
import sys

FW = pathlib.Path(__file__).resolve().parent.parent / "_research" / "fancam_work"
size = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 80
tag = f"{dt.date.today():%Y%m%d}"

decided = set()
for f in list(FW.glob("matches_*.json")) + list(FW.glob("opus_[0-9]*.json")):
    decided |= {m["cid"] for m in json.loads(f.read_text(encoding="utf-8"))}
cands = [c for c in json.loads((FW / "candidates.json").read_text(encoding="utf-8")) if c["cid"] not in decided]
first = min(e["date"] for e in json.loads((FW / "events.json").read_text(encoding="utf-8"))).replace("-", "")
pre = [c for c in cands if (c["upload_date"] or "99") < first]
if pre:
    (FW / f"matches_0pre_{tag}.json").write_text(json.dumps([{"cid": c["cid"], "verdict": "reject", "event": None,
        "kind": None, "members": [], "confidence": 1.0, "evidence": "uploaded before first event"} for c in pre], indent=1),
        encoding="utf-8")
rest = sorted([c for c in cands if c not in pre], key=lambda c: c["upload_date"] or "")
keep = ("cid", "platform", "url", "title", "uploader", "upload_date", "duration", "description", "title_dates",
        "nearby_events", "thumb_file")
names = []
for i in range(0, len(rest), size):
    name = f"batch_{tag}_{i // size + 1}"
    (FW / f"{name}.json").write_text(json.dumps([{k: c.get(k) for k in keep} for c in rest[i:i + size]],
                                                ensure_ascii=False, indent=1), encoding="utf-8")
    names.append(name)
print(f"undecided {len(cands)}: auto-rejected {len(pre)}, batches: {' '.join(names) or '(none)'}")

# --opus: after Sonnet wrote matches_<tag>_*.json, collect its low-confidence items for the Opus recheck
if "--opus" in sys.argv:
    cand = {c["cid"]: c for c in json.loads((FW / "candidates.json").read_text(encoding="utf-8"))}
    items = []
    for f in sorted(FW.glob(f"matches_{tag}_*.json")):
        for m in json.loads(f.read_text(encoding="utf-8")):
            if m["confidence"] < 0.8:
                items.append({"sonnet": m, "reason": "low confidence", **{k: cand[m["cid"]].get(k) for k in keep}})
    (FW / f"opus_input_{tag}.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"opus_input_{tag}.json: {len(items)} items -> Opus writes opus_{tag}.json")
