"""Simulatoriusz 0.3.3 - hot carriers in a MOSFET: gate current and ageing.

Drift-diffusion gives the field, not the carriers' energy; the lucky-electron
model turns the lateral field along the channel into the share of carriers
that gain enough energy to cross the gate-oxide barrier (Shockley's lucky
electron, in the form of Tam, Ko and Hu 1984):

    dI_g/dx = (I_D / lambda_r) * exp(-Phi_b / (q lambda E_par(x))) * P_ox(x)

lambda = 9.2 nm the electrons' energy-relaxation mean free path, lambda_r =
61.6 nm the redirection length, Phi_b = 3.2 eV the Si/SiO2 conduction-band
barrier lowered by the image force and the oxide field (Phi_b = 3.2 - beta
sqrt(E_ox) - alpha E_ox^(2/3), beta = 2.59e-4 (V cm)^1/2, alpha = 4e-5
(V cm^2)^1/3) - raised by the whole oxide drop where the oxide field pushes
the carriers back - and P_ox = exp(-y_0/lambda_ox) the chance to cross the
image-force well (y_0 = sqrt(q / (16 pi eps_ox E_ox)), lambda_ox = 3.2 nm).
Holes: Phi_b = 4.6 eV, lambda = 5 nm (assumed; the hole gate current is
orders of magnitude below the electrons').

Substrate current, the same model with the impact-ionisation threshold
(Hu et al. 1985): I_sub = C1 I_D (lambda E_m / Phi_i) exp(-Phi_i / (q lambda
E_m)), C1 = 2, Phi_i = 1.3 eV.

Ageing (Hu et al. 1985): the energetic electrons break Si-H bonds at the
interface (Phi_it = 3.7 eV); the interface traps grow as a power of the
stress time

    dN_it(x, t) = K [ t (I_D / W) exp(-Phi_it / (q lambda E_par(x))) ]^n

n = 0.5, K = 4e11 cm^-2 (C/cm)^-n: about 1e11 cm^-2 after three hours of a
typical worst-case stress (I_D / W = 0.5 mA/um, E_m = 3e5 V/cm) - the number
a process sets; give your own K and n.  The traps (acceptor-like above
midgap, donor-like below) go in as interface-trap defects under the gate,
the monitor transfer curve is solved again and V_th (maximum-g_m linear
extrapolation) and g_m,max compared with the fresh device; the lifetime is
the stress time where |dV_th| reaches the criterion (50 mV by default) on
the fitted power law.

0.3.3: calibrate() fits K and n to a measured dV_th(t) of the same stress
and monitor (the traps' shape set by n, their amount by K t^n).
"""
import math
import copy
import numpy as np

Q = 1.602176634e-19
EPS0 = 8.8541878128e-14            # F/cm
EPS_OX, EPS_SI = 3.9, 11.7
LAMBDA = {"n": 9.2e-7, "p": 5.0e-7}     # cm
LAMBDA_R = 61.6e-7
LAMBDA_OX = 3.2e-7
PHI_B = {"n": 3.2, "p": 4.6}
BETA_SL, ALPHA_SL = 2.59e-4, 4.0e-5
PHI_I, C_SUB = 1.3, 2.0
PHI_IT = 3.7
K_IT, N_IT = 4e11, 0.5
DIT_KIND = "Interface traps Si/SiO2 (D_it)"


def _face_gates(cons):
    return [k for k, c in enumerate(cons) if c.bc == 2 and c.face == 2]


def _group(cons, key):
    import main as M
    return M.group_of(cons, key) if key else []


