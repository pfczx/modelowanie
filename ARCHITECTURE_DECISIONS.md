# Architecture decisions

## AD-001 — GitHub Actions integration

Status: accepted. This decision supersedes every webhook and GitHub Check Run reference in the older diagram specifications.

### Authoritative flow

1. A researcher pushes to `main` in the experiment repository.
2. the `Submit Experiment` workflow runs on a GitHub-hosted runner and sends an authenticated `POST /api/experiments` request to the Dispatcher.
3. The Dispatcher stores the experiment, queries UOP telemetry and GitHub runner/workflow information, then selects a machine.
4. The Dispatcher calls the GitHub API to start the `Execute Experiment` workflow with `workflow_dispatch`.
5. The Dispatcher passes `experiment_id`, `researcher`, exact `commit_sha`, `machine_label`, `experiment_path` and `script_path` as workflow inputs.
6. GitHub schedules the execution job on a self-hosted runner carrying the selected `machine_label`.
7. The runner checks out the exact commit and runs the indicated Python script.
8. The Dispatcher periodically queries GitHub Actions workflow-run and job state through the GitHub API and reconciles its own experiment lifecycle.
9. Cancellation is requested through the GitHub API and confirmed by a later workflow/job-state query.

### Explicit exclusions

- No GitHub webhook endpoint or webhook secret.
- No inbound workflow-event delivery from GitHub to the Dispatcher.
- No GitHub Check Run creation or update.
- No direct Dispatcher-to-machine command channel.
- No custom researcher dashboard is required. Researchers can use standard GitHub Actions workflow/job status and logs.

### Ownership

- Dispatcher owns experiment records, queue order, assignments, reservations and experiment lifecycle.
- GitHub owns repository, workflow-run and job facts.
- UOP owns machine telemetry and monitoring facts.
- The self-hosted runner executes the workflow selected through `machine_label`.

### Credentials

- `DISPATCHER_SUBMISSION_TOKEN`: authenticates the submission workflow to the Dispatcher.
- Dispatcher GitHub API credential: dispatches/cancels workflows and reads workflow-run, job and runner state.
- Dispatcher-to-UOP credentials: read telemetry through the UOP API.

Reference workflow definitions are stored in `architecture/workflows/` and are documentation inputs, not active workflows in this repository.
