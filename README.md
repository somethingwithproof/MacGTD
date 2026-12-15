# MacGTD

[![CI](https://github.com/somethingwithproof/MacGTD/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/somethingwithproof/MacGTD/actions/workflows/ci.yml)
[![Native E2E](https://github.com/somethingwithproof/MacGTD/actions/workflows/e2e.yml/badge.svg?branch=main)](https://github.com/somethingwithproof/MacGTD/actions/workflows/e2e.yml)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=somethingwithproof_MacGTD&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=somethingwithproof_MacGTD)
[![Release](https://img.shields.io/github/v/release/somethingwithproof/MacGTD)](https://github.com/somethingwithproof/MacGTD/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/somethingwithproof/MacGTD/badge)](https://scorecard.dev/viewer/?uri=github.com/somethingwithproof/MacGTD)

**Languages:** **English** · [Deutsch](docs/i18n/de/README.md) · [Español](docs/i18n/es/README.md) · [Français](docs/i18n/fr/README.md) · [Italiano](docs/i18n/it/README.md) · [Português (BR)](docs/i18n/pt-BR/README.md) · [Nederlands](docs/i18n/nl/README.md) · [Русский](docs/i18n/ru/README.md) · [Українська](docs/i18n/uk/README.md) · [日本語](docs/i18n/ja/README.md) · [한국어](docs/i18n/ko/README.md) · [简体中文](docs/i18n/zh-CN/README.md) · [繁體中文](docs/i18n/zh-TW/README.md) · [العربية](docs/i18n/ar/README.md) · [हिन्दी](docs/i18n/hi/README.md) · [Polski](docs/i18n/pl/README.md) · [Türkçe](docs/i18n/tr/README.md) · [Svenska](docs/i18n/sv/README.md) · [Tiếng Việt](docs/i18n/vi/README.md) · [Bahasa Indonesia](docs/i18n/id/README.md)

<details><summary>More languages (28 locales)</summary>

[Afrikaans](docs/i18n/af-ZA/README.md) · [አማርኛ](docs/i18n/am-ET/README.md) · [العربية (مصر)](docs/i18n/ar-EG/README.md) · [العربية (المغرب)](docs/i18n/ar-MA/README.md) · [বাংলা](docs/i18n/bn/README.md) · [Bosanski](docs/i18n/bs/README.md) · [فارسی](docs/i18n/fa/README.md) · [Filipino](docs/i18n/fil/README.md) · [Français (Maroc)](docs/i18n/fr-MA/README.md) · [Français (Sénégal)](docs/i18n/fr-SN/README.md) · [Hausa](docs/i18n/ha-NG/README.md) · [עברית](docs/i18n/he/README.md) · [Hrvatski](docs/i18n/hr/README.md) · [Igbo](docs/i18n/ig-NG/README.md) · [Malagasy](docs/i18n/mg-MG/README.md) · [मराठी](docs/i18n/mr/README.md) · [Bahasa Melayu](docs/i18n/ms/README.md) · [Kinyarwanda](docs/i18n/rw-RW/README.md) · [Soomaali](docs/i18n/so-SO/README.md) · [Српски](docs/i18n/sr/README.md) · [Kiswahili](docs/i18n/sw-KE/README.md) · [தமிழ்](docs/i18n/ta/README.md) · [తెలుగు](docs/i18n/te/README.md) · [ไทย](docs/i18n/th/README.md) · [اردو](docs/i18n/ur/README.md) · [isiXhosa](docs/i18n/xh-ZA/README.md) · [Yorùbá](docs/i18n/yo-NG/README.md) · [isiZulu](docs/i18n/zu-ZA/README.md)

</details>

**MacGTD is a collection of macOS workflows for capturing tasks, organizing reminders, and running timed focus sessions with the apps you already use.**

Built around [Getting Things Done](https://gettingthingsdone.com/), it brings dialog, clipboard, and batch capture to Apple Reminders; event capture to Calendar; and task, note, project, and focus commands to Alfred. AppleScript and Automator keep the native workflows close to macOS. API adapters use Todoist API v1, Notion API 2026-03-11, Microsoft Graph v1.0, and Google Keep v1. Things and OmniFocus adapters are also included. Hosted tests verify the API adapters against a local HTTPS fixture; live compatibility still requires dedicated provider accounts.

## What you can do

- **Capture without switching apps.** Use an Automator Service, an Alfred keyword, or the clipboard to add a task. Batch capture creates one reminder per nonblank line.
- **Turn text into structured tasks.** Parse relative and ISO dates, times, priorities, contexts, and projects using the production AppleScript parser shared by native quick capture and Calendar capture.
- **Capture events and review your inbox.** Create Calendar events with a time, duration, and location; run a five-step weekly review with a brain dump into Reminders.
- **Work in timed focus sessions.** Start, inspect, and stop sessions across processes. Session-owned launchd timers handle expiry and cancellation; JSONL logs provide duration analytics.
- **Use Alfred for more than tasks.** Create Reminders lists for projects, save reference notes, open the inbox for review, capture clipboard text, and edit typed preferences.
- **See your inbox from the menu bar.** The optional SwiftBar/xbar plugin displays incomplete inbox counts and links to capture workflows.

Native behavior is checked on real GitHub-hosted Macs: tests operate Automator dialogs, then read back Reminders and Calendar records. See [testing and compatibility](#testing-and-compatibility) for the scope of that evidence.

## Quick start: Apple Reminders

```bash
git clone https://github.com/somethingwithproof/MacGTD.git
cd MacGTD
open workflows/apple/GTD-QuickCapture.workflow
```

Open the workflow in Automator and run it to try capture. To make it available as a Service, install the bundle under `~/Library/Services`:

```bash
mkdir -p ~/Library/Services
cp -R workflows/apple/GTD-QuickCapture.workflow ~/Library/Services/
```

Assign a shortcut in **System Settings → Keyboard → Keyboard Shortcuts → Services**. Allow Automation access to Reminders when macOS asks. Enter:

```text
Buy groceries @errands +shopping !1 due:tomorrow
```

The native workflow creates a high-priority reminder due tomorrow, routes it to the `shopping` list, and records the context. Without a project or context marker, quick capture uses `Inbox`.

To try the parser without creating a reminder, run
`bash tests/test_natural_language_parser.sh` from the source checkout on macOS.
It checks the example above against the Alfred parser and prints
`Production parser checks passed`. This check does not require Alfred.

## Roadmap

The next capture features under consideration are
[recurring tasks](https://github.com/somethingwithproof/MacGTD/issues/60)
and a [waiting-for list](https://github.com/somethingwithproof/MacGTD/issues/61).
Before shipping recurrence, test what happens across month boundaries and
daylight saving changes. For follow-ups, verify that completing a task clears
the pending reminder. Both features should preserve existing capture syntax
and pass the native Reminders tests on both fresh and upgraded workflows.

## Capture syntax

The native task parser and Alfred task capture recognize these markers. Provider adapters have their own field and routing support.

| Input | Meaning | Example |
| --- | --- | --- |
| `!1`, `!2`, `!3` | High, medium, or low priority | `Fix login !1` |
| `today`, `tomorrow`, `next week` | Relative due date | `Call dentist tomorrow` |
| Weekday or `next weekday` | Weekday due date | `Send report next monday` |
| `due:YYYY-MM-DD` | Explicit due date | `Renew membership due:2027-03-15` |
| Time alongside a date | Due time | `Call Alex tomorrow at 3pm` |
| `@context` | Context marker | `Buy milk @errands` |
| `+project` | Project/list routing | `Draft outline +website` |

`due:today` and `due:tomorrow` are also accepted. Use letters, numbers, underscores, or hyphens in context and project markers. Native quick capture gives project routing precedence over context routing.

Calendar capture uses `@` for the event location and accepts a duration in minutes or hours:

```text
Planning tomorrow 2pm 45m @Conference Room
```

Without an explicit time or duration, Calendar capture uses 9:00 AM and one hour, in the first writable calendar.

## Choose a workflow

### Native Apple workflows

| Workflow | Behavior | Bundle |
| --- | --- | --- |
| Quick capture | Parse task text and create a reminder | [GTD-QuickCapture](workflows/apple/GTD-QuickCapture.workflow) |
| Clipboard capture | Create a reminder from clipboard text | [GTD-ClipboardCapture](workflows/apple/GTD-ClipboardCapture.workflow) |
| Batch capture | Create reminders from multiple lines | [GTD-BatchCapture](workflows/apple/GTD-BatchCapture.workflow) |
| Event capture | Create a Calendar event | [GTD-EventCapture](workflows/apple/GTD-EventCapture.workflow) |
| Weekly review | Guided review and reminder brain dump | [GTD-WeeklyReview](workflows/apple/GTD-WeeklyReview.workflow) |

Open a bundle in Automator to try it, or install it under `~/Library/Services` for keyboard access. Reminders and Calendar need the appropriate macOS Automation permissions.

### Alfred

Requires Alfred with Powerpack. Build the package from current source:

```bash
./scripts/package-alfred.sh
open dist/MacGTD.alfredworkflow
```

You can also download the package from [releases](https://github.com/somethingwithproof/MacGTD/releases). Release packages reflect their tagged source; features added to `main` after a release require a source build.

| Keyword | Action |
| --- | --- |
| `task` | Capture a task with date, context, project, and priority parsing |
| `note` | Store a reference note in Reminders |
| `project` | Create a Reminders list |
| `gtd process` | Open Inbox for human review |
| `clip` | Capture clipboard text |
| `gtd focus` | Start a focus session, inspect status, or stop |
| `gtd analytics` | Inspect recorded focus durations |
| `gtd preferences` | Edit workflow preferences |

```text
task Prepare slides tomorrow @work +presentation !2
gtd focus @work 25
gtd focus status
gtd focus stop
```

Preferences live in `~/Library/Preferences/com.alfredgtd.plist`; focus state and logs live under `~/.gtd`. Preferences have built-in defaults, type checks, validated imports, and atomic writes. Focus sessions do not change system notification settings. Inbox processing opens the list for review; it does not automatically move or complete tasks.

See the [Alfred guide](workflows/alfred/README.md) and [GTDLib library documentation](workflows/alfred/GTDLib.scptd/README.md).

### External capture adapters

All four API capture workflows are exercised through real Automator dialogs and a local TLS fixture in hosted E2E. A separate manual suite tests real vendor persistence when dedicated accounts are configured. Things and OmniFocus require the licensed desktop integration suite.

| Target | Mechanism | Setup / source |
| --- | --- | --- |
| Todoist | API capture | [Workflow and Keychain setup](workflows/todoist/) |
| Notion | Data source API capture | [Workflow and Keychain setup](workflows/notion/) |
| Things 3 | URL scheme | [Workflow](workflows/things/) |
| OmniFocus | AppleScript / URL scheme | [Workflow](workflows/omnifocus/) |
| Microsoft To Do | Microsoft Graph v1.0 | [Workflow](workflows/microsoft/) |
| Google Keep | Workspace Keep API v1 | [Workflow](workflows/google/) |

API adapters require credential setup; Microsoft needs delegated OAuth authorization and Google Keep needs eligible Workspace access:

```bash
./workflows/todoist/setup-todoist.sh
./workflows/notion/setup-notion.sh
./workflows/microsoft/setup-microsoft.sh
./workflows/google/setup-google.sh
```

See [API setup, migration, and authorization requirements](workflows/api/README.md). Existing Notion database IDs migrate only when exactly one data source is found. Microsoft and Google capture use APIs instead of undocumented browser shortcuts. OAuth access tokens require renewal through your OAuth client. Payloads use explicit JSON keys, bounded HTTPS requests, and response confirmation. Error messages retain failure details while redacting the configured API token. See [SECURITY.md](SECURITY.md) for reporting security issues.

### Menu bar and Shortcuts

The [menu bar guide](workflows/menubar/README.md) covers the optional SwiftBar/xbar plugin. Install the Apple Services first, then configure the plugin directory in your menu bar app and link `workflows/menubar/gtd-menubar.sh` into it.

The [Shortcuts guide](workflows/shortcuts/README.md) provides manual setup for text, clipboard, and Siri capture on macOS 12+. Shortcuts and Siri voice activation are outside the hosted test suite.

## Architecture

Automator bundles embed AppleScript so they can run as native Services. Alfred packages the action scripts and passes user input as arguments. GTDLib exposes shared native Reminders operations from editable AppleScript source and a compiled script bundle.

- **One production parser:** `scripts/sync-native-parser.py` embeds the shared parser in Quick Capture and Event Capture; validation detects source drift.
- **Persistent focus state:** separate invocations share session state, with owned launchd jobs and bounded elapsed-time accounting.
- **Reproducible packages:** packaging builds a fresh archive, and tests compare its contents with source. The library has a separate compilation script.
- **Observable tests:** JUnit reports, command logs, and tested build artifacts are retained for 14 days in GitHub Actions.

| Directory | Responsibility |
| --- | --- |
| [`workflows/`](workflows/) | Native bundles, provider adapters, Alfred, Shortcuts, and menu bar scripts |
| [`scripts/`](scripts/) | Packaging, library compilation, parser synchronization, and hosted test provisioning |
| [`tests/`](tests/) | Validation, component checks, and native desktop E2E |
| [`.github/workflows/`](.github/workflows/) | CI, nightly/manual E2E, and repository maintenance |
| [`infra/`](infra/) | Optional local and EC2 Mac runner setup; hosted CI does not require it |

## Testing and compatibility

| Scope | Environment | What is checked |
| --- | --- | --- |
| Validation | GitHub-hosted macOS 15 and 26 | AppleScript compilation, bundles, production parser, action targets, preferences, focus state, fixture API transport, and package round trips |
| Security checks | GitHub-hosted Ubuntu and macOS 15 | Python CodeQL, ShellCheck, and bounded Atheris fuzzing of the compiled production parser |
| Provider adapter E2E | GitHub-hosted `macos-15-intel` | All four production API dialogs, TLS transport, fixture persistence/readback, API failures, cancellation, and Notion source selection |
| Live provider E2E | Manual GitHub-hosted Mac run with dedicated secrets | Real Todoist, Notion, Microsoft, and Google capture and vendor readback; fails if accounts are missing |
| Licensed desktop integrations | Dedicated local account | Things 3, OmniFocus 4, and Alfred UI invocation and persistence |
| Native desktop E2E | GitHub-hosted `macos-15-intel` | Real Automator dialogs; persisted Reminders and Calendar data; weekly review; menu counts; compiled GTDLib; packaged Alfred native actions; real launchd timer expiry and cancellation |
| Optional Alfred UI | Dedicated local account, Alfred 5 + Powerpack | Workflow import, keyword invocation, and reminder readback through the licensed UI |

The [verified API modernization run](https://github.com/somethingwithproof/MacGTD/actions/runs/37857977916) passed **35 validation tests on each validation platform and 26 desktop E2E tests**, with no failures, errors, or skips. Desktop coverage includes 15 native tests and 11 provider adapter tests, including actual transport timeout and transient Keychain checks. Validation also runs repository structure checks. These results cover native behavior and provider fixtures; they do not establish live vendor or licensed-app compatibility. Current status is shown by the badges above.

Pull requests and pushes to `main` run validation followed by native E2E. The E2E workflow also runs nightly and on manual dispatch, including deterministic provider adapter tests. Live vendor tests use the separate manual `live-e2e.yml` workflow. Default CI uses disposable GitHub-hosted Macs, isolated fixtures, and bounded subprocesses; no self-hosted runner or external account credentials are needed for the default suite. The manual live suite requires dedicated provider secrets.

Earlier macOS versions are not validated by current CI. Live provider runs require dedicated secrets and have not yet been verified. Shortcuts/Siri and licensed desktop apps are outside the default hosted suite. Native action tests exercise packaged Alfred scripts directly; they do not establish full Alfred UI compatibility. See [test setup, prerequisites, and coverage](tests/e2e/README.md).

## Localization

User-facing CLI, test runner, and menu bar strings ship in 48 locales (`en`, `de`, `es`, `fr`, `it`, `pt-BR`, `nl`, `ru`, `uk`, `ja`, `ko`, `zh-CN`, `zh-TW`, `ar`, `hi`, `pl`, `tr`, `sv`, `vi`, `id`, `af-ZA`, `am-ET`, `ar-EG`, `ar-MA`, `fr-MA`, `fr-SN`, `ha-NG`, `ig-NG`, `mg-MG`, `rw-RW`, `so-SO`, `sw-KE`, `xh-ZA`, `yo-NG`, `zu-ZA`, `bn`, `fa`, `he`, `mr`, `ta`, `te`, `th`, `ur`, `ms`, `fil`, `bs`, `hr`, `sr`) under `locales/` via `scripts/i18n.py` with zero third-party dependencies. Locale resolution checks `--lang`, then `LC_ALL`, `LC_MESSAGES`, and `LANG`, falling back to `en`.

```bash
python3 scripts/i18n.py --lang de menubar.quick_capture
LANG=ja_JP.UTF-8 workflows/menubar/gtd-menubar.sh
```

## Development

Install [mise](https://mise.jdx.dev/) and use the Python version pinned in `.mise.toml`:

```bash
mise install
mise exec -- python tests/run.py validation
./scripts/package-alfred.sh
./scripts/build-gtdlib.sh
```

Validation writes reports under `test-results/`; build scripts write to `dist/`. To run the hosted desktop suite on `main`:

```bash
gh workflow run e2e.yml --ref main -f test_suite=automator
```

Local desktop E2E requires a dedicated logged-in test account and the permissions described in the [E2E guide](tests/e2e/README.md). The hosted permission-provisioning script is restricted to disposable GitHub-hosted jobs.

Use [Conventional Commits](https://www.conventionalcommits.org/) and follow [CONTRIBUTING.md](CONTRIBUTING.md). Recent changes are recorded in [CHANGELOG.md](CHANGELOG.md).

Security controls, release signature verification, and remaining Scorecard
limitations are documented in the [security assessment](docs/security-assessment.md).
The release workflow builds and attests packages before creating a draft release,
including signed in-toto provenance and Sigstore bundles verified against the
source commit and ref. New provenance applies to those workflow builds, not
older downloads.

## Project history and license

MacGTD consolidates the former MacGTD-Native, MacGTD-Microsoft, MacGTD-Google, and AlfredGTD repositories. It is licensed under the [MIT License](LICENSE).
