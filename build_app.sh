#!/bin/bash
# Build the Eaglys GitBridge macOS .app bundle with PyInstaller.
set -euo pipefail
cd "$(dirname "$0")"

echo "==> Syncing environment (incl. build tools)…"
uv sync --group build

echo "==> Cleaning previous builds…"
rm -rf build dist

echo "==> Running PyInstaller…"
# Call the venv binary directly so `uv run` can't prune PyInstaller.
.venv/bin/pyinstaller --noconfirm eaglys-gitbridge.spec

echo "==> Done: dist/Eaglys GitBridge.app"
