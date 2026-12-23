# SPDX-FileCopyrightText: 2026 Thomas Vincent <thomasvincent@gmail.com>
# SPDX-License-Identifier: MIT

"""Permission recovery must be hosted-only, bounded, and preserve execution."""
from contextlib import nullcontext
import os
import importlib.util
from pathlib import Path
import plistlib
import subprocess
import tempfile
from unittest.mock import Mock, patch
from types import SimpleNamespace
import unittest

from support import gui


class HostedPermissions(unittest.TestCase):
    def setUp(self):
        self.process = Mock()
        self.process.poll.return_value = None
        self.response = {"text": "Synthetic capture", "expected": "Quick Capture"}
        self.denied = AssertionError("osascript is not allowed assistive access")
        for replacement in (
            patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
                                    "MACGTD_E2E_DEDICATED": "1"}),
            patch.object(gui.sys, "platform", "darwin"),
            patch.object(gui.Path, "home", return_value=Path("/Users/runner")),
            patch.object(gui, "_hosted_accessibility_refreshes", 0),
        ):
            replacement.start()
            self.addCleanup(replacement.stop)
        command_patch = patch.object(gui, "command")
        self.command = command_patch.start()
        self.addCleanup(command_patch.stop)

    def test_permission_denial_retries_same_dialog_once(self):
        with patch.object(gui, "dialog", side_effect=[self.denied, None]) as dialog:
            gui.respond(self.process, self.response)
        self.assertEqual(dialog.call_count, 2)
        self.command.assert_called_once()
        self.assertIn("--refresh-accessibility", self.command.call_args.args)
        self.assertEqual(gui._hosted_accessibility_refreshes, 1)

    def test_product_failure_is_not_retried(self):
        with patch.object(gui, "dialog", side_effect=AssertionError("Expected button not found")) as dialog:
            with self.assertRaisesRegex(AssertionError, "Expected button"):
                gui.respond(self.process, self.response)
        self.assertEqual(dialog.call_count, 1)
        self.command.assert_not_called()

    def test_local_and_self_hosted_accounts_are_never_modified(self):
        for environment in ("self-hosted", ""):
            with self.subTest(environment=environment), patch.dict(os.environ, {"RUNNER_ENVIRONMENT": environment}), \
                    patch.object(gui, "dialog", side_effect=self.denied):
                with self.assertRaises(AssertionError):
                    gui.respond(self.process, self.response)
        with patch.object(gui.Path, "home", return_value=Path("/Users/personal")), \
                patch.object(gui, "dialog", side_effect=self.denied):
            with self.assertRaises(AssertionError):
                gui.respond(self.process, self.response)
        self.command.assert_not_called()

    def test_finished_workflow_is_not_replayed(self):
        self.process.poll.return_value = 0
        with patch.object(gui, "dialog", side_effect=self.denied):
            with self.assertRaises(AssertionError):
                gui.respond(self.process, self.response)
        self.command.assert_not_called()

    def test_workflow_completion_during_refresh_is_not_replayed(self):
        self.process.poll.side_effect = [None, 0]
        with patch.object(gui, "dialog", side_effect=self.denied) as dialog:
            with self.assertRaises(AssertionError):
                gui.respond(self.process, self.response)
        self.assertEqual(dialog.call_count, 1)

    def test_repeated_denial_is_blocking(self):
        with patch.object(gui, "dialog", side_effect=self.denied) as dialog:
            with self.assertRaises(AssertionError):
                gui.respond(self.process, self.response)
        self.assertEqual(dialog.call_count, 2)
        self.command.assert_called_once()

    def test_suite_refresh_limit_is_enforced(self):
        gui._hosted_accessibility_refreshes = gui.MAX_HOSTED_ACCESSIBILITY_REFRESHES
        with patch.object(gui, "dialog", side_effect=self.denied) as dialog:
            with self.assertRaises(AssertionError):
                gui.respond(self.process, self.response)
        self.assertEqual(dialog.call_count, 1)
        self.command.assert_not_called()

    def test_refresh_does_not_reinitialize_application_fixtures(self):
        source = gui.ROOT / "scripts/prepare-hosted-macos.py"
        spec = importlib.util.spec_from_file_location("hosted_preparer_test", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            results = root / "test-results"
            results.mkdir()
            (results / "desktop-clients.plist").write_bytes(plistlib.dumps([["/usr/bin/osascript", 1]]))
            with patch.object(module, "ROOT", root), patch.object(module.os, "geteuid", return_value=501), \
                    patch.object(module.sys, "argv", [str(source), "--refresh-accessibility"]), \
                    patch.object(module, "run", side_effect=[
                        SimpleNamespace(returncode=0), SimpleNamespace(returncode=0),
                        SimpleNamespace(returncode=1), SimpleNamespace(returncode=0)]) as run, \
                    patch("builtins.print"):
                module.main()
            self.assertTrue(all("--accessibility-only" in call.args for call in run.call_args_list[:2]))
            self.assertEqual(run.call_args_list[2].args, ("sudo", "killall", "tccd"))
            self.assertEqual(run.call_args_list[3].args[0], "osascript")
            self.assertEqual(run.call_count, 4)
            self.assertIn("tccd restarted: no; access checks: 1",
                          (results / "desktop-permission-refresh.log").read_text())
            with patch.object(module, "ROOT", root), patch.object(module.os, "geteuid", return_value=501), \
                    patch.object(module.sys, "argv", [str(source), "--refresh-accessibility"]), \
                    patch.object(module, "run", return_value=SimpleNamespace(returncode=0)), \
                    patch.object(module, "wait_for_accessibility", side_effect=RuntimeError("did not return")):
                with self.assertRaisesRegex(RuntimeError, "did not return"):
                    module.main()
            self.assertIn("tccd restarted: yes; access did not return",
                          (results / "desktop-permission-refresh.log").read_text())

    def test_refresh_waits_until_window_access_returns(self):
        source = gui.ROOT / "scripts/prepare-hosted-macos.py"
        spec = importlib.util.spec_from_file_location("hosted_preparer_wait_test", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        denied, allowed = SimpleNamespace(returncode=1), SimpleNamespace(returncode=0)
        hung = subprocess.TimeoutExpired("osascript", 10)
        clock = [0]
        with patch.object(module, "time", Mock(monotonic=lambda: clock[0],
                                               sleep=lambda seconds: clock.__setitem__(0, clock[0] + seconds))):
            with patch.object(module, "run", side_effect=[denied, hung, allowed]):
                self.assertEqual(module.wait_for_accessibility(), 3)
            with patch.object(module, "run", return_value=denied) as run:
                with self.assertRaisesRegex(RuntimeError, "did not return"):
                    module.wait_for_accessibility(limit=4)
            self.assertEqual(run.call_count, 4)

            def hang(*_args, timeout, **_kwargs):
                clock[0] += timeout
                raise subprocess.TimeoutExpired("osascript", timeout)

            clock[0] = 0
            with patch.object(module, "run", side_effect=hang):
                with self.assertRaisesRegex(RuntimeError, "did not return"):
                    module.wait_for_accessibility()
            self.assertEqual(clock[0], 60)

    def test_provisioning_grants_lexical_and_resolved_runtime_paths(self):
        source = gui.ROOT / "scripts/prepare-hosted-macos.py"
        spec = importlib.util.spec_from_file_location("hosted_preparer_paths_test", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "python3.12"
            binary.write_text("synthetic executable identity")
            alias = root / "python"
            alias.symlink_to(binary)
            with patch.object(module, "ROOT", root), patch.object(module.os, "geteuid", return_value=501), \
                    patch.object(module.sys, "argv", [str(source)]), \
                    patch.object(module.sys, "executable", str(alias)), \
                    patch.object(module, "run", return_value=SimpleNamespace(stdout="true")), \
                    patch.object(module.time, "sleep"), patch("builtins.print"):
                module.main()
            clients = plistlib.loads((root / "test-results/desktop-clients.plist").read_bytes())
            self.assertIn([str(alias), 1], clients)
            self.assertIn([str(binary.resolve()), 1], clients)

    def test_privileged_child_reads_only_the_fixed_manifest(self):
        source = gui.ROOT / "scripts/prepare-hosted-macos.py"
        spec = importlib.util.spec_from_file_location("hosted_preparer_manifest_test", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(module, "ROOT", root), patch.object(module, "grant") as grant:
                with patch.object(module.sys, "argv", [str(source), "--database", "user"]):
                    with self.assertRaises(SystemExit):
                        module.main()
                grant.assert_not_called()
                with patch.object(module.sys, "argv", [str(source), "--database", "user",
                                                       "--clients", str(root / "other.plist")]), \
                        patch("sys.stderr"):
                    with self.assertRaises(SystemExit):
                        module.main()
                (root / "test-results").mkdir()
                (root / "test-results/desktop-clients.plist").write_bytes(plistlib.dumps([["/bin/zsh", 1]]))
                with patch.object(module.sys, "argv", [str(source), "--database", "user"]):
                    module.main()
            grant.assert_called_once_with("user", [["/bin/zsh", 1]], False)


class FakeAutomator:
    """A finished or running automator process that wrote `text` to its output."""

    def __init__(self, stdout, text, returncode):
        stdout.write(text)
        stdout.flush()
        self.pid = 4242
        self.returncode = returncode

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode


class AutomatorLaunch(unittest.TestCase):
    helper = "Couldn’t communicate with a helper application.\n"
    missing = AssertionError("Expected Automator dialog did not respond: Quick: No matching dialog")

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        for replacement in (
            patch.object(gui, "RESULTS", root),
            patch.object(gui, "installed", side_effect=lambda source: nullcontext(root / "x.workflow")),
            patch.object(gui, "command"),
            patch.object(gui, "osa"),
        ):
            replacement.start()
            self.addCleanup(replacement.stop)

    def launches(self, *outcomes):
        outcomes = list(outcomes)
        return patch.object(gui.subprocess, "Popen", side_effect=lambda *a, **k: FakeAutomator(
            k["stdout"], *outcomes.pop(0)))

    def test_helper_failure_before_first_dialog_relaunches_once(self):
        with self.launches((self.helper, 255), ("{}\n", 0)) as popen, \
                patch.object(gui, "dialog", side_effect=[self.missing, None]) as dialog:
            log = gui.workflow(Path("x.workflow"), [{"expected": "Quick"}])
        self.assertEqual(popen.call_count, 2)
        self.assertEqual(dialog.call_count, 2)
        self.assertIn("helper application", log)

    def test_second_helper_failure_is_not_retried(self):
        with self.launches((self.helper, 255), (self.helper, 255)) as popen, \
                patch.object(gui, "dialog", side_effect=[self.missing, self.missing]):
            with self.assertRaisesRegex(AssertionError, "exited 255 before the dialog"):
                gui.workflow(Path("x.workflow"), [{"expected": "Quick"}])
        self.assertEqual(popen.call_count, 2)

    def test_helper_failure_after_a_delivered_response_is_not_retried(self):
        with self.launches((self.helper, 255)) as popen, \
                patch.object(gui, "dialog", side_effect=[None, self.missing]):
            with self.assertRaises(AssertionError):
                gui.workflow(Path("x.workflow"), [{"expected": "Quick"}, {"expected": "Review"}])
        self.assertEqual(popen.call_count, 1)

    def test_exited_automator_reports_its_own_output(self):
        with self.launches(("The action failed: boom\n", 255)) as popen, \
                patch.object(gui, "dialog", side_effect=[self.missing]):
            with self.assertRaisesRegex(AssertionError, r"(?s)exited 255 before the dialog.*boom"):
                gui.workflow(Path("x.workflow"), [{"expected": "Quick"}])
        self.assertEqual(popen.call_count, 1)
