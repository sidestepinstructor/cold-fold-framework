# Operator bridge — EIN / DYN / PHX → controlled perturbations

Drives the plate pipeline from the operator layer instead of raw state tweaks.
Lives at `cold-fold-origin/cold_fold_engine/operator_bridge.py`; menu options
**7** and **8**.

```
python -m cold_fold_engine.operator_bridge --list
python -m cold_fold_engine.operator_bridge --scenario pump --verbose
```

```python
from cold_fold_engine.operator_bridge import OperatorBridge, call
result = OperatorBridge().drive(call("DYN", 3))
result.reached     # {'band': 8, 'band_id': 'HA-8', 'echo': 7, ...}
result.digest      # reproducible
```

## The one design constraint

`PERTURBATION_KINDS` is `("tension", "unseal", "reset")`, and nothing outside a
plate may write `band` or `echo`. That invariant is what makes the trace digest
meaningful, so **the bridge adds no new perturbation kinds**. It plans a
schedule of legal nudges and reports what the run actually reached.

| Operator | Plate | Moves | Gate enforced by the plate |
|---|---|---|---|
| `DYN` | 4 VacuumDynamo | echo | `band ≥ 3`, `tension ≥ 2` per band |
| `EIN` | 71 StarGenesis | band | `band ≥ 5`, `echo ≥ 3` (canonical) |
| `PHX` | 72 GalaxyGenesis | band | `band ≥ 6`; reopen releases the HA-7 seal |

Magnitudes are relative to the **baseline run** (the unperturbed pipeline,
which ends at HA-8 with echo 4), not to a fresh `EngineState`. `DYN(3)` means
three echo bands beyond baseline, i.e. echo 7.

## Scenarios

| Name | Calls | Reaches |
|---|---|---|
| `climb` | EIN, PHX | HA-8, echo 4, sealed |
| `pump` | DYN×3 | HA-8, echo 7 (hepta) |
| `saturate` | DYN×99 | HA-8, echo 9 (nona) — clipped at saturation |
| `reopen` | EIN, PHX, PHX(reopen) | HA-8, echo 4, resealed after reopen |
| `canonical` | EIN | HA-8, echo 4 |

## Three bugs the tests caught before this shipped

Each was found by a failing test, not by reading the code.

**1. Tension banked at step 0 is discarded.** `OriginNucleus.apply()` reseeds
the substrate with `tension=0`, so an injection at step 0 never reaches the
dynamo. The first planner banked there; `DYN(3)` produced exactly the same
echo as `DYN(0)`. Tension is now banked at the dynamo's own slot (step 4),
after Origin has run — and Origin blocks on later passes, so it persists.
Regression: `test_tension_is_not_banked_where_origin_would_discard_it`,
`test_banked_tension_actually_changes_what_the_run_reaches`.

**2. The run seals and halts, so tension alone buys nothing.** The pipeline
seals at HA-8 around step 17 and stops. Extra echo needs extra dynamo passes,
and a pass past the seal has to be bought with an `unseal`. The planner is now
closed-loop: it simulates the schedule as it builds it and adds reopens until
the target is met or no further progress is possible, capped at
`MAX_REOPENS = 24`.

**3. The cap guard was measuring the wrong moment.** The governor checks banked
tension *before* a plate runs; the first guard compared the highest tension in
a recorded *post-plate* state. The dynamo spends its input in the same step it
lands (`gain = tension // RATE`, tension → remainder), so the recorded peak can
sit far below what the governor saw. `within_cap` is now decided by replaying
the schedule under the real cap and asking whether the engine's own governor
tripped — no reimplementation of the rule. `peak_tension` remains as a
diagnostic and is explicitly documented as not the gate.
Regression: `test_within_cap_is_decided_by_the_governor_not_by_peak_tension`.

## A safety property worth stating

The operator layer **cannot trip the default governor**. `DYN` clips at echo
saturation, so the most tension any plan can request is
`(9 − 1) × 2 = 16`, against a cap of 64. The guard therefore only engages on an
engine configured with a lower cap, which is how the tests exercise it:
`OperatorBridge(tension_cap=1).drive(call("DYN", 3))` raises `CapExceeded`, and
`force=True` runs it anyway and reports `tripped=True` with a `FAILED` record.

## Tests

`63 passed` — the package's original 41, plus 22 for the bridge. Nothing in the
existing engine was modified; the bridge is two added files
(`cold_fold_engine/operator_bridge.py`, `tests/test_operator_bridge.py`).
