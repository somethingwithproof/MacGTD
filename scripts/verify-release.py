#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Thomas Vincent <thomasvincent@gmail.com>
# SPDX-License-Identifier: MIT

"""Check the full release ZIP against the checkout before writing checksums."""

from pathlib import Path
import sys
import zipfile


def verify(archive_path):
    root = Path(__file__).resolve().parents[1]
    expected = {name: root / name for name in ("LICENSE", "README.md", "scripts/i18n.py")}
    for directory in ("workflows", "locales"):
        for path in (root / directory).rglob("*"):
            if path.is_file() and path.name != ".DS_Store":
                expected[path.relative_to(root).as_posix()] = path

    # The release replaces the checked-in binary with the current compilation.
    library = "GTDLib.scptd/Contents/Resources/Scripts/main.scpt"
    expected[f"workflows/alfred/{library}"] = root / "dist" / library
    with zipfile.ZipFile(archive_path) as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            source = expected.pop(entry.filename, None)
            if source is None:
                raise SystemExit(f"Unexpected or duplicate release file: {entry.filename}")
            if archive.read(entry) != source.read_bytes():
                raise SystemExit(f"Release file differs from source: {entry.filename}")
    if expected:
        raise SystemExit(f"Missing release files: {', '.join(sorted(expected))}")


if __name__ == "__main__":
    verify(sys.argv[1])
