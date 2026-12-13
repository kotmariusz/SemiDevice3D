# 4. Contacts, gates and interfaces

[Theory guide](README.md) · previous: [3. Generation and recombination](03-generation-and-recombination.md) · next: [5. Discretisation](05-discretisation.md)

The equations of chapters 1-3 hold inside the device. This chapter covers
what happens at its edges: the terminals, where voltages are applied and
currents measured; the gates, which act through an insulator; and the
interfaces, where oxide charge, traps and tunnelling live.

## 4.1 Boundary types

| boundary | what is fixed | used for |
|---|---|---|
| free surface | nothing flows through it: zero normal flux of $`\mathbf D`$, $`\mathbf J_n`$, $`\mathbf J_p`$ | the sides of a simulated cell (symmetry planes) and real free surfaces |
| ohmic contact | $`\varphi_n = \varphi_p = V`$, $`\psi`$ from charge neutrality | source, drain, emitter, substrate |
| ideal Schottky contact | $`\psi`$ from the metal's work function, densities in equilibrium with the metal | rectifying contacts without the switches below |
| metal contact (thermionic emission) | $`\psi`$ from the work function; $`n`$, $`p`$ exchanged with the metal at a finite rate | Schottky diodes, JBS anodes, any contact with a metal set |
| face gate | the oxide as a capacitor between the surface and the gate metal | planar MOS gates on a domain face |
| meshed gate | a metal electrode inside a meshed insulator | FinFET, GAA, trench gates, floating gates |

A free surface needs no special code in the box method: a face with nothing
beyond it carries no flux ([chapter 5](05-discretisation.md)). That is why
half a symmetric device can be simulated with its symmetry plane as a free
surface.

## 4.2 Ohmic contacts

An ideal ohmic contact holds the semiconductor at equilibrium with the
contact's Fermi level: both quasi-Fermi potentials equal the applied
voltage. The potential follows from charge neutrality,
$`p - n + N_D - N_A = 0`$, which for Boltzmann statistics has a closed form:

```math
\psi = V + V_T\left[\operatorname{arsinh}\frac{N_D - N_A}{2n_{i,\text{eff}}} - \frac{\ell_c - \ell_v}{2}\right]
```

The second term is the intrinsic level's offset from the gauge. With deep
traps, incomplete ionisation or Fermi-Dirac statistics there is no closed
form. Then the root of the full neutrality, trapped charge included, is
found by a safeguarded Newton iteration (`neutral_psi`). An ohmic contact
on compensated or trap-rich material therefore stays neutral.

