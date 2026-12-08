"""Worked research example: where does the liquid-drop fission barrier vanish?

A short, self-contained study using the `hydrogenesi` package, of the kind a
reviewer asks for when they want to see the software answer a research question
rather than merely execute.

Question
--------
The package's `star_genesis.fissility` implements the liquid-drop fissility

    x = Z^2 / (50.883 A (1 - 1.7826 I^2)),    I = (N - Z)/A

and `first_fork` branches on x = 1, where the fission barrier of a spherical
drop vanishes and the nucleus is unstable to arbitrarily small quadrupole
deformation. The framework calls x = 1 the "First Fork".

    Does any nuclide that has actually been synthesised reach the First Fork?

This is a real question with a checkable answer, and it exercises the package's
physics rather than its plumbing.

Method
------
1. Validate the implementation against a published value (U-238, x ~ 0.77).
2. Evaluate x for every synthesised nuclide in a reference list spanning
   Z = 92 to 118, using the package API unchanged.
3. Report the maximum, and the branch `first_fork` assigns to it.

Run
---
    python worked_example.py              # prints the result table
    python worked_example.py --figure     # also writes worked_example.png

Expected runtime: under one second; no network access; numpy only (matplotlib
only for --figure).
"""
from __future__ import annotations

import argparse
import sys

from hydrogenesi.star_genesis import fissility, first_fork

#: Heaviest synthesised nuclides, one representative isotope per element from
#: uranium to oganesson. (Z, A) pairs; A is a long-lived or discovery isotope.
NUCLIDES = [
    ("U-235", 92, 235), ("U-238", 92, 238), ("Np-237", 93, 237),
    ("Pu-239", 94, 239), ("Pu-244", 94, 244), ("Am-243", 95, 243),
    ("Cm-247", 96, 247), ("Bk-247", 97, 247), ("Cf-251", 98, 251),
    ("Cf-252", 98, 252), ("Es-252", 99, 252), ("Fm-257", 100, 257),
    ("Md-258", 101, 258), ("No-259", 102, 259), ("Lr-266", 103, 266),
    ("Rf-267", 104, 267), ("Db-268", 105, 268), ("Sg-269", 106, 269),
    ("Bh-270", 107, 270), ("Hs-269", 108, 269), ("Mt-278", 109, 278),
    ("Ds-281", 110, 281), ("Rg-282", 111, 282), ("Cn-285", 112, 285),
    ("Nh-286", 113, 286), ("Fl-289", 114, 289), ("Mc-290", 115, 290),
    ("Lv-293", 116, 293), ("Ts-294", 117, 294), ("Og-294", 118, 294),
]

#: Published cross-check. Liquid-drop fissility of U-238 is tabulated at ~0.77
#: (Cohen & Swiatecki liquid-drop tabulations; the same value the package's own
#: validation suite checks against).
REFERENCE = ("U-238", 92, 238, 0.77, 0.01)


def validate() -> float:
    """Check the implementation against the published U-238 value."""
    name, Z, A, ref, tol = REFERENCE
    x = fissility(Z, A)
    if abs(x - ref) > tol:
        raise AssertionError(f"{name}: computed x={x:.4f}, published {ref} +/- {tol}")
    return x


def survey():
    """Fissility of every nuclide in the reference list, sorted descending."""
    rows = [(n, Z, A, fissility(Z, A)) for n, Z, A in NUCLIDES]
    rows.sort(key=lambda r: r[3], reverse=True)
    return rows


def figure(rows, path="worked_example.png"):
    """Fissility against proton number, with the First Fork at x = 1.

    Colour carries one meaning only: whether the nuclide has reached the fork.
    The validation anchor is marked so the figure shows the check the script
    performs, not just its result.
    """
    from matplotlib.figure import Figure

    BELOW, ABOVE, FORK, ANCHOR = "#2b6ca3", "#c0392b", "#c0392b", "#1a7f5a"
    fig = Figure(figsize=(6.0, 3.8))
    ax = fig.add_subplot(111)

    below = [(r[1], r[3]) for r in rows if r[3] < 1.0]
    above = [(r[1], r[3]) for r in rows if r[3] >= 1.0]
    ax.axhline(1.0, color=FORK, ls="--", lw=1.1, zorder=1)
    ax.scatter([z for z, _ in below], [x for _, x in below],
               s=30, color=BELOW, zorder=3)
    ax.scatter([z for z, _ in above], [x for _, x in above],
               s=58, color=ABOVE, marker="D", zorder=4)

    ax.text(92.3, 1.005, "First Fork, $x=1$ — barrier vanishes",
            fontsize=8, color=FORK, va="bottom")
    top = rows[0]
    ax.annotate(f"{top[0]}  $x={top[3]:.4f}$", xy=(top[1], top[3]),
                xytext=(-12, -30), textcoords="offset points", fontsize=8,
                color=ABOVE, ha="right",
                arrowprops=dict(arrowstyle="-", lw=0.7, color=ABOVE))

    ref_name, ref_Z, _, ref_val, _ = REFERENCE
    ref_x = next(r[3] for r in rows if r[0] == ref_name)
    ax.scatter([ref_Z], [ref_x], s=92, facecolors="none", edgecolors=ANCHOR,
               linewidths=1.4, zorder=5)
    ax.annotate(f"{ref_name}: computed {ref_x:.4f}\nvs published {ref_val}",
                xy=(ref_Z, ref_x), xytext=(14, -4), textcoords="offset points",
                fontsize=8, color=ANCHOR, va="center")

    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlabel("proton number  $Z$")
    ax.set_ylabel("liquid-drop fissility  $x$")
    n_above = len(above)
    ax.set_title(f"{n_above} of {len(rows)} synthesised nuclides reach the First Fork",
                 loc="left", fontsize=10)
    ax.set_xlim(90.5, 120.5)
    lo = min(r[3] for r in rows)
    ax.set_ylim(lo - 0.035, 1.022)      # room for the anchor label below U-238
    fig.savefig(path, dpi=200, bbox_inches="tight")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--figure", action="store_true", help="also write worked_example.png")
    a = ap.parse_args(argv)

    x_ref = validate()
    print(f"validation: U-238 fissility = {x_ref:.6f}  "
          f"(published {REFERENCE[3]}, tolerance {REFERENCE[4]})  OK")

    rows = survey()
    print(f"\n{'nuclide':<9}{'Z':>5}{'A':>5}{'fissility x':>14}  branch")
    for n, Z, A, x in rows[:8]:
        print(f"{n:<9}{Z:>5}{A:>5}{x:>14.4f}  {first_fork(x)}")
    print(f"... {len(rows) - 8} lighter nuclides omitted")

    top = rows[0]
    above = [r for r in rows if r[3] >= 1.0]
    print(f"\nmaximum: {top[0]} at x = {top[3]:.4f}, branch '{first_fork(top[3])}'")
    print(f"nuclides at or past the First Fork: {len(above)} of {len(rows)}")
    margin = (top[3] - 1.0) / 1.0
    print(f"the heaviest synthesised element sits {margin:+.2%} from x = 1")

    if a.figure:
        print("wrote", figure(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
