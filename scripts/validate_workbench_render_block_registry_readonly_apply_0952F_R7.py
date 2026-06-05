#!/usr/bin/env python3
"""Validate 0952F_R7 readonly render block registry apply."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path


OK_MARKER = "ALL_0952F_R7_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_APPLY_CHECKS_OK"
STAGE_ID = "0952F_R7_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_APPLY"
REQUIRED_BLOCK_TYPES = [
    "heading",
    "paragraph",
    "markdown",
    "list",
    "table",
    "evidence",
    "review_gate",
    "action_bar",
    "legacy_card",
    "card_grid",
    "debug",
]
REPO_FILES = {
    "dynamic": "frontend/workbench/workbench_dynamic_cards_v1.js",
    "runtime_client": "frontend/workbench/workbench_agent_runtime_client_v1.js",
    "backend_runtime": "backend/xiaobei_ai/workbench_agent_runtime.py",
    "r6_md": "docs/foundation/workbench_render_block_registry_contract_0952F_R6.md",
    "r6_json": "docs/foundation/workbench_render_block_registry_contract_0952F_R6.json",
    "report": "docs/audit/workbench_render_block_registry_readonly_apply_0952F_R7_report.md",
    "result": "docs/foundation/workbench_render_block_registry_readonly_apply_0952F_R7_result.json",
    "manifest": "docs/audit_packages/workbench_render_block_registry_readonly_apply_0952F_R7_manifest.json",
}
ZIP_PATH = "docs/audit_packages/workbench_render_block_registry_readonly_apply_0952F_R7.zip"


class ValidationError(Exception):
    pass


def read_text(path: Path) -> str:
    if not path.exists():
        raise ValidationError(f"missing file: {path}")
    return path.read_text(encoding="utf-8")


def load_json(path: Path) -> dict:
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"invalid json: {path}: {exc}") from exc


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def validate_repo(root: Path) -> dict:
    for rel in REPO_FILES.values():
        require((root / rel).exists(), f"repo validation missing required file: {rel}")

    dynamic = read_text(root / REPO_FILES["dynamic"])
    runtime_client = read_text(root / REPO_FILES["runtime_client"])
    backend_runtime = read_text(root / REPO_FILES["backend_runtime"])
    report = read_text(root / REPO_FILES["report"])
    result = load_json(root / REPO_FILES["result"])

    for token in ["blockRendererRegistry", "function renderBlock", "function renderBlocks", "readonlyRenderBlockSmokeFixture"]:
        require(token in dynamic, f"dynamic cards missing token: {token}")
    for block_type in REQUIRED_BLOCK_TYPES:
        require(f'"{block_type}"' in dynamic or f"'{block_type}'" in dynamic, f"missing block type: {block_type}")

    require("cardUpdateToLegacyBlock" in dynamic, "missing card_updates -> legacy_card mapper")
    require("cardUpdatesToCardGridBlock" in dynamic, "missing card_updates -> card_grid mapper")
    require("append_action_events" in dynamic, "action_bar must only append dry-run action events")
    require("XIAOBEI_RENDER_BLOCK_ACTION_EVENT_LOG_0952F_R7" in dynamic, "missing local action_event_log")
    require("provider_called: false" in dynamic, "provider_called=false evidence missing")
    require("memory_read: false" in dynamic and "memory_write: false" in dynamic, "memory false evidence missing")
    require("feishu_write: false" in dynamic, "feishu_write=false evidence missing")
    require("formal_scoring: false" in dynamic and "formal_export: false" in dynamic, "formal gates false evidence missing")
    require("endpoint_created: false" in dynamic and "server_deploy: false" in dynamic, "endpoint/deploy false evidence missing")

    require("can_render_card_updates: true" in runtime_client, "can_render_card_updates must remain true")
    require("can_render_blocks: true" in runtime_client, "can_render_blocks additive capability missing")
    require("render_block_contract" in runtime_client, "runtime client missing render_block_contract evidence")
    require("dynamic.renderBlocks(response.render_blocks" in runtime_client, "runtime client missing readonly render_blocks receiver")

    dynamic_network_terms = ["fetch(", "XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon"]
    for term in dynamic_network_terms:
        require(term not in dynamic, f"new dynamic render layer must not introduce network term: {term}")

    forbidden_direct_render = [
        r"\.innerHTML\s*=\s*block",
        r"\.innerHTML\s*=\s*source",
        r"\.innerHTML\s*=\s*.*\.content",
        r"\.innerHTML\s*=\s*.*raw",
    ]
    for pattern in forbidden_direct_render:
        require(not re.search(pattern, dynamic), f"unsafe direct innerHTML pattern found: {pattern}")
    for forbidden in ["raw_html", "custom_css", "custom_js", "onclick", "onload", "javascript:"]:
        require(forbidden not in dynamic, f"forbidden render token present in dynamic layer: {forbidden}")

    require("render_blocks" not in backend_runtime, "backend runtime must not produce render_blocks in R7")
    require("final_status=PASS" in report, "report missing final_status=PASS")
    require("recommended_next_stage=0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE" in report, "report missing recommended next stage")
    require(result.get("final_status") == "PASS", "result json final_status must be PASS")
    require(result.get("recommended_next_stage") == "0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE", "result json recommended_next_stage mismatch")
    for flag in ["provider_called", "memory_read", "memory_write", "feishu_write", "formal_scoring", "formal_export", "endpoint_created", "server_deploy"]:
        require(result.get("safety_flags", {}).get(flag) is False, f"result json {flag} must be false")

    return {"repo_validation": "PASS"}


def validate_zip(root: Path) -> dict:
    manifest_path = root / REPO_FILES["manifest"]
    manifest = load_json(manifest_path)
    zip_path = root / ZIP_PATH
    if not zip_path.exists():
        return {"zip_validation": "SKIPPED", "ZIP_PRESENT": False}

    expected_entries = manifest.get("zip_entries")
    require(isinstance(expected_entries, list) and expected_entries, "manifest zip_entries must be a non-empty list")
    for entry in expected_entries:
        require(isinstance(entry, str), "manifest zip entry must be a string")
        require("\\" not in entry, f"zip entry contains backslash: {entry}")
        require(not Path(entry).is_absolute(), f"zip entry must be relative: {entry}")
        require(".." not in Path(entry).parts, f"zip entry contains parent path: {entry}")

    with zipfile.ZipFile(zip_path, "r") as zf:
        actual_entries = sorted(info.filename for info in zf.infolist() if not info.is_dir())
    require(actual_entries == sorted(expected_entries), "manifest zip_entries and ZIP contents differ")
    return {"zip_validation": "PASS", "ZIP_PRESENT": True, "zip_entries": actual_entries}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
      repo_result = validate_repo(root)
      zip_result = validate_zip(root)
    except ValidationError as exc:
        print(f"{STAGE_ID}_CHECK_FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({**repo_result, **zip_result}, ensure_ascii=False, indent=2))
    print(OK_MARKER)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