The contact nodes' densities are fixed at those values. A contact that
injects minority carriers (a forward-biased diode's) sees an infinite
surface recombination velocity there, which is what an ideal ohmic contact
is.

## 4.3 Metal contacts: Schottky barriers

A metal on a semiconductor forms a barrier. For electrons it is
$`\phi_{Bn} = \Phi_m - \chi`$ in Schottky's ideal picture. Real surfaces pin
the Fermi level, so the program takes, in this order:
- measured barriers where they exist (Al/n-Si 0.72 eV, Ti/n-Si 0.50,
  PtSi/n-Si 0.84, Ni/4H-SiC 1.5 eV, and others);
- the Cowley-Sze pinning model for any other pair:
  $`\phi_{Bn} = S(\Phi_m - \chi) + (1 - S)\phi_\text{pin}`$, with silicon
  $`S`$ = 0.27 and $`\phi_\text{pin}`$ = 0.80 eV, GaAs strongly pinned
  ($`S \approx 0.07`$), SiC and GaN $`S \approx 0.4`$.

The hole barrier is $`E_g - \phi_{Bn}`$. The list of metals is in the
[manual](../MANUAL.md#contact-metals).

At the contact, $`\psi`$ is fixed by the barrier. In the core's gauge that is
$`\psi = V + C_\text{ref} - \Phi_m`$, with $`\Phi_m`$ the effective work
function that gives the chosen barrier.

**Thermionic emission** (`M_TE`, on by default). Instead of pinning the
densities, each contact node exchanges carriers with the metal at the
Richardson velocity:

```math
J_n = q\,v_n\,(n - n_0),
\qquad
v_n = \frac{A_n^{**}T^2}{qN_c},
\qquad
J_p = q\,v_p\,(p - p_0)
```

$`n_0`$ and $`p_0`$ are the densities in equilibrium with the metal across
the (lowered) barrier. The effective Richardson constants for silicon are
112 A/cm²K² for electrons and 32 for holes (Crowell 1965; Andrews and
Lepselter 1970). For n-Si, $`v_n`$ = 2.2e6 cm/s at 300 K. The exchange
is implicit in the continuity matrix, so it costs no extra iterations.
Together with drift and diffusion through the depletion region, this is
Crowell and Sze's thermionic-emission-diffusion theory.

**Image-force lowering.** An electron near a metal is pulled back by its
image charge. That rounds the barrier's top and lowers it by

```math
\Delta\phi = \sqrt{\frac{qF}{4\pi\varepsilon_s}},
\qquad
x_m = \frac{\Delta\phi}{2F}
```

where $`F`$ is the field at the interface. In silicon:

| $`F`$ (V/cm) | 1e4 | 1e5 | 1e6 |
|---|---|---|---|
| $`\Delta\phi`$ (mV) | 11 | 35 | 111 |
| $`x_m`$ (nm) | 5.5 | 1.75 | 0.55 |

The program puts the image potential into the band itself (`te_img`): a flat
top up to $`x_m`$, then $`-q/16\pi\varepsilon x`$ beyond it. It enters as a
band term like confinement, screened by the free carriers (it dies out
within a few Debye lengths of neutral material). The drift-diffusion
current then crosses the lowered barrier on its own. This is why a
simulated Schottky diode's reverse current keeps rising with voltage, as a
real one's does, while equilibrium stays exactly current-free.

**Worked example.** Al on n-Si, $`\phi_{Bn}`$ = 0.72 eV:
$`J_s = A^{**}T^2e^{-\phi_{Bn}/kT} = 112\cdot300^2\cdot e^{-27.85} = 8.1\times10^{-6}`$ A/cm².
Section 14 checks simulated Schottky diodes against Crowell-Sze theory,
within 0.22 %.

**Tunnelling through the barrier** (`M_SBT`, on by default). On heavily
doped semiconductor the barrier is only a few nanometres thick, and
carriers tunnel through it (field emission) or through its upper part
(thermionic-field emission, Padovani and Stratton 1966). For each contact
node's column along the normal (60 nm deep), the core evaluates

```math
dJ = \frac{A^{**}T}{k}\,\mathcal T(E)\left[\ln\!\left(1 + e^{(E_{Fm} - E)/kT}\right) - \ln\!\left(1 + e^{(E_F(x_t) - E)/kT}\right)\right]dE
```

with the WKB transmission $`\mathcal T(E)`$ through the actual band, image
force included. The carriers are deposited at the classical turning point
$`x_t`$, where the energy meets the band. This is what makes a metal on 1e20
cm⁻³ silicon ohmic, with $`\rho_c`$ ≈ 1e-7 to 1e-6 Ω·cm². Section 14 checks
the contact resistivity against a Tsu-Esaki integral over 8 decades, within
0.3-5 %.

## 4.4 MOS gates

A gate is a metal (or degenerate polysilicon) separated from the
semiconductor by an insulator. The metal sits at
$`\psi_m = V_G + C_\text{ref} - \Phi_m`$, which carries the work-function
difference. The program has two ways to put the insulator in:

**Face gate (Robin condition).** The oxide is not meshed. At the
semiconductor's surface nodes the normal displacement is that of a
parallel-plate capacitor:

```math
\varepsilon_s\frac{\partial\psi}{\partial n}\Big|_\text{surface} = C_\text{ox}(\psi_m - \psi_s),
\qquad
C_\text{ox} = \frac{\varepsilon_\text{ox}}{t_\text{ox}}
```

That is exact for a uniform oxide and costs nothing. It is used by the
planar templates, with any stack of layers in series.

**Meshed insulator.** The oxide is a region of the mesh. The gate is a
metal electrode on its far side or buried inside it. Poisson's equation
runs through the oxide with $`\varepsilon_\text{ox}`$ and no carriers.
FinFETs, GAA wires and sheets, trench MOSFETs, rounded oxides and floating
gates need this.

**Worked example: threshold of a long-channel NMOS.** Take
$`N_A`$ = 1e17 cm⁻³, $`t_\text{ox}`$ = 10 nm and an n⁺ polysilicon gate
($`\Phi_m = \chi_\text{Si}`$ = 4.05 eV):
- $`C_\text{ox}`$ = 3.45e-7 F/cm².
- $`\phi_F = V_T\ln(N_A/n_i)`$ = 0.415 V.
- Depletion charge at threshold: $`Q_d = \sqrt{2\varepsilon_sqN_A\,2\phi_F}`$, so $`Q_d/C_\text{ox}`$ = 0.481 V.
- Flat band: $`\Phi_{ms} = \Phi_m - (C_\text{ref} + \phi_F) = 4.05 - (4.611 + 0.415) = -0.976`$ V.

So $`V_T = \Phi_{ms} + 2\phi_F + Q_d/C_\text{ox} = 0.33`$ V. Section 6 checks
the MOS capacitor's flat band (to 0.06 mV) and the surface potential
$`\psi_s(V_T) = 2\phi_F`$. Section 19 checks the whole low-frequency C-V
curve against the exact Poisson-Boltzmann result, within 0.03 %.

## 4.5 Charge at interfaces

- **Fixed oxide charge** $`Q_f`$ (per cm²). A face gate carries its own
  (Contacts page, the gate's oxide charge), a sheet at the interface inside
  the Robin condition. In a meshed device, a fixed sheet (`Sheet`, any
  plane) or fixed charge in a region does the same (`Dev.Nf`). Either one
  shifts the flat band by $`-Q_f/C_\text{ox}`$.
- **Interface traps** $`D_\text{it}`$ (per cm² eV) are deep levels spread
  over the gap at the interface (the defect library's "interface" kinds,
  and SiC's band tail near $`E_c`$, after Potbhare et al.). They hold charge
  that depends on the surface potential. That stretches the subthreshold
  swing to $`S = (kT/q)\ln10\,(1 + (C_\text{dep} + qD_\text{it})/C_\text{ox})`$.
  Section 15 checks this swing.
- **Polarisation charge** in AlGaN/GaN: the spontaneous and piezoelectric
  polarisation leaves a fixed sheet at the heterointerface (Ambacher et al.
  1999). The HEMT templates set it as a `Sheet` of +1.2e13 cm⁻² under the
  AlGaN barrier. It is what forms the two-dimensional electron gas without
  doping. Surface donors, assumed to compensate the top polarisation
  charge, supply its electrons (Ibbetson et al. 2000).

## 4.6 Tunnelling through gate stacks

Thin oxides leak by direct tunnelling. Thick ones under high fields leak by
Fowler-Nordheim tunnelling. Both are one integral (`tun_T`, `tun_int`), the
Tsu-Esaki current with WKB transmission through the stack:

```math
J = \frac{4\pi q\,m_s kT}{h^3}\int\mathcal T(E)\,
\ln\frac{1 + e^{(E_{F,s} - E)/kT}}{1 + e^{(E_{F,g} - E)/kT}}\,dE,
\qquad
\mathcal T(E) = \exp\!\left(-2\sum_\text{layers}\int\kappa\,dx\right),
\quad
\kappa = \frac{\sqrt{2m_t\,(E_c^\text{ox}(x) - E)}}{\hbar}
```

$`m_s`$ is the supply mass of the semiconductor (0.5 for Si) and $`m_t`$ the
tunnelling mass in each layer (SiO₂: 0.42 for electrons, 0.33 for holes;
the table in [1.3](01-bands-and-statistics.md#13-material-parameters)). The
potential is linear in every layer, from the series capacitance between the
node and the metal. Once the drop across the oxide exceeds its barrier,
the barrier turns triangular, and the same integral becomes Fowler-Nordheim
tunnelling. Over-barrier emission is in it too ($`\mathcal T = 1`$).

**The supply.** Carriers pressed against the interface by the field (an
inversion or accumulation layer) supply the current by how often they hit
the wall, that is, by their pressure. For Boltzmann carriers along the
normal the contact theorem gives it exactly:
$`kT\,n(0) = kT\,n(z_1) + q\int_0^{z_1}nF\,dz`$, summed over the column of
nodes from the interface. That makes the current independent of the mesh
and of the quantum correction. MLDA empties the first nanometre but does
not change the pressure, which is sheet charge times field.

**Worked examples (section 11).** 1.2 nm of SiO₂ at 1 V carries 81 A/cm²
by direct tunnelling. Through 8 nm under Fowler-Nordheim conditions, the
slope of $`\ln(J/F^2)`$ against $`1/F`$ is 2.25e10 V/m, against the measured
2.3-2.5e10 V/m (Lenzlinger and Snow 1969: 2.5e10). The memory cells of
[chapter 10](10-memory-and-tunnel-devices.md) use the same integral per
column of the stack, in time.

## 4.7 Heterojunctions

Two semiconductors meet at a node pair with a material on each side. The
band offsets come from the electron affinities and gaps ($`\Delta E_c = \Delta\chi`$,
[1.3](01-bands-and-statistics.md#13-material-parameters)). They enter the
Scharfetter-Gummel flux as a step in $`\ell_c`$ and $`\ell_v`$ between the
two nodes ([chapter 5](05-discretisation.md)). Drift-diffusion then carries
the carriers over the spike in equilibrium with the band on each side,
with no thermionic-emission limit at the heterointerface itself. This is
good for graded and type-I junctions at normal currents. It is not good for
abrupt spikes where hot-electron emission over the spike controls the
current. Section 5 checks $`V_\text{bi}`$ and $`\Delta E_c`$ of AlGaAs/GaAs
and AlGaN/GaN junctions exactly.

## Where it is

| | |
|---|---|
| contact setup | `prepare`, `apply_bc`, `neutral_psi` |
| thermionic emission, image force, barrier tunnelling | `te_one`, `te_img`, `te_apply_img`, `te_update` |
| face gates (Robin), gate stacks | `rob_*` entries; `tun_stack` |
| gate tunnelling | `tun_T`, `tun_int`, `wkb_seg`, `tun_update` |
| switches | `M_TE`, `M_SBT`, `M_TUN` (`main.py`) |
| metals and barriers | `METALS` in `main.py` (Contacts page) |

## Checked by

Sections 5 (heterojunctions), 6 (MOS capacitor), 11 (gate tunnelling),
14 (Schottky diodes, contact resistivity, Al ohmic on n⁺ and rectifying on
n⁻), 15 (oxide charge, D_it), 19 (MOS C-V, oxide field) and 46 (the
tunnelling integral against Fowler-Nordheim).
