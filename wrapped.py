#!/usr/bin/env python3
"""Make your AI Wrapped from the logs Claude Code and Codex keep on your computer.

Claude Code: ~/.claude/projects/<project>/<session>.jsonl
Codex:       ~/.codex/sessions/<y>/<m>/<d>/rollout-*.jsonl
It reads them, writes a small JSON file per app, and (when index.html sits next to this script)
a personal HTML page with your slides that opens in your browser. Fully offline:
this script makes no network calls, and nothing is uploaded anywhere.

    python3 wrapped.py                 # this year, every app it finds
    python3 wrapped.py --app codex     # just one app
    python3 wrapped.py --year 2025
    python3 wrapped.py --hide-titles   # keep project + session names off the card
    python3 wrapped.py --no-open       # write files, don't open the browser
"""
import argparse
import glob
import json
import os
import re
import webbrowser
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.expanduser("~/.claude/projects")
CODEX = os.path.expanduser("~/.codex")
HERE = os.path.dirname(os.path.abspath(__file__))
TOK = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def local_dt(stamp):
    """ISO stamp -> local datetime; local so a 1 AM session counts as 1 AM, not UTC evening."""
    try:
        dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone()


def project_name(cwd, folder):
    """Readable project name from the session's working folder."""
    if not cwd:
        return folder.strip("-").split("-")[-1] or "home"
    cwd = cwd.split("/.claude/worktrees/")[0].rstrip("/")
    name = os.path.basename(cwd)
    return "home" if cwd == os.path.expanduser("~") else name


def tool_label(name):
    """Group MCP tools by server: mcp__claude-in-chrome__navigate -> claude-in-chrome."""
    if name.startswith("mcp__"):
        server = name.split("__")[1]
        return server if len(server) < 30 else "connector"
    return name


STOP = set("""
a about above after again all also am an and any are aren't as at be because been before being below between both but by
can can't cannot could couldn't did didn't do does doesn't doing don't down during each few for from further had hadn't has
hasn't have haven't having he her here hers herself him himself his how i i'd i'll i'm i've if in into is isn't it it's its
itself let's me more most mustn't my myself no nor not of off on once only or other ought our ours ourselves out over own
same she should shouldn't so some such than that that's the their theirs them themselves then there there's these they
this those through to too under until up very was wasn't we were weren't what what's when where which while who whom why
will with won't would wouldn't you you'd you'll you're you've your yours yourself
just like want need make made also please thanks thank okay yes yeah fine good great sure right well much many even every
get got give show tell know think see look check use using used way thing things now still again first next last time
work working really take same new one two lets dont doesnt isnt cant wont im ive id youre thats whats theres hey hi hello
something anything everything someone done going go want wants needed needs better best able also kind lot bit actually
already maybe want would could should might must shall into onto upon also etc via per hai kya karo bhi nahi aur yeh woh
mein main ko ke ki se par hum tum aap abhi phir bas nope hmm ok ah oh also its can't let try trying help add create
put keep start stop find found back part another other others whole sure here there where these those over under
claude code session file files folder update updated updates pasted text lines image images
detail details example examples added adding screenshot system message messages issue issues error errors problem fixed change changes""".split())


def prompt_words(text):
    """Topic words from what a person typed: the first 60 words, so a pasted log doesn't drown the ask."""
    text = re.sub(r"\[pasted text[^\]]*\]", " ", text.lower())
    text = re.sub(r"https?://\S+|[\w./~-]*/[\w./-]+|`[^`]*`", " ", text.lower())
    words = re.findall(r"[a-z][a-z'+-]{2,}", " ".join(text.split()[:60]))
    return [w.strip("'-") for w in words if w.strip("'-") not in STOP and len(w) > 3]


def longest_streak(days):
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best, prev = max(best, run), d
    return best


