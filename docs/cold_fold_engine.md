# cold_fold_engine v7.1.0

A deterministic, tested state machine assembled from the Cold Fold /
Cosmogenic framework files. This is the repair pass: the structure the
original files described now exists, imports, runs, and is checked by tests.

## Scope — read this first

**This package contains no physical model.** `tension`, `band`, and `echo` are
dimensionless integer tokens that drive state transitions. They are not
energy, temperature, pressure, curvature, mass, or reactivity. Nothing here
integrates an equation of motion, and no result from this engine says
anything about the physical world.

Two module names — `relativistic` and `collapse` — are the project's own
labels, kept so existing scripts keep importing. They describe the *shape* of
a state machine (a cyclic sweep; a geometric decay), not a physical process.
The original code printed `state=E=mc^2-frame` and
`state=wavefunction-collapse` while computing neither; those strings are gone,
and the output now reports what the machine actually did.

Adding real physics means adding state variables with units, governing
equations, and conservation laws that are checked. That is a separate,
deliberate piece of work — see "If you want physics next" below.

## Install and run

No dependencies beyond the standard library. `pytest` is needed for the tests.

```bash
python runner.py organism                     # full plate pipeline
python runner.py runtime --max-steps 120      # stepped run with perturbations
python runner.py cycle --cycle collapse --tension 100 --verbose
python -m pytest tests -q                     # 41 tests
```

PowerShell launcher, equivalent to the original `coldfold.ps1`:

```powershell
.\coldfold.ps1
```

## What a run does

The substrate is 127 nodes. 127 is a Mersenne prime (2⁷−1), so it has no
divisors but 1 and itself — every attempt to split it into `echo + 1` equal
groups leaves a residue. That residue is banked as `tension`, and the stall is
*computed*, not declared. You can check it by hand.

Each pass walks the nine plates in dependency order. Pass 1 stalls, folds,
and opens one echo band, then blocks: the crest gate needs echo band 3
(`canonicalThreshold` from your `config.json`) and only band 2 is available.
Pass 2 banks a second residue, the dynamo trades it for another band, the gate
opens, and the run seals at HA-8 Apex.

```
pass 1  plate  0 Origin         ok    HA-0 -> HA-1
        plate  1 Division       ok    tension 0 -> 1, stalled
        plate  2 StalledFold    ok    HA-1 -> HA-2, folded
        plate  3 HingeBand      ok    HA-2 -> HA-3, echo 1 -> 2
        plate  4 VacuumDynamo   wait  insufficient tension: 1 < 2
        plate  5 CrestGenesis   wait  echo band 2 below canonical threshold 3
        ... 71, 72, 74          wait
pass 2  plate  1 Division       ok    tension 1 -> 2, stalled
        plate  4 VacuumDynamo   ok    tension 2 -> 0, echo 3 -> 4
        plate  5 CrestGenesis   ok    HA-4 -> HA-5
        plate 74 MasterPlate    ok    HA-7 -> HA-8, sealed
```

Five of nine plates blocking on pass 1 is the point. In the original code
every plate reported `COMPLETE` unconditionally, so this information did not
exist.

## Design

**Immutable state.** `EngineState` is a frozen dataclass; plates return new
states via `evolve()`. A plate cannot corrupt shared state, which is what
makes replay and the trace digest meaningful.

**Three real outcomes.** `COMPLETE` / `BLOCKED` / `FAILED`. `BLOCKED` means
"upstream did not deliver what I need" and leaves state untouched; `FAILED`
means "I ran and produced illegal state" and aborts the run.

**Determinism.** There is no randomness, no clock, and no I/O in any
transition. `Trace.digest()` is a SHA-256 over the trace's canonical JSON, so
"deterministic" is machine-checkable rather than asserted:

```python
>>> import cold_fold_engine as cf
>>> cf.Runtime(perturbations=cf.DEFAULT_SCENARIO).run(120).digest()[:16]
'6b7c0a54ffdc7a7c'
```

