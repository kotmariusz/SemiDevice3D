# 9. Process, strain and hot carriers

[Theory guide](README.md) · previous: [8. Light and heat](08-light-and-heat.md) · next: [10. Memory and tunnel devices](10-memory-and-tunnel-devices.md)

Modern CMOS is shaped as much by the process as by the layout: implanted
and annealed doping profiles, mechanical stress built in on purpose, and
the damage that hot carriers do over years of use. This chapter covers the
three models added in 0.3.1. They feed the core through quantities the
earlier chapters already have: the doping $`N_D`$, $`N_A`$ of every node,
the mobility and band edges, and interface traps.

## 9.1 Ion implantation

**The profile of one implant.** An ion beam of energy $`E`$ and dose
$`\Phi`$ (ions/cm²) stops in a distribution of depths. To first order it is
a Gaussian around the projected range $`R_p`$ with the straggle
$`\Delta R_p`$, and spreads sideways with the lateral straggle
$`\Delta R_\perp`$:

```math
N(d) = \frac{\Phi}{\sqrt{2\pi}\,\Delta R_p}\,\exp\!\left(-\frac{(d - R_p)^2}{2\,\Delta R_p^2}\right),
\qquad
N_\text{peak} = \frac{\Phi}{\sqrt{2\pi}\,\Delta R_p} \approx 0.4\,\frac{\Phi}{\Delta R_p}.
```

$`R_p`$, $`\Delta R_p`$ and $`\Delta R_\perp`$ come from a range table for
B, P, As, Sb and In in silicon, interpolated in $`\log E`$ (rounded values
of the kind SRIM gives, within about 15-20 %, no channelling tails;
BF₂ is boron at 11/49 of the energy). For exact numbers a profile can be
typed by its peak, depth and straggle instead.

| ion | energy | $`R_p`$ | $`\Delta R_p`$ | $`\Delta R_\perp`$ |
|---|---|---|---|---|
| B | 10 keV | 37 nm | 19.5 nm | 22 nm |
| P | 30 keV | 39 nm | 18.3 nm | 13.5 nm |
| As | 30 keV | 23 nm | 8.5 nm | 6.1 nm |
| In | 100 keV | 46 nm | 13.4 nm | 9.9 nm |

**Worked example.** An arsenic source/drain implant, 30 keV,
10¹⁵ cm⁻²: $`N_\text{peak} = 10^{15}/(2.507 \times 8.5\times10^{-7}) = 4.7\times10^{20}`$ cm⁻³
at 23 nm. That is above what silicon keeps electrically active, so recipe
implants of one species are added up and capped at the active limit
(As 3·10²⁰, B 2·10²⁰, In 8·10¹⁷ cm⁻³). A boron well implant at 10 keV,
10¹³ cm⁻² peaks at 2.0·10¹⁸ cm⁻³ at 37 nm.

**Tilt and masks.** A beam tilted by $`\theta`$ stops at the depth
$`R_p\cos\theta`$ with the vertical variance
$`(\Delta R_p\cos\theta)^2 + (\Delta R_\perp\sin\theta)^2`$. An ion found at
depth $`d`$ entered the surface $`d\tan\theta`$ back along the beam, so the
mask window and each mask box (height $`h`$, casting a shadow
$`h\tan\theta`$) are applied at the entry point, with Gaussian edges of the
lateral straggle (products of error functions). Rotations (1, 2 or 4)
share the dose. This is how a tilted halo reaches under the gate edge.
Section 42: the dose with tilt, rotations and an anneal within 0.7 %; 0.2 %
of the dose inside a gate's shadow and 100 % beyond it.

**Annealing.** Diffusion at temperature $`T`$ for a time $`t`$ broadens a
Gaussian without changing its dose: every variance grows by $`2Dt`$. The
intrinsic diffusivities are Fair's charge-state sums,
$`D = \sum_i D_{0,i}\,e^{-E_{a,i}/kT}`$ (boron: $`0.037 + 0.72`$ cm²/s at
3.46 eV), with an optional enhancement factor for transient enhanced
diffusion. The profile is reflected at the surface (an image term), so the
dose stays in the silicon.

