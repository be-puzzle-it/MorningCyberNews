#!/usr/bin/env python3
"""Add an episode to the private feed, rebuild feed.xml and push to GitHub Pages.

Usage (site = a checkout of the gh-pages branch):
  python3 tools/publish.py --mp3 ep.mp3 --date 2026-12-14 --title "..." \
      --shownotes notes.md --site site/ [--summary "one line"] [--no-push]

Keeps the newest KEEP episodes. History is rewritten to a single commit on each
publish so old audio does not pile up in the repo.
"""
import argparse, email.utils, html, json, os, re, shutil, subprocess, datetime as dt

BASE = "https://be-puzzle-it.github.io/MorningCyberNews/"
KEEP = 14
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ap = argparse.ArgumentParser()
ap.add_argument("--mp3")
ap.add_argument("--date")
ap.add_argument("--title")
ap.add_argument("--shownotes")
ap.add_argument("--remove", metavar="DATE", help="remove the episode with this --date value instead of adding one")
ap.add_argument("--summary", default="")
ap.add_argument("--no-push", action="store_true")
ap.add_argument("--site", default=None, help="checkout of the Pages branch (default: repo root)")
ap.add_argument("--branch", default="gh-pages", help="branch to force-push the site to")
a = ap.parse_args()
if a.site:
    ROOT = os.path.abspath(a.site)


def md_to_html(md):
    try:
        import markdown
        return markdown.markdown(md)
    except ImportError:
        out = []
        for block in re.split(r"\n\s*\n", md.strip()):
            b = html.escape(block)
            b = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', b)
            b = re.sub(r"^#+\s*(.+)$", r"<b>\1</b>", b, flags=re.M)
            b = re.sub(r"^\s*[-*]\s+", "&#8226; ", b, flags=re.M)
            out.append("<p>" + b.replace("\n", "<br>") + "</p>")
        return "\n".join(out)


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return int(float(r.stdout.strip() or 0))


os.makedirs(os.path.join(ROOT, "episodes"), exist_ok=True)
db_path = os.path.join(ROOT, "episodes.json")
eps = json.load(open(db_path)) if os.path.exists(db_path) else []
if a.remove:
    a.date = a.remove
    fname = f"morning-cyber-news-{a.remove}.mp3"
    p = os.path.join(ROOT, "episodes", fname)
    if os.path.exists(p):
        os.remove(p)
    eps = [e for e in eps if e["file"] != fname]
else:
  if not (a.mp3 and a.date and a.title and a.shownotes):
    ap.error("--mp3, --date, --title and --shownotes are required unless --remove is used")
  fname = f"morning-cyber-news-{a.date}.mp3"
  dest = os.path.join(ROOT, "episodes", fname)
  shutil.copyfile(a.mp3, dest)
  eps = [e for e in eps if e["file"] != fname]
  eps.append({
    "file": fname, "date": a.date, "title": a.title,
    "summary": a.summary, "notes_html": md_to_html(open(a.shownotes, encoding="utf-8").read()),
    "bytes": os.path.getsize(dest), "seconds": duration(dest),
    "pub": email.utils.format_datetime(dt.datetime.now(dt.timezone.utc)),
})
eps.sort(key=lambda e: e["date"], reverse=True)
for old in eps[KEEP:]:
    p = os.path.join(ROOT, "episodes", old["file"])
    if os.path.exists(p):
        os.remove(p)
eps = eps[:KEEP]
json.dump(eps, open(db_path, "w"), indent=1)

items = []
for e in eps:
    s = e["seconds"]
    items.append(f"""  <item>
   <title>{html.escape(e['title'])}</title>
   <guid isPermaLink="false">mcn-{e['date']}</guid>
   <pubDate>{e['pub']}</pubDate>
   <enclosure url="{BASE}episodes/{e['file']}" length="{e['bytes']}" type="audio/mpeg"/>
   <itunes:duration>{s//3600:02d}:{s%3600//60:02d}:{s%60:02d}</itunes:duration>
   <itunes:summary>{html.escape(e['summary'])}</itunes:summary>
   <description><![CDATA[{e['notes_html']}]]></description>
   <itunes:explicit>false</itunes:explicit>
  </item>""")

feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>Morning Cyber News</title>
  <link>{BASE}</link>
  <atom:link href="{BASE}feed.xml" rel="self" type="application/rss+xml"/>
  <language>en</language>
  <description>Private weekday cyber security briefing for a CISO: official advisories, utility sector and Microsoft/Azure news.</description>
  <itunes:author>Morning Cyber News</itunes:author>
  <itunes:image href="{BASE}cover.png"/>
  <image><url>{BASE}cover.png</url><title>Morning Cyber News</title><link>{BASE}</link></image>
  <itunes:category text="Technology"/>
  <itunes:explicit>false</itunes:explicit>
  <itunes:block>Yes</itunes:block>
{chr(10).join(items)}
 </channel>
</rss>
"""
open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8").write(feed)
print(f"feed.xml: {len(eps)} episodes" + (f", newest {eps[0]['file']}" if eps else ""))

if not a.no_push:
    g = ["git", "-C", ROOT, "-c", "user.name=Morning Cyber News", "-c", "user.email=noreply@anthropic.com"]
    subprocess.run(g + ["checkout", "-q", "--orphan", "publish-tmp"], check=True)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", f"{'Remove' if a.remove else 'Episode'} {a.date}"], check=True)
    subprocess.run(g + ["branch", "-q", "-D", a.branch], check=False)
    subprocess.run(g + ["branch", "-q", "-m", a.branch], check=True)
    subprocess.run(g + ["push", "-q", "--force", "origin", a.branch], check=True)
    print("pushed")
if not a.remove:
    print(f"{BASE}episodes/{fname}")
