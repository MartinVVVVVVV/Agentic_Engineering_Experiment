#!/usr/bin/env python3
"""Validate a proposed Jira plan locally; no dependencies, API calls or writes."""
import hashlib
import json
import re
import sys
from pathlib import Path

IDENT = re.compile(r"^[A-Z][A-Z0-9_-]{1,63}$")
KEY = re.compile(r"^[A-Z][A-Z0-9]+-[1-9][0-9]*$")
TYPES = {"Epic", "Story", "Task", "Bug"}

def validate(data):
    def require(ok, message):
        if not ok:
            raise ValueError(message)
    def identifiers(value, field):
        require(isinstance(value, list), f"{field} must be an array")
        require(all(isinstance(x, str) and IDENT.fullmatch(x) for x in value),
                f"{field} must contain stable IDs")
        require(len(set(value)) == len(value), f"{field} contains duplicates")
        return set(value)
    require(isinstance(data, dict) and type(data.get("schema_version")) is int
            and data["schema_version"] == 1, "schema_version must be 1")
    rfc = data.get("rfc")
    require(isinstance(rfc, str) and re.fullmatch(r"docs/architecture/rfcs/RFC-[A-Za-z0-9_-]+\.md", rfc),
            "rfc must be a repository RFC path")
    revision = data.get("rfc_revision")
    require(isinstance(revision, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision),
            "rfc_revision must be the approved full Git SHA")
    requirements = identifiers(data.get("requirements"), "requirements")
    require(bool(requirements), "requirements cannot be empty")
    items = data.get("items")
    require(isinstance(items, list) and items, "items must be a nonempty array")
    by_id, titles, keys, coverage = {}, set(), set(), set()
    for index, item in enumerate(items):
        require(isinstance(item, dict), f"item {index} must be an object")
        ext = item.get("external_id")
        require(isinstance(ext, str) and IDENT.fullmatch(ext) and ext not in by_id,
                f"invalid or duplicate external_id: item {index}")
        require(isinstance(item.get("type"), str) and item["type"] in TYPES, f"{ext}: invalid type")
        for field in ("title", "description", "business_value", "priority"):
            require(isinstance(item.get(field), str) and item[field].strip(),
                    f"{ext}: {field} required")
        title = " ".join(item["title"].casefold().split())
        require(title not in titles, f"{ext}: duplicate normalized title")
        titles.add(title)
        require(type(item.get("sequence")) is int and item["sequence"] > 0,
                f"{ext}: sequence must be a positive integer")
        mapped = identifiers(item.get("requirements"), f"{ext}.requirements")
        require(mapped <= requirements, f"{ext}: unknown requirement")
        require(bool(mapped), f"{ext}: link at least one requirement")
        if item["type"] != "Epic":
            coverage |= mapped
        identifiers(item.get("depends_on"), f"{ext}.depends_on")
        parent = item.get("parent")
        require(parent is None or (isinstance(parent, str) and IDENT.fullmatch(parent)),
                f"{ext}: invalid parent")
        require("parent" in item, f"{ext}: parent field required (null if none)")
        require(item["type"] != "Epic" or parent is None, f"{ext}: epic cannot have a parent")
        key = item.get("jira_key")
        if key is not None:
            require(isinstance(key, str) and KEY.fullmatch(key) and key not in keys,
                    f"{ext}: invalid or duplicate Jira key")
            keys.add(key)
        labels = item.get("labels", [])
        require(isinstance(labels, list) and all(isinstance(x, str) and x.strip() for x in labels),
                f"{ext}: labels must be nonempty strings")
        by_id[ext] = item
    require(coverage == requirements, f"requirements without delivery items: {sorted(requirements-coverage)}")
    graph = {}
    for ext, item in by_id.items():
        parent = item["parent"]
        if parent:
            require(parent in by_id and by_id[parent]["type"] == "Epic", f"{ext}: unknown/non-epic parent")
        links = set(item["depends_on"]) | ({parent} if parent else set())
        require(ext not in links and links <= by_id.keys(), f"{ext}: unknown/self dependency")
        graph[ext] = links
    # Iterative topological check, handles large backlogs without recursion.
    remaining = dict(graph)
    order = []
    while remaining:
        available = sorted((x for x, deps in remaining.items() if not deps),
                           key=lambda x: (by_id[x]["sequence"], x))
        require(bool(available), "cycle in parent/dependency graph")
        order.extend(available)
        for x in available:
            del remaining[x]
        for x in remaining:
            remaining[x] = remaining[x] - set(available)
    return order

def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result

def main():
    if len(sys.argv) != 2:
        print("Usage: validate_backlog.py BACKLOG.yaml", file=sys.stderr)
        return 2
    try:
        raw = Path(sys.argv[1]).read_bytes()
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicate_keys)
        order = validate(data)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Invalid plan: {exc}", file=sys.stderr)
        return 1
    print(f"Valid local plan: {len(order)} proposed issues; sha256={hashlib.sha256(raw).hexdigest()}")
    print("Dependency-respecting review order:", ", ".join(order))
    print("No Jira writes. Review RFC coverage, target project, duplicate markers and exact operations before approval.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
