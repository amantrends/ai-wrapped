# AI Wrapped: notes for coding agents

When the user asks for their AI Wrapped or year in review, follow `SKILL.md`. Here's the short version:

1. Read `wrapped.py` first. It's standard-library Python and reads only the local Claude Code and Codex logs. It makes no network calls.
2. Run `python3 wrapped.py` from a folder outside this repo, or pass `--no-open` and tell the user where the files are.
3. The generated `my-ai-wrapped-*.json` and `.html` hold the user's data. Never commit them; `.gitignore` already excludes them.

Working on the page itself? `index.html` is the whole site: one file, no build step. Keep it that way. It must work from GitHub Pages, from `file://` (the script bakes data in as `window.AIW_DATA`) and as a Claude artifact.
