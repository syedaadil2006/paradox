#!/bin/sh
# PARADOX installer (Linux/macOS). No sudo needed; installs for the current user only.
# Usage: sh installers/install.sh [skill_dir]   (default ~/.claude/skills/paradox)
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SKILL_DIR=${1:-"$HOME/.claude/skills/paradox"}
python3 -m pip install --user -e "$ROOT"
mkdir -p "$SKILL_DIR/references"
cp "$ROOT/SKILL.md" "$SKILL_DIR/SKILL.md"
cp "$ROOT/references/capabilities.md" "$SKILL_DIR/references/capabilities.md"
echo "Installed CLI 'paradox' and skill at $SKILL_DIR"
echo "Uninstall: python3 -m pip uninstall paradox-skill && rm -rf '$SKILL_DIR'"
