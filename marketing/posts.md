# Launch drafts (edit them into your own voice before posting; nothing here is posted automatically)

All numbers come from BENCHMARKS.md. Keep the caveats in.

## X / Twitter
**Short launch**
> I built PARADOX: an open-source agent skill for Claude Code, Cursor & Codex.
> It checks AI-generated code for fake features (stub handlers, hardcoded "stats", buttons that do nothing) locally, and hands your agent compact evidence instead of your whole repo.
> Python only, no API key. 0.1 alpha. github.com/syedaadil2006/paradox

**Thread**
1. AI agents write code that *looks* done. PARADOX is a skill that checks whether it is. 🧵
2. RealityCheck on a demo shop: `verify_token()` always returns True, the "Export CSV" button has an empty onClick, and checkout swallows payment errors. [GIF]
3. FeatureAfterlife: "what if we delete subscriptions in a year?" It deletes it in a throwaway copy and re-imports everything. auth.py breaks, because access control depends on `is_premium`.
4. TokenZero: on PARADOX's own 57k-token repo, the findings an agent reads are ~2.8k tokens (−95.1%, estimated). On tiny projects it's *bigger* than the source; it's not magic.
5. Honest status: 16 capabilities, CI on 3 OSes, RealityCheck runtime mode clicks real buttons in Chromium, host-token savings not measured yet. Help me benchmark it.
6. Install: git clone + one installer, or clone it into ~/.claude/skills. Feedback very welcome.

**Benchmark post:** chart `assets/benchmarks/context.svg` (export it as PNG) + "−95.1% on a real repo, +138% on a toy one. Here's why."

## Reddit: r/ClaudeAI (read the current rules first; flair it as a project / self-promo)
**Title:** I made a Claude Code skill that checks AI-written code for fake features and gives Claude evidence instead of whole files
Body: what problem, the 3 examples above, the measured numbers with caveats, the install command, "what would you want it to check?" Disclose that you're the author.

## Reddit: r/cursor
Lead with the fact that Cursor loads skills from `~/.claude/skills` and `~/.codex/skills`, so one install works for it. Say plainly that you haven't verified it inside Cursor yet and ask testers to confirm. That makes it a genuine request rather than an ad.

## Reddit: r/programming (they prefer technical articles, not product posts)
Submit the DEV article (below), not the repo.

## LinkedIn
Professional framing: the problem with AI-generated code, the "verify, don't trust" approach, local-first design, measured results, and a call for beta testers.

## Hacker News
See `hacker-news-brief.md`. Write the post yourself; HN asks for posts in the author's own voice.

## Product Hunt
- **Tagline:** Check whether AI-written code actually works. Locally.
- **Description:** PARADOX is an open-source skill for Claude Code, Cursor and Codex. It finds fake functionality, rehearses feature removal and maps change impact on your machine, and hands your agent compact evidence instead of your whole repo.
- **Assets:** the 1270×760 gallery (crop frames from `assets/gifs/demo.gif`), the icon `assets/logos/icon.png`, and the social preview.
- **Maker comment:** why you built it, what's measured, and what's not yet.
- **FAQ:** Does it call an LLM? No. Does it run my code? Only with `--execute`, in a copy or with `--docker`. Which languages? Python fully, JS/TS partly.

## DEV / blog outlines
1. *Why AI coding agents waste context*, with a measured −95.1% vs +138%
2. *RealityCheck: 9 signs AI-generated code is faking it* (each with a demo snippet)
3. *FeatureAfterlife: test the deletion before you ship the feature*
4. *Local-first agent skills: put the deterministic work in scripts, not prompts*

## YouTube (record it yourself: screen capture of the real CLI)
- **60 s:** install → `full` on the demo → open `report.html` → afterlife → `tokens`.
- **Titles:** "Is your AI-generated app faking it? (free Claude Code skill)" / "Test deleting a feature before you ship it".
- **Thumbnail:** the icon plus the text "FAKE?" over a screenshot of a red finding.
