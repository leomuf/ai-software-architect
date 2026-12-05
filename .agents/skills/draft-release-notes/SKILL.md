---
name: draft-release-notes
description: Draft public AI Software Architect release notes from verified evidence and assets, with a GitHub draft only on explicit request.
---

<!--
SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
SPDX-License-Identifier: MIT
-->

# Draft release notes

Use the [release notes template](../../../docs/release-notes-template.md) and
return Markdown by default. Read the target version in
[CHANGELOG.md](../../../CHANGELOG.md), compare the exact candidate commit with
the previous published release tag, and use the candidate's gate evidence.
Confirm the supported platforms, filenames, instructions, and known limitations
for this version. Include only sanitized evidence suitable for public release.
Report missing inputs and unresolved checks to the maintainer. Describe an
approved waiver as a waiver and limit validation claims to verified results.

Use the [GitHub publication runbook](../../../docs/RELEASING.md#publish-through-github)
to identify the uploaded `release-assets-v<version>` output from the successful
`Release artifact` run for the exact tag and commit. Verify the extracted
platform ZIPs against the combined `SHA256SUMS.txt` from the same output:
check that it lists exactly the expected ZIP names once each and recompute each
ZIP's SHA-256. For a retrospective draft, the existing published assets and
combined checksum file for that release can serve as the inputs. Use these
verified values in the notes. A missing asset or checksum mismatch leaves
integrity unverified. Identify the gap in the local draft and omit unsupported
hashes or validation claims. Distinguish exact-commit candidate validation from
verification of the separately built GitHub Actions downloads.

## Create or update a GitHub draft

Make GitHub changes only when the user explicitly requests a GitHub draft. Use an
explicit repository selector and verify the canonical owner and repository, the
existing remote `v<version>` tag, and the reviewed candidate evidence. Resolve
the remote tag to its commit, dereferencing annotated tags. Draft
`target_commitish` and a local tag are insufficient proof of the remote target.
Compare the full SHA with the reviewed go decision, release evidence, and
tag-triggered run. Check the tag before requesting any approval and immediately
before saving. If the target changes, return to candidate review and obtain
approval based on the new SHA and required checks.

Require verified evidence and matching assets before a GitHub write. Check
existing releases for the tag, including drafts. Stop if the tag is published
or the release is ambiguous. Create only a draft and require the tag to exist
on the remote (for example, `gh release create --draft --verify-tag`).

For an update, read the current draft body and attachments. Apply the intended
edits to a copy and, immediately before saving, reread its ID, draft status,
tag, notes, and assets. Reconcile any intervening notes with the latest body,
preserving maintainer edits. Stop on a conflicting edit or a changed identity
or status. Preserve existing attachments and stop if an existing required
asset has unexpected bytes. Add only missing verified assets without replacing
files, and recheck the draft ID, status, and tag before a separate upload.

After saving, verify that exactly one release for the tag is still a draft with
the intended title, reconciled notes, and expected attachments. Resolve the
remote tag again and download the uploaded ZIPs and checksum file to verify their
bytes against the approved inputs. Return the draft URL and report any
verification failure or partial upload. Publication is the maintainer's separate
step.