def note_prompt(s, text, dt):
    """Count one prompt a person typed: topics, how it opens, the hour it was sent."""
    s["prompts"] += 1
    low = text.lower()
    if hash(low[:200]) in s["asked"]:
        return  # the same templated ask sent 500 times is one topic (and one hour), not 500
    s["asked"].add(hash(low[:200]))
    s["heat"][dt.weekday()][dt.hour] += 1
    ws = prompt_words(text)
    s["words"].update(set(ws))  # once per prompt: a word repeated in one ask is one mention
    s["pairs"].update({f"{a} {b}" for a, b in zip(ws, ws[1:])})
    s["mwords"][dt.month - 1].update(set(ws))
    first = re.findall(r"[a-z']+", re.sub(r"\[pasted text[^\]]*\]", " ", low)[:60])
    first = [w for w in first if w not in ("pasted", "text", "image")]
    if first:
        s["openers"][first[0]] += 1
    for k, pat in (("please", r"\bplease\b|\bpls\b|\bplz\b"), ("thanks", r"\bthank|\bthx\b"),
                   ("sorry", r"\bsorry\b"), ("fix", r"\bfix"), ("why", r"\bwhy\b"),
                   ("wow", r"\b(wow|amazing|awesome|perfect|love)\b")):
        if re.search(pat, low):
            s["talk"][k] += 1
    if low.rstrip().endswith("?"):
        s["talk"]["questions"] += 1


def new_state():
    return {
        "tok": Counter(), "month": [0] * 12, "day": Counter(), "heat": [[0] * 24 for _ in range(7)],
        "proj_tok": Counter(), "proj_sess": defaultdict(set), "sess_tok": Counter(), "sess_proj": {},
        "sess_day": {}, "titles": {}, "cost": {}, "models": Counter(), "tools": Counter(),
        "langs": Counter(), "created": set(), "edited": set(), "prompts": 0, "ps_tok": Counter(), "robots": set(), "words": Counter(), "pairs": Counter(),
        "mwords": [Counter() for _ in range(12)], "talk": Counter(), "openers": Counter(), "asked": set(),
        "lines": Counter(), "commands": 0,
    }


def add_tokens(s, dt, n, proj, sid, model):
    s["month"][dt.month - 1] += n
    s["day"][dt.date()] += n
    s["proj_tok"][proj] += n
    s["proj_sess"][proj].add(sid)
    s["sess_tok"][sid] += n
    s["ps_tok"][(proj, sid)] += n
    s["sess_proj"][sid] = proj
    s["sess_day"].setdefault(sid, dt.date())
    s["models"][model] += n


