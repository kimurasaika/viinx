"""Stage 4: combine Sonnet matches + Opus rechecks (+ Master's audit decisions) -> _research/fancams.json
and render the local audit page _research/fancam_work/audit.html.

Inputs (all in _research/fancam_work/):
  candidates.json, cards.json, events.json, members.json
  matches_*.json  Sonnet: [{cid, verdict, event, kind, members, confidence, evidence}]
  opus_*.json     Opus recheck, same shape (overrides Sonnet for that cid)
  audit_decisions.json (optional, exported from audit.html): {cid: {"ok": true|false, "note": str}}
Status per clip: auto (Sonnet >= threshold) | opus (rechecked by Opus) | approved | rejected
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "_research" / "fancam_work"
THRESHOLD = 0.8


def load(name, default=None):
    p = WORK / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


cands = {c["cid"]: c for c in load("candidates.json")}
cards = load("cards.json")
events = {e["slug"]: e for e in load("events.json")}
members = {m["slug"]: m for m in load("members.json")}
decisions = load("audit_decisions.json", {})

match = {}
for f in sorted(WORK.glob("matches_*.json")):
    for m in json.loads(f.read_text(encoding="utf-8")):
        match[m["cid"]] = {**m, "by": "sonnet"}
for f in sorted(WORK.glob("opus_[0-9]*.json")):
    for m in json.loads(f.read_text(encoding="utf-8")):
        match[m["cid"]] = {**m, "by": "opus"}

clips, pending = [], []
for cid, m in match.items():
    c = cands[cid]
    if m["by"] == "sonnet" and m.get("confidence", 0) < THRESHOLD:
        pending.append(cid)  # waiting for Opus
        continue
    if m["verdict"] != "match" or not m.get("event"):
        continue
    status = "opus" if m["by"] == "opus" else "auto"
    d = decisions.get(cid)
    if d is not None:
        status = "approved" if d.get("ok") else "rejected"
        m = {**m, **{k: d[k] for k in ("event", "kind", "members") if k in d}}  # Master's corrections
    clips.append({
        "cid": cid, "url": c["url"], "platform": c["platform"], "title": c["title"], "uploader": c["uploader"],
        "upload_date": c["upload_date"], "event": m["event"], "kind": m["kind"],
        "members": m.get("members", []), "confidence": m.get("confidence"), "evidence": m.get("evidence", ""),
        "by": m["by"], "status": status, "thumb": c["thumb_file"],
    })
clips.sort(key=lambda x: (events[x["event"]]["date"], x["event"], x["kind"] != "group", x["cid"]))

(ROOT / "_research" / "fancams.json").write_text(json.dumps(
    {"generated_by": "scripts/fancam_finalize.py", "clips": [{k: v for k, v in c.items() if k != "thumb"} for c in clips]},
    ensure_ascii=False, indent=1), encoding="utf-8")

# ---------- audit page ----------
photos_by_event = {}
for card in cards:
    for slug in card["events"]:
        photos_by_event.setdefault(slug, []).append((card["member"], card["photos"][0]["file"], len(card["events"])))

E = html.escape
rows = []
last_ev = None
for c in clips:
    if c["event"] != last_ev:
        last_ev = c["event"]
        ev = events[last_ev]
        ph = "".join(
            f'<figure><img src="{E(f)}" loading="lazy"><figcaption>{E(members[m]["name"])}{"*" if n > 1 else ""}</figcaption></figure>'
            for m, f, n in photos_by_event.get(last_ev, []))
        rows.append(f'<h2>{E(ev["date"])} · {E(ev["name"])}</h2><div class="photos">{ph or "<i>ไม่มีรูปการ์ด</i>"}</div>')
    who = "ทั้งวง" if c["kind"] == "group" else ", ".join(members[m]["name"] for m in c["members"])
    rows.append(f'''<div class="clip" data-cid="{c["cid"]}" data-status="{c["status"]}" data-low="{int((c["confidence"] or 0) < 0.8 or c["by"] == "opus")}">
 <a href="{E(c["url"])}" target="_blank">{f'<img src="{E(c["thumb"])}" loading="lazy">' if c["thumb"] else '<div class="nothumb">TikTok<br>(ไม่มีภาพตัวอย่าง กดเปิดดู)</div>'}</a>
 <div class="meta"><a href="{E(c["url"])}" target="_blank">{E(c["title"][:140])}</a>
  <div class="small">{E(c["platform"])} · {E(c["uploader"])} · upload {E(str(c["upload_date"]))}</div>
  <div><b>{E(who)}</b> · conf {c["confidence"]} · โดย {c["by"]} · <span class="st">{c["status"]}</span></div>
  <div class="small ev">{E(c["evidence"])}</div>
  <div class="btns"><button class="ok">✅ ถูก</button><button class="ng">❌ ผิด</button>
   <input class="note" placeholder="หมายเหตุ (เช่น จริงๆ เป็น Kaori)"></div></div></div>''')

page = f'''<!DOCTYPE html><html lang="th"><meta charset="utf-8"><title>VIINX fancam audit</title>
<style>
body{{background:#120f24;color:#f1eefc;font:14px system-ui,sans-serif;margin:0;padding:1rem 1.5rem 6rem}}
a{{color:#a9c6ff}} h2{{border-top:1px solid #3a3366;padding-top:1rem;margin-top:2rem;color:#f6a8d8}}
.photos{{display:flex;gap:.5rem;flex-wrap:wrap}} figure{{margin:0;text-align:center}} figure img{{height:150px;border-radius:8px}}
figcaption{{font-size:12px;color:#b4acd8}}
.clip{{display:flex;gap:1rem;background:#231e42;border-radius:12px;padding:.6rem;margin:.6rem 0;border:2px solid transparent}}
.clip img,.nothumb{{width:220px;border-radius:8px}} .nothumb{{height:124px;background:#1b1734;display:flex;align-items:center;justify-content:center;text-align:center;color:#b4acd8}} .meta{{flex:1}} .small{{font-size:12px;color:#b4acd8}}
.clip.ok{{border-color:#5fd38d}} .clip.ng{{border-color:#ff6b81;opacity:.6}}
button{{background:#1b1734;color:#f1eefc;border:1px solid #3a3366;border-radius:8px;padding:.3rem .7rem;cursor:pointer;margin-right:.3rem}}
.note{{background:#1b1734;color:#f1eefc;border:1px solid #3a3366;border-radius:8px;padding:.3rem;width:260px}}
#bar{{position:fixed;bottom:0;left:0;right:0;background:#1b1734;padding:.7rem 1.5rem;border-top:1px solid #3a3366}}
</style>
<h1>VIINX fancam audit</h1>
<p class="small">{len(clips)} คลิป · <b style="color:#f6a8d8">ยังไม่ตรวจ {sum(c['cid'] not in decisions for c in clips)}</b> · รอ Opus {len(pending)} · คลิกปุ่ม ✅/❌ ต่อคลิป (บันทึกในเบราว์เซอร์อัตโนมัติ) แล้วกด Export ·
* = การ์ดนั้นครอบคลุมหลายงาน</p>
{"".join(rows)}
<div id="bar"><button id="exp">⬇ Export audit_decisions.json</button> <span id="cnt"></span>
 <label class="small"><input type="checkbox" id="hide" checked> ซ่อนอันที่ตรวจแล้ว</label>
 <label class="small"><input type="checkbox" id="low"> เฉพาะที่ Opus ตรวจ / ไม่มั่นใจ</label></div>
<script>
const KEY='viinx-fancam-audit', SEED={json.dumps(decisions, ensure_ascii=False)};
const d={{...SEED,...JSON.parse(localStorage.getItem(KEY)||'{{}}')}};  // saved decisions + this browser's
const save=()=>{{localStorage.setItem(KEY,JSON.stringify(d));paint()}};
function paint(){{document.querySelectorAll('.clip').forEach(el=>{{const x=d[el.dataset.cid];
 el.classList.toggle('ok',!!x&&x.ok===true);el.classList.toggle('ng',!!x&&x.ok===false);
 el.style.display=((document.getElementById('hide').checked&&x)||(document.getElementById('low').checked&&el.dataset.low!=='1'))?'none':'';
 if(x&&x.note!=null)el.querySelector('.note').value=x.note;}});
 document.getElementById('cnt').textContent=`ตรวจแล้ว ${{Object.keys(d).length}} / ${{document.querySelectorAll('.clip').length}}`;}}
document.querySelectorAll('.clip').forEach(el=>{{const id=el.dataset.cid;
 el.querySelector('.ok').onclick=()=>{{d[id]={{...d[id],ok:true}};save()}};
 el.querySelector('.ng').onclick=()=>{{d[id]={{...d[id],ok:false}};save()}};
 el.querySelector('.note').onchange=e=>{{d[id]={{...d[id],note:e.target.value}};save()}};}});
document.getElementById('hide').onchange=paint;document.getElementById('low').onchange=paint;
document.getElementById('exp').onclick=()=>{{const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,1)],{{type:'application/json'}}));
 a.download='audit_decisions.json';a.click()}};
paint();
</script></html>'''
(WORK / "audit.html").write_text(page, encoding="utf-8")
print(f"clips {len(clips)} (auto {sum(c['status']=='auto' for c in clips)}, opus {sum(c['status']=='opus' for c in clips)}, "
      f"approved {sum(c['status']=='approved' for c in clips)}, rejected {sum(c['status']=='rejected' for c in clips)}); "
      f"pending Opus: {len(pending)} -> {' '.join(pending)}")
