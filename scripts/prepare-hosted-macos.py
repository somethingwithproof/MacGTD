#!/usr/bin/env python3
"""Provision only GitHub's disposable macOS VM for native desktop tests.

GitHub's own runner image provisions TCC records similarly:
https://github.com/actions/runner-images/blob/main/images/macos/scripts/build/configure-tccdb-macos.sh
This script refuses local and self-hosted environments.
"""
import argparse
import os
from pathlib import Path
import plistlib
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def client_manifest():
    # The privileged child reads only this fixed path, never a path from argv.
    return ROOT / "test-results" / "desktop-clients.plist"


def require_hosted():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise SystemExit("Desktop provisioning is restricted to GitHub-hosted disposable runners")
    if sys.platform != "darwin":
        raise SystemExit("A macOS runner is required")


def run(*args, check=True, timeout=60):
    result = subprocess.run(args, check=False, capture_output=True, text=True, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f"Hosted preflight {args[0]} exited {result.returncode}: {result.stderr}")
    return result


def grant(database_key, clients, accessibility_only=False):
    # CLI input selects a fixed hosted-image database; it never becomes a connection URI.
    databases = {"system": Path("/Library/Application Support/com.apple.TCC/TCC.db"),
                 "user": Path("/Users/runner/Library/Application Support/com.apple.TCC/TCC.db")}
    if database_key not in databases:
        raise RuntimeError("Unknown hosted TCC database")
    database = databases[database_key]
    if not database.is_file():
        raise RuntimeError(f"TCC database is missing: {database}")
    targets = ("com.apple.reminders", "com.apple.iCal", "com.apple.systemevents", "com.apple.Automator")
    with sqlite3.connect(database, timeout=15) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(access)")}
        if not {"service", "client", "client_type", "auth_value"}.issubset(columns):
            raise RuntimeError("Unsupported TCC schema")
        for client, kind in clients:
            services = [("kTCCServiceAccessibility", "UNUSED"),
                        ("kTCCServiceReminders", "UNUSED"),
                        ("kTCCServiceCalendar", "UNUSED")]+[("kTCCServiceAppleEvents", t) for t in targets]
            if accessibility_only:
                services = [("kTCCServiceAccessibility", "UNUSED"),
                            ("kTCCServiceAppleEvents", "com.apple.systemevents")]
            for service, target in services:
                values = {"service": service, "client": client, "client_type": kind,
                          "auth_value": 2, "auth_reason": 4, "auth_version": 1,
                          "csreq": None, "policy_id": None, "flags": 0,
                          "indirect_object_identifier_type": 0,
                          "indirect_object_identifier": target,
                          "indirect_object_code_identity": None,
                          "last_modified": int(time.time()), "pid": 0, "pid_version": 0,
                          "boot_uuid": "UNUSED", "last_reminded": int(time.time())}
                keys = [key for key in values if key in columns]
                # Column names come solely from this fixed allowlist; values are bound.
                statement = "INSERT OR REPLACE INTO access ("+",".join(keys)+") VALUES ("+",".join("?" for _ in keys)+")"
                connection.execute(statement, [values[key] for key in keys])


def wait_for_accessibility(limit=60):
    """Return how many checks it took for a new osascript to read another app's windows."""
    # "UI elements enabled" can be true while window access is still denied, so read
    # windows the same way the dialog driver does.
    script = 'tell application "System Events" to get windows of process "Finder"'
    deadline = time.monotonic() + limit
    attempt = 0
    while (remaining := deadline - time.monotonic()) > 0:
        attempt += 1
        try:
            if run("osascript", "-e", script, check=False, timeout=min(10, remaining)).returncode == 0:
                return attempt
        except subprocess.TimeoutExpired:
            pass  # A hung check counts as denied; the deadline still applies.
        time.sleep(max(0, min(1, deadline - time.monotonic())))
    raise RuntimeError("Hosted runner Accessibility permission did not return")


