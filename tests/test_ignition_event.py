"""Ignition, capture and accretion are one event, fed by the Cold Fold.

These tests check that the code follows the codex's own rules.
They do not test the physics.
"""

from fractions import Fraction

import pytest

from integrated_pipeline import (
    BrokenChainError,
    IntegratedCosmologicalPipeline,
    merge_baryon_parts,
    split_baryon_total,
)

EVENT = {
    "accretion", "capture", "ignition", "em_flow",
    "positive_plate", "negative_plate", "replication",
}


def before_event():
    pipeline = IntegratedCosmologicalPipeline()
    pipeline.stage_1_cold_fold()
    pipeline.stage_2_vacuum_dynamo()
    pipeline.stage_3_nucleus_formation()
    return pipeline


def test_event_happens_all_at_once():
    pipeline = before_event()
    assert not EVENT & pipeline.available
    result = pipeline.stage_4_ignition_event()
    assert EVENT <= pipeline.available
    assert set(result["provides"]) == EVENT


def test_no_secretion_no_accretion():
    pipeline = before_event()
    pipeline.available.discard("secretion")
    with pytest.raises(BrokenChainError, match="secretion"):
        pipeline.stage_4_ignition_event()
    assert not EVENT & pipeline.available
    assert len(pipeline.stages) == 3


@pytest.mark.parametrize("stage", [
    "stage_2_vacuum_dynamo", "stage_3_nucleus_formation",
    "stage_4_ignition_event", "stage_5_dragon_engine",
    "stage_6_diproton_split", "stage_7_recycle", "stage_8_invariant",
])
def test_nothing_runs_without_the_cold_fold(stage):
    with pytest.raises(BrokenChainError):
        getattr(IntegratedCosmologicalPipeline(), stage)()


def test_full_run_is_in_order_and_repeatable():
    pipeline = IntegratedCosmologicalPipeline()
    for _ in range(2):
        stages = pipeline.run_complete_pipeline()
        assert [s["stage"] for s in stages] == list(range(1, 9))
    assert pipeline.checks()["chain_complete"]


def test_each_split_shares_one_baryon_number():
    cycles = IntegratedCosmologicalPipeline().run_complete_pipeline()[6]["cycles"]
    assert [c["nuclei"] for c in cycles] == [1, 2, 4, 8]
    assert [c["B_each"] for c in cycles] == ["1", "1/2", "1/4", "1/8"]
    assert [c["B_total"] for c in cycles] == [1, 1, 1, 1]


def test_default_run_passes_every_check():
    pipeline = IntegratedCosmologicalPipeline()
    pipeline.run_complete_pipeline()
    assert all(pipeline.checks().values())


def test_forward_single_event_carries_unity_into_accretion():
    pipeline = before_event()
    event = pipeline.stage_4_ignition_event()
    assert {"ignition", "capture", "accretion"} <= set(event["provides"])
    assert "1" == str(merge_baryon_parts(split_baryon_total(1)))


def test_backward_accretion_reduces_exactly_to_cold_fold_unity():
    total = Fraction(1)
    for _ in range(8):
        total = merge_baryon_parts(split_baryon_total(total))
    assert total == 1


def test_inverted_split_merge_round_trip_is_identity():
    for total in (Fraction(1), Fraction(1, 2), Fraction(1, 8), Fraction(7, 12)):
        parts = split_baryon_total(total, branches=3)
        assert merge_baryon_parts(parts) == total


def test_forward_backward_inverted_parts_form_one_conserved_cycle():
    pipeline = IntegratedCosmologicalPipeline()
    stages = pipeline.run_complete_pipeline()
    event = stages[3]
    recycle = stages[6]

    assert {"ignition", "capture", "accretion"} <= set(event["provides"])
    assert all(
        Fraction(cycle["nuclei"]) * Fraction(cycle["B_each"])
        == Fraction(cycle["B_total"]) == 1
        for cycle in recycle["cycles"]
    )
    for cycle in recycle["cycles"]:
        shares = split_baryon_total(cycle["B_total"], cycle["nuclei"])
        assert merge_baryon_parts(shares) == 1
    assert all(pipeline.checks().values())


@pytest.mark.parametrize("field, wrong", [("B_total", 2), ("B_each", "1")])
def test_baryon_check_catches_wrong_numbers(field, wrong):
    pipeline = IntegratedCosmologicalPipeline()
    pipeline.run_complete_pipeline()[6]["cycles"][-1][field] = wrong
    assert not pipeline.checks()["baryon_number_conserved"]


@pytest.mark.parametrize("passed", [True, False])
def test_verified_is_printed_only_when_checks_pass(monkeypatch, capsys, passed):
    pipeline = IntegratedCosmologicalPipeline(verbose=True)
    monkeypatch.setattr(pipeline, "checks", lambda: {"example": passed})
    pipeline.run_complete_pipeline()
    assert ("CYCLE VERIFIED" in capsys.readouterr().out) is passed