def scan(year):
    """Claude Code."""
    seen = set()
    s = new_state()
    for path in glob.glob(os.path.join(ROOT, "*", "*.jsonl")):
        folder = os.path.basename(os.path.dirname(path))
        with open(path, errors="replace") as fh:
            for line in fh:
                # Substring gates first: the logs run to gigabytes and most lines are tool output.
                usage_line = '"usage"' in line
                prompt_line = '"userType":"external"' in line and '"tool_use_id"' not in line and '"type":"user"' in line
                meta_line = '"custom-title"' in line or '"cost-state"' in line
                if not (usage_line or prompt_line or meta_line):
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                t, sid = d.get("type"), d.get("sessionId")
                if t == "custom-title":
                    s["titles"][sid] = d.get("customTitle", "")
                    continue
                if t == "cost-state":
                    s["cost"][sid] = d  # cumulative per session: the last one wins
                    continue
                dt = local_dt(d.get("timestamp"))
                if not dt or dt.year != year:
                    continue
                if t == "user":
                    # Only prompts a person typed: not headless `claude -p` runs, subagents or compaction summaries.
                    if d.get("entrypoint") == "sdk-cli":
                        s["robots"].add(sid)
                        continue
                    text = (d.get("message") or {}).get("content")
                    if (isinstance(text, str) and not text.startswith("<")
                            and not (d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"))):
                        note_prompt(s, text, dt)
                    continue
                msg = d.get("message") or {}
                usage = msg.get("usage")
                if t != "assistant" or not usage:
                    continue
                key = msg.get("id") or d.get("requestId")
                if key in seen:
                    continue  # resumed sessions replay old messages; count each request once
                seen.add(key)
                n = sum(usage.get(k) or 0 for k in TOK)
                for k in TOK:
                    s["tok"][k] += usage.get(k) or 0
                add_tokens(s, dt, n, project_name(d.get("cwd"), folder), sid, msg.get("model", "unknown"))
                for c in msg.get("content") or []:
                    if not isinstance(c, dict) or c.get("type") != "tool_use":
                        continue
                    name = c.get("name", "")
                    s["tools"][tool_label(name)] += 1
                    fp = (c.get("input") or {}).get("file_path") or ""
                    if name in ("Write", "Edit", "MultiEdit") and fp:
                        ext = os.path.splitext(fp)[1].lower().lstrip(".") or "other"
                        s["langs"][ext] += 1
                        (s["created"] if name == "Write" else s["edited"]).add(fp)
    s["commands"] = s["tools"].get("Bash", 0)
    return s


CODEX_NOISE = ("The following is the Codex", "<", "Automation:", "# AGENTS.md")
CODEX_SHELL = {"exec", "exec_command", "shell", "local_shell", "container.exec"}


def codex_prompt(text):
    """The part of a Codex user message a person typed; Codex wraps it in injected context."""
    if "## My request for Codex:" in text:
        text = text.split("## My request for Codex:", 1)[1]
    text = text.strip()
    if not text or text.startswith(CODEX_NOISE) or text.startswith("#"):
        return ""
    return text


def codex_patch(s, patch):
    """apply_patch text -> lines added/removed, files created/edited, languages."""
    for ln in patch.splitlines():
        if ln.startswith(("*** Add File: ", "*** Update File: ")):
            fp = ln.split(": ", 1)[1].strip()
            (s["created"] if ln.startswith("*** Add") else s["edited"]).add(fp)
            s["langs"][os.path.splitext(fp)[1].lower().lstrip(".") or "other"] += 1
        elif ln.startswith("+") and not ln.startswith("+++"):
            s["lines"]["added"] += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            s["lines"]["removed"] += 1


def scan_codex(year):
    """Codex (CLI and desktop app): token_count events carry a running total per thread."""
    s = new_state()
    try:
        with open(os.path.join(CODEX, "session_index.jsonl")) as fh:
            for line in fh:
                try:
                    o = json.loads(line)
                    s["titles"][o["id"]] = o.get("thread_name", "")  # later lines are renames: last wins
                except (ValueError, KeyError):
                    pass
    except OSError:
        pass
    paths = glob.glob(os.path.join(CODEX, "sessions", "**", "*.jsonl"), recursive=True)
    paths += glob.glob(os.path.join(CODEX, "archived_sessions", "*.jsonl"))
    seen_msgs = set()
    for path in paths:
        sid, proj, model, prev = os.path.basename(path), "home", "unknown", Counter()
        with open(path, errors="replace") as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                typ, p = d.get("type"), d.get("payload") or {}
                if typ == "session_meta":
                    sid = p.get("id") or sid
                    proj = project_name(p.get("cwd"), "")
                    continue
                if typ == "turn_context":
                    model = p.get("model") or model
                    continue
                dt = local_dt(d.get("timestamp"))
                if not dt or dt.year != year:
                    continue
                pt = p.get("type")
                if typ == "event_msg" and pt == "token_count":
                    tot = ((p.get("info") or {}).get("total_token_usage")) or {}
                    if not tot.get("total_tokens"):
                        continue
                    base = prev if tot["total_tokens"] >= prev["total_tokens"] else Counter()  # a drop = reset
                    delta = {k: max(0, (tot.get(k) or 0) - base[k]) for k in
                             ("total_tokens", "input_tokens", "cached_input_tokens", "output_tokens")}
                    prev = Counter({k: tot.get(k) or 0 for k in delta})
                    if delta["total_tokens"]:
                        s["tok"]["cache_read_input_tokens"] += delta["cached_input_tokens"]
                        s["tok"]["input_tokens"] += max(0, delta["input_tokens"] - delta["cached_input_tokens"])
                        s["tok"]["output_tokens"] += delta["output_tokens"]
                        add_tokens(s, dt, delta["total_tokens"], proj, sid, model)
                elif typ == "event_msg" and pt in ("user_message", "item_completed"):
                    item = p.get("item") or {}
                    if pt == "user_message":
                        text, key = p.get("message") or "", (sid, d.get("timestamp"))
                    elif item.get("type") == "UserMessage":
                        text = "".join(c.get("text", "") for c in item.get("content") or [] if isinstance(c, dict))
                        key = item.get("id")
                    else:
                        continue
                    text = codex_prompt(text)
                    if text and key not in seen_msgs:
                        seen_msgs.add(key)
                        note_prompt(s, text, dt)
                elif typ == "response_item" and pt in ("function_call", "custom_tool_call", "web_search_call"):
                    name = p.get("name") or ("web_search" if pt == "web_search_call" else "tool")
                    ns = p.get("namespace") or ""
                    label = tool_label(f"{ns}__{name}") if ns.startswith("mcp__") else (ns or name)
                    if name in CODEX_SHELL:
                        label = "Bash"
                        s["commands"] += 1
                    elif name == "apply_patch":
                        label = "Edit"
                        raw = p.get("input") or p.get("arguments") or ""
                        try:
                            raw = json.loads(raw).get("input", raw) if raw.startswith("{") else raw
                        except (ValueError, AttributeError):
                            pass
                        codex_patch(s, raw if isinstance(raw, str) else "")
                    s["tools"][label] += 1
    return s


def build(s, year, hide, app="claude-code"):
    days = s["day"]
    if not days:
        return None
    sessions = [sid for sid in s["sess_tok"]]
    costs = [s["cost"][sid] for sid in sessions if sid in s["cost"]]
    title = lambda sid: ("Session" if hide else (s["titles"].get(sid) or "Untitled session"))[:48]
    pname = lambda p: f"Project {chr(65 + i)}" if hide else p
    top_proj = s["proj_tok"].most_common(6)
    proj_out = []
    for i, (p, n) in enumerate(top_proj):
        # Rank a project's sessions by tokens spent in THIS project: one long session can span many folders.
        sids = sorted(s["proj_sess"][p], key=lambda x: -s["ps_tok"][(p, x)])
        titles = list(dict.fromkeys(title(x) for x in sids if s["titles"].get(x)))
        proj_out.append({"name": f"Project {chr(65 + i)}" if hide else p, "tokens": n, "sessions": len(sids),
                         "titles": titles[:3]})
    big_sess = s["sess_tok"].most_common(1)[0][0]
    big_cost = s["cost"].get(big_sess, {})
    jan1 = date(year, 1, 1)
    last = date(year, 12, 31) if year < date.today().year else date.today()
    day_arr = [days.get(jan1 + timedelta(days=i), 0) for i in range((last - jan1).days + 1)]
    named = [sid for sid, _ in s["sess_tok"].most_common() if s["titles"].get(sid)]
    first_sid = min(s["sess_day"], key=s["sess_day"].get)
    return {
        "v": 2, "source": app, "ai": "codex" if app == "codex" else "claude", "year": year,
        "range": {"from": min(days).isoformat(), "to": max(days).isoformat()},
        "tokens": {"total": sum(s["tok"].values()), "input": s["tok"]["input_tokens"],
                   "output": s["tok"]["output_tokens"], "cache_read": s["tok"]["cache_read_input_tokens"],
                   "cache_write": s["tok"]["cache_creation_input_tokens"]},
        "cost_usd": round(sum(c.get("totalCostUSD") or 0 for c in costs), 2),
        "lines": {"added": sum(c.get("totalLinesAdded") or 0 for c in costs) or s["lines"]["added"],
                  "removed": sum(c.get("totalLinesRemoved") or 0 for c in costs) or s["lines"]["removed"]},
        "thinking_hours": round(sum(c.get("totalAPIDuration") or 0 for c in costs) / 3.6e6, 1),
        "sessions": len(sessions), "prompts": s["prompts"], "automations": len(s["robots"]),
        "active_days": len(days), "streak": longest_streak(days),
        "months": s["month"], "days": day_arr, "heat": s["heat"],
        "biggest_day": {"date": max(days, key=days.get).isoformat(), "tokens": max(days.values())},
        "projects": proj_out,
        "built": list(dict.fromkeys(title(x) for x in named))[:8],
        "longest": {"title": title(big_sess), "project": pname(s["sess_proj"][big_sess]),
                    "tokens": s["sess_tok"][big_sess], "cost_usd": round(big_cost.get("totalCostUSD") or 0, 2),
                    "lines": big_cost.get("totalLinesAdded") or 0},
        "first": {"date": s["sess_day"][first_sid].isoformat(), "title": title(first_sid)},
        "models": [{"name": m, "tokens": n} for m, n in s["models"].most_common(4) if m != "<synthetic>"],
        "tools": [{"name": k, "n": v} for k, v in s["tools"].most_common(8)],
        "langs": [{"ext": k, "n": v} for k, v in s["langs"].most_common(8)],
        "files": {"created": len(s["created"]), "edited": len(s["edited"] - s["created"])},
        "commands": s["commands"],
        "topics": [{"w": w, "n": n} for w, n in merge_plurals(s["words"]).most_common(14)],
        "phrases": [{"w": w, "n": n} for w, n in s["pairs"].most_common(30) if n >= 5][:8],
        "month_topics": month_topics(s["mwords"]),
        "talk": dict(s["talk"]),
        "opener": s["openers"].most_common(1)[0][0] if s["openers"] else "",
        "agents": s["tools"].get("Agent", 0) + s["tools"].get("Task", 0),
    }


def merge_plurals(c):
    """creators + creator -> creator, so one topic doesn't take two slots."""
    out = Counter(c)
    for w in list(out):
        if w.endswith("s") and w[:-1] in out:
            out[w[:-1]] += out.pop(w)
    return out


def month_topics(mwords):
    """Each month's top word, skipping the year's ever-present words so months read differently."""
    common = Counter()
    mwords = [merge_plurals(c) for c in mwords]
    for c in mwords:
        common.update(set(w for w, _ in c.most_common(5)))
    everywhere = {w for w, n in common.items() if n >= 4}
    out = []
    for c in mwords:
        used = {w for pair in out for w in pair}
        out.append([w for w, _ in c.most_common(30) if w not in everywhere and w not in used][:2])
    return out


def _check():
    d = date(2026, 1, 1)
    assert longest_streak([d, d + timedelta(1), d + timedelta(2), d + timedelta(5)]) == 3
    assert longest_streak([]) == 0
    assert project_name("/Users/x/app/.claude/worktrees/feat", "") == "app"
    assert tool_label("mcp__claude-in-chrome__navigate") == "claude-in-chrome"
    assert prompt_words("Please fix the Chrome extension login at ~/app/src/x.py") == ["chrome", "extension", "login"]
    assert codex_prompt("\n# Files mentioned by the user:\n- a.py\n## My request for Codex:\nfix login") == "fix login"
    assert codex_prompt("<environment_context>cwd</environment_context>") == ""
    s = new_state()
    codex_patch(s, "*** Begin Patch\n*** Add File: a.py\n+x = 1\n+y = 2\n*** Update File: b.md\n-old\n+new\n*** End Patch")
    assert (s["lines"]["added"], s["lines"]["removed"], s["created"], s["edited"]) == (3, 1, {"a.py"}, {"b.md"})
    page = personal_page('<html><script>\n{\nconst A=1;</script></html>', {"name": "</script>"})
    assert page.count("</script>") == 2 and "AIW_DATA" in page
    print("checks pass")


def personal_page(template, data):
    """index.html with the data baked in, so the page opens from disk with no server and no upload."""
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    return template.replace("<script>\n{", f"<script>window.AIW_DATA={blob};</script>\n<script>\n{{", 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--year", type=int, default=date.today().year)
    ap.add_argument("--hide-titles", action="store_true", help="replace project and session names")
    ap.add_argument("--out", help="output file (default my-ai-wrapped-<year>.json)")
    ap.add_argument("--app", choices=["all", "claude-code", "codex"], default="all")
    ap.add_argument("--no-open", action="store_true", help="don't open the page in your browser")
    ap.add_argument("--check", action="store_true", help="run the self-checks and exit")
    a = ap.parse_args()
    if a.check:
        _check()
        raise SystemExit
    apps = {"claude-code": (scan, ROOT), "codex": (scan_codex, CODEX)}
    template = os.path.join(HERE, "index.html")
    template = open(template).read() if os.path.exists(template) else None
    vendor = os.path.join(HERE, "vendor", "mediabunny.js")
    if template and os.path.exists(vendor):  # inline the video encoder so the page made on disk still exports smooth video
        template = template.replace('<script src="vendor/mediabunny.js"></script>', "<script>" + open(vendor).read() + "</script>", 1)
    made = []
    for app, (fn, where) in apps.items():
        if a.app not in ("all", app) or not os.path.isdir(where):
            continue
        data = build(fn(a.year), a.year, a.hide_titles, app)
        if not data:
            print(f"{app}: no activity in {a.year}.")
            continue
        out = a.out if a.out and a.app != "all" else f"my-ai-wrapped-{a.year}-{app}.json"
        with open(out, "w") as fh:
            json.dump(data, fh, separators=(",", ":"))
        msg = f"{app}: {data['tokens']['total']:,} tokens, {data['sessions']} sessions, {data['active_days']} days -> {out}"
        if template:
            html = out.rsplit(".", 1)[0] + ".html"
            with open(html, "w") as fh:
                fh.write(personal_page(template, data))
            made.append(os.path.abspath(html))
            msg += f" and {html}"
        print(msg)
    if not made and not template:
        print("Open https://amantrends.github.io/ai-wrapped and drop the .json file on the page.")
    elif not made:
        raise SystemExit("No Claude Code or Codex logs found on this computer. "
                         "Use the page instead: https://amantrends.github.io/ai-wrapped")
    if made and not a.no_open:
        webbrowser.open("file://" + made[0])
