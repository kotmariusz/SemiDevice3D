#!/usr/bin/env python3
"""Simulatoriusz 0.3.3 - the implant range table (RANGE_SI in main.py) from a
binary-collision Monte Carlo of ions stopping in amorphous silicon.

    python3 tools/range_table.py                    # every ion, every energy (~10 min)
    python3 tools/range_table.py --ion B --E 10     # one ion, one energy
    python3 tools/range_table.py --ions 4000        # ions per point (default 4000)

For each ion (B, P, As, Sb, In) and energy it follows N ions through
amorphous silicon (2.33 g/cm3, 4.994e22 atoms/cm3) in the binary-collision
approximation of TRIM (Biersack and Haggmark 1980; Ziegler, Biersack and
Littmark 1985):

  * a free flight of one mean atomic spacing L = N^-1/3 between collisions,
    the impact parameter p = p_max sqrt(R) with pi p_max^2 N L = 1 (one
    collision per flight, the target amorphous - no channelling);
  * the scattering angle in the centre-of-mass frame from the ZBL universal
    screened potential, V(r) = Z1 Z2 e^2 / (4 pi eps0 r) phi(r/a_U),
    a_U = 0.8854 a0 / (Z1^0.23 + Z2^0.23), by Gauss-Mehler quadrature of the
    classical scattering integral (16 points), the distance of closest
    approach by Newton's method;
  * the energy given to the recoil, T = 4 M1 M2/(M1 + M2)^2 E sin^2(theta/2),
    and the ion's deflection in the laboratory, tan psi = sin theta /
    (cos theta + M1/M2), with a random azimuth;
  * the electronic stopping of Lindhard and Scharff (1961) along each
    flight, S_e = k_L sqrt(E), k_L = 1.212 Z1^(7/6) Z2 / ((Z1^(2/3) +
    Z2^(2/3))^(3/2) sqrt(M1)) eV^(1/2) A^2 - the velocity-proportional regime
    holds for these ions up to well beyond 200 keV (v < Z1^(2/3) v0);
  * an ion stops below 5 eV (its depth then changes by less than an atomic
    spacing); a backscattered ion leaves the statistics.

The moments of the stopped ions' depths give the projected range Rp, the
straggle dRp, the skewness gamma and the kurtosis beta (the Pearson IV
profile's four parameters); the spread across the beam gives the lateral
straggle dRl.  Statistical errors at 4000 ions: Rp ~0.5 %, dRp ~1.5 %,
gamma ~0.04, beta ~0.15.

The output is the Python literal of RANGE_SI (energies, Rp, dRp, dRl, gamma,
beta per ion), pasted into main.py.  Written for Simulatoriusz; numpy only.
"""
import argparse
import math
import sys
import time

import numpy as np

A0 = 0.0529177          # Bohr radius (nm)
KE2 = 1.439964          # e^2 / (4 pi eps0) (eV nm)
N_SI = 4.994e22 * 1e-21  # atoms / nm^3 (2.33 g/cm3)
Z_SI, M_SI = 14, 28.0855
IONS = {"B": (5, 10.81), "P": (15, 30.974), "As": (33, 74.922), "Sb": (51, 121.76), "In": (49, 114.82)}
ENERGIES = {"B": [0.5, 1, 2, 5, 10, 20, 30, 50, 80, 100, 150, 200],
            "P": [1, 2, 5, 10, 20, 30, 50, 80, 100, 150, 200],
            "As": [1, 2, 5, 10, 20, 30, 50, 80, 100, 150, 200],
            "Sb": [1, 2, 5, 10, 20, 30, 50, 80, 100, 150, 200],
            "In": [5, 10, 20, 30, 50, 80, 100, 150, 200]}
