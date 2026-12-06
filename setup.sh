#!/usr/bin/env bash
# One-time setup on macOS or Linux. Windows: see START_HERE.md, Stage 0.
set -euo pipefail
cd "$(dirname "$0")"

PY=$(command -v python3 || command -v python || true)
[ -z "$PY" ] && { echo "Python 3.9+ is required. Install it from python.org, then run ./setup.sh again."; exit 1; }
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt
echo "Python packages installed in .venv/"

# The resume font must be installed for Word or LibreOffice to render it correctly.
case "$(uname)" in
  Darwin) FONT_DIR="$HOME/Library/Fonts" ;;
  *)      FONT_DIR="$HOME/.local/share/fonts" ;;
esac
mkdir -p "$FONT_DIR"
cp -n fonts/*.ttf "$FONT_DIR"/ 2>/dev/null || true
command -v fc-cache >/dev/null && fc-cache -f "$FONT_DIR" >/dev/null 2>&1 || true
echo "Fonts installed to $FONT_DIR"

if [ -d "/Applications/Microsoft Word.app" ]; then
  echo "Page checks will use Microsoft Word."
elif command -v soffice >/dev/null || command -v libreoffice >/dev/null || [ -d "/Applications/LibreOffice.app" ]; then
  echo "Page checks will use LibreOffice."
else
  echo "NOTE: install LibreOffice (free, libreoffice.org) or Microsoft Word so page counts can be checked."
fi
echo "Setup done."
