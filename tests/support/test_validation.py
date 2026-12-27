# SPDX-FileCopyrightText: 2026 Thomas Vincent <thomasvincent@gmail.com>
# SPDX-License-Identifier: MIT

from copy import copy
from pathlib import Path
import plistlib
import re
import sys
import tempfile
import unittest
import zipfile

from support.common import ROOT, command


class Validation(unittest.TestCase):
    def test_repository(self):
        command("bash", "tests/validate_repo.sh")

    def test_applescript_syntax(self):
        command("bash", "tests/test_applescript_syntax.sh", timeout=180)

    def test_automator_bundles(self):
        command("bash", "tests/test_automator_loading.sh")

    def test_embedded_parser_is_synchronized(self):
        command("mise", "exec", "--", "python", "scripts/sync-native-parser.py", "--check")

    def test_embedded_provider_adapters_are_synchronized(self):
        command("mise", "exec", "--", "python", "scripts/sync-provider-workflows.py", "--check")

    def test_production_parser(self):
        command("bash", "tests/test_natural_language_parser.sh", timeout=120)

    def test_package_round_trip(self):
        command("bash", "scripts/package-alfred.sh")
        with tempfile.TemporaryDirectory(prefix="macgtd-package-") as directory:
            with zipfile.ZipFile(ROOT / "dist/MacGTD.alfredworkflow") as archive:
                self.assertIsNone(archive.testzip())
                archive.extractall(directory)
            source = ROOT / "workflows/alfred/workflow"
            expected = {p.relative_to(source) for p in source.rglob("*") if p.is_file() and p.name != ".DS_Store"}
            actual = {p.relative_to(directory) for p in Path(directory).rglob("*") if p.is_file()}
            self.assertEqual(actual, expected, "Package contains missing or stale files")
            for path in expected:
                self.assertEqual((source / path).read_bytes(), (Path(directory) / path).read_bytes())

    def test_release_package_round_trip(self):
        command("bash", "scripts/package-release.sh", timeout=120)
        with tempfile.TemporaryDirectory(prefix="macgtd-release-") as directory:
            with zipfile.ZipFile(ROOT / "dist/MacGTD.zip") as archive:
                archive.extractall(directory)
            output, _ = command(sys.executable, "scripts/i18n.py", "--lang", "de",
                                "menubar.quick_capture", cwd=directory)
            self.assertEqual(output, "GTD-Schnellerfassung")
            library = "GTDLib.scptd/Contents/Resources/Scripts/main.scpt"
            self.assertEqual((Path(directory) / "workflows/alfred" / library).read_bytes(),
                             (ROOT / "dist" / library).read_bytes())

    def test_release_rejects_missing_stale_and_nonexecutable_files(self):
        command("bash", "scripts/package-release.sh", timeout=120)
        with tempfile.TemporaryDirectory(prefix="macgtd-verify-") as directory:
            candidate = Path(directory) / "candidate.zip"
            with zipfile.ZipFile(ROOT / "dist/MacGTD.zip") as original:
                for filename, change in (("locales/de.json", "omit"),
                                         ("scripts/i18n.py", "replace"),
                                         ("workflows/menubar/gtd-menubar.sh", "strip-execute")):
                    with self.subTest(file=filename):
                        with zipfile.ZipFile(candidate, "w") as archive:
                            for entry in original.infolist():
                                data = original.read(entry)
                                output = copy(entry)
                                if entry.filename == filename:
                                    if change == "omit":
                                        continue
                                    if change == "replace":
                                        data = b"stale"
                                    else:
                                        output.external_attr &= ~(0o111 << 16)
                                archive.writestr(output, data)
                        with self.assertRaisesRegex(AssertionError, re.escape(filename)):
                            command(sys.executable, "scripts/verify-release.py", candidate)

    def test_release_rejects_inconsistent_alfred_package(self):
        command("bash", "scripts/package-release.sh", timeout=120)
        with tempfile.TemporaryDirectory(prefix="macgtd-alfred-verify-") as directory:
            candidate = Path(directory) / "candidate.alfredworkflow"
            full = ROOT / "dist/MacGTD.zip"
            with zipfile.ZipFile(ROOT / "dist/MacGTD.alfredworkflow") as original:
                name = "scripts/add_task.scpt"
                for change in ("missing", "stale", "duplicate", "extra"):
                    with self.subTest(change=change):
                        with zipfile.ZipFile(candidate, "w") as archive:
                            for entry in original.infolist():
                                if entry.filename != name or change in ("duplicate", "extra"):
                                    archive.writestr(copy(entry), original.read(entry))
                            if change == "stale":
                                archive.writestr(name, b"stale")
                            elif change == "duplicate":
                                with self.assertWarns(UserWarning):
                                    archive.writestr(name, original.read(name))
                            elif change == "extra":
                                archive.writestr("scripts/obsolete.scpt", b"obsolete")
                        invalid = "scripts/obsolete.scpt" if change == "extra" else name
                        with self.assertRaisesRegex(AssertionError, re.escape(invalid)):
                            command(sys.executable, "scripts/verify-release.py", full, candidate)

    def test_alfred_version_is_not_older_than_the_changelog(self):
        info = plistlib.loads((ROOT / "workflows/alfred/workflow/info.plist").read_bytes())
        self.assertRegex(info["version"], r"^\d+\.\d+\.\d+$")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        newest = re.search(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.MULTILINE)
        self.assertIsNotNone(newest)
        self.assertGreaterEqual(*([int(n) for n in v.split(".")] for v in (info["version"], newest[1])))

    def test_alfred_action_targets(self):
        source = ROOT / "workflows/alfred/workflow"
        info = plistlib.loads((source / "info.plist").read_bytes())
        objects = {obj["uid"]: obj for obj in info["objects"]}
        for origin, connections in info["connections"].items():
            self.assertIn(origin, objects)
            for connection in connections:
                self.assertIn(connection["destinationuid"], objects)
        for obj in objects.values():
            if obj["type"] == "alfred.workflow.action.script":
                script = obj["config"]["script"]
                self.assertEqual(obj["config"]["scriptargtype"], 1, "Action input must use argv")
                self.assertNotIn("{query}", script, "User text must not be interpolated into shell source")
                paths = re.findall(r"\./scripts/[\w.-]+\.scpt", script)
                self.assertTrue(paths, f"No packaged script target in {obj['uid']}")
                for path in paths:
                    with self.subTest(action=obj["uid"], script=path):
                        self.assertTrue((source / path).is_file(), f"Alfred references missing script: {path}")