def surface_profile(s, cons, gate=None, depth=60.):
    """The semiconductor under a top-face gate (y = 0): x (nm), the lateral
    field at the surface E_par (V/cm), the field in the oxide (V/cm, + pushes
    electrons to the gate, from Gauss's law at the interface), the surface
    potential and densities; also the 2-D block (z-averaged) down to `depth`
    nm for the gate-current integral.  gate: contact index (default: the first
    top gate).  None without one."""
    import main as M
    gs = _face_gates(cons) if gate is None else [gate]
    if not gs:
        return None
    g = cons[gs[0]]
    x = np.asarray(s["x"], float); y = np.asarray(s["y"], float); z = np.asarray(s["z"], float)
    x0, x1 = x[0] + g.i0p * (x[-1] - x[0]), x[0] + g.i1p * (x[-1] - x[0])
    z0, z1 = z[0] + g.j0p * (z[-1] - z[0]), z[0] + g.j1p * (z[-1] - z[0])
    ii = np.where((x >= x0 - 1e-6) & (x <= x1 + 1e-6))[0]
    ll = np.where((z >= z0 - 1e-6) & (z <= z1 + 1e-6))[0]
    if len(ii) < 2 or not len(ll):
        return None
    Ex, Ey, Ez = (np.nan_to_num(np.asarray(F, float)) for F in M.efield(s))
    kind = np.rint(np.asarray(s["kind"], float)).astype(int)
    j = 0                                                   # the first semiconductor row under the gate
    while j < len(y) - 1 and not (kind[np.ix_(ll, [j], ii)] == 0).any():
        j += 1
    jj = np.where((y >= y[j] - 1e-9) & (y <= y[j] + depth))[0]
    def blk(F):
        return np.nanmean(np.asarray(F, float)[np.ix_(ll, jj, ii)], axis=0)       # (len(jj), len(ii))
    Exb, Eyb, Ezb = blk(Ex), blk(Ey), blk(Ez)
    Jn = [blk(np.nan_to_num(np.asarray(s[k], float))) for k in ("Jnx", "Jny", "Jnz")]
    Jt = [blk(np.nan_to_num(np.asarray(s[k], float))) for k in ("Jx", "Jy", "Jz")]
    Jp = [a - b for a, b in zip(Jt, Jn)]
    semi = blk((kind == 0).astype(float)) > 0.5
    phi = blk(s["phi"])
    Epar = np.sqrt(Exb[0] ** 2 + Ezb[0] ** 2)          # replaced by the accelerating field in lucky()
    Eox = (EPS_SI / EPS_OX) * Eyb[0]
    return dict(x=x[ii], yb=y[jj] - y[j], Ex=Exb, Ey=Eyb, Ez=Ezb, Jn=Jn, Jp=Jp, semi=semi, phib_=phi,
                Epar=Epar, Eox=Eox, psi=phi[0], n=blk(s["n"])[0], p=blk(s["p"])[0], gate=gs[0],
                tox=float(g.eot()) * 1e-7, W=(z[ll[-1]] - z[ll[0]] if len(ll) > 1 else (z[-1] - z[0]) or 1.) * 1e-7)


E_TAIL = 0.1      # eV: the high-energy tail beyond the potential drop (electron-electron scattering), assumed


def _integ(f, c, axis=-1):
    return np.trapezoid(f, c, axis=axis) if hasattr(np, "trapezoid") else np.trapz(f, c, axis=axis)


