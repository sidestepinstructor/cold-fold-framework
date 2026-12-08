"""Origin: the four primary sigils as numerically checkable predicates.

Preamble of the Hydrogenesi formalization. Each sigil is a mathematical object
with a testable property, not a label.
"""
from __future__ import annotations
from dataclasses import dataclass
import cmath
import math
import numpy as np

SIGILS = {
    "vessel":          ("\u25b1",  "compact manifold M with boundary, dM != 0"),
    "replicating_core":("\u27d0",  "fixed point of a renormalization map R: R(p*) = p*"),
    "expression":      ("\u27d2",  "vector field V with div(V)|_dM > 0"),
    "bounded_infinite":("\u221e\u25a1", "flow phi_t on a compact space S, t in [0, inf)"),
}


@dataclass(frozen=True)
class Vessel:
    """Sigil 1. Compact region with non-empty boundary."""
    name: str
    compact: bool
    boundary_nonempty: bool

    @property
    def is_vessel(self) -> bool:
        return self.compact and self.boundary_nonempty


def find_fixed_point(R, x0, tol=1e-12, max_iter=10_000):
    """Sigil 2. Iterate R to a fixed point. Returns (p_star, converged, iters)."""
    x = x0
    for i in range(1, max_iter + 1):
        xn = R(x)
        if abs(xn - x) < tol:
            return xn, True, i
        x = xn
    return x, False, max_iter


def core_active(R, p, tol=1e-9) -> bool:
    """Sigil 2 activation condition: R(p) == p to tolerance."""
    return abs(R(p) - p) < tol


def divergence(V, x, h=1e-6) -> float:
    """Central-difference divergence of V: R^3 -> R^3 at point x."""
    x = np.asarray(x, dtype=float)
    d = 0.0
    for i in range(3):
        e = np.zeros(3); e[i] = h
        d += (V(x + e)[i] - V(x - e)[i]) / (2 * h)
    return float(d)


def is_expression(V, boundary_points, h=1e-6) -> bool:
    """Sigil 3: divergence positive at every sampled boundary point."""
    return all(divergence(V, p, h) > 0 for p in boundary_points)


# --- Sigil 4: the bounded infinite, and the covering space of S^1 ----------

def covering_map(theta: float) -> complex:
    """p: R -> S^1, p(theta) = e^{i theta}. R is the universal cover of S^1."""
    return cmath.exp(1j * theta)


def circle_flow(theta0: float, omega: float, t):
    """Non-vanishing flow on S^1. Passes every point of S^1, including -1."""
    t = np.asarray(t, dtype=float)
    return theta0 + omega * t


def stalling_flow(theta0: float, t, k: float = 1.0, n_steps: int = 20_000):
    """Flow with a zero at theta = pi:  dtheta/dt = k * cos^2(theta/2).

    This is the field that actually cannot pass p* = -1, because p* is a fixed
    point OF THE FIELD. Compactness of S^1 does not produce this behaviour --
    see README, issue 4.
    """
    t = np.asarray(t, dtype=float)
    out = np.empty_like(t)
    th = theta0
    grid = np.linspace(0.0, float(t.max()), n_steps)
    dt = grid[1] - grid[0]
    traj = np.empty_like(grid)
    for i in range(grid.size):
        traj[i] = th
        th += dt * k * math.cos(th / 2.0) ** 2
    out = np.interp(t, grid, traj)
    return out


def winding_number(thetas) -> float:
    """Net winding of a path lifted to R: (theta_end - theta_start) / 2pi."""
    thetas = np.asarray(thetas, dtype=float)
    return float((thetas[-1] - thetas[0]) / (2 * math.pi))


def is_quantized_winding(w: float, tol=1e-9) -> bool:
    """A CLOSED loop in S^1 has integer winding (pi_1(S^1) = Z)."""
    return abs(w - round(w)) < tol