| boron anneal | $`D`$ | $`\sqrt{2Dt}`$, 10 s | $`\sqrt{2Dt}`$, 30 min |
|---|---|---|---|
| 900 °C | 1.0·10⁻¹⁵ cm²/s | 1.4 nm | 19 nm |
| 1000 °C | 1.5·10⁻¹⁴ cm²/s | 5.5 nm | 74 nm |
| 1050 °C | 5.0·10⁻¹⁴ cm²/s | 10 nm | 134 nm |

A 10 s spike anneal at 1000 °C barely moves the 19.5 nm straggle of the
10 keV boron implant ($`\sqrt{19.5^2 + 5.5^2} = 20.3`$ nm); a 30-minute
furnace anneal more than quadruples it. Transient enhanced diffusion
(interstitials from the implant damage) can raise $`D`$ by orders of
magnitude for the first seconds; that is what the enhancement factor is
for.

**On the mesh.** The profile is evaluated at the node positions (exact,
2e-16 against the formula, section 23), and the graded mesh puts lines at
the implant junctions (chapter 5).

## 9.2 Mechanical stress

**Why.** Stress changes silicon's band structure: it splits the six
conduction-band valleys and the heavy- and light-hole bands, changes the
effective masses and the scattering, and so the mobility. Since the 90 nm
node, CMOS uses it on purpose: a tensile nitride liner over an n-FET, a
compressive liner or embedded SiGe source/drain for a p-FET.

**The elasticity problem** (`semistrain.py`). Linear elasticity on the
device's tensor mesh, extended upwards through the process layers above
the silicon (gate stack, spacers, liners; mechanical only):

```math
\nabla\cdot\boldsymbol\sigma = 0,
\qquad
\boldsymbol\sigma = \mathbf C : (\boldsymbol\varepsilon - \boldsymbol\varepsilon_0),
```

with eight-node brick elements, cubic silicon and SiGe (silicon's
$`C_{11}, C_{12}, C_{44}`$ = 165.7, 63.9, 79.6 GPa, germanium's 128.5, 48.3,
66.8 GPa, linear in between) rotated to
the device axes ($`x = [110]`$ the channel, $`y = [001]`$ the depth,
$`z = [1\bar10]`$), isotropic films. The loads are eigenstrains
$`\boldsymbol\varepsilon_0`$: a SiGe region's lattice mismatch and each
film's intrinsic stress $`\sigma_0`$
($`\varepsilon_0 = -\sigma_0(1-2\nu)/E`$). Symmetry planes at the $`x`$ and
$`z`$ faces (the device repeats mirrored), the bottom held, plane strain
for a device uniform along $`z`$. Matrix-free conjugate gradients with a
Jacobi preconditioner.

**Worked example: a SiGe film** (section 43). A pseudomorphic
Si₀.₇₅Ge₀.₂₅ film on (001) silicon takes silicon's in-plane lattice
constant. Its own lattice constant is
$`a = 5.431 + 0.20x + 0.027x^2 = 5.4827`$ Å (Dismukes 1964), so the
in-plane strain is

```math
\varepsilon_\parallel = -\frac{0.20x + 0.027x^2}{5.431} = -0.952\ \%.
```

A biaxially strained cubic film on (001) has the stress
$`\sigma_\parallel = M\varepsilon_\parallel`$ with the biaxial modulus
$`M = C_{11} + C_{12} - 2C_{12}^2/C_{11}`$. With the alloy's
$`C_{11} = 156.4`$ and $`C_{12} = 60.0`$ GPa, $`M = 170.4`$ GPa and
$`\sigma_\parallel = -1.621`$ GPa. The finite-element solution gives
exactly this. Biaxial stress on (001) is the same in every in-plane
direction, so the rotation to $`[110]`$ does not change it.

**Mobility by piezoresistance** (Smith 1954). The low-field mobility along
each axis changes as

```math
\frac{\mu_i}{\mu_{i,0}} = 1 - \sum_j \pi_{ij}\,\sigma_{jj},
```

