"""Fetch every past Idol Track event that VIINX played since the current lineup debuted.

Writes _research/viinx_events.json: [{slug, name, date, venue, programs:[{type, start, end}]}].
Uses the public Idol Track MCP endpoint (same one src/lib/idoltrack.js uses), batched
politely (5 calls per request, 2 s pause, honours 429 Retry-After).
Run: python -I scripts/fetch_events.py  (from the project root)
"""
import json
import pathlib
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "_research" / "viinx_events.json"
ENDPOINT = "https://idoltrack.thaicyberpoint.com/mcp"
GROUP_ID = 1096
SINCE = "2026-07-05"


def rpc(calls):
    body = [{"jsonrpc": "2.0", "id": i + 1, "method": "tools/call",
             "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
    req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(), headers={
        "Content-Type": "application/json", "Accept": "application/json",
        "User-Agent": "viinx-fan-site (data script)"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5:
                raise
            wait = int(e.headers.get("Retry-After") or 10 * (attempt + 1))
            print("429, waiting", wait, "s")
            time.sleep(wait)
    out.sort(key=lambda x: x["id"])
    return [x["result"]["structuredContent"] if "result" in x else None for x in out]


events = rpc([("list_events", {"status": "past", "from": SINCE, "limit": 200})])[0]["events"]
print("past events since", SINCE, len(events))

found = []
for i in range(0, len(events), 5):
    chunk = events[i:i + 5]
    res = rpc([("get_event_schedule", {"slug": e["slug"], "artist_ids": [GROUP_ID]}) for e in chunk])
    for e, s in zip(chunk, res):
        progs = [p for p in (s or {}).get("programs", []) if not p.get("cancelled")]
        if progs:
            found.append({
                "slug": e["slug"], "name": e["name"], "date": e["start_date"],
                "venue": progs[0].get("venue") or progs[0].get("stage"),
                "programs": [{"type": p.get("type"), "start": p["start"], "end": p["end"]} for p in progs],
            })
    time.sleep(2)

found.sort(key=lambda x: x["date"])
OUT.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
print("VIINX events", len(found), found[0]["date"] if found else "", found[-1]["date"] if found else "")
