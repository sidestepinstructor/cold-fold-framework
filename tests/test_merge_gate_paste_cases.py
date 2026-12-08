import pytest

from merge_gate.validator import (
    ValidationError,
    validate_graph,
)

def test_duplicate_node_ids():

    doc = {
        "nodes": [
            {
                "id": "A",
                "type": "check",
                "status": "pass"
            },
            {
                "id": "A",
                "type": "artifact",
                "status": "pass"
            }
        ],
        "edges": [],
        "validation_summary": {
            "total_nodes": 2,
            "total_edges": 0,
            "passed_nodes": 2,
            "failed_nodes": 0
        }
    }

    with pytest.raises(
        ValidationError,
        match="Duplicate node id",
    ):
        validate_graph(doc)

def test_unknown_edge_endpoint():

    doc = {
        "nodes": [
            {
                "id": "A",
                "type": "check",
                "status": "pass"
            }
        ],
        "edges": [
            {
                "source": "A",
                "target": "B",
                "relationship": "depends_on"
            }
        ],
        "validation_summary": {
            "total_nodes": 1,
            "total_edges": 1,
            "passed_nodes": 1,
            "failed_nodes": 0
        }
    }

    with pytest.raises(
        ValidationError,
        match="Unknown target node",
    ):
        validate_graph(doc)

def test_cycle_detection():

    doc = {
        "nodes": [
            {
                "id": "A",
                "type": "check",
                "status": "pass"
            },
            {
                "id": "B",
                "type": "check",
                "status": "pass"
            }
        ],
        "edges": [
            {
                "source": "A",
                "target": "B",
                "relationship": "depends_on"
            },
            {
                "source": "B",
                "target": "A",
                "relationship": "depends_on"
            }
        ],
        "validation_summary": {
            "total_nodes": 2,
            "total_edges": 2,
            "passed_nodes": 2,
            "failed_nodes": 0
        }
    }

    with pytest.raises(
        ValidationError,
        match="Dependency cycle",
    ):
        validate_graph(doc)

def test_invalid_approval_source():

    doc = {
        "nodes": [
            {
                "id": "check1",
                "type": "check",
                "status": "pass"
            },
            {
                "id": "check2",
                "type": "check",
                "status": "pass"
            }
        ],
        "edges": [
            {
                "source": "check1",
                "target": "check2",
                "relationship": "approves"
            }
        ],
        "validation_summary": {
            "total_nodes": 2,
            "total_edges": 1,
            "passed_nodes": 2,
            "failed_nodes": 0
        }
    }

    with pytest.raises(
        ValidationError,
        match="approval node",
    ):
        validate_graph(doc)

def test_invalid_produces_target():

    doc = {
        "nodes": [
            {
                "id": "check1",
                "type": "check",
                "status": "pass"
            },
            {
                "id": "approval1",
                "type": "approval",
                "status": "pass"
            }
        ],
        "edges": [
            {
                "source": "check1",
                "target": "approval1",
                "relationship": "produces"
            }
        ],
        "validation_summary": {
            "total_nodes": 2,
            "total_edges": 1,
            "passed_nodes": 2,
            "failed_nodes": 0
        }
    }

    with pytest.raises(
        ValidationError,
        match="artifact",
    ):
        validate_graph(doc)
