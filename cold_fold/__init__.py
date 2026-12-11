"""Public primitives and verification helpers for the Cold Fold framework."""

from .primitives import CodexState, OriginOperator
from .verification import VerificationResult, verify_fold_invariants

__all__ = [
    "CodexState",
    "OriginOperator",
    "VerificationResult",
    "verify_fold_invariants",
]