def lucky(s, cons, drain=None, gate=None, carrier=None):
    """Lucky-carrier gate current of a solution (A, per the simulated width)
    and its profile along the channel; also the substrate current estimate.

    I_g = W  integral  |J| / lambda_r  P_E  exp(-y / lambda)  P_ox  F_V  dx dy

    over the semiconductor under the gate (y the depth below the interface):
    P_E = exp(-Phi_b / (q lambda E_J)) the chance to gain Phi_b in the field
    along the current E_J (where it accelerates the carrier, and at most dV /
    lambda, dV the potential drop crossed since the source barrier), exp(-y / lambda) to reach the interface without a
    collision after the redirection, P_ox to cross the image-force well; F_V
    = min(1, exp(-(Phi_b - q dV) / E_tail)) keeps the energy within the
    potential drop dV the carrier has crossed since the source barrier (the
    plain lucky-electron model ignores it and overestimates the gate current
    when V_D < Phi_b / q).  drain: a contact or net name (default: the
    ohmic contact with the largest current).  carrier 'n' or 'p' (default:
    what the surface holds)."""
    sp = surface_profile(s, cons, gate)
    if sp is None:
        raise ValueError("no gate on the top face (y = 0): the hot-carrier model needs a planar MOSFET")
    I = np.asarray(s["I"], float)
    if drain:
        idx = _group(cons, drain)
    else:
        oh = [k for k, c in enumerate(cons) if c.bc != 2 and c.face != 3]
        idx = [max(oh, key=lambda k: abs(I[k]))] if oh else []
    if not idx:
        raise ValueError(f"no drain contact '{drain}'")
    ID = abs(float(I[idx].sum()))
    if carrier is None:
        carrier = "n" if np.nanmedian(sp["n"]) >= np.nanmedian(sp["p"]) else "p"
    lam = LAMBDA[carrier]
    sign = 1. if carrier == "n" else -1.
    Eo = sign * sp["Eox"]                                  # + attracts the carrier to the gate
    fav = Eo > 0.
    Ea = np.maximum(np.abs(Eo), 1e3)
    phib = np.where(fav, PHI_B[carrier] - BETA_SL * np.sqrt(Ea) - ALPHA_SL * Ea ** (2. / 3.),
                    PHI_B[carrier] + np.abs(Eo) * sp["tox"])
    y0 = np.sqrt(Q / (16. * math.pi * EPS_OX * EPS0 * Ea))
    Pox = np.where(fav, np.exp(-y0 / LAMBDA_OX), math.exp(-sp["tox"] / LAMBDA_OX))
    J = sp["Jn"] if carrier == "n" else sp["Jp"]
    Jm = np.sqrt(J[0] ** 2 + J[1] ** 2 + J[2] ** 2)
    # the field that heats the carrier: its component along the current, where it accelerates (E.J > 0
    # for both electrons and holes); the built-in field at the source junction slows them down
    EJ = np.maximum(sp["Ex"] * J[0] + sp["Ey"] * J[1] + sp["Ez"] * J[2], 0.) / np.maximum(Jm, 1e-300)
    # ... and a carrier holds at most the potential drop dV it has crossed since the source barrier: the
    # mean energy lambda E of the lucky-electron model is capped there (E_eff = min(E_J, dV / lambda)), so
    # a sharp but small step (a doping edge at the source) heats nothing
    phi = sp["phib_"]; ref = np.nanmin(sp["psi"]) if carrier == "n" else np.nanmax(sp["psi"])
    dV = np.maximum(sign * (phi - ref), 0.)
    # energy relaxation along the channel: dw/dx = q E_J - w / lambda (w = q lambda E in a uniform
    # field, the lucky-electron mean energy), so the carriers keep their energy for about lambda past
    # the field peak; then the cap w <= q dV
    xc = sp["x"] * 1e-7
    fwd = int(np.nanargmax(sign * (sp["psi"] - ref))) >= len(xc) // 2       # the drain on the right
    w = np.zeros_like(EJ); order = range(len(xc)) if fwd else range(len(xc) - 1, -1, -1)
    prev = None
    for i in order:
        if prev is None:
            w[:, i] = lam * EJ[:, i]
        else:
            a = math.exp(-abs(xc[i] - xc[prev]) / lam)
            w[:, i] = w[:, prev] * a + lam * 0.5 * (EJ[:, i] + EJ[:, prev]) * (1. - a)
        prev = i
    w = np.minimum(w, dV)
    EJ = w / lam                                            # the effective heating field
    sp = dict(sp, Epar=EJ[0])
    PE = np.exp(-phib[None, :] / (lam * np.maximum(EJ, 1.)))
    FV = np.minimum(1., np.exp(-(phib[None, :] - dV) / E_TAIL))
    Py = np.exp(-(sp["yb"] * 1e-7)[:, None] / lam)
    dens = np.where(sp["semi"] & (Jm > 0), Jm / LAMBDA_R * PE * Py * Pox[None, :] * FV, 0.)       # A/cm^3
    yc = sp["yb"] * 1e-7
    dIg = sp["W"] * (_integ(dens, yc, axis=0) if len(yc) > 1 else dens[0] * 1e-7)             # A/cm along x
    Ig = float(_integ(dIg, xc))
    Em = float(np.max(sp["Epar"])); km = int(np.argmax(sp["Epar"]))
    dVm = float(np.nanmax(sign * (sp["psi"] - ref)))
    lam_n = lam
    Isub = C_SUB * ID * (lam_n * Em / PHI_I) * math.exp(-PHI_I / (lam_n * max(Em, 1.))) * \
        min(1., math.exp(-(PHI_I - dVm) / E_TAIL))
    bulk = [k for k, c in enumerate(cons) if c.face == 3 and c.bc != 2]
    Isub_sim = abs(float(I[bulk].sum())) if bulk else float("nan")
    return dict(sp, carrier=carrier, ID=ID, drain=idx, phib=phib, Pox=Pox, dIg=dIg, Ig=Ig, Em=Em, dVm=dVm,
                x_Em=float(sp["x"][km]), Isub=Isub, Isub_sim=Isub_sim,
                below=bool(dVm < float(np.min(phib))), ratio=Ig / Isub if Isub > 0 else float("nan"))


