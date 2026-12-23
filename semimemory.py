# -*- coding: utf-8 -*-
"""Simulatoriusz 0.3.2 - memory cells: NAND floating gate, charge trap, 6T SRAM.

Floating gate (and the trap layer of a charge-trap cell) on the drift-diffusion
solver: the stored charge is fixed charge in the storage region of the device
(the floating gate is a 'Metal (incl.)' region: eps_r 1e3 makes it an
equipotential that keeps the charge put in it, as a floating n+ poly gate).
Each program, erase or retention step solves the cell's electrostatics with
the present charge (2-D, both junctions, the gate edges' fringing fields), then
reads every column of the stack under the gate - the semiconductor surface, the
tunnel layers, the storage layer, the blocking layers, the control gate - and
gives each column its tunnelling currents:

    J = (4 pi q m_s kT / h^3) Int T(E) [ln(1 + e^((E_F1 - E)/kT)) - ln(1 + e^((E_F2 - E)/kT))] dE

(Tsu and Esaki 1973) with the WKB transmission T(E) = exp(-2 Int kappa dx)
through the trapezoids of the layers (the solver's own band offsets and
tunnelling masses: SiO2 3.10 eV to silicon's conduction band, 0.42 m0; Al2O3
2.70 eV, 0.35 m0; HfO2 1.50 eV, 0.18 m0; Si3N4 2.00 eV, 0.50 m0), electrons
from the semiconductor's conduction band (its quasi-Fermi level at the
surface) and holes from its valence band, a conductor's Fermi sea on the
storage and gate sides; one formula covers direct and Fowler-Nordheim
tunnelling and their temperature dependence.  The charge is integrated in time
between two solves with the columns' potentials moved linearly with the charge
(their sensitivities from a second solve), steps of at most 5 mV on the
floating gate; the solve is repeated whenever the floating gate has moved
100 mV.

The threshold voltage seen from the control gate: a transfer curve I_D(V_CG)
at the read bias with the charge in place (constant current I_read), and in
between the coupling relation dV_th = -dQ / C_CG with C_CG = alpha_G C_T
measured at the threshold bias by perturbation (alpha_G = dV_FG/dV_CG, C_T =
dQ/dV_FG), checked against the transfer curves at the ends.

Charge trap (SONOS, TANOS): see ct_* below; 6T SRAM: see sram_* below.
"""
import math
import copy
import numpy as np

Q = 1.602176634e-19
KB = 8.617333262e-5                 # eV/K
H = 6.62607015e-34
HBAR = H / (2. * math.pi)
M0 = 9.1093837015e-31
EPS0 = 8.8541878128e-12             # F/m
# insulators as the solver core has them (semiconductor_3d.c, mat_init): affinity (eV), gap (eV),
# eps_r, tunnelling masses (electrons, holes; m0)
INS = {"SiO2": (0.95, 9.0, 3.9, 0.42, 0.33), "Al2O3": (1.35, 6.8, 9.0, 0.35, 0.35),
       "HfO2": (2.55, 5.8, 22.0, 0.18, 0.20), "Si3N4": (2.05, 5.1, 7.5, 0.50, 0.50)}
MS = 0.5                            # supply mass (m0), as the core's gate tunnelling for silicon
DV_STEP = 5e-3                      # V: largest floating-gate step of the time integration
DV_SOLVE = 0.1                      # V: the floating gate moves this much -> solve the cell again
DV_SENS = 1.0                       # V: ... this much -> measure the sensitivities again
V_TH = 1e5                          # m/s: thermal velocity, capture at the trap layer's edges


# ─── tunnelling through a stack of insulators ───────────────────────────────
def _wkb(mt, L, u0, u1):
    """2 Int kappa dx over a layer of thickness L (m) whose barrier (eV above
    the carrier's energy) runs linearly from u0 to u1 (arrays)."""
    a = np.maximum(u0, 0.); b = np.maximum(u1, 0.)
    du = u1 - u0
    c = 2. * math.sqrt(2. * mt * M0 * Q) / HBAR
    small = np.abs(du) < 1e-9 * (a + b + 1e-30)
    with np.errstate(divide="ignore", invalid="ignore"):
        I = np.where(small, L * np.sqrt(0.5 * (a + b)), L * (2. / 3.) * (b * np.sqrt(b) - a * np.sqrt(a)) / np.where(small, 1., du))
    return c * I


def transmission(E, layers, hole=False):
    """WKB transmission at the energies E (eV, shape (nc, ne)) through layers
    [(material, t (m), Ec0, Ec1)]: Ec0, Ec1 (eV, shape (nc,)) the insulator's
    conduction band at its two ends."""
    s = np.zeros(E.shape)
    for mat, tl, e0, e1 in layers:
        chi, eg, _, me, mh = INS[mat]
        e0 = np.asarray(e0, float)[:, None]; e1 = np.asarray(e1, float)[:, None]
        if hole:
            u0, u1 = E - (e0 - eg), E - (e1 - eg)
        else:
            u0, u1 = e0 - E, e1 - E
        s = s + _wkb(mh if hole else me, tl, u0, u1)
    return np.exp(-np.minimum(s, 745.))


def te_flux(layers, Eb1, EF1, Eb2, EF2, kT, hole=False, ms=MS, ne=241, span=2.0):
    """Net carrier flux 1 -> 2 (1/m^2 s, per column) through the layers by
    Tsu-Esaki.  Electrons: Eb = the band bottom of each side (-inf for a
    conductor), EF its Fermi level (eV); holes: Eb = the valence-band top (+inf
    for a conductor).  Vectorised over the columns (arrays of shape (nc,))."""
    Eb1, EF1, Eb2, EF2 = (np.atleast_1d(np.asarray(a, float)) for a in (Eb1, EF1, Eb2, EF2))
    nc = max(len(Eb1), len(EF1), len(Eb2), len(EF2))
    Eb1, EF1, Eb2, EF2 = (np.broadcast_to(a, (nc,)) for a in (Eb1, EF1, Eb2, EF2))
    sg = -1. if hole else 1.
    # electrons integrate upwards from the higher band bottom, holes downwards from the lower top
    if hole:
        bot = np.minimum(Eb1, Eb2); top_f = np.minimum(EF1, EF2) - 30. * kT
        lo = np.minimum(bot, np.maximum(EF1, EF2) + span)
        a, b = top_f, lo                         # integrate from a (deep in the supply) to b
        a = np.minimum(a, b)
    else:
        bot = np.maximum(Eb1, Eb2)
        a = np.maximum(bot, np.minimum(EF1, EF2) - span)
        b = np.maximum(EF1, EF2) + 30. * kT
        b = np.maximum(b, a)
    k = np.linspace(0., 1., ne)
    E = a[:, None] + (b - a)[:, None] * k[None, :]
    Tr = transmission(E, layers, hole)
    x1 = sg * (EF1[:, None] - E) / kT; x2 = sg * (EF2[:, None] - E) / kT
    f = Tr * (np.logaddexp(0., x1) - np.logaddexp(0., x2))
    w = np.ones(ne); w[1:-1:2] = 4.; w[2:-1:2] = 2.
    integ = (f * w).sum(axis=1) * np.abs(b - a) / (3. * (ne - 1))
    pref = 4. * math.pi * ms * M0 * Q * Q * kT / H ** 3
    return pref * integ


def fn_analytic(E_vcm, phiB=3.10, mox=0.42, ms=MS):
    """Fowler-Nordheim current density (A/cm^2) at the oxide field E (V/cm),
    T = 0, a triangular barrier phiB (eV): J = A E^2 exp(-B/E), A = q^3 (m_s/
    m_ox) / (8 pi h phiB), B = 8 pi sqrt(2 m_ox q) phiB^1.5 / (3 h) - the
    check of te_flux."""
    A = Q ** 3 / (8. * math.pi * H * phiB * Q) * (ms / mox)             # A/V^2
    B = 8. * math.pi * math.sqrt(2. * mox * M0 * Q) * phiB ** 1.5 / (3. * H) * 1e-2   # V/cm
    E = np.asarray(E_vcm, float)
    return A * E ** 2 * np.exp(-B / E)


def layer_potentials(stack, psi_a, psi_b):
    """1-D potentials through a stack [(mat, t m)] whose ends sit at psi_a
    (first layer's side) and psi_b: the interface potentials (list of arrays)
    and the displacement D (C/m^2 per V of eps0: psi drop per F/m)."""
    R = sum(tl / (INS[m][2] * EPS0) for m, tl in stack)
    D = (np.asarray(psi_b, float) - np.asarray(psi_a, float)) / R
    out = [np.asarray(psi_a, float)]
    for m, tl in stack:
        out.append(out[-1] + D * tl / (INS[m][2] * EPS0))
    return out, D


def stack_layers(stack, psis, flip=False):
    """(material, t, Ec0, Ec1) of the stack for transmission(): conduction band
    -psi - chi at both ends of each layer (in the order of the stack, or
    reversed with flip)."""
    L = []
    for q, (m, tl) in enumerate(stack):
        chi = INS[m][0]
        L.append((m, tl, -psis[q] - chi, -psis[q + 1] - chi))
    if flip:
        L = [(m, tl, e1, e0) for m, tl, e0, e1 in reversed(L)]
    return L


# ─── the cell in the solver ─────────────────────────────────────────────────
def _vol1(c):
    c = np.asarray(c, float)
    w = np.zeros(len(c))
    if len(c) > 1:
        w[1:-1] = 0.5 * (c[2:] - c[:-2]); w[0] = 0.5 * (c[1] - c[0]); w[-1] = 0.5 * (c[-1] - c[-2])
    return w


def _stack_at(regs, x, z, ya, yb, step=0.02):
    """Insulator layers between y = ya and yb (nm) at (x, z) from the region
    boxes (later regions win): [(material, thickness m)] from ya to yb."""
    ys = np.arange(ya + 0.5 * step, yb, step)
    mats = []
    for y in ys:
        m = None
        for r in regs:
            if r.x0 <= x < r.x1 and r.y0 <= y < r.y1 and r.z0 <= z < r.z1:
                m = r.mat
        mats.append(m)
    out = []
    for m in mats:
        if out and out[-1][0] == m:
            out[-1][1] += step
        else:
            out.append([m, step])
    return [(m, round(tl, 6) * 1e-9) for m, tl in out if m is not None]


