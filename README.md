# Xiaobei 0952F_R8 Review Package

This repository is a clean GitHub review area for:

`0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE`

It contains only readonly smoke review artifacts, the validator, and the minimal source anchors needed for independent GPT review.

## Review Entry Points

- `docs/audit/workbench_render_block_registry_readonly_smoke_0952F_R8_report.md`
- `docs/foundation/workbench_render_block_registry_readonly_smoke_0952F_R8_result.json`
- `docs/audit_packages/workbench_render_block_registry_readonly_smoke_0952F_R8_manifest.json`
- `docs/audit_packages/workbench_render_block_registry_readonly_smoke_0952F_R8.zip`
- `scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py`

## Local Validation

```text
python -m py_compile scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py
python scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py
python scripts/validate_workbench_render_block_registry_readonly_smoke_0952F_R8.py --root .
node --check frontend/workbench/workbench_dynamic_cards_v1.js
node --check frontend/workbench/workbench_agent_runtime_client_v1.js
node --check frontend/workbench/workbench_message_renderer_v1.js
node --check frontend/workbench/workbench_markdown_engine_adapter_070H.js
node --check frontend/workbench/workbench_markdown_renderer_v1.js
```

Expected marker:

```text
ALL_0952F_R8_WORKBENCH_RENDER_BLOCK_REGISTRY_READONLY_SMOKE_CHECKS_OK
```

## Safety Note

This review area intentionally excludes `.env`, tokens, secrets, provider config, memory data, Feishu credentials, and real student data.
