# 0952F_R8 Workbench Render Block Registry Readonly Smoke Report

stage_id=0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE

final_status=PASS

recommended_next_stage=0952F_R9_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SEAL

## Scope

R8 is a readonly smoke stage for the R7 frontend apply. It does not modify frontend business files, backend runtime, endpoints, provider wiring, memory, Feishu, scoring, export, deploy, or real student data.

Business files intentionally left unchanged:

- `frontend/workbench/index.html`
- `frontend/workbench/workbench_dynamic_cards_v1.js`
- `frontend/workbench/workbench_agent_runtime_client_v1.js`
- `backend/xiaobei_ai/workbench_agent_runtime.py`

R8 only adds audit artifacts, a result JSON, a validator, manifest, and ZIP.

## Smoke Coverage

The validator runs a near-real DOM smoke using Node's `vm` module and a minimal DOM harness. It loads:

- `frontend/workbench/workbench_markdown_renderer_v1.js`
- `frontend/workbench/workbench_markdown_engine_adapter_070H.js`
- `frontend/workbench/workbench_message_renderer_v1.js`
- `frontend/workbench/workbench_dynamic_cards_v1.js`

Smoke assertions:

- `runRenderBlockSmokeFixture()` renders the R7 fixture.
- All required block types are present: `heading`, `paragraph`, `markdown`, `list`, `table`, `evidence`, `review_gate`, `action_bar`, `legacy_card`, `card_grid`, `debug`.
- A seeded set of 12 legacy `[data-card]` nodes remains present.
- The original `card_updates` path can still create/update a legacy card.
- `cardUpdateToLegacyBlock(update)` returns `legacy_card`.
- `cardUpdatesToCardGridBlock(updates)` returns `card_grid`.
- `action_bar` click appends exactly one local action event and one `append_action_events` runtime patch.
- Unknown `block.type` downgrades to debug.
- Dangerous markdown containing raw HTML, `script`, `style`, `iframe`, `svg`, event handlers, and `javascript:` does not produce dangerous HTML and does not execute script.
- No network calls are made by the smoke path.

Observed smoke output:

```text
beforeCards=12
afterCards=13
smokeRendered=11
smokeBlockNodeCount=13
renderedTypes=heading, paragraph, markdown, list, table, evidence, review_gate, action_bar, legacy_card, card_grid, legacy_card, legacy_card, debug
actionButtons=3
actionLogLength=1
appendEventsLength=1
oldPathFocused=candidate
oldPathCardExists=true
mappedLegacyType=legacy_card
mappedGridType=card_grid
dangerousPatternFound=false
scriptExecuted=false
unknownDebugRendered=true
networkCallCount=0
```

## Safety Result

R8 smoke keeps these flags false:

- provider_called=false
- memory_read=false
- memory_write=false
- feishu_write=false
- formal_scoring=false
- formal_export=false
- endpoint_created=false
- server_deploy=false

## Expected Validator Commands

```text
python -m py_compile scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py
python scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py
python scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py --root D:\Documents\SmartEdu\xiaobei-core
```

Expected marker:

```text
ALL_0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE_CHECKS_OK
```

## Packaging

The R8 ZIP is optional during early validation. If present, the validator requires manifest `zip_entries` to exactly match ZIP contents and checks that ZIP paths are relative, use forward slashes, and contain no parent paths.
