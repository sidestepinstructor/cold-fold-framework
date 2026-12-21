"""Invariant verification helpers for Cold Fold states."""

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from .primitives import CodexState, OriginOperator


@dataclass(frozen=True)
class VerificationResult:
    """Result of a fold-invariant verification run."""

    passed: bool
    details: Mapping[str, object]


def verify_fold_invariants(
    states: Sequence[CodexState] | Iterable[CodexState],
    operator: OriginOperator,
) -> VerificationResult:
    """Verify basic invariants for a collection of Cold Fold states."""
    if not isinstance(operator, OriginOperator):
        raise TypeError("operator must be an OriginOperator")

    state_list = list(states)
    valid_coordinates = all(
        len(state.coordinate) == 2
        and all(isinstance(value, (int, float)) for value in state.coordinate)
        for state in state_list
    )

    invariants_ok = valid_coordinates
    details = {
        "invariants_ok": invariants_ok,
        "num_states": len(state_list),
        "operator": operator.name,
    }
    return VerificationResult(passed=invariants_ok, details=details)
