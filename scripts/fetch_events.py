"""Fetch every past Idol Track event that VIINX played since the current lineup debuted.

Writes _research/viinx_events.json: [{slug, name, date, venue, programs:[{type, start, end}]}].
Uses the public Idol Track MCP endpoint (same one src/lib/idoltrack.js uses), batched
politely (5 calls per request, 2 s pause, honours 429 Retry-After).
Only events of the last RECENT_DAYS are re-fetched; older ones are kept from the existing file (212+ past
events in one go always ends in 429). Schedules that fail to load keep their previous entry.
Run: python -I scripts/fetch_events.py [--full]  (from the project root; --full re-fetches everything)
"""
import datetime
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "_research" / "viinx_events.json"
ENDPOINT = "https://idoltrack.thaicyberpoint.com/mcp"
GROUP_ID = 1096
SINCE = "2026-07-05"
RECENT_DAYS = 30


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
            # the server often says "1" and then refuses again, so never wait less than our own backoff
            wait = max(int(e.headers.get("Retry-After") or 0), 10 * (attempt + 1))
            print("429, waiting", wait, "s")
            time.sleep(wait)
    out.sort(key=lambda x: x["id"])
    return [x["result"]["structuredContent"] if "result" in x else None for x in out]


# list_events caps at 200 results, so query one month window at a time (2026-12-21 run:
# a single call silently dropped the oldest events once past events exceeded 200).
old = {e["slug"]: e for e in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else {}
today = datetime.date.today()
first = datetime.date.fromisoformat(SINCE)
if old and "--full" not in sys.argv:
    first = max(first, today - datetime.timedelta(days=RECENT_DAYS))
windows = []
d = first
while d <= today:
    nxt = (d.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
    windows.append((d.isoformat(), (nxt - datetime.timedelta(days=1)).isoformat()))
    d = nxt
by_slug = {}
for frm, to in windows:
    got = rpc([("list_events", {"status": "past", "from": frm, "to": to, "limit": 200})])[0]["events"]
    if len(got) >= 200:
        print("WARNING: window", frm, to, "hit the 200 cap")
    for e in got:
        by_slug.setdefault(e["slug"], e)
    time.sleep(2)
events = sorted(by_slug.values(), key=lambda e: e["start_date"])
print("past events since", first, len(events))

listed = {e["slug"] for e in events}
found = [e for slug, e in old.items() if slug not in listed]
print("kept from the existing file", len(found))
for i in range(0, len(events), 5):
    chunk = events[i:i + 5]
    try:
        res = rpc([("get_event_schedule", {"slug": e["slug"], "artist_ids": [GROUP_ID]}) for e in chunk])
    except urllib.error.HTTPError as err:
        print("WARNING:", err, "- keeping previous data for", [e["slug"] for e in chunk])
        res = [None] * len(chunk)
    for e, s in zip(chunk, res):
        if s is None:
            print("WARNING: no schedule for", e["slug"], "(kept)" if e["slug"] in old else "(NOT in the file yet, rerun)")
            if e["slug"] in old:
                found.append(old[e["slug"]])
            continue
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
