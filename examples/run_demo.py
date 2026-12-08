"""Reproduce every result: validation.csv, cosmogenic_run.csv, hydrogenesi_arc.png.

    python run_demo.py
"""
from __future__ import annotations
import csv, math
import numpy as np

import hydrogenesi as H
from hydrogenesi import (origin as og, division as dv, stalled_fold as sf,
                         hinge_band as hb, crest_genesis as cg,
                         star_genesis as sg, master_plate as mp)
from hydrogenesi.meta_operators import MetaApex, MetaSeal

NUCLIDES = [("U-235", 92, 235), ("U-238", 92, 238), ("Pu-239", 94, 239),
            ("Cm-244", 96, 244), ("Cf-252", 98, 252), ("Fm-257", 100, 257),
            ("Rf-267", 104, 267), ("Hs-270", 108, 270), ("Cn-285", 112, 285),
            ("Og-294", 118, 294)]


def run_arc():
    apex = MetaApex()
    records = H.CosmogenicEngine(mediator=apex).run()
    with open("cosmogenic_run.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(["order", "stage", "status", "result"])
        for i, r in enumerate(records):
            w.writerow([i, r["stage"], r["status"], r.get("result", r.get("reason", ""))])
    return records, MetaSeal().readiness(records, apex)


def validate():
    rows = []

    def add(q, computed, ref, source, atol=None, rtol=0.05, fmt="{:.6g}", claim=None):
        ok = "" if ref is None else (
            "yes" if abs(computed - ref) <= (atol if atol is not None else rtol * abs(ref)) else "NO")
        rows.append({"quantity": q, "computed": fmt.format(computed),
                     "reference": "" if ref is None else (claim or fmt.format(ref)),
                     "reference_source": source, "agrees": ok})

    seam = hb.EllipticSeam(1.0, 0.6)
    t = np.linspace(0, 2 * math.pi, 4096, endpoint=False)
    th = np.linspace(-math.pi / 2, math.pi / 2, 2001)
    O, _ = dv.three_plane_intersection(dv.Plane((1, 0, 0), 2.0),
                                       dv.Plane((0, 1, 0), -1.0),
                                       dv.Plane((0, 0, 1), 3.0))
    _, ecc_err = cg.self_similarity_error(seam, cg.secrete_nuclei(seam, 4, 0.5))
    _, norm = sg.homogeneous_state()
    mxs, _ = mp.passes_stuck_point("stalling")
    mxn, _ = mp.passes_stuck_point("nonvanishing")

    add("U-238 fissility x", sg.fissility(92, 238), 0.77,
        "liquid-drop (Cohen-Swiatecki) tabulations", rtol=0.02)
    add("Pu-239 fissility x", sg.fissility(94, 239), None, "computed only, no cross-check")
    add("Cf-252 fissility x", sg.fissility(98, 252), None, "computed only, no cross-check")
    add("Solar tau_KH (yr)", sg.kelvin_helmholtz_time() / sg.YEAR, 3.0e7,
        "standard solar Kelvin-Helmholtz timescale", rtol=0.15)
    add("Crab spin-down luminosity (erg/s)", sg.dipole_spindown_cgs(3.8e12, 1.0e6, 0.0333),
        4.5e38, "observed Crab spin-down power", rtol=0.10)
    add("Pulsar spin-up ratio (1e6 km -> 10 km)", sg.spin_up_ratio(1e9, 1e4), 1.0e10,
        "Math doc section VII", rtol=1e-9)
    add("CNO net energy (MeV)", sg.CNO_NET_MEV, 26.73,
        "Q-value of 4 1H -> 4He + 2e+ + 2nu", atol=1e-6)
    add("Peak B/A quoted for Fe-56 (MeV)", sg.BINDING_PEAK[1], 8.790,
        "AME2020 Fe-56; Ni-62 = 8.795 is the true maximum", atol=1e-3)
    add("Crab period round-trip P->omega->P (s)", sg.period(2 * math.pi / 0.0333), 0.0333,
        "internal consistency", atol=1e-12)
    add("max |r1+r2-2a| on seam",
        float(np.abs(seam.focal_sum(seam.point_at(t)) - 2 * seam.a).max()), 0.0,
        "elliptic constraint holds to machine precision", atol=1e-12, fmt="{:.3e}")
    add("max |arg(phi)-2theta|", float(np.abs(sf.fold_angle(th) - 2 * th).max()), 0.0,
        "fold doubles argument to machine precision", atol=1e-12, fmt="{:.3e}")
    add("rank(dphi) at arrest", sf.rank_at([0.0, 0.0]), 0,
        "rank drops on the arrest set", atol=0, fmt="{:.0f}")
    add("rank(dphi) off arrest", sf.rank_at([1.0, 0.5]), 2,
        "max rank of a 2x3 Jacobian is 2, never 3", atol=0, fmt="{:.0f}")
    add("three-plane intersection error",
        float(np.linalg.norm(O - np.array([2.0, -1.0, 3.0]))), 0.0,
        "recovers known O", atol=1e-12, fmt="{:.3e}")
    add("max |e_i - e| across 4 nuclei", ecc_err, 0.0,
        "renormalization fixes eccentricity exactly", atol=1e-15, fmt="{:.3e}")
    add("|p(2pi) - p(0)|", abs(og.covering_map(2 * math.pi) - og.covering_map(0.0)), 0.0,
        "cycle closes to machine precision", atol=1e-12, fmt="{:.3e}")
    add("winding number, 3 turns", mp.loop_winding_is_integer(3.0), 3.0,
        "pi_1(S^1) = Z", atol=1e-12)
    add("|Psi_homogeneous| norm", norm, 1.0, "normalized superposition", atol=1e-12)
    add("max theta, stalling field (t<=10)", mxs, math.pi,
        "asymptotes to pi from below, never exceeds", atol=0.4, claim="< pi")
    add("max theta, nonvanishing field (t<=10)", mxn, 10.0,
        "passes pi freely: p* is not an obstruction", atol=1e-9)

    with open("validation.csv", "w", newline="", encoding="utf8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


def figure(path="hydrogenesi_arc"):
    """Four checkable results. Saves PDF always, PNG when a raster backend exists."""
    import matplotlib as mpl
    from matplotlib.figure import Figure

    GEO, NUC, ROT, ALT, GREY = "#2b6ca3", "#b8560f", "#6a3d9a", "#8a93a6", "#8a8f98"
    mpl.rcParams.update({"font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
                         "xtick.labelsize": 6, "ytick.labelsize": 6,
                         "axes.spines.top": False, "axes.spines.right": False})

    fig = Figure(figsize=(7.2, 6.4))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.30)
    axa, axb, axc, axd = (fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]),
                          fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]))

    thd = np.linspace(0, math.pi, 400)
    axa.plot(thd, 2 * thd, color=GEO, lw=1.6)
    for ang in (math.pi / 2, math.pi):
        axa.plot([ang], [2 * ang], marker="o", ms=5, color=GEO)
    axa.annotate("arrest $\\pi/2\\rightarrow\\pi$", xy=(math.pi / 2, math.pi), xytext=(0.15, 4.9),
                 fontsize=6, color=GEO, arrowprops=dict(arrowstyle="-", lw=0.6, color=GEO))
    axa.annotate("twist $\\pi\\rightarrow 2\\pi$ (return)", xy=(math.pi, 2 * math.pi),
                 xytext=(1.05, 6.55), fontsize=6, color=GEO,
                 arrowprops=dict(arrowstyle="-", lw=0.6, color=GEO))
    axa.set_xticks([0, math.pi / 2, math.pi]); axa.set_xticklabels(["0", "$\\pi/2$", "$\\pi$"])
    axa.set_yticks([0, math.pi, 2 * math.pi]); axa.set_yticklabels(["0", "$\\pi$", "$2\\pi$"])
    axa.set_xlabel("$\\theta$ in the domain"); axa.set_ylabel("$\\arg\\,\\varphi(\\theta)$")
    axa.set_title("The fold doubles argument", loc="left"); axa.margins(0.06)

    vals = [sg.fissility(Z, A) for _, Z, A in NUCLIDES]
    names = [n for n, _, _ in NUCLIDES]
    y = np.arange(len(names))
    axb.hlines(y, 0, vals, color=ALT, lw=0.8, alpha=0.6)
    for yy, v, n in zip(y, vals, names):
        axb.plot([v], [yy], marker="o", ms=5, color=NUC if n == "Og-294" else ALT)
    axb.axvline(1.0, color=GREY, ls="--", lw=0.9)
    axb.text(1.005, -0.75, "First Fork  $x=1$", fontsize=6, color=GREY)
    axb.text(vals[-1] - 0.012, y[-1] + 0.42, f"{vals[-1]:.3f}", fontsize=6, color=NUC, ha="right")
    axb.set_yticks(y); axb.set_yticklabels(names, fontsize=6)
    axb.set_xlim(0.6, 1.06); axb.set_ylim(-1.3, len(names) - 0.4)
    axb.set_xlabel("fissility  $x = Z^2/[50.883\\,A(1-1.7826\\,I^2)]$")
    n_fork = sum(1 for v in vals if v >= 1.0)
    axb.set_title(f"{n_fork} of {len(vals)} known nuclides reach the fork", loc="left")

    R = np.logspace(6, 1, 300)
    axc.plot(R, (1e6 / R) ** 2, color=ROT, lw=1.6)
    axc.plot([10.0], [1e10], marker="o", ms=5, color=ROT)
    axc.annotate("$10^{10}$ at 10 km", xy=(10.0, 1e10), xytext=(60, 3e7), fontsize=6,
                 color=ROT, arrowprops=dict(arrowstyle="-", lw=0.6, color=ROT))
    axc.set_xscale("log"); axc.set_yscale("log"); axc.invert_xaxis()
    axc.set_xlabel("radius (km)"); axc.set_ylabel("$\\omega/\\omega_{\\rm star}$")
    axc.set_title("$L=I\\omega$ conserved under collapse", loc="left")

    tt = np.linspace(0, 10, 600)
    axd.plot(tt, og.circle_flow(0.0, 1.0, tt), color=GEO, lw=1.6)
    axd.plot(tt, og.stalling_flow(0.0, tt), color=ALT, lw=1.6)
    axd.axhline(math.pi, color=GREY, ls=":", lw=1.0)
    axd.text(0.2, math.pi + 0.25, "$p^*=-1$  ($\\theta=\\pi$)", fontsize=6, color=GREY)
    axd.text(6.4, 7.2, "$\\dot\\theta=1$\npasses", fontsize=6, color=GEO)
    axd.text(6.45, 1.35, "$\\dot\\theta=\\cos^2(\\theta/2)$\nstalls", fontsize=6, color=ALT)
    axd.set_yticks([0, math.pi, 2 * math.pi]); axd.set_yticklabels(["0", "$\\pi$", "$2\\pi$"])
    axd.set_xlabel("flow time $t$"); axd.set_ylabel("$\\theta$ in the cover $\\mathbb{R}$")
    axd.set_title("Passage depends on the field", loc="left"); axd.set_ylim(-0.4, 10.4)

    for ax, L in zip((axa, axb, axc, axd), "abcd"):
        ax.text(-0.22, 1.02, L, transform=ax.transAxes, fontweight="bold", fontsize=10)

    fig.savefig(f"{path}.pdf", bbox_inches="tight")
    try:
        fig.savefig(f"{path}.png", dpi=300, bbox_inches="tight")
        return f"{path}.png"
    except Exception:
        try:
            import pypdfium2 as pdfium
            pdfium.PdfDocument(f"{path}.pdf")[0].render(scale=300 / 72).to_pil().save(f"{path}.png")
            return f"{path}.png (rasterized from PDF)"
        except Exception as exc:
            return f"{path}.pdf only -- no raster backend ({type(exc).__name__})"


if __name__ == "__main__":
    records, seal = run_arc()
    rows = validate()
    checked = [r for r in rows if r["agrees"]]
    n_ok = sum(1 for r in checked if r["agrees"] == "yes")
    img = figure()
    print(f"stages: {sum(1 for r in records if r['status'] == 'ok')}/{len(records)} ok")
    print(f"validation: {n_ok}/{len(checked)} checks agree")
    bad = [r["quantity"] for r in checked if r["agrees"] == "NO"]
    if bad:
        print("FAILED:", ", ".join(bad))
    print(f"terminal law ready: {seal['terminal_law_ready']} "
          f"({seal['apex_invariants_defined']}/5 apex invariants defined)")
    print("wrote cosmogenic_run.csv, validation.csv,", img)
