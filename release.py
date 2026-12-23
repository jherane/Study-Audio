#!/usr/bin/env python3
"""Release queued episodes whose date has arrived.
Audio waits in queue/<show>/ . It goes live (moves into <show>/ and into episodes.json) when
  (a) schedule.json has an entry for the file and its release date is today or earlier, or
  (b) the file name starts with a date, e.g. "2027-01-04 Tale II The Weekly Hand.mp3".
Dates are Jamaica time (UTC-5). Set TODAY=YYYY-MM-DD to test."""
import json, os, re, datetime, subprocess

AUDIO = (".mp3", ".m4a", ".wav", ".aac", ".mp4", ".ogg", ".flac")
today = os.environ.get("TODAY") or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).strftime("%Y-%m-%d")
cfg = json.load(open("episodes.json"))
sched = json.load(open("schedule.json")) if os.path.exists("schedule.json") else {}
released, waiting, missing = [], [], []

def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "episode"

def go_live(show, src, out, title, desc, date):
    info = cfg["shows"][show]
    known = {e["file"] for e in info["episodes"]}
    if out in known:
        os.remove(src); return
    dst = os.path.join(show, out)
    ext = os.path.splitext(src)[1].lower()
    if ext != ".mp3":
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vn", "-ac", "1", "-ar", "24000", "-b:a", "64k", dst], check=True)
        os.remove(src)
    else:
        os.replace(src, dst)
    info["episodes"].append({"file": out, "title": title, "date": date, "description": desc or f"Released {date}."})
    released.append(f"{show}/{out} ({date})")

for show in cfg["shows"]:
    qdir = os.path.join("queue", show)
    if not os.path.isdir(qdir):
        continue
    planned = {p["file"]: p for p in sched.get(show, [])}
    on_disk = {f for f in os.listdir(qdir) if os.path.splitext(f)[1].lower() in AUDIO}
    for fn in sorted(on_disk):
        src = os.path.join(qdir, fn)
        if fn in planned:
            p = planned[fn]
            if p["release"] <= today:
                go_live(show, src, fn if fn.lower().endswith(".mp3") else slug(os.path.splitext(fn)[0]) + ".mp3", p["title"], p.get("description"), p["release"])
            else:
                waiting.append(f"{show}/{fn} on {p['release']}")
            continue
        m = re.match(r"(\d{4}-\d{2}-\d{2})[ _\-]+(.+)\.[A-Za-z0-9]+$", fn)
        if m:
            date, name = m.groups()
            if date <= today:
                t = re.sub(r"[_]+", " ", name).strip()
                go_live(show, src, slug(name) + ".mp3", t[:1].upper() + t[1:], None, date)
            else:
                waiting.append(f"{show}/{fn} on {date}")
        else:
            waiting.append(f"{show}/{fn} (no date: add a date to the name or an entry in schedule.json)")
    for fn, p in planned.items():
        if p["release"] <= today and fn not in on_disk and fn not in {e["file"] for e in cfg["shows"][show]["episodes"]}:
            missing.append(f"{show}/{fn} was due {p['release']} but no audio is in the queue")

json.dump(cfg, open("episodes.json", "w"), indent=2, ensure_ascii=False)
print("released:", released or "none")
print("waiting:", waiting or "none")
if missing:
    print("OVERDUE, NO AUDIO:", *missing, sep="\n  ")
