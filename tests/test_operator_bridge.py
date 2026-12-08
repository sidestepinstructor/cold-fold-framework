"""Tests for the operator bridge.

The bridge's contract is that it drives the pipeline using only the three legal
perturbation kinds, never writing band or echo directly, and that it reports
what a run actually reached rather than what was requested.
"""
from __future__ import annotations

import pytest

from cold_fold_engine.operator_bridge import (
    OPERATORS, RATE, SCENARIOS, BridgePlan, CapExceeded, OperatorBridge,
    OperatorCall, call,
)
from cold_fold_engine.runtime import PERTURBATION_KINDS
from cold_fold_engine.state import CANON_THRESHOLD, ECHO_BANDS, EngineState, Status


# ------------------------------------------------------------ legality
def test_bridge_emits_only_legal_perturbation_kinds():
    """The engine's invariant: nothing outside a plate writes band or echo."""
    bridge = OperatorBridge()
    for name, calls in SCENARIOS.items():
        plan = bridge.plan(*calls)
        for p in plan.perturbations:
            assert p.kind in PERTURBATION_KINDS, (name, p.kind)


def test_unknown_operator_is_rejected():
    with pytest.raises(ValueError, match="unknown operator"):
        call("XXX")


def test_reopen_is_a_phoenix_operation():
    with pytest.raises(ValueError, match="reopen"):
        OperatorCall(code="DYN", reopen=True)


def test_negative_magnitude_rejected():
    with pytest.raises(ValueError, match="magnitude"):
        call("DYN", -1)


# ------------------------------------------------------------ planning
def test_dyn_costs_rate_tension_per_echo_band():
    plan = OperatorBridge().plan(call("DYN", 3))
    total = sum(p.magnitude for p in plan.perturbations if p.kind == "tension")
    assert total == 3 * RATE


def test_dyn_clips_at_echo_saturation_instead_of_overspending():
    """Magnitudes are relative to the baseline run, not to a fresh EngineState."""
    bridge = OperatorBridge()
    base = bridge.baseline().echo
    plan = bridge.plan(call("DYN", 99))
    total = sum(p.magnitude for p in plan.perturbations if p.kind == "tension")
    assert total == (ECHO_BANDS[-1] - base) * RATE
    assert any("clipped" in n for n in plan.notes)


def test_ein_spends_nothing_when_the_baseline_is_already_canonical():
    """The baseline run reaches a canonical echo band on its own, so EIN's gate
    is already open and the bridge correctly requests no tension."""
    bridge = OperatorBridge()
    assert bridge.baseline().echo >= CANON_THRESHOLD
    plan = bridge.plan(call("EIN"))
    assert sum(p.magnitude for p in plan.perturbations if p.kind == "tension") == 0
    assert any("already canonical" in n for n in plan.notes)


def test_ein_does_spend_when_the_gate_is_shut():
    """From a sub-canonical state the same call must pay to open the gate."""
    bridge = OperatorBridge()
    shut = EngineState(band=3, echo=1)
    tension, bands, note = bridge._tension_for(call("EIN"), shut.echo)
    assert tension == (CANON_THRESHOLD - shut.echo) * RATE and bands > 0


def test_reopen_emits_an_unseal_not_a_tension_write():
    plan = OperatorBridge().plan(call("PHX", at=5, reopen=True))
    assert [p.kind for p in plan.perturbations] == ["unseal"]


# ------------------------------------------------------------ driving
def test_climb_reaches_the_apex_and_seals():
    result = OperatorBridge().drive(*SCENARIOS["climb"])
    assert result.reached["sealed"] is True
    assert result.reached["band"] == 8
    assert not result.tripped


def test_dyn_raises_the_echo_band_it_paid_for():
    """Tension alone buys nothing once the run seals; the planner must also
    schedule reopens to buy dynamo passes. Regression for that flaw."""
    bridge = OperatorBridge()
    base = bridge.baseline().echo
    pumped = bridge.drive(call("DYN", 3)).reached["echo"]
    assert pumped == base + 3, f"baseline {base}, reached {pumped}"


