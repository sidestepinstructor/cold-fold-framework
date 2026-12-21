"""Core value types used by Cold Fold verification."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class CodexState:
    """Represent a named point in the verification state space."""

    name: str
    coordinate: Tuple[float, float]


@dataclass(frozen=True)
class OriginOperator:
    """Describe an operator applied during origin-math verification."""

    name: str