with Smith's coefficients rotated to $`[110]`$. For a stress along the
channel, the longitudinal coefficient is
$`\pi_l = (\pi_{11} + \pi_{12} + \pi_{44})/2`$:

| carrier | $`\pi_{11}, \pi_{12}, \pi_{44}`$ (10⁻¹¹/Pa) | $`\pi_l`$ along [110] | +100 MPa (tensile) | −1 GPa (compressive) |
|---|---|---|---|---|
| electrons | −102.2, 53.4, −13.6 | −31.2 | ×1.031 | ×0.69 |
| holes | 6.6, −1.1, 138.1 | +71.8 | ×0.93 | ×1.72 |

This is why n-FETs want tensile and p-FETs compressive stress along the
channel. Linear piezoresistance overestimates large stresses, so the
factor saturates at ×1.8 for electrons and ×3 for holes and does not fall
below ×0.4 (Thompson et al. 2004). Section 43: the mobility at 100 MPa
within 0.003 % of the formula.

**Band edges by deformation potentials.** The six $`\Delta`$ valleys shift
by $`\Xi_d\,\mathrm{tr}\,\boldsymbol\varepsilon + \Xi_u\,\varepsilon_{ii}`$
($`\Xi_d = 1.13`$, $`\Xi_u = 9.16`$ eV, Van de Walle and Martin 1986),
and $`E_c`$ moves by their Boltzmann average; the heavy and light hole
bands by
$`a_v\,\mathrm{tr}\,\boldsymbol\varepsilon \pm \sqrt{\tfrac{b^2}{2}\sum(\varepsilon_{ii} - \varepsilon_{jj})^2 + d^2\sum\varepsilon_{ij}^2}`$
($`a_v = 2.46`$, $`b = -2.10`$, $`d = -4.85`$ eV), $`E_v`$ their
average. A SiGe node takes the valence-band offset $`0.74x`$ eV instead
(People and Bean 1986). The shifts enter the core as band parameters
([1.8](01-bands-and-statistics.md#18-what-the-solver-sees)), so densities,
barriers and threshold voltages see them.

**The 65 nm templates.** A +1.5 GPa nitride liner puts +0.32 GPa along an
NMOS channel: $`\mu_n`$ ×1.16 and 542 µA/µm (+5 % on current, +13 % in the
linear region). Embedded Si₀.₇₅Ge₀.₂₅ in a PMOS source/drain gives
−0.35 GPa in the channel: $`\mu_p`$ ×1.26 and 421 µA/µm (+18 %). The
saturation current gains less than the mobility because velocity
saturation and the series resistance do not scale with it.

## 9.3 Hot carriers

**The problem.** Drift-diffusion gives the field, not the carriers'
energy. Near the drain of a short MOSFET the lateral field reaches
10⁵-10⁶ V/cm, and a few carriers gain enough energy to cross the 3.2 eV
Si/SiO₂ barrier (a gate current), to ionise (a substrate current), or to
break Si-H bonds at the interface (ageing).

**The lucky-electron model** (Shockley; Tam, Ko and Hu 1984). The chance
that an electron travels a distance $`d`$ without losing energy is
$`e^{-d/\lambda}`$, with $`\lambda = 9.2`$ nm the energy-relaxation mean
free path. To gain the barrier energy $`\Phi_b`$ in a field $`E`$ it must
travel $`d = \Phi_b/qE`$, so the lucky fraction is

```math
P = \exp\!\left(-\frac{\Phi_b}{q\lambda E}\right).
```

| lateral field | $`q\lambda E`$ | $`P`$ ($`\Phi_b`$ = 3.2 eV) | $`I_\text{sub}/I_D`$ (Hu) |
|---|---|---|---|
| 2·10⁵ V/cm | 0.18 eV | 2.8·10⁻⁸ | 2.4·10⁻⁴ |
| 3·10⁵ V/cm | 0.28 eV | 9.2·10⁻⁶ | 3.8·10⁻³ |
| 5·10⁵ V/cm | 0.46 eV | 9.5·10⁻⁴ | 4.2·10⁻² |

The exponential is why hot-carrier effects appear suddenly as a technology
shrinks. The gate current integrates this along the channel and into the
depth:

```math
I_g = W \iint \frac{|J|}{\lambda_r}\,e^{-\Phi_b/w}\,e^{-y/\lambda}\,P_\text{ox}\,F_V\,dx\,dy,
```

with $`\lambda_r = 61.6`$ nm the redirection length, the barrier lowered
by the image force and the oxide field
($`\Phi_b = 3.2 - \beta\sqrt{E_\text{ox}} - \alpha E_\text{ox}^{2/3}`$ eV),
$`P_\text{ox}`$ the chance to cross the image-force well, and $`w`$ the
carriers' mean energy. In SemiSim $`w`$ is not the local $`q\lambda E`$ but
relaxes along the channel, $`dw/dx = qE_J - w/\lambda`$, and is capped at the
potential drop the carriers have crossed since the source barrier
($`F_V`$ admits only a 0.1 eV tail beyond it). Without that cap the local
model gives impossible energies in a short channel, where the field is
high but the total drop is small: a 0.3 V drop cannot make 3 eV
electrons.

**Substrate current** (Hu et al. 1985):
$`I_\text{sub} = 2\,I_D\,(\lambda E_m/\Phi_i)\,e^{-\Phi_i/q\lambda E_m}`$, with
$`\Phi_i = 1.3`$ eV and the same energy cap. Section 43's 65 nm NMOS gives
$`I_\text{sub}/I_D = 4.6\cdot10^{-6}`$, far less than the uncapped table
above suggests at its peak field, because a carrier cannot gain more energy
than the potential drop it has crossed.

**Ageing** (Hu et al. 1985). Energetic electrons break Si-H bonds
($`\Phi_\text{it}`$ = 3.7 eV) and the interface traps grow as a power of
the stress time:

```math
\Delta N_\text{it}(x, t) = K\left[t\,\frac{I_D}{W}\,e^{-\Phi_\text{it}/w(x)}\right]^n,
\qquad n = 0.5,\ K = 4\times10^{11}\ \text{cm}^{-2}(\text{C/cm})^{-n}.
```

With $`I_D/W`$ = 0.5 mA/µm and $`E_m = 3\cdot10^5`$ V/cm this is
1.1·10¹¹ cm⁻² after three hours, the order of magnitude a typical
technology shows; $`K`$ and $`n`$ are what a process sets, and the user
can give their own. The traps go in as interface-trap defects under the
gate (acceptor-like above midgap, donor-like below,
[4.5](04-contacts-and-interfaces.md#45-charge-at-interfaces)), the monitor
transfer curve is solved again, and the shift of $`V_{th}`$ (maximum-$`g_m`$
extrapolation) and of $`g_{m,\max}`$ is reported against stress time. The
lifetime is the time at which $`|\Delta V_{th}|`$ reaches a criterion (50 mV by
default) on the fitted power law.

**Limits.** The lucky-electron model is a heuristic. It has no energy
distribution of its own and no electron-electron scattering beyond the
0.1 eV tail, so it says more about trends (field, length, bias) than
about absolute gate currents. The damage is localised near the drain,
so its effect on $`V_{th}`$ is small for a narrow damaged region:
calibrate $`K`$ and $`n`$ against a measured device before trusting a
lifetime.

## Where it is

| | |
|---|---|
| range table, diffusivities, implant profiles | `RANGE_SI`, `DIFF_SI`, `implant_range`, `implant_Dt`, `Implant` (`main.py`) |
| elasticity, piezoresistance, deformation potentials | `semistrain.py` |
| lucky-electron gate current, substrate current, ageing | `semihot.py`; agent command `hot` |

## Checked by

Sections 23 (doping profiles), 42 (implant dose, tilt, shadow, active
limit, mask edge) and 43 (SiGe stress, piezoresistance, the damage law and
the 65 nm numbers: halo +0.32 V on $`V_{th}`$, liner +4.7 %, eSiGe +18 %).
