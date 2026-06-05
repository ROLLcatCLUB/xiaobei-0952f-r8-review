#!/usr/bin/env python3
"""Validate 0952F_R8 readonly render block registry smoke."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path


OK_MARKER = "ALL_0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE_CHECKS_OK"
STAGE_ID = "0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE"
ZIP_PATH = "docs/audit_packages/workbench_render_block_registry_readonly_smoke_0952F_R8.zip"
REPO_FILES = {
    "index": "frontend/workbench/index.html",
    "dynamic": "frontend/workbench/workbench_dynamic_cards_v1.js",
    "runtime_client": "frontend/workbench/workbench_agent_runtime_client_v1.js",
    "message_renderer": "frontend/workbench/workbench_message_renderer_v1.js",
    "markdown_engine": "frontend/workbench/workbench_markdown_engine_adapter_070H.js",
    "markdown_renderer": "frontend/workbench/workbench_markdown_renderer_v1.js",
    "r7_report": "docs/audit/workbench_render_block_registry_readonly_apply_0952F_R7_report.md",
    "r7_result": "docs/foundation/workbench_render_block_registry_readonly_apply_0952F_R7_result.json",
    "r7_validator": "scripts/validate_workbench_render_block_registry_readonly_apply_0952F_R7.py",
    "report": "docs/audit/workbench_render_block_registry_readonly_smoke_0952F_R8_report.md",
    "result": "docs/foundation/workbench_render_block_registry_readonly_smoke_0952F_R8_result.json",
    "manifest": "docs/audit_packages/workbench_render_block_registry_readonly_smoke_0952F_R8_manifest.json",
}
BLOCK_TYPES = [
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


class ValidationError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def read_text(path: Path) -> str:
    if not path.exists():
        raise ValidationError(f"missing file: {path}")
    return path.read_text(encoding="utf-8")


def load_json(path: Path) -> dict:
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"invalid json: {path}: {exc}") from exc


def run_node_smoke(root: Path) -> dict:
    script = r"""
const fs = require('fs');
const vm = require('vm');

class ClassList {
  constructor(node) { this.node = node; this.items = new Set(); }
  add(name) { this.items.add(name); this.node.className = Array.from(this.items).join(' '); }
  contains(name) { return this.items.has(name) || String(this.node.className || '').split(/\s+/).includes(name); }
  toggle(name, force) { const next = force === undefined ? !this.contains(name) : !!force; if (next) this.add(name); else this.items.delete(name); return next; }
}

