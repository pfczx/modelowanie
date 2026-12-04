# Diagram index

All diagrams follow `ARCHITECTURE_DECISIONS.md`: GitHub integration uses the API and two GitHub Actions workflows; execution tracking uses polling; there is no direct Dispatcher-to-machine command channel.

| Area | Completed diagrams | Location |
|---|---:|---|
| ArchiMate | 1 model with Solution Ecosystem view | `archi/` |
| Data Flow Diagrams | 8 | `dfd/` |
| Activity | 8 | `Activity/` |
| Class | 11 | `Class/` |
| Sequence | 12 | `Sequence/` |
| State Machine | 5 | `State machine/` |
| Use Case | 1 | `UseCaseAndTextual/` |
| Functional | 1 | `Functional/` |
| Interface | 1 | `Interface/` |
| Performance | 1 | `Performance/` |

The 40 diagrams assigned alongside DFD are complete. Each is available as editable `.drawio`, scalable `.svg` and preview `.png`.

BPMN and iStar remain separate workstreams owned by Marcel and are not represented as completed here.

## Regeneration

Run:

```powershell
python tools/generate_remaining_diagrams.py
```

This regenerates the `.drawio` and `.svg` sources for Activity, Class, Sequence, State Machine, Use Case, Functional, Interface and Performance diagrams. PNG files are exported from the SVG sources.
