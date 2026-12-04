# Data Flow Diagrams

This directory contains Gane–Sarson Data Flow Diagrams for the target Experiment Scheduling Platform architecture.

## Completed diagrams

- `DFD-00-context.drawio` — editable system context source for diagrams.net.
- `DFD-00-context.svg` / `.png` — exported system context preview.
- `DFD-01-level-0.drawio` — editable Level 0 source for diagrams.net.
- `DFD-01-level-0.svg` / `.png` — exported Level 0 preview.
- `DFD-02-experiment-submission.drawio` — editable Level 1 submission decomposition.
- `DFD-02-experiment-submission.svg` / `.png` — submission decomposition preview.
- `DFD-03-queue-lifecycle.drawio` — editable Level 1 queue and lifecycle decomposition.
- `DFD-03-queue-lifecycle.svg` / `.png` — queue and lifecycle decomposition preview.
- `DFD-04-resource-assessment.drawio` — editable Level 1 resource assessment decomposition.
- `DFD-04-resource-assessment.svg` / `.png` — resource assessment preview.
- `DFD-05-scheduling-reservation.drawio` — editable Level 1 scheduling and reservation decomposition.
- `DFD-05-scheduling-reservation.svg` / `.png` — scheduling and reservation preview.
- `DFD-06-dispatch-tracking.drawio` — editable Level 1 dispatch and execution tracking decomposition.
- `DFD-06-dispatch-tracking.svg` / `.png` — dispatch and execution tracking preview.
- `DFD-07-status-administration.drawio` — editable Level 1 status and administration decomposition.
- `DFD-07-status-administration.svg` / `.png` — status and administration preview.

## Viewing and export

- Open the `.drawio` source in diagrams.net and inspect it at 100% zoom. `DFD-01` is intentionally a large Level 0 model; fitting the entire page on a laptop screen makes its labels look smaller than they are in the exported document.
- Export `DFD-00` as A3 landscape and `DFD-01` as A2 landscape (PDF or SVG) with `Crop` disabled so the full page and scope note remain visible.
- Keep the `.drawio` source together with the exported `.svg`, `.png`, or `.pdf` file in this directory.

## Modeling decisions

- The Dispatcher owns queue state, lifecycle state, scheduling decisions, reservations, and `D1 Dispatcher SQLite`.
- UOP owns infrastructure telemetry and `D2 UOP Data Store`.
- GitHub owns repository/workflow data and `D3 GitHub Repository and Workflow Data`.
- D2 and D3 are reference-only stores. Dispatcher accesses them through external APIs, never by direct database access.
- Submission is a direct POST from the submission workflow; execution state is queried through the GitHub API.
- Normal experiment execution has no direct Dispatcher-to-machine command channel; execution is delivered by GitHub Actions.
- Researcher-facing status is available through standard GitHub Actions workflow/job status and logs rather than a new dashboard or custom status publishing.

## Explicitly unresolved details

The diagrams intentionally do not invent:

- concrete UOP endpoint paths, DTO names, or metric identifiers;
- scheduler weights, resource thresholds, or queue priority policy;
- exact submission and workflow input schemas;
- telemetry freshness and reconciliation intervals;
- detailed cancellation confirmation and reservation expiry rules.

These decisions must be recorded separately before implementation-level diagrams are finalized.
