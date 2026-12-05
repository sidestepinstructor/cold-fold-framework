"""Invariant verification helpers for Cold Fold states."""

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from .primitives import CodexState, OriginOperator


@dataclass(frozen=True)
class VerificationResult:
    """Result of a fold-invariant verification run.

    Attributes:
        passed: Whether all invariant checks succeeded.
        details: Machine-readable values describing the verification.
    """

    passed: bool
    details: Mapping[str, object]


def verify_fold_invariants(
    states: Sequence[CodexState] | Iterable[CodexState],
    operator: OriginOperator,
) -> VerificationResult:
    """Verify basic identity invariants for a collection of Codex states.

    Args:
        states: States to validate. Every state must have a two-dimensional
            coordinate; operators are accepted by name for traceability.
        operator: Origin operator associated with the verification.

    Returns:
        VerificationResult: The pass/fail result and invariant details.

    Raises:
        TypeError: If a state does not contain a valid two-dimensional
            coordinate or the operator is not an OriginOperator.
    """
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