def main():
    require_hosted()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", choices=("system", "user"))
    parser.add_argument("--accessibility-only", action="store_true")
    parser.add_argument("--refresh-accessibility", action="store_true")
    args = parser.parse_args()
    if args.database:
        manifest = client_manifest()
        if not manifest.is_file():
            raise SystemExit("Client manifest is required")
        grant(args.database, plistlib.loads(manifest.read_bytes()), args.accessibility_only)
        return
    if os.geteuid() == 0:
        raise SystemExit("Run the coordinator as the normal GitHub runner user")
    results = ROOT / "test-results"
    results.mkdir(exist_ok=True)
    if Path.home() != Path("/Users/runner"):
        raise RuntimeError("Unexpected GitHub-hosted test account")
    manifest = client_manifest()
    if args.refresh_accessibility:
        if not manifest.is_file():
            raise RuntimeError("Initial hosted desktop provisioning is required before refresh")
        for database in ("system", "user"):
            run("sudo", "env", "GITHUB_ACTIONS=true", "RUNNER_ENVIRONMENT=github-hosted",
                sys.executable, str(Path(__file__).resolve()), "--database", database,
                "--accessibility-only")
        # macOS can refuse this restart. The check below decides whether access is back.
        restarted = run("sudo", "killall", "tccd", check=False).returncode == 0
        outcome = "access did not return"
        try:
            outcome = f"access checks: {wait_for_accessibility()}"
        finally:
            with (results / "desktop-permission-refresh.log").open("a") as log:
                log.write("Restored initially provisioned Accessibility and System Events grants on disposable "
                          f"hosted VM (tccd restarted: {'yes' if restarted else 'no'}; {outcome})\n")
        print("Hosted desktop Accessibility grants refreshed; application data was preserved")
        return
    binaries = {"/bin/bash", "/bin/zsh", "/usr/bin/osascript", "/usr/bin/automator", str(Path(sys.executable).resolve()),
                sys.executable,
                "/opt/hca/hosted-compute-agent", "/opt/hca/start_hca.sh",
                "/usr/local/opt/runner/provisioner/provisioner", "/usr/local/opt/runner/runprovisioner.sh"}
    for line in run("ps", "-axo", "comm").stdout.splitlines():
        if "Runner.Worker" in line or "Runner.Listener" in line:
            if Path(line.strip()).is_file():
                binaries.add(line.strip())
    clients = [[binary, 1] for binary in sorted(binaries) if Path(binary).is_file()]
    clients += [[bundle, 0] for bundle in ("com.apple.Automator", "com.apple.AutomatorRunner", "com.apple.reminders", "com.apple.iCal")]
    manifest.write_bytes(plistlib.dumps(clients))
    for database in ("system", "user"):
        run("sudo", "env", "GITHUB_ACTIONS=true", "RUNNER_ENVIRONMENT=github-hosted",
            sys.executable, str(Path(__file__).resolve()), "--database", str(database))
    # Refresh only this disposable VM's permission daemon; preflight verifies grants.
    run("sudo", "killall", "tccd", check=False)
    run("open", "-a", "Reminders")
    run("open", "-a", "Calendar")
    time.sleep(2)
    preflight = run("osascript", "-e", 'tell application "System Events" to return UI elements enabled').stdout.strip()
    if preflight != "true":
        raise RuntimeError("Hosted runner Accessibility permission is unavailable")
    # A hosted image may ship an empty Inbox. Remove only that disposable empty fixture.
    run("osascript", "-e", '''tell application "Reminders"
        if exists list "Inbox" then
            if count of reminders of list "Inbox" is not 0 then error "Unexpected pre-existing runner reminders"
            delete list "Inbox"
        end if
        set probe to make new list with properties {name:"MacGTD-hosted-preflight"}
        delete probe
    end tell''')
    run("osascript", "-e", '''tell application "Calendar"
        if count of calendars is 0 then make new calendar with properties {name:"MacGTD-hosted-calendar"}
        return name of first calendar whose writable is true
    end tell''')
    (results / "desktop-preflight.txt").write_text("GitHub-hosted native desktop prerequisites passed\n")
    print("GitHub-hosted native desktop prerequisites passed")


if __name__ == "__main__":
    main()
