import pytest

pytest.importorskip("cold_fold", reason="the cold_fold package is not in this repository yet")

from cold_fold.primitives import CodexState, OriginOperator  # noqa: E402
from cold_fold.verification import verify_fold_invariants  # noqa: E402

def test_verify_fold_invariants_identity():
    states = [
        CodexState("s1", (1.0, 0.0)),
        CodexState("s2", (0.5, 0.5)),
    ]
    op = OriginOperator("Identity")

    result = verify_fold_invariants(states, op)
    assert result.passed
    assert result.details["invariants_ok"] is True
    assert result.details["num_states"] == 2
