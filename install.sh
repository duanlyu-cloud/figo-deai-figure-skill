#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-$HOME/.agents/skills}"
SKILL_NAME="${2:-my-journal-figure-skill}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SCRIPT_DIR/skills/my-journal-figure-skill"
DEST="$TARGET/$SKILL_NAME"

if [[ ! -d "$SOURCE" ]]; then
  echo "Error: skill source directory not found: $SOURCE" >&2
  exit 1
fi

mkdir -p "$TARGET"
rm -rf "$DEST"
cp -R "$SOURCE" "$DEST"
find "$DEST" -type d -name "__pycache__" -exec rm -rf {} +

echo "Installed '$SKILL_NAME' -> $DEST"
echo "Quick check: uv run \"$DEST/scripts/figure_cli.py\" detect-env --output env.json"
