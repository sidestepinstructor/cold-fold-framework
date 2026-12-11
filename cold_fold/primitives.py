"""Core value types used by Cold Fold verification."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class CodexState:
    """Represent a named point in the verification state space.

    Args:
        name: Stable identifier for the state.
        coordinate: Two-dimensional coordinate used by invariant checks.
    """

    name: str
    coordinate: Tuple[float, float]


@dataclass(frozen=True)
class OriginOperator:
    """Describe an operator applied during origin-math verification.

    Args:
        name: Human-readable operator name.
    """

    name: str