def test_tension_without_reopens_would_buy_nothing():
    """Why the planner exists: the naive schedule is a no-op."""
    from cold_fold_engine.runtime import CosmogenicEngine, Perturbation, Runtime
    naive = Runtime(perturbations=(Perturbation(0, "tension", 3 * RATE),)).run(120)
    assert naive.records[-1].state.echo == OperatorBridge().baseline().echo


def test_bridge_is_deterministic():
    a = OperatorBridge().drive(*SCENARIOS["climb"])
    b = OperatorBridge().drive(*SCENARIOS["climb"])
    assert a.digest == b.digest


# ------------------------------------------------------------ the guard
def test_operator_layer_cannot_trip_the_default_governor():
    """A safety property, not an accident: DYN clips at echo saturation, so no
    operator plan can bank more than (9-1)*RATE tension against a cap of 64."""
    from cold_fold_engine.operator_bridge import MAX_OPERATOR_TENSION
    bridge = OperatorBridge()
    assert MAX_OPERATOR_TENSION < bridge.cap
    plan = bridge.plan(*SCENARIOS["saturate"])
    assert plan.peak_tension <= MAX_OPERATOR_TENSION
    assert plan.within_cap


def test_guard_refuses_a_plan_that_would_trip_a_lowered_cap():
    bridge = OperatorBridge(tension_cap=1)
    plan = bridge.plan(call("DYN", 3))
    assert not plan.within_cap and plan.trips_governor
    with pytest.raises(CapExceeded):
        bridge.drive(call("DYN", 3))


def test_forced_run_past_a_lowered_cap_trips_and_reports_it():
    result = OperatorBridge(tension_cap=1).drive(call("DYN", 3), force=True)
    assert result.tripped
    assert result.statuses.get(Status.FAILED.name, 0) >= 1


def test_within_cap_plan_has_positive_headroom():
    plan = OperatorBridge().plan(*SCENARIOS["climb"])
    assert plan.within_cap and plan.headroom > 0


# ------------------------------------------------------------ bookkeeping
def test_every_operator_binds_to_a_real_pipeline_plate():
    from cold_fold_engine.runtime import CosmogenicEngine
    numbers = {p.number for p in CosmogenicEngine().pipeline}
    for op in OPERATORS.values():
        assert op.plate in numbers, f"{op.code} -> plate {op.plate}"


def test_plan_serialises():
    plan = OperatorBridge().plan(*SCENARIOS["climb"])
    d = plan.to_dict()
    assert d["cap"] == plan.cap and len(d["perturbations"]) == len(plan.perturbations)


def test_tension_is_not_banked_where_origin_would_discard_it():
    """OriginNucleus.apply() reseeds with tension=0, so a step-0 injection is
    silently thrown away. Regression for that bug."""
    plan = OperatorBridge().plan(call("DYN", 3))
    tension = [p for p in plan.perturbations if p.kind == "tension"]
    assert tension, "expected the plan to bank tension"
    assert all(p.step > 0 for p in tension), [p.step for p in tension]


def test_banked_tension_actually_changes_what_the_run_reaches():
    """If the injection were discarded, dropping it would change nothing."""
    from cold_fold_engine.runtime import CosmogenicEngine, Runtime
    bridge = OperatorBridge()
    plan = bridge.plan(call("DYN", 3))
    without = tuple(p for p in plan.perturbations if p.kind != "tension")
    full = Runtime(perturbations=plan.perturbations,
                   engine=CosmogenicEngine()).run(plan.min_steps)
    less = Runtime(perturbations=without, engine=CosmogenicEngine()).run(plan.min_steps)
    assert full.records[-1].state.echo > less.records[-1].state.echo


def test_within_cap_is_decided_by_the_governor_not_by_peak_tension():
    """The governor checks banked tension before a plate runs; peak_tension is
    the post-plate view. The gate must follow the governor."""
    for cap in (64, 1):
        plan = OperatorBridge(tension_cap=cap).plan(call("DYN", 3))
        assert plan.within_cap is (not plan.trips_governor)
