import json
import pytest
from merge_gate import load_schema
from merge_gate.validator import ValidationError, validate_document, validate_graph

SCHEMA = load_schema()

def gate(nodes, edges, status=None, **over):
    ns = [{"id": i, "type": t, "status": s} for i, t, s in nodes]
    st = [n["status"] for n in ns]
    if status is None:
        status = "fail" if "fail" in st else ("blocked" if set(st) - {"pass"} else "pass")
    d = {"schema_version": "v1.0.0", "governance_version": "v1.0.0",
         "decision_timestamp": "2026-12-08T11:00:00Z", "status": status, "nodes": ns,
         "edges": [{"source": a, "target": b, "relationship": r} for a, b, r in edges],
         "validation_summary": {"total_nodes": len(ns), "total_edges": len(edges),
                                "passed_nodes": st.count("pass"), "failed_nodes": st.count("fail")}}
    d.update(over)
    return d

OK = gate([("p", "policy", "pass"), ("c", "check", "pass"), ("c2", "check", "pass"),
           ("a", "artifact", "pass"), ("ap", "approval", "pass")],
          [("c", "c2", "depends_on"), ("c", "a", "produces"), ("ap", "a", "approves"), ("p", "c", "enforces")])

def test_valid_document_passes_schema_and_graph():
    validate_document(OK, SCHEMA)

def test_legitimate_failing_gate_is_valid():
    # the second draft rejected this: a failed check with a dependent that is honestly blocked
    validate_document(gate([("c", "check", "blocked"), ("d", "check", "fail")], [("c", "d", "depends_on")]), SCHEMA)

@pytest.mark.parametrize("nodes,edges,msg", [
    ([("x", "check", "pass"), ("x", "check", "pass")], [], "Duplicate node id"),
    ([("x", "check", "pass")], [("x", "y", "depends_on")], "Unknown target node"),
    ([("x", "check", "pass")], [("x", "x", "depends_on")], "self-link"),
    ([("x", "check", "pass"), ("y", "check", "pass"), ("z", "check", "pass")],
     [("x", "y", "depends_on"), ("y", "z", "depends_on"), ("z", "x", "depends_on")], "x -> y -> z -> x"),
    ([("c", "check", "pass"), ("p", "policy", "pass")], [("c", "p", "approves")], "source must be an approval"),
    ([("ap", "approval", "pass"), ("p", "policy", "pass")], [("ap", "p", "approves")], "cannot target policy"),
    ([("p", "policy", "pass"), ("c", "check", "pass")], [("p", "c", "depends_on")], "cannot depend_on"),
    ([("a", "artifact", "pass"), ("b", "artifact", "pass")], [("a", "b", "produces")], "only check"),
    ([("c", "check", "pass"), ("d", "approval", "pass")], [("c", "d", "produces")], "must target an artifact"),
    ([("c", "check", "pass"), ("d", "check", "pass")], [("c", "d", "enforces")], "must be a policy"),
    ([("c", "check", "pass"), ("d", "check", "fail")], [("c", "d", "depends_on")], "reports pass but depends on d"),
])
def test_each_graph_rule_rejects(nodes, edges, msg):
    with pytest.raises(ValidationError, match=msg):
        validate_graph(gate(nodes, edges))

def test_summary_mismatch():
    d = gate([("c", "check", "pass")], []); d["validation_summary"]["passed_nodes"] = 0
    with pytest.raises(ValidationError, match="passed_nodes mismatch"):
        validate_graph(d)

def test_status_contradiction():
    with pytest.raises(ValidationError, match="contradicts"):
        validate_graph(gate([("c", "check", "fail")], [], status="pass"))

@pytest.mark.parametrize("ts", ["not-a-date", "2026-12-08T11:00:00"])
def test_bad_timestamp(ts):
    with pytest.raises(ValidationError, match="decision_timestamp"):
        validate_graph(gate([("c", "check", "pass")], [], decision_timestamp=ts))

@pytest.mark.parametrize("mutate,where", [
    (lambda d: d["edges"].append({"source": "c", "target": "c2", "relationship": "owns"}), "edges.4.relationship"),
    (lambda d: d.update(schema_version="1.0"), "schema_version"),
    (lambda d: d.update(extra=1), "<root>"),
    (lambda d: d["nodes"][0].update(colour="red"), "nodes.0"),
])
def test_schema_layer(mutate, where):
    d = json.loads(json.dumps(OK)); mutate(d)
    with pytest.raises(ValidationError, match=where.replace(".", r"\.")):
        validate_document(d, SCHEMA)

def test_deep_chain_has_no_recursion_limit():
    n = 5000
    validate_graph(gate([(str(i), "check", "pass") for i in range(n)],
                        [(str(i), str(i + 1), "depends_on") for i in range(n - 1)]))

def test_diamond_is_not_a_cycle():
    validate_graph(gate([(k, "check", "pass") for k in "abcd"],
                        [("a", "b", "depends_on"), ("a", "c", "depends_on"),
                         ("b", "d", "depends_on"), ("c", "d", "depends_on")]))
