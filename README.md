# Morning Cyber News

Private weekday cyber security briefing, published as a podcast feed.

- Feed: https://be-puzzle-it.github.io/MorningCyberNews/feed.xml
- **Edit `briefing.md`** to change focus, sources or format. The next run uses it.

## How it works

The workflow `.github/workflows/daily-episode.yml` runs every weekday at 04:17 UTC (and on demand from the Actions tab):

1. `tools/generate.py` asks Claude (API, with web search) to research and write the episode from `briefing.md`.
2. `tools/build_episode.py` turns the script into an MP3 with chapters using Piper (voice en_GB-cori-high).
3. `tools/publish.py` adds it to the feed on the `gh-pages` branch, keeps the newest 14 episodes and force-pushes that branch (so old audio does not pile up).

## Settings

- Secret `ANTHROPIC_API_KEY` (required).
- Secret `PRIVATE_TERMS` (optional): comma-separated words, such as your name, that must never appear in an episode. The run asks Claude to rewrite the episode if they do, and fails rather than publish them.
- Variable `CLAUDE_MODEL` (optional): defaults to `claude-sonnet-5-5`.
- GitHub Pages: deploy from branch `gh-pages`, folder `/`.

Remove an episode: `python3 tools/publish.py --remove YYYY-MM-DD --site <gh-pages checkout>`.