def lucky_text(r, W_nm=None):
    W = f" per {W_nm:g} nm" if W_nm else ""
    c = "electron" if r["carrier"] == "n" else "hole"
    t = [f"Lucky-{c} gate current {r['Ig']:.3e} A{W} (I_g / I_D = {r['Ig'] / max(r['ID'], 1e-300):.2e})",
         f"Barrier at the interface {np.min(r['phib']):.2f}-{np.max(r['phib']):.2f} eV; the largest potential drop a "
         f"carrier crosses is {r['dVm']:.2f} V" + (" - below the barrier: only the energy tail beyond it is injected "
         "(gate tunnelling, if switched on, is usually far larger here)" if r["below"] else ""),
         f"Peak lateral field {r['Em']:.3g} V/cm at x = {r['x_Em']:.1f} nm (the drain end of the channel)",
         f"Substrate current, lucky-electron estimate {r['Isub']:.3e} A (I_sub / I_D = {r['Isub'] / max(r['ID'], 1e-300):.2e})"
         + (f"; the bulk contact carries {r['Isub_sim']:.3e} A in the solution" if r["Isub_sim"] == r["Isub_sim"] else ""),
         f"I_g / I_sub = {r['ratio']:.2e}"]
    return "\n".join(t)


def dnit_profile(r, t_s, K=K_IT, n=N_IT, W_cm=None):
    """Interface traps generated after t_s seconds of the stress r (lucky()):
    cm^-2 along r['x']."""
    W = W_cm or 1e-4
    lam = LAMBDA["n"]
    R = (r["ID"] / W) * np.exp(-PHI_IT / (lam * np.maximum(r["Epar"], 1.)))
    return K * (R * t_s) ** n


def dit_defects(r, dN, Lz, label="hot-carrier damage"):
    """Interface-trap boxes under the gate for a dN_it profile (cm^-2 on the
    nodes r['x']): one box per node, from midpoint to midpoint, D_it =
    dN / 1.12 eV (spread evenly across the gap)."""
    import semidefects as SD
    x = np.asarray(r["x"], float); dN = np.asarray(dN, float)
    top = float(np.max(dN)) if len(dN) else 0.
    if not top > 0.:
        return []
    mid = 0.5 * (x[1:] + x[:-1])
    lo = np.r_[x[0] - 0.5, mid]; hi = np.r_[mid, x[-1] + 0.5]
    out = []
    for k in range(len(x)):
        if dN[k] < 1e-3 * top or dN[k] < 1e6:
            continue
        out.append(SD.Defect(kind=DIT_KIND, shape="box", x=0.5 * (lo[k] + hi[k]), y=0., z=0.5 * Lz, a=hi[k] - lo[k],
                             b=4., c=1.02 * Lz, dit=dN[k] / 1.12, label=label, group=label))
    return out


