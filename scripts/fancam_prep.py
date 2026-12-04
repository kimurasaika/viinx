"""Prepare inputs for the fancam matching pipeline -> _research/fancam_work/.

Writes:
  events.json   - 39 VIINX events (slug, name, date, venue, stage times)
  members.json  - lineup with name aliases for title matching
  cards.json    - every member event card (id, member, candidate events, photos)
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "_research" / "fancam_work"
WORK.mkdir(parents=True, exist_ok=True)

events = json.loads((ROOT / "_research" / "viinx_events.json").read_text(encoding="utf-8"))
members = json.loads((ROOT / "src" / "data" / "members.json").read_text(encoding="utf-8"))

EXTRA_ALIASES = {
    "yu-chan": ["Yuchan", "Yu Chan", "Yu-chan", "YuChan", "ยูจัง", "ยู"],
    "kwankaw": ["Kwankhao", "Khwankhao", "Kwan Kaw", "ขวัญข้าว", "ข้าว"],
    "tanoon": ["Tanoon", "Ta-noon", "ตะหนุน", "หนุน"],
    "kamii": ["Kami", "Kamii", "คามิ"],
    "queen": ["Queen", "ควีน"],
    "love": ["Love", "เลิฟ"],
    "kaori": ["Kaori", "คาโอริ"],
    "ao": ["Ao", "อาโอะ", "อาโอ"],
}

ev_out = [{
    "slug": e["slug"], "name": e["name"], "date": e["date"], "venue": e["venue"],
    "stage": [p for p in e.get("programs", []) if p.get("type") == "Stage"],
} for e in events]

mem_out = [{
    "slug": m["slug"], "name": m["name"], "nameTh": m["nameTh"], "x": m["x"],
    "aliases": sorted({m["name"], m["nameTh"], m["x"], *EXTRA_ALIASES.get(m["slug"], [])}),
} for m in members]

slug_by_url = {f"https://idoltrack.thaicyberpoint.com/event/{e['slug']}": e["slug"] for e in events}
cards = []
for m in members:
    for c in m["eventSets"]:
        if not c["events"]:
            continue
        cards.append({
            "id": f"{m['slug']}:{c['date']}",
            "member": m["slug"],
            "events": [slug_by_url[e["url"]] for e in c["events"]],
            "photos": c.get("allPhotos") or [{"photo": c["photo"], "post": c["post"], "date": c["postDate"]}],
        })

for name, data in (("events", ev_out), ("members", mem_out), ("cards", cards)):
    (WORK / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"events {len(ev_out)}  members {len(mem_out)}  cards {len(cards)}  -> {WORK}")
