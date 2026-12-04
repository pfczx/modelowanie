#!/usr/bin/env python3
"""Dependency-free MCP connector for native Archi .archimate models."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / "archi" / "experiment-scheduling-architecture-complete.archimate"
ARCHI_EXE = Path(os.environ.get("ARCHI_EXE", r"C:\Program Files\Archi\Archi.exe"))
XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


class ArchiModel:
    def __init__(self, path: str | Path = DEFAULT_MODEL) -> None:
        candidate = Path(path)
        self.path = candidate if candidate.is_absolute() else ROOT / candidate

    def _tree(self) -> ET.ElementTree:
        if not self.path.is_file():
            raise FileNotFoundError(f"Archi model not found: {self.path}")
        return ET.parse(self.path)

    def _records(self) -> list[dict[str, Any]]:
        root = self._tree().getroot()
        records: list[dict[str, Any]] = []

        def walk(node: ET.Element, folder: str | None = None) -> None:
            current_folder = folder
            if local_name(node.tag) == "folder":
                current_folder = node.get("name") or node.get("type") or folder
            if local_name(node.tag) == "element":
                xtype = node.get(XSI_TYPE, "")
                doc = node.findtext("documentation", default="")
                records.append(
                    {
                        "id": node.get("id", ""),
                        "name": node.get("name", ""),
                        "type": xtype.removeprefix("archimate:"),
                        "folder": current_folder,
                        "documentation": doc.strip(),
                        "is_view": xtype.endswith("ArchimateDiagramModel"),
                        "is_relationship": xtype.endswith("Relationship"),
                    }
                )
            for child in node:
                walk(child, current_folder)

        walk(root)
        return records

    def summary(self) -> dict[str, Any]:
        tree = self._tree()
        root = tree.getroot()
        records = self._records()
        concepts = [r for r in records if not r["is_view"] and not r["is_relationship"]]
        relationships = [r for r in records if r["is_relationship"]]
        views = [r for r in records if r["is_view"]]
        folders = Counter(r["folder"] or "(none)" for r in concepts)
        types = Counter(r["type"] or "(unknown)" for r in concepts)
        return {
            "path": str(self.path),
            "model": {
                "id": root.get("id"),
                "name": root.get("name"),
                "version": root.get("version"),
            },
            "counts": {
                "concepts": len(concepts),
                "relationships": len(relationships),
                "views": len(views),
            },
            "concepts_by_folder": dict(sorted(folders.items())),
            "concepts_by_type": dict(sorted(types.items())),
        }

    def list_elements(
        self, element_type: str | None = None, folder: str | None = None, limit: int = 200
    ) -> list[dict[str, Any]]:
        records = [r for r in self._records() if not r["is_view"] and not r["is_relationship"]]
        if element_type:
            needle = element_type.casefold()
            records = [r for r in records if needle in r["type"].casefold()]
        if folder:
            needle = folder.casefold()
            records = [r for r in records if needle in (r["folder"] or "").casefold()]
        return [{k: r[k] for k in ("id", "name", "type", "folder", "documentation")} for r in records[:limit]]

    def list_views(self, limit: int = 200) -> list[dict[str, Any]]:
        return [
            {k: r[k] for k in ("id", "name", "folder", "documentation")}
            for r in self._records()
            if r["is_view"]
        ][:limit]

    def find(self, query: str, limit: int = 100) -> list[dict[str, Any]]:
        needle = query.casefold().strip()
        if not needle:
            raise ValueError("query must not be empty")
        matches = []
        for record in self._records():
            haystack = "\n".join(
                str(record.get(key) or "") for key in ("id", "name", "type", "folder", "documentation")
            ).casefold()
            if needle in haystack:
                matches.append({k: v for k, v in record.items() if not k.startswith("is_")})
        return matches[:limit]

    def validate(self) -> dict[str, Any]:
        tree = self._tree()
        root = tree.getroot()
        nodes = list(root.iter())
        ids = [node.get("id") for node in nodes if node.get("id")]
        id_counts = Counter(ids)
        duplicate_ids = sorted(item for item, count in id_counts.items() if count > 1)
        known_ids = set(ids)
        missing: list[dict[str, str]] = []
        reference_attributes = ("archimateElement", "archimateRelationship", "source", "target")
        for node in nodes:
            owner = node.get("id", f"<{local_name(node.tag)}>")
            for attribute in reference_attributes:
                value = node.get(attribute)
                if value and value not in known_ids:
                    missing.append({"owner": owner, "attribute": attribute, "target": value})
            for value in (node.get("targetConnections") or "").split():
                if value not in known_ids:
                    missing.append({"owner": owner, "attribute": "targetConnections", "target": value})

        records = self._records()
        unnamed = [r["id"] for r in records if not r["name"] and not r["is_relationship"]]
        errors: list[str] = []
        if duplicate_ids:
            errors.append(f"Duplicate IDs: {len(duplicate_ids)}")
        if missing:
            errors.append(f"Dangling references: {len(missing)}")
        return {
            "valid": not errors,
            "path": str(self.path),
            "xml_well_formed": True,
            "id_count": len(ids),
            "duplicate_ids": duplicate_ids,
            "dangling_references": missing,
            "warnings": {"unnamed_non_relationship_elements": unnamed},
            "errors": errors,
        }

    def update_element(
        self,
        element_id: str,
        *,
        name: str | None = None,
        documentation: str | None = None,
        expected_name: str | None = None,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        if name is None and documentation is None:
            raise ValueError("Provide name and/or documentation")
        raw = self.path.read_text(encoding="utf-8")
        id_pattern = re.escape(element_id)
        start_pattern = re.compile(
            rf'<element\b(?=[^>]*\bid=["\']{id_pattern}["\'])'
            r'(?:[^>"\']+|"[^"]*"|\'[^\']*\')*/?>',
            re.DOTALL,
        )
        matches = list(start_pattern.finditer(raw))
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one element with id {element_id!r}, found {len(matches)}")
        match = matches[0]
        start_tag = match.group(0)
        current_name_match = re.search(r'\bname=("[^"]*"|\'[^\']*\')', start_tag)
        current_name = None
        if current_name_match:
            current_name = current_name_match.group(1)[1:-1]
        if expected_name is not None and current_name != expected_name:
            raise ValueError(f"Name changed concurrently: expected {expected_name!r}, found {current_name!r}")

        new_start = start_tag
        if name is not None:
            replacement = f"name={quoteattr(name)}"
            if current_name_match:
                new_start = new_start[: current_name_match.start()] + replacement + new_start[current_name_match.end() :]
            else:
                insert_at = len(new_start) - (2 if new_start.endswith("/>") else 1)
                new_start = new_start[:insert_at] + " " + replacement + new_start[insert_at:]

        before = raw[: match.start()]
        after = raw[match.end() :]
        if documentation is not None:
            doc_xml = f"<documentation>{escape(documentation)}</documentation>"
            if new_start.endswith("/>"):
                new_start = new_start[:-2] + ">" + doc_xml + "</element>"
            else:
                close_index = after.find("</element>")
                if close_index < 0:
                    raise ValueError(f"Element {element_id!r} has no closing tag")
                body = after[:close_index]
                doc_match = re.search(r"<documentation(?:\s[^>]*)?>.*?</documentation>", body, re.DOTALL)
                if doc_match:
                    body = body[: doc_match.start()] + doc_xml + body[doc_match.end() :]
                else:
                    body = doc_xml + body
                after = body + after[close_index:]

        updated = before + new_start + after
        ET.fromstring(updated)
        result = {
            "element_id": element_id,
            "old_name": current_name,
            "new_name": name if name is not None else current_name,
            "documentation_changed": documentation is not None,
            "dry_run": dry_run,
        }
        if dry_run:
            return result

        backup_dir = Path(tempfile.gettempdir()) / "archi-connector-backups" / self.path.stem
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = backup_dir / f"{stamp}-{self.path.name}"
        shutil.copy2(self.path, backup)
        try:
            self.path.write_text(updated, encoding="utf-8", newline="")
            validation = self.validate()
            if not validation["valid"]:
                raise ValueError(f"Update failed validation: {validation['errors']}")
        except Exception:
            shutil.copy2(backup, self.path)
            raise
        result["backup"] = str(backup)
        result["validation"] = validation
        return result

    def open_in_archi(self) -> dict[str, Any]:
        if not ARCHI_EXE.is_file():
            raise FileNotFoundError(f"Archi executable not found: {ARCHI_EXE}")
        subprocess.Popen([str(ARCHI_EXE), str(self.path)], close_fds=True)
        return {"opened": str(self.path), "application": str(ARCHI_EXE)}


TOOLS = [
    {
        "name": "archi_model_summary",
        "description": "Summarize the native Archi model: model metadata and counts by layer/type.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "archi_list_elements",
        "description": "List ArchiMate concepts, optionally filtered by element type or model folder.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "element_type": {"type": "string"},
                "folder": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 200},
            },
        },
    },
    {
        "name": "archi_list_views",
        "description": "List diagrams/views stored in the native Archi model.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 200}},
        },
    },
    {
        "name": "archi_find",
        "description": "Search model IDs, names, types, folders and documentation for a text fragment.",
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string", "minLength": 1},
                "limit": {"type": "integer", "minimum": 1, "maximum": 1000, "default": 100},
            },
        },
    },
    {
        "name": "archi_validate_model",
        "description": "Validate XML, unique IDs and all internal Archi/diagram references before or after edits.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "archi_update_element",
        "description": "Safely update one element name/documentation. Defaults to dry-run; real writes create a temp backup and validate before success.",
        "inputSchema": {
            "type": "object",
            "required": ["element_id"],
            "properties": {
                "element_id": {"type": "string"},
                "name": {"type": "string"},
                "documentation": {"type": "string"},
                "expected_name": {"type": "string"},
                "dry_run": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "archi_open_model",
        "description": "Open the configured native model in the locally installed Archi desktop application.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def call_tool(model: ArchiModel, name: str, arguments: dict[str, Any]) -> Any:
    if name == "archi_model_summary":
        return model.summary()
    if name == "archi_list_elements":
        return model.list_elements(arguments.get("element_type"), arguments.get("folder"), arguments.get("limit", 200))
    if name == "archi_list_views":
        return model.list_views(arguments.get("limit", 200))
    if name == "archi_find":
        return model.find(arguments["query"], arguments.get("limit", 100))
    if name == "archi_validate_model":
        return model.validate()
    if name == "archi_update_element":
        return model.update_element(
            arguments["element_id"],
            name=arguments.get("name"),
            documentation=arguments.get("documentation"),
            expected_name=arguments.get("expected_name"),
            dry_run=arguments.get("dry_run", True),
        )
    if name == "archi_open_model":
        return model.open_in_archi()
    raise ValueError(f"Unknown tool: {name}")


def response(request_id: Any, result: Any = None, error: dict[str, Any] | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
    if error is not None:
        payload["error"] = error
    else:
        payload["result"] = result
    return payload


def serve(model: ArchiModel) -> None:
    for line in sys.stdin.buffer:
        if not line.strip():
            continue
        request: dict[str, Any] = {}
        try:
            request = json.loads(line)
            method = request.get("method")
            request_id = request.get("id")
            if method == "initialize":
                requested = request.get("params", {}).get("protocolVersion", "2025-06-18")
                result = {
                    "protocolVersion": requested,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "archi-connector", "version": "1.0.0"},
                    "instructions": "Read/validate first. Use archi_update_element in dry-run mode before any real write.",
                }
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                params = request.get("params", {})
                value = call_tool(model, params["name"], params.get("arguments", {}))
                result = {
                    "content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False, indent=2)}],
                    "structuredContent": {"result": value},
                    "isError": False,
                }
            elif method == "ping":
                result = {}
            elif method and method.startswith("notifications/"):
                continue
            else:
                raise ValueError(f"Unsupported MCP method: {method}")
            sys.stdout.write(json.dumps(response(request_id, result), ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except Exception as exc:  # MCP boundary: convert failures to JSON-RPC errors.
            request_id = request.get("id") if isinstance(request, dict) else None
            error = {"code": -32000, "message": str(exc), "data": {"type": type(exc).__name__}}
            sys.stdout.write(json.dumps(response(request_id, error=error), ensure_ascii=False) + "\n")
            sys.stdout.flush()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Path to a native .archimate model")
    parser.add_argument("--cli", choices=("summary", "validate", "views"), help="Run a diagnostic without MCP")
    parser.add_argument("--find", metavar="TEXT", help="Search the model without MCP")
    args = parser.parse_args()
    model = ArchiModel(args.model)
    if args.cli == "summary":
        print(json.dumps(model.summary(), ensure_ascii=False, indent=2))
    elif args.cli == "validate":
        print(json.dumps(model.validate(), ensure_ascii=False, indent=2))
    elif args.cli == "views":
        print(json.dumps(model.list_views(), ensure_ascii=False, indent=2))
    elif args.find:
        print(json.dumps(model.find(args.find), ensure_ascii=False, indent=2))
    else:
        serve(model)


if __name__ == "__main__":
    main()
