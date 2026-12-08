"""Governance-graph validator: schema, referential integrity, graph integrity, governance rules.

Corrected from a pasted draft. Changes from that draft:
- the cycle check's loop line was garbled (`for neighbor in graphvisit(neighbor)`); it is
  now an iterative DFS, so deep graphs cannot hit Python's recursion limit, and the
  error names the whole cycle rather than one node;
- the draft promised "no self-links, unique IDs" and referenced _check_unique_ids /
  _check_edge_references without defining them; both are defined here, plus self-links;
- ValidationError is defined;
- `enforces` now also checks its target type (ENFORCES_TARGETS; adjust to your model).

Second draft ("complete corrected validator") folded in, with these changes:
- its cycle check still had the garbled line, so the module could not even be imported;
- schema errors are sorted with string keys (mixed int/str paths made sorting raise);
- `format: date-time` is checked here (jsonschema silently skips formats unless a format
  checker AND the rfc3339-validator package are present);
- dependency failures: the draft raised whenever any dependency had failed, which makes
  every legitimate "fail" gate result invalid. Here a failed or blocked dependency is
  allowed, but the node depending on it may not report "pass";
- top-level status is cross-checked against the nodes (DECISION RULE below is an
  assumption; confirm it);
- the first draft's "policy nodes cannot depend_on" rule, dropped by the second, is kept;
- `approves` is checked once, not twice.
"""
from __future__ import annotations

from collections import defaultdict

RELATIONSHIPS = {"depends_on", "approves", "produces", "enforces"}
APPROVAL_TARGETS = {"check", "artifact"}
ENFORCES_TARGETS = {"check", "artifact"}  # assumption: confirm against your node model


class ValidationError(ValueError):
    pass


def _status_is_consistent(doc_status, node_statuses):
    """DECISION RULE (assumption): pass = every node passed; fail = some node failed;
    blocked = nothing failed, but something is blocked or pending."""
    if "fail" in node_statuses:
        return doc_status == "fail"
    if node_statuses - {"pass"}:
        return doc_status == "blocked"
    return doc_status == "pass"


def validate_schema(document, schema):
    from jsonschema import Draft202012Validator  # jsonschema>=4

    v = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)
    errors = sorted(v.iter_errors(document),
                    key=lambda e: [str(p) for p in e.path])
    if errors:
        first = errors[0]
        path = ".".join(str(p) for p in first.path) or "<root>"
        raise ValidationError(f"Schema validation failed at '{path}': {first.message}")


def _check_unique_ids(nodes):
    seen = set()
    for n in nodes:
        if n["id"] in seen:
            raise ValidationError(f"Duplicate node id: {n['id']}")
        seen.add(n["id"])


def _check_edge_references(nodes, edges):
    ids = {n["id"] for n in nodes}
    for e in edges:
        for end in ("source", "target"):
            if e[end] not in ids:
                raise ValidationError(f"Unknown {end} node: {e[end]}")
        if e["source"] == e["target"]:
            raise ValidationError(f"self-link on {e['source']} ({e['relationship']})")
        if e["relationship"] not in RELATIONSHIPS:
            raise ValidationError(f"unknown relationship: {e['relationship']}")


def _check_cycles(edges):
    graph = defaultdict(list)
    for e in edges:
        if e["relationship"] == "depends_on":
            graph[e["source"]].append(e["target"])

    done, on_path = set(), []
    for start in list(graph):
        if start in done:
            continue
        stack = [(start, iter(graph[start]))]
        on_path.append(start)
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                stack.pop(); on_path.pop(); done.add(node)
            elif child in on_path:
                cycle = on_path[on_path.index(child):] + [child]
                raise ValidationError("Dependency cycle: " + " -> ".join(cycle))
            elif child not in done:
                stack.append((child, iter(graph[child]))); on_path.append(child)


def _check_approval_rules(types, edges):
    for e in edges:
        if e["relationship"] != "approves":
            continue
        if types[e["source"]] != "approval":
            raise ValidationError(f"approves edge source must be an approval node: {e['source']}")
        if types[e["target"]] not in APPROVAL_TARGETS:
            raise ValidationError(f"approval cannot target {types[e['target']]}: {e['target']}")


def _check_governance_rules(types, edges):
    for e in edges:
        src, dst, rel = types[e["source"]], types[e["target"]], e["relationship"]
        if rel == "depends_on" and src == "policy":
            raise ValidationError(f"policy nodes cannot depend_on: {e['source']}")
        if rel == "produces":
            if src != "check":
                raise ValidationError(f"only check nodes may produce: {e['source']}")
            if dst != "artifact":
                raise ValidationError(f"produces must target an artifact: {e['target']}")
        if rel == "enforces":
            if src != "policy":
                raise ValidationError(f"enforces source must be a policy: {e['source']}")
            if dst not in ENFORCES_TARGETS:
                raise ValidationError(f"policy cannot enforce {dst}: {e['target']}")


def _check_dependency_status(status, edges):
    for e in edges:
        if e["relationship"] == "depends_on" and status[e["target"]] in {"fail", "blocked"} \
                and status[e["source"]] == "pass":
            raise ValidationError(
                f"{e['source']} reports pass but depends on {e['target']} ({status[e['target']]})")


def _check_summary_counts(document, status):
    s, vals = document["validation_summary"], list(status.values())
    actual = {"total_nodes": len(vals), "total_edges": len(document["edges"]),
              "passed_nodes": vals.count("pass"), "failed_nodes": vals.count("fail")}
    for key, value in actual.items():
        if s[key] != value:
            raise ValidationError(f"{key} mismatch: summary says {s[key]}, graph has {value}")


def _check_document_fields(document, status):
    from datetime import datetime
    ts = document.get("decision_timestamp")
    if ts is not None:
        try:
            parsed = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            raise ValidationError(f"decision_timestamp is not ISO 8601 date-time: {ts!r}")
        if parsed.tzinfo is None:
            raise ValidationError("decision_timestamp needs a timezone (e.g. Z)")
    if "status" in document and not _status_is_consistent(document["status"], set(status.values())):
        raise ValidationError(f"status '{document['status']}' contradicts node statuses")


def validate_graph(document):
    nodes, edges = document["nodes"], document["edges"]
    _check_unique_ids(nodes)
    _check_edge_references(nodes, edges)   # must run before anything indexes by id
    _check_cycles(edges)
    types = {n["id"]: n["type"] for n in nodes}
    _check_approval_rules(types, edges)
    _check_governance_rules(types, edges)
    if all("status" in n for n in nodes):
        status = {n["id"]: n["status"] for n in nodes}
        _check_dependency_status(status, edges)
        if "validation_summary" in document:
            _check_summary_counts(document, status)
        _check_document_fields(document, status)


def validate_document(document, schema=None):
    if schema is not None:
        validate_schema(document, schema)
    validate_graph(document)