E_STOP = 5.0            # eV
NGM = 16                # Gauss-Mehler points
_XJ = np.cos((2 * np.arange(1, NGM // 2 + 1) - 1) * math.pi / (2 * NGM))   # (the first half: x > 0)


def phi_zbl(x):
    """ZBL universal screening function and its derivative."""
    e1, e2, e3, e4 = np.exp(-3.2 * x), np.exp(-0.9423 * x), np.exp(-0.4029 * x), np.exp(-0.2016 * x)
    f = 0.1818 * e1 + 0.5099 * e2 + 0.2802 * e3 + 0.02817 * e4
    df = -(0.1818 * 3.2 * e1 + 0.5099 * 0.9423 * e2 + 0.2802 * 0.4029 * e3 + 0.02817 * 0.2016 * e4)
    return f, df


def theta_cm(Ec, p, Z1, Z2=Z_SI):
    """Centre-of-mass scattering angle (rad) for CM energies Ec (eV) and
    impact parameters p (nm) - arrays of one shape."""
    a = 0.8854 * A0 / (Z1 ** 0.23 + Z2 ** 0.23)
    C = KE2 * Z1 * Z2
    Ac = C / Ec
    r = 0.5 * Ac + np.sqrt(0.25 * Ac * Ac + p * p)          # bare Coulomb: an upper bound
    for _ in range(40):                                     # 1 - V(r)/Ec - p^2/r^2 = 0
        f0, df0 = phi_zbl(r / a)
        V = C / r * f0
        dV = -C / (r * r) * f0 + C / (r * a) * df0
        g = 1. - V / Ec - p * p / (r * r)
        dg = -dV / Ec + 2. * p * p / r ** 3
        rn = r - g / dg
        rn = np.where(rn > 0.2 * r, rn, 0.2 * r)
        if np.max(np.abs(rn - r) / r) < 1e-12:
            r = rn
            break
        r = rn
    s = np.zeros_like(r)
    for x in _XJ:
        rr = r / x
        f0, _ = phi_zbl(rr / a)
        G = (1. - C / rr * f0 / Ec - (p * x / r) ** 2) / (1. - x * x)
        s += 1. / np.sqrt(np.maximum(G, 1e-300))
    return math.pi - 2. * math.pi * p / (NGM * r) * s


def run(ion, E_keV, nions=4000, seed=1, tilt=0., fe=1.):
    """Depths and lateral positions (nm) of nions ions of energy E_keV
    stopped in amorphous silicon (fe: a factor on the electronic stopping);
    also the number backscattered."""
    Z1, M1 = IONS[ion]
    rng = np.random.default_rng(seed)
    L = N_SI ** (-1. / 3.)
    pmax = 1. / math.sqrt(math.pi * N_SI * L)
    gam = 4. * M1 * M_SI / (M1 + M_SI) ** 2
    kL = 1.212 * Z1 ** (7. / 6.) * Z_SI / ((Z1 ** (2. / 3.) + Z_SI ** (2. / 3.)) ** 1.5 * math.sqrt(M1))  # eV^1/2 A^2
    kL *= 1e-2 * N_SI * fe                                  # -> eV^1/2 / nm  (A^2 = 1e-2 nm^2)
    th = math.radians(tilt)
    P = np.zeros((nions, 3))
    U = np.tile([math.cos(th), math.sin(th), 0.], (nions, 1))
    E = np.full(nions, E_keV * 1e3)
    alive = np.ones(nions, bool)
    back = 0
    while alive.any():
        idx = np.nonzero(alive)[0]
        e = E[idx]; u = U[idx]
        P[idx] += L * u
        e = e - kL * np.sqrt(e) * L                          # electronic loss over the flight
        e = np.maximum(e, 0.)
        ec = e * M_SI / (M1 + M_SI)
        p = pmax * np.sqrt(rng.random(len(idx)))
        ok = ec > 0.
        t = np.zeros(len(idx))
        if ok.any():
            t[ok] = theta_cm(ec[ok], p[ok], Z1)
        T = gam * e * np.sin(0.5 * t) ** 2
        e = e - T
        psi = np.arctan2(np.sin(t), np.cos(t) + M1 / M_SI)
        ph = 2. * math.pi * rng.random(len(idx))
        # rotate the direction u by psi with azimuth ph
        ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
        cp, sp, cf, sf = np.cos(psi), np.sin(psi), np.cos(ph), np.sin(ph)
        w = np.sqrt(np.maximum(1. - ux * ux, 1e-30))
        big = w > 1e-6
        nx = np.where(big, ux * cp + w * sp * cf, ux * cp + sp * cf)
        ny = np.where(big, uy * cp + sp * (-ux * uy * cf - uz * sf) / w, uy * cp + sp * sf)
        nz = np.where(big, uz * cp + sp * (-ux * uz * cf + uy * sf) / w, uz * cp)
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        U[idx] = np.stack([nx / nn, ny / nn, nz / nn], 1)
        E[idx] = e
        done = (e < E_STOP)
        out = P[idx, 0] < 0.
        back += int(np.sum(out))
        alive[idx[done | out]] = False
        E[idx[out]] = -1.
    keep = E >= 0.
    return P[keep, 0], np.hypot(P[keep, 1], P[keep, 2]) / math.sqrt(2.), back


def moments(x):
    m = float(np.mean(x)); s = float(np.std(x))
    g = float(np.mean(((x - m) / s) ** 3)); b = float(np.mean(((x - m) / s) ** 4))
    return m, s, g, b


def reference_table(path=None):
    """RANGE_SI of main.py (energies, Rp, dRp, dRl per ion), read from its source text."""
    import ast, os
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
    src = open(path, encoding="utf-8").read()
    a = src.index("RANGE_SI={"); b = src.index("\n}", a) + 2
    return ast.literal_eval(src[a + len("RANGE_SI="):b])


_UNIT = {"eV": 1e-3, "keV": 1., "MeV": 1e3, "A": 0.1, "um": 1e3, "mm": 1e6, "nm": 1.}


def read_srim(path):
    """SRIM's Stopping/Range Tables output (one ion in silicon): energies (keV), Rp, dRp, dRl (nm).
    The table lines read: energy unit, dE/dx electronic, dE/dx nuclear, projected range unit,
    longitudinal straggling unit, lateral straggling unit (SRIM 2008/2013)."""
    E, Rp, dR, dL = [], [], [], []
    for line in open(path, encoding="latin-1"):
        w = line.replace("\u00b5", "u").replace("\xb5", "u").split()
        if len(w) < 10 or w[1] not in ("eV", "keV", "MeV"):
            continue
        try:
            e = float(w[0]) * _UNIT[w[1]]
            r = float(w[4]) * _UNIT[w[5]]; s = float(w[6]) * _UNIT[w[7]]; l = float(w[8]) * _UNIT[w[9]]
        except (ValueError, KeyError):
            continue
        E.append(e); Rp.append(r); dR.append(s); dL.append(l)
    if not E:
        raise ValueError(f"{path}: no SRIM range table lines")
    return [np.asarray(v) for v in (E, Rp, dR, dL)]


def calibrate(ion, E, Rp_ref, nions=6000, log=print, it=6):
    """The electronic stopping factor fe at which the Monte Carlo's projected range is Rp_ref (secant
    in log fe, 2000 ions per trial, fe in 0.5 ... 4), then the moments of nions ions at it."""
    lo, hi = math.log(0.5), math.log(4.)
    pts = []
    lf = 0.
    for k in range(it):
        x, r, back = run(ion, E, 2000, seed=11 + k, fe=math.exp(lf))
        Rp = float(np.mean(x)); pts.append((lf, math.log(Rp)))
        if abs(Rp / Rp_ref - 1.) < 0.004:
            break
        if len(pts) < 2:
            lf = lf + (math.log(Rp) - math.log(Rp_ref)) / 0.6          # Rp ~ fe^-0.6 where electronic stopping rules
        else:
            (a, ya), (b, yb) = pts[-2], pts[-1]
            sl = (yb - ya) / (b - a) if b != a else -0.6
            sl = min(sl, -0.02)
            lf = b + (math.log(Rp_ref) - yb) / sl
        lf = min(max(lf, lo), hi)
        if len(pts) >= 2 and lf == pts[-1][0]:
            break
    fe = math.exp(lf)
    x, r, back = run(ion, E, nions, seed=1, fe=fe)
    Rp, dR, g, b = moments(x)
    return dict(fe=fe, Rp=Rp, dRp=dR, dRl=float(np.sqrt(np.mean(r * r))), gamma=g, beta=b, back=back)


def shape_table(ions=None, ref=None, nions=6000, log=print):
    """gamma and beta per ion and energy, the Monte Carlo calibrated to the reference ranges (ref: a
    RANGE_SI-like dict; default main.py's); also the straggles it gives next to the reference's."""
    ref = ref or reference_table()
    out = {}
    for ion in ions or [k for k in IONS if k in ref]:
        Es, Rps, dRs, dLs = (list(v) for v in ref[ion][:4])
        G, B = [], []
        for E, Rp, dR, dL in zip(Es, Rps, dRs, dLs):
            t0 = time.time()
            c = calibrate(ion, E, Rp, nions)
            G.append(c["gamma"]); B.append(c["beta"])
            log(f"{ion:2s} {E:6g} keV: fe {c['fe']:.2f}  Rp {c['Rp']:7.1f} ({Rp:g})  dRp {c['dRp']:6.1f} ({dR:g})"
                f"  dRl {c['dRl']:6.1f} ({dL:g})  gamma {c['gamma']:+.2f}  beta {c['beta']:.2f}  ({time.time() - t0:.0f} s)")
        out[ion] = (Es, G, B)
    return out


def shape_literal(tab):
    lines = ["RANGE_SHAPE_SI={"]
    for ion, (Es, G, B) in tab.items():
        lines.append(f'    "{ion}": ([{",".join(f"{e:g}" for e in Es)}],')
        lines.append(f'          [{",".join(f"{g:.2f}" for g in G)}],')
        lines.append(f'          [{",".join(f"{b:.2f}" for b in B)}]),')
    lines.append("}")
    return "\n".join(lines)


def table(ions=None, nions=4000, log=print):
    out = {}
    for ion in ions or IONS:
        cols = [[], [], [], [], []]
        for E in ENERGIES[ion]:
            t0 = time.time()
            x, r, back = run(ion, E, nions)
            Rp, dR, g, b = moments(x)
            dL = float(np.sqrt(np.mean(r * r)))
            for c, v in zip(cols, (Rp, dR, dL, g, b)):
                c.append(v)
            log(f"{ion:2s} {E:6g} keV: Rp {Rp:8.2f} nm  dRp {dR:7.2f}  dRl {dL:7.2f}  gamma {g:+.2f}  beta {b:.2f}"
                f"  (backscattered {back}, {time.time() - t0:.0f} s)")
        out[ion] = (ENERGIES[ion], *cols)
    return out


def literal(tab):
    def fmt(v, d):
        return "[" + ",".join(f"{x:.{d}f}".rstrip("0").rstrip(".") if d else f"{x:g}" for x in v) + "]"
    lines = ["RANGE_SI={"]
    for ion, (Es, Rp, dR, dL, g, b) in tab.items():
        lines.append(f'    "{ion}": ({fmt(Es, 0)},')
        lines.append(f"          {fmt(Rp, 1)},")
        lines.append(f"          {fmt(dR, 1)},")
        lines.append(f"          {fmt(dL, 1)},")
        lines.append(f"          {fmt(g, 2)},")
        lines.append(f"          {fmt(b, 2)}),")
    lines.append("}")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ion", choices=list(IONS))
    ap.add_argument("--E", type=float, help="one energy (keV)")
    ap.add_argument("--ions", type=int, default=4000)
    ap.add_argument("--fe", type=float, default=1., help="factor on the electronic stopping")
    ap.add_argument("--shapes", action="store_true",
                    help="gamma and beta, the electronic stopping calibrated to main.py's Rp (RANGE_SHAPE_SI)")
    ap.add_argument("--srim", nargs="*", metavar="ION=FILE",
                    help="SRIM range tables (e.g. B='Boron in Silicon.txt'): RANGE_SI from them, shapes calibrated to them")
    a = ap.parse_args()
    if a.ion and a.E:
        x, r, back = run(a.ion, a.E, a.ions, fe=a.fe)
        Rp, dR, g, b = moments(x)
        print(f"{a.ion} {a.E:g} keV: Rp {Rp:.2f} nm, dRp {dR:.2f}, dRl {math.sqrt(np.mean(r * r)):.2f}, "
              f"gamma {g:+.3f}, beta {b:.3f}, backscattered {back}")
        sys.exit(0)
    if a.srim is not None:
        ref0 = reference_table(); ref = {}
        for item in a.srim:
            ion, path = item.split("=", 1)
            E, Rp, dR, dL = read_srim(path)
            Es = np.asarray(ENERGIES[ion], float)
            ok = (Es >= E.min()) & (Es <= E.max())
            f = lambda y: list(np.exp(np.interp(np.log(Es[ok]), np.log(E), np.log(y))))
            ref[ion] = (list(Es[ok]), f(Rp), f(dR), f(dL))
            for e, r_, s_, l_ in zip(*ref[ion]):
                i0 = list(ref0[ion][0]).index(e) if ion in ref0 and e in ref0[ion][0] else None
                old = f" (was {ref0[ion][1][i0]:g} / {ref0[ion][2][i0]:g} / {ref0[ion][3][i0]:g})" if i0 is not None else ""
                print(f"# SRIM {ion} {e:g} keV: Rp {r_:.1f}  dRp {s_:.1f}  dRl {l_:.1f}{old}", file=sys.stderr)
        print("RANGE_SI={")
        for ion, (Es, Rp, dR, dL) in ref.items():
            print(f'    "{ion}": ([{",".join(f"{e:g}" for e in Es)}],')
            for v in (Rp, dR):
                print(f'          [{",".join(f"{x:.3g}" for x in v)}],')
            print(f'          [{",".join(f"{x:.3g}" for x in dL)}]),')
        print("}")
        print(shape_literal(shape_table(list(ref), ref, a.ions, log=lambda *m: print(*m, file=sys.stderr))))
        sys.exit(0)
    if a.shapes:
        print(shape_literal(shape_table([a.ion] if a.ion else None, nions=a.ions,
                                        log=lambda *m: print(*m, file=sys.stderr, flush=True))))
        sys.exit(0)
    print(literal(table([a.ion] if a.ion else None, a.ions)))
