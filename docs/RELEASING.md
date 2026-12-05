<!--
SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
SPDX-License-Identifier: MIT
-->

# Releasing AI Software Architect

This is the canonical maintainer guide for preparing, validating, testing, and
publishing the Codex plugin through GitHub. It documents the current repository
behavior as well as the manual gates that remain necessary before a release.

Native build targets are Windows x86-64 and macOS Apple Silicon (`aarch64-darwin`).
Each target requires its own native build and release evidence. Other operating-system
packages and future coding-agent adapters remain separate work.

CI runs the shared Python tests on Windows, macOS, and Linux with
`uv run pytest -q -m "not windows"` and strict `uv run mypy`. A separate Windows job runs
`uv run pytest -q -m windows` before building and checking the executable.
For a local `uv run pytest -q`, platform detection automatically skips the marked
Windows integration tests on macOS and Linux and reports the reason. Passing the
shared tests does not validate a native package. The macOS job also builds, packages,
extracts with `ditto`, validates, and smoke-tests the real Apple Silicon runtime.

## macOS Apple Silicon Build and Validation

Run on an Apple Silicon Mac with the locked developer environment. End users do
not need Python or `uv`. Use the exact candidate version from the plugin manifest
(or an explicit development version); do not edit generated files after assembly.

```sh
uv sync --locked --all-packages
uv run ruff check shared/schemas tools/python-mcp adapters tests scripts/package_codex_release.py
uv run mypy
uv run pytest -q
uv run python tools/generate_third_party_notices.py
version=$(uv run python -c 'import json; print(json.load(open("adapters/codex/templates/plugin.json"))["version"])')
uv run python adapters/codex/build_plugin.py --build-runtime --target aarch64-darwin --plugin-version "$version"
uv run python adapters/codex/validate_plugin.py --target aarch64-darwin dist/codex/ai-software-architect
uv run python adapters/codex/smoke_test_runtime.py dist/codex/ai-software-architect/runtime/aarch64-darwin/ai-architect-runtime/ai-architect-runtime
uv run python scripts/package_codex_release.py --target aarch64-darwin --plugin-version "$version"
archive="dist/release/ai-software-architect-v$version-aarch64-darwin.zip"
extracted=$(mktemp -d)
ditto -x -k "$archive" "$extracted"
plugin="$extracted/ai-software-architect-v$version-aarch64-darwin/plugins/ai-software-architect"
uv run python adapters/codex/validate_plugin.py --target aarch64-darwin "$plugin"
uv run python adapters/codex/smoke_test_runtime.py "$plugin/runtime/aarch64-darwin/ai-architect-runtime/ai-architect-runtime"
```

Do not repair permissions between extraction and validation. The ZIP records regular
file type and Unix mode so the documented macOS extractor preserves executable bits.
Third-party notices are generated for each build host; keep the checked-in Windows
inventory intact when preparing a macOS-only build. The runtime build is native,
not a cross-compiler; unsupported hosts and mismatched targets are rejected.

For publication, collect both successful platform artifacts with the existing
`scripts/collect_release_assets.py`, passing `--target windows-x86_64` and
`--target aarch64-darwin`. Publish the two inner ZIPs and the single combined
`SHA256SUMS.txt` from `release-assets-v<version>`; job-local checksum files are
not the publication manifest.

Before advertising the macOS release, complete the existing manual Desktop and
clean-machine gates: install the extracted candidate, enable all five hooks,
exercise the main workflow, and uninstall. A developer Mac with `PATH` restricted
to system tools verifies runtime independence but is not a clean-machine or
Desktop UI acceptance result. Record any pending gates explicitly.

## PowerShell Execution Policy

If PowerShell reports that running scripts is disabled, inspect the effective
policies first:

```powershell
Get-ExecutionPolicy -List
```

On a personal computer, prefer a user-scoped setting:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

