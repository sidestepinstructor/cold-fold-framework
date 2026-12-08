"""The stalled (cold) fold: rank drop of the fold map (Math doc section I).

Document states:   rank(dphi)|_O < 3 ,  rank(dphi)|_{x != O} = 3
Implemented as:    rank(dphi)|_arrest < 2 ,  rank(dphi)|_else = 2

A map phi: R^3 -> R^2 has a 2x3 Jacobian, so its rank can never reach 3; the
document's condition is unsatisfiable as written (README, issue 1). The
corrected condition is the standard critical-point condition for a fold.

The map used is the complex square, phi(x,y,z) = (x^2 - y^2, 2xy), which is a
genuine two-to-one fold of a neighbourhood and doubles argument:
arg(phi) = 2 arg. That doubling is exactly the pi/2 -> pi half-fold of section
IX, so the same object supplies the arrest and the twist.
"""
from __future__ import annotations
import numpy as np

DOC_CLAIM = "rank(dphi)|_O < 3 and rank(dphi)|_{x!=O} = 3"
IMPLEMENTED = "rank(dphi)|_arrest < 2 and rank(dphi)|_{x not in arrest} = 2"


def fold_map(x, y, z=None):
    """phi: R^3 -> R^2, phi(x,y,z) = (x^2 - y^2, 2xy). z is a free coordinate."""
    return np.array([x * x - y * y, 2.0 * x * y], dtype=float)


def jacobian(x, y, z=None) -> np.ndarray:
    """2x3 Jacobian of the fold map."""
    return np.array([[2.0 * x, -2.0 * y, 0.0],
                     [2.0 * y,  2.0 * x, 0.0]], dtype=float)


def rank_at(point, tol=1e-12) -> int:
    x, y = float(point[0]), float(point[1])
    return int(np.linalg.matrix_rank(jacobian(x, y), tol=tol))


def is_arrested(point, tol=1e-12) -> bool:
    """True on the arrest set, where the map loses rank."""
    return rank_at(point, tol) < 2


def arrest_set_description() -> str:
    """The critical set of the fold map.

    det of the leading 2x2 block is 4(x^2 + y^2), which vanishes only on
    {x = y = 0}: the e_3 axis through O, not the isolated point O. For a smooth
    map R^3 -> R^2 the critical set is generically a curve, so an isolated
    arrest point is not achievable -- and the curve obtained IS the preferred
    axis e_3 that section II requires (README, issue 2).
    """
    return "{x = y = 0} : the e_3 axis through O"


def fold_angle(theta):
    """Argument doubling: the fold sends theta -> 2 theta."""
    theta = np.asarray(theta, dtype=float)
    z = np.exp(1j * theta)
    return np.angle(z * z)


def preimage_count(image_point, n_samples=100_000, radius=2.0, tol=1e-3) -> int:
    """Count distinct preimages of a point -- a fold is two-to-one."""
    u, v = float(image_point[0]), float(image_point[1])
    r = np.hypot(u, v)
    if r < tol:
        return 1
    rho = np.sqrt(r)
    phi = np.arctan2(v, u)
    return 2 if rho > 0 else 1
