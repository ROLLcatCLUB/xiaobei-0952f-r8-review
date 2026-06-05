# 0952F_R7 Workbench Render Block Registry Readonly Apply Report

stage_id=0952F_R7_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_APPLY

final_status=PASS

recommended_next_stage=0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE

## Scope

R7 applies the 0952F_R6 contract as a small frontend-only readonly bridge.

Modified runtime-facing frontend files:

- `frontend/workbench/workbench_dynamic_cards_v1.js`
- `frontend/workbench/workbench_agent_runtime_client_v1.js`

Unmodified by R7:

- `frontend/workbench/index.html`
- `backend/xiaobei_ai/workbench_agent_runtime.py`

## Implementation

`workbench_dynamic_cards_v1.js` now exposes:

- `blockRendererRegistry`
- `renderBlock(block, context)`
- `renderBlocks(render_blocks, target)`
- `cardUpdateToLegacyBlock(update)`
- `cardUpdatesToCardGridBlock(updates)`
- `readonlyRenderBlockSmokeFixture()`
- `runRenderBlockSmokeFixture(target)`

Supported readonly block types:

- `heading`
- `paragraph`
- `markdown`
- `list`
- `table`
- `evidence`
- `review_gate`
- `action_bar`
- `legacy_card`
- `card_grid`
- `debug`

Unknown block types are rendered as debug/warning content and are not executed.

## Compatibility

The old `card_updates` path is preserved:

- `applyAiDryRunResponse(response)` still uses the existing `card_updates` loop.
- `ensureCard(cardId, html, options)` remains the existing card renderer for old cards.
- `can_render_card_updates=true` remains in the runtime client request.

New compatibility helpers are additive:

- Single `card_update` can become `legacy_card`.
- Multiple `card_updates` can become `card_grid`.

## Runtime Client Capability

`workbench_agent_runtime_client_v1.js` now declares additive readonly capability:

- `can_render_card_updates=true`
- `can_render_blocks=true`
- `render_block_contract=0952F_R6_WORKBENCH_RENDER_BLOCK_REGISTRY_CONTRACT`
- `render_block_registry_version=0952F_R7_readonly_apply`

If a response already contains `render_blocks`, the frontend hands it to `renderBlocks()` for readonly DOM rendering. R7 does not modify backend production logic and does not create a new endpoint.

## Safety

Rendering uses DOM construction and `textContent` for Agent-provided fields. Markdown uses the existing safe message renderer path when present, with plain-text fallback.

`action_bar` buttons only append dry-run action events:

- local log: `window.XIAOBEI_RENDER_BLOCK_ACTION_EVENT_LOG_0952F_R7`
- runtime state patch: `append_action_events` only

R7 safety flags:

- provider_called=false
- memory_read=false
- memory_write=false
- feishu_write=false
- formal_scoring=false
- formal_export=false
- endpoint_created=false
- server_deploy=false

## Smoke Fixture

Local readonly smoke fixture:

```js
window.XIAOBEI_DYNAMIC_CARDS_V1.runRenderBlockSmokeFixture()
```

The fixture covers `heading`, `paragraph`, `markdown`, `list`, `table`, `evidence`, `review_gate`, `action_bar`, `legacy_card`, `card_grid`, and unknown-type debug fallback.

## Validation

Required validation commands:

```text
python -m py_compile scripts/validate_workbench_render_block_registry_readonly_apply_0952F_R7.py
python scripts/validate_workbench_render_block_registry_readonly_apply_0952F_R7.py
python scripts/validate_workbench_render_block_registry_readonly_apply_0952F_R7.py --root D:\Documents\SmartEdu\xiaobei-core
```

Expected marker:

```text
ALL_0952F_R7_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_APPLY_CHECKS_OK
```

ZIP validation is separated from repo validation. If the ZIP is absent, the validator reports `ZIP_PRESENT=false` without failing. If the ZIP is present, manifest `zip_entries` must exactly match ZIP contents.

Additional local smoke evidence:

```text
node --check frontend/workbench/workbench_dynamic_cards_v1.js
node --check frontend/workbench/workbench_agent_runtime_client_v1.js
DOM smoke fixture:
rendered=11
blockCount=11
buttons=3
actionLog=1
appendEvents=1
```

Playwright/jsdom/happy-dom were not present in the local Node environment, so R7 did not start a server or introduce a browser automation dependency. The next R8 stage should perform the dedicated readonly browser smoke.
