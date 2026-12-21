"""Cold Fold Framework core package."""

from .primitives import CodexState, OriginOperator
from .verification import VerificationResult, verify_fold_invariants

__all__ = [
    "CodexState",
    "OriginOperator",
    "VerificationResult",
    "verify_fold_invariants",
]
