#!/bin/bash

set -e
cd "$(dirname "$0")"

# Create python virtual environment if it doesn't exist
[ -f .venv/pyvenv.cfg ] || python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

python -m pip install -r requirements.txt

# Launch WarScope
python server.py

