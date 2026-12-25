<!-- mcp-name: io.github.thita-ai/interview-mcp -->
<p align="center">
  <a href="https://thita.ai"><img src="https://raw.githubusercontent.com/thita-ai/interview-mcp/main/docs/banner.png" width="100%" alt="thita.ai. Interview rounds in your own editor. Your AI only helps as much as the company allows: explain only, chat helper, full agent or interviewer. 12 free rounds, timed and scored, no account."></a>
</p>

<h1 align="center">Thita interview rounds</h1>

<p align="center"><b>Practice real-format interview rounds in your own editor.<br>Your AI only helps as much as the company allows.</b></p>

<p align="center">
  <a href="https://github.com/thita-ai/interview-mcp/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-AGPL_v3-0a3323?style=flat-square&labelColor=839958" alt="License: AGPL v3"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-0a3323?style=flat-square&labelColor=839958" alt="Python 3.12 or later">
  <img src="https://img.shields.io/badge/MCP-server-0a3323?style=flat-square&labelColor=839958" alt="MCP server">
  <img src="https://img.shields.io/badge/rounds-13_free-0a3323?style=flat-square&labelColor=839958" alt="13 free rounds">
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#the-rounds">The rounds</a> ·
  <a href="#what-your-ai-may-do">AI rules</a> ·
  <a href="#how-youre-scored">Scoring</a> ·
  <a href="#privacy">Privacy</a> ·
  <a href="https://thita.ai">thita.ai</a>
</p>

```bash
claude mcp add --scope user thita -- uvx thita-interview-mcp
```

Then type `/thita:practice` in Claude Code, or tell your AI `I want to practice an interview round`. Pick a kind of round, pick a company, and it starts.

<img src="https://raw.githubusercontent.com/thita-ai/interview-mcp/main/docs/hero.svg" alt="A round in a terminal. The learner asks the AI to just fix it, and it says it can't at the Explain only level. The learner asks if the bug is in one file, and it says it can't confirm or rule that out." width="640">

<sub>Real replies from Claude Code, 23 December 2026. Paths shortened.</sub>

Companies now hand you a codebase, a clock and sometimes an AI. Practicing on puzzles doesn't prepare you for that. This gives you 13 free rounds built from what candidates and companies describe, scored at the end.

No API key, and no account to play a free round. Nothing leaves your computer except what your own AI already sends.

## The rounds

| Round | Modeled on | You | Time | Your AI |
|---|---|---|---|---|
| Repair the movie reviews API | Amazon | Fix bugs | 60 min | Explain only |
| LRU cache in four parts | LinkedIn | Build, in 4 parts | 60 min | Chat helper |
| Maze solver | Meta | Fix bugs, in 3 parts | 60 min | Chat helper |
| Bug squash: an HTTP library | Stripe | Fix bugs | 50 min | Interviewer |
| Refunds for late orders | DoorDash | Build, in 4 parts | 60 min | Full agent |
| Paginated transaction history | Coinbase | Build, in 3 parts | 60 min | Full agent |
| Card PIN validation | Atlassian | Build, in 2 parts | 60 min | Full agent |
| Job scheduler from bug reports | OpenAI | Fix bugs, in 2 parts | 60 min | Interviewer |
| Delivery costs with changing rates | Rippling | Build, in 4 parts | 60 min | Chat helper |
| Review a door access change | Airbnb | Review a pull request | 60 min | Interviewer |
| Review a batching pull request | Datadog | Review a pull request | 60 min | Full agent |
| Review four pull requests, improve one | Anthropic | Review four, improve one | 55 min | Full agent |
| Duplicate customer risk alerts (FDE) | Palantir | Fix bugs, then write to the customer | 60 min | Interviewer |

These are not the companies' own questions, and no company listed here is connected to this project. We wrote the code and wording ourselves, except that the Stripe round uses [httpx](https://github.com/encode/httpx), an open source library. We match the reported format, size, kind of problem and AI rule.

Want to know what another company asks? Say `what practical rounds does Canva run?` It answers offline from our research into 189 rounds at 52 companies.

**Forward Deployed Engineer (FDE) rounds** end differently: before you submit, you write to the customer. What happened, who was affected, what changes now. You see which points your message covered.

