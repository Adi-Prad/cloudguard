#!/usr/bin/env bash
# CloudGuard demo launcher.
#   macOS:     double-click run-demo.command  (or: bash run-demo.sh)
#   Linux:     bash run-demo.sh
set -u
cd "$(dirname "$0")"

echo "CloudGuard demo - press Enter after each section to continue."
echo

if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "Python 3 was not found on this computer."
    echo "Install it from https://www.python.org/downloads/ and run this file again."
    echo "To READ the demo instead, open docs/generated/DEMO-TRANSCRIPT.txt"
    echo
    read -r -p "Press Enter to close..." _ || true
    exit 1
fi

"$PY" -m pip install -q --disable-pip-version-check -r requirements.txt || {
    echo "Could not install PyYAML automatically (probably offline)."
    echo "If the demo fails to start, run: $PY -m pip install PyYAML"
    echo
}

"$PY" demo/demo.py --pause
echo
read -r -p "Press Enter to close..." _ || true
