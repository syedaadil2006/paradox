# 30-day launch plan

Principle: earn attention with things people can verify in under a minute (the demo command and the GIF), and be upfront about limits. Never use bought or exchanged stars, bots, DMs to strangers, or posting the same text everywhere.

## Days 1–7: Preparation
| Day | Action | Done when |
|---|---|---|
| 1 | Apply GitHub settings (`github-settings.md`), upload the social preview | Topics and preview are visible |
| 2 | Test `npx skills add syedaadil2006/paradox` in a clean environment; fix or remove the claim | Result written into the README |
| 3 | Load the skill inside Codex and Cursor; record what happens | Compatibility table updated with ✅/❌ |
| 4–5 | **Host-token benchmark**: 3 tasks × with/without PARADOX in Claude Code, filling in `benchmarks/reports/agent-comparison-template.md` | Real numbers, or an honest "no difference" |
| 6 | Run PARADOX on 3 popular public repos; note false positives and fix the worst | FP issues filed and fixed |
| 7 | Create the v0.1.0 release | Release page live |

## Days 8–14: Early testing
- Ask 5–10 developers you already know (or people who asked for this kind of tool in public threads) to try `full` on their own project, using `outreach-beta.md`. Don't cold-message strangers.
- Collect issues and fix onboarding friction within 48 h.
- Goal: at least 3 people outside the project who ran it on their own code.

## Days 15–21: Public launch (one channel per day, so you can answer every comment)
| Day | Channel | Material |
|---|---|---|
| 15 | X/Twitter thread + LinkedIn post | `posts.md` |
| 16 | r/ClaudeAI (check the self-promo rules that day) | `posts.md` |
| 17 | Show HN (you write it, following `hacker-news-brief.md`) | |
| 18 | r/cursor, r/codex if one exists (check the rules) | |
| 19 | DEV.to article: "How we cut agent context 94% on our own repo (and where it doesn't help)" | `posts.md` outline |
| 20 | skills.sh / agent-skill directories (`distribution.md`) | |
| 21 | Product Hunt (optional; only if the demo GIF and onboarding are polished) | `posts.md` |

## Days 22–30: Keep momentum
- Reply to every issue within 24 h and ship a patch release each week (0.1.x).
- Turn the best user-reported bug into a new rule, and credit the reporter.
- Publish the first community benchmark.
- Only after real users and some traction: suggest PARADOX to the awesome lists (see `distribution.md`. Awesome Claude Code explicitly prefers projects that already have users).

## Milestones (goals, not forecasts)
| Milestone | Most useful actions |
|---|---|
| First external user report | Personal beta invites; the 60-second demo |
| 100 ⭐ | A good Show HN or Reddit thread with the reproducible demo |
| First external contributor | `good first issue` labels on 5 concrete rule ideas |
| First independent benchmark | The benchmark issue form; ask beta users directly |
| 500 ⭐ | The host-token benchmark result (if positive) + DEV article |
| 1,000 ⭐ | Inclusion in skill directories / awesome lists; a framework pack (Django/Next.js) |
| 5,000–10,000 ⭐ | Only realistic if returning users stay: runtime RealityCheck, more languages, reliable integrations |

Track real numbers with `python scripts/growth_tracker.py` (public GitHub API only).
