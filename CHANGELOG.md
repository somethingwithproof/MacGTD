# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [3.0.1] - 2026-12-27

- Alfred now shows the MacGTD version. The 3.0.0 workflow reported `1.1.0-beta.1` and linked to a page that no longer exists.
- A release tag must now match the version in the Alfred workflow.
- Hosted end-to-end tests wait until Accessibility access works again before retrying a dialog.

## [3.0.0] - 2026-12-22

### Upgrade from 2.0.0

- **Microsoft To Do and Google Keep:** capture now needs API credentials. Version 2.0.0 opened a browser and could not tell whether the item was saved. Run `setup-microsoft.sh` or `setup-google.sh` before you replace the workflow. MacGTD does not renew access tokens, and the Google account must have access to the Workspace Keep API.
- **Notion:** a saved database ID still works when the database has one data source. If it has several, set the data source ID.
- **Todoist in Alfred:** the `todoist` command-line tool is no longer used. Capture calls the Todoist API directly.

See [API setup](workflows/api/README.md) for each service. Capture against live Todoist, Notion, Microsoft and Google accounts has not been tested. CI tests it against a local server.

### Supply-chain hardening

- Added Python CodeQL security scanning and bounded Atheris fuzzing of the compiled native parser, with retained logs and reproducible failure inputs.
- Added tested release packaging, digest checks, GitHub build attestations, and draft release creation from stable tags on `main`.
- Release packages include the original signed in-toto envelope as JSONL alongside Sigstore bundles, with attached-bundle verification pinned to the source commit, ref, and hosted signer before draft creation.
- Added verified detached maintainer signatures for unchanged v1.0.0 and v2.0.0 downloads; these do not establish historical build provenance.
- Dependabot monitors actual fuzzing requirements and requires successful native validation, E2E, CodeQL, and fuzzing before automatic merges.
- Hosted dialog polling tolerates bounded transient System Events process-enumeration errors.
- Hosted Accessibility denials can restore previously approved grants without restarting workflows; guarded regression checks and a live dialog/Keychain recovery test verify this path.

### API modernization

- Notion capture uses API version 2026-03-11 and explicit data source parents, with unambiguous migration from existing database IDs.
- Microsoft To Do capture uses Microsoft Graph v1.0 with delegated OAuth authorization; Google Keep capture uses Workspace Keep API v1. Undocumented browser capture shortcuts are replaced by confirmed API creation.
- Alfred Todoist capture uses the shared unified API v1 adapter instead of an external CLI; setup no longer references retired REST v2 endpoints.
- Date-only due markers remain local calendar dates; explicit times retain their time semantics. Authorization and Keychain writes use stdin so tokens stay out of process arguments.
- API workflows embed a shared adapter and production task parser, with explicit JSON keys, bounded HTTPS transport, and redacted errors.
- Hosted native E2E now exercises all four API dialogs against a local TLS fixture and verifies persistence and failure behavior. Separate live vendor and licensed desktop suites fail on missing prerequisites; live account verification remains pending dedicated credentials.

### Fixed

- The menu bar now shows `?` for unreadable Reminders counts and keeps capture, review and refresh actions available when list loading fails.
- Capture now rejects invalid or repeated due markers regardless of capitalization. A typo such as `Due:tomorow` could leave the task without a due date.
- Task and Calendar capture now recognize spaced times such as `at 3 PM` and `12 AM` without leaving the suffix in the title.
- Native capture uses the tested production parser; date markers, token boundaries, priorities, and list routing preserve task text.
- Alfred's referenced task, note, project, and inbox actions are shipped and receive input as arguments.
- Preferences provide built-in defaults, typed nested settings, validated imports, and atomic writes.
- Focus sessions persist across processes with owned launchd timers, cancellation, expiry, and structured analytics logs.
- GTDLib contains an editable source and compiled native implementation for tasks, dashboard counts, notes, and inbox review.
- API workflow payloads use JSON serialization and bounded transport with confirmed responses; live verification remains pending dedicated test credentials.
- Menu output no longer fails on an empty trailing line; optional runner bootstrap uses valid shell and manual desktop permissions.

### Changed

- CI validates on GitHub-hosted macOS 15 and 26 and runs native desktop E2E on a disposable hosted macOS 15 Intel runner.
- Pull requests, main-branch pushes, scheduled runs, and manual dispatches exercise real Automator dialogs, Reminders, and Calendar with isolated fixtures and retained JUnit/log artifacts.
- Licensed Alfred UI testing remains a separate local suite; hosted tests execute the packaged native actions directly.

## [2.0.0] - 2026-02-08

See the [2.0.0 release notes](https://github.com/somethingwithproof/MacGTD/releases/tag/v2.0.0).

## [1.0.0] - 2026-02-08

### Added

- Consolidated all GTD workflows into a single repository
- Apple Reminders quick-capture workflow (from MacGTD-Native)
- Microsoft To Do quick-capture workflow (from MacGTD-Microsoft)
- Google Keep quick-capture workflow (from MacGTD-Google)
- Alfred workflow with natural language parsing (from AlfredGTD)
  - Multi-app support: Reminders, Todoist, Things, OmniFocus
  - Context, project, priority, and date extraction
  - Focus mode with analytics
  - Configurable preferences
- Unified CI pipeline
- Repository validation tests
- Issue templates (feature, bug, task)
- Contributing guide and security policy

### Changed

- Reorganized directory structure under `workflows/` subdirectories

### Deprecated

- Individual repos (MacGTD-Native, MacGTD-Microsoft, MacGTD-Google, AlfredGTD) are now archived
