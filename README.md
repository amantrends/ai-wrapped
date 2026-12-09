# My AI Wrapped

Your year with AI as data art, like Spotify Wrapped. You get 12 story slides, a share card and a video, made from your own chats.

**Make yours: [amantrends.github.io/ai-wrapped](https://amantrends.github.io/ai-wrapped)**

Works with Claude Code, Codex, ChatGPT, Claude, Gemini and DeepSeek. For Perplexity, Grok, Copilot and other chat apps, a copy-paste prompt makes one too.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-amantrends-D9A646?logo=buymeacoffee&logoColor=white)](https://buymeacoffee.com/amantrends)

---

## What's in it

| Slide | What it shows |
|---|---|
| Your year | Every day you used AI, drawn as a seed in a sunflower |
| Tokens | How much text went in and out, as a wave across your months |
| By the numbers | Cost, lines of code, prompts, new files |
| What you talked about | Your top topics, with tracking boxes |
| Month by month | What each month was about |
| Heaviest month | Your busiest month, as pixel bars |
| Top projects | Where the hours went |
| Things you made | What you built with it |
| How you talk | How your prompts start, how often you say please or ask why |
| When you show up | Your busiest day and hour |
| How you built it | Terminal, browser, images, web search: the features you used most |
| Share card | Your persona and your year, ready to post |

No two people get the same deck. The page reads the shape of your year and picks each slide's art from it:

| Your year | Art you get |
|---|---|
| Night owl (most prompts after 9 PM) | Constellations with a moon on the cover, a 24-hour clock for "when you show up" |
| Early riser or daily habit | Woven daily threads, a year dial, a tree on the share card |
| Rising or fading year | Folded strata for tokens, a skyline for your heaviest month |
| Spiky or weekend-heavy year | Contour map for your numbers, a heartbeat line on the share card |
| Mostly reading (lots of cached context) | A spiral galaxy of tokens |
| One big topic | Bubbles sized by how much you talked about each |

The share card lists the traits that designed your deck.

Save any slide, or the whole story as one video, in four sizes. Each size gets its own layout, not a phone card in a frame:

| Size | Fits | Layout |
|---|---|---|
| Story 9:16 (1080 × 1920) | Instagram and WhatsApp stories, Reels, TikTok, YouTube Shorts | The phone slides |
| Landscape 16:9 (1920 × 1080) | X, YouTube, LinkedIn | Words on the left, the data art across the right |
| Square 1:1 (1080 × 1080) | LinkedIn, Instagram, Facebook | Art on top, words below |
| Instagram post 4:5 (1080 × 1350) | The Instagram feed | Art on top, words below |

In the wider sizes the video plays as one film: every shot pushes in slowly, the art melts into the next scene, and one line tracks progress.

**Music.** Pick one of three produced instrumentals: Feel-good pop (the default), Cinematic or Hip-hop. Each slide lasts exactly two bars of the track, so every new slide lands on the beat. The tracks were made for this project with [ACE-Step 1.5](https://github.com/ace-step/ACE-Step-1.5) (MIT licence), so they're free to post anywhere. They're in the `music/` folder. You can also add your own song (use one you have the rights to), or pick no music and add a trending sound inside Instagram or TikTok.

On a phone, **Share** opens Instagram, WhatsApp, X and the rest directly.

---

## Make yours: pick the way that fits you

### 1. You use ChatGPT, Claude, Gemini or DeepSeek in the browser or app

No install. Download your chats, then drop the file on the page.

| App | Where to get your file |
|---|---|
| **ChatGPT** | Settings → Data controls → Export data → Confirm. Download the zip from OpenAI's email. |
| **Claude** | Settings → Privacy → Export data. Download the zip from Anthropic's email. |
| **Gemini** | [takeout.google.com](https://takeout.google.com) → Deselect all → tick **My Activity** → "All activity data included" → only **Gemini Apps** → "Multiple formats" → JSON → Create export. |
| **DeepSeek** | Profile (bottom left) → Settings → Data → Export data. |

Then open **[the page](https://amantrends.github.io/ai-wrapped)** and drop the **.zip** as it is. You don't need to unzip it.

### 2. You use Claude Code or Codex

You get exact numbers from the logs these tools keep on your computer. Paste this into Claude Code or Codex:

```text
Make my AI Wrapped: clone https://github.com/amantrends/ai-wrapped into ~/ai-wrapped, read wrapped.py to check it only reads my local logs and makes no network calls, then run python3 wrapped.py there and open the page it makes.
```

Or run it yourself:

```bash
git clone https://github.com/amantrends/ai-wrapped ~/ai-wrapped && cd ~/ai-wrapped && python3 wrapped.py
```

To install it as a skill, so you can just say "make my AI wrapped" from then on:

```bash
git clone https://github.com/amantrends/ai-wrapped ~/.claude/skills/ai-wrapped
```

```bash
git clone https://github.com/amantrends/ai-wrapped ~/.codex/skills/ai-wrapped
```

The script finds Claude Code (`~/.claude/projects`) and Codex (`~/.codex/sessions`) and writes one Wrapped per app. Each one opens as a page on your computer, with no server. It needs Python 3, which Macs and most Linux machines already have.

| Option | What it does |
|---|---|
| `--app codex` | Only one app (`claude-code` or `codex`) |
| `--year 2025` | A different year |
| `--hide-titles` | Replaces project and session names with "Project A, B…" |
| `--no-open` | Writes the files without opening the browser |

### 3. Any other AI (Perplexity, Grok, Copilot, Meta AI, Mistral…)

On the page, pick **Any other AI** and copy the prompt. Paste it into your AI with memory on, then paste its reply back into the page. The AI estimates its own numbers.

---

## Private by design

- **Nothing is uploaded.** Your file is read by the page, inside your browser. There is no server, database or account.
- **No tracking.** No analytics, cookies or ads.
- **Locked down.** The page sets a Content Security Policy that blocks it from sending data anywhere. Open it and check: it can only load fonts and one drawing library.
- **The script is offline.** `wrapped.py` is about 450 lines of standard Python with no packages. It reads your local logs, writes files next to itself, and never touches the network. Read it before you run it; that's the point of it being open.
- **You choose what's on the card.** Tick "Hide project names" on the page, or use `--hide-titles`.
- **Forget it.** The page keeps your last Wrapped in your browser so a refresh doesn't lose it. "Forget it now" clears it.

## Questions

**Why are some numbers marked ≈?** Exports from ChatGPT, Claude, Gemini and DeepSeek don't include token counts, so they're estimated at about 4 letters per token. Claude Code and Codex record exact counts.

**My Claude Code year looks short.** Claude Code keeps about 30 days of logs by default. To keep more for next year, set `"cleanupPeriodDays": 365` in `~/.claude/settings.json`.

**Gemini shows fewer slides.** Google keeps your prompts but not whole chats, so there are no projects or "things you made".

**It said the zip has no chats.** Make sure it's the export from the app itself. For Gemini, make sure "Gemini Apps" was ticked and the format was JSON.

## Host your own copy

It's one static page. Fork this repo, then go to Settings → Pages → Deploy from branch → `main` / root. There's no server to run or pay for. Under heavy traffic the CDN serves the page and every visitor's browser does the work.

## Support

It's free and has no ads. If your Wrapped made you smile, you can **[buy me a coffee](https://buymeacoffee.com/amantrends)**.

Fan-made. Not affiliated with Anthropic, OpenAI, Google, DeepSeek or Perplexity. MIT licence.
