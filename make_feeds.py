#!/usr/bin/env python3
"""Rebuild corpfin/feed.xml and quants/feed.xml from episodes.json.
To add an episode: put the .mp3 in the show's folder, add an entry to episodes.json, run this, commit, push."""
import json, os, subprocess, html
from datetime import datetime, timezone
from email.utils import format_datetime

cfg = json.load(open("episodes.json")); base = cfg["base"]

def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    s = int(float(out)); return f"{s//3600:02d}:{s%3600//60:02d}:{s%60:02d}"

for slug, show in cfg["shows"].items():
    items = ""
    for n, ep in enumerate(show["episodes"]):
        path = os.path.join(slug, ep["file"]); url = f"{base}/{slug}/{ep['file']}"
        y, m, d = map(int, ep["date"].split("-"))
        when = format_datetime(datetime(y, m, d, 10, n % 60, tzinfo=timezone.utc))
        dur = ep.get("duration") or duration(path)
        ep["duration"] = dur
        items = f"""    <item>
      <title>{html.escape(ep['title'])}</title>
      <description>{html.escape(ep['description'])}</description>
      <enclosure url="{url}" length="{os.path.getsize(path)}" type="audio/mpeg"/>
      <guid isPermaLink="false">{slug}-{ep['file']}</guid>
      <pubDate>{when}</pubDate>
      <itunes:duration>{dur}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
    </item>
""" + items   # newest first
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{html.escape(show['title'])}</title>
    <link>{base}/</link>
    <atom:link href="{base}/{slug}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>en</language>
    <description>{html.escape(show['description'])}</description>
    <itunes:author>Jherane Patmore</itunes:author>
    <itunes:image href="{base}/{slug}/cover-2.jpg"/>
    <itunes:category text="Education"/>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>Yes</itunes:block>
{items}  </channel>
</rss>
"""
    open(os.path.join(slug, "feed.xml"), "w").write(xml)
    print(slug, len(show["episodes"]), "episode(s)")
json.dump(cfg, open("episodes.json", "w"), indent=2, ensure_ascii=False)
