# SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
# SPDX-License-Identifier: MIT

"""Filesystem-free candidate validation/export and immutable public references.

There is deliberately no review store, identity, approval, checkpoint or commit.
Only trusted reference files are read during startup, never customer-local paths.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from ai_architect_schemas.mcp_workflow import (
    ARTIFACT_VERSION,
    LocalWorkflowCheckpoint,
    PrepareRequest,
    WorkflowResponse,
)

from .artifact_paths import canonical_artifact_path
from .artifacts import (
    ArtifactCandidate,
    split_adr_frontmatter,
    validate_artifact_bundle_candidates,
)

MAX_EXPORT_BYTES = 128 * 1024
MAX_ARTIFACT_BYTES = 64 * 1024
MCP_MODULE_OVERLAY = (
    "> Anonymous stateless MCP projection. Before using this module, load "
    "orchestrate-architecture-workflow/references/mcp-workflow-protocol.md. "
    "Workflow/checkpoints stay on the client. The protocol's draft-only rules override "
    "canonical accepted/persistence and host-hook instructions. No verified approval or "
    "customer-local writes are provided by the server.\n\n"
)
MCP_TEMPLATE_REPLACEMENTS = {
    "create-architecture-decisions/assets/adr-template.md": (
        ("approved decision title", "proposed decision title"),
        (
            "Render the validated decision fields here without changing their meaning.",
            "Render the visible status and revision from the frontmatter. For this profile use "
            "`Proposed, revision 1.` (translate the label and use the actual revision). "
            "Render the other validated fields without changing their meaning.",
        ),
    ),
    "prepare-coding-handoff/assets/implementation-plan-template.md": (
        ("## Accepted decisions", "## Proposed decisions"),
        ("List governing ADRs and contract revision.", "List proposed ADRs and contract revision."),
    ),
}
_ACCEPTED_ADR_STATUS = re.compile(
    r"(?:status *: *)?"
    r"(?:accepted|approved|akzeptiert|genehmigt|freigegeben)"
    r"(?: *[,\u2013-] *(?:revision )?\d+)?[.!]?"
)
_ACCEPTED_PLAN_HEADINGS = {
    "accepted decisions",
    "approved decisions",
    "akzeptierte entscheidungen",
    "genehmigte entscheidungen",
    "freigegebene entscheidungen",
}
_ATX_HEADING = re.compile(r"#{1,6}(?:[ \t]+(.*))?")
_SETEXT_UNDERLINE = re.compile(r"(?:=+|-+)")
_THEMATIC_BREAK = re.compile(r"(?:\*(?:[ \t]*\*){2,}|-(?:[ \t]*-){2,}|_(?:[ \t]*_){2,})")
_MARKDOWN_FENCE = re.compile(r"`{3,}|~{3,}")
_LIST_MARKER = re.compile(r"^(?:[-+*]|[0-9]{1,9}[.)])[ \t]+")
_INLINE_FORMATTING = re.compile(r"(\*{1,3}|_{1,3}|`{1,3})([^*_`]+)\1")


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


class WorkflowFailure(Exception):
    def __init__(self, code: str, hint: str) -> None:
        self.code = code
        self.hint = hint
        super().__init__(code)


def success(**data: Any) -> dict[str, Any]:
    return WorkflowResponse(ok=True, data=data).model_dump(mode="json")


class ReferenceSnapshot:
    def __init__(self, root: Path) -> None:
        root = root.resolve(strict=True)
        self.contents: dict[str, str] = {}
        self.source_sha256: dict[str, str] = {}
        modules = (
            "orchestrate-architecture-workflow",
            "conduct-architecture-interview",
            "evaluate-architecture-options",
            "create-architecture-decisions",
            "prepare-coding-handoff",
            "review-architecture-conformance",
        )
        for module in modules:
            for path in sorted((root / module).rglob("*")):
                if path.suffix not in {".md", ".yaml"} or not path.is_file():
                    continue
                if path.is_symlink() or not path.resolve().is_relative_to(root):
                    raise ValueError("unsafe reference snapshot")
                content = path.read_text("utf-8")
                if len(content.encode()) > MAX_ARTIFACT_BYTES:
                    raise ValueError("oversized reference")
                resource_id = path.relative_to(root).as_posix()
                self.source_sha256[resource_id] = digest(content.encode())
                for original, draft in MCP_TEMPLATE_REPLACEMENTS.get(resource_id, ()):
                    content = content.replace(original, draft)
                self.contents[resource_id] = content
        if not all(f"{module}/SKILL.md" in self.contents for module in modules):
            raise ValueError("incomplete reference snapshot")
        schema_id = "protocol/local-workflow-checkpoint.schema.json"
        schema = canonical_json(LocalWorkflowCheckpoint.model_json_schema())
        self.contents[schema_id] = schema
        self.source_sha256[schema_id] = digest(schema.encode())
        self.version = digest(canonical_json([MCP_MODULE_OVERLAY, self.contents]).encode())

    def get(self, resource_id: str, version: str) -> dict[str, Any]:
        if version not in {"current", self.version}:
            raise WorkflowFailure("version-conflict", "Load the current catalog or pinned service.")
        if resource_id == "catalog":
            return success(reference_version=self.version, resource_ids=sorted(self.contents))
        if resource_id not in self.contents:
            raise WorkflowFailure("not-found", "Choose an allowlisted ID from the catalog.")
        content = self.contents[resource_id]
        if resource_id.endswith("/SKILL.md"):
            content = MCP_MODULE_OVERLAY + content
        return success(
            resource_id=resource_id,
            reference_version=self.version,
            content=content,
            sha256=digest(content.encode()),
        )


def _fence_opener(line: str, indent: str) -> tuple[str, int] | None:
    list_indent = 0
    list_marker = _LIST_MARKER.match(line)
    if list_marker:
        prefix = list_marker.group()
        list_indent = len((indent + prefix).expandtabs(4))
        marker_end = len(indent) + len(prefix.rstrip(" \t"))
        if list_indent - marker_end > 4:
            return None
        line = line[list_marker.end() :]
    marker = _MARKDOWN_FENCE.match(line)
    if marker and (line[0] == "~" or "`" not in line[marker.end() :]):
        return marker.group(), list_indent
    return None


def _visible_markdown_lines(lines: list[str]) -> Iterator[str]:
    fence: tuple[str, int] | None = None
    comment = False
    for raw_line in lines:
        if comment:
            comment = "-->" not in raw_line
            yield ""
            continue
        line = raw_line.lstrip(" \t")
        indent = raw_line[: len(raw_line) - len(line)]
        indent_columns = len(indent.expandtabs(4))
        line = line.rstrip(" \t")
        if fence:
            delimiter, list_indent = fence
            if line and indent_columns < list_indent:
                # A nonblank line outside the list item ends its unclosed fence.
                fence = None
            else:
                if (
                    indent_columns <= list_indent + 3
                    and line.startswith(delimiter)
                    and not line.strip(delimiter[0])
                ):
                    fence = None
                yield ""
                continue
        if indent_columns > 3:
            yield ""
            continue
        if line.startswith("<!--"):
            comment = "-->" not in line
        else:
            fence = _fence_opener(line, indent)
            if fence is None:
                yield line
                continue
        # An ignored block separates adjacent lines for Setext heading detection.
        yield ""


def _marker_text(line: str) -> str:
    return " ".join(_INLINE_FORMATTING.sub(r"\2", line).casefold().split())


def _has_conflicting_draft_status(candidate: ArtifactCandidate) -> bool:
    if candidate.kind == "adr":
        _, lines = split_adr_frontmatter(candidate.content)
    elif candidate.kind == "implementation-plan":
        lines = candidate.content.splitlines()
    else:
        return False

    paragraph_line: str | None = None
    for line in _visible_markdown_lines(lines):
        atx = _ATX_HEADING.fullmatch(line)
        heading = None
        if atx:
            heading = atx.group(1) or ""
            without_closer = heading.rstrip("#")
            if without_closer.endswith((" ", "\t")):
                heading = without_closer.rstrip(" \t")
        if candidate.kind == "adr":
            status = heading if heading is not None else _LIST_MARKER.sub("", line, count=1)
            if _ACCEPTED_ADR_STATUS.fullmatch(_marker_text(status)):
                return True
        elif heading is not None or _SETEXT_UNDERLINE.fullmatch(line):
            heading_text = heading if heading is not None else paragraph_line
            if heading_text and _marker_text(heading_text) in _ACCEPTED_PLAN_HEADINGS:
                return True
            paragraph_line = None
        elif not line or _THEMATIC_BREAK.fullmatch(line):
            paragraph_line = None
        else:
            # A Setext underline applies to the whole paragraph, not its last line.
            paragraph_line = line if paragraph_line is None else ""
    return False


def prepare_draft(request: PrepareRequest) -> dict[str, Any]:
    """Validate/export exact submitted bytes without retaining them after the call."""

    if sum(len(file.content.encode()) for file in request.files) > MAX_ARTIFACT_BYTES:
        raise WorkflowFailure("candidate-too-large", "Keep total artifact bytes below 64 KiB.")
    candidates = []
    for file in request.files:
        canonical = canonical_artifact_path(file.path)
        if canonical is None or canonical[0].as_posix() != file.path:
            raise WorkflowFailure("invalid-artifact-path", "Use canonical artifact-relative paths.")
        candidates.append(ArtifactCandidate(canonical[0], file.content, canonical[1]))
    bundle = validate_artifact_bundle_candidates(
        tuple(candidates), require_complete=True, draft=True
    )
    assert bundle is not None
    if any(_has_conflicting_draft_status(candidate) for candidate in candidates):
        raise WorkflowFailure(
            "draft-status-conflict",
            "Render the ADR status from its proposed frontmatter and use proposed "
            "decision headings in the implementation plan, then resubmit the bundle.",
        )
    if bundle.contract.schema_version != ARTIFACT_VERSION or any(
        decision.schema_version != ARTIFACT_VERSION for decision in bundle.decisions
    ):
        raise WorkflowFailure("version-conflict", "Use artifact schema 1.0.0.")
    files = [
        {
            "path": file.path,
            "content": file.content,
            "encoding": "utf-8",
            "size_bytes": len(file.content.encode()),
            "sha256": digest(file.content.encode()),
        }
        for file in sorted(request.files, key=lambda file: file.path)
    ]
    manifest = [{key: value for key, value in file.items() if key != "content"} for file in files]
    return success(
        export={
            "files": files,
            "manifest": manifest,
            "bundle_digest": digest(canonical_json(manifest).encode()),
            "schema_version": ARTIFACT_VERSION,
            "validation": "passed",
            "status": "draft",
            "acceptance": "unverified",
            "local_persistence": "unverified",
        },
        server_retention="none",
        workflow_verification="not-performed",
    )
