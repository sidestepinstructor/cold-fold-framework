"""The v2.4 meta-operator tier (META_SYNTH / FLOW / RECURSE / TEMPORAL / APEX /
SEAL), implemented over the Hydrogenesi pillar.

NOT part of the 11-module listing -- added because integration.md requires apex
transitions, apex recursion, apex temporal modulation and sealing to be
mediated, and cosmogenic_engine needs something to mediate them.

What the v2.4 documents specify is orchestration MECHANICS; the substrate they
orchestrate is never defined in the supplied material. Specifically undefined:
the five apex invariants, Layers 1-12, the pillar 'The Third', the Knot, and
Terminal Law. Those appear here as explicit registries that are EMPTY, so a run
reports them as unsatisfied rather than silently passing.
"""
from __future__ import annotations
from dataclasses import dataclass, field

PILLARS = ("phoenix", "hydrogenesi", "the_third")
APEX_LAYERS = {13: "essence", 14: "apex"}

# Named in META_APEX.md ("enforces the five apex invariants") but never listed
# in any supplied document. Populate to make sealing possible.
APEX_INVARIANTS: dict = {}
UNDEFINED_REFERENCES = ("five apex invariants", "layers 1-12", "the_third",
                        "knot", "terminal_law")


@dataclass
class MetaRecurse:
    """Safe recursion envelopes: depth limit + cycle detection."""
    max_depth: int = 8
    _stack: list = field(default_factory=list)

    def envelope(self, node: str):
        if node in self._stack:
            raise RecursionError(f"cycle detected: {' -> '.join(self._stack + [node])}")
        if len(self._stack) >= self.max_depth:
            raise RecursionError(f"depth limit {self.max_depth} reached at {node}")
        self._stack.append(node)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self._stack:
            self._stack.pop()
        return False

    @property
    def depth(self) -> int:
        return len(self._stack)


@dataclass
class MetaTemporal:
    """Causal ordering. Rejects a schedule that violates a stated dependency."""
    dependencies: dict = field(default_factory=dict)

    def ordered(self, schedule) -> bool:
        pos = {s: i for i, s in enumerate(schedule)}
        for node, deps in self.dependencies.items():
            if node not in pos:
                continue
            for d in deps:
                if d in pos and pos[d] > pos[node]:
                    return False
        return True

    def violations(self, schedule):
        pos = {s: i for i, s in enumerate(schedule)}
        return [(d, node) for node, deps in self.dependencies.items()
                for d in deps if node in pos and d in pos and pos[d] > pos[node]]


@dataclass
class MetaFlow:
    """Cross-pillar routing. Apex-bound flows are delegated, not routed."""
    log: list = field(default_factory=list)

    def route(self, src: str, dst: str, payload, apex_bound: bool = False):
        if src not in PILLARS or dst not in PILLARS:
            raise ValueError(f"unknown pillar in {src} -> {dst}")
        if apex_bound:
            self.log.append((src, dst, "delegated_to_META_APEX"))
            return "delegate"
        self.log.append((src, dst, "routed"))
        return payload


@dataclass
class MetaApex:
    """Primary apex mediator. Every apex transition passes through here."""
    mediated: list = field(default_factory=list)
    invariants: dict = field(default_factory=lambda: dict(APEX_INVARIANTS))

    def mediate(self, stage: str, payload=None):
        self.mediated.append(stage)
        return {"stage": stage, "invariants_checked": len(self.invariants),
                "invariants_expected": 5,
                "complete": len(self.invariants) == 5}

    def descent_path(self):
        """Safe descent from apex back to the triad."""
        return [APEX_LAYERS[14], APEX_LAYERS[13], "triad"]


@dataclass
class MetaSynth:
    """Ordered operator chains, merged into one aggregate."""
    def synthesize(self, chain, state=None):
        out, state = {}, dict(state or {})
        for name, op in chain:
            res = op(state)
            out[name] = res
            if isinstance(res, dict):
                state.update(res)
        return out


@dataclass
class MetaSeal:
    """Terminal Law readiness. Reports honestly when preconditions are absent."""
    def readiness(self, engine_records, apex: MetaApex) -> dict:
        stages = {r["stage"]: r["status"] for r in engine_records}
        blocked = [s for s, st in stages.items() if st != "ok"]
        missing = [k for k in UNDEFINED_REFERENCES]
        return {
            "stages_total": len(stages),
            "stages_ok": sum(1 for st in stages.values() if st == "ok"),
            "stages_blocked": blocked,
            "apex_stages_mediated": list(apex.mediated),
            "apex_invariants_defined": len(apex.invariants),
            "apex_invariants_expected": 5,
            "undefined_references": missing,
            "terminal_law_ready": not blocked and len(apex.invariants) == 5 and not missing,
        }
