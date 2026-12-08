"""Command-line entry point:  python -m hydrogenesi"""
from __future__ import annotations
import argparse

from . import CosmogenicEngine, Config
from .meta_operators import MetaApex, MetaSeal


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="hydrogenesi",
        description="Run the Hydrogenesi cosmogenic arc and report Terminal Law readiness.")
    ap.add_argument("--Z", type=int, default=92, help="atomic number for the First Fork (default 92)")
    ap.add_argument("--A", type=int, default=238, help="mass number for the First Fork (default 238)")
    ap.add_argument("--J", type=float, default=1.2, help="angular momentum at the Sister Split")
    ap.add_argument("--Jc", type=float, default=1.0, help="critical angular momentum J_c")
    ap.add_argument("--kappa", type=float, default=0.5, help="confinement parameter for the quasar branch")
    ap.add_argument("--contracting", action="store_true", help="take the T-Tauri branch below x = 1")
    ap.add_argument("--no-mediator", action="store_true",
                    help="run without META_APEX: apex stages are blocked (integration.md rule 1)")
    ap.add_argument("--csv", metavar="PATH", help="write the stage ledger to PATH")
    a = ap.parse_args(argv)

    cfg = Config(Z=a.Z, A=a.A, J=a.J, J_c=a.Jc, kappa=a.kappa, contracting=a.contracting)
    apex = None if a.no_mediator else MetaApex()
    records = CosmogenicEngine(cfg=cfg, mediator=apex).run()

    width = max(len(r["stage"]) for r in records)
    for i, r in enumerate(records):
        head = f"{i:>2}  {r['stage']:<{width}}  {r['status']}"
        if r["status"] == "ok":
            res = r["result"]
            keys = [k for k in ("fissility", "branch", "eccentricity", "rank_at_O", "omega",
                                "captured", "spin_up_ratio", "cycle_closes", "twist_doubles_fold",
                                "vol_G", "rank", "n", "norm") if k in res]
            detail = "  ".join(f"{k}={res[k]}" for k in keys[:3])
            print(f"{head}  {detail}".rstrip())
        else:
            print(f"{head}  -- {r['reason']}")

    if apex is not None:
        s = MetaSeal().readiness(records, apex)
        print(f"\napex stages mediated : {', '.join(s['apex_stages_mediated'])}")
        print(f"apex invariants      : {s['apex_invariants_defined']}/{s['apex_invariants_expected']} defined")
        print(f"undefined references : {', '.join(s['undefined_references'])}")
        print(f"terminal law ready   : {s['terminal_law_ready']}")
    else:
        print("\nno mediator: apex stages blocked, sealing not attempted")

    if a.csv:
        import csv
        with open(a.csv, "w", newline="", encoding="utf8") as fh:
            w = csv.writer(fh)
            w.writerow(["order", "stage", "status", "result"])
            for i, r in enumerate(records):
                w.writerow([i, r["stage"], r["status"], r.get("result", r.get("reason", ""))])
        print(f"wrote {a.csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
