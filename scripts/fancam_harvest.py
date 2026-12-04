"""Fancam candidate harvester (used by the Haiku harvest agents).

Usage:
  python -I -X utf8 scripts/fancam_harvest.py OUT_NAME search "query 1" "query 2" ... [--n 30]
  python -I -X utf8 scripts/fancam_harvest.py OUT_NAME urls URL1 URL2 ...   (YouTube video URLs)
  python -I -X utf8 scripts/fancam_harvest.py OUT_NAME raw FILE.json   (TikTok: list of
      {url, caption, uploader, thumbnail}; upload_date is decoded from the TikTok video id; no relevance filter)

Appends normalized records to _research/fancam_work/cand_<OUT_NAME>.jsonl (dedup by url) and
prints one line per NEW record. Only records that look VIINX-related are kept
(title/description/uploader mentions VIINX, V!NX, วิงซ์ or a member X handle).
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / "_research" / "fancam_work"
RELEVANT = re.compile(r"viinx|v!nx|v!inx|วิงซ์|วิงส์|_viinx", re.I)


def ytdlp_json(target, flat=False):
    cmd = [sys.executable, "-m", "yt_dlp", "-j", "--skip-download", "--no-warnings",
           "--ignore-errors", "--sleep-requests", "0.5"]
    if flat:
        cmd.append("--flat-playlist")
    cmd.append(target)
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=600)
    for line in p.stdout.splitlines():
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            pass
    if p.returncode and not p.stdout.strip():
        print(f"  ! yt-dlp error for {target}: {p.stderr.strip()[-300:]}", file=sys.stderr)


def norm(d, query):
    url = d.get("webpage_url") or d.get("url") or ""
    plat = "tiktok" if "tiktok.com" in url else ("youtube_short" if "/shorts/" in url or (d.get("duration") or 999) <= 70 else "youtube")
    thumb = d.get("thumbnail") or (d.get("thumbnails") or [{}])[-1].get("url")
    if "youtube" in plat and d.get("id"):
        thumb = f"https://i.ytimg.com/vi/{d['id']}/hqdefault.jpg"
    return {
        "platform": plat, "id": d.get("id"), "url": url,
        "title": d.get("title") or "", "uploader": d.get("uploader") or d.get("channel") or "",
        "upload_date": d.get("upload_date"), "duration": d.get("duration"),
        "description": (d.get("description") or "")[:500], "thumbnail": thumb, "query": query,
    }


def main():
    out_name, mode, *rest = sys.argv[1:]
    n = 30
    if "--n" in rest:
        i = rest.index("--n")
        n = int(rest[i + 1])
        rest = rest[:i] + rest[i + 2:]
    out = WORK / f"cand_{out_name}.jsonl"
    seen = set()
    if out.exists():
        seen = {json.loads(l)["url"] for l in out.read_text(encoding="utf-8").splitlines() if l.strip()}
    new = 0
    with out.open("a", encoding="utf-8") as f:
        if mode == "raw":
            import datetime
            for d in json.loads(pathlib.Path(rest[0]).read_text(encoding="utf-8")):
                url = d["url"].split("?")[0]
                if url in seen:
                    continue
                vid = url.rstrip("/").split("/")[-1]
                try:
                    ts = int(vid) >> 32
                    date = datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=7))).strftime("%Y%m%d")
                except ValueError:
                    date = None
                r = {"platform": "tiktok", "id": vid, "url": url, "title": d.get("caption", "")[:200],
                     "uploader": d.get("uploader", ""), "upload_date": date, "duration": d.get("duration"),
                     "description": d.get("caption", "")[:500], "thumbnail": d.get("thumbnail"), "query": d.get("query", "tiktok")}
                seen.add(url)
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                new += 1
                print(f"+ tiktok       {date} {url} | {r['title'][:110]}")
            rest = []
        for item in rest:
            if mode == "search":
                # flat search first (cheap), full metadata only for relevant hits
                hits = [h for h in ytdlp_json(f"ytsearch{n}:{item}", flat=True)
                        if RELEVANT.search((h.get("title") or "") + " " + (h.get("channel") or ""))]
                targets = [h.get("url") or f"https://www.youtube.com/watch?v={h['id']}" for h in hits]
                print(f"# '{item}': {len(hits)} relevant of search")
            else:
                targets = [item]
            for t in targets:
                if t in seen:
                    continue
                for d in ytdlp_json(t):
                    r = norm(d, item if mode == "search" else "url")
                    blob = " ".join([r["title"], r["description"], r["uploader"]])
                    if not RELEVANT.search(blob) or r["url"] in seen:
                        continue
                    seen.add(r["url"]); seen.add(t)
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    new += 1
                    print(f"+ {r['platform']:13} {r['upload_date']} {r['url']} | {r['title'][:110]}")
    print(f"done: {new} new -> {out.name}")


if __name__ == "__main__":
    main()
