# Project agent guidance

- Read `ARCHITECTURE_DECISIONS.md` before using any diagram specification. Its accepted decisions supersede contradictory legacy text.
- Use the `archi` MCP connector for work involving `*.archimate` models.
- Inspect and validate the model before editing it.
- Run `archi_update_element` with `dry_run=true` before every real model change.
- Validate the model again after a write. Do not edit the complete Archi XML as an unstructured text blob.
