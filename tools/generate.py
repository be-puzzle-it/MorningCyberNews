#!/usr/bin/env python3
"""Research and write today's episode with the Claude API (web search).

Reads briefing.md, writes script.json (for build_episode.py), shownotes.md and
meta.json (title/summary/date) into the output directory.

Env: ANTHROPIC_API_KEY (required), CLAUDE_MODEL (optional),
     PRIVATE_TERMS (optional, comma-separated words that must never appear).
"""
import datetime as dt, json, os, re, sys, zoneinfo
import anthropic

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
MODEL = os.environ.get("CLAUDE_MODEL") or "claude-sonnet-5-5"
os.makedirs(OUT, exist_ok=True)

now = dt.datetime.now(zoneinfo.ZoneInfo("Europe/Brussels"))
date_iso = os.environ.get("EPISODE_DATE") or now.strftime("%Y-%m-%d")
day = dt.date.fromisoformat(date_iso)
date_long = f"{day.strftime('%A')} {day.day} {day.strftime('%B %Y')}"
window = "since Friday morning" if day.weekday() == 0 else "in the last 24 hours"

briefing = open(os.path.join(ROOT, "briefing.md"), encoding="utf-8").read()

FORMAT = """
When your research is done, reply with ONLY one JSON object (no text before or after, no code fence):
{
  "summary": "one sentence with the 3 main points",
  "chapters": [{"title": "Intro", "paragraphs": ["spoken paragraph", "..."]}, ...],
  "shownotes_md": "markdown show notes as described in the instructions"
}
Paragraphs are plain spoken text, 2-5 sentences each. Use the chapter titles from the instructions.
"""

system = briefing + "\n\n" + FORMAT
user = (f"Today is {date_long}. Research cyber security news published {window} "
        f"and produce today's Morning Cyber News episode following the instructions.")

client = anthropic.Anthropic()
tools = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 25}]


def run(messages):
    while True:
        r = client.messages.create(model=MODEL, max_tokens=16000, system=system,
                                   messages=messages, tools=tools)
        if r.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": r.content})
            continue
        return r


def parse(r):
    text = "".join(b.text for b in r.content if b.type == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON in reply")
    return json.loads(m.group(0))


def private_hits(obj):
    blob = json.dumps(obj, ensure_ascii=False)
    hits = []
    for t in [t.strip() for t in os.environ.get("PRIVATE_TERMS", "").split(",") if t.strip()]:
        if re.search(r"\b" + re.escape(t) + r"\b", blob, re.I):
            hits.append(t)
    hits += re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", blob)
    return hits


messages = [{"role": "user", "content": user}]
r = run(messages)
data = None
for attempt in range(4):
    try:
        data = parse(r)
        bad = private_hits(data)
        if not bad:
            break
        fix = ("Your episode contains personal details that must never be published "
               "(names, emails or similar). Rewrite it without them and reply with the full JSON again.")
        data = None
    except (ValueError, json.JSONDecodeError):
        fix = "Reply again with ONLY the JSON object described in the instructions, nothing else."
    if attempt == 3:
        break
    messages +=[{"role": "assistant", "content": r.content}, {"role": "user", "content": fix}]
    r = run(messages)
if data is None:
    sys.exit("Could not get a valid episode without personal details")

title = f"Morning Cyber News – {date_long}"
json.dump({"title": title, "chapters": data["chapters"]},
          open(os.path.join(OUT, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, "shownotes.md"), "w", encoding="utf-8").write(data["shownotes_md"])
json.dump({"title": title, "summary": data.get("summary", ""), "date": date_iso},
          open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
words = sum(len(p.split()) for c in data["chapters"] for p in c["paragraphs"])
print(f"{title}: {len(data['chapters'])} chapters, {words} words")
