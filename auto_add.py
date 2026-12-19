#!/usr/bin/env python3
"""Find audio files that were uploaded into corpfin/ or quants/ but are not yet in episodes.json.
Convert them to streaming-size MP3 if needed, give them a tidy file name, and add them as episodes.
The episode title comes from the uploaded file's name."""
import json, os, re, subprocess, datetime

AUDIO = (".mp3", ".m4a", ".wav", ".aac", ".mp4", ".ogg", ".flac")
cfg = json.load(open("episodes.json"))
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).strftime("%Y-%m-%d")  # Jamaica time
added = []

def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "episode"

def title(name):
    t = re.sub(r"[_\-]+", " ", name).strip()
    t = re.sub(r"\s+", " ", t)
    return t[:1].upper() + t[1:] if t else "Untitled"

for show, info in cfg["shows"].items():
    known = {e["file"] for e in info["episodes"]}
    for fn in sorted(os.listdir(show)):
        stem, ext = os.path.splitext(fn)
        if ext.lower() not in AUDIO or fn in known:
            continue
        src = os.path.join(show, fn)
        out = slug(stem) + ".mp3"
        n = 2
        while out in known:
            out = f"{slug(stem)}-{n}.mp3"; n += 1
        dst = os.path.join(show, out)
        big = os.path.getsize(src) > 40 * 1024 * 1024
        if ext.lower() != ".mp3" or big:
            tmp = dst + ".tmp.mp3"
            rate = "48k" if big else "64k"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vn", "-ac", "1", "-ar", "24000", "-b:a", rate, tmp], check=True)
            os.remove(src); os.replace(tmp, dst)
        elif src != dst:
            os.replace(src, dst)
        info["episodes"].append({"file": out, "title": title(stem), "date": today, "description": f"Added {today}."})
        known.add(out); added.append(f"{show}/{out}")

json.dump(cfg, open("episodes.json", "w"), indent=2, ensure_ascii=False)
print("added:", added or "nothing new")