class Cell:
    """A memory cell of a template/device dict with t['memory'] (see main.py,
    _mem_stack): the storage region, the control gate and the terminals; set up
    in the solver core by setup()."""

    def __init__(self, t, solver=None, models=None, T=300., graded=True, log=None, job=None):
        import main as M
        self.M = M
        self.t = copy.deepcopy(t)
        self.mem = dict(self.t.get("memory") or {})
        if not self.mem:
            raise ValueError("this device is not a memory cell (no 'memory' entry: start from a memory template)")
        self.kind = self.mem.get("kind", "fg")
        self.solver = solver or (2000, 1000, 500, 1e-8, 1e-6, 1., 1.)
        self.models = int(self.t.get("models", 7) if models is None else models)
        self.T = float(T); self.graded = graded
        self.log = log or (lambda *a: None); self.job = job
        regs = self.t["regs"]; cons = self.t["cons"]
        si = [k for k, r in enumerate(regs) if r.label == self.mem["store"]]
        if not si:
            raise ValueError(f"no region '{self.mem['store']}' (the storage layer) in this device")
        self.si = si[-1]; self.sreg = regs[self.si]
        def ci(key):
            g = M.group_of(cons, self.mem.get(key, ""))
            if not g:
                raise ValueError(f"no contact or net '{self.mem.get(key)}' ({key}) in this device")
            return g
        self.gate = ci("gate"); self.src = ci("source"); self.drn = ci("drain")
        self.bulk = M.group_of(cons, self.mem.get("bulk", "")) or []
        self.wf = float(self.mem.get("wf", 4.05))
        self.pm_g = float(cons[self.gate[0]].pm)
        self.Q = 0.                       # stored charge (C per cell) now in the core
        self.state = None

    # ── set-up: storage nodes and the columns of the stack ──
    def setup(self, T=None, keep=False):
        """Set the device up in the core (at temperature T); keep: the trap
        layer's occupancies carry over (a charge-trap cell's retention bake)."""
        M = self.M
        if T is not None:
            self.T = float(T)
        kept = (self.ct_n.copy(), self.ct_h.copy()) if keep and getattr(self, "ct_n", None) is not None else None
        t = self.t; r = self.sreg
        xs, ys, zs = M.setup_device(dict(t, stored=None), solver=self.solver, models=self.models, T=self.T,
                                    graded=self.graded)
        if M._PRISM is not None:
            raise ValueError("memory cells run on the rectangular mesh (Mesh: rectangular)")
        self.xs, self.ys, self.zs = (np.asarray(a) * 1e9 for a in (xs, ys, zs))
        Nx, Ny, Nz = len(xs), len(ys), len(zs)
        self.N3 = (Nz, Ny, Nx)
        own = M.owner_grid(t["regs"], xs, ys, zs)
        wx, wy, wz = _vol1(xs), _vol1(ys), _vol1(zs)
        vol = wz[:, None, None] * wy[None, :, None] * wx[None, None, :]
        self.snodes = np.nonzero(own.ravel() == self.si)[0].astype(np.int32)
        if not len(self.snodes):
            raise ValueError("the storage region has no mesh nodes (refine the mesh)")
        self.svol = vol.ravel()[self.snodes]
        self.Vst = float(self.svol.sum())                     # m^3 (node volumes)
        self.A_st = (r.x1 - r.x0) * (r.z1 - r.z0) * 1e-14     # footprint, cm^2
        # columns: (l, i) over the storage footprint; the semiconductor surface below, the gate above
        semi_mat = np.isin(own, [k for k, g in enumerate(t["regs"]) if g.mat not in M.INSULATORS])
        cols = []
        jhi = np.searchsorted(self.ys, r.y1 - 1e-9) - 1
        for l in range(Nz):
            for i in range(Nx):
                if own[l, jhi, i] != self.si:              # the storage layer's own nodes (its footprint)
                    continue
                js = next((j for j in range(jhi + 1, Ny) if semi_mat[l, j, i]), None)
                if js is None:
                    continue
                cols.append((l, i, js, wx[i] * wz[l]))
        if not cols:
            raise ValueError("no column of the stack reaches the semiconductor under the storage layer")
        self.cols = cols
        self.Acol = np.array([c[3] for c in cols])            # m^2
        # columns over the channel (the surface of the middle column's doping type) set V_th; those over the
        # source/drain overlaps hardly do: the 1-D threshold estimate of a trapped charge weighs only the former
        typ = [t["regs"][own[l, js, i]].dtype for (l, i, js, A) in cols]
        mid = typ[len(cols) // 2]
        self.Wvt = self.Acol * np.array([1. if q == mid else 0. for q in typ])
        xm, zm = 0.5 * (r.x0 + r.x1), 0.5 * (r.z0 + r.z1)
        self.y_si = float(self.ys[cols[len(cols) // 2][2]])
        self.tun = _stack_at(t["regs"], xm, zm, r.y1, self.y_si)
        # the gate: the box contact above the stack
        g = t["cons"][self.gate[0]]
        y_g = g.j1p * t["Ly"] if g.face == 6 else 0.
        self.blk = _stack_at(t["regs"], xm, zm, y_g, r.y0)
        self.blk = list(reversed(self.blk))                   # storage side first
        bad = [m for m, _ in self.tun + self.blk if m not in INS]
        if bad:
            raise ValueError(f"the stack holds {bad[0]}: tunnelling layers must be SiO2, Al2O3, HfO2 or Si3N4")
        if self.kind == "ct":
            self._ct_setup(own, vol)
        self.Q = 0.; self.state = None
        self.Cref = float(M.api_cref())
        if kept is not None and kept[0].shape == self.ct_n.shape:
            self.ct_n, self.ct_h = kept
        else:
            self._apply_stored()
        return self

    def _apply_stored(self):
        """t['stored'][store] (electrons per cm^2 of the footprint) as the initial charge."""
        ne = float((self.t.get("stored") or {}).get(self.mem["store"], 0.) or 0.)
        if ne and self.kind == "fg":
            self.set_charge(-Q * ne * self.A_st)
        elif ne and self.kind == "ct":
            th = (self.sreg.y1 - self.sreg.y0) * 1e-9
            if ne > 0:
                f = min(ne * 1e4 / th / self.ct_Nk.sum(), 1.)
                self.ct_n[:] = f * self.ct_Nk[None, None, :]
            else:
                self.ct_h[:] = min(-ne * 1e4 / th, self.ct_p["Nth"] * 1e6)
            _ct_push(self)

    def bias(self, VG, VD=0., VS=0., VB=0.):
        cons = self.t["cons"]; v = [float(c.V) for c in cons]
        for k in range(len(cons)):
            if k in self.gate: v[k] = VG
            elif k in self.drn: v[k] = VD
            elif k in self.src: v[k] = VS
            elif k in self.bulk: v[k] = VB
        return v

    def set_charge(self, Qnew):
        """Uniform stored charge Qnew (C per cell) over the floating gate's nodes."""
        M = self.M
        dq = float(Qnew) - self.Q
        if dq == 0.:
            return
        rho = np.full(len(self.snodes), dq / Q / self.Vst)
        st = self.state
        M.api_qadd(len(self.snodes), M._ip(self.snodes), M._dp(rho))
        self.Q = float(Qnew)
        if st is not None:
            M.set_state(st)

    def solve(self, v, tries=3):
        """Solve at the voltages v (continuing from the last state; a gate step
        over 4 V goes in steps)."""
        M = self.M
        cur = [float(M.api_Vsol(c)) for c in range(len(v))]
        jump = max((abs(a - b) for a, b in zip(cur, v) if a == a), default=0.)
        if jump > 4. and self.state is not None:
            n = int(math.ceil(jump / 4.))
            for k in range(1, n):
                M.run_point(self.t["cons"], [], self.job, [a + (b - a) * k / n if a == a else b for a, b in zip(cur, v)])
        ok, _ = M.run_point(self.t["cons"], [], self.job, v)
        if not ok:
            for _ in range(tries):
                ok, _ = M.run_point(self.t["cons"], [], self.job, v)
                if ok: break
        self.state = M.get_state() if ok else self.state
        return bool(ok)

    def ramp(self, v, n=4):
        """Go to the voltages v from the present ones in n steps (large gate voltages)."""
        M = self.M
        cur = [float(M.api_Vsol(c)) for c in range(len(v))]
        cur = [c if c == c else 0. for c in cur]
        ok = True
        for k in range(1, n + 1):
            vv = [a + (b - a) * k / n for a, b in zip(cur, v)]
            ok = self.solve(vv)
            if not ok:
                break
        return ok

    # ── reading the columns ──
    def read_cols(self):
        """Per column: psi at the semiconductor surface, Ec, Ev, Efn, Efp there;
        the storage layer's potential (mean; per column for a trap layer); the
        gate's surface potential."""
        M = self.M
        s = M.pull(); self.last = s
        ls = np.array([c[0] for c in self.cols]); is_ = np.array([c[1] for c in self.cols]); js = np.array([c[2] for c in self.cols])
        phi = s["phi"]
        out = dict(psi_s=phi[ls, js, is_], Ec=s["Ec"][ls, js, is_], Ev=s["Ev"][ls, js, is_],
                   Efn=s["Efn"][ls, js, is_], Efp=s["Efp"][ls, js, is_])
        flat = phi.ravel()
        out["psi_st"] = float(np.sum(flat[self.snodes] * self.svol) / self.Vst)
        out["I"] = np.asarray(s["I"], float)
        return out

    def gate_psi(self, VG):
        return VG + self.Cref - self.pm_g

    def fg_currents(self, c, VG, kT):
        """Tunnelling currents of the floating gate for the column readings c:
        (dQ/dt C/s, I_tun A (electrons channel -> FG positive), I_blk A (electrons
        FG -> gate positive), J_tun per column A/m^2, E_tun per column V/m)."""
        psi_s = np.asarray(c["psi_s"], float); psi_f = c["psi_st"] * np.ones_like(psi_s)
        pt, Dt = layer_potentials(self.tun, psi_f, psi_s)            # storage side first
        lay_t = stack_layers(self.tun, pt, flip=True)                 # from the semiconductor
        EFf = -psi_f - self.wf
        Fe = te_flux(lay_t, c["Ec"], c["Efn"], -np.inf, EFf, kT)
        Fh = te_flux(lay_t, c["Ev"], c["Efp"], np.inf, EFf, kT, hole=True)
        psi_g = self.gate_psi(VG) * np.ones_like(psi_s)
        pb, Db = layer_potentials(self.blk, psi_f, psi_g)
        lay_b = stack_layers(self.blk, pb)
        Fb = te_flux(lay_b, -np.inf, EFf, -np.inf, -VG - self.Cref, kT)
        A = self.Acol
        It = Q * np.sum(A * Fe); Ih = Q * np.sum(A * Fh); Ib = Q * np.sum(A * Fb)
        dQdt = -It + Ih + Ib
        Et = (psi_f - psi_s) / sum(tl for _, tl in self.tun)
        return dQdt, It - Ih, Ib, Q * (Fe - Fh), Et

    # ── floating gate: time integration ──
    def _anchor(self, VG, VD, VS, VB, sens=False, dQ=None):
        """Solve at the present charge; with sens, also at Q + dQ for the
        columns' sensitivities to the charge."""
        v = self.bias(VG, VD, VS, VB)
        if not self.solve(v):
            if not self.ramp(v, 8):
                raise RuntimeError(f"the cell did not converge at V_CG = {VG:g} V, Q = {self.Q:.3e} C")
        c = self.read_cols()
        if sens or getattr(self, "_sens", None) is None:
            dQ = dQ or self._dq()
            Q0 = self.Q
            self.set_charge(Q0 + dQ)
            if not self.solve(v):
                raise RuntimeError("the cell did not converge for the charge sensitivity")
            c2 = self.read_cols()
            self._sens = dict(psi_s=(c2["psi_s"] - c["psi_s"]) / dQ, psi_st=(c2["psi_st"] - c["psi_st"]) / dQ,
                              Ec=(c2["Ec"] - c["Ec"]) / dQ, Ev=(c2["Ev"] - c["Ev"]) / dQ, at=c["psi_st"])
            self.set_charge(Q0)
            self.solve(v)
            c = self.read_cols()
        return c

    def _dq(self):
        """A charge step of ~50 mV on the floating gate (from its parallel-plate capacitance)."""
        C = 0.
        for st in (self.tun, self.blk):
            C += 1. / sum(tl / (INS[m][2] * EPS0) for m, tl in st)
        return -0.05 * C * self.A_st * 1e-4

    def _lin(self, c, Qa, Qn):
        d = Qn - Qa; S = self._sens
        return dict(psi_s=c["psi_s"] + S["psi_s"] * d, psi_st=c["psi_st"] + S["psi_st"] * d,
                    Ec=c["Ec"] + S["Ec"] * d, Ev=c["Ev"] + S["Ev"] * d, Efn=c["Efn"], Efp=c["Efp"])

    def fg_transient(self, VG, t1, VD=0., VS=0., VB=0., t0=1e-9, per_dec=5, T=None, on_point=None, rows=None,
                     t_off=0.):
        """The floating gate's charge under the bias from t = 0 to t1 (s):
        rows of dict(t, Q, ne (electrons/cm^2), V_FG, I_tun, I_blk, E_tun max
        (V/cm), J_tun max (A/cm^2)).  Continues from the present charge."""
        kT = KB * self.T
        self._sens = None
        c = self._anchor(VG, VD, VS, VB, sens=True)
        Qa = self.Q
        n = max(2, int(round(per_dec * math.log10(t1 / t0))) + 1)
        times = np.concatenate([[0.], np.logspace(math.log10(t0), math.log10(t1), n)])
        rows = [] if rows is None else rows
        Qn = self.Q; tt = 0.
        def rec(tt, cc, Qn):
            d, It, Ib, J, E = self.fg_currents(cc, VG, kT)
            r = dict(t=t_off + tt, Q=Qn, ne=-Qn / Q / self.A_st, V_FG=cc["psi_st"], I_tun=It, I_blk=Ib, dQdt=d,
                     E_tun=float(np.max(np.abs(E))) * 1e-2, J_tun=float(np.max(np.abs(J))) * 1e-4)
            rows.append(r)
            if on_point: on_point(r)
            return d
        rec(0., c, Qn)
        for tb in times[1:]:
            while tt < tb * (1. - 1e-12):
                if self.job is not None and getattr(self.job, "stop", False):
                    break
                k1 = self.fg_currents(self._lin(c, Qa, Qn), VG, kT)[0]
                Sv = abs(self._sens["psi_st"]) or 1e-30
                dt = min(tb - tt, DV_STEP / (Sv * max(abs(k1), 1e-300)))
                k2 = self.fg_currents(self._lin(c, Qa, Qn + dt * k1), VG, kT)[0]
                Qn = Qn + 0.5 * dt * (k1 + k2); tt += dt
                if abs(self._sens["psi_st"] * (Qn - Qa)) > DV_SOLVE:
                    self.set_charge(Qn)
                    c = self._anchor(VG, VD, VS, VB, sens=abs(c["psi_st"] - self._sens["at"]) > DV_SENS)
                    Qa = self.Q
            if self.job is not None and getattr(self.job, "stop", False):
                break
            if abs(self._sens["psi_st"] * (Qn - Qa)) > 2e-3:
                self.set_charge(Qn)
                c = self._anchor(VG, VD, VS, VB); Qa = self.Q
            rec(tt, self._lin(c, Qa, Qn) if Qn != Qa else c, Qn)
        self.set_charge(Qn)
        return rows

    # ── threshold voltage ──
    def transfer(self, V0, V1, N=21, VD=None):
        """I_D(V_CG) at the read bias with the present charge."""
        M = self.M
        VD = float(self.mem.get("read", {}).get("VD", 0.1) if VD is None else VD)
        v = self.bias(V0, VD)
        if not self.solve(v):
            self.ramp(v, 8)
        R = M.run_sweep(self.t["cons"], self.gate, V0, V1, int(N), job=self.job, vapp=v, refine=False)
        I = np.abs(np.asarray(R["I"])[:, self.drn].sum(axis=1))
        ok = np.asarray(R["conv"], bool)
        self.state = M.get_state()
        return np.asarray(R["V"], float)[ok], I[ok]

    def vth_of(self, V, I):
        Iref = float(self.mem.get("read", {}).get("I", 1e-7))
        lg = np.log10(np.maximum(I, 1e-30))
        k = np.nonzero(lg >= math.log10(Iref))[0]
        if not len(k) or k[0] == 0:
            return float("nan")
        a = k[0]
        return float(V[a - 1] + (math.log10(Iref) - lg[a - 1]) * (V[a] - V[a - 1]) / (lg[a] - lg[a - 1]))

    def read_vth(self, guess=None, span=2.5, N=21):
        """V_th at the read bias (constant current), searching around the guess."""
        g = 2. if guess is None or guess != guess else guess
        for _ in range(4):
            V, I = self.transfer(g - span, g + span, N)
            vt = self.vth_of(V, I)
            if vt == vt:
                return vt, V, I
            Iref = float(self.mem.get("read", {}).get("I", 1e-7))
            g = g + (span if (len(I) and I.max() < Iref) else -span)
        return float("nan"), V, I

    def coupling(self, VG):
        """alpha_G = dV_FG/dV_CG, C_T = dQ/dV_FG and C_CG at the read bias, V_CG = VG."""
        VD = float(self.mem.get("read", {}).get("VD", 0.1))
        v = self.bias(VG, VD)
        self.solve(v) or self.ramp(v, 8)
        p0 = self.read_cols()["psi_st"]
        self.solve(self.bias(VG + 0.1, VD)); p1 = self.read_cols()["psi_st"]
        Q0 = self.Q; dq = self._dq()
        self.set_charge(Q0 + dq); self.solve(v); p2 = self.read_cols()["psi_st"]
        self.set_charge(Q0); self.solve(v)
        aG = (p1 - p0) / 0.1; CT = dq / (p2 - p0)
        return dict(alpha=aG, CT=CT, CCG=aG * CT)


# ─── floating gate: the analyses ────────────────────────────────────────────
def _vth_rows(rows, Vth0, Q0, CCG):
    for r in rows:
        r["Vth"] = Vth0 - (r["Q"] - Q0) / CCG
    return rows


def fg_window(t, solver=None, models=None, T=300., pgm=None, ers=None, read=True, log=None, job=None,
              on_point=None, cell=None, erase=True):
    """Program and erase a floating-gate cell from the neutral floating gate:
    V_th0, the coupling (alpha_G, C_T, C_CG at the threshold bias), the
    program transient (pgm = dict(V, t)), the programmed V_th read from a
    transfer curve, then the erase transient from there (ers = dict(V, t)) and
    the erased V_th.  Returns dict(rows_p, rows_e, Vth0, Vth_p, Vth_e, window,
    coupling, curves ...)."""
    log = log or (lambda *a: None)
    c = cell or Cell(t, solver, models, T, log=log, job=job).setup()
    mem = c.mem
    pgm = dict(mem.get("pgm", {}), **(pgm or {})); ers = dict(mem.get("ers", {}), **(ers or {}))
    Q0 = c.Q
    vt0, V0, I0 = c.read_vth(2.)
    log(f"fresh cell: V_th {vt0:.3f} V (I_D = {mem['read']['I']:.2g} A at V_D = {mem['read']['VD']:g} V)")
    cp = c.coupling(vt0)
    log(f"coupling at the threshold bias: alpha_G {cp['alpha']:.3f}, C_T {cp['CT']:.3e} F, C_CG {cp['CCG']:.3e} F")
    log(f"program: V_CG = {pgm['V']:g} V for {pgm['t']:g} s ...")
    rp = c.fg_transient(pgm["V"], pgm["t"], on_point=on_point)
    _vth_rows(rp, vt0, Q0, cp["CCG"])
    Qp = c.Q
    vtp, Vp, Ip = c.read_vth(rp[-1]["Vth"]) if read else (rp[-1]["Vth"], None, None)
    log(f"programmed: {-Qp / Q / c.A_st:.3e} electrons/cm2, V_th {vtp:.3f} V (coupling predicts {rp[-1]['Vth']:.3f} V)")
    if erase:
        log(f"erase: V_CG = {ers['V']:g} V for {ers['t']:g} s ...")
        re_ = c.fg_transient(ers["V"], ers["t"], on_point=on_point)
        _vth_rows(re_, vt0, Q0, cp["CCG"])
        Qe = c.Q
        vte, Ve, Ie = c.read_vth(re_[-1]["Vth"]) if read else (re_[-1]["Vth"], None, None)
        log(f"erased: {-Qe / Q / c.A_st:.3e} electrons/cm2, V_th {vte:.3f} V (coupling predicts {re_[-1]['Vth']:.3f} V)")
    else:                                    # (program only: the programmed cell stays in c)
        re_, Qe, vte, Ve, Ie = [], float("nan"), float("nan"), None, None
    return dict(kind="fg", rows_p=rp, rows_e=re_, Vth0=vt0, Vth_p=vtp, Vth_e=vte, window=vtp - vte, coupling=cp,
                Qp=Qp, Qe=Qe, A=c.A_st, pgm=pgm, ers=ers, curves=dict(fresh=(V0, I0), programmed=(Vp, Ip), erased=(Ve, Ie)),
                read=dict(mem["read"]), tun=c.tun, blk=c.blk, cell=c)


def fg_ispp(t, solver=None, models=None, T=300., ispp=None, start=None, log=None, job=None, on_point=None, cell=None):
    """Incremental step pulse programming: pulses of ispp = dict(V0, dV, tp,
    n) from the present (start: 'erased' erases first with the template's
    erase) charge; V_th after each pulse (coupling relation) and the ISPP
    slope dV_th/dV_pgm over the last half of the pulses (1 when the tunnel
    oxide's current alone sets the charge)."""
    log = log or (lambda *a: None)
    c = cell or Cell(t, solver, models, T, log=log, job=job).setup()
    mem = c.mem; P = dict(mem.get("ispp", {}), **(ispp or {}))
    Q0 = c.Q
    vt0, _, _ = c.read_vth(2.)
    cp = c.coupling(vt0)
    if start == "erased":
        e = mem.get("ers", {})
        log(f"erase first: V_CG = {e['V']:g} V for {e['t']:g} s")
        c.fg_transient(e["V"], e["t"])
    out = []; tacc = 0.
    for k in range(int(P["n"])):
        if job is not None and getattr(job, "stop", False):
            break
        V = P["V0"] + k * P["dV"]
        rows = c.fg_transient(V, P["tp"], per_dec=3, t0=min(1e-9, P["tp"] / 10.))
        vt = vt0 - (c.Q - Q0) / cp["CCG"]
        out.append(dict(k=k + 1, V=V, Q=c.Q, ne=-c.Q / Q / c.A_st, Vth=vt, J=rows[-1]["J_tun"]))
        tacc += P["tp"]
        log(f"pulse {k + 1}: {V:g} V, V_th {vt:.3f} V")
        if on_point: on_point(out[-1])
    h = out[len(out) // 2:]
    slope = float(np.polyfit([r["V"] for r in h], [r["Vth"] for r in h], 1)[0]) if len(h) >= 2 else float("nan")
    for a, b in zip(out[:-1], out[1:]):
        b["step"] = (b["Vth"] - a["Vth"]) / (b["V"] - a["V"]) if b["V"] != a["V"] else float("nan")
    return dict(kind="ispp", rows=out, slope=slope, Vth0=vt0, coupling=cp, P=P, A=c.A_st, cell=c)


def fg_retention(t, solver=None, models=None, T=358., t1=3.2e8, Qs=None, ne=None, VG=0., log=None, job=None,
                 on_point=None, cell=None, Vth0=None, CCG=None):
    """Charge loss of the stored charge (Qs C per cell, or ne electrons/cm^2)
    at temperature T (K) with V_CG = VG and every other terminal at 0, from
    1 s to t1: rows with V_th (coupling relation; V_th0 and C_CG measured at
    300 K unless given)."""
    log = log or (lambda *a: None)
    c = cell or Cell(t, solver, models, 300., log=log, job=job).setup()
    if Vth0 is None or CCG is None:
        c.set_charge(0.)
        Vth0, _, _ = c.read_vth(2.)
        CCG = c.coupling(Vth0)["CCG"]
    if Qs is None:
        Qs = -Q * float(ne) * c.A_st
    c.setup(T)
    c.set_charge(Qs)
    log(f"retention at {T - 273.15:g} °C, {-Qs / Q / c.A_st:.3e} electrons/cm2 stored ...")
    rows = c.fg_transient(VG, t1, t0=1., per_dec=2, on_point=on_point)
    _vth_rows(rows, Vth0, 0., CCG)
    loss = (rows[-1]["Q"] - rows[0]["Q"]) / rows[0]["Q"] if rows[0]["Q"] else float("nan")
    return dict(kind="retention", rows=rows, T=T, Vth0=Vth0, CCG=CCG, loss=loss, dVth=rows[-1]["Vth"] - rows[0]["Vth"],
                A=c.A_st, cell=c)


def fg_text(R):
    """A report of fg_window / fg_ispp / fg_retention."""
    L = []
    if R["kind"] == "fg":
        cp = R["coupling"]
        L += [f"Stack (semiconductor side first): tunnel {', '.join(f'{m} {tl * 1e9:g} nm' for m, tl in R['tun'])}; "
              f"blocking {', '.join(f'{m} {tl * 1e9:g} nm' for m, tl in R['blk'])}",
              f"Coupling at the threshold bias: alpha_G = {cp['alpha']:.3f}, C_T = {cp['CT']:.3e} F, "
              f"C_CG = {cp['CCG']:.3e} F ({cp['CCG'] / R['A']:.3e} F/cm2 of the floating gate)",
              f"Read: I_D = {R['read']['I']:.3g} A at V_D = {R['read']['VD']:g} V",
              f"Fresh (neutral floating gate): V_th = {R['Vth0']:.3f} V",
              f"Program {R['pgm']['V']:g} V, {R['pgm']['t']:g} s: {-R['Qp'] / Q / R['A']:.3e} electrons/cm2, "
              f"V_th = {R['Vth_p']:.3f} V (coupling relation {R['rows_p'][-1]['Vth']:.3f} V)",
              f"Erase {R['ers']['V']:g} V, {R['ers']['t']:g} s: {-R['Qe'] / Q / R['A']:.3e} electrons/cm2, "
              f"V_th = {R['Vth_e']:.3f} V (coupling relation {R['rows_e'][-1]['Vth']:.3f} V)",
              f"Threshold window: {R['window']:.3f} V", ""]
        for nm, rows in (("Program", R["rows_p"]), ("Erase", R["rows_e"])):
            L.append(f"{nm} transient:")
            L.append(f"{'t (s)':>10} {'V_th (V)':>9} {'electrons/cm2':>14} {'V_FG (V)':>9} {'E_tun (MV/cm)':>14} "
                     f"{'J_tun (A/cm2)':>14} {'I_tun (A)':>11} {'I_blk (A)':>11}")
            for r in rows:
                L.append(f"{r['t']:10.3g} {r['Vth']:9.3f} {r['ne']:14.4e} {r['V_FG']:9.3f} {r['E_tun'] * 1e-6:14.3f} "
                         f"{r['J_tun']:14.3e} {r['I_tun']:11.3e} {r['I_blk']:11.3e}")
            L.append("")
        L.append("I_tun: electrons from the channel into the floating gate; I_blk: from the floating gate into "
                 "the control gate (+ = electrons leaving).  The program saturates where the two balance.")
    elif R["kind"] == "ispp":
        P = R["P"]
        L += [f"ISPP: {P['n']} pulses from {P['V0']:g} V in {P['dV']:g} V steps, {P['tp']:g} s each; "
              f"fresh V_th {R['Vth0']:.3f} V, C_CG {R['coupling']['CCG']:.3e} F",
              f"ISPP slope (last half of the pulses): {R['slope']:.3f} V/V (ideal 1: each step adds its "
              "voltage to V_th once the tunnel current settles)", "",
              f"{'pulse':>6} {'V_pgm (V)':>10} {'V_th (V)':>9} {'dV_th/dV':>9} {'electrons/cm2':>14} {'J_tun end (A/cm2)':>18}"]
        for r in R["rows"]:
            L.append(f"{r['k']:6d} {r['V']:10.3f} {r['Vth']:9.3f} {r.get('step', float('nan')):9.3f} {r['ne']:14.4e} {r['J']:18.3e}")
        L.append("")
        L.append("A step slope well under 1 at high voltage: the charge saturates where the blocking layer "
                 "leaks as much as the tunnel oxide injects.")
    else:
        rows = R["rows"]
        L += [f"Retention at {R['T'] - 273.15:g} °C, the control gate at 0 V: {rows[0]['ne']:.4e} electrons/cm2 "
              f"at 1 s, {rows[-1]['ne']:.4e} after {rows[-1]['t']:.3g} s ({100 * R['loss']:.3g} % lost)",
              f"V_th {rows[0]['Vth']:.4f} V -> {rows[-1]['Vth']:.4f} V (dV_th {1e3 * R['dVth']:.3g} mV)", "",
              f"{'t (s)':>10} {'V_th (V)':>9} {'electrons/cm2':>14} {'E_tun (MV/cm)':>14} {'I_tun (A)':>11} {'I_blk (A)':>11}"]
        for r in rows:
            L.append(f"{r['t']:10.3g} {r['Vth']:9.4f} {r['ne']:14.5e} {r['E_tun'] * 1e-6:14.3f} {r['I_tun']:11.3e} {r['I_blk']:11.3e}")
        L.append("")
        L.append("Tunnelling only (direct, Fowler-Nordheim and thermionic over the barrier through each stack): "
                 "a defect-free oxide.  Trap-assisted leakage (SILC) after cycling and detrapping in the "
                 "dielectrics are not modelled.")
    return "\n".join(L)


# ─── charge trap (SONOS / TANOS): traps in the storage layer ─────────────────
# The trap layer (Si3N4) holds electron traps and hole traps at every node of
# the mesh in it.  Electrons from the channel's conduction band tunnel through
# the tunnel oxide and the part of the nitride above their energy (modified
# Fowler-Nordheim, the WKB of te_flux) and enter the nitride's conduction band
# at their turning point; the field carries them on and the empty traps they
# cross capture them, a share 1 - exp(-sigma_n N_empty dx) per step dx;
# those not captured leave into the next electrode.  Electrons from the gate
# through the blocking layers likewise (from the other side), holes from the
# channel's valence band into the nitride's valence band (captured by hole
# traps, or recombining with trapped electrons, sigma_r).  Trapped carriers
# leave by thermal emission over their depth lowered by the Poole-Frenkel
# effect, nu0 exp(-(E_t - beta sqrt(F)) / kT), beta = sqrt(q / (pi eps0
# eps_hf)), and by trap-to-band tunnelling into the channel's (or the gate's)
# empty states, nu0 T_WKB(E_trap) - the retention loss of a thin tunnel oxide.
# The electron traps' depth is a Gaussian (mean E_t, spread sigma_E) on five
# levels.  Defaults: typical silicon-nitride numbers - fit them to a cell.
CT_DEFAULTS = dict(Nte=5e19, Nth=5e19, Et=1.6, sE=0.2, Eh=1.6, sig_n=1e-13, sig_p=1e-13, sig_r=1e-13,
                   nu0=1e13, eps_hf=5.5)
_CT_LEVELS = np.array([-1.5, -0.75, 0., 0.75, 1.5])


def _ct_params(mem):
    p = dict(CT_DEFAULTS); p.update(mem.get("traps") or {})
    return p


def _cell_ct_setup(self, own, vol):
    """Columns of the trap layer: its nodes (top to bottom), their lengths in the
    layer (m), the 1-D response of the column's potentials to its charge."""
    r = self.sreg; ys = self.ys * 1e-9
    yt, yb = r.y0 * 1e-9, r.y1 * 1e-9
    nodes = []
    for (l, i, js, A) in self.cols:
        jj = [j for j in range(len(ys)) if own[l, j, i] == self.si]
        nodes.append(jj)
    m = min(len(j) for j in nodes)
    if m < 2:
        raise ValueError("the trap layer needs 2 mesh nodes across it at least (refine the mesh)")
    nodes = [j[:m] for j in nodes]
    self.ct_j = np.array(nodes)                                   # (nc, m)
    yj = ys[self.ct_j[len(self.cols) // 2]]
    mids = np.concatenate([[yt], 0.5 * (yj[1:] + yj[:-1]), [yb]])
    self.ct_w = np.diff(mids)                                     # (m,) lengths in the layer
    wy = _vol1(ys)
    self.ct_wcore = wy[self.ct_j]                                 # (nc, m)
    self.ct_y = yj
    self.ct_P = np.concatenate([[yt], yj, [yb]])                  # potential points: top, nodes, bottom
    # elastance coordinate from the gate (1-D, the column's layers)
    eps = lambda y: INS[self._mat_at(y)][2] if self._mat_at(y) in INS else 11.7
    g = self.t["cons"][self.gate[0]]
    y_g = (g.j1p * self.t["Ly"] if g.face == 6 else 0.) * 1e-9
    def s_of(y):
        yy = np.linspace(y_g, y, 400)
        f = np.array([1. / (eps(v) * EPS0) for v in yy])
        return float(np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(yy))) if y > y_g else 0.
    self.ct_s = np.array([s_of(y) for y in self.ct_P])            # m^2/F ... (V m^2/C)
    self.ct_sn = self.ct_s[1:-1]
    S = s_of(self.y_si * 1e-9)
    self.ct_S = S
    sp, sq = self.ct_s[:, None], self.ct_sn[None, :]
    self.ct_G = np.minimum(sp, sq) * (S - np.maximum(sp, sq)) / S  # V per C/m^2
    p = _ct_params(self.mem); self.ct_p = p
    w = np.exp(-0.5 * _CT_LEVELS ** 2); w /= w.sum()
    self.ct_Ek = p["Et"] + p["sE"] * _CT_LEVELS
    self.ct_Nk = p["Nte"] * 1e6 * w                               # m^-3 per level
    nc = len(self.cols)
    self.ct_n = np.zeros((nc, m, len(_CT_LEVELS)))
    self.ct_h = np.zeros((nc, m))
    self.ct_loaded = np.zeros((nc, m))                            # sheet density (q/m^2) in the core


def _cell_mat_at(self, y_nm_or_m):
    y = y_nm_or_m * 1e9 if y_nm_or_m < 1e-3 else y_nm_or_m
    r = self.sreg; x = 0.5 * (r.x0 + r.x1); z = 0.5 * (r.z0 + r.z1); m = None
    for g in self.t["regs"]:
        if g.x0 <= x < g.x1 and g.y0 <= y < g.y1 and g.z0 <= z < g.z1:
            m = g.mat
    return m


Cell._ct_setup = _cell_ct_setup
Cell._mat_at = _cell_mat_at


def _ct_sigma(c):
    """Net trapped charge per node as a density of elementary charges per m^2
    of the column (holes - electrons) x the node's length."""
    return (c.ct_h - c.ct_n.sum(axis=2)) * c.ct_w[None, :]


def _ct_push(c):
    """Put the trap layer's present charge into the core (difference to what is loaded)."""
    M = c.M
    sig = _ct_sigma(c)
    d = sig - c.ct_loaded
    if not np.any(d):
        return
    rho = (d / c.ct_wcore).ravel()
    nodes = []
    for k, (l, i, js, A) in enumerate(c.cols):
        Nz, Ny, Nx = c.N3
        nodes += [i + Nx * (j + Ny * l) for j in c.ct_j[k]]
    nodes = np.asarray(nodes, np.int32)
    st = c.state
    M.api_qadd(len(nodes), M._ip(nodes), M._dp(rho))
    c.ct_loaded = sig.copy()
    if st is not None:
        M.set_state(st)


def _ct_read(c):
    """Column potentials at the trap layer's points (top, nodes, bottom) and the surface data."""
    cc = c.read_cols()
    s = c.last; phi = s["phi"]; y = c.ys * 1e-9
    P = np.zeros((len(c.cols), len(c.ct_P)))
    for k, (l, i, js, A) in enumerate(c.cols):
        P[k] = np.interp(c.ct_P, y, phi[l, :, i])
    cc["P"] = P
    return cc


def _seg_wkb(E, Ea, Eb, L, mt, hole=False, eg=0.):
    """WKB exponent of one linear segment at energies E (nc, ne): band edge
    from Ea to Eb (nc,), conduction band (holes: valence = edge - eg)."""
    if hole:
        u0, u1 = E - (Ea[:, None] - eg), E - (Eb[:, None] - eg)
    else:
        u0, u1 = Ea[:, None] - E, Eb[:, None] - E
    return _wkb(mt, L, u0, u1)


def _ct_inject(c, E, supply, pre, layers_ext, Pn, from_top, hole=False):
    """Carrier flux (1/m^2 s) entering the trap layer's band at each node:
    through the outer layers (list for transmission()) and the layer's own
    wedge up to the turning point.  Pn: nitride band edge (Ec) at the points
    (nc, m+2); from_top: enter at the top (gate side)."""
    chi, eg, _, me, mh = INS["Si3N4"]
    T0 = transmission(E, layers_ext, hole) if layers_ext else np.ones(E.shape)
    nc, npnt = Pn.shape; m = npnt - 2
    order = list(range(npnt)) if from_top else list(range(npnt - 1, -1, -1))
    # node index of each point (top = node 0, bottom = node m-1)
    node_of = [0] + list(range(m)) + [m - 1]
    s = np.zeros(E.shape); entered = np.zeros(E.shape, bool)
    out = np.zeros((nc, m))
    w = np.ones(E.shape[1]); w[1:-1:2] = 4.; w[2:-1:2] = 2.
    dE = pre * w / (3. * (E.shape[1] - 1))
    for q in range(len(order)):
        a = order[q]
        edge = Pn[:, a][:, None]
        inband = (E <= edge - eg) if hole else (E >= edge)
        new = inband & ~entered
        if np.any(new):
            f = supply * T0 * np.exp(-np.minimum(s, 745.)) * new
            out[:, node_of[a]] += (f * dE).sum(axis=1)
            entered |= new
        if q + 1 < len(order):
            b = order[q + 1]
            L = abs(c.ct_P[b] - c.ct_P[a])
            s = s + _seg_wkb(E, Pn[:, a], Pn[:, b], L, mh if hole else me, hole, eg)
    return out


def _transit(Fin, att, down):
    """Flux arriving at each node (nc, m) from the entry fluxes Fin moving
    down (towards larger index) or up, attenuated by att (nc, m) per node;
    also the flux leaving the layer."""
    nc, m = Fin.shape
    arr = np.zeros((nc, m)); carry = np.zeros(nc)
    rng = range(m) if down else range(m - 1, -1, -1)
    for j in rng:
        carry = carry + Fin[:, j]
        arr[:, j] = carry
        carry = carry * att[:, j]
    return arr, carry


def _ct_rates(c, cc, VG, kT):
    """Capture and emission coefficients of every trap-layer node for the
    column potentials cc (with cc['P'])."""
    p = c.ct_p; chi, egn, _, me, mh = INS["Si3N4"]
    P = cc["P"]; nc, npnt = P.shape; m = npnt - 2
    Pn = -P - chi                                                  # nitride Ec at the points
    psi_s = cc["psi_s"]; Ec_s, Ev_s, Efn, Efp = cc["Ec"], cc["Ev"], cc["Efn"], cc["Efp"]
    pre = 4. * math.pi * MS * M0 * Q * Q * kT / H ** 3
    ne = 161; k = np.linspace(0., 1., ne)[None, :]
    # electrons from the channel
    pt, _ = layer_potentials(c.tun, P[:, -1], psi_s)              # trap side first
    lay_t = stack_layers(c.tun, pt, flip=True)
    a = Ec_s; b = np.maximum(Efn, Ec_s) + 30. * kT
    E = a[:, None] + (b - a)[:, None] * k
    sup = np.logaddexp(0., (Efn[:, None] - E) / kT)
    Fe_si = _ct_inject(c, E, sup, pre * (b - a)[:, None], lay_t, Pn, from_top=False)
    # electrons from the gate
    psi_g = c.gate_psi(VG) * np.ones(nc); EFg = -VG - c.Cref
    pb, _ = layer_potentials(c.blk, P[:, 0], psi_g)
    lay_b = stack_layers(c.blk, pb)
    a = EFg - 1.5; b = EFg + 30. * kT
    E = (a + (b - a) * k) * np.ones((nc, 1))
    sup = np.logaddexp(0., (EFg - E) / kT)
    Fe_g = _ct_inject(c, E, sup, pre * (b - a), lay_b, Pn, from_top=True)
    # holes from the channel's valence band
    a = np.minimum(Efp, Ev_s) - 30. * kT; b = Ev_s
    E = a[:, None] + (b - a)[:, None] * k
    sup = np.logaddexp(0., (E - Efp[:, None]) / kT)
    Fh_si = _ct_inject(c, E, sup, pre * (b - a)[:, None], lay_t, Pn, from_top=False, hole=True)
    # transit and capture
    n = c.ct_n; h = c.ct_h; w = c.ct_w[None, :]
    emp_e = (c.ct_Nk[None, None, :] - n).sum(axis=2).clip(min=0.)
    emp_h = (p["Nth"] * 1e6 - h).clip(min=0.)
    ntot = n.sum(axis=2)
    sn, sp_, sr = p["sig_n"] * 1e-4, p["sig_p"] * 1e-4, p["sig_r"] * 1e-4
    up_e = P[:, 0] >= P[:, -1]                                     # electrons drift to higher psi
    ke = sn * emp_e + sr * h; att_e = np.exp(-ke * w)
    arr1, out1 = _transit(np.where(up_e[:, None], 0., Fe_si), att_e, True)
    arr1u, out1u = _transit(np.where(up_e[:, None], Fe_si, 0.), att_e, False)
    arr2, out2 = _transit(np.where(up_e[:, None], 0., Fe_g), att_e, True)
    arr2u, out2u = _transit(np.where(up_e[:, None], Fe_g, 0.), att_e, False)
    Fe_arr = arr1 + arr1u + arr2 + arr2u
    capt_e = Fe_arr * (1. - att_e)                                 # 1/m^2 s captured (or recombined) at each node
    with np.errstate(divide="ignore", invalid="ignore"):
        fr_t = np.where(ke > 0, sn * emp_e / ke, 0.)
        c_e = np.where(emp_e > 0, capt_e * fr_t / (w * emp_e), 0.)               # per empty trap (1/s)
        r_e = np.where(h > 0, capt_e * (1. - fr_t) / (w * np.maximum(h, 1e-300)), 0.)   # per trapped hole
    up_h = ~up_e                                                   # holes drift to lower psi
    kh = sp_ * emp_h + sr * ntot; att_h = np.exp(-kh * w)
    arrh, outh = _transit(np.where(up_h[:, None], 0., Fh_si), att_h, True)
    arrhu, outhu = _transit(np.where(up_h[:, None], Fh_si, 0.), att_h, False)
    Fh_arr = arrh + arrhu
    capt_h = Fh_arr * (1. - att_h)
    with np.errstate(divide="ignore", invalid="ignore"):
        fr_h = np.where(kh > 0, sp_ * emp_h / kh, 0.)
        c_h = np.where(emp_h > 0, capt_h * fr_h / (w * emp_h), 0.)
        r_h = np.where(ntot > 0, capt_h * (1. - fr_h) / (w * np.maximum(ntot, 1e-300)), 0.)
    # emission: Poole-Frenkel and trap-to-band tunnelling
    F = np.abs(P[:, 2:] - P[:, :-2]) / (c.ct_P[2:] - c.ct_P[:-2])[None, :]   # V/m at the nodes
    beta = math.sqrt(Q / (math.pi * EPS0 * p["eps_hf"]))           # eV per sqrt(V/m)
    dPF = beta * np.sqrt(F)
    e_th = p["nu0"] * np.exp(-np.maximum(c.ct_Ek[None, None, :] - dPF[:, :, None], 0.) / kT)
    e_thh = p["nu0"] * np.exp(-np.maximum(p["Eh"] - dPF, 0.) / kT)
    Pn_nodes = Pn[:, 1:-1]
    Etr = Pn_nodes[:, :, None] - c.ct_Ek[None, None, :]            # trap energies (nc, m, K)
    e_tb = np.zeros_like(Etr); e_tbh = np.zeros_like(h)
    for j in range(m):
        # down to the channel: the nitride below node j, then the tunnel oxide
        # (only through the nitride's band gap: a trap whose level the field lifts above the nitride's
        # conduction band on the way empties into that band - the Poole-Frenkel emission above)
        Ej = Etr[:, j, :]                                          # (nc, K)
        s = np.zeros_like(Ej); gap = np.ones(Ej.shape, bool)
        for q in range(j + 1, npnt - 1):
            L = c.ct_P[q + 1] - c.ct_P[q]
            s += _seg_wkb(Ej, Pn[:, q], Pn[:, q + 1], L, me)
            gap &= Pn[:, q + 1][:, None] > Ej
        s += transmission_exponent(Ej, lay_t)
        ok = (Ej >= Ec_s[:, None]) & gap
        occ = 1. / (1. + np.exp(np.clip((Efn[:, None] - Ej) / kT, -700, 700)))
        e_tb[:, j, :] += p["nu0"] * np.exp(-np.minimum(s, 745.)) * ok * occ
        # up to the gate: the nitride above node j, then the blocking layers
        s = np.zeros_like(Ej); gap = np.ones(Ej.shape, bool)
        for q in range(0, j + 1):
            L = c.ct_P[q + 1] - c.ct_P[q]
            s += _seg_wkb(Ej, Pn[:, q], Pn[:, q + 1], L, me)
            gap &= Pn[:, q][:, None] > Ej
        s += transmission_exponent(Ej, lay_b)
        occ = 1. / (1. + np.exp(np.clip((EFg - Ej) / kT, -700, 700)))
        e_tb[:, j, :] += p["nu0"] * np.exp(-np.minimum(s, 745.)) * occ * gap
        # trapped holes to the channel's valence band
        Eh_ = (Pn_nodes[:, j] - egn + p["Eh"])[:, None]
        s = np.zeros_like(Eh_); gap = np.ones(Eh_.shape[0], bool)
        for q in range(j + 1, npnt - 1):
            L = c.ct_P[q + 1] - c.ct_P[q]
            s += _seg_wkb(Eh_, Pn[:, q], Pn[:, q + 1], L, mh, True, egn)
            gap &= (Pn[:, q + 1] - egn) < Eh_[:, 0]
        s += transmission_exponent(Eh_, lay_t, hole=True)
        ok = (Eh_[:, 0] <= Ev_s) & gap
        occ = 1. / (1. + np.exp(np.clip((Eh_[:, 0] - Efp) / kT, -700, 700)))
        e_tbh[:, j] = p["nu0"] * np.exp(-np.minimum(s[:, 0], 745.)) * ok * occ
    # a thermally emitted carrier that drifts to an edge of the layer meets the next insulator's band
    # offset: it tunnels out at the band edge (attempt rate nu0) or the traps near the edge capture it
    # (v_th sigma N_empty); keep_* is the share that stays in the layer
    def keep(E, lay, hole, kcap):
        if not lay: return np.zeros(nc)
        s = transmission_exponent(E[:, None], lay, hole=hole)[:, 0]
        esc = p["nu0"] * np.exp(-np.minimum(s, 745.)); cap = V_TH * kcap
        return cap / (cap + esc)
    keep_e = (keep(Pn[:, -1], lay_t, False, ke[:, -1]), keep(Pn[:, 0], lay_b, False, ke[:, 0]))
    keep_h = (keep(Pn[:, -1] - egn, lay_t, True, kh[:, -1]), keep(Pn[:, 0] - egn, lay_b, True, kh[:, 0]))
    return dict(c_e=c_e, r_e=r_e, c_h=c_h, r_h=r_h, e_th=e_th, e_tb=e_tb, e_thh=e_thh, e_tbh=e_tbh,
                att_e=att_e, fr_t=fr_t, up_e=up_e, att_h=att_h, fr_h=fr_h, up_h=up_h, keep_e=keep_e, keep_h=keep_h,
                Fe_si=Fe_si.sum(axis=1), Fe_g=Fe_g.sum(axis=1), Fh_si=Fh_si.sum(axis=1),
                out_e=np.where(up_e, out1u + out2u, out1 + out2), out_h=outh + outhu)


def transmission_exponent(E, layers, hole=False):
    """The WKB exponent (sum over layers) at energies E (nc, k)."""
    s = np.zeros(E.shape)
    for mat, tl, e0, e1 in layers:
        chi, eg, _, me, mh = INS[mat]
        e0 = np.asarray(e0, float)[:, None]; e1 = np.asarray(e1, float)[:, None]
        if hole:
            u0, u1 = E - (e0 - eg), E - (e1 - eg)
        else:
            u0, u1 = e0 - E, e1 - E
        s = s + _wkb(mh if hole else me, tl, u0, u1)
    return s


def _ct_step(c, R, dt):
    """Advance the trap occupancies by dt with the rates R held: capture of the
    injected carriers, emission and recombination exactly for linear rates;
    the carriers emitted thermally then cross the layer along the field and
    the empty traps on their way capture them again (operator splitting that
    keeps the charge)."""
    Nk = c.ct_Nk[None, None, :]; w = c.ct_w[None, :]
    def expo(n0, a, b):
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            bd = b * dt
            eq = np.where(b > 0, a / np.where(b > 0, b, 1.), n0)
            ex = np.exp(-bd)
            nn = eq + (n0 - eq) * ex
            avg = np.where(bd > 1e-9, eq + (n0 - eq) * (1. - ex) / np.where(bd > 1e-9, bd, 1.), n0)
        return nn, avg
    n0 = c.ct_n; h0 = c.ct_h
    n_new, n_avg = expo(n0, R["c_e"][:, :, None] * Nk,
                        R["c_e"][:, :, None] + R["e_th"] + R["e_tb"] + R["r_h"][:, :, None])
    Nh = c.ct_p["Nth"] * 1e6
    h_new, h_avg = expo(h0, R["c_h"] * Nh, R["c_h"] + R["e_thh"] + R["e_tbh"] + R["r_e"])
    n_new = np.clip(n_new, 0., Nk); h_new = np.clip(h_new, 0., Nh)
    # re-capture of the thermally emitted carriers
    em_e = (R["e_th"] * n_avg).sum(axis=2) * w * dt                     # 1/m^2 per node
    em_h = R["e_thh"] * h_avg * w * dt
    if np.any(em_e > 0):
        arr_d, out_d = _transit(np.where(R["up_e"][:, None], 0., em_e), R["att_e"], True)
        arr_u, out_u = _transit(np.where(R["up_e"][:, None], em_e, 0.), R["att_e"], False)
        cap = (arr_d + arr_u) * (1. - R["att_e"])
        cap[:, -1] += out_d * R["keep_e"][0]; cap[:, 0] += out_u * R["keep_e"][1]   # held at the edges
        ct = cap * R["fr_t"] / w                                          # per m^3 into traps
        rc = cap * (1. - R["fr_t"]) / w                                   # recombining with trapped holes
        emp = (Nk - n_new).clip(min=0.)
        es = emp.sum(axis=2)
        with np.errstate(divide="ignore", invalid="ignore"):
            share = np.where(es[:, :, None] > 0, emp / np.where(es > 0, es, 1.)[:, :, None], 0.)
        n_new = n_new + np.minimum(ct, es)[:, :, None] * share
        h_new = (h_new - rc).clip(min=0.)
    if np.any(em_h > 0):
        arr_d, out_d = _transit(np.where(R["up_h"][:, None], 0., em_h), R["att_h"], True)
        arr_u, out_u = _transit(np.where(R["up_h"][:, None], em_h, 0.), R["att_h"], False)
        cap = (arr_d + arr_u) * (1. - R["att_h"])
        cap[:, -1] += out_d * R["keep_h"][0]; cap[:, 0] += out_u * R["keep_h"][1]
        ct = cap * R["fr_h"] / w; rc = cap * (1. - R["fr_h"]) / w
        h_new = np.minimum(h_new + ct, Nh)
        nt = n_new.sum(axis=2)
        with np.errstate(divide="ignore", invalid="ignore"):
            f = np.where(nt > 0, np.minimum(rc / np.where(nt > 0, nt, 1.), 1.), 0.)
        n_new = n_new * (1. - f)[:, :, None]
    return np.clip(n_new, 0., Nk), np.clip(h_new, 0., Nh)


def _ct_lin(c, cc, sig_a):
    """Column readings moved by the trapped charge since the anchor (1-D response, pinned surface)."""
    d = (_ct_sigma(c) - sig_a) * Q                                  # C/m^2
    out = dict(cc)
    out["P"] = cc["P"] + d @ c.ct_G.T
    return out


def ct_dvth(c):
    """Threshold shift of the trapped charge, 1-D per column (charge-centroid
    formula dV_th = -sum sigma s / ..., s the elastance from the gate), area-weighted."""
    sig = _ct_sigma(c) * Q                                          # C/m^2 per node
    dv = -(sig * c.ct_sn[None, :]).sum(axis=1)
    return float(np.sum(dv * c.Wvt) / np.sum(c.Wvt))


def ct_transient(c, VG, t1, VD=0., VS=0., VB=0., t0=1e-9, per_dec=5, on_point=None, rows=None, t_off=0.,
                 dpsi=0.01):
    """The trap layer under the bias from t = 0 to t1: rows of dict(t, ne
    (net trapped electrons per cm^2), nh (holes), centroid (nm from the
    tunnel oxide), dVth (1-D), J_in (A/cm^2 injected from the channel), ...)."""
    kT = KB * c.T
    v = c.bias(VG, VD, VS, VB)
    _ct_push(c)
    if not c.solve(v):
        c.ramp(v, 8)
    cc = _ct_read(c); sig_a = _ct_sigma(c).copy()
    n = max(2, int(round(per_dec * math.log10(t1 / t0))) + 1)
    times = np.concatenate([[0.], np.logspace(math.log10(t0), math.log10(t1), n)])
    rows = [] if rows is None else rows
    tt = 0.; dt = t0
    A = np.sum(c.Acol)
    def rec(tt, R):
        ntot = (c.ct_n.sum(axis=2) * c.ct_w[None, :] * c.Acol[:, None]).sum()
        htot = (c.ct_h * c.ct_w[None, :] * c.Acol[:, None]).sum()
        net = ntot - htot
        qy = (c.ct_n.sum(axis=2) * c.ct_w[None, :] * c.Acol[:, None]).sum(axis=0)      # the trapped electrons
        cen = float(np.sum(qy * (c.ct_P[-1] - c.ct_y)) / np.sum(qy)) * 1e9 if abs(np.sum(qy)) > 0 else float("nan")
        r = dict(t=t_off + tt, ne=net / A * 1e-4, n_e=ntot / A * 1e-4, n_h=htot / A * 1e-4, centroid=cen,
                 dVth=ct_dvth(c), J_in=float(np.sum(R["Fe_si"] * c.Acol) / A) * Q * 1e-4,
                 J_g=float(np.sum(R["Fe_g"] * c.Acol) / A) * Q * 1e-4,
                 J_h=float(np.sum(R["Fh_si"] * c.Acol) / A) * Q * 1e-4,
                 J_out=float(np.sum(R["out_e"] * c.Acol) / A) * Q * 1e-4)
        rows.append(r)
        if on_point: on_point(r)
    R = _ct_rates(c, cc, VG, kT)
    rec(0., R)
    for tb in times[1:]:
        while tt < tb * (1. - 1e-12):
            if c.job is not None and getattr(c.job, "stop", False):
                break
            cl = _ct_lin(c, cc, sig_a)
            R = _ct_rates(c, cl, VG, kT)
            h = min(dt, tb - tt)
            for _ in range(40):
                n_new, h_new = _ct_step(c, R, h)
                ds = ((h_new - n_new.sum(axis=2)) - (c.ct_h - c.ct_n.sum(axis=2))) * c.ct_w[None, :] * Q
                dP = np.max(np.abs(ds @ c.ct_G.T)) if ds.size else 0.
                if not np.isfinite(dP):
                    raise RuntimeError("the trap kinetics gave a non-finite charge")
                if dP <= dpsi or h <= 1e-15:
                    break
                h *= 0.5
            c.ct_n, c.ct_h = n_new, h_new
            tt += h
            dt = h * (2. if dP < 0.25 * dpsi else 1.)
            dPa = np.max(np.abs(((_ct_sigma(c) - sig_a) * Q) @ c.ct_G.T))
            if dPa > DV_SOLVE:
                _ct_push(c)
                if not c.solve(v):
                    c.ramp(v, 8)
                cc = _ct_read(c); sig_a = _ct_sigma(c).copy()
        if c.job is not None and getattr(c.job, "stop", False):
            break
        rec(tt, _ct_rates(c, _ct_lin(c, cc, sig_a), VG, kT))
    _ct_push(c)
    return rows


def ct_window(t, solver=None, models=None, T=300., pgm=None, ers=None, log=None, job=None, on_point=None, cell=None,
              erase=True):
    """Program and erase a charge-trap cell from empty traps: V_th0, the
    program transient (V_th from the 1-D charge-centroid relation, scaled to
    the transfer curve at its end), the programmed V_th, the erase transient
    and the erased V_th."""
    log = log or (lambda *a: None)
    c = cell or Cell(t, solver, models, T, log=log, job=job).setup()
    mem = c.mem
    pgm = dict(mem.get("pgm", {}), **(pgm or {})); ers = dict(mem.get("ers", {}), **(ers or {}))
    vt0, V0, I0 = c.read_vth(2.)
    log(f"fresh cell (empty traps): V_th {vt0:.3f} V")
    log(f"program: V_G = {pgm['V']:g} V for {pgm['t']:g} s ...")
    rp = ct_transient(c, pgm["V"], pgm["t"], on_point=on_point)
    d1 = ct_dvth(c)
    vtp, Vp, Ip = c.read_vth(vt0 + d1)
    k = (vtp - vt0) / d1 if abs(d1) > 1e-3 else 1.
    log(f"programmed: V_th {vtp:.3f} V (1-D centroid relation {vt0 + d1:.3f} V)")
    for r in rp:
        r["Vth"] = vt0 + k * r["dVth"]
    if erase:
        log(f"erase: V_G = {ers['V']:g} V for {ers['t']:g} s ...")
        re_ = ct_transient(c, ers["V"], ers["t"], on_point=on_point)
        d2 = ct_dvth(c)
        vte, Ve, Ie = c.read_vth(vt0 + d2 * k)
        log(f"erased: V_th {vte:.3f} V (1-D centroid relation, scaled {vt0 + k * d2:.3f} V)")
        _ct_scale(re_, vt0, d1, vtp, d2, vte)
    else:                                    # (program only: the programmed traps stay in c)
        re_, vte, Ve, Ie = [], float("nan"), None, None
    return dict(kind="ct", rows_p=rp, rows_e=re_, Vth0=vt0, Vth_p=vtp, Vth_e=vte, window=vtp - vte, k2d=k,
                pgm=pgm, ers=ers, curves=dict(fresh=(V0, I0), programmed=(Vp, Ip), erased=(Ve, Ie)),
                read=dict(mem["read"]), tun=c.tun, blk=c.blk, traps=dict(c.ct_p), cell=c)


def _ct_scale(rows, vt0, da, va, db, vb):
    """V_th of transient rows between two transfer-curve reads: the 1-D
    centroid shift scaled by a factor that moves linearly with it from
    (va - vt0)/da at the first read to (vb - vt0)/db at the second (the 2-D
    weight of the charge changes as its profile moves)."""
    ka = (va - vt0) / da if abs(da) > 1e-3 else 1.
    kb = (vb - vt0) / db if abs(db) > 1e-3 else ka
    for r in rows:
        f = (r["dVth"] - da) / (db - da) if abs(db - da) > 1e-6 else 1.
        f = min(max(f, 0.), 1.)
        r["Vth"] = vt0 + (ka + (kb - ka) * f) * r["dVth"]
    return kb


def ct_retention(t, solver=None, models=None, T=358., t1=3.2e8, cell=None, Vth0=None, k2d=1., VG=0., log=None,
                 job=None, on_point=None):
    """Charge loss of the trap layer's present occupancies at temperature T
    (a cell from ct_window; else the template's stored charge) with the gate
    at VG, from 1 s to t1."""
    log = log or (lambda *a: None)
    c = cell or Cell(t, solver, models, 300., log=log, job=job).setup()
    if Vth0 is None:
        n_, h_ = c.ct_n.copy(), c.ct_h.copy()
        c.ct_n[:] = 0.; c.ct_h[:] = 0.; _ct_push(c)
        Vth0, _, _ = c.read_vth(2.)
        c.ct_n, c.ct_h = n_, h_
    T0 = c.T
    c.setup(T, keep=True)
    log(f"retention at {T - 273.15:g} °C ...")
    rows = ct_transient(c, VG, t1, t0=1., per_dec=2, on_point=on_point)
    # V_th read at the end (back at the read temperature) against the start
    c.setup(T0, keep=True); _ct_push(c)
    d0, d1 = rows[0]["dVth"], rows[-1]["dVth"]
    v1, _, _ = c.read_vth(Vth0 + k2d * d1)
    _ct_scale(rows, Vth0, d0, Vth0 + k2d * d0, d1, v1)
    loss = (rows[-1]["ne"] - rows[0]["ne"]) / rows[0]["ne"] if rows[0]["ne"] else float("nan")
    return dict(kind="ct_retention", rows=rows, T=T, Vth0=Vth0, loss=loss, dVth=rows[-1]["Vth"] - rows[0]["Vth"], cell=c)


def ct_text(R):
    L = []
    if R["kind"] == "ct":
        p = R["traps"]
        L += [f"Stack (semiconductor side first): tunnel {', '.join(f'{m} {tl * 1e9:g} nm' for m, tl in R['tun'])}; "
              f"blocking {', '.join(f'{m} {tl * 1e9:g} nm' for m, tl in R['blk'])}",
              f"Traps: electrons {p['Nte']:.2g} cm^-3 at {p['Et']:g} ± {p['sE']:g} eV, holes {p['Nth']:.2g} cm^-3 at "
              f"{p['Eh']:g} eV; sigma_n {p['sig_n']:.2g}, sigma_p {p['sig_p']:.2g}, sigma_r {p['sig_r']:.2g} cm^2; "
              f"nu0 {p['nu0']:.2g} 1/s",
              f"Read: I_D = {R['read']['I']:.3g} A at V_D = {R['read']['VD']:g} V",
              f"Fresh (empty traps): V_th = {R['Vth0']:.3f} V",
              f"Program {R['pgm']['V']:g} V, {R['pgm']['t']:g} s: V_th = {R['Vth_p']:.3f} V "
              f"({R['rows_p'][-1]['ne']:.3e} net electrons/cm2, centroid {R['rows_p'][-1]['centroid']:.2f} nm "
              "from the tunnel oxide)",
              f"Erase {R['ers']['V']:g} V, {R['ers']['t']:g} s: V_th = {R['Vth_e']:.3f} V "
              f"({R['rows_e'][-1]['ne']:.3e} net electrons/cm2)",
              f"Threshold window: {R['window']:.3f} V  (the 1-D charge-centroid relation x {R['k2d']:.3f} matches "
              "the transfer curve after the program)", ""]
        for nm, rows in (("Program", R["rows_p"]), ("Erase", R["rows_e"])):
            L.append(f"{nm} transient:")
            L.append(f"{'t (s)':>10} {'V_th (V)':>9} {'net e/cm2':>11} {'e/cm2':>10} {'h/cm2':>10} {'centroid':>9} "
                     f"{'J_in (A/cm2)':>13} {'J_h (A/cm2)':>12} {'J_gate in':>11}")
            for r in rows:
                L.append(f"{r['t']:10.3g} {r['Vth']:9.3f} {r['ne']:11.3e} {r['n_e']:10.3e} {r['n_h']:10.3e} "
                         f"{r['centroid']:9.2f} {r['J_in']:13.3e} {r['J_h']:12.3e} {r['J_g']:11.3e}")
            L.append("")
        L.append("J_in: electrons from the channel entering the trap layer; J_h: holes from the channel; "
                 "J_gate in: electrons from the gate (the erase saturation).")
    else:
        rows = R["rows"]
        L += [f"Retention at {R['T'] - 273.15:g} °C, the gate at 0 V: {rows[0]['ne']:.4e} net electrons/cm2 at 1 s, "
              f"{rows[-1]['ne']:.4e} after {rows[-1]['t']:.3g} s ({100 * R['loss']:.3g} %)",
              f"V_th {rows[0]['Vth']:.4f} V -> {rows[-1]['Vth']:.4f} V (dV_th {1e3 * R['dVth']:.3g} mV)", "",
              f"{'t (s)':>10} {'V_th (V)':>9} {'net e/cm2':>12} {'centroid (nm)':>14}"]
        for r in rows:
            L.append(f"{r['t']:10.3g} {r['Vth']:9.4f} {r['ne']:12.4e} {r['centroid']:14.2f}")
        L.append("")
        L.append("Loss by thermal (Poole-Frenkel) emission from the traps' depth distribution and by "
                 "trap-to-band tunnelling through the tunnel oxide; the layer's empty traps capture emitted "
                 "carriers again, and the band offsets at its edges hold them unless they tunnel out.")
    return "\n".join(L)


# ─── 6T SRAM: butterfly, static noise margin, write margin ──────────────────
# A symmetric cell is two identical halves (access transistor, pull-down,
# pull-up) cross-coupled: one half's transfer curve V_Q(V_QB) with Q floating
# and its mirror (the other half: V_QB(V_Q)) form the butterfly.  The static
# noise margin is the side of the largest square that fits in its smaller
# lobe (Seevinck, List and Lohstroh 1987: rotate by 45 degrees, the square's
# diagonal is the largest vertical gap between the curves).  Hold: word line
# low; read: word line and both bit lines at V_DD (the access transistor
# fights the pull-down: the read bump).  Write margin: the old '1' at Q (QB =
# 0), the word line high, the bit line swept down from V_DD: the cell flips
# when V_Q falls to the other half's trip point (where its read curve crosses
# V_out = V_in); the write margin is that bit-line voltage.
WNM_TOL = 5e-3                      # V: a lobe smaller than this is no lobe (the curves' sampling)


def snm_two(xa, ya, xr, yr, n=801):
    """Seevinck's static noise margin of curve A (ya(xa)) against the mirror
    of curve R (the points (yr, xr)): (smaller lobe, lobe 1, lobe 2) in V;
    a lobe that does not exist is 0."""
    r2 = math.sqrt(2.)
    ua, va = (np.asarray(xa) - np.asarray(ya)) / r2, (np.asarray(xa) + np.asarray(ya)) / r2
    ub, vb = (np.asarray(yr) - np.asarray(xr)) / r2, (np.asarray(yr) + np.asarray(xr)) / r2
    oa = np.argsort(ua); ob = np.argsort(ub)
    lo = max(ua.min(), ub.min()); hi = min(ua.max(), ub.max())
    if not hi > lo:
        return 0., 0., 0.
    u = np.linspace(lo, hi, n)
    D = np.interp(u, ua[oa], va[oa]) - np.interp(u, ub[ob], vb[ob])
    l1 = max(float(D.max()), 0.) / r2; l2 = max(float(-D.min()), 0.) / r2
    return min(l1, l2), l1, l2


def _cross(x, y, level, descending=True):
    """First x where y crosses level (linear interpolation); nan if it does not."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    for k in range(1, len(x)):
        a, b = y[k - 1] - level, y[k] - level
        if a == 0.:
            return float(x[k - 1])
        if a * b < 0.:
            return float(x[k - 1] + (x[k] - x[k - 1]) * a / (a - b))
    return float("nan")


def sram_analyse(t, solver=None, models=None, T=300., N=17, write_vtc=True, log=None, job=None, on_curve=None):
    """Hold and read butterflies (SNM), the write margin by the bit-line sweep
    and (write_vtc) the write transfer curve of a 6T SRAM half-cell template
    (t['memory']['kind'] == 'sram')."""
    import main as M
    log = log or (lambda *a: None)
    mem = t.get("memory") or {}
    if mem.get("kind") != "sram":
        raise ValueError("this device is not an SRAM half-cell (start from the 6T SRAM template)")
    solver = solver or (2000, 1000, 500, 1e-8, 1e-6, 1., 1.)
    models = int(t.get("models", 255) if models is None else models)
    VDD = float(mem.get("VDD", 1.2)); cons = t["cons"]
    g = lambda k: M.group_of(cons, mem[k])
    wl, bl, q, qb, vdd = g("wl"), g("bl"), g("q"), g("qb"), g("vdd")
    if not (wl and bl and q and qb and vdd):
        raise ValueError("the SRAM half-cell needs the nets WL, BL, Q, QB and VDD")
    M.setup_device(t, solver=solver, models=models, T=T)
    def volts(WL, BL, QB, Qv=VDD):
        v = [float(c.V) for c in cons]
        for k in range(len(cons)):
            if k in wl: v[k] = WL
            elif k in bl: v[k] = BL
            elif k in qb: v[k] = QB
            elif k in q: v[k] = Qv
            elif k in vdd: v[k] = VDD
        return v
    def vtc(WL, BL, tag):
        v = volts(WL, BL, 0.)
        ok, Vf = M.run_point(cons, q, job, v)
        R = M.run_sweep(cons, qb, 0., VDD, int(N), flt=q, job=job, vapp=v, refine=False)
        okc = np.asarray(R["conv"], bool)
        x, y = np.asarray(R["V"], float)[okc], np.asarray(R["Vf"], float)[okc]
        log(f"{tag} transfer curve: {okc.sum()}/{len(okc)} points, V_Q {y[0]:.3f} -> {y[-1]:.3f} V")
        if on_curve: on_curve(tag, x, y)
        return x, y, bool(okc.all())
    out = dict(VDD=VDD, ratio=dict(mem.get("ratio") or {}))
    xh, yh, okh = vtc(0., VDD, "hold")
    out["hold"] = (xh, yh); out["snm_hold"] = snm_two(xh, yh, xh, yh)
    xr, yr, okr = vtc(VDD, VDD, "read")
    out["read"] = (xr, yr); out["snm_read"] = snm_two(xr, yr, xr, yr)
    out["bump"] = float(yr[-1]) if len(yr) else float("nan")
    out["trip"] = _cross(xr, yr - xr, 0.)                       # V_out = V_in on the read curve
    if write_vtc:
        xw, yw, okw = vtc(VDD, 0., "write")
        out["write"] = (xw, yw); out["wnm"] = snm_two(xw, yw, xr, yr)
    # bit-line sweep: Q = '1', QB = 0, WL = VDD
    v = volts(VDD, VDD, 0.)
    M.run_point(cons, q, job, v)
    R = M.run_sweep(cons, bl, VDD, 0., int(N), flt=q, job=job, vapp=v, refine=False)
    okc = np.asarray(R["conv"], bool)
    xb, yb = np.asarray(R["V"], float)[okc], np.asarray(R["Vf"], float)[okc]
    out["blsweep"] = (xb, yb)
    if on_curve: on_curve("bit-line sweep", xb, yb)
    out["wm"] = _cross(xb, yb, out["trip"]) if out["trip"] == out["trip"] else float("nan")
    out["ok"] = okh and okr and bool(okc.all())
    log(f"hold SNM {1e3 * out['snm_hold'][0]:.1f} mV, read SNM {1e3 * out['snm_read'][0]:.1f} mV, "
        f"write margin {out['wm']:.3f} V")
    return out


def sram_text(R):
    r = R["ratio"]; VDD = R["VDD"]
    L = [f"6T SRAM half-cell at V_DD = {VDD:g} V" + (f": pass gate L {r.get('L_pg', 0):g} nm, pull-down "
         f"{r.get('L_pd', 0):g} nm, pull-up {r.get('L_pu', 0):g} nm (one width: the cell ratio comes from the lengths)"
         if r else ""),
         f"Hold static noise margin: {1e3 * R['snm_hold'][0]:.1f} mV (lobes {1e3 * R['snm_hold'][1]:.1f} / "
         f"{1e3 * R['snm_hold'][2]:.1f} mV)",
         f"Read static noise margin: {1e3 * R['snm_read'][0]:.1f} mV (lobes {1e3 * R['snm_read'][1]:.1f} / "
         f"{1e3 * R['snm_read'][2]:.1f} mV); read bump (V_Q with QB at V_DD): {1e3 * R['bump']:.0f} mV",
         f"Trip point of the read curve (V_out = V_in): {R['trip']:.3f} V",
         f"Write margin (bit-line sweep): the cell flips at V_BL = {R['wm']:.3f} V"
         + ("" if R["wm"] == R["wm"] else " - NOT written down to 0 V: the pass gate cannot beat the pull-up")]
    if "wnm" in R:
        w = R["wnm"]
        L.append("Write butterfly (write curve against the other half's read curve): "
                 + ("one crossing - writable" if w[0] < WNM_TOL else f"two lobes, the smaller {1e3 * w[0]:.1f} mV - "
                    "NOT writable"))
    L += ["", "Seevinck's method: the largest square in each lobe of the butterfly (the curve and its mirror);",
          "the static noise margin is the smaller.  Isothermal DC; the cell's two halves taken identical."]
    for key, nm in (("hold", "Hold"), ("read", "Read"), ("write", "Write")):
        if key in R:
            x, y = R[key]
            L.append(""); L.append(f"{nm} transfer curve: V_QB (V) -> V_Q (V)")
            L.append("  " + "  ".join(f"{a:.3f}:{b:.3f}" for a, b in zip(x, y)))
    x, y = R["blsweep"]
    L.append(""); L.append("Bit-line sweep: V_BL (V) -> V_Q (V)")
    L.append("  " + "  ".join(f"{a:.3f}:{b:.3f}" for a, b in zip(x, y)))
    return "\n".join(L)
