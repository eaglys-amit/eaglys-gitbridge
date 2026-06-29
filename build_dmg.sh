#!/bin/bash
# Build a distributable DMG for Eaglys GitBridge.
set -euo pipefail
cd "$(dirname "$0")"

APP="Eaglys GitBridge.app"
DMG="EaglysGitBridge.dmg"

# Build the .app first.
./build_app.sh

if ! command -v create-dmg >/dev/null 2>&1; then
    echo "create-dmg not found. Install it with: brew install create-dmg" >&2
    exit 1
fi

echo "==> Staging app for DMG…"
rm -f "$DMG" rw.*.dmg
rm -rf dmg_staging && mkdir dmg_staging
cp -R "dist/$APP" "dmg_staging/"

echo "==> Creating DMG…"
create-dmg \
    --volname "Eaglys GitBridge" \
    --window-pos 200 120 \
    --window-size 800 400 \
    --icon-size 100 \
    --icon "$APP" 200 190 \
    --hide-extension "$APP" \
    --app-drop-link 600 185 \
    "$DMG" "dmg_staging/"

rm -rf dmg_staging
echo "==> Done: $DMG"
