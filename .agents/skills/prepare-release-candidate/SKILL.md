---
name: prepare-release-candidate
description: Prepare and verify an AI Software Architect release candidate and assemble evidence for the maintainer's release decision.
---

<!--
SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
SPDX-License-Identifier: MIT
-->

# Prepare a release candidate

Use the [release runbook](../../../docs/RELEASING.md) for commands, gate
criteria, and evidence storage. Record the intended version, full Git commit SHA,
and working-tree status. For an unmerged PR, run or assess the runbook's
[pre-merge checks](../../../docs/RELEASING.md#prepare-a-public-plugin-update) and
report the future release gates as pending. Build release packages and write
candidate release evidence only from a clean checkout of the reviewed, merged
commit. Verify successful CI and CodeQL runs for that exact SHA.

## Run or assess the gates

Use the maintained commands in
[Gates A–F](../../../docs/RELEASING.md#exact-release-candidate-gates).

- **A and B.** Run `scripts/run-release-candidate-gates.ps1` for the exact version
  and inspect the package as required by Gate B. Record the manifest version,
  provenance digest, ZIP name and SHA-256, and inspection results. Preserve that
  candidate for the remaining gates.
- **C and D.** Verify that the one enabled installation is the exact candidate,
  with the current hooks activated, before model calls. Run
  `scripts/run-codex-plugin-invocation-smoke.ps1` for Gate C. When Gate D is
  required, run `scripts/run-codex-exploratory-evaluations.ps1` for all five
  canonical fixtures using the runbook settings. Record the detected plugin
  identity and version, model, reasoning effort, speed mode, and report paths.
  Keep Gate C outside the exploratory performance cohort. A failed gate stays
  failed, and `manual-review` stays pending until the expected and forbidden
  behaviors have been assessed. Record a Gate D waiver only when the runbook's
  conditions are met and the maintainer supplies the rationale.
- **E and F.** Record actual Desktop and clean-machine observations for the same
  candidate, including first-attempt uninstall. Leave unfinished or inaccessible
  manual checks pending for the maintainer.

Generate the performance report using `scripts/show-exploratory-performance.ps1`.
Compare the candidate with older cohorts matching fixture revision, workload,
model, reasoning effort, speed mode, and execution mode. Name the baseline and
report sample counts, phase coverage, and supported timing statistics under the
[performance history rules](../../../AGENTS.md#performance-history). Report
observed phase totals and completed workflow totals separately. If no comparable
baseline is available, document the gap and leave the comparison open.

## Hand off the decision

Keep a working copy of the
[release evidence template](../../../docs/release-evidence-template.md) under
the ignored `.tmp/` directory or outside the checkout, following the
[evidence storage rules](../../../docs/RELEASING.md#record-release-evidence).
For each gate, retain its status, evidence, and next action. Include the full
candidate SHA, package identity, fixture findings, and performance comparison.
When delegated, return this handoff to the coordinator. The coordinator sends
it to `reviewer` for an independent check under
[AGENTS.md](../../../AGENTS.md#release-handoff). Follow the trusted-base instruction
rule when the proposed diff changes instructions. Report any unavailable review
or verification as pending. The maintainer confirms manual results and records
the go/no-go decision.

Resolve the relevant PR head, merged commit, or release tag to its full commit
SHA immediately before requesting review or approval and again when it returns.
Compare the current authoritative ref with the evidence for that step. A
squash merge or another changed commit needs a new review of the diff, the checks
required for the new SHA, and approval of that SHA after those checks pass. Record
the mismatched SHA and pending checks without transferring approval or gate
results between commits. Use the separate
[GitHub publication procedure](../../../docs/RELEASING.md#publish-through-github)
for tagging and publication.