def vth_gm(V, I, Vd=0.05):
    """V_th by linear extrapolation at the maximum transconductance, g_m,max."""
    V = np.asarray(V, float); I = np.abs(np.asarray(I, float))
    if len(V) < 4:
        return float("nan"), float("nan")
    o = np.argsort(V); V, I = V[o], I[o]
    gm = np.gradient(I, V); k = int(np.argmax(gm))
    if not gm[k] > 0:
        return float("nan"), float("nan")
    return float(V[k] - I[k] / gm[k] - 0.5 * Vd), float(gm[k])


def fit_life(ts, vals, crit):
    """Stress time where |val| reaches crit on a power law fitted to the
    points that grow (NaN without a growing trend)."""
    pts = [(t_, abs(v)) for t_, v in zip(ts, vals) if v == v and abs(v) > 1e-6 and t_ > 0]
    if len(pts) < 2:
        return float("nan")
    lt = np.log10([p_[0] for p_ in pts]); lv = np.log10([p_[1] for p_ in pts])
    a, b = np.polyfit(lt, lv, 1)
    if not a > 0.05:
        return float("nan")
    return float(10 ** ((math.log10(crit) - b) / a))


def _ageing_parts(t, solver, models, T, graded, gate, drain, stress, monitor, reverse=False, job=None, log=None):
    """The stress solve (lucky()), the fresh monitor curve and a function that
    solves the monitor curve again with a dN_it profile under the gate."""
    import main as M
    log = log or (lambda *a: None)
    t = copy.deepcopy(t)
    cons = t["cons"]
    gi = M.group_of(cons, gate); di = M.group_of(cons, drain)
    if not gi or not di:
        raise ValueError(f"gate '{gate}' or drain '{drain}' is not a contact or net of this device")
    pmos = sum(c.V for c in [cons[k] for k in di]) < 0 or stress[1] < 0
    def bias(VG, VD):
        v = [float(c.V) for c in cons]
        for k in range(len(cons)):
            if k in gi: v[k] = VG
            elif k in di: v[k] = VD
            elif cons[k].bc != 2: v[k] = 0.
        return v
    src = [k for k, c in enumerate(cons) if c.bc != 2 and c.face != 3 and k not in gi and k not in di]
    if reverse and not src:
        raise ValueError("a reverse monitor needs a source contact besides the drain")
    def monitor_curve(tt, tag):
        M.setup_device(tt, solver=solver, models=models, T=T, graded=graded)
        VD, V0, V1, N = monitor
        v = bias(V0, VD)
        rd = di
        if reverse:
            for k in di: v[k] = 0.
            for k in src: v[k] = VD
            rd = src
        ok, _ = M.run_point(tt["cons"], [], job, v)
        R = M.run_sweep(tt["cons"], gi, V0, V1, int(N), job=job, vapp=v, refine=False)
        Id = np.asarray(R["I"])[:, rd].sum(axis=1)
        ok_ = np.asarray(R["conv"], bool)
        vt, gm = vth_gm(np.asarray(R["V"])[ok_], Id[ok_], VD)
        log(f"{tag}: V_th {vt:.4f} V, g_m,max {gm:.3e} S")
        return dict(V=np.asarray(R["V"]), I=Id, Vth=vt, gm=gm, conv=ok_)
    log("stress bias: solving ...")
    M.setup_device(t, solver=solver, models=models, T=T, graded=graded)
    ok, _ = M.run_point(cons, [], job, bias(*stress))
    s = M.pull(); s["dev"] = dict(regs=t["regs"], cons=cons, L=(t["Lx"], t["Ly"], t["Lz"]))
    r = lucky(s, cons, drain=drain, gate=gi[0], carrier="p" if pmos else "n")
    r["stress_ok"] = bool(ok)
    log(lucky_text(r))
    fresh = monitor_curve(t, "fresh")
    def damaged(dN, tag):
        tt = copy.deepcopy(t)
        tt["defects"] = list(tt.get("defects") or []) + dit_defects(r, dN, t["Lz"])
        return monitor_curve(tt, tag)
    return r, fresh, damaged, pmos


