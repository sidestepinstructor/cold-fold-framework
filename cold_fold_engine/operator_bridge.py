"""Operator bridge — drive the plate pipeline from EIN / DYN / PHX cycles.

The engine exposes exactly three legal external nudges
(`PERTURBATION_KINDS = ("tension", "unseal", "reset")`) and deliberately does
not let anything outside a plate write `band` or `echo`. That invariant is what
makes the trace digest meaningful, so this bridge does **not** add new
perturbation kinds. Instead it plans a schedule of legal nudges that drives the
pipeline to an operator-level intent, and reports what the run actually
reached.

    from cold_fold_engine.operator_bridge import OperatorBridge, call

    bridge = OperatorBridge()
    result = bridge.drive(call("DYN", 2), call("EIN"), call("PHX"))
    result.reached      # {"band": ..., "echo": ..., "sealed": ...}
    result.digest       # reproducible

CLI:

    python -m cold_fold_engine.operator_bridge --scenario climb --verbose
    python -m cold_fold_engine.operator_bridge --list
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field, replace
from typing import Iterable, Sequence

from .runtime import CosmogenicEngine, Perturbation, Runtime
from .state import CANON_THRESHOLD, ECHO_BANDS, MAX_BAND, EngineState, Status, Trace
from .vacuum_dynamo import VacuumDynamo

#: tension consumed by the dynamo per echo band gained
RATE: int = VacuumDynamo.RATE

#: pipeline length, used to convert plate slots into step indices
_PIPELINE_LEN = len(CosmogenicEngine().pipeline)

#: Step index of the dynamo within one pass. Tension MUST NOT be banked at
#: step 0: OriginNucleus.apply() reseeds the substrate with `tension=0`, so an
#: injection there is discarded before any plate can spend it. Origin blocks on
#: later passes ("origin runs only from HA-0"), so a post-Origin injection
#: persists and accumulates as intended.
_DYNAMO_SLOT = next(i for i, p in enumerate(CosmogenicEngine().pipeline)
                    if p.label == "VacuumDynamo")


# ---------------------------------------------------------------- operators
@dataclass(frozen=True)
class Operator:
    """One operator-layer cycle, bound to the plate it actually drives."""

    code: str
    name: str
    plate: int
    channel: str            # the state field the operator ultimately moves
    gate: str               # the precondition the plate enforces


OPERATORS: dict[str, Operator] = {
    "DYN": Operator("DYN", "Dynamo", 4, "echo",
                    f"band >= 3 and tension >= {RATE} per band"),
    "EIN": Operator("EIN", "Einstein", 71, "band",
                    f"band >= 5 and echo >= {CANON_THRESHOLD} (canonical)"),
    "PHX": Operator("PHX", "Phoenix", 72, "band",
                    "band >= 6; reopen releases a seal at HA-7"),
}


@dataclass(frozen=True)
class OperatorCall:
    """A request on the operator layer, not a state write."""

    code: str
    magnitude: int = 1
    at: int = 0
    reopen: bool = False

    def __post_init__(self) -> None:
        if self.code not in OPERATORS:
            raise ValueError(f"unknown operator {self.code!r}; "
                             f"expected one of {sorted(OPERATORS)}")
        if self.magnitude < 0:
            raise ValueError(f"magnitude must be non-negative, got {self.magnitude}")
        if self.at < 0:
            raise ValueError(f"at must be non-negative, got {self.at}")
        if self.reopen and self.code != "PHX":
            raise ValueError("reopen is a PHX operation (it releases the crown seal)")

    @property
    def operator(self) -> Operator:
        return OPERATORS[self.code]


def call(code: str, magnitude: int = 1, at: int = 0, reopen: bool = False) -> OperatorCall:
    """Terse constructor: call("DYN", 2)."""
    return OperatorCall(code=code.upper(), magnitude=magnitude, at=at, reopen=reopen)


# ------------------------------------------------------------------- results
@dataclass(frozen=True)
class BridgePlan:
    """A schedule of legal perturbations, with its cap analysis."""

    calls: tuple[OperatorCall, ...]
    perturbations: tuple[Perturbation, ...]
    min_steps: int
    peak_tension: int
    cap: int
    notes: tuple[str, ...] = ()
    trips_governor: bool = False

    @property
    def within_cap(self) -> bool:
        """Decided by the engine's own governor, not by a reimplementation.

        The governor checks banked tension *before* a plate runs, while
        `peak_tension` is the highest tension observed in a recorded
        (post-plate) state. Those differ whenever a plate spends what was
        injected in the same step — the dynamo always does — so
        `peak_tension` is a diagnostic only and must not gate the run.
        """
        return not self.trips_governor

    @property
    def headroom(self) -> int:
        return self.cap - self.peak_tension

    def to_dict(self) -> dict:
        return {"calls": [c.__dict__ for c in self.calls],
                "perturbations": [p.to_dict() for p in self.perturbations],
                "min_steps": self.min_steps, "peak_tension": self.peak_tension,
                "cap": self.cap, "within_cap": self.within_cap,
                "trips_governor": self.trips_governor,
                "headroom": self.headroom, "notes": list(self.notes)}


@dataclass(frozen=True)
class BridgeResult:
    """What the run actually did — not what the plan hoped for."""

    plan: BridgePlan
    trace: Trace
    digest: str
    statuses: dict[str, int]
    final: EngineState
    reached: dict
    tripped: bool

    def to_dict(self) -> dict:
        return {"plan": self.plan.to_dict(), "digest": self.digest,
                "statuses": dict(self.statuses), "reached": dict(self.reached),
                "tripped": self.tripped, "final": self.final.to_dict()}


class CapExceeded(RuntimeError):
    """Raised when a plan would trip the governor and force was not set."""


# -------------------------------------------------------------------- bridge
class OperatorBridge:
    """Translate operator calls into a legal perturbation schedule."""

    def __init__(self, engine: CosmogenicEngine | None = None,
                 tension_cap: int | None = None) -> None:
        self.engine = engine if engine is not None else CosmogenicEngine(
            tension_cap=tension_cap)
        self.cap = self.engine.tension_cap

    # -- planning ----------------------------------------------------------
    def _tension_for(self, c: OperatorCall, echo_now: int) -> tuple[int, int, str]:
        """Return (tension to inject, echo bands requested, note)."""
        if c.code == "DYN":
            want = min(c.magnitude, ECHO_BANDS[-1] - echo_now)
            if want < c.magnitude:
                note = (f"DYN {c.magnitude} clipped to {want}: echo saturates "
                        f"at {ECHO_BANDS[-1]}")
            else:
                note = f"DYN {want}: {want * RATE} tension -> {want} echo band(s)"
            return want * RATE, want, note
        if c.reopen:
            return 0, 0, "PHX reopen: seal released at HA-7"
        # EIN and PHX both require a canonical echo band before their gate opens
        need = max(0, CANON_THRESHOLD - echo_now)
        note = (f"{c.code}: echo already canonical, no tension needed" if need == 0
                else f"{c.code}: {need} band(s) short of canonical; "
                     f"injecting {need * RATE} tension")
        return need * RATE, need, note

    #: a run seals at the apex and halts, so tension alone buys nothing once the
    #: seal lands. Each extra echo band needs a dynamo pass, and a pass past the
    #: seal has to be bought with an `unseal`. Bounded to keep planning finite.
    MAX_REOPENS = 24

    def baseline(self) -> EngineState:
        """Where an unperturbed run ends. Operator magnitudes are relative to this."""
        probe = Runtime(engine=CosmogenicEngine(tension_cap=self.cap))
        trace = probe.run(max_steps=_PIPELINE_LEN * 4)
        return trace.records[-1].state if trace.records else EngineState()

    def plan(self, *calls: OperatorCall) -> BridgePlan:
        """Fold operator calls into a schedule of legal perturbations.

        Closed-loop: the schedule is simulated as it is built, and reopens are
        added until the requested echo target is actually reached or no further
        progress is possible. Nothing is assumed about the pipeline's timing.
        """
        calls = tuple(calls)
        notes: list[str] = []
        base = self.baseline()
        perts: list[Perturbation] = []

        # explicit reopen requests pass through untouched
        target_echo = base.echo
        for c in calls:
            if c.reopen:
                perts.append(Perturbation(step=c.at, kind="unseal"))
                notes.append(f"PHX reopen at step {c.at}: seal released at HA-7")
                continue
            tension, bands, note = self._tension_for(c, target_echo)
            notes.append(note)
            target_echo = min(ECHO_BANDS[-1], target_echo + bands)

        want = target_echo - base.echo
        if want > 0:
            perts.append(Perturbation(step=_DYNAMO_SLOT, kind="tension",
                                      magnitude=want * RATE))
            notes.append(f"target echo {target_echo} (baseline {base.echo}); "
                         f"{want * RATE} tension banked at step {_DYNAMO_SLOT} "
                         f"(after Origin, which would zero it at step 0)")

        # buy dynamo passes with reopens until the target is met
        reopens = 0
        reached = self._simulate(tuple(perts), reopens)
        while reached.echo < target_echo and reopens < self.MAX_REOPENS:
            reopens += 1
            probe = tuple(perts) + self._reopen_schedule(reopens)
            nxt = self._simulate(probe, reopens)
            if nxt.echo <= reached.echo and reopens > 2:
                notes.append(f"no further progress after {reopens} reopen(s); "
                             f"echo held at {nxt.echo}")
                break
            reached = nxt
        if reopens:
            perts.extend(self._reopen_schedule(reopens))
            notes.append(f"{reopens} reopen(s) scheduled to buy dynamo passes "
                         f"past the seal; echo reached {reached.echo}")
        if reached.echo < target_echo:
            notes.append(f"REQUESTED echo {target_echo}, ACHIEVABLE {reached.echo}")

        perts = sorted(perts, key=lambda p: (p.step, p.kind))
        trips, peak, steps = self._probe(tuple(perts), reopens)
        if trips:
            notes.append(f"governor would trip: banked tension exceeds cap {self.cap}")
        return BridgePlan(calls=calls, perturbations=tuple(perts),
                          min_steps=steps, peak_tension=peak, cap=self.cap,
                          notes=tuple(notes), trips_governor=trips)

    def _reopen_schedule(self, n: int) -> tuple[Perturbation, ...]:
        """n reopens, spaced one full pipeline pass apart after the first seal."""
        first = _PIPELINE_LEN * 2 + 2
        return tuple(Perturbation(step=first + i * _PIPELINE_LEN, kind="unseal")
                     for i in range(n))

    def _horizon(self, reopens: int) -> int:
        return _PIPELINE_LEN * (reopens + 4)

    def _simulate(self, perts: tuple[Perturbation, ...], reopens: int) -> EngineState:
        probe = Runtime(perturbations=perts,
                        engine=CosmogenicEngine(tension_cap=10 ** 9))
        trace = probe.run(max_steps=self._horizon(reopens))
        return trace.records[-1].state if trace.records else EngineState()

    def _probe(self, perts: tuple[Perturbation, ...],
               reopens: int) -> tuple[bool, int, int]:
        """Replay under the REAL cap and let the engine's governor decide.

        Returns (trips_governor, observed_peak_tension, horizon).
        """
        horizon = self._horizon(reopens)
        probe = Runtime(perturbations=perts,
                        engine=CosmogenicEngine(tension_cap=self.cap))
        trace = probe.run(max_steps=horizon)
        trips = any(r.status is Status.FAILED for r in trace.records)
        peak = max((r.state.tension for r in trace.records), default=0)
        return trips, peak, horizon

    # -- driving -----------------------------------------------------------
    def drive(self, *calls: OperatorCall, max_steps: int | None = None,
              force: bool = False) -> BridgeResult:
        """Plan, guard against the governor cap, then run."""
        plan = self.plan(*calls)
        if not plan.within_cap and not force:
            raise CapExceeded(
                f"plan would trip the governor: banked tension exceeds the cap "
                f"of {plan.cap}; pass force=True to run it anyway and observe "
                f"the trip")
        steps = plan.min_steps if max_steps is None else max_steps
        rt = Runtime(perturbations=plan.perturbations, engine=self.engine)
        trace = rt.run(max_steps=steps)
        counts: dict[str, int] = {}
        for rec in trace.records:
            counts[rec.status.name] = counts.get(rec.status.name, 0) + 1
        final = trace.records[-1].state if trace.records else EngineState()
        return BridgeResult(
            plan=plan, trace=trace, digest=trace.digest(),
            statuses=counts, final=final,
            reached={"band": final.band, "band_id": final.band_id,
                     "echo": final.echo, "echo_shape": final.echo_shape,
                     "canonized": final.canonized, "sealed": final.sealed},
            tripped=any(r.status is Status.FAILED for r in trace.records))


# ----------------------------------------------------------------- scenarios
SCENARIOS: dict[str, tuple[OperatorCall, ...]] = {
    "climb":     (call("EIN"), call("PHX")),
    "pump":      (call("DYN", 3),),
    "saturate":  (call("DYN", 99),),
    "canonical": (call("EIN"),),
    "reopen":    (call("EIN"), call("PHX"), call("PHX", at=60, reopen=True)),
}

#: The operator layer cannot trip the governor: DYN clips at echo saturation,
#: so the most tension any plan can bank is (9 - 1) * RATE = 16, well under the
#: default cap of 64. The guard below therefore only engages on an engine
#: configured with a lower cap — which is exactly how the tests exercise it.
MAX_OPERATOR_TENSION: int = (ECHO_BANDS[-1] - EngineState().echo) * RATE


def run_scenario(name: str, verbose: bool = False,
                 force: bool = False) -> BridgeResult | None:
    if name not in SCENARIOS:
        raise ValueError(f"unknown scenario {name!r}; expected one of {sorted(SCENARIOS)}")
    bridge = OperatorBridge()
    calls = SCENARIOS[name]
    plan = bridge.plan(*calls)
    if verbose:
        spec = " ".join(f"{c.code}{'(reopen)' if c.reopen else f'x{c.magnitude}'}"
                        for c in calls)
        print(f"[bridge] scenario {name}: {spec}")
        for n in plan.notes:
            print(f"[bridge]   {n}")
        print(f"[bridge] peak tension {plan.peak_tension} / cap {plan.cap} "
              f"(headroom {plan.headroom}); {len(plan.perturbations)} perturbation(s)")
    if not plan.within_cap and not force:
        print(f"[bridge] REFUSED: plan would trip the governor "
              f"({plan.peak_tension} > {plan.cap}). Re-run with --force to observe it.")
        return None
    result = bridge.drive(*calls, force=True)
    if verbose:
        for rec in result.trace.records[-4:]:
            print(f"[bridge]   step {rec.index:>3} {rec.source:<22} {rec.status.name}")
    print(f"[bridge] reached {result.reached['band_id']} "
          f"echo={result.reached['echo']} ({result.reached['echo_shape']}) "
          f"sealed={result.reached['sealed']}")
    print(f"[bridge] statuses {result.statuses} tripped={result.tripped}")
    print(f"[bridge] digest {result.digest[:16]}…")
    return result


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="operator-bridge",
        description="Drive the plate pipeline from EIN/DYN/PHX operator cycles.")
    ap.add_argument("--scenario", default="climb")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--force", action="store_true",
                    help="run even if the plan would trip the tension governor")
    ap.add_argument("--list", action="store_true", help="list operators and scenarios")
    a = ap.parse_args(argv)
    if a.list:
        print("operators:")
        for op in OPERATORS.values():
            print(f"  {op.code}  plate {op.plate:<3} {op.name:<10} "
                  f"moves {op.channel:<5} gate: {op.gate}")
        print("scenarios:")
        for k, v in SCENARIOS.items():
            print(f"  {k:<10} " + " ".join(
                f"{c.code}{'(reopen)' if c.reopen else f'x{c.magnitude}'}" for c in v))
        return 0
    res = run_scenario(a.scenario, verbose=a.verbose, force=a.force)
    return 0 if (res is not None and not res.tripped) else 1


if __name__ == "__main__":
    raise SystemExit(main())
