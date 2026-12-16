#!/bin/bash
# SPDX-FileCopyrightText: 2026 Thomas Vincent <thomasvincent@gmail.com>
# SPDX-License-Identifier: MIT

set -euo pipefail
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"
./scripts/package-alfred.sh
./scripts/build-gtdlib.sh
PACKAGE_DIR=$(mktemp -d "$REPO_ROOT/dist/.release.XXXXXX")
trap 'rm -rf "$PACKAGE_DIR"' EXIT
cp -R workflows "$PACKAGE_DIR/workflows"
cp -R locales "$PACKAGE_DIR/locales"
mkdir -p "$PACKAGE_DIR/scripts"
cp scripts/i18n.py "$PACKAGE_DIR/scripts/i18n.py"
# Ship the library compiled from current source, with its editable source.
rm -rf "$PACKAGE_DIR/workflows/alfred/GTDLib.scptd"
cp -R dist/GTDLib.scptd "$PACKAGE_DIR/workflows/alfred/GTDLib.scptd"
cp LICENSE README.md "$PACKAGE_DIR/"
cd "$PACKAGE_DIR"
zip -r MacGTD.zip workflows locales scripts/i18n.py LICENSE README.md -x '*.DS_Store'
unzip -t MacGTD.zip
python3 "$REPO_ROOT/scripts/verify-release.py" MacGTD.zip "$REPO_ROOT/dist/MacGTD.alfredworkflow"
mv MacGTD.zip "$REPO_ROOT/dist/MacGTD.zip"
cd "$REPO_ROOT/dist"
shasum -a 256 MacGTD.zip MacGTD.alfredworkflow > SHA256SUMS
shasum -a 256 -c SHA256SUMS
