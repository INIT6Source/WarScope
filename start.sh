#!/bin/bash
# Starts WarScope on macOS or Linux: bash start.sh
# Needs only Python 3.9 or newer. Keyring is bundled in vendor/, so nothing is installed.

cd "$(dirname "$0")" || exit 1

for py in python3 python; do
    if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
        exec "$py" server.py
    fi
done

echo "WarScope needs Python 3.9 or newer."
echo "Install it from https://www.python.org/downloads/ and run start.sh again."
exit 1
