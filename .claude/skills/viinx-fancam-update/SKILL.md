---
name: viinx-fancam-update
description: Periodic update of the VIINX fan site's event data - new Idol Track events, new fancams (YouTube/Shorts/TikTok) matched to events and members, new official X photos matched to events - then a Master audit and a rebuild. Use when Master asks to update/refresh fancams, find new fancams, add new events or photos, or run the weekly VIINX update.
---

# VIINX fancam + photo update (incremental)

Pipeline: scripted harvest -> Sonnet match -> Opus recheck (confidence < 0.8) -> Master audits -> rebuild.
All work files live in `_research/fancam_work/` (git-ignored). Run Python as `python -I -X utf8` from `E:\projects\viinx`.
IDs are stable across runs (candidates keep their `cNNN`, photos their `member:media`), so earlier decisions and
Master's audits are never lost; each run only processes what has no decision yet. Report to Master in Thai.

## 0. Preconditions
- `python -I -m pip install -U yt-dlp` first (TikTok extraction breaks on old versions; >= 2026.11.23 works).
- Never deploy or unpause the Vercel project unless Master says so. Never commit without being asked.

## 1. Events
`python -I scripts/fetch_events.py` (Idol Track, polite, may 429 for ~10 min) then
`python -I -X utf8 scripts/fancam_prep.py` (refreshes events.json / members.json / cards.json).

## 2. New X photos (needs the logged-in BrowserOS neo browser)
Only if VIINX posted new member photos since the last run (`_research/x_posts_raw.json` newest date).
In neo open `https://x.com/search?q=from%3AVIINX_Thailand%20filter%3Aimages&f=live` (the /media tab shows only videos since 2026-12; found by the 12-07 run), scroll until reaching already-known status ids, collect
`{status_id: [YYYY-MM-DD, member name from caption, [media ids]]}` and merge into `x_posts_raw.json`.
X rate-limits after ~8 heavy scroll passes: save progress, continue later. Then
`python -I -X utf8 scripts/fetch_x_text.py` (captions via the public embed endpoint, resumable).

## 3. Fancam harvest (no LLM needed)
`python -I -X utf8 scripts/fancam_harvest_auto.py --days 21` (run in background, ~10-30 min): templated YouTube
searches for recent events and events without clips + uploads of every TikTok account that already produced an
approved clip and the member/official accounts. Then `python -I -X utf8 scripts/fancam_merge.py`
(dedup, stable cids, thumbnails). Optional extra breadth: spawn Haiku agents with `fancam_harvest.py` queries.

## 4. Match fancams
`python -I -X utf8 scripts/fancam_batches.py` -> prints `batch_<tag>_<i>` names.
For each batch spawn a Sonnet agent (model sonnet, background):
"Read E:\projects\viinx\_research\fancam_work\SONNET_BRIEF.md (incl. the TikTok section) and follow it exactly. Input
batch_<tag>_<i>.json, output matches_<tag>_<i>.json."
When all are done: `python -I -X utf8 scripts/fancam_batches.py --opus` -> `opus_input_<tag>.json`; spawn one Opus
agent per ~40 items: "Read OPUS_TT_BRIEF.md and follow it; input opus_input_<tag>.json, output opus_<tag>.json"
(split the input file first if larger). Then `python -I -X utf8 scripts/fancam_finalize.py`.
Songs: `python -I -X utf8 scripts/fancam_songs_fetch.py` (yt-dlp metadata for new YouTube clips) then
`python -I -X utf8 scripts/fancam_songs.py --show` -> `_research/fancam_songs.json`. Rules: song name in title;
>= 400 s = "ทั้งเซ็ต"; walk-back / after-booth / cheki = "Booth" (Master 2026-12-07); clips it cannot decide stay
blank (no song shown) - never guess. A new song needs a regex in SONGS and its date range in
scripts/fancam_songs_audio.py ERAS. Optional for undecided clips from before Oct 2026 only: audio match
(scripts/fancam_songs_audio.py, audio in E:\projects\viinx-audio); with 4+ songs in the setlist it is unreliable (4/13).
Hand decisions go in songs/manual.json.

## 5. Match photos (only if step 2 added photos)
`python -I -X utf8 scripts/build_data.py` FIRST (photo_prep reads the photo list from members.json), then
`python -I -X utf8 scripts/photo_prep.py` and `python -I -X utf8 scripts/photo_batches.py`; per batch a Sonnet agent:
"Read photos/PHOTO_BRIEF.md and follow it; input photos/batch_<tag>_<i>.json, output photos/pmatch_<tag>_<i>.json".
Then `python -I -X utf8 scripts/photo_batches.py --opus` and an Opus agent: "Read photos/POPUS_BRIEF.md and follow
it; input photos/popus_input_<tag>.json, output photos/popus_<tag>.json". Then `python -I -X utf8 scripts/photo_finalize.py`.
Shoots: `python -I -X utf8 scripts/shoot_prep.py` lists events whose photos have post dates not yet in
photos/shoots.json; if any, spawn an Opus agent: "Read photos/SHOOTS_BRIEF.md and follow it, input
photos/shoots_input.json; UPDATE photos/shoots.json (keep existing entries, add the new post dates)".

## 6. Master audit
Open in neo: `file:///E:/projects/viinx/_research/fancam_work/audit.html` (clips) and
`file:///E:/projects/viinx/_research/fancam_work/photos/photo_audit.html` (photos). Tell Master to tick
"ซ่อนอันที่ตรวจแล้ว" so only new items show. When Master says done, do NOT dump localStorage into context:
click the page's Export button via neo (`document.getElementById('exp').click()`), move the newest
`C:\Users\jimmy\Downloads\audit_decisions*.json` -> `_research/fancam_work/audit_decisions.json` (and
`photo_audit_decisions*.json` -> `photos/photo_audit_decisions.json`), then re-run both finalize scripts.
Audit entries may carry corrections (`kind`, `members`, `event`) - finalize applies them.

## 7. Rebuild + check
`python -I -X utf8 scripts/build_data.py`, dev server `npx astro dev --background` (port 4321), open a member
page in neo and screenshot. Report counts (new events, new clips, new photos, still-uncertain) to Master.
The local build refreshes `src/data/idoltrack-cache.json` (fallback schedule used when Idol Track is down during a
Vercel build). Always include it in the commit with the data files (Master OK 2026-12-06) so the fallback stays fresh.
Since 2026-12-06 the Vercel project is Git-connected: pushing `main` deploys production.
Go-live flow (Master 2026-12-06): commit locally, give Master the local preview (dev server, phone URL
http://192.168.1.45:4321) + the counts, and WAIT. Only after Master has checked it and says OK: `git push origin main`,
then confirm the new Vercel deployment is READY and the live site shows the new data.

## Rules learned (keep in briefs)
- Group clips go to every member's card; cards with no clip show no fancam button.
- Walk-back-after-show clips count (as group clips when everyone is in them).
- Same-day events are shown as one combined card (split photo).
- Off-list events (not in Idol Track, e.g. Manga Multiverse 09-24) -> reject.
- La Famiglia (08-01 slug) spans 08-01 and 08-02.
