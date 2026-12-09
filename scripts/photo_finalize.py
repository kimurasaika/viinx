"""Photo -> event: combine Sonnet (pmatch_*), Opus (popus_*) and Master's audit -> _research/photo_events.json,
and render the photo audit page _research/fancam_work/photos/photo_audit.html.

audit file (exported from the page): photos/photo_audit_decisions.json
  {pid: {"ok": true}} | {pid: {"ok": false}} | {pid: {"ok": true, "event": slug|"promo"}}  (Master's correction)
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FW = ROOT / "_research" / "fancam_work"
PW = FW / "photos"
THRESHOLD = 0.8

photos = {p["pid"]: p for p in json.loads((PW / "photos.json").read_text(encoding="utf-8"))}
refs = json.loads((PW / "refs.json").read_text(encoding="utf-8"))
events = {e["slug"]: e for e in json.loads((FW / "events.json").read_text(encoding="utf-8"))}
names = {m["slug"]: m["name"] for m in json.loads((FW / "members.json").read_text(encoding="utf-8"))}
audit_p = PW / "photo_audit_decisions.json"
audit = json.loads(audit_p.read_text(encoding="utf-8")) if audit_p.exists() else {}

dec = {}
for f in sorted(PW.glob("pmatch_*.json")):
    for m in json.loads(f.read_text(encoding="utf-8")):
        dec[m["pid"]] = {**m, "by": "sonnet"}
for f in sorted(PW.glob("popus_[0-9]*.json")):
    for m in json.loads(f.read_text(encoding="utf-8")):
        dec[m["pid"]] = {**m, "by": "opus"}

result, pending = {}, []
for pid, m in dec.items():
    if m["by"] == "sonnet" and m.get("confidence", 0) < THRESHOLD:
        pending.append(pid)
    ev = m.get("event") if m["verdict"] == "event" else None
    kind = "event" if ev else ("promo" if m["verdict"] == "promo" else "unknown")
    status = m["by"]
    a = audit.get(pid)
    if a is not None:
        if "event" in a:
            ev = None if a["event"] in ("promo", "unknown") else a["event"]
            kind = "event" if ev else a["event"]
        status = "approved" if a.get("ok") else "rejected"
        if not a.get("ok"):
            ev, kind = None, "unknown"
    result[pid] = {"event": ev, "kind": kind, "confidence": m.get("confidence"), "status": status,
                   "evidence": m.get("evidence", "")}
(ROOT / "_research" / "photo_events.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------- audit page ----------
E = html.escape
groups = {}
for pid, r in result.items():
    key = r["event"] or r["kind"]
    groups.setdefault(key, []).append(pid)
order = sorted(groups, key=lambda k: events[k]["date"] if k in events else "9999" + k)
opts_all = "".join(f'<option value="{s}">{E(e["date"])} {E(e["name"][:50])}</option>' for s, e in sorted(events.items(), key=lambda x: x[1]["date"]))
rows = []
for key in order:
    if key in events:
        ev = events[key]
        ref = refs.get(key, [])
        ref_html = "".join(f'<img class="ref" src="../{E(c["thumb"])}" title="{E(c["title"])}">' for c in (
            [c for c in ref if c["kind"] == "group"][:3] + [c for c in ref if c["kind"] != "group"][:3]))
        rows.append(f'<h2>{E(ev["date"])} · {E(ev["name"])}</h2><div class="refs"><span class="small">คลิปอ้างอิงของงานนี้:</span>{ref_html or "<i>ไม่มี</i>"}</div>')
    else:
        rows.append(f'<h2>{"รูปโปรโมต / ไม่ใช่งาน" if key == "promo" else "ระบุงานไม่ได้"}</h2>')
    rows.append('<div class="grid">')
    for pid in sorted(groups[key], key=lambda x: (photos[x]["post_date"], x)):
        p, r = photos[pid], result[pid]
        low = int((r["confidence"] or 0) < THRESHOLD or r["status"] == "opus")
        rows.append(f'''<div class="ph" data-pid="{E(pid)}" data-low="{low}">
 <a href="{E(p["post_url"])}" target="_blank"><img src="../{E(p["file"])}" loading="lazy"></a>
 <div class="small"><b>{E(names[p["member"]])}</b> · ลงรูป {E(p["post_date"])} · conf {r["confidence"]} · {r["status"]}</div>
 <div class="small ev">{E(r["evidence"][:140])}</div>
 <div class="btns"><button class="ok">✅</button><button class="ng">❌</button>
  <select class="fix"><option value="">แก้เป็นงาน…</option><option value="promo">รูปโปรโมต / ไม่ใช่งาน</option>{opts_all}</select></div></div>''')
    rows.append("</div>")

page = f'''<!DOCTYPE html><html lang="th"><meta charset="utf-8"><title>VIINX photo audit</title>
<style>
body{{background:#120f24;color:#f1eefc;font:14px system-ui,sans-serif;margin:0;padding:1rem 1.5rem 6rem}}
a{{color:#a9c6ff}} h2{{border-top:1px solid #3a3366;padding-top:1rem;margin-top:2rem;color:#f6a8d8}}
.refs{{display:flex;gap:.4rem;align-items:center;flex-wrap:wrap;margin-bottom:.6rem}} .ref{{height:90px;border-radius:6px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:.7rem}}
.ph{{background:#231e42;border-radius:10px;padding:.5rem;border:2px solid transparent}}
.ph img{{width:100%;border-radius:8px}} .small{{font-size:12px;color:#b4acd8}} .ev{{min-height:2.4em}}
.ph.ok{{border-color:#5fd38d}} .ph.ng{{border-color:#ff6b81;opacity:.6}} .ph.fx{{border-color:#f6c35f}}
button,select{{background:#1b1734;color:#f1eefc;border:1px solid #3a3366;border-radius:8px;padding:.2rem .5rem;cursor:pointer}}
select{{width:100%;margin-top:.3rem;font-size:12px}}
#bar{{position:fixed;bottom:0;left:0;right:0;background:#1b1734;padding:.7rem 1.5rem;border-top:1px solid #3a3366}}
</style>
<h1>VIINX photo → event audit</h1>
<p class="small">{len(result)} รูป · ✅ = งานถูก · ❌ = ผิดแต่ไม่รู้ว่างานไหน · เลือกในช่อง "แก้เป็นงาน…" ถ้ารู้งานที่ถูก ·
เทียบชุดในรูปกับคลิปอ้างอิงด้านบนของแต่ละงาน · บันทึกในเบราว์เซอร์อัตโนมัติ</p>
{"".join(rows)}
<div id="bar"><button id="exp">⬇ Export photo_audit_decisions.json</button> <span id="cnt"></span>
 <label class="small"><input type="checkbox" id="hide" checked> ซ่อนอันที่ตรวจแล้ว</label>
 <label class="small"><input type="checkbox" id="low"> เฉพาะที่ไม่มั่นใจ</label></div>
<script>
const KEY='viinx-photo-audit', SEED={json.dumps(audit, ensure_ascii=False)};
const d={{...SEED,...JSON.parse(localStorage.getItem(KEY)||'{{}}')}};  // saved decisions + this browser's
const save=()=>{{localStorage.setItem(KEY,JSON.stringify(d));paint()}};
function paint(){{document.querySelectorAll('.ph').forEach(el=>{{const x=d[el.dataset.pid];
 el.classList.toggle('ok',!!x&&x.ok===true&&!x.event);el.classList.toggle('ng',!!x&&x.ok===false);el.classList.toggle('fx',!!x&&!!x.event);
 el.style.display=((document.getElementById('hide').checked&&x)||(document.getElementById('low').checked&&el.dataset.low!=='1'))?'none':'';
 el.querySelector('.fix').value=(x&&x.event)||'';}});
 document.getElementById('cnt').textContent=`ตรวจแล้ว ${{Object.keys(d).length}} / ${{document.querySelectorAll('.ph').length}}`;}}
document.querySelectorAll('.ph').forEach(el=>{{const id=el.dataset.pid;
 el.querySelector('.ok').onclick=()=>{{d[id]={{ok:true}};save()}};
 el.querySelector('.ng').onclick=()=>{{d[id]={{ok:false}};save()}};
 el.querySelector('.fix').onchange=e=>{{if(e.target.value)d[id]={{ok:true,event:e.target.value}};else delete d[id];save()}};}});
document.getElementById('hide').onchange=paint;document.getElementById('low').onchange=paint;
document.getElementById('exp').onclick=()=>{{const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,1)],{{type:'application/json'}}));
 a.download='photo_audit_decisions.json';a.click()}};
paint();
</script></html>'''
(PW / "photo_audit.html").write_text(page, encoding="utf-8")
cnt = {}
for r in result.values():
    cnt[r["kind"]] = cnt.get(r["kind"], 0) + 1
print(f"photos {len(result)} {cnt}; pending Opus {len(pending)}")
