#!/usr/bin/env python3
"""Generate the remaining UML/requirements diagrams as draw.io XML and SVG."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Diagram:
    folder: str
    code: str
    title: str
    kind: str
    nodes: list
    edges: list
    subtitle: str = "Experiment Scheduling Platform · GitHub API integration"


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def node_lines(value) -> list[str]:
    if isinstance(value, str):
        return value.split("\n")
    title, members = value
    return [title, *members]


def flow_positions(count: int, columns: int = 4) -> list[tuple[int, int]]:
    positions = []
    for index in range(count):
        row, col = divmod(index, columns)
        if row % 2:
            col = columns - 1 - col
        positions.append((55 + col * 455, 155 + row * 260))
    return positions


def grid_positions(count: int, columns: int = 3) -> list[tuple[int, int]]:
    return [(65 + (i % columns) * 610, 145 + (i // columns) * 255) for i in range(count)]


def svg_text(lines: list[str], x: float, y: float, cls: str = "node-text", gap: int = 21) -> str:
    start = y - ((len(lines) - 1) * gap) / 2
    spans = "".join(f'<tspan x="{x}" y="{start + i * gap}">{escape(line)}</tspan>' for i, line in enumerate(lines))
    return f'<text class="{cls}" text-anchor="middle">{spans}</text>'


def svg_shell(title: str, subtitle: str, body: str, height: int = 1050) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1900" height="{height}" viewBox="0 0 1900 {height}">
<defs>
 <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#cbd5e1"/></marker>
 <pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M48 0H0V48" fill="none" stroke="#24303b" stroke-width="1"/></pattern>
 <style>.bg{{fill:#0b0f14}}.title{{font:700 23px Arial;fill:#fff}}.sub{{font:15px Arial;fill:#94a3b8}}.node{{fill:#172554;stroke:#60a5fa;stroke-width:2.5}}.decision{{fill:#422006;stroke:#f59e0b;stroke-width:2.5}}.external{{fill:#111827;stroke:#94a3b8;stroke-width:2.5}}.service{{fill:#2e1065;stroke:#a78bfa;stroke-width:2.5}}.state{{fill:#14352c;stroke:#34d399;stroke-width:2.5}}.node-text{{font:700 15px Arial;fill:#fff}}.member{{font:13px Arial;fill:#dbeafe}}.edge{{fill:none;stroke:#cbd5e1;stroke-width:2;marker-end:url(#arrow)}}.edge-label{{font:12px Arial;fill:#fff;paint-order:stroke;stroke:#0b0f14;stroke-width:5}}.lane{{stroke:#64748b;stroke-width:1.5;stroke-dasharray:7 7}}.note{{font:12px Arial;fill:#94a3b8}}</style>
</defs><rect width="1900" height="{height}" class="bg"/><rect width="1900" height="{height}" fill="url(#grid)"/>
<text x="45" y="42" class="title">{escape(title)}</text><text x="45" y="68" class="sub">{escape(subtitle)}</text>{body}
<text x="45" y="{height - 24}" class="note">API-only GitHub integration · standard Actions status/logs · no direct Dispatcher-to-machine command channel</text></svg>'''


def generic_svg(diagram: Diagram) -> str:
    is_class = diagram.kind == "class"
    positions = grid_positions(len(diagram.nodes)) if is_class else flow_positions(len(diagram.nodes))
    width = 540 if is_class else 320
    height = 190 if is_class else 110
    body = []
    centers = []
    for i, node in enumerate(diagram.nodes):
        lines = node_lines(node)
        x, y = positions[i]
        centers.append((x + width / 2, y + height / 2))
        kind = "node"
        if isinstance(node, dict):
            lines = node["label"].split("\n")
            kind = node.get("kind", "node")
        if kind == "decision":
            cx, cy = centers[-1]
            body.append(f'<polygon points="{cx},{y} {x+width},{cy} {cx},{y+height} {x},{cy}" class="decision"/>')
        elif kind == "actor":
            body.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" class="external"/>')
        elif kind == "service":
            body.append(f'<rect x="{x}" y="{y}" rx="18" width="{width}" height="{height}" class="service"/>')
        elif kind == "state":
            body.append(f'<rect x="{x}" y="{y}" rx="30" width="{width}" height="{height}" class="state"/>')
        else:
            body.append(f'<rect x="{x}" y="{y}" rx="16" width="{width}" height="{height}" class="node"/>')
        if is_class:
            body.append(f'<line x1="{x}" y1="{y+45}" x2="{x+width}" y2="{y+45}" stroke="#60a5fa" stroke-width="2"/>')
            body.append(svg_text([lines[0]], x + width / 2, y + 28))
            for j, member in enumerate(lines[1:7]):
                body.append(f'<text x="{x+16}" y="{y+70+j*20}" class="member">{escape(member)}</text>')
        else:
            body.append(svg_text(lines, x + width / 2, y + height / 2 + 5))
    for edge in diagram.edges:
        source, target, *rest = edge
        label = rest[0] if rest else ""
        sx, sy = centers[source]
        tx, ty = centers[target]
        if abs(tx - sx) > abs(ty - sy):
            x1 = sx + (width / 2 if tx > sx else -width / 2)
            x2 = tx - (width / 2 if tx > sx else -width / 2)
            y1, y2 = sy, ty
        else:
            y1 = sy + (height / 2 if ty > sy else -height / 2)
            y2 = ty - (height / 2 if ty > sy else -height / 2)
            x1, x2 = sx, tx
        midx = (x1 + x2) / 2
        path = f'M{x1} {y1}H{midx}V{y2}H{x2}'
        body.insert(0, f'<path d="{path}" class="edge"/>')
        if label and diagram.kind != "map":
            body.append(f'<text x="{midx+5}" y="{(y1+y2)/2-8}" class="edge-label">{escape(label)}</text>')
    rows = (len(diagram.nodes) + (2 if is_class else 3)) // (3 if is_class else 4)
    doc_height = max(1050, 170 + rows * (255 if is_class else 260) + 100)
    return svg_shell(f"{diagram.code} — {diagram.title}", diagram.subtitle, "".join(body), doc_height)


def sequence_svg(diagram: Diagram) -> str:
    participants = diagram.nodes
    messages = diagram.edges
    count = len(participants)
    xs = [120 + i * (1660 / max(1, count - 1)) for i in range(count)]
    height = max(950, 210 + len(messages) * 58 + 100)
    body = []
    for x, participant in zip(xs, participants):
        body.append(f'<rect x="{x-105}" y="115" width="210" height="70" class="external"/>')
        body.append(svg_text(participant.split("\n"), x, 151))
        body.append(f'<line x1="{x}" y1="185" x2="{x}" y2="{height-90}" class="lane"/>')
    for i, (source, target, label) in enumerate(messages):
        y = 225 + i * 58
        x1, x2 = xs[source], xs[target]
        body.append(f'<path d="M{x1} {y}H{x2}" class="edge"/>')
        body.append(f'<text x="{(x1+x2)/2}" y="{y-9}" text-anchor="middle" class="edge-label">{escape(label)}</text>')
    return svg_shell(f"{diagram.code} — {diagram.title}", diagram.subtitle, "".join(body), height)


def usecase_svg(diagram: Diagram) -> str:
    actor_positions = [(130, 220), (130, 690), (1770, 220), (1770, 690)]
    case_positions = [(530, 190), (900, 190), (1270, 190), (530, 420), (900, 420), (1270, 420), (710, 650), (1090, 650)]
    centers = actor_positions + case_positions
    body = ['<rect x="350" y="105" width="1200" height="790" rx="8" fill="none" stroke="#a78bfa" stroke-width="2.5"/>',
            '<text x="380" y="140" class="sub">Experiment Scheduling Platform</text>']
    for i, node in enumerate(diagram.nodes[:4]):
        label = node["label"].split("\n")
        x, y = actor_positions[i]
        body.append(f'<circle cx="{x}" cy="{y-35}" r="19" fill="none" stroke="#cbd5e1" stroke-width="3"/>')
        body.append(f'<path d="M{x} {y-16}V{y+40}M{x-34} {y+5}H{x+34}M{x} {y+40}L{x-28} {y+85}M{x} {y+40}L{x+28} {y+85}" fill="none" stroke="#cbd5e1" stroke-width="3"/>')
        body.append(svg_text(label, x, y+125))
    for i, node in enumerate(diagram.nodes[4:]):
        x, y = case_positions[i]
        body.append(f'<ellipse cx="{x}" cy="{y}" rx="150" ry="60" class="service"/>')
        body.append(svg_text(node["label"].split("\n"), x, y+5))
    for source, target, _label in diagram.edges:
        sx, sy = centers[source]
        tx, ty = centers[target]
        body.insert(2, f'<line x1="{sx}" y1="{sy}" x2="{tx}" y2="{ty}" stroke="#cbd5e1" stroke-width="2"/>')
    return svg_shell(f"{diagram.code} — {diagram.title}", diagram.subtitle, "".join(body), 1050)


def drawio(diagram: Diagram) -> str:
    is_sequence = diagram.kind == "sequence"
    is_class = diagram.kind == "class"
    width = 540 if is_class else 320
    height = 190 if is_class else 110
    cells = ['<mxCell id="0"/><mxCell id="1" parent="0"/>']
    cells.append(f'<mxCell id="title" value="&lt;b&gt;{escape(diagram.code)} — {escape(diagram.title)}&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;#64748b&quot;&gt;{escape(diagram.subtitle)}&lt;/font&gt;" style="text;html=1;align=left;whiteSpace=wrap;fontSize=20;" vertex="1" parent="1"><mxGeometry x="40" y="20" width="1250" height="60" as="geometry"/></mxCell>')
    if diagram.kind == "usecase":
        actor_positions = [(50, 180), (50, 650), (1640, 180), (1640, 650)]
        case_positions = [(400, 150), (770, 150), (1140, 150), (400, 380), (770, 380), (1140, 380), (580, 610), (960, 610)]
        cells.append('<mxCell id="boundary" value="Experiment Scheduling Platform" style="swimlane;horizontal=1;startSize=38;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#6d28d9;strokeWidth=2.5;fontSize=15;" vertex="1" parent="1"><mxGeometry x="340" y="105" width="1200" height="790" as="geometry"/></mxCell>')
        for i, node in enumerate(diagram.nodes):
            if i < 4:
                x, y = actor_positions[i]
                style = "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;fillColor=#ffffff;strokeColor=#334155;fontSize=14;"
                w, h = 180, 130
            else:
                x, y = case_positions[i-4]
                style = "ellipse;whiteSpace=wrap;html=1;fillColor=#ede9fe;strokeColor=#6d28d9;strokeWidth=2.5;fontSize=14;"
                w, h = 300, 120
            value = escape(node["label"]).replace(chr(10), "&lt;br&gt;")
            cells.append(f'<mxCell id="n{i}" value="{value}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        for i, (source, target, label) in enumerate(diagram.edges):
            cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;html=1;endArrow=none;strokeWidth=2;fontSize=12;labelBackgroundColor=#f8fafc;" edge="1" parent="1" source="n{source}" target="n{target}"><mxGeometry relative="1" as="geometry"/></mxCell>')
        page_height = 1050
    elif is_sequence:
        count = len(diagram.nodes)
        xs = [120 + i * (1660 / max(1, count - 1)) for i in range(count)]
        for i, (x, label) in enumerate(zip(xs, diagram.nodes)):
            cells.append(f'<mxCell id="n{i}" value="{escape(label).replace(chr(10), "&lt;br&gt;")}" style="rounded=0;whiteSpace=wrap;html=1;fillColor=#111827;strokeColor=#94a3b8;fontColor=#ffffff;fontSize=14;" vertex="1" parent="1"><mxGeometry x="{x-105}" y="115" width="210" height="70" as="geometry"/></mxCell>')
        for i, (source, target, label) in enumerate(diagram.edges):
            cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;html=1;endArrow=block;strokeWidth=2;fontSize=12;labelBackgroundColor=#f8fafc;" edge="1" parent="1" source="n{source}" target="n{target}"><mxGeometry relative="1" as="geometry"/></mxCell>')
        page_height = max(1050, 310 + len(diagram.edges) * 58)
    else:
        positions = grid_positions(len(diagram.nodes)) if is_class else flow_positions(len(diagram.nodes))
        for i, node in enumerate(diagram.nodes):
            lines = node_lines(node)
            kind = "node"
            if isinstance(node, dict):
                lines = node["label"].split("\n")
                kind = node.get("kind", "node")
            style = "rounded=1;arcSize=14;whiteSpace=wrap;html=1;fillColor=#dbeafe;strokeColor=#1d4ed8;strokeWidth=2.5;fontSize=15;"
            if kind == "decision": style = "shape=rhombus;whiteSpace=wrap;html=1;fillColor=#fef3c7;strokeColor=#a16207;strokeWidth=2.5;fontSize=14;"
            if kind == "actor": style = "rounded=0;whiteSpace=wrap;html=1;fillColor=#111827;strokeColor=#94a3b8;fontColor=#ffffff;strokeWidth=2.5;fontSize=15;"
            if kind == "service": style = "rounded=1;whiteSpace=wrap;html=1;fillColor=#ede9fe;strokeColor=#6d28d9;strokeWidth=2.5;fontSize=15;"
            if kind == "state": style = "rounded=1;arcSize=30;whiteSpace=wrap;html=1;fillColor=#d1fae5;strokeColor=#059669;strokeWidth=2.5;fontSize=15;"
            if is_class: style = "swimlane;fontStyle=1;childLayout=stackLayout;horizontal=1;startSize=42;whiteSpace=wrap;html=1;fillColor=#dbeafe;strokeColor=#1d4ed8;strokeWidth=2.5;fontSize=14;"
            value = "&lt;br&gt;".join(escape(line) for line in lines)
            x, y = positions[i]
            cells.append(f'<mxCell id="n{i}" value="{value}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{width}" height="{height}" as="geometry"/></mxCell>')
        for i, edge in enumerate(diagram.edges):
            source, target, *rest = edge
            label = rest[0] if rest else ""
            cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;html=1;endArrow=block;endFill=1;strokeWidth=2;fontSize=12;labelBackgroundColor=#f8fafc;" edge="1" parent="1" source="n{source}" target="n{target}"><mxGeometry relative="1" as="geometry"/></mxCell>')
        rows = (len(diagram.nodes) + (2 if is_class else 3)) // (3 if is_class else 4)
        page_height = max(1050, 170 + rows * (255 if is_class else 260) + 100)
    return f'<mxfile host="Electron" agent="Codex" version="24.7.17"><diagram id="{slug(diagram.code)}" name="{escape(diagram.code)}"><mxGraphModel grid="1" gridSize="10" page="1" pageWidth="1900" pageHeight="{page_height}"><root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>'


def flow(folder, code, title, labels, decisions=(), edge_labels=None):
    nodes = [{"label": label, "kind": "decision" if i in decisions else "node"} for i, label in enumerate(labels)]
    edges = [(i, i + 1, (edge_labels or {}).get(i, "")) for i in range(len(nodes) - 1)]
    return Diagram(folder, code, title, "flow", nodes, edges)


def cls(code, title, nodes, edges):
    return Diagram("Class", code, title, "class", nodes, edges)


def seq(code, title, participants, messages):
    return Diagram("Sequence", code, title, "sequence", participants, messages)


DIAGRAMS = [
    flow("Activity", "ACT-01", "Experiment Submission", ["Researcher pushes to main", "GitHub starts Submit Experiment", "Build authenticated payload", "POST /api/experiments", "Authenticate and validate", "Duplicate submission?", "Register and queue experiment", "Return experiment_id"], {5}, {5: "no / existing result"}),
    flow("Activity", "ACT-02", "Scheduling and Machine Selection", ["Load queued experiments", "Read UOP telemetry", "Read runner state via GitHub API", "Include active reservations", "Eligible machine exists?", "Select machine", "Create transactional reservation", "Record scheduling decision"], {4}, {4: "yes"}),
    flow("Activity", "ACT-03", "Workflow Dispatch and Execution", ["Load scheduled experiment", "Build workflow_dispatch inputs", "Call GitHub API", "GitHub schedules by machine_label", "Runner checks out exact commit", "Run experiment script", "GitHub records job status and logs", "Persist workflow correlation"]),
    flow("Activity", "ACT-04", "Execution Tracking and Feedback", ["Polling becomes due", "Query workflow run and jobs", "Correlate with experiment", "Execution state changed?", "Update lifecycle", "Release reservation if terminal", "Schedule next poll if active", "Researcher views Actions status/logs"], {3}, {3: "yes"}),
    flow("Activity", "ACT-05", "Polling and State Reconciliation", ["Timer or recovery trigger", "Load active correlations", "Query GitHub API", "Compare external and persisted state", "Inconsistency detected?", "Apply safe lifecycle transition", "Persist reconciliation result", "Plan next poll"], {4}, {4: "yes"}),
    flow("Activity", "ACT-06", "Experiment Cancellation", ["Receive cancellation request", "Authenticate requester", "Authorize ownership or admin", "Experiment already terminal?", "Cancel queued item or call GitHub API", "Poll cancellation state", "Release reservation", "Persist cancellation outcome"], {3}),
    flow("Activity", "ACT-07", "Infrastructure Administration", ["Administrator opens infrastructure view", "Query UOP inventory", "Inspect telemetry freshness", "Machine healthy?", "Investigate agent or runner", "Update mapping / availability", "Persist administrative change", "Scheduler uses updated facts"], {3}),
    flow("Activity", "ACT-08", "Dispatcher Restart and Recovery", ["Dispatcher starts", "Load SQLite state", "Find active reservations and workflows", "Query GitHub API and UOP", "External state consistent?", "Reconcile lifecycle", "Release or recreate reservations safely", "Resume scheduling and polling"], {4}),

    cls("CLASS-01", "Dispatcher Domain Model", [("Experiment", ["+id", "+status", "+createdAt", "+transitionTo()"]), ("ExperimentMetadata", ["+repository", "+commitSha", "+scriptPath"]), ("ExperimentRequirement", ["+cpu", "+memory", "+gpu"]), ("ExperimentStatus", ["TO_DECIDE", "SCHEDULED", "QUEUED", "RUNNING", "COMPLETED / FAILED / CANCELLED"]), ("ExperimentHistoryEntry", ["+fromStatus", "+toStatus", "+occurredAt"])], [(0,1,"composition"),(0,2,"composition"),(0,3,"current status"),(0,4,"history")]),
    cls("CLASS-02", "Queue and Reservation Model", [("ExperimentQueue", ["+enqueue()", "+nextCandidates()", "+remove()"]), ("QueueEntry", ["+position", "+priority", "+enqueuedAt"]), ("Machine", ["+machineId", "+availability"]), ("MachineMapping", ["+runnerLabel", "+uopMonitorId"]), ("MachineReservation", ["+experimentId", "+machineId", "+state", "+release()"])], [(0,1,"contains"),(1,4,"may create"),(2,3,"identified by"),(2,4,"reserved by")]),
    cls("CLASS-03", "Scheduling Model", [("SchedulerService", ["+schedule()", "+rankCandidates()"]), ("SchedulingContext", ["+experiment", "+telemetry", "+runnerStates", "+reservations"]), ("CandidateMachine", ["+machine", "+eligible", "+score"]), ("SchedulingDecision", ["+selectedMachine", "+reason", "+decidedAt"]), ("ReservationService", ["+tryReserve()", "+release()"])], [(0,1,"uses"),(1,2,"builds"),(0,3,"returns"),(0,4,"calls")]),
    cls("CLASS-04", "Dispatcher Application Services", [("SubmissionService", ["+submit()", "+validate()"]), ("QueueManagementService", ["+register()", "+transition()"]), ("SchedulingService", ["+scheduleNext()"]), ("ExecutionTrackingService", ["+pollActive()", "+reconcile()"]), ("AdministrationService", ["+listAll()", "+cancelAny()"]), ("CancellationService", ["+cancelOwn()", "+cancelAny()"])], [(0,1,"registers"),(2,1,"updates"),(3,1,"updates"),(4,1,"queries"),(5,1,"transitions")]),
    cls("CLASS-05", "GitHub Integration Model", [("GithubApiClient", ["+dispatchWorkflow()", "+cancelRun()", "+getRun()", "+listJobs()"]), ("GithubWorkflowDispatcher", ["+dispatch(request)"]), ("GithubWorkflowQueryClient", ["+getWorkflowState()", "+getJobStates()"]), ("WorkflowDispatchRequest", ["+experimentId", "+commitSha", "+machineLabel", "+scriptPath"]), ("WorkflowDispatchResult", ["+accepted", "+runCandidate"]), ("GithubWorkflowState", ["+runId", "+status", "+conclusion"]), ("GithubJobState", ["+jobId", "+runnerName", "+status"] )], [(1,0,"uses"),(2,0,"uses"),(1,3,"accepts"),(1,4,"returns"),(2,5,"returns"),(5,6,"contains")]),
    cls("CLASS-06", "UOP Integration Model", [("UopTelemetryClient", ["+getMonitor()", "+getObservations()"]), ("UopTelemetrySnapshot", ["+cpuUsage", "+freeMemory", "+gpuUsage", "+observedAt"]), ("UopMonitorReference", ["+monitorId", "+machineId"]), ("MachineMapping", ["+machineId", "+uopMonitorId", "+runnerLabel"]), ("TelemetryFreshnessPolicy", ["+isFresh(snapshot)"])], [(0,1,"returns"),(0,2,"queries"),(3,2,"maps to"),(4,1,"evaluates")]),
    cls("CLASS-07", "Execution Tracking and Reconciliation", [("ExecutionTrackingService", ["+pollActive()", "+applyObservedState()"]), ("WorkflowCorrelation", ["+experimentId", "+runId", "+nextPollAt"]), ("PollingSchedule", ["+dueCorrelations()", "+reschedule()"]), ("ReconciliationService", ["+compare()", "+repair()"]), ("LifecycleUpdater", ["+transition()", "+releaseReservation()"]), ("GithubWorkflowQueryClient", ["+getRun()", "+listJobs()"])], [(0,1,"loads"),(0,2,"uses"),(0,5,"queries"),(0,3,"delegates"),(3,4,"updates")]),
    cls("CLASS-08", "Cancellation and Authorization", [("CancellationService", ["+requestCancellation()", "+confirmCancellation()"]), ("CancellationRequest", ["+experimentId", "+requester", "+reason"]), ("UserIdentity", ["+login", "+roles"]), ("AuthorizationPolicy", ["+canCancelOwn()", "+canCancelAny()"]), ("CancellationOutcome", ["+status", "+confirmedAt"]), ("GithubApiClient", ["+cancelRun()"])], [(0,1,"accepts"),(1,2,"contains"),(0,3,"checks"),(0,4,"returns"),(0,5,"may call")]),
    cls("CLASS-09", "Persistence and Repository Model", [("ExperimentRepository", ["+save()", "+findById()", "+findActive()"]), ("QueueRepository", ["+saveEntry()", "+orderedEntries()"]), ("ReservationRepository", ["+tryCreate()", "+release()"]), ("WorkflowCorrelationRepository", ["+save()", "+findDue()"]), ("HistoryRepository", ["+append()"]), ("SQLiteUnitOfWork", ["+begin()", "+commit()", "+rollback()"])], [(0,5,"uses"),(1,5,"uses"),(2,5,"uses"),(3,5,"uses"),(4,5,"uses")]),
    cls("CLASS-10", "UOP Internal Reference Model", [("UopApiController", ["+getMonitors()", "+getObservations()"]), ("MonitorService", ["+findMonitor()", "+latestObservations()"]), ("ObservationRepository", ["+findLatest()"]), ("AgentIngestEndpoint", ["+submitObservation()"]), ("Monitor", ["+id", "+name", "+status"]), ("Observation", ["+metric", "+value", "+timestamp"] )], [(0,1,"calls"),(1,2,"queries"),(3,2,"writes"),(1,4,"returns"),(2,5,"stores")],),
    cls("CLASS-11", "API Request and Response Models", [("ExperimentSubmissionRequest", ["+researcher", "+repository", "+commitSha", "+experimentPath", "+scriptPath"]), ("ExperimentSubmissionResponse", ["+experimentId", "+status"]), ("ExperimentStatusResponse", ["+status", "+queuePosition", "+workflowState"]), ("CancellationApiRequest", ["+experimentId", "+reason"]), ("CancellationApiResponse", ["+accepted", "+status"]), ("AdminExperimentView", ["+experiment", "+reservation", "+workflowCorrelation"])], [(0,1,"produces"),(3,4,"produces"),(2,5,"subset of")]),

    seq("SEQ-01", "Experiment Submission", ["Researcher", "GitHub Actions", "Submission API", "Submission Service", "SQLite"], [(0,1,"push main"),(1,2,"POST /api/experiments + bearer token"),(2,3,"authenticate and validate"),(3,4,"persist experiment + queue entry"),(4,3,"committed"),(3,2,"experiment_id + status"),(2,1,"201 Accepted"),(1,0,"workflow result")]),
    seq("SEQ-02", "Resource Assessment and Scheduling", ["Scheduler", "Queue", "UOP API", "GitHub API", "Reservation Repo"], [(0,1,"load candidates"),(0,2,"query fresh telemetry"),(2,0,"machine observations"),(0,3,"query runner state"),(3,0,"runner facts"),(0,4,"read active reservations"),(4,0,"reservation facts"),(0,0,"rank eligible machines")]),
    seq("SEQ-03", "Reservation and Workflow Dispatch", ["Scheduler", "SQLite", "GitHub Integration", "GitHub API", "Queue"], [(0,1,"create reservation transactionally"),(1,0,"reservation confirmed"),(0,2,"dispatch request + inputs"),(2,3,"workflow_dispatch"),(3,2,"accepted / run candidate"),(2,1,"persist correlation"),(2,4,"mark QUEUED")]),
    seq("SEQ-04", "Workflow Execution and Tracking", ["GitHub Actions", "Self-hosted Runner", "Experiment", "Dispatcher Poller", "SQLite"], [(0,1,"schedule job by machine_label"),(1,0,"runner accepts job"),(1,2,"checkout commit and run script"),(2,1,"exit code + output"),(1,0,"job result and logs"),(3,0,"query workflow run/jobs"),(0,3,"status + conclusion"),(3,4,"update lifecycle")]),
    seq("SEQ-05", "API Polling and Lifecycle Update", ["Polling Timer", "Execution Tracking", "GitHub API", "Reconciliation", "Queue Management"], [(0,1,"correlations due"),(1,2,"GET workflow run/jobs"),(2,1,"current facts"),(1,3,"compare persisted and external state"),(3,4,"safe lifecycle transition"),(4,1,"updated state"),(1,0,"schedule next poll if active")]),
    seq("SEQ-06", "Researcher Status Through GitHub Actions", ["Researcher", "GitHub Actions", "Execution Workflow", "Dispatcher API"], [(0,1,"open workflow run"),(1,0,"job status and logs"),(0,3,"optional experiment status query"),(3,0,"lifecycle + queue information"),(1,2,"display run details"),(2,1,"standard Actions output")]),
    seq("SEQ-07", "Researcher Cancellation", ["Researcher", "Administration API", "Authorization", "Cancellation Service", "GitHub API", "SQLite"], [(0,1,"cancel own experiment"),(1,2,"authenticate + ownership check"),(2,3,"authorized request"),(3,4,"cancel workflow if dispatched"),(4,3,"accepted"),(3,5,"persist pending cancellation"),(3,0,"request accepted")]),
    seq("SEQ-08", "Administrative Cancellation", ["Administrator", "Administration API", "Authorization", "Cancellation Service", "GitHub API", "SQLite"], [(0,1,"cancel any experiment"),(1,2,"check administrator role"),(2,3,"authorized request"),(3,4,"cancel active workflow"),(4,3,"accepted"),(3,5,"persist result / release reservation"),(3,0,"operation result")]),
    seq("SEQ-09", "Failure Handling and Recovery", ["Dispatcher", "GitHub API", "UOP API", "SQLite", "Administrator"], [(0,1,"external call"),(1,0,"timeout / uncertain result"),(0,3,"persist uncertainty"),(0,1,"query current facts"),(1,0,"authoritative run state"),(0,2,"refresh telemetry if needed"),(0,3,"reconcile safely"),(0,4,"surface unresolved failure")]),
    seq("SEQ-10", "Dispatcher Restart and Reconciliation", ["Dispatcher", "SQLite", "GitHub API", "UOP API", "Scheduler"], [(0,1,"load active experiments/reservations"),(1,0,"persisted state"),(0,2,"query workflow runs/jobs"),(2,0,"external execution facts"),(0,3,"query current telemetry"),(3,0,"machine facts"),(0,1,"repair lifecycle/reservations"),(0,4,"resume scheduling")]),
    seq("SEQ-11", "Infrastructure Administration", ["Administrator", "Administration API", "UOP API", "GitHub API", "SQLite"], [(0,1,"inspect machine"),(1,2,"query monitor/telemetry"),(2,1,"health facts"),(1,3,"query runner availability"),(3,1,"runner facts"),(0,1,"update mapping/availability"),(1,4,"persist configuration"),(1,0,"updated view")]),
    seq("SEQ-12", "Duplicate Submission and Poll Idempotency", ["GitHub Actions", "Submission API", "SQLite", "Polling Timer", "GitHub API"], [(0,1,"repeat same repository + commit"),(1,2,"find idempotency key"),(2,1,"existing experiment"),(1,0,"same experiment_id"),(3,4,"repeat state query"),(4,3,"same workflow/job facts"),(3,2,"no-op if state unchanged")]),

    Diagram("State machine", "SM-01", "Experiment Lifecycle", "state", [{"label":x,"kind":"state"} for x in ["TO_DECIDE","SCHEDULED","QUEUED","RUNNING","COMPLETED","FAILED","CANCELLED"]], [(0,1,"machine reserved"),(1,2,"workflow dispatched"),(2,3,"job in progress"),(3,4,"success"),(3,5,"failure"),(0,6,"cancel"),(1,6,"cancel"),(2,6,"confirmed"),(3,6,"confirmed")]),
    Diagram("State machine", "SM-02", "Machine Reservation", "state", [{"label":x,"kind":"state"} for x in ["REQUESTED","ACTIVE","RELEASE_PENDING","RELEASED","EXPIRED","FAILED"]], [(0,1,"transaction commits"),(1,2,"terminal/cancel"),(2,3,"release confirmed"),(0,5,"conflict"),(1,4,"lease expires"),(4,3,"cleanup")]),
    Diagram("State machine", "SM-03", "GitHub Workflow Execution", "state", [{"label":x,"kind":"state"} for x in ["DISPATCH_REQUESTED","QUEUED","IN_PROGRESS","COMPLETED_SUCCESS","COMPLETED_FAILURE","CANCEL_REQUESTED","CANCELLED","UNKNOWN"]], [(0,1,"API accepted"),(1,2,"job starts"),(2,3,"success"),(2,4,"failure"),(1,5,"cancel API"),(2,5,"cancel API"),(5,6,"API confirms"),(0,7,"uncertain response"),(7,1,"poll confirms")]),
    Diagram("State machine", "SM-04", "Cancellation Request", "state", [{"label":x,"kind":"state"} for x in ["RECEIVED","AUTHORIZED","REJECTED","PENDING_EXTERNAL","CONFIRMED","FAILED"]], [(0,1,"allowed"),(0,2,"not allowed"),(1,3,"workflow active"),(1,4,"queued locally"),(3,4,"poll confirms"),(3,5,"cannot confirm")]),
    Diagram("State machine", "SM-05", "GitHub API Poll Cycle", "state", [{"label":x,"kind":"state"} for x in ["SCHEDULED","QUERYING","OBSERVED","RECONCILING","RESCHEDULED","COMPLETE","RETRY_WAIT"]], [(0,1,"due"),(1,2,"API response"),(1,6,"temporary error"),(2,3,"facts differ"),(2,4,"still active"),(3,4,"state updated"),(3,5,"terminal"),(6,0,"backoff elapsed")]),

    Diagram("UseCaseAndTextual", "UC-01", "Experiment Scheduling Platform Use Cases", "usecase", [
        {"label":"Researcher","kind":"actor"},{"label":"Infrastructure\nAdministrator","kind":"actor"},{"label":"GitHub","kind":"actor"},{"label":"UOP","kind":"actor"},
        {"label":"Submit Experiment","kind":"service"},{"label":"View Status / Queue","kind":"service"},{"label":"Cancel Own Experiment","kind":"service"},{"label":"Schedule and Reserve","kind":"service"},
        {"label":"Dispatch / Track Workflow","kind":"service"},{"label":"Cancel Any Experiment","kind":"service"},{"label":"Inspect Infrastructure","kind":"service"},{"label":"Recover Interrupted Operations","kind":"service"}],
        [(0,4,"initiates"),(0,5,"views"),(0,6,"requests"),(2,4,"triggers workflow"),(2,8,"provides API"),(3,7,"telemetry"),(1,9,"administers"),(1,10,"inspects"),(1,11,"supervises"),(7,8,"dispatches")]),
    Diagram("Functional", "FUNC-01", "Functional Decomposition", "map", [
        {"label":"Experiment Scheduling\nPlatform","kind":"service"},{"label":"Submission","kind":"node"},{"label":"Queue and Lifecycle","kind":"node"},{"label":"Resource Assessment","kind":"node"},{"label":"Scheduling / Reservation","kind":"node"},{"label":"Workflow Dispatch","kind":"node"},{"label":"API Polling / Tracking","kind":"node"},{"label":"Status / Administration","kind":"node"},{"label":"Recovery / Reconciliation","kind":"node"}],
        [(0,1,"decomposes"),(0,2,"decomposes"),(0,3,"decomposes"),(0,4,"decomposes"),(0,5,"decomposes"),(0,6,"decomposes"),(0,7,"decomposes"),(0,8,"decomposes")]),
    Diagram("Interface", "IF-01", "Interface Landscape", "map", [
        {"label":"GitHub Actions\nSubmission Workflow","kind":"actor"},{"label":"Dispatcher Submission API\nPOST /api/experiments","kind":"service"},{"label":"Dispatcher Core","kind":"service"},{"label":"GitHub REST API","kind":"actor"},
        {"label":"UOP API","kind":"actor"},{"label":"Administration API","kind":"service"},{"label":"GitHub Actions\nExecution Workflow","kind":"actor"},{"label":"Self-hosted Runner","kind":"actor"},{"label":"Dispatcher SQLite","kind":"node"}],
        [(0,1,"Bearer-authenticated JSON"),(1,2,"validated submission"),(2,3,"dispatch/cancel/query"),(2,4,"telemetry query"),(5,2,"authorized operations"),(3,6,"workflow_dispatch"),(6,7,"machine_label"),(2,8,"persistence")]),
    Diagram("Performance", "PERF-01", "Performance Requirements Map", "map", [
        {"label":"Performance Baseline","kind":"service"},{"label":"Submission response\n≤ configured target","kind":"node"},{"label":"Scheduling latency\nbounded and measured","kind":"node"},{"label":"Telemetry freshness\nvalidated before use","kind":"node"},
        {"label":"GitHub API efficiency\nrate-limit aware","kind":"node"},{"label":"Polling interval\nconfigurable + backoff","kind":"node"},{"label":"SQLite operations\ntransactional + indexed","kind":"node"},{"label":"Restart recovery\nwithin operational window","kind":"node"},{"label":"Machine-pool growth\nwithout redesign","kind":"node"}],
        [(0,1,"requires"),(0,2,"requires"),(0,3,"requires"),(0,4,"requires"),(0,5,"requires"),(0,6,"requires"),(0,7,"requires"),(0,8,"requires")]),
]


def main() -> None:
    by_folder: dict[str, list[Diagram]] = {}
    for diagram in DIAGRAMS:
        folder = ROOT / diagram.folder
        folder.mkdir(parents=True, exist_ok=True)
        base = f"{diagram.code}-{slug(diagram.title)}"
        if diagram.kind == "sequence":
            svg = sequence_svg(diagram)
        elif diagram.kind == "usecase":
            svg = usecase_svg(diagram)
        else:
            svg = generic_svg(diagram)
        (folder / f"{base}.svg").write_text(svg, encoding="utf-8", newline="\n")
        (folder / f"{base}.drawio").write_text(drawio(diagram), encoding="utf-8", newline="\n")
        by_folder.setdefault(diagram.folder, []).append(diagram)
    for folder_name, diagrams in by_folder.items():
        lines = [f"# {folder_name} diagrams", "", "Generated from the local specification and `ARCHITECTURE_DECISIONS.md`.", ""]
        for diagram in diagrams:
            base = f"{diagram.code}-{slug(diagram.title)}"
            lines.append(f"- `{base}.drawio` — editable source; `{base}.svg` / `.png` — previews.")
        (ROOT / folder_name / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Generated {len(DIAGRAMS)} diagrams in {len(by_folder)} folders")


if __name__ == "__main__":
    main()