def ageing(t, solver, models, T, graded, gate, drain, stress, monitor, times, K=K_IT, n=N_IT, crit=0.05,
           crit_gm=0.1, reverse=False, job=None, log=None, on_step=None):
    """Hot-carrier ageing of a planar MOSFET.  gate, drain: contact or net
    names; stress = (V_G, V_D) of the stress; monitor = (V_D, V_G0, V_G1, N)
    the transfer curve read after each stress time (s, ascending); reverse:
    read it with source and drain swapped (the damage at the stressed drain
    then sits at the monitor's source, where it moves V_th).  Returns
    dict(fresh, rows [dict(t, dVth, dgm, Nit_max)], lucky, lifetime ...)."""
    r, fresh, damaged, pmos = _ageing_parts(t, solver, models, T, graded, gate, drain, stress, monitor,
                                            reverse, job, log)
    if on_step: on_step(0, fresh)
    rows = []
    W_cm = t["Lz"] * 1e-7
    for k, ts in enumerate(times):
        if job is not None and getattr(job, "stop", False):
            break
        dN = dnit_profile(r, ts, K, n, W_cm)
        m = damaged(dN, f"after {ts:g} s")
        row = dict(t=float(ts), Nit_max=float(np.max(dN)), dVth=m["Vth"] - fresh["Vth"],
                   dgm=(m["gm"] - fresh["gm"]) / fresh["gm"] if fresh["gm"] else float("nan"), curve=m, dN=dN)
        rows.append(row)
        if on_step: on_step(k + 1, row)
    life = fit_life([q["t"] for q in rows], [q["dVth"] for q in rows], crit)
    life_gm = fit_life([q["t"] for q in rows], [q["dgm"] for q in rows], crit_gm)
    return dict(fresh=fresh, rows=rows, lucky=r, lifetime=life, lifetime_gm=life_gm, crit=crit, crit_gm=crit_gm,
                K=K, n=n, stress=tuple(stress), reverse=bool(reverse),
                monitor=tuple(monitor), pmos=pmos)