**The governor.** `CosmogenicEngine` (plate 75) halts the run when banked
tension exceeds `TENSION_CAP` (64). This is the only place the engine stops
itself, and it stops on a computed condition. `DEFAULT_SCENARIO` deliberately
drives it past the cap at step 95 so the trip path is exercised.

## Layout

```
cold_fold_framework/
├── cold_fold_engine/
│   ├── state.py              EngineState, Status, StepRecord, Trace, constants
│   ├── plate.py              Plate contract: check / apply / verify
│   ├── origin.py             plate 0   OriginNucleus
│   ├── division.py           plate 1   DivisionAttempt
│   ├── stalled_fold.py       plate 2   StalledFold
│   ├── hinge_band.py         plate 3   HingeBand
│   ├── vacuum_dynamo.py      plate 4   VacuumDynamo
│   ├── crest_genesis.py      plate 5   CrestGenesis
│   ├── star_genesis.py       plate 71  StarGenesis
│   ├── galaxy_genesis.py     plate 72  GalaxyGenesis
│   ├── master_plate.py       plate 74  MasterPlate
│   ├── cosmogenic_engine.py  plate 75  orchestrator + governor
│   ├── runtime.py            Runtime, Perturbation, DEFAULT_SCENARIO
│   └── cycles/               one module per cycle
├── tests/                    41 tests
├── runner.py                 CLI
├── coldfold.ps1              PowerShell launcher
└── MANIFEST.md               what was broken, and what replaced it
```

## Compatibility with the original call sites

| Original | Status |
|---|---|
| `ColdFoldV7(bus=None)` | works — alias for `CosmogenicEngine`; `bus` accepted and ignored |
| `plate.run_to_completion()` | works — but now returns real outcomes, not always `COMPLETE` |
| `result['final_state']`, `result['history']` | both keys present |
| `cf.Runtime(perturbations=cf.DEFAULT_SCENARIO)` | works |
| `rt.run(120)`, `len(tr)` | works — `len` ≤ budget, since a run may halt early |
| `from engine.cycles import relativistic, collapse, demo` | now `from cold_fold_engine.cycles import ...` |

## Extending it

Add a plate:

```python
from cold_fold_engine import Plate

class MyPlate(Plate):
    number, label = 42, "MyPlate"

    def check(self, state):
        return () if state.canonized else ("needs a canonical echo band",)

    def apply(self, state):                 # must be pure
        return state.evolve(band=state.band + 1)

    def verify(self, before, after):
        return () if after.band > before.band else ("no progress",)
```

Then insert it into `default_pipeline()` at the right dependency position.

Add a cycle: drop a module in `cycles/` subclassing `Cycle`, and add one entry
to `CYCLES` in `cycles/__init__.py`.

## If you want physics next

Nothing above becomes a physical model by renaming. A real coupled model needs
its own state variables with units and its own equations. The natural target,
given the interest in thermal, fluid, and nuclear dynamics together, is
reactor thermal-hydraulics, which is genuinely coupled in a closed loop:

1. **Neutronics** — point kinetics with six delayed-neutron precursor groups,
   plus decay heat. Produces fission power.
2. **Thermal** — conduction through fuel and clad, convection into coolant.
   Produces temperatures.
3. **Fluid** — a 1-D coolant channel, buoyancy-driven or forced flow. Produces
   flow rate and coolant density.
4. **Feedback** — fuel temperature changes reactivity by Doppler broadening,
   coolant density changes it by moderation. This closes the loop back to (1).

Step 4 is what makes it a system rather than three solvers side by side, and
it produces real non-obvious behaviour: prompt-jump transients,
delayed-neutron-limited ramp rates, flow oscillations, and self-stabilisation
from negative feedback. The governor in this package would become a genuine
control layer over it.

That model shares nothing with this one but the file layout, and it should be
built as its own package with its own validation against analytic limits.
