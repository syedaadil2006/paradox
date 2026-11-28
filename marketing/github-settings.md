# GitHub settings to apply (requires your approval: these change the public repo)

## Description, topics, social preview
```sh
gh repo edit syedaadil2006/paradox \
  --description "Agent skill for Claude Code, Cursor & Codex: detect fake functionality, rehearse feature removal, map change impact. Local-first, fewer tokens." \
  --add-topic claude-code,cursor,codex,agent-skills,claude-skills,ai-coding,developer-tools,static-analysis,code-analysis,token-optimization,vibe-coding,python,security
```
Social preview: upload `assets/social-preview/social-preview.png` under **Settings → General → Social preview** (there's no API for this).

Topics were chosen to match what PARADOX actually does. I left out `llm` and `prompt-engineering` because PARADOX doesn't call an LLM.

## Rename to `paradox-skill`? (optional)
Pros: easier to search for, and less name collision with other "paradox" projects. Cons: existing links redirect, but the README badges and installer URLs would need updating. If you want it: `gh repo rename paradox-skill`, then replace `syedaadil2006/paradox` across the repo.

## v0.1.0 release (draft notes)
```sh
gh release create v0.1.0 --title "PARADOX 0.1.0 (alpha)" --notes-file marketing/release-notes-0.1.0.md
```
