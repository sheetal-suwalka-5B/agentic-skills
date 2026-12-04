#!/usr/bin/env python3
"""Compare normalized workflow models; does not inspect rendered images."""
import argparse
import json
import sys
from pathlib import Path

VISUAL = {"presentation", "x", "y", "width", "height", "style", "logo", "color", "fill", "stroke", "font", "layout"}

def load_graph(path):
    obj = json.loads(Path(path).read_text())
    if not isinstance(obj, dict):
        raise ValueError("Graph must be an object")
    groups = {}
    for name in ("nodes", "edges"):
        rows = obj.get(name)
        if not isinstance(rows, list):
            raise ValueError(name + " must be a list")
        data = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
                raise ValueError(name + " entries require a nonempty string id")
            if row["id"] in data:
                raise ValueError("Duplicate " + name + " id: " + row["id"])
            if name == "nodes" and (not isinstance(row.get("label"), str) or not row["label"]):
                raise ValueError("Node requires a nonempty label: " + row["id"])
            data[row["id"]] = {k:v for k,v in row.items() if k not in VISUAL}
        groups[name] = data
    for edge in groups["edges"].values():
        if edge.get("source") not in groups["nodes"] or edge.get("target") not in groups["nodes"]:
            raise ValueError("Invalid edge endpoint: " + edge["id"])
    return groups

def compare(before, after):
    issues = []
    for group in ("nodes", "edges"):
        a,b = before[group], after[group]
        for key in sorted(a.keys() - b.keys()):
            issues.append("Removed " + group + ": " + key)
        for key in sorted(b.keys() - a.keys()):
            issues.append("Added " + group + ": " + key)
        for key in sorted(a.keys() & b.keys()):
            if a[key] != b[key]:
                issues.append("Changed semantics in " + group + ": " + key)
    return issues

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    args = parser.parse_args()
    try:
        issues = compare(load_graph(args.baseline), load_graph(args.candidate))
    except (OSError, ValueError, TypeError) as exc:
        print("INVALID: " + str(exc))
        return 2
    if issues:
        print("FAIL: " + "\n".join(issues))
        return 1
    print("PASS: Node and edge semantics match. Rendered-image fidelity is not checked.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
