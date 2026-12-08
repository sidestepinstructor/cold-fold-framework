"""Merge-gate result validation: schema, referential integrity, graph integrity, governance rules."""
import json
from importlib.resources import files

from .validator import ValidationError, validate_document, validate_graph, validate_schema


def load_schema():
    """The bundled Draft 2020-12 schema for merge-gate result documents."""
    return json.loads(files(__package__).joinpath("merge_gate_result.schema.json").read_text(encoding="utf-8"))


__all__ = ["ValidationError", "load_schema", "validate_document", "validate_graph", "validate_schema"]
