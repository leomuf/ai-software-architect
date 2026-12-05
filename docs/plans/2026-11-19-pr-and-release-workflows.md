<!--
SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
SPDX-License-Identifier: MIT
-->

# Implementation plan for pull requests and releases

Proposed on 2026-11-19.

## Status

Implemented for **v0.2.4**, the next planned release. [PR #66](https://github.com/leomuf/ai-software-architect/pull/66)

## Objective

Give maintainers a consistent pull request format, a repeatable release-candidate
verification workflow, and a public release-notes format. Use the existing
three-agent setup. The main chat coordinates, the `implementer` owns edits, and
the `reviewer` independently checks the work and release evidence when asked.

## Review instructions from a trusted checkout

Add a rule to `AGENTS.md` for changes that touch repository instructions,
agent profiles, or release skills. Start the reviewer with instructions from
the maintainer's trusted base revision. Supply the proposed instructions as
part of the diff to review. Verify this with a sample PR that changes
`AGENTS.md` or a release skill. The reviewer should identify the base revision
it used and assess the proposed instructions as part of the review.
[FoxQuiz PR #96](https://github.com/leomuf/foxquiz/pull/96/files)

## 1. Standardize pull request descriptions

1. Create `.github/pull_request_template.md` with four sections, in order.

   | Section | Content |
   | --- | --- |
   | `Summary` | The intended outcome and user impact. |
   | `Context` | The problem, its cause when known, and related issues or prior work. |
   | `Change` | The main implementation decisions and their scope. |
   | `Validation` | The tested commit, relevant commands and results, CI links, and outstanding checks. For a release PR, identify the intended version and its pending release gates. |

   Use short HTML comments for author prompts. Model the structure on
   [PR #42](https://github.com/leomuf/ai-software-architect/pull/42),
   [PR #43](https://github.com/leomuf/ai-software-architect/pull/43),
   [PR #44](https://github.com/leomuf/ai-software-architect/pull/44), and
   [PR #45](https://github.com/leomuf/ai-software-architect/pull/45).
2. Document the observed title convention, such as `fix(codex): …`, in the pull
   request section of `CONTRIBUTING.md`. In `AGENTS.md`, tell the coordinator to read
   the template and fill it from the branch diff and actual verification evidence
   when drafting or creating a PR, including through a CLI or API.
3. Before opening a PR, verify the target repository, base branch, and head
   repository, branch, and commit. Use the fork-qualified head where applicable.
   Before updating a PR description, read the current body and edit a copy. Read
   it again immediately before saving. If it changed, apply the intended edits to
   the latest body and preserve maintainer additions.

**Acceptance.** A sample PR for a small change uses all four headings and clearly
distinguishes local checks, CI results, and pending checks. A fork example
resolves to the intended base and head, and a sample update preserves a
maintainer edit made after the initial read. After the template reaches the
default branch, opening GitHub's PR form pre-fills the body. Verify the form
without submitting it. [GitHub PR template documentation](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository)

## 2. Add the release-candidate preparation skill

Create `.agents/skills/prepare-release-candidate/SKILL.md` and document the
`$prepare-release-candidate` entry point in `docs/RELEASING.md`. Configure explicit
invocation through `agents/openai.yaml` in the skill directory. Keep the gate
procedures, command arguments, and waiver criteria in the existing runbook.
[Release runbook](../RELEASING.md#exact-release-candidate-gates),
[Codex skill documentation](https://learn.chatgpt.com/docs/build-skills#optional-metadata)

1. Record the intended version, exact candidate commit, and checkout status.
   Follow the runbook's pre-merge checks for the PR. Produce release packages and
   release evidence from the reviewed, merged commit in a clean checkout. Verify
   that CI and CodeQL passed for that commit. Run the maintained release-candidate
   script, then record the artifact identity and the results of Gate B package
   inspection. Verify the installed plugin before running model-based gates.
   [Public plugin update procedure](../RELEASING.md#prepare-a-public-plugin-update)
2. Run the maintained structured plugin-mention smoke script for Gate C. For Gate D,
   use `scripts/run-codex-exploratory-evaluations.ps1` for all five canonical fixtures
   when required. Use the runbook's evaluation settings and record the actual plugin,
   model, reasoning effort, speed mode, and report paths. Keep Gate C outside the
   five-fixture performance cohort. Treat `manual-review` as awaiting semantic
   assessment. Record a Gate D waiver only when the runbook permits it and a
   maintainer has recorded the rationale.
3. Generate the performance report with
   `scripts/show-exploratory-performance.ps1`. Compare the candidate with older
   runs that match fixture revision, workload, model, reasoning effort, speed, and
   execution mode. Include the baseline, sample counts, phase coverage, and timing
   statistics such as P50 and P90 where supported by the sample. Distinguish
   observed phase totals from completed workflow totals. If comparable evidence is
   missing, record that gap and leave the comparison open.
4. Maintain a working copy of `docs/release-evidence-template.md` for the exact
   candidate, following the runbook's evidence storage rules. Record each gate's
   result, supporting evidence, and next action. Record Gates E and F from actual
   Desktop and clean-machine results. Use the existing `reviewer` to check candidate
   identity, fixture findings, and baseline comparability. The maintainer confirms
   manual results and records the final go/no-go decision. Tagging and publication
   belong to the separate GitHub publication procedure.
5. At each approval handoff, verify that the PR head, merged candidate, or release
   tag, as applicable, still resolves to the commit supported by the evidence for
   that step. If the commit changes, have the reviewer check the new diff and
   identify which checks to rerun. Obtain approval for the updated commit after
   the required checks pass.

**Acceptance.** Verify that Codex discovers the skill and resolves the runbook and
evidence links. Walk through saved reports that cover a failed gate, a pending
semantic review, and a missing comparable baseline. Each case retains its actual
status and evidence. Check a changed PR head or tag target against a saved report.
The workflow should flag the mismatch and identify the review and checks still
needed. During the next authorized candidate run, verify that the existing scripts
produce the expected evidence for the exact version and that the coordinator
records outstanding manual gates for the maintainer.
[Release evidence template](../release-evidence-template.md),
[Performance history rules](../../AGENTS.md#performance-history)

## 3. Standardize GitHub release notes and draft creation

1. Create `docs/release-notes-template.md` and link it from `Publish Through GitHub`
   in `docs/RELEASING.md`. Use the title `AI Software Architect v<version>` and the
   section order used by the previous releases. Keep version-specific claims,
   filenames, and checksums as placeholders in the template.

   - Short product introduction and **What’s new** since the previous published release.
   - **Hook activation** and current known limitations, when applicable.
   - **Supported platform** and **Installation**, with the current asset names.
   - **Release validation**, with the exact candidate and verified results or a documented waiver.
   - **Integrity**, with the SHA-256 values from the actual release assets.

   [Release v0.2.2](https://github.com/leomuf/ai-software-architect/releases/tag/v0.2.2),
   [release v0.2.3](https://github.com/leomuf/ai-software-architect/releases/tag/v0.2.3)
2. Create `.agents/skills/draft-release-notes/SKILL.md` and configure explicit
   invocation in its `agents/openai.yaml`. Build the notes from `CHANGELOG.md`,
   the changes since the previous published tag, the candidate evidence, and the
   release assets verified against `SHA256SUMS.txt`. Flag missing data for the
   maintainer and include only evidence suitable for public release.
3. Return a Markdown draft by default. When the user explicitly requests a GitHub
   draft, verify the repository, existing release tag, reviewed commit SHA, and
   asset checksums against the runbook. When updating an existing draft, confirm
   it is still a draft, reread the current notes immediately before saving, and
   preserve maintainer edits. Verify the saved draft status, title, and attachments
   and return its URL. Publication remains the maintainer's separate step.
   [GitHub publication runbook](../RELEASING.md#publish-through-github)

**Acceptance.** Render a local example using an existing release and compare it
with the published notes. Test a case with missing evidence and a case with a
checksum mismatch. Both must surface the incomplete verification and avoid
unsupported claims. A sample update should preserve a maintainer's manual edit.
During an authorized draft operation, verify that GitHub contains one draft for
the intended tag with the expected notes and assets.

## Implementation order and completion

The PR template can ship independently. Implement the release-candidate skill
before the release-notes skill so the draft can consume the evidence it produces.
Use the existing code-review workflow to check the templates, links, skill
discovery, and sample outputs. The plan is complete when all three deliverables
meet their acceptance criteria and any checks tied to a future release are
recorded with the release evidence when that candidate is tested.
