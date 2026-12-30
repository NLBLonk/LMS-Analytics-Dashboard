#!/bin/sh
# Local-only launcher for macOS and Linux
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    printf '%s\n' 'Create the virtual environment and install requirements first. See README.md.' >&2
    exit 1
fi
export USE_MARIADB=false APP_HOST=127.0.0.1
export APP_PORT="${APP_PORT:-52843}"
export LMS_OPEN_BROWSER="${LMS_OPEN_BROWSER:-1}"
exec .venv/bin/python app.py