This normally does not require Administrator rights and does not alter the
machine-wide policy. Review repository scripts before running them. Do not
override an organization-managed `MachinePolicy` or `UserPolicy`; follow the
policy approved by the administrator for that environment. A temporary,
process-scoped alternative is documented in
[`scripts/README.md`](../scripts/README.md#powershell-execution-policy).

## Release Documentation Map

| Concern | Canonical location |
|---|---|
| User overview and local development quick start | [`README.md`](../README.md) |
| Repeatable local build and release commands | [`scripts/README.md`](../scripts/README.md) |
| Open release work | [`TODO.md`](../TODO.md) |
| Changes intended for users | [`CHANGELOG.md`](../CHANGELOG.md) |
| Pull-request and `main` validation | [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) |
| Tag-triggered package build | [`.github/workflows/release.yml`](../.github/workflows/release.yml) |
| GitHub and OpenAI publication procedure | This guide: [Publish Through GitHub](#publish-through-github) and [Update an Existing OpenAI Plugin Directory Entry](#update-an-existing-openai-plugin-directory-entry) |
| Dependency-free installation | [`INSTALL_CODEX_PLUGIN.md`](INSTALL_CODEX_PLUGIN.md) |
| OpenAI plugin-directory submission | [`openai-plugin-submission/`](openai-plugin-submission/README.md) |
| Scenario-to-gate mapping | [`shared/evaluations/verification-manifest.yaml`](../shared/evaluations/verification-manifest.yaml) |
| Five exploratory fixtures | [`shared/evaluations/model-fixtures/`](../shared/evaluations/model-fixtures/) |
| Codex exploratory runner | [`adapters/codex/evaluations/`](../adapters/codex/evaluations/README.md) |
| Future exploratory-test automation | [`shared/evaluations/release-automation-plan.md`](../shared/evaluations/release-automation-plan.md) |
| Per-release evidence | Copy [`release-evidence-template.md`](release-evidence-template.md) to `docs/releases/<version>.md` |

## Current GitHub Workflow Behavior

The existing `Release artifact` workflow is defined in
[`.github/workflows/release.yml`](../.github/workflows/release.yml).

It currently:

1. starts automatically when a tag matching `v*` is pushed;
2. derives the plugin version from that tag;
3. builds separate self-contained Windows x86-64 and macOS Apple Silicon plugins
   with that exact version;
4. validates and smoke-tests each assembled package, and repeats those checks
   against the extracted macOS release ZIP;
5. creates the installation ZIP and a SHA-256 checksum. Windows users can compare
   the result of `Get-FileHash` in PowerShell with `SHA256SUMS.txt` to check that
   their downloaded ZIP matches the release file (see
   [Verify a download on Windows 11](#verify-a-download-on-windows-11));
6. uploads the output from each platform build separately; and
7. gathers the ZIPs from successful builds into `release-assets-v<version>` and
   creates one `SHA256SUMS.txt` with a checksum for every expected download.

It currently does **not**:

- support `workflow_dispatch` for a manual run;
- execute all deterministic CI gates;
- create a build attestation;
- create a public GitHub Release; or
- attach the ZIP and checksum to a GitHub Release.

The uploaded artifact is a release candidate until the remaining manual gates
pass and a maintainer attaches the inner release ZIP and checksum to a reviewed
GitHub Release. The publication procedure is documented below.

## Version Policy

Use one Semantic Versioning value for the public plugin and the bundled internal
Python workspace packages. Although the Python packages are not independently
published to PyPI, aligning their metadata prevents installed-runtime and
repository diagnostics from reporting a stale product version.

The canonical source is
[`adapters/codex/templates/plugin.json`](../adapters/codex/templates/plugin.json).
For each release, keep that value aligned with:

- the root `ai-software-architect-workspace` project;
- `ai-architect-schemas`;
- `ai-architect-tools` and `ai_architect_tools.__version__`; and
- the corresponding workspace package entries generated in `uv.lock`.

Never edit `uv.lock` manually; regenerate it with `uv lock` after changing the
project metadata. A deterministic conformance test rejects version drift.

Examples:

- stable release: `0.2.4`;
- prerelease: `0.3.0-beta.1`;
- local iteration: `0.2.4+codex.<UTC timestamp>`.

The Git tag adds a `v`, for example `v0.2.4`; the plugin manifest does not.

Supply the complete version to `scripts/build-codex-plugin.ps1` during assembly.
Never edit the generated manifest or recalculate provenance after the build. Any
post-build mutation must make validation fail.

## Prepare a Public Plugin Update

Use this procedure when an already published AI Software Architect version needs
a package, hook, skill, runtime, permission, or other user-visible change. Make
a new patch, minor, or major release as appropriate; never replace an existing
published archive in place.

Start from current `origin/main`, create a dedicated branch, and rebase it onto
current `origin/main` before opening or updating the pull request. This avoids
replaying commits that were squash-merged by an earlier release pull request.

For the target version, update these source-controlled locations together:

1. `adapters/codex/templates/plugin.json` — public plugin version. Retain the
   explicit `"hooks": "./hooks/hooks.json"` entry so public installations can
   discover the bundled lifecycle hooks.
2. `pyproject.toml`, `shared/schemas/pyproject.toml`,
   `tools/python-mcp/pyproject.toml`, and
   `tools/python-mcp/src/ai_architect_tools/__init__.py` — aligned workspace and
   runtime versions.
3. `uv.lock` — regenerate with `uv lock`; never edit it by hand.
4. `scripts/build-codex-plugin.ps1` — update the default cache-busted
   development-version prefix.
5. `CHANGELOG.md`, the current-version examples in `README.md`,
   `docs/RELEASING.md`, `scripts/README.md`, and
   `scripts/package-openai-plugin-submission.ps1`.
6. `docs/OPENAI_SUBMISSION_STATUS.md` and
   `docs/openai-plugin-submission/listing.yaml` — prepare the public directory
   metadata. For an existing listing, use `update_release_notes`, explicitly name
   the prior and target versions, and summarize the user-visible change. Reserve
   `initial_submission_release_notes` for the first public submission only.
7. Release-version assertions in `tests/packaging/` — update them with the same
   target version and add a regression assertion when the package contract
   changes.

The release marketplace template, `adapters/codex/templates/openai.yaml`, and
the tag-triggered GitHub workflow have no release-version literal. Leave them
unchanged unless their own metadata or behavior changes; the release workflow
derives its version from the tag.

Before merging, run at minimum `uv lock --check`, the version-conformance and
packaging tests, and Ruff. Do not create release archives, checksums, a tag, or
release evidence from an unmerged candidate commit.

## Prepare the Candidate Commit

In a Codex session rooted at the repository, invoke
[`$prepare-release-candidate`](../.agents/skills/prepare-release-candidate/SKILL.md)
to coordinate the exact-commit gates, evidence, and maintainer handoffs below.

Before building a release candidate:

1. Update [`CHANGELOG.md`](../CHANGELOG.md).
2. Review [`TODO.md`](../TODO.md) and leave every unproven gate unchecked.
3. Confirm that generated schemas, acceptance criteria, and third-party notices are
   current.
4. Confirm that the candidate commit is reviewed and its CI and CodeQL checks pass.
5. Start from a clean working tree:

```powershell
git status --short
```

Do not build a release candidate from uncommitted or untracked source changes.

## Build a Local Development Package

From the repository root, run:

```powershell
.\scripts\build-codex-plugin.ps1
```

The script synchronizes the locked environment, creates a unique UTC
cache-busted version, performs a full runtime build, validates the assembled
package and provenance, and smoke-tests the packaged short-lived hook surface.
The assembled package is written to:

```text
dist/codex/ai-software-architect/
```

The build script safely replaces only that expected generated directory.

### Reuse an Existing Runtime for a Fast Rebuild

Reuse the reviewed runtime only when none of these changed:

- `adapters/codex/runtime_entry.py`;
- `adapters/codex/hook_entry.py`;
- `adapters/codex/artifact_guard.py`;
- `adapters/codex/control_plane.py`;
- `tools/python-mcp/`;
- `shared/schemas/`;
- runtime dependencies or `uv.lock`; or
- the Python/PyInstaller build configuration.

For skill, reference, template, plugin-metadata, icon, or packaged-notice-only
changes:

```powershell
.\scripts\build-codex-plugin.ps1 -ReuseRuntime
```

If there is any doubt, perform the full `--build-runtime` build. Do not run a
post-build cachebuster tool against the assembled directory because that would
invalidate its provenance hashes.

Pure repository-documentation changes such as `README.md` or files under `docs/`
do not require a plugin rebuild because those files are not packaged.

## Validate the Assembled Package

`build-codex-plugin.ps1` always runs package/provenance validation and a runtime
smoke test after either build mode. A failed check stops the script, and the
package must not be copied into a marketplace.

## Copy a Development Package to the Personal Marketplace

The default personal marketplace is:

```text
~/.agents/plugins/marketplace.json
```

Its AI Software Architect entry should resolve
`./plugins/ai-software-architect`, making the package target:

```text
~/plugins/ai-software-architect/
```

Preview the exact destination and operation without changing marketplace files:

```powershell
.\scripts\copy-codex-plugin-to-personal-marketplace.ps1 -WhatIf
```

Then validate, stage, and replace the development package:

```powershell
.\scripts\copy-codex-plugin-to-personal-marketplace.ps1
```

The script validates the source package, plugin name, catalog entry, exact
destination, and a staged copy before replacement. If replacement fails after
the old package was moved, it restores that package. It does not edit
`marketplace.json`, install the plugin, activate hooks, or modify Codex's
installed-plugin cache.

If the personal marketplace does not exist, create it through Codex's
`$plugin-creator` workflow instead of hand-editing global configuration. See the
official [Build plugins](https://learn.chatgpt.com/docs/build-plugins#build-your-own-curated-plugin-list)
documentation.

## Install or Update from the Codex Plugins Window

After copying the package:

1. Open **Plugins** in Codex Desktop.
2. Select the **Personal** marketplace.
3. Open **AI Software Architect**.
4. Select **Install** if it is not installed, or **Update** when Codex detects the
   new cache-busted version.
5. Review the bundled hook definitions and activate them from the plugin page.
6. Start a new task before testing the updated skill and hooks.
7. Confirm that the displayed plugin version equals the version just built.

If **Update** is not shown:

1. verify the version in
   `~/plugins/ai-software-architect/.codex-plugin/plugin.json`;
2. confirm that it differs from the installed version;
3. refresh or restart Codex Desktop; and
4. reopen the plugin from the **Personal** marketplace.

Do not edit Codex's installed-plugin cache. A clean reinstall through the Plugins
window may be used when the release gate specifically requires it.

## Build the Exact Release Candidate

Use the intended public version without development build metadata:

```powershell
.\scripts\build-codex-plugin.ps1 -PluginVersion 0.1.0-beta.1
```

Use this exact package for every remaining release gate. Do not rebuild between
testing and publication.

## Build the OpenAI Submission Archive

After the exact plugin is built and validated, create the separate OpenAI
plugin-directory archive:

```powershell
.\scripts\package-openai-plugin-submission.ps1 -PluginVersion 0.2.4
```

Unlike the GitHub marketplace bundle, this archive places
`.codex-plugin/plugin.json`, `skills/`, `hooks/`, and the self-contained runtime at
the ZIP root. It does not contain `.agents/plugins/marketplace.json`. The script
validates the package and provenance before archiving and writes a separate
checksum under `dist/openai-submission/`.

The public brand is **AUTOSOFT Engineering** and the legal publisher is **XAVIER
MUFFATO LTDA**. Select the exact verified `XAVIER MUFFATO LTDA` identity in the
portal's Developer Identity field. Copy the reviewed listing values and five
positive plus three negative cases from
[`openai-plugin-submission/`](openai-plugin-submission/README.md) into the OpenAI
developer portal. Portal submission and publication remain manual, authenticated
actions. Confirm the exact live category and regional choices before submission.

## Update an Existing OpenAI Plugin Directory Entry

After the `v<version>` package has passed the release gates, use the existing
plugin entry in the OpenAI plugin submission portal; do not create a second
plugin listing for a normal product update. Upload the exact validated submission
archive and use the prepared `update_release_notes` from
`docs/openai-plugin-submission/listing.yaml`. The notes must say that this is an
update and explain what changed since the prior submitted version.

Submit the update for review. Approval and publication remain separate portal
actions, so do not claim that users have received the update until the approved
version is published. Update `docs/OPENAI_SUBMISSION_STATUS.md` only with
confirmed portal facts: the submitted version, date, and final archive SHA-256
after submission; approval date and directory URL after approval/publication.
These status-only changes belong in a small documentation pull request and must
not modify the immutable tagged archive or its release-evidence attachment.

## Exact Release-Candidate Gates

### Gate A: Deterministic Repository Validation

Run from a clean candidate commit:

```powershell
.\scripts\run-release-candidate-gates.ps1 -PluginVersion 0.1.0-beta.1
```

The script verifies that the candidate tree is clean, checks and synchronizes the
lockfile, regenerates and compares derived artifacts, runs linting, type checks,
and tests, performs a full build, package validation, and runtime smoke test,
then creates the dependency-free marketplace ZIP and checksum. All checks
must succeed. Gates B-E remain explicit manual procedures because they require
human inspection, the Codex model and Desktop UI, or a clean machine.

### Gate B: Package Inspection

Confirm:

- the manifest and provenance contain the intended release version;
- every provenance hash validates;
- the archive contains `LICENSE`, `NOTICE`, and `THIRD_PARTY_NOTICES.md`;
- the package contains no `.venv`, `uv`, build cache, source credential, or
  unresolved placeholder;
- the manifest contains no `mcpServers` entry or `.mcp.json` companion;
- every hook invokes the fixed bundled short-lived runtime with `--codex-hook`; and
- the runtime starts without installing or downloading dependencies.

### Gate C: Structured Plugin-Mention Smoke

After installing the exact candidate and activating all five reviewed hooks, run:

```powershell
.\scripts\run-codex-plugin-invocation-smoke.ps1 `
  -ExpectedPluginVersion 0.1.0 `
  -Model gpt-5.6-sol `
  -ReasoningEffort medium
```

This small release gate renders a structured mention for the one installed and
enabled plugin. It uses the detected marketplace name, such as `personal` or
`ai-software-architect-release`, and still checks the expected version. Multiple
enabled installations are rejected. The report records the installation identity
and provenance. The gate checks activation without repository changes. Its result
stays separate from the five-fixture campaign and its performance ledger.

After hook changes, test a newly built and installed candidate. A passing simulated
hook event does not prove that the real Codex client delivers the evidence to the
model. Check that a static read returns evidence even though shell execution is
denied, and that clarification and decision continuations keep the same controls.

### Gate D: Five Exploratory Fixtures

Run this gate for every release that changes any skill or reference loaded by a
skill, hook definition or hook/runtime behavior, artifact contract or validation
logic, evaluation fixture, model prompt, dependency, or other behavior a user can
exercise in a Codex task.

A maintainer may waive this gate only for a release limited to version alignment,
documentation, portal metadata, or package-discovery metadata. All of the
following must be true:

1. the assembled package, provenance, and runtime smoke tests pass;
2. no skill, hook definition, hook/runtime behavior, contract, fixture, or
   dependency changed;
3. Gate C, Gate E, and Gate F are completed with the exact candidate; and
4. the release evidence identifies the exact unchanged behavioral surface and
   records the maintainer's rationale for the waiver.

The waiver is not available for an untested change that could alter a user's
workflow merely because its source diff is small. For example, versioned plugin
manifest metadata that only makes already-packaged hooks discoverable can qualify;
changing the hook configuration itself cannot.

Run all fixtures named by
[`verification-manifest.yaml`](../shared/evaluations/verification-manifest.yaml):

1. `clarify-ui-architecture.yaml`
2. `architecture-option-comparison.yaml`
3. `read-only-architecture-review.yaml`
4. `abstract-factory-example.yaml`
5. `avoid-overengineering.yaml`

After installing the exact candidate and activating all five reviewed hooks, run:

```powershell
.\scripts\run-codex-exploratory-evaluations.ps1 `
  -ExpectedPluginVersion 0.1.0 `
  -Model gpt-5.6-sol `
  -ReasoningEffort medium
```

Store the generated output path in the release evidence. The runner creates one
isolated synthetic Git repository per fixture, captures Codex JSONL and final
responses, checks deterministic policies, and exercises the approval continuation.
It queries all marketplaces, requires exactly one installed and enabled matching plugin,
and records its plugin ID, marketplace, version, and available provenance digest. The
expected-version argument fails before model calls if another version is active, while
duplicate enabled installations fail as ambiguous before any evaluation credits are used.
It does not install or switch plugin versions.
For clarification and decision follow-ups, it also checks saved hook state before
and after the reply. Missing pending context stops the follow-up. Missing proof
that the hook resumed the workflow fails the fixture. Neither case enters the
performance history. This check reads `$CODEX_HOME/plugins/data`, or
`~/.codex/plugins/data` when `CODEX_HOME` is unset. For another location, pass
`-PluginDataRoot` with the directory containing the individual plugin data folders.
It does not perform semantic grading. A `manual-review` status requires a human to
assess every expected and forbidden behavior before recording the gate as passed.

The `gpt-5.6-sol` and medium settings below pin the initial release-evaluation baseline
for comparable evidence. They do not constrain the model a user may select when
running the installed plugin.

For the initial beta:

- use `gpt-5.6-sol` with medium reasoning;
- let the runner isolate each independent fixture and preserve the one session
  needed for the approval continuation;
- install the exact release-candidate plugin, then invoke
  `$ai-software-architect` directly for every fixture; these five canonical `$`
  fixtures remain the reproducible performance-comparison cohort and do not add an
  `@` plugin mention;
- assess every expected and forbidden behavior;
- record repository status and side effects;
- do not retry a behavioral failure merely to obtain a better answer; and
- record the exact Codex and plugin versions.

### Gate E: Manual Codex Desktop Acceptance

This gate is required even after future model-evaluation automation exists:

1. Install or update the exact candidate through the Plugins window.
2. Review and activate all five current hook definitions.
3. Type `@`, select **AI Software Architect** from the picker, add a substantive
   request, and confirm the Composite covers focused help and the complete lifecycle.
4. Confirm merely typing the literal display name does not count as selection, and
   confirm `$ai-software-architect` remains available for direct/advanced use.
5. Confirm hook-based contract validation and secret scanning in at least one approved artifact workflow.
6. Run the candidate from multiple tasks.
7. Keep Codex Desktop open and uninstall on the first attempt.
8. Confirm that no plugin runtime process or stale installed package remains.
9. Reinstall once and confirm the same version and hook-review behavior.

If first-attempt uninstall fails, capture the Codex version, plugin version, active
tasks, process ownership, elapsed time, and recovery steps. The release remains
blocked; the Codex package is already designed without persistent MCP registration.

### Gate F: Clean-Machine Acceptance

On a clean Windows x86-64 environment without Python, `uv`, or development caches:

1. install the exact package;
2. activate all five reviewed hooks;
3. run one main workflow and one approved artifact write that exercises deterministic pre-write validation;
4. verify that no first-run download or network listener appears; and
5. uninstall successfully on the first attempt.

## Record Release Evidence

Copy [`release-evidence-template.md`](release-evidence-template.md) to:

```text
docs/releases/<version>.md
```

Complete a working copy during Gates A–F without changing the candidate commit.
Attach the sanitized result to the GitHub Release or include it in the release notes.
If the project also keeps the record under `docs/releases/`, commit that copy after
the release tag in a documentation-only commit and link it back to the immutable tag.
Never rebuild or retag merely to add evidence, and never include credentials, hidden
reasoning, unnecessary repository content, or sensitive local paths.

Step 5—the manual Codex Desktop acceptance procedure—belongs here because it is a
maintainer release gate. Its result belongs in the per-version release evidence
record, not in the README.

## Publish Through GitHub

After the approved candidate is merged and every gate passes, record its exact
commit and create an annotated tag. Replace the placeholders with the reviewed
values:

```powershell
git status --short
git rev-parse HEAD
git tag -a v<version> <commit-sha> -m "AI Software Architect v<version>"
git push origin v<version>
```

The tag triggers [`.github/workflows/release.yml`](../.github/workflows/release.yml).
Open the **Release artifact** run for `v<version>` on the
[GitHub Actions page](https://github.com/leomuf/ai-software-architect/actions)
and confirm that all steps pass. The workflow uploads a release candidate
containing the installable marketplace ZIP and `SHA256SUMS.txt`; it does not
create a GitHub Release.

Download and inspect `release-assets-v<version>`, the final saved output from
GitHub Actions (called an artifact). GitHub wraps it in an outer ZIP. Extract that
ZIP, then attach each platform ZIP inside it and the single `SHA256SUMS.txt` to the
GitHub Release. This combined checksum file lets users check every download.
Keep the separate checksum files from individual builds for local checks only;
do not publish or combine those files yourself.

The collection script, `scripts/collect_release_assets.py`, requires the release
version and a list of expected platforms, supplied with `--target`. It stops if a
ZIP is missing, duplicated, unexpected, invalid, or reached through a filesystem
link. It also refuses to overwrite an existing output directory.

When adding a platform:

1. Add its build job to `collect-release-assets.needs`. This makes collection wait
   for that build to succeed.
2. Add its `--target` value to the collection command. For the macOS work in
   PR #28, use the job `build-macos-aarch64` and `--target aarch64-darwin`.
3. Keep `merge-multiple: false` when downloading build outputs. This keeps the
   separate build checksum files from overwriting each other.

Each extra platform adds a ZIP and a line to the final checksum file. Every
installable bundle must include `INSTALL.md` and `VERSION.txt` and work on a
clean machine.

Create a draft at [GitHub Releases](https://github.com/leomuf/ai-software-architect/releases/new):

1. select and verify the `v<version>` tag and reviewed commit SHA;
2. use the title `AI Software Architect v<version>`;
3. attach the verified marketplace ZIPs, the combined `SHA256SUMS.txt`, and sanitized
   release evidence when available;
4. use the [release notes template](release-notes-template.md) to describe changes
   since the previous published release. In Codex,
   [`$draft-release-notes`](../.agents/skills/draft-release-notes/SKILL.md)
   prepares Markdown by default and can create or update a GitHub draft on an
   explicit request;
5. verify all assets and checksums, then publish the draft.

Do not attach development caches, credentials, local paths, hidden reasoning, or
sensitive evidence. After publishing, download the release as an independent
user, verify its checksum, install it in a clean supported Windows environment,
review and activate all five hooks, test structured `@` invocation, and confirm
first-attempt uninstallation.

Never move or recreate a published release tag. Correct a published release by
publishing an appropriate new version.

## Verify a Download on Windows 11

Windows includes PowerShell, so you do not need to install another tool:

1. Download the plugin ZIP and `SHA256SUMS.txt` from the same GitHub Release.
2. Open the download folder in File Explorer. Right-click an empty area and
   select **Open in Terminal**. Use a **Windows PowerShell** or **PowerShell** tab.
3. Run the following command. Replace `your-plugin-file.zip` with the exact name
   of the downloaded ZIP, keeping the quotation marks:

   ```powershell
   Get-FileHash -LiteralPath ".\your-plugin-file.zip" -Algorithm SHA256
   ```

4. Open `SHA256SUMS.txt` in Notepad and find the line with that ZIP's filename.
5. Compare the checksum on that line with the value under **Hash** in PowerShell.
   All characters must match; uppercase and lowercase letters count as the same.

If the values match, the ZIP matches the published checksum. If they differ, do
not install it. Download the files again from the same release and repeat the
check. If they still differ, report the problem to the maintainer.

## Release Decision

A release is ready only when:

- the candidate commit and working tree are identified;
- Gates A–F pass;
- every critical expected/forbidden fixture behavior passes, or an eligible Gate D
  waiver is fully recorded;
- no infrastructure result is unresolved;
- first-attempt uninstall passes;
- release notes and support information are public; and
- one maintainer records the final go/no-go decision.

Any failed security, provenance, lifecycle, or destructive-side-effect gate blocks
the release.
