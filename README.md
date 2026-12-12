# Morning Cyber News

Private podcast feed for the weekday CISO cyber briefing.

- Feed: https://be-puzzle-it.github.io/MorningCyberNews/feed.xml
- Instructions and sources for the briefing live in the Claude Docs document "Cyberpodcast: taak en bronnen".

## How an episode is made

1. Write the script as JSON with chapters (see `tools/build_episode.py`).
2. `python3 tools/build_episode.py script.json episode.mp3 --voice en_GB-cori-high.onnx`
3. `python3 tools/publish.py --mp3 episode.mp3 --date YYYY-MM-DD --title "..." --shownotes notes.md --summary "..."`

`publish.py` keeps the newest 14 episodes and force-pushes a single commit, so old audio does not accumulate.
