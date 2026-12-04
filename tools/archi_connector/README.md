# Archi connector

Local, dependency-free MCP connector for the native Archi model in this repository.

## Exposed tools

- `archi_model_summary` — model metadata and counts by layer/type.
- `archi_list_elements` — concepts filtered by type or folder.
- `archi_list_views` — diagram/view catalogue.
- `archi_find` — full-text search across IDs, names, types and documentation.
- `archi_validate_model` — XML, duplicate-ID and dangling-reference checks.
- `archi_update_element` — guarded name/documentation update; dry-run by default, backup and validation on write.
- `archi_open_model` — opens the configured file in the local Archi installation.

The configured model is `archi/experiment-scheduling-architecture-complete.archimate`. Set `ARCHI_EXE` if Archi is installed elsewhere.

## Diagnostics

```powershell
python tools/archi_connector/server.py --cli summary
python tools/archi_connector/server.py --cli validate
python tools/archi_connector/server.py --find "Dispatcher"
python -m unittest discover -s tools/archi_connector -p "test_*.py"
```

Real updates create a recoverable copy under `%TEMP%/archi-connector-backups/<model-name>/`. The connector changes only the selected XML fragment, validates the whole model and automatically restores the backup when writing or validation fails.
