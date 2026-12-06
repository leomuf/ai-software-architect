# SPDX-FileCopyrightText: 2026 Leonardo Muffato (AUTOSOFT Engineering - www.autosoft-engineering.de)
# SPDX-License-Identifier: MIT

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest
from ai_architect_tools.domain.workflow import MCP_MODULE_OVERLAY, ReferenceSnapshot

from adapters.mcp.build_instructions import ROOT, build, packaged_path
from adapters.mcp.prototype_evaluation import schema_risks


def test_one_composite_six_modules_and_resolvable_local_links(tmp_path: Path) -> None:
    manifest = build(tmp_path)
    assert len(list(tmp_path.rglob("SKILL.md"))) == 1
    assert len(list((tmp_path / "references").glob("workflow-*.md"))) == 6
    assert len(list(tmp_path.rglob("gof-*.md"))) == 23
    assert manifest["workflow_version"] == manifest["tool_contract_version"] == "0.1.0"
    assert "draft" in (tmp_path / "SKILL.md").read_text("utf-8")
    for path in tmp_path.rglob("*.md"):
        for target in re.findall(r"\]\(([^\s)]+)\)", path.read_text("utf-8")):
            if "://" not in target and not target.startswith("#"):
                assert (path.parent / target.split("#")[0]).is_file(), (path, target)
    assert not list(tmp_path.rglob("hooks.json"))
    assert not list(tmp_path.rglob(".mcp.json"))  # Endpoint is explicitly configured by operator.


@pytest.mark.parametrize(
    ("resource_id", "released_wording", "draft_wording"),
    [
        (
            "create-architecture-decisions/assets/adr-template.md",
            "approved decision title",
            "Render the visible status and revision from the frontmatter.",
        ),
        (
            "prepare-coding-handoff/assets/implementation-plan-template.md",
            "## Accepted decisions",
            "## Proposed decisions",
        ),
    ],
    ids=["adr", "implementation-plan"],
)
def test_mcp_templates_render_proposed_status_in_package_and_service(
    tmp_path: Path, resource_id: str, released_wording: str, draft_wording: str
) -> None:
    shared = ROOT / "shared/skills"
    build(tmp_path)
    provenance = json.loads((tmp_path / "provenance.json").read_text("utf-8"))
    snapshot = ReferenceSnapshot(shared)

    source = (shared / resource_id).read_text("utf-8")
    relative = packaged_path(resource_id)
    packaged_bytes = (tmp_path / relative).read_bytes()
    service_data = snapshot.get(resource_id, snapshot.version)["data"]
    assert released_wording in source
    assert draft_wording in service_data["content"]
    assert released_wording not in service_data["content"]
    assert packaged_bytes == service_data["content"].encode()

    source_sha = hashlib.sha256(source.encode()).hexdigest()
    output_sha = hashlib.sha256(packaged_bytes).hexdigest()
    assert source_sha != output_sha
    assert provenance["files"][relative] == {
        "source_id": resource_id,
        "source_sha256": source_sha,
        "sha256": output_sha,
    }
    assert service_data["sha256"] == output_sha
    snapshot_bytes = json.dumps(
        [MCP_MODULE_OVERLAY, snapshot.contents],
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode()
    expected_version = hashlib.sha256(snapshot_bytes).hexdigest()
    assert service_data["reference_version"] == provenance["reference_version"] == expected_version


def test_schema_probe_reports_unsupported_shapes_without_removing_constraints() -> None:
    schema = {"nested": {"anyOf": [{"type": "string"}, {"type": "null"}]}}
    assert schema_risks(schema) == ["$.nested.anyOf"]
    assert schema["nested"]["anyOf"][1]["type"] == "null"