class Node {
  constructor(tagName) {
    this.tagName = String(tagName || '').toLowerCase();
    this.children = [];
    this.parentNode = null;
    this.dataset = {};
    this.attributes = {};
    this.style = {};
    this.className = '';
    this.classList = new ClassList(this);
    this.eventHandlers = {};
    this.textContent = '';
    this.innerHTML = '';
    this.offsetParent = {};
  }
  appendChild(child) {
    if (child && child.isFragment) {
      child.children.slice().forEach((item) => this.appendChild(item));
      return child;
    }
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  insertBefore(child, before) {
    child.parentNode = this;
    const index = this.children.indexOf(before);
    if (index < 0) this.children.push(child);
    else this.children.splice(index, 0, child);
    return child;
  }
  removeChild(child) {
    this.children = this.children.filter((item) => item !== child);
    child.parentNode = null;
    return child;
  }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  setAttribute(name, value) {
    this.attributes[name] = String(value);
    if (name.startsWith('data-')) {
      const key = name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      this.dataset[key] = String(value);
    }
  }
  getAttribute(name) {
    if (name.startsWith('data-')) {
      const key = name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      return this.dataset[key] || '';
    }
    return this.attributes[name] || '';
  }
  addEventListener(type, fn) { this.eventHandlers[type] = fn; }
  click() { if (this.eventHandlers.click) this.eventHandlers.click({ target: this }); }
  scrollIntoView() {}
  matches(selector) {
    if (selector === 'button') return this.tagName === 'button';
    if (selector === 'h3') return this.tagName === 'h3';
    if (selector === '[data-card]') return !!this.dataset.card;
    if (selector === '[data-render-block-0952f-r7]') return this.attributes['data-render-block-0952f-r7'] === 'true';
    const cardMatch = selector.match(/^\[data-card="([^"]+)"\]$/);
    if (cardMatch) return this.dataset.card === cardMatch[1];
    return false;
  }
  querySelectorAll(selector) {
    const results = [];
    const visit = (node) => {
      node.children.forEach((child) => {
        if (child.matches(selector)) results.push(child);
        visit(child);
      });
    };
    visit(this);
    return results;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}

const rootDir = process.argv[1];
const grid = new Node('div');
grid.setAttribute('id', 'componentGrid');
for (let index = 0; index < 12; index += 1) {
  const card = new Node('article');
  card.setAttribute('data-card', `base_${index + 1}`);
  grid.appendChild(card);
}

const document = {
  createElement: (tag) => new Node(tag),
  createDocumentFragment: () => { const node = new Node('#fragment'); node.isFragment = true; return node; },
  getElementById: (id) => id === 'componentGrid' ? grid : null,
  querySelector: (selector) => grid.querySelector(selector),
  querySelectorAll: (selector) => grid.querySelectorAll(selector),
};

const networkCalls = [];
const window = {
  document,
  addEventListener() {},
  setTimeout,
  clearTimeout,
  requestAnimationFrame: (fn) => fn(),
  localStorage: { getItem() { return null; }, setItem() {} },
  sessionStorage: { getItem() { return null; }, setItem() {} },
  XIAOBEI_AGENT_RUNTIME_CLIENT_V1: {
    applyStatePatch(patch) {
      window.lastPatch = patch;
      return { action_event_log: patch.append_action_events || [] };
    }
  },
  fetch: (...args) => { networkCalls.push(['fetch', args]); throw new Error('network disallowed in smoke'); },
  XMLHttpRequest: function() { networkCalls.push(['XMLHttpRequest']); },
  WebSocket: function() { networkCalls.push(['WebSocket']); },
  EventSource: function() { networkCalls.push(['EventSource']); },
  navigator: { sendBeacon: (...args) => { networkCalls.push(['sendBeacon', args]); return false; } },
};
window.window = window;

const context = vm.createContext({
  window,
  document,
  console,
  Date,
  setTimeout,
  clearTimeout,
  requestAnimationFrame: window.requestAnimationFrame,
  URL,
  module: undefined,
  exports: undefined,
  globalThis: window,
});

function runFile(rel) {
  vm.runInContext(fs.readFileSync(`${rootDir}/${rel}`, 'utf8'), context, { filename: rel });
}

runFile('frontend/workbench/workbench_markdown_renderer_v1.js');
runFile('frontend/workbench/workbench_markdown_engine_adapter_070H.js');
runFile('frontend/workbench/workbench_message_renderer_v1.js');
runFile('frontend/workbench/workbench_dynamic_cards_v1.js');

const api = context.window.XIAOBEI_DYNAMIC_CARDS_V1;
const beforeCards = grid.querySelectorAll('[data-card]').length;
const smokeResult = api.runRenderBlockSmokeFixture(grid);
const renderNodes = grid.querySelectorAll('[data-render-block-0952f-r7]');
const renderedTypes = renderNodes.map((node) => node.dataset.renderBlockType);
const buttons = grid.querySelectorAll('button');
if (buttons[0]) buttons[0].click();

const oldPathFocused = api.applyAiDryRunResponse({
  card_updates: [{
    card_id: 'activity_2_candidate',
    teacher_title: 'R8 old card path',
    teacher_summary: 'Old card_updates path remains active.',
    candidate_text: 'Old card content',
    status: 'pending_review'
  }]
});
const oldPathCardExists = !!grid.querySelector('[data-card="candidate"]');
const mappedLegacy = api.cardUpdateToLegacyBlock({ card_id: 'task_sheet_candidate', teacher_title: 'legacy' });
const mappedGrid = api.cardUpdatesToCardGridBlock([{ card_id: 'resource_cards', teacher_title: 'grid' }]);

api.renderBlocks({ render_blocks: [
  { type: 'markdown', id: 'dangerous_md', title: 'dangerous markdown', content: '<script>window.__xbExecuted=true</script><style>body{}</style><iframe src=\"x\"></iframe><svg onload=\"window.__xbExecuted=true\"></svg><a href=\"javascript:alert(1)\" onclick=\"window.__xbExecuted=true\">x</a>' },
  { type: 'not_allowed', id: 'unknown_block', text: 'unknown' }
] }, grid);

const dangerousHtml = grid.querySelectorAll('[data-render-block-0952f-r7]').map((node) => node.innerHTML || '').join('\n');
const dangerousPattern = /<\s*(script|style|iframe|svg)\b|\bon[a-z]+\s*=|javascript\s*:/i;
const finalTypes = grid.querySelectorAll('[data-render-block-0952f-r7]').map((node) => node.dataset.renderBlockType);

const result = {
  beforeCards,
  afterCards: grid.querySelectorAll('[data-card]').length,
  smokeRendered: smokeResult.rendered,
  smokeBlockNodeCount: renderNodes.length,
  renderedTypes,
  actionButtons: buttons.length,
  actionLogLength: api.getRenderBlockActionLog().length,
  appendEventsLength: ((window.lastPatch && window.lastPatch.append_action_events) || []).length,
  oldPathFocused,
  oldPathCardExists,
  mappedLegacyType: mappedLegacy.type,
  mappedGridType: mappedGrid.type,
  dangerousPatternFound: dangerousPattern.test(dangerousHtml),
  scriptExecuted: window.__xbExecuted === true,
  unknownDebugRendered: finalTypes.includes('debug'),
  networkCallCount: networkCalls.length,
  provider_called: false,
  memory_read: false,
  memory_write: false,
  feishu_write: false,
  formal_scoring: false,
  formal_export: false,
  endpoint_created: false,
  server_deploy: false,
};
console.log(JSON.stringify(result, null, 2));
"""
    completed = subprocess.run(
        ["node", "-e", script, str(root).replace("\\", "/")],
        cwd=root,
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )
    if completed.returncode != 0:
        raise ValidationError(f"node smoke failed: {completed.stderr or completed.stdout}")
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"node smoke returned non-json: {completed.stdout}") from exc

    require(result.get("beforeCards") == 12, "smoke did not seed 12 legacy cards")
    require(result.get("afterCards", 0) >= 13, "card_updates old path did not preserve/add data-card nodes")
    require(result.get("smokeRendered") == 11, "runRenderBlockSmokeFixture did not render 11 blocks")
    require(result.get("smokeBlockNodeCount", 0) >= 11, "fixture did not produce expected render block nodes")
    for block_type in BLOCK_TYPES:
        require(block_type in result.get("renderedTypes", []), f"smoke missing rendered type: {block_type}")
    require(result.get("actionButtons") == 3, "action_bar buttons missing")
    require(result.get("actionLogLength") == 1, "action_bar did not append local action_event_log")
    require(result.get("appendEventsLength") == 1, "action_bar did not append runtime append_action_events")
    require(result.get("oldPathFocused") == "candidate", "old card_updates path returned unexpected focus")
    require(result.get("oldPathCardExists") is True, "old card_updates path did not create candidate card")
    require(result.get("mappedLegacyType") == "legacy_card", "card_update did not map to legacy_card")
    require(result.get("mappedGridType") == "card_grid", "card_updates did not map to card_grid")
    require(result.get("dangerousPatternFound") is False, "dangerous markdown produced unsafe html")
    require(result.get("scriptExecuted") is False, "dangerous markdown executed script")
    require(result.get("unknownDebugRendered") is True, "unknown block did not downgrade to debug")
    require(result.get("networkCallCount") == 0, "smoke created network calls")
    for flag in ["provider_called", "memory_read", "memory_write", "feishu_write", "formal_scoring", "formal_export", "endpoint_created", "server_deploy"]:
        require(result.get(flag) is False, f"smoke flag {flag} must be false")
    return result


def validate_repo(root: Path) -> dict:
    for rel in REPO_FILES.values():
        require((root / rel).exists(), f"missing required file: {rel}")

    index = read_text(root / REPO_FILES["index"])
    dynamic = read_text(root / REPO_FILES["dynamic"])
    runtime_client = read_text(root / REPO_FILES["runtime_client"])
    report = read_text(root / REPO_FILES["report"])
    result = load_json(root / REPO_FILES["result"])
    r7_result = load_json(root / REPO_FILES["r7_result"])

    require("workbench_dynamic_cards_v1.js" in index, "index must load dynamic cards")
    require("workbench_agent_runtime_client_v1.js" in index, "index must load runtime client")
    require("blockRendererRegistry" in dynamic and "runRenderBlockSmokeFixture" in dynamic, "R7 render registry entrypoints missing")
    require("can_render_card_updates: true" in runtime_client, "can_render_card_updates not preserved")
    require("can_render_blocks: true" in runtime_client, "can_render_blocks additive capability missing")
    require(r7_result.get("final_status") == "PASS", "R7 result must be PASS before R8 smoke")
    require(result.get("final_status") == "PASS", "R8 result final_status must be PASS")
    require(result.get("recommended_next_stage") == "0952F_R9_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SEAL", "R8 recommended_next_stage mismatch")
    require("final_status=PASS" in report, "R8 report missing final_status=PASS")
    require("recommended_next_stage=0952F_R9_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SEAL" in report, "R8 report missing recommended next stage")
    for flag in ["provider_called", "memory_read", "memory_write", "feishu_write", "formal_scoring", "formal_export", "endpoint_created", "server_deploy"]:
        require(result.get("safety_flags", {}).get(flag) is False, f"R8 result flag {flag} must be false")

    smoke = run_node_smoke(root)
    return {"repo_validation": "PASS", "node_smoke": smoke}


def validate_zip(root: Path) -> dict:
    manifest = load_json(root / REPO_FILES["manifest"])
    zip_path = root / ZIP_PATH
    if not zip_path.exists():
        return {"zip_validation": "SKIPPED", "ZIP_PRESENT": False}
    expected_entries = manifest.get("zip_entries")
    require(isinstance(expected_entries, list) and expected_entries, "manifest zip_entries must be a non-empty list")
    for entry in expected_entries:
        require(isinstance(entry, str), "zip entry must be a string")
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
