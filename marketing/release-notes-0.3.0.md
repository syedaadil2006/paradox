**JavaScript and TypeScript get real code analysis.**

Most AI-built apps are React/Next.js/Express. RealityCheck now parses JS/TS with Tree-sitter instead of guessing with regex, so it finds the fake parts there too:

- buttons whose handler is empty, or only logs to the console;
- "Saved successfully!" messages that don't actually save anything;
- `throw new Error("Not implemented")` stubs;
- API routes that return hardcoded data (`res.json({ users: 1250 })`) and stat getters that return constants;
- errors swallowed by `catch {}` or `.catch(() => {})`;
- `test()` / `it()` blocks with no `expect`.

**The dependency graph understands modern TS projects:** ESM imports like `./x.js` that point at `x.ts`, and `tsconfig`/`jsconfig` path aliases like `@/components`. On ky and the taxonomy Next.js app, dependency edges went from 0 → 166 and 1 → 259, so impact and feature-removal analysis now work on those codebases.

**Measured:**
- Planted demo: 32/32 defects found statically (7 of them new TypeScript ones) and 4/4 with `--execute`.
- Clean library (Python + TS): 0 findings of medium severity or higher.
- Express, ky and taxonomy (369 JS/TS files): 1 medium finding, a real empty `catch {}` in ky.

**Enable it:**
```sh
pip install tree-sitter tree-sitter-javascript tree-sitter-typescript
```
It's optional. Without these packages PARADOX falls back to its regex rules, and `paradox doctor` tells you.

**Not yet:** the other capabilities (assumptions, future, security) are still Python-first for AST checks.

Upgrade: `npx skills add syedaadil2006/paradox -a claude-code codex cursor`, `git pull` in your skill folder, or re-run the installer.
