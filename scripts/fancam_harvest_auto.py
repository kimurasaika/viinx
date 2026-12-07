"""Scripted (no-LLM) fancam harvest for the periodic update. Replaces the Haiku harvest step.

- YouTube: templated searches for every event in the window (default: events in the last 21 days, plus any
  event that still has no approved clip).
- TikTok: lists the uploads of every account that already produced an approved TikTok clip, plus the member
  and official accounts, and keeps VIINX-related videos posted since the window start.
Writes _research/fancam_work/cand_auto_<YYYYMMDD>.jsonl via scripts/fancam_harvest.py (dedup by URL inside a file;
fancam_merge.py dedups across files and keeps cids stable).

Usage: python -I -X utf8 scripts/fancam_harvest_auto.py [--days 21]
"""
import datetime as dt
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FW = ROOT / "_research" / "fancam_work"
HARVEST = [sys.executable, "-I", "-X", "utf8", str(ROOT / "scripts" / "fancam_harvest.py")]
OFFICIAL = ["viinxofficial.th", "ao.viinx", "kamii.viinx", "kaori.viinx", "kwankaw.viinx", "love.viinx",
            "queen.viinx", "tanoon.viinx", "yuchan.viinx"]
REL = re.compile(r"viinx|v!nx|วิงซ์", re.I)


def clean(name):
    name = re.sub(r"[^\w\s:.#&'-]", " ", name)          # drop brackets, emoji, fancy symbols
    name = re.sub(r"[぀-ヿ一-鿿]+", " ", name)  # drop Japanese
    return re.sub(r"\s+", " ", name).strip()


def main():
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 21
    today = dt.date.today()
    since = today - dt.timedelta(days=days)
    out = f"auto_{today:%Y%m%d}"
    events = json.loads((FW / "events.json").read_text(encoding="utf-8"))
    fc_p = ROOT / "_research" / "fancams.json"
    clips = json.loads(fc_p.read_text(encoding="utf-8"))["clips"] if fc_p.exists() else []
    have = {c["event"] for c in clips if c["status"] != "rejected"}
    window = [e for e in events if dt.date.fromisoformat(e["date"]) >= since or e["slug"] not in have]
    print(f"events to search: {len(window)}", flush=True)

    queries = []
    for e in window:
        d = dt.date.fromisoformat(e["date"])
        name = clean(e["name"])
        queries += [f"VIINX {name}", f"{d:%y%m%d} VIINX", f"VIINX fancam {d:%d/%m/%Y}", f"ViiNX {name} fancam"]
    if "--dry" in sys.argv:
        print(*queries[:8], f"... {len(queries)} queries", sep="\n")
        return
    for i in range(0, len(queries), 6):
        subprocess.run(HARVEST + [out, "search", *queries[i:i + 6], "--n", "25"], timeout=1800)

    # TikTok accounts
    tiktok_accts = sorted({c["url"].split("/@")[1].split("/")[0] for c in clips
                           if c["platform"] == "tiktok" and c["status"] != "rejected"} | set(OFFICIAL))
    seen = set()
    for f in FW.glob("cand_*.jsonl"):
        seen |= {json.loads(l)["url"] for l in f.read_text(encoding="utf-8").splitlines() if l.strip()}
    new_urls = []
    for a in tiktok_accts:
        p = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-J", "--no-warnings",
                            "--playlist-end", "60", f"https://www.tiktok.com/@{a}"],
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        try:
            entries = (json.loads(p.stdout) or {}).get("entries") or []
        except json.JSONDecodeError:
            entries = []
        for x in entries:
            if not x:
                continue
            u =(x.get("url") or "").split("?")[0]
            try:
                posted = dt.datetime.fromtimestamp(int(u.rsplit("/", 1)[1]) >> 32).date()
            except ValueError:
                continue
            if u in seen or posted < since:
                continue
            if REL.search(x.get("title") or "") or a in OFFICIAL:
                new_urls.append(u)
                seen.add(u)
        print(f"tiktok @{a}: {len(entries)} listed", flush=True)
    for i in range(0, len(new_urls), 20):
        subprocess.run(HARVEST + [out, "urls", *new_urls[i:i + 20]], timeout=1800)
    print(f"done: queries {len(queries)}, new tiktok urls {len(new_urls)} -> cand_{out}.jsonl")


if __name__ == "__main__":
    main()