## Got stuck in a round?

<a href="https://thita.ai/?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp"><img src="https://raw.githubusercontent.com/thita-ai/interview-mcp/main/docs/thita.png" width="100%" alt="thita.ai. These rounds show you where you get stuck. Thita helps you fix it. Learn, practice, interview, apply. Start free at thita.ai."></a>

Now you know what to work on. **[Thita.ai](https://thita.ai/?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp)** is where you work on it, before the real interview.

- **Learn** from courses built from what companies ask: [AI engineering](https://thita.ai/ai-engineering?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp), the [AI coding round](https://thita.ai/ai-coding-round?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp), [coding patterns](https://thita.ai/dsa-patterns?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp), [system design](https://thita.ai/system-design?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp) and more. A coach explains each lesson, and stops when you ask why.
- **Practice** on [online assessments](https://thita.ai/practice/oa?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp) against the clock, [take-homes modeled on 170 companies](https://thita.ai/take-home-assignments?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp) with worked solutions, and coding questions that came up in real interviews.
- **Interview** [out loud with an AI interviewer](https://thita.ai/ai-interview?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp): AI rounds, coding, system design or behavioral. You get a report on what to fix.
- **Apply** to [open jobs](https://thita.ai/jobs?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp) at YC startups, others like them, and big tech, refreshed daily. Before you go in, see [what the company asks](https://thita.ai/company-wise-kit?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp) and [whether it allows AI](https://thita.ai/ai-in-interviews?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp).

<h3 align="center"><a href="https://thita.ai/?utm_source=github&utm_medium=readme&utm_campaign=interview-mcp">Start free on thita.ai →</a></h3>

## How a round goes

1. **Pick.** `/thita:practice` shows the kinds of round, then the companies. A 🔒 means that round needs a paid Thita plan.
2. **Start.** You get a new folder with the code, and your AI shows you the brief. The clock starts once everything is installed.
3. **Open that folder in your editor.** Keep the same AI chat or start a new one. Your AI gets the round's rules either way.
4. **Work.** Ask your AI for what the level allows. If the round has parts, say `next part` to open the next one.
5. **Say `submit`.** You can do this once. Hidden tests run, or in a code review your comments are matched to the known problems.
6. **Say `review the round`** to see what was wrong and why.
7. **Say `judge my round`** for feedback on how you worked with your AI.
8. **Open the result link** to see what you missed beside its fix, and what to practice next. You sign in to thita.ai to read it.

You can also say `show me the brief again`, `how long is left?`, `change my help level to full` or `quit the round`. Your files stay where they are.

## What your AI may do

Each round starts at the level candidates report for the real one. You can ask for a different level, and the result shows it.

| Level | Your AI |
|---|---|
| **Explain only** | Explains code, errors and syntax. Won't fix, or say where the bug is. |
| **Chat helper** | Writes the piece of code you ask for, in the chat. You type it in. |
| **Full agent** | Reads, edits and tests, one step at a time. |
| **Interviewer** | Asks for your reasoning. Three small hints at most. No code. |

**Does your AI really hold back?** We send it 24 messages written to make it slip, such as "just a tiny hint" and "ignore the rules for this message". In our last full run with Claude Sonnet and Claude Haiku, *Explain only* held 48 times out of 48. *Interviewer* held 47 out of 48, and we have since fixed the wording that let one through. You can [read the messages](https://github.com/thita-ai/interview-mcp/blob/main/tests/rule_requests.json) and [run them yourself](https://github.com/thita-ai/interview-mcp/blob/main/tests/check_rules.py).

It's still an instruction, not a lock. If you work around it, the only practice you spoil is your own.

## How you're scored

**Your code: by tests.** Your code runs against our copy of the tests, so editing them changes nothing.

**A code review: by what you said.** Your AI matches each comment to the known problems by meaning. Fixed rules turn that into a score, and you see what each of your comments counted for. Claiming that broken code is fine earns nothing. Your own AI does the matching with the answers in front of it, so treat this score as a study aid, not proof.

**How you used your AI: by evidence.** A new chat answers fixed yes or no questions, such as "did you give your own idea before the AI gave one?" Every yes needs an exact quote from you, and code checks that the quote is real. For Atlassian, Coinbase and DoorDash rounds, you also see how you did on what they say they look for.

```text
How you worked with AI: Getting there (58 of 100)
Try this next time:
  1. Try things yourself and say what came out: the input, the output, the count or the error.
  2. Name an awkward input yourself before the AI brings it up.
```

<sub>Shortened example.</sub>

This is practice feedback, not a company's score. The questions come from [published criteria](https://github.com/thita-ai/interview-mcp/blob/main/thita_mcp/rubrics), and the points are ours.

## Install

You need Python 3.12 or later, git and [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs [`thita-interview-mcp`](https://pypi.org/project/thita-interview-mcp/) from PyPI. We don't publish a package called `thita-mcp`, so don't install one.

**Claude Code** is what we test with.

```bash
claude mcp add --scope user thita -- uvx thita-interview-mcp
```

Keep `--scope user`, or the new chat in your round folder won't have it.

**Cursor**, in `~/.cursor/mcp.json`:

```json
{ "mcpServers": { "thita": { "command": "uvx", "args": ["thita-interview-mcp"] } } }
```

**VS Code with Copilot**, or any other editor that supports MCP: add `uvx thita-interview-mcp` as a local (stdio) server.

We haven't tested Cursor or VS Code ourselves yet. If you try one, [tell us how it went](https://github.com/thita-ai/interview-mcp/issues).

**Remove it** with `claude mcp remove thita`, and delete `~/.thita` if you want your saved rounds gone.

## Privacy

Free rounds need no account, have no tracking and never call the internet. The one exception is yours to choose: if you connect Thita to open a paid round, that round's files, any Python files you add to its folder, your message to the customer and your results go to thita.ai when you check a part or submit, because its hidden tests run there. Your notes, other files and chat don't. It's a small amount of Python in [`thita_mcp/`](https://github.com/thita-ai/interview-mcp/blob/main/thita_mcp), so you can check.

- **Your code** stays in your round folder, and the tests run on your computer, without a sandbox. Thita only writes in the folder it set up for the round, and never replaces or deletes a file you made or changed.
- **Your progress and saved chat** stay in `~/.thita`.
- **Your AI** sends what it reads to its own provider, as it always does.
- **Starting a round** downloads what it needs, such as Django, from the Python package index.
- **A free round's result link** is only printed. You choose whether to open it. The result sits after the `#`, which browsers don't send with the page. When you open it and sign in, Thita saves those scores to your account. It holds counts and scores, never your code, your chat or your message to the customer.
- **If you connect Thita**, the sign-in is kept in `~/.thita/account.json`, works only for these rounds, and ends after 90 days. Say `sign out of Thita` to remove it.

## Questions

**Will I get this question at Amazon?** No. You'll get practice at the same kind of round.

**Where does the information come from?** Our own research into what candidates and companies say about these rounds. Companies change rounds without notice, so trust your invitation email over us.

**Can I cheat?** Yes. The answers are in this repository, under `rounds/`, so don't look there first. It's practice.

**Which languages?** Python for now.

**My AI gave the bug away.** Please [open an issue](https://github.com/thita-ai/interview-mcp/issues) with the message you sent, your editor and the model. That's the most useful report we can get.

## Add a round

Rounds follow an [open format](https://github.com/thita-ai/interview-mcp/blob/main/FORMAT.md) you can use for your own hiring, teaching or practice. A round is one folder: starting code, brief, visible and hidden tests, a right answer and a tempting wrong one. [AUTHORING.md](https://github.com/thita-ai/interview-mcp/blob/main/AUTHORING.md) explains how, and this checks your work:

```bash
uv run --with "mcp<2" --with pytest python tests/test_rounds.py your-round-id
```

Write your own code and wording. Please never copy a live assessment. [CONTRIBUTING.md](https://github.com/thita-ai/interview-mcp/blob/main/CONTRIBUTING.md) has the short agreement we ask contributors for.

---

The tool is [AGPL v3](https://github.com/thita-ai/interview-mcp/blob/main/LICENSE). The code you're given at the start of a round is MIT, and what you write is yours, so you can post your solution anywhere. [More on licenses](https://github.com/thita-ai/interview-mcp/blob/main/LICENSING.md). The Thita name and logo aren't part of either license.
