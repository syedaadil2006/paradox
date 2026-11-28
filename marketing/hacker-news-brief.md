# Show HN brief (facts for you to write from; HN wants the post in your own words)

Show HN rules to re-check on posting day (news.ycombinator.com/showhn.html): it must be something people can try, no sign-up walls, and the maker should be in the thread to answer.

- **What it is:** an Agent Skills folder plus a stdlib-only Python engine. 16 local checks over a shared index, graph and cache.
- **Try it in under a minute:** `git clone … && python scripts/paradox.py full --project examples/buggy_shop`
- **Interesting technical bits:** content-hashed incremental index; a cache key that includes PARADOX's own source hash (I found a stale-cache bug that way); removal rehearsal by deleting in a copy and re-importing everything; AST mutation testing; Docker preflight so a missing image can't masquerade as failing tests.
- **Numbers, with their caveats:** −95.1% (estimated) context on a 57k-token repo; medium+ findings on requests/Flask/httpie cut from 423 to 42 after a false-positive review, +137% on a 1k-token toy, 25/25 planted defects (planted by me, so this is an upper bound).
- **What I'd like feedback on:** false positives on real repos, and whether the agent actually spends fewer tokens in practice.
- **Suggested title:** "Show HN: PARADOX – a local skill that checks if AI-written code is faking it"
