#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Thomas Vincent <thomasvincent@gmail.com>
# SPDX-License-Identifier: MIT

"""Check the release ZIP and standalone Alfred workflow before writing checksums."""

from pathlib import Path
import stat
import sys
import zipfile


def verify(archive_path, alfred_path=None):
    root = Path(__file__).resolve().parents[1]
    expected = {name: root / name for name in ("LICENSE", "README.md", "scripts/i18n.py")}
    for directory in ("workflows", "locales"):
        for path in (root / directory).rglob("*"):
            if path.is_file() and path.name != ".DS_Store":
                expected[path.relative_to(root).as_posix()] = path

    # The release replaces the checked-in binary with the current compilation.
    library = "GTDLib.scptd/Contents/Resources/Scripts/main.scpt"
    expected[f"workflows/alfred/{library}"] = root / "dist" / library
    if alfred_path is not None:
        prefix = "workflows/alfred/workflow/"
        alfred = {name.removeprefix(prefix): path for name, path in expected.items()
                  if name.startswith(prefix)}
        if "info.plist" not in alfred:
            raise SystemExit("Missing Alfred workflow manifest: info.plist")
        verify_files(alfred_path, alfred)
    verify_files(archive_path, expected)


def verify_files(archive_path, expected):
    with zipfile.ZipFile(archive_path) as archive:
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            source = expected.pop(entry.filename, None)
            if source is None:
                raise SystemExit(f"Unexpected or duplicate release file: {entry.filename}")
            if archive.read(entry) != source.read_bytes():
                raise SystemExit(f"Release file differs from source: {entry.filename}")
            mode = entry.external_attr >> 16
            if (source.stat().st_mode & stat.S_IXUSR) and not (mode & stat.S_IXUSR):
                raise SystemExit(f"Release file lost execute permission: {entry.filename}")
    if expected:
        raise SystemExit(f"Missing release files: {', '.join(sorted(expected))}")


if __name__ == "__main__":
    verify(*sys.argv[1:])
