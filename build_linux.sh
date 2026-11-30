#!/usr/bin/env bash
set -e
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

if [[ ! -x venv/bin/python ]]; then
    python3 -m venv venv
fi

venv/bin/python -m pip install -r requirements.txt pyinstaller
venv/bin/python -m PyInstaller --noconfirm --clean --onedir --add-data "templates:templates" --name LaplaceSharpen app.py
