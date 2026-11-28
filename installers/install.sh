#!/bin/sh
# PARADOX skill installer (Linux/macOS). Per-user, no sudo.
#   sh installers/install.sh                      # Claude Code + Codex (Cursor reads both)
#   sh installers/install.sh claude cursor codex agents
#   CLI=1 sh installers/install.sh                # also pip-install the `paradox` command
#   UNINSTALL=1 sh installers/install.sh
set -e
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ $# -eq 0 ] && set -- claude codex
for a in "$@"; do
  case "$a" in
    claude|codex|cursor|agents) DEST="$HOME/.$a/skills/paradox" ;;
    *) echo "Unknown agent '$a'. Use: claude codex cursor agents" >&2; exit 1 ;;
  esac
  if [ -e "$DEST" ]; then
    # Only ever replace a previous PARADOX install, never an unrelated folder.
    grep -qx "name: paradox" "$DEST/SKILL.md" 2>/dev/null || { echo "$DEST exists and is not a PARADOX skill; not touching it." >&2; exit 1; }
    rm -rf "$DEST"
  fi
  if [ -n "$UNINSTALL" ]; then echo "Removed $DEST"; continue; fi
  mkdir -p "$DEST"
  cp -R "$ROOT/SKILL.md" "$ROOT/LICENSE" "$ROOT/references" "$ROOT/scripts" "$ROOT/paradox" "$DEST/"
  find "$DEST" -name __pycache__ -type d -prune -exec rm -rf {} +
  echo "Installed skill for $a -> $DEST"
done
if [ -n "$CLI" ] && [ -z "$UNINSTALL" ]; then python3 -m pip install --user "$ROOT"; fi
if [ -n "$UNINSTALL" ]; then echo "If you installed the CLI: python3 -m pip uninstall paradox-skill"; fi
