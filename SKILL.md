---
name: ai-wrapped
description: Make the user's AI Wrapped, a Spotify-Wrapped-style year in review of their Claude Code and Codex use (tokens, projects, topics, busiest hours, what they built) as shareable story slides, image and video. Use when the user asks for their AI wrapped, year in review, usage recap or "how much did I use Claude/Codex this year".
---

# AI Wrapped

1. Make an output folder and run the script from it. `wrapped.py` sits in this skill's folder:
   `mkdir -p ~/ai-wrapped-out && cd ~/ai-wrapped-out && python3 <this skill's folder>/wrapped.py`
2. It finds Claude Code (`~/.claude/projects`) and Codex (`~/.codex/sessions`) logs. For each app it writes a `.json` and an offline `.html` page, then opens the first page in the browser.
3. Tell the user, in plain words:
   - The page has their 12 slides. Under "Share it" they can save images or videos or share to social apps.
   - Nothing was uploaded. The script reads local logs only and makes no network calls.
   - The `.html` file holds their data. Share the image or video, not that file.

Options: `--app claude-code|codex`, `--year 2025`, `--hide-titles` (replaces project and session names, use it when they plan to post), `--no-open`.

If no logs are found, point them to https://amantrends.github.io/ai-wrapped. It handles ChatGPT, Claude, Gemini and DeepSeek exports and has a prompt for any other AI.
