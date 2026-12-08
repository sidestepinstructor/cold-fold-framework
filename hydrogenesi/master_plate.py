"""Master plate: the full arc, the sigil scale table, and the half-fold twist.

Closes the cycle of Math doc section IX: the cold fold arrests at theta = pi/2,
the elliptical reaches theta = pi (double the fold), and the return at
theta = 2pi lands back on the origin, p(2pi) = 1 = p(0).
"""
from __future__ import annotations
import math
import numpy as np
from .origin import covering_map, circle_flow, stalling_flow, winding_number

LADDER = [
    "division", "cold_arrest", "elliptic_seam", "lattice", "vacuum", "spin",
    "dynamo", "seam_secretes", "accretion", "agn_capture", "first_fork",
    "fission_fusion", "homogeneous_split", "pulsar", "sister_split",
    "elliptical_apex", "half_fold_twist", "return",
]

SIGIL_SCALES = {
    "vessel":           {"nuclear": "nuclear envelope", "stellar": "accreting disk",
                         "galactic": "spiral arm structure"},
    "replicating_core": {"nuclear": "fixed-point core", "stellar": "degenerate core",
                         "galactic": "captured AGN core"},
    "expression":       {"nuclear": "radiation", "stellar": "pulsed EM emission",
                         "galactic": "relativistic jets"},
}

COLD_FOLD_ANGLE = math.pi / 2
TWIST_ANGLE = math.pi
RETURN_ANGLE = 2 * math.pi


def half_fold_sequence():
    """The three angles of the twist and their images under p: R -> S^1."""
    return [
        ("cold_fold_arrest", COLD_FOLD_ANGLE, covering_map(COLD_FOLD_ANGLE)),
        ("half_fold_twist",  TWIST_ANGLE,     covering_map(TWIST_ANGLE)),
        ("return",           RETURN_ANGLE,    covering_map(RETURN_ANGLE)),
    ]


def cycle_closes(tol=1e-12) -> bool:
    """p(2pi) = 1 = p(0): the return lands on the origin."""
    return abs(covering_map(RETURN_ANGLE) - covering_map(0.0)) < tol


def twist_doubles_fold(tol=1e-12) -> bool:
    """The twist angle is exactly double the arrest angle."""
    return abs(TWIST_ANGLE - 2 * COLD_FOLD_ANGLE) < tol


def passes_stuck_point(field: str = "nonvanishing", t_max: float = 10.0,
                       n: int = 4001, tol: float = 1e-6):
    """Does the flow get past p* = -1 (theta = pi)?

    'nonvanishing': dtheta/dt = 1 -- passes. Every point of S^1 is regular for
        a nowhere-zero field, so compactness alone forbids nothing.
    'stalling': dtheta/dt = cos^2(theta/2) -- does not pass, because theta = pi
        is a zero OF THE FIELD.

    Returns (max_theta_reached, passed).
    """
    t = np.linspace(0.0, t_max, n)
    th = circle_flow(0.0, 1.0, t) if field == "nonvanishing" else stalling_flow(0.0, t)
    mx = float(np.max(th))
    return mx, bool(mx > math.pi + tol)


def loop_winding_is_integer(turns: float = 3.0, n: int = 2001):
    """pi_1(S^1) = Z constrains CLOSED LOOPS, not reachable positions."""
    th = np.linspace(0.0, turns * 2 * math.pi, n)
    return winding_number(th)
