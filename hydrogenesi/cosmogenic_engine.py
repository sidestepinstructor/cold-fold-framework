"""Cosmogenic engine: runs the Hydrogenesi arc as an ordered, governed pipeline.

Each stage is a callable that reads the accumulated state and returns its own
contribution. A governor (e.g. Cold Fold v8.0, the silent sovereign) may be
attached; it is consulted before every stage and can veto, and any stage
touching the apex must be mediated -- integration.md rule 1.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np

from . import division as dv
from . import stalled_fold as sf
from . import hinge_band as hb
from . import vacuum_dynamo as vd
from . import crest_genesis as cg
from . import star_genesis as sg
from . import galaxy_genesis as gg
from . import master_plate as mp

APEX_STAGES = {"elliptical_apex", "half_fold_twist", "return"}


@dataclass
class Config:
    # division
    planes: tuple = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    group_order: int = 6
    subgroup_order: int = 3
    # seam
    a: float = 1.0
    b: float = 0.6
    lattice_pitch: float | None = 0.25
    # dynamo
    mass: float = sg.M_SUN
    radius: float = sg.R_SUN
    spin_duration: float = 1.0e13
    # secretion
    n_nuclei: int = 4
    nucleus_ratio: float = 0.5
    # first fork
    Z: int = 92
    A: int = 238
    contracting: bool = False
    # galactic
    M_c: float = 1.0e36
    galaxy_mass: float = 4.0e36
    galaxy_radius: float = 1.0e20
    J: float = 1.2
    J_c: float = 1.0
    kappa: float = 0.5


@dataclass
class CosmogenicEngine:
    cfg: Config = field(default_factory=Config)
    governor: object = None                 # object with .review(stage, state) -> str|None
    mediator: object = None                 # META_APEX; required for apex stages
    records: list = field(default_factory=list)
    state: dict = field(default_factory=dict)

    # ---- individual stages ------------------------------------------------
    def _division(self):
        P = [dv.Plane(n, 0.0) for n in self.cfg.planes]
        O, unique = dv.three_plane_intersection(*P)
        d = dv.Division(O, self.cfg.group_order, self.cfg.subgroup_order)
        return {"arrest_point": O.tolist(), "unique": unique,
                "symmetry_breaks": dv.symmetry_breaks(self.cfg.group_order,
                                                      self.cfg.subgroup_order),
                "index": d.index}

    def _cold_arrest(self):
        return {"rank_at_O": sf.rank_at([0.0, 0.0]),
                "rank_offset": sf.rank_at([1.0, 0.5]),
                "arrest_set": sf.arrest_set_description(),
                "doc_claim_satisfiable": False}

    def _elliptic_seam(self):
        s = hb.EllipticSeam(self.cfg.a, self.cfg.b)
        t = np.linspace(0, 2 * math.pi, 256, endpoint=False)
        err = float(np.abs(s.focal_sum(s.point_at(t)) - 2 * s.a).max())
        self.state["seam"] = s
        return {"a": s.a, "b": s.b, "c": s.c, "eccentricity": s.eccentricity,
                "focal_sum_max_error": err}

    def _lattice(self):
        L = hb.Lattice(self.cfg.lattice_pitch)
        self.state["lattice"] = L
        return {"rank": L.rank, "pitch": self.cfg.lattice_pitch,
                "preserves_generator": L.preserves(self.state["seam"],
                                                   [0, 0, self.cfg.lattice_pitch or 0.0])}

    def _vacuum(self):
        vol = hb.vacuum_measure(1.0, self.state["lattice"])
        return {"vol_G": vol, "positive": vol > 0,
                "note": "discrete lattice is null; vol(G) > 0 is automatic"}

    def _spin(self):
        s = self.state["seam"]
        tau = vd.torque_from_asymmetry(s.eccentricity)
        d = vd.Dynamo(self.cfg.mass, self.cfg.radius)
        t, omega = d.spin_up(tau, self.cfg.spin_duration)
        self.state["dynamo"] = d
        return {"tau_vacuum": tau, "omega_final": float(omega[-1]), "L": d.L}

    def _dynamo(self):
        d = self.state["dynamo"]
        return {"D": [d.M, d.omega, list(d.axis)], "chain": vd.CHAIN,
                "is_product_not_premise": True}

    def _seam_secretes(self):
        s = self.state["seam"]
        nuclei = cg.secrete_nuclei(s, self.cfg.n_nuclei, self.cfg.nucleus_ratio)
        f_err, e_err = cg.self_similarity_error(s, nuclei)
        self.state["nuclei"] = nuclei
        return {"n": len(nuclei), "arrest_angle": cg.ARREST_ANGLE,
                "a_i": [n.a for n in nuclei],
                "focal_max_error": f_err, "eccentricity_max_error": e_err}

    def _accretion(self):
        E = gg.binding_energy(self.cfg.galaxy_mass, self.cfg.galaxy_radius)
        return {"E_bind": E, "Phi_at_R": gg.potential(self.cfg.galaxy_mass,
                                                      self.cfg.galaxy_radius)}

    def _agn_capture(self):
        cap = gg.agn_captured(self.cfg.galaxy_mass, self.cfg.M_c)
        return {"captured": cap, "M_over_Mc": self.cfg.galaxy_mass / self.cfg.M_c,
                "sigils": gg.GALACTIC_SIGILS if cap else {}}

    def _first_fork(self):
        x = sg.fissility(self.cfg.Z, self.cfg.A)
        return {"Z": self.cfg.Z, "A": self.cfg.A, "fissility": x,
                "branch": sg.first_fork(x, self.cfg.contracting),
                "tau_KH_yr": sg.kelvin_helmholtz_time() / sg.YEAR}

    def _fission_fusion(self):
        return {"binding_peak": sg.BINDING_PEAK, "cno_net_MeV": sg.CNO_NET_MEV,
                "cno_steps": len(sg.CNO_CYCLE)}

    def _homogeneous_split(self):
        amp, norm = sg.homogeneous_state()
        return {"amplitudes": amp.tolist(), "norm": norm}

    def _pulsar(self):
        ratio = sg.spin_up_ratio(1.0e9, 1.0e4)      # 1e6 km -> 10 km, in metres
        P = 0.0333
        return {"spin_up_ratio": ratio, "period_s": P,
                "spindown_erg_s": sg.dipole_spindown_cgs(3.8e12, 1.0e6, P),
                "sigils": sg.PULSAR_SIGILS}

    def _sister_split(self):
        out = gg.sister_split(self.cfg.J, self.cfg.J_c, self.cfg.kappa)
        return {"omega": out.omega, "branch": out.branch, "kappa": out.kappa}

    def _elliptical_apex(self):
        return {"in_confinement": False,
                "confinement_members": list(gg.CONFINEMENT_MEMBERS),
                "note": "elliptical apex is the exit from confinement"}

    def _half_fold_twist(self):
        mx_n, passed_n = mp.passes_stuck_point("nonvanishing")
        mx_s, passed_s = mp.passes_stuck_point("stalling")
        return {"sequence": [(k, a, [z.real, z.imag]) for k, a, z in mp.half_fold_sequence()],
                "twist_doubles_fold": mp.twist_doubles_fold(),
                "nonvanishing_passes": passed_s is False and passed_n is True,
                "max_theta_nonvanishing": mx_n, "max_theta_stalling": mx_s}

    def _return(self):
        return {"cycle_closes": mp.cycle_closes(),
                "winding_three_turns": mp.loop_winding_is_integer(3.0)}

    # ---- driver -----------------------------------------------------------
    def run(self):
        for name in mp.LADDER:
            if name in APEX_STAGES and self.mediator is None:
                self.records.append({"stage": name, "status": "blocked",
                                     "reason": "apex transition requires META_APEX mediation"})
                continue
            if self.governor is not None:
                veto = self.governor.review(name, self.state)
                if veto:
                    self.records.append({"stage": name, "status": "vetoed",
                                         "reason": veto})
                    continue
            out = getattr(self, f"_{name}")()
            if name in APEX_STAGES:
                self.mediator.mediate(name, out)
            self.records.append({"stage": name, "status": "ok", "result": out})
        return self.records
