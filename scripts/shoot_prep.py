"""List events whose photo post dates are not yet grouped into shoots (photos/shoots.json) -> photos/shoots_input.json."""
import collections, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
PW = ROOT / "_research" / "fancam_work" / "photos"
ph = {p["pid"]: p for p in json.loads((PW / "photos.json").read_text(encoding="utf-8"))}
pe = json.loads((ROOT / "_research" / "photo_events.json").read_text(encoding="utf-8"))
shoots = json.loads((PW / "shoots.json").read_text(encoding="utf-8")) if (PW / "shoots.json").exists() else {}
ev = collections.defaultdict(lambda: collections.defaultdict(list))
for pid, r in pe.items():
    if r["event"] and pid in ph:
        ev[r["event"]][ph[pid]["post_date"]].append({"pid": pid, "member": ph[pid]["member"], "file": ph[pid]["file"]})
todo = []
for e, g in sorted(ev.items()):
    known = {d for sh in shoots.get(e, []) for d in sh["post_dates"]}
    if len(g) >= 2 and set(g) - known:
        todo.append({"event": e, "existing_shoots": shoots.get(e, []),
                     "post_dates": [{"post_date": d, "photos": ps} for d, ps in sorted(g.items())]})
(PW / "shoots_input.json").write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"events needing shoot grouping: {len(todo)}")
