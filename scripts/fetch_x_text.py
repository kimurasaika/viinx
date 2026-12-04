"""Fetch caption text of every scraped VIINX X post via the public embed (syndication) endpoint.
Gentle: ~1 request/second, resumable. Output: _research/x_post_text.json {status_id: {text, created_at}}"""
import json, pathlib, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
raw = json.loads((ROOT / "_research" / "x_posts_raw.json").read_text(encoding="utf-8"))
out_p = ROOT / "_research" / "x_post_text.json"
out = json.loads(out_p.read_text(encoding="utf-8")) if out_p.exists() else {}
todo = [s for s in raw if s not in out]
print(f"todo {len(todo)} / {len(raw)}", flush=True)
for i, sid in enumerate(todo, 1):
    u = f"https://cdn.syndication.twimg.com/tweet-result?id={sid}&lang=en&token=4"
    for attempt in range(3):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20))
            out[sid] = {"text": d.get("text", ""), "created_at": d.get("created_at")}
            break
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                out[sid] = {"error": str(e)[:100]}
            time.sleep(5 * (attempt + 1))
    if i % 25 == 0:
        out_p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{i}/{len(todo)}", flush=True)
    time.sleep(1)
out_p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("done", sum("text" in v for v in out.values()), "ok,", sum("error" in v for v in out.values()), "errors")
