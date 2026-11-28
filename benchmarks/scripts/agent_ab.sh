#!/bin/sh
# A/B: the same Claude Code task with and without the PARADOX skill. Reports host-measured usage.
# Usage: sh benchmarks/scripts/agent_ab.sh <project_dir> <out_dir> [trials] [model]
# Needs: claude CLI logged in; PARADOX installed in ~/.claude/skills/paradox.
set -e
P=$1; OUT=$2; N=${3:-2}; MODEL=${4:-sonnet}
TASK="Audit this repository for fake, stub, placeholder or non-functional code: stub functions, hardcoded return values, empty handlers, silently swallowed exceptions, and tests without assertions. Report each finding as path:line with a one-line reason. Do not modify files."
TOOLS="Read Grep Glob Skill Bash(python:*)"   # identical tool set for both arms
mkdir -p "$OUT"
rm -rf "$P/.paradox"
for i in $(seq 1 "$N"); do
  (cd "$P" && claude -p "$TASK" --model "$MODEL" --output-format json --no-session-persistence \
      --disable-slash-commands --allowedTools $TOOLS > "$OUT/without-$i.json" 2> "$OUT/without-$i.err")
  (cd "$P" && claude -p "$TASK (Use the paradox skill.)" --model "$MODEL" --output-format json --no-session-persistence \
      --allowedTools $TOOLS > "$OUT/with-$i.json" 2> "$OUT/with-$i.err")
  echo "trial $i done"
done
