"""Builds src/data/members.json and src/data/songs.json from research notes.

Member photos: official @VIINX_Thailand posts (hotlinked from pbs.twimg.com, each linked
back to its source post). Lyrics: official MV descriptions on youtube.com/@VIINX.Thailand.
Run: python -I scripts/build_data.py  (from the project root)
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "_research"
OUT = ROOT / "src" / "data"
OUT.mkdir(parents=True, exist_ok=True)

P = "https://pbs.twimg.com/media/{}?format=jpg&name=large"
S = "https://x.com/VIINX_Thailand/status/{}"

# (media id, status id, date)
PHOTOS = {
    "ao": [("HXe6ntmbkAAVgqg", "2123712956810883375", "2026-11-20"),
           ("HWcmlfhaQAASVd6", "2118704619568431491", "2026-11-06"),
           ("HVNmpeYbYAAjMvq", "2113222834537500968", "2026-10-22"),
           ("HUptWJAbYAA-ftO", "2112408720412176890", "2026-10-20"),
           ("HUpr2n1bUAAmTlX", "2110731418141966415", "2026-10-15"),
           ("HUGie8QasAE60yr", "2109509369503093230", "2026-10-12"),
           ("HUGhe_6bwAAgY8b", "2108928036670189900", "2026-10-10"),
           ("HUFk_RWbkAAZqrM", "2108507765958181287", "2026-10-09"),
           ("HUFOjKBbYAAR8ow", "2108135315990810812", "2026-10-08")],
    "kamii": [("HYm9L6TakAE7_v5", "2128440329569530117", "2026-12-03"),
              ("HX-kGp8acAAjdMT", "2127719358487048240", "2026-12-01"),
              ("HX-gPc4aMAEcrWw", "2127281480103555467", "2026-11-30"),
              ("HX9WVJKbYAAO5zV", "2126267287829115193", "2026-11-27"),
              ("HWcmtW5boAAyGlj", "2118704758643216701", "2026-11-06"),
              ("HV1ekYBakAAqYqm", "2117556389501354017", "2026-11-03"),
              ("HV1cSOvbEAA5i_X", "2117210128483016842", "2026-11-02"),
              ("HVz0Qe-a4AAapEt", "2116117911039529002", "2026-10-30"),
              ("HVNmdYdaMAAZkq2", "2113221828143452657", "2026-10-22"),
              ("HUptdMaa8AAjvjq", "2112453769011044781", "2026-10-20")],
    "kaori": [("HXe6gqtaYAARW3-", "2123711698486132774", "2026-11-20"),
              ("HWcmdQraMAAhdfc", "2118704464035266590", "2026-11-06"),
              ("HV1fTrxbMAEq3Ho", "2117557144501534757", "2026-11-03"),
              ("HV1couFaEAAhMin", "2117149711044059181", "2026-11-02"),
              ("HVz0lxRaIAAFnkm", "2116121685833170997", "2026-10-30"),
              ("HVNmjLuacAA8Xt3", "2113222331346944213", "2026-10-22"),
              ("HUptynLboAAzU8C", "2112499068672847876", "2026-10-20"),
              ("HUprUJnbMAAC1_M", "2110730160274116853", "2026-10-15"),
              ("HUGj8G_a4AAf7qt", "2109917058893013282", "2026-10-13")],
    "kwankaw": [("HXe6udSa0AIKtue", "2123714215307628687", "2026-11-20"),
                ("HVNnAANbsAE5khq", "2113223337992155352", "2026-10-22"),
                ("HUpsfGzaAAAfh-k", "2112091631025573951", "2026-10-19"),
                ("HUprva-boAEdgpd", "2110731166798029092", "2026-10-15"),
                ("HUGixgkbMAAcKq-", "2109554667390702018", "2026-10-12"),
                ("HUFk5nta0AAhIxZ", "2108506507801424143", "2026-10-09"),
                ("HS5SU6Jb0AAojpL", "2104828526323188132", "2026-09-29"),
                ("HS5O7BTagAAP5Bk", "2103079497817801116", "2026-09-24"),
                ("HSUkWTqaIAAKMQy", "2102382420850819403", "2026-09-22")],
    "love": [("HXe6XgIa8AAFt8g", "2123710440991531180", "2026-11-20"),
             ("HWcmgsGagAEheyA", "2118704529944567998", "2026-11-06"),
             ("HV1a5U1aoAAgbKt", "2117195009451491712", "2026-11-02"),
             ("HVz0f2qa0AE2z0c", "2116120428053737609", "2026-10-30"),
             ("HVNm4ydaoAAdaUT", "2113223086354882744", "2026-10-22"),
             ("HUps8dca8AApT6G", "2112181976962682981", "2026-10-19"),
             ("HUprG9EboAAg-R7", "2110729908993360254", "2026-10-15")],
    "queen": [("HXe7JEVasAAoBLt", "2123716731705168171", "2026-11-20"),
              ("HWcmpnwbkAE7vul", "2118704684026454028", "2026-11-06"),
              ("HV1faIoagAA6oHi", "2117557402052497885", "2026-11-03"),
              ("HV1ZcbQasAA2SyN", "2117119516878483544", "2026-11-02"),
              ("HVz0W9pboAAh-xS", "2116119169230086650", "2026-10-30"),
              ("HVNnF74bwAArZWZ", "2113223589998604642", "2026-10-22"),
              ("HUpsIiSboAA3elJ", "2112046332609253730", "2026-10-19"),
              ("HUprfZ9boAAY2vx", "2110730411374747693", "2026-10-15"),
              ("HUGkAQ5bEAAeFzI", "2109962365299224729", "2026-10-13")],
    "tanoon": [("HXe7OkbaQAAY8kw", "2123718005041385588", "2026-11-20"),
               ("HWcm1-qbkAAGP07", "2118704901190750321", "2026-11-06"),
               ("HV1fl4iaIAALjqa", "2117556641109594508", "2026-11-03"),
               ("HV1a0_naYAAos-s", "2117179910586577190", "2026-11-02"),
               ("HVz0IJ2aEAA64eC", "2116116652865761524", "2026-10-30"),
               ("HVNmaG1awAARETj", "2113221576422465906", "2026-10-22"),
               ("HUpt5cwbAAExq3a", "2112544368347554081", "2026-10-20")],
    "yu-chan": [("HXe7AObbIAEnaEr", "2123715473489698973", "2026-11-20")],
}

# Full scrape of @VIINX_Thailand image posts (X search, from 2026-07-05 = current lineup's
# #MemberIntroduce). Format: {status_id: [date, "<Tag>" from #<Tag>VIINX, [media ids]]}.
# Only single-member posts are kept as that member's photos.
_raw = RES / "x_posts_raw.json"
if _raw.exists():
    _tag2slug = {"YuChan": "yu-chan"}
    for sid, (d, tags, media) in json.loads(_raw.read_text(encoding="utf-8")).items():
        tags = [t for t in tags.split(",") if t]
        if len(tags) != 1 or not media:
            continue
        slug = _tag2slug.get(tags[0], tags[0].lower())
        if slug not in PHOTOS:
            continue
        have = {m for m, _, _ in PHOTOS[slug]}
        PHOTOS[slug] += [(m, sid, d) for m in media if m not in have]
    for slug in PHOTOS:
        PHOTOS[slug].sort(key=lambda x: (x[2], x[1]), reverse=True)

MEMBERS = [
    ("ao", "Ao", "อาโอะ", "ao_viinx", 1244),
    ("kamii", "Kamii", "คามิ", "Kamii_viinx", 1245),
    ("kaori", "Kaori", "คาโอริ", "Kaori_viinx", 1246),
    ("kwankaw", "Kwankaw", "ขวัญข้าว", "Kwankaw_viinx", 1247),
    ("love", "Love", "เลิฟ", "Love_viinx", 1248),
    ("queen", "Queen", "ควีน", "Queen_viinx", 1249),
    ("tanoon", "Tanoon", "ตะหนุน", "tanoon_viinx", 1250),
    ("yu-chan", "Yu-Chan", "ยูจัง", "yuchan_viinx", 1251),
]

# ---- Photo -> event mapping (estimated) ----
# The official account posts each member's photos on weekdays AFTER a weekend of events and
# never names the event. So: cluster event days that are <= 1 day apart ("weekend"); a post
# belongs to the latest cluster that ended strictly before the post date. Inside a cluster, a
# member's posts in date order are matched to the cluster's event days in order when the
# counts line up; otherwise the photo is linked to the whole cluster. Always shown as "คาดว่า".
_ev_file = RES / "viinx_events.json"
EVENTS = json.loads(_ev_file.read_text(encoding="utf-8")) if _ev_file.exists() else []
IT_EVENT = "https://idoltrack.thaicyberpoint.com/event/{}"


def _clusters(events):
    days = {}
    for e in events:
        days.setdefault(e["date"], []).append(e)
    out = []
    for d in sorted(days):
        if out:
            prev = out[-1]["days"][-1]
            from datetime import date
            gap = (date.fromisoformat(d) - date.fromisoformat(prev)).days
            if gap <= 1:
                out[-1]["days"].append(d)
                continue
        out.append({"days": [d]})
    for c in out:
        c["events"] = {d: days[d] for d in c["days"]}
    return out


CLUSTERS = _clusters(EVENTS)


def event_sets(name, photos):
    """photos: [(media, status, date)] newest first -> list of event cards, newest first."""
    buckets = {}  # cluster index -> [photo]
    for p in sorted(photos, key=lambda x: (x[2], x[1])):
        idx = None
        for i, c in enumerate(CLUSTERS):
            if c["days"][-1] < p[2]:
                idx = i
        buckets.setdefault(idx, []).append(p)
    cards = []
    for idx, ps in buckets.items():
        # one photo per post; keep first media of each post
        posts, seen = [], set()
        for m, s, d in ps:
            if s not in seen:
                seen.add(s)
                posts.append((m, s, d))
        if idx is None:
            cards.append({"date": posts[0][2], "events": [], "label": "เปิดตัวสมาชิก (#MemberIntroduce)",
                          "photo": P.format(posts[0][0]), "post": S.format(posts[0][1]),
                          "postDate": posts[0][2], "more": len(posts) - 1, "fancams": []})
            continue
        c = CLUSTERS[idx]
        groups = [[d] for d in c["days"]] if len(posts) == len(c["days"]) else [c["days"]]
        per_group = [[p] for p in posts] if len(groups) == len(posts) else [posts]
        for days, gp in zip(groups, per_group):
            evs = [e for d in days for e in c["events"][d]]
            names = [e["name"] for e in evs]
            cards.append({
                "date": days[0], "events": [{"name": e["name"], "date": e["date"], "venue": e["venue"],
                                              "url": IT_EVENT.format(e["slug"])} for e in evs],
                "label": None, "photo": P.format(gp[0][0]), "post": S.format(gp[0][1]),
                "postDate": gp[0][2], "more": len(gp) - 1, "fancams": [],
                "allPhotos": [{"photo": P.format(m), "post": S.format(s), "date": d} for m, s, d in gp],
            })
    cards.sort(key=lambda c: c["date"], reverse=True)
    return cards


PHOTO_EVENTS_FILE = RES / "photo_events.json"
PHOTO_EVENTS = json.loads(PHOTO_EVENTS_FILE.read_text(encoding="utf-8")) if PHOTO_EVENTS_FILE.exists() else {}
EV_BY_SLUG = {e["slug"]: e for e in EVENTS}
SHOOTS_FILE = RES / "fancam_work" / "photos" / "shoots.json"
SHOOTS = json.loads(SHOOTS_FILE.read_text(encoding="utf-8")) if SHOOTS_FILE.exists() else {}


def photo_event_sets(slug, photos):
    """Cards from the visual photo->event matching (scripts/photo_finalize.py). None if not available."""
    if not PHOTO_EVENTS:
        return None
    groups = {}
    for m, s, d in sorted(photos, key=lambda x: (x[2], x[1])):
        r = PHOTO_EVENTS.get(f"{slug}:{m}") or {"event": None, "kind": "unknown", "status": None}
        if r["kind"] == "event" and r["event"] in EV_BY_SLUG:
            key = r["event"]
        elif r["kind"] == "promo":
            key = "_promo"
        else:
            key = "_unknown"
        groups.setdefault(key, []).append((m, s, d, r["status"]))
    cards = []
    for key, ps in groups.items():
        posts, seen = [], set()
        for m, s, d, st in ps:
            if s not in seen:
                seen.add(s)
                posts.append((m, s, d, st))
        base = {"photo": P.format(posts[0][0]), "post": S.format(posts[0][1]), "postDate": posts[0][2],
                "more": len(posts) - 1, "fancams": [],
                "allPhotos": [{"photo": P.format(m), "post": S.format(s), "date": d} for m, s, d, _ in posts]}
        if key.startswith("_"):
            label = "รูปโปรโมต / รูปเปิดตัว" if key == "_promo" else "ยังระบุงานไม่ได้"
            cards.append({**base, "date": posts[0][2], "events": [], "label": label, "confirmed": False})
        else:
            e = EV_BY_SLUG[key]
            # photos from 2+ different shoots (photos/shoots.json, grouped by Opus) -> split halves
            shoots = SHOOTS.get(key) or []
            by_shoot = {}
            for m, s, d, _ in posts:
                idx = next((i for i, sh in enumerate(shoots) if d in sh["post_dates"]), 0)
                by_shoot.setdefault(idx, (m, s))
            if len(by_shoot) >= 2:
                base["split"] = [{"photo": P.format(m), "post": S.format(s), "event": shoots[i]["label"] or e["name"]}
                                 for i, (m, s) in sorted(by_shoot.items())][:3]
            cards.append({**base, "date": e["date"], "label": None,
                          "confirmed": all(st == "approved" for *_, st in posts),
                          "events": [{"name": e["name"], "date": e["date"], "venue": e["venue"], "url": IT_EVENT.format(key)}]})
    # events held on the same day -> one combined card (split photo, clips grouped per event)
    by_date = {}
    for c in cards:
        if c["events"]:
            by_date.setdefault(c["date"], []).append(c)
    for date, same in by_date.items():
        if len(same) < 2:
            continue
        same.sort(key=lambda c: c["events"][0]["name"])
        merged = {
            "date": date, "label": None, "events": [e for c in same for e in c["events"]],
            "split": [{"photo": c["photo"], "post": c["post"], "event": c["events"][0]["name"]} for c in same],
            "photo": same[0]["photo"], "post": same[0]["post"], "postDate": min(c["postDate"] for c in same),
            "more": sum(c["more"] + 1 for c in same) - 1, "fancams": [], "confirmed": all(c["confirmed"] for c in same),
            "allPhotos": [p for c in same for p in c["allPhotos"]],
        }
        cards = [c for c in cards if c not in same] + [merged]
    cards.sort(key=lambda c: c["date"], reverse=True)  # newest first, promo cards included by post date
    return cards


members = [
    {
        "slug": slug, "name": name, "nameTh": th, "x": handle, "idoltrackId": itid,
        "photos": [{"src": P.format(m), "post": S.format(s), "date": d} for m, s, d in PHOTOS[slug]],
        "eventSets": photo_event_sets(slug, PHOTOS[slug]) or event_sets(name, PHOTOS[slug]),
    }
    for slug, name, th, handle, itid in MEMBERS
]
# cover photos: Master-picked shoots where all members wear the same outfit. The site picks ONE set at random per
# visit (same set on every page; see Base.astro). (event slug substring or "promo", only this post date or None)
COVER_SETS = [("reminice", None), ("rina-izuta", None), ("la-famiglia", "2026-08-10"), ("promo", None),
              ("vtamn", None), ("born-to-fight", None)]
if PHOTO_EVENTS:
    sets = []
    for key, only_date in COVER_SETS:
        got = {}
        for mem in members:
            for m, sid, d in sorted(PHOTOS[mem["slug"]], key=lambda x: x[2]):
                r = PHOTO_EVENTS.get(f'{mem["slug"]}:{m}') or {}
                hit = r.get("kind") == "promo" if key == "promo" else key in (r.get("event") or "")
                if hit and (only_date is None or d == only_date):
                    got[mem["slug"]] = P.format(m)
                    break
        if len(got) == len(members):
            sets.append(got)
        else:
            print("cover set incomplete, skipped:", key, len(got))
    for mem in members:
        mem["covers"] = [st[mem["slug"]] for st in sets]
        if sets:
            mem["cover"] = sets[0][mem["slug"]]
for mem in members:
    mem.setdefault("cover", mem["photos"][0]["src"])

# fancam clips matched by the fancam pipeline (scripts/fancam_*.py) -> attach per card.
# Group clips go to every member; cards with no clip show no fancam button.
FANCAMS = RES / "fancams.json"
if FANCAMS.exists():
    clips = [c for c in json.loads(FANCAMS.read_text(encoding="utf-8"))["clips"] if c.get("status") != "rejected"]
    # song per clip from scripts/fancam_songs.py (missing = unknown, show no song)
    SONGS_F = RES / "fancam_songs.json"
    song_of = {k: v["song"] for k, v in json.loads(SONGS_F.read_text(encoding="utf-8")).items()} if SONGS_F.exists() else {}
    for c in clips:
        c["song"] = song_of.get(c["cid"])
    for mem in members:
        for card in mem["eventSets"]:
            slugs = {e["url"].rsplit("/", 1)[1] for e in card["events"]}
            card["fancams"] = [
                {k: c.get(k) for k in ("url", "platform", "title", "uploader", "event", "kind", "status", "song")}
                for c in clips
                if c["event"] in slugs and (c["kind"] == "group" or mem["slug"] in c["members"])
            ]
        # events with clips of this member but no photo card yet -> clip-only list (newest first)
        have = {e["url"].rsplit("/", 1)[1] for card in mem["eventSets"] for e in card["events"]}
        by_ev = {}
        for c in clips:
            if c["event"] not in have and c["event"] in EV_BY_SLUG and (c["kind"] == "group" or mem["slug"] in c["members"]):
                by_ev.setdefault(c["event"], []).append(
                    {k: c.get(k) for k in ("url", "platform", "title", "uploader", "event", "kind", "status", "song")})
        mem["clipOnly"] = [
            {"events": [{"name": EV_BY_SLUG[s]["name"], "date": EV_BY_SLUG[s]["date"], "venue": EV_BY_SLUG[s].get("venue"),
                         "url": f"https://idoltrack.thaicyberpoint.com/event/{s}"}], "fancams": fs}
            for s, fs in sorted(by_ev.items(), key=lambda kv: EV_BY_SLUG[kv[0]]["date"], reverse=True)
        ]
(OUT / "members.json").write_text(json.dumps(members, ensure_ascii=False, indent=2), encoding="utf-8")


def lyrics(desc: str, start_marker: str) -> str:
    i = desc.find(start_marker)
    body = desc[i + len(start_marker):]
    end = re.search(r"\n[─\-]{6,}|\n───ཐ", body)
    if end:
        body = body[:end.start()]
    return re.sub(r"\n{3,}", "\n\n", body.strip("\n ")).strip()


def credits(desc: str, header_kw: str) -> list[str]:
    # lines "Role : Name" inside the song's music-team block
    m = re.search(rf"[^\n]*{re.escape(header_kw)}[^\n]*\n(.*?)\n\s*\n", desc, re.S)
    if not m:
        return []
    return [ln.strip() for ln in m.group(1).splitlines() if ":" in ln]


d_aiyaa = (RES / "desc_KdioSeXYGug.txt").read_text(encoding="utf-8")
d_altair = (RES / "desc_DBaxJFHt7LM.txt").read_text(encoding="utf-8")
d_101 = (RES / "desc_vvt9fJBGF1Q.txt").read_text(encoding="utf-8")

songs = [
    {
        "slug": "aiyaa", "title": "Aiyaa (อายอะ)", "released": "2025-06-01",
        "youtube": "KdioSeXYGug", "extra": [["Dance Practice", "MAorYdFz9pA"], ["Dance Performance Cut", "w-Yo7Qgoj4I"]],
        "credits": credits(d_aiyaa, "Aiyaa ( อายอะ ) Music Team"),
        "lyrics": lyrics(d_aiyaa, ": : Lyric : :"),
    },
    {
        "slug": "altair", "title": "Altair", "released": "2025-08-01",
        "youtube": "DBaxJFHt7LM", "extra": [["Dance Practice", "pHtLYe0_Elc"], ["Official Encore Version", "q69MPuUdFXA"]],
        "credits": credits(d_altair, "Altair Music Production Credit"),
        "lyrics": lyrics(d_altair, "Altair Lyric ໒꒱───"),
    },
    {
        # no MV yet: official lyrics were posted as an image on X; text typed from that image
        "slug": "viinx102", "title": "VIINX102", "released": "2026-10-14", "date_label": "เนื้อเพลงทางการ 2026-10-14",
        "youtube": None, "extra": [],
        "image": "https://pbs.twimg.com/media/HUmJIb8boAAIR7N?format=jpg&name=medium",
        "source": {"label": "โพสต์เนื้อเพลงทางการบน X (@VIINX_Thailand)", "url": "https://x.com/VIINX_Thailand/status/2110368746225447167"},
        "credits": [],
        "lyrics": (RES / "lyrics_viinx102.txt").read_text(encoding="utf-8").strip(),
        "note": "เพลงแนะนำตัวสมาชิก VIINX ทั้ง 8 คน ยังไม่มี MV ทางการ วงลงเนื้อเพลงเป็นรูปบน X",
    },
    {
        "slug": "vinx101", "title": "V!NX101", "released": "2025-06-19",
        "youtube": "vvt9fJBGF1Q", "extra": [],
        "credits": credits(d_101, "V!NX101 Music Team"),
        "lyrics": lyrics(d_101, ": : Lyric : :"),
        "note": "เพลงแนะนำตัวสมาชิกรุ่นแรก (V!NX) เนื้อเพลงจึงมีชื่อสมาชิกรุ่นนั้น",
    },
]
for s in songs:
    assert s["lyrics"] and len(s["lyrics"]) > 200, s["slug"]
(OUT / "songs.json").write_text(json.dumps(songs, ensure_ascii=False, indent=2), encoding="utf-8")
print("members", len(members), "photos", sum(len(m["photos"]) for m in members))
print({s["slug"]: (len(s["lyrics"]), len(s["credits"])) for s in songs})