def read_measured(src):
    """Measured degradation: [(t_s, dVth_V)] from 't:dV, t:dV, ...' (V) or a
    CSV / text file of two columns (stress time s, dV_th V; '#' comments, a
    header line, ',' ';' or blanks between)."""
    import os, re
    txt = str(src)
    if os.path.isfile(txt):
        rows = []; ct, cv = 0, 1
        for line in open(txt, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if not line:
                continue
            f = [x for x in re.split(r"[,;\s]+", line) if x]
            try:
                rows.append((float(f[ct]), float(f[cv])))
            except (ValueError, IndexError):
                low = [x.lower() for x in f]              # a header: find the dV_th column (an ageing CSV too)
                hit = [k for k, x in enumerate(low) if "dvth" in x or "dv_th" in x]
                if hit and not rows:
                    cv = hit[0]; ct = next((k for k, x in enumerate(low) if x in ("t", "t_s", "time", "time_s")), 0)
    else:
        rows = []
        for pair in re.split(r"[,;\s]+", txt.strip()):
            if not pair:
                continue
            a, _, b = pair.partition(":")
            try:
                rows.append((float(a), float(b)))
            except ValueError:
                raise ValueError(f"measured points: 't:dVth' pairs (s:V), e.g. '100:0.004, 1000:0.011' - not '{pair}'")
    rows = sorted((t_, v) for t_, v in rows if t_ > 0 and v == v and abs(v) > 0)
    if len(rows) < 2:
        raise ValueError("measured points: two (stress time, dV_th) pairs at least, with dV_th not 0")
    return rows


def calibrate(t, solver, models, T, graded, gate, drain, stress, monitor, meas, n0=None, reverse=False,
              job=None, log=None, iters=4, ngrid=5):
    """0.3.3: fit Hu's K and n to measured dV_th(t) of the same stress and
    monitor.  For an exponent n the traps' shape along the channel is fixed
    (R(x)^n) and only their amount A = K t^n grows; the simulated |dV_th| is
    a smooth rising function g_n(A), mapped on `ngrid` amounts (monitor
    curves) across the measured range.  The measured points' power-law slope
    m gives n = m / (d ln g / d ln A) (repeated until n settles), then K is the
    least-squares fit of ln|dV_th| = ln g_n(K t^n).  Returns dict(K, n, rows
    [dict(t, meas, fit)], rms (decades), slope m, grid, fresh, lucky ...)."""
    log = log or (lambda *a: None)
    meas = sorted((float(a), abs(float(b))) for a, b in meas)
    tm = np.array([a for a, _ in meas]); vm = np.array([b for _, b in meas])
    m, _ = np.polyfit(np.log(tm), np.log(vm), 1)
    r, fresh, damaged, pmos = _ageing_parts(t, solver, models, T, graded, gate, drain, stress, monitor,
                                            reverse, job, log)
    W_cm = t["Lz"] * 1e-7
    n = float(n0) if n0 else float(min(max(m, 0.05), 1.5))
    hist = []
    def g_of(A, n_):
        dN = dnit_profile(r, 1., A, n_, W_cm)               # A R(x)^n
        c = damaged(dN, f"n = {n_:.3f}, K t^n = {A:.3g}")
        return abs(c["Vth"] - fresh["Vth"]), c
    for it in range(iters):
        if job is not None and getattr(job, "stop", False):
            break
        # one amount first, then a grid around the measured range (g is close to linear in A)
        A1 = K_IT * float(np.exp(np.mean(np.log(tm)))) ** n
        g1, _ = g_of(A1, n)
        if not g1 > 0:
            raise ValueError("the interface traps do not move V_th at this stress / monitor (try the reverse monitor)")
        lo, hi = A1 * vm.min() / g1 / 2., A1 * vm.max() / g1 * 2.
        As = np.geomspace(lo, hi, ngrid)
        gs = np.array([g_of(A, n)[0] for A in As])
        ok = gs > 0
        la, lg = np.log(As[ok]), np.log(gs[ok])
        p = float(np.polyfit(la, lg, 1)[0])                 # the local exponent of g (about 1)
        n_new = float(min(max(m / p, 0.02), 2.))
        hist.append(dict(n=n, p=p, n_new=n_new, A=As.tolist(), g=gs.tolist()))
        log(f"fit {it + 1}: d ln dV_th / d ln A = {p:.3f}, measured slope {m:.3f} -> n = {n_new:.4f}")
        done = abs(n_new - n) < 2e-3 if n0 is None else True
        if n0 is None:
            n = n_new
        if done:
            break
    G = hist[-1]; la = np.log(G["A"]); lg = np.log(np.maximum(G["g"], 1e-30))
    if n0 is None and abs(G["n"] - n) > 1e-9:                  # the last grid was made at the previous n
        n = G["n"]
    # invert ln g = f(ln A) (linear extrapolation past the grid) and fit ln K
    o = np.argsort(lg); lgs, las = lg[o], la[o]
    def inv(v):
        x = math.log(v)
        if x <= lgs[0]: return las[0] + (x - lgs[0]) * (las[1] - las[0]) / (lgs[1] - lgs[0])
        if x >= lgs[-1]: return las[-1] + (x - lgs[-1]) * (las[-1] - las[-2]) / (lgs[-1] - lgs[-2])
        return float(np.interp(x, lgs, las))
    def fwd(lA):
        if lA <= las[0]: return lgs[0] + (lA - las[0]) * (lgs[1] - lgs[0]) / (las[1] - las[0])
        if lA >= las[-1]: return lgs[-1] + (lA - las[-1]) * (lgs[-1] - lgs[-2]) / (las[-1] - las[-2])
        return float(np.interp(lA, las, lgs))
    lK = float(np.mean([inv(v) - n * math.log(t_) for t_, v in zip(tm, vm)]))
    for _ in range(20):                                       # Gauss-Newton on ln|dV| (g is near linear: 1-2 steps)
        res = np.array([fwd(lK + n * math.log(t_)) - math.log(v) for t_, v in zip(tm, vm)])
        h = 1e-4
        J = np.array([(fwd(lK + h + n * math.log(t_)) - fwd(lK - h + n * math.log(t_))) / (2 * h) for t_ in tm])
        step = -float(J @ res) / float(J @ J)
        lK += step
        if abs(step) < 1e-9:
            break
    K = float(math.exp(lK))
    fit = [float(math.exp(fwd(lK + n * math.log(t_)))) for t_ in tm]
    rms = float(np.sqrt(np.mean((np.log10(fit) - np.log10(vm)) ** 2)))
    return dict(K=K, n=n, slope=float(m), rows=[dict(t=float(a), meas=float(b), fit=f) for a, b, f in zip(tm, vm, fit)],
                rms=rms, grid=hist, fresh=fresh, lucky=r, stress=tuple(stress), monitor=tuple(monitor),
                reverse=bool(reverse), pmos=pmos, fixed_n=bool(n0))


def calibrate_text(C):
    t = [f"Hu's ageing law fitted to {len(C['rows'])} measured points (stress V_G = {C['stress'][0]:g} V, "
         f"V_D = {C['stress'][1]:g} V; monitor V_D = {C['monitor'][0]:g} V"
         + (", source and drain swapped" if C.get("reverse") else "") + ")",
         f"  K = {C['K']:.4g} cm^-2 (C/cm)^-n,  n = {C['n']:.4f}" + (" (given)" if C.get("fixed_n") else "")
         + f"   (measured log-log slope {C['slope']:.3f})",
         f"  rms misfit {C['rms']:.3f} decades of |dV_th|", "",
         f"{'stress time (s)':>16} {'measured (mV)':>14} {'fitted (mV)':>12}"]
    for q in C["rows"]:
        t.append(f"{q['t']:16.4g} {1e3 * q['meas']:14.3f} {1e3 * q['fit']:12.3f}")
    t += ["", "Use them as the Damage K and n of 'Run ageing' (or agent hot --K --n) for other biases."]
    return "\n".join(t)


def ageing_text(A):
    r = A["lucky"]
    t = [f"Stress V_G = {A['stress'][0]:g} V, V_D = {A['stress'][1]:g} V: I_D = {r['ID']:.3e} A, peak lateral field "
         f"{r['Em']:.3g} V/cm, lucky-{'electron' if r['carrier'] == 'n' else 'hole'} gate current {r['Ig']:.3e} A",
         f"Monitor{' (source and drain swapped)' if A.get('reverse') else ''}: V_D = {A['monitor'][0]:g} V, "
         f"V_G {A['monitor'][1]:g} to {A['monitor'][2]:g} V; fresh V_th "
         f"{A['fresh']['Vth']:.4f} V, g_m,max {A['fresh']['gm']:.4e} S",
         f"Damage model: dN_it = {A['K']:.2g} [t I_D/W exp(-{PHI_IT} eV / q lambda E)]^{A['n']:g}",
         "", f"{'stress time (s)':>16} {'N_it max (cm^-2)':>17} {'dV_th (mV)':>11} {'dg_m (%)':>9}"]
    for q in A["rows"]:
        t.append(f"{q['t']:16.3g} {q['Nit_max']:17.3e} {1e3 * q['dVth']:11.2f} {100 * q['dgm']:9.2f}")
    def life(L):
        return f"{L:.3g} s ({L / 3.156e7:.3g} years) on the fitted power law" if L == L else "no growing trend in these points"
    t += ["", f"Lifetime to |dV_th| = {1e3 * A['crit']:g} mV: " + life(A["lifetime"]),
          f"Lifetime to |dg_m| = {100 * A['crit_gm']:g} %: " + life(A.get("lifetime_gm", float("nan"))),
          "" if A.get("reverse") else "The damage sits at the drain end: a forward monitor sees it mostly in g_m; "
          "a reverse monitor (source and drain swapped) shows it in V_th."]
    return "\n".join(t)
