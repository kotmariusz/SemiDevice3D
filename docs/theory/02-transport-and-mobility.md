# 2. Transport: the drift-diffusion equations and mobility

[Theory guide](README.md) · previous: [1. Bands and statistics](01-bands-and-statistics.md) · next: [3. Generation and recombination](03-generation-and-recombination.md)

[Chapter 1](01-bands-and-statistics.md) gave the densities at a point. This
chapter connects the points. It covers the three partial differential
equations the core solves, and the mobility models that set how easily
carriers move.

## 2.1 The three equations

**Poisson's equation.** The charge bends the potential:

```math
\nabla\cdot(\varepsilon\nabla\psi) = -q\left(p - n + N_D^+ - N_A^- + N_f\right) - \rho_\text{traps}
```

Here $`N_f`$ is the fixed charge (oxide charge, implanted or written charge;
`Dev.Nf`) and $`\rho_\text{traps}`$ the charge held in deep levels
([chapter 3](03-generation-and-recombination.md)). $`\varepsilon`$ changes
from material to material, so an oxide is just another region of the same
equation. Its "carriers" are always zero.

**Continuity.** Carriers are conserved, apart from generation $`G`$ and
recombination $`R`$:

```math
\frac{\partial n}{\partial t} = \frac{1}{q}\nabla\cdot\mathbf J_n + G - R,
\qquad
\frac{\partial p}{\partial t} = -\frac{1}{q}\nabla\cdot\mathbf J_p + G - R
```

**The current.** In drift-diffusion theory, a carrier population that is
locally in equilibrium with itself (one quasi-Fermi level) flows down the
gradient of that level:

```math
\mathbf J_n = -q\mu_n n\,\nabla\varphi_n,
\qquad
\mathbf J_p = -q\mu_p p\,\nabla\varphi_p
```

That one line contains both drift and diffusion. Take the gradient of
$`\ln n = \ell_c + (\psi - \varphi_n)/V_T`$ from chapter 1 with $`\ell_c`$
constant: $`\nabla\varphi_n = \nabla\psi - V_T\nabla n/n`$. Substituted:

```math
\mathbf J_n = q\mu_n n\,\mathbf E + qD_n\nabla n,
\qquad
D_n = \mu_n V_T \quad\text{(Einstein)}
```

with $`\mathbf E = -\nabla\psi`$. Where $`\ell_c`$ is not constant
(heterojunction, band-gap narrowing, confinement, degeneracy), the same
substitution adds $`q\mu_n nV_T\nabla\ell_c`$. That is a force on the
carriers from the changing band, the "quasi-field". With Fermi-Dirac
statistics the term carries the degeneracy factor, which is the
generalised Einstein relation $`D_n = \mu_n V_T\,\mathcal F_{1/2}/\mathcal F_{-1/2}`$
written differently.

Three unknowns per node ($`\psi`$, $`\varphi_n`$, $`\varphi_p`$, or
$`\psi`$, $`n`$, $`p`$ in the Newton solver) and three equations. The
mobility, $`G`$ and $`R`$ are functions of the unknowns, and that is
where all the device physics enters.

## 2.2 Low-field mobility

Ionised dopants scatter carriers, so the mobility falls with the total
doping $`N = N_D + N_A`$. Lattice vibrations (phonons) scatter more as the
temperature rises, so it also falls with $`T`$.

**Silicon: Masetti, Severi and Solmi (1983).** The program uses the
arsenic set for electrons and the boron set for holes, which are also
Sentaurus's defaults:

```math
\mu(N) = \mu_{\min1}\,e^{-P_c/N}
+ \frac{\mu_L - \mu_{\min2}}{1 + (N/C_r)^{\alpha}}
- \frac{\mu_1}{1 + (C_s/N)^{\beta}},
\qquad
\mu_L = \mu_\text{max}\left(\frac{T}{300}\right)^{-\xi}
```

| | $`\mu_\text{max}`$ | $`\xi`$ | $`\mu_{\min1}`$ | $`\mu_{\min2}`$ | $`\mu_1`$ | $`P_c`$ | $`C_r`$ | $`C_s`$ | $`\alpha`$ | $`\beta`$ |
|---|---|---|---|---|---|---|---|---|---|---|
| electrons | 1417 | 2.5 | 52.2 | 52.2 | 43.4 | 0 | 9.68e16 | 3.43e20 | 0.680 | 2.0 |
| holes | 470.5 | 2.2 | 44.9 | 0 | 29.0 | 9.23e16 | 2.23e17 | 6.10e20 | 0.719 | 2.0 |

(cm²/Vs and cm⁻³.) At 300 K this gives:

| $`N`$ (cm⁻³) | 1e14 | 1e15 | 1e16 | 1e17 | 1e18 | 1e19 | 1e20 |
|---|---|---|---|---|---|---|---|
| $`\mu_n`$ | 1404 | 1359 | 1177 | 727 | 284 | 108 | 61 |
| $`\mu_p`$ | 469 | 461 | 425 | 319 | 160 | 73 | 50 |

Validation section 18 compares the core with these formulas from 1e15 to
1e20 cm⁻³ at 300 and 400 K. They agree exactly.

**The other semiconductors: Caughey-Thomas with Arora's temperature
laws.**

```math
\mu(N, T) = \mu_\text{min}t^{a} + \frac{\mu_\text{max}t^{b} - \mu_\text{min}t^{a}}{1 + \left(\dfrac{N}{N_\text{ref}\,t^{c}}\right)^{\alpha\,t^{d}}},
\qquad t = \frac{T}{300\ \text{K}}
```

| material | $`\mu_\text{max}`$ n / p | $`\mu_\text{min}`$ n / p | $`N_\text{ref}`$ n / p (cm⁻³) | $`\alpha`$ n / p | $`b`$ (lattice) n / p | source |
|---|---|---|---|---|---|---|
| Ge | 3900 / 1900 | 400 / 200 | 1.3e17 / 1e17 | 0.56 / 0.43 | -1.66 / -2.33 | typical values (Ioffe NSM) |
| GaAs | 9400 / 400 | 500 / 20 | 6e16 / 2.75e17 | 0.394 / 0.394 | -2.1 | Sotoodeh 2000 |
| InP | 5200 / 150 | 400 / 10 | 3e17 / 4.9e17 | 0.47 / 0.40 | -2.0 | Sotoodeh 2000 |
| 4H-SiC | 950 / 124 | 40 / 15.9 | 1.94e17 / 1.76e19 | 0.61 / 0.34 | -2.40 / -2.15 | Roschke-Schwierz 2001; Schaffer 1994 |
| GaN | 1200 / 30 | 55 / 3 | 1e17 / 3e17 | 1.0 / 2.0 | -3.84 | Farahmand 2001 exponents |
| Al₀.₃GaAs | 3500 / 250 | 200 / 15 | 6e16 / 1e17 | 0.394 | -2.1 | as GaAs |
| Al₀.₂₅GaN | 300 / 10 | 30 / 2 | 1e17 / 3e17 | 1.0 / 2.0 | -3.84 | as GaN |

The core's default exponents are Arora's silicon values ($`a = -0.57`$,
$`b = -2.33`$ / $`-2.23`$, $`c = 2.4`$, $`d = -0.146`$), but every material
in the table sets its own. Besides $`b`$ in the table:
- Ge: $`a = c = d = 0`$.
- GaAs and AlGaAs: $`a = 0`$, $`c = 3.0`$, $`d = 0`$.
- InP: $`a = 0`$, $`c = 3.25`$, $`d = 0`$.
- 4H-SiC: $`a = -0.5`$, $`c = d = 0`$.
- GaN and AlGaN: $`a = -1.02`$, $`c = d = 0`$.

Worked example: 4H-SiC electrons at 1e16 cm⁻³ give
$`40 + 910/(1 + (10^{16}/1.94\times10^{17})^{0.61}) = 822`$ cm²/Vs, and
holes 116 cm²/Vs. Section 18 checks the SiC holes against Schaffer's
numbers.

## 2.3 Velocity saturation

At high fields carriers lose energy to optical phonons as fast as they
gain it, and the drift velocity levels off at $`v_\text{sat}`$. The program
uses the Caughey-Thomas form:

```math
\mu(F) = \frac{\mu_0}{\left[1 + \left(\mu_0F/v_\text{sat}\right)^{\beta}\right]^{1/\beta}},
\qquad
v = \mu(F)\,F \rightarrow v_\text{sat}\ \text{for}\ F\rightarrow\infty
```

Silicon uses Canali et al. (1975) with their temperature laws:
- Electrons: $`v_\text{sat}`$ = 1.07e7 $`t^{-0.87}`$ cm/s, $`\beta`$ = 1.109 $`t^{0.66}`$.
- Holes: $`v_\text{sat}`$ = 8.37e6 $`t^{-0.52}`$ cm/s, $`\beta`$ = 1.213 $`t^{0.17}`$.

The other materials:

| material | $`v_\text{sat}`$ n / p (cm/s) | $`\beta`$ |
|---|---|---|
| Ge | 6e6 / 5.4e6 | 1 |
| GaAs | 7.7e6 | 1 |
| InP | 1e7 / 5e6 | 1 |
| 4H-SiC | 2.2e7 / 1.6e7 | 1.2 / 1 |
| GaN | 2.5e7 / 2e7 | 1 |
| AlGaAs | 6e6 / 5e6 | 1 |
| AlGaN | 1.5e7 / 1e7 | 1 |

The model has no velocity overshoot. GaAs's negative differential mobility
is not in it either: the velocity rises monotonically to 7.7e6 cm/s.

**Worked example.** Electrons in 1e15 cm⁻³ silicon ($`\mu_0`$ = 1359 cm²/Vs):

| $`F`$ (V/cm) | 1e3 | 1e4 | 3e4 | 1e5 |
|---|---|---|---|---|
| $`\mu_0F`$ (cm/s) | 1.36e6 | 1.36e7 | 4.1e7 | 1.36e8 |
| $`v`$ (cm/s) | 1.25e6 | 6.4e6 | 8.9e6 | 1.02e7 |

**Which field.** In a device, the field is not the right quantity
everywhere. A junction in equilibrium has a built-in field of 100 kV/cm
or more, but no carrier is heated by it: drift and diffusion cancel. The
program therefore uses a *driving field* on each mesh edge
(`heat_field`):

```math
F_\text{drive} = \begin{cases}
\dfrac{2\,|\Delta\varphi_c|\,|\Delta\psi|}{(|\Delta\varphi_c| + |\Delta\psi|)\,h} & \Delta\varphi_c\ \text{and}\ \Delta\psi\ \text{of equal sign}\\[2ex]
0 & \text{otherwise}
\end{cases}
```

$`\Delta\varphi_c`$ is the drop of the carrier's quasi-Fermi potential
along the edge and $`h`$ the edge length. This is the harmonic mean of the
two drops:
- In a drift-dominated channel ($`\Delta\varphi_c = \Delta\psi`$) it equals
  the field.
- In equilibrium ($`\Delta\varphi_c = 0`$) it is zero.
- For pure diffusion ($`\Delta\psi = 0`$) it is zero.
- Against a retarding field it is zero.

It is smooth where the two drops are close, so it does not switch branch
between iterations, as a plain min() would. Near a converged state, its
derivatives go into the Newton Jacobian. Without them, a saturated channel
converges only linearly ([chapter 6](06-solvers.md)).

The mobility of an edge is built in this order (`upd_mob_ref`):
1. The mean of the two nodes' low-field mobilities.
2. The c-axis factor for SiC (2.6).
3. The surface terms (2.4, 2.5).
4. The strain factor ([chapter 9](09-process-strain-hot-carriers.md)).
5. Velocity saturation in the driving field.

Near a thermionic-emission metal contact, saturation is tapered off
(`te_vsat_w`): carriers emitted over a barrier cross it hot, and saturating
them would double count. Switch: `M_VSAT`.

## 2.4 Surface mobility (Lombardi)

In a MOSFET channel, carriers are pressed against the oxide by the normal
field. They scatter off surface phonons and the interface roughness. The
model of Lombardi et al. (1988), in Sentaurus's notation, adds the two
terms by Matthiessen's rule, weighted by the distance $`d`$ to the nearest
interface:

```math
\frac{1}{\mu} = \frac{1}{\mu_b} + D\left(\frac{1}{\mu_{ac}} + \frac{1}{\mu_{sr}}\right),
\qquad
\mu_{ac} = \frac{B}{F_\perp} + \frac{C\,N^{\lambda}}{F_\perp^{1/3}\,(T/300)},
\qquad
\mu_{sr} = \frac{\delta}{F_\perp^{2}},
\qquad
D = e^{-d/10\ \text{nm}}
```

| silicon | $`B`$ (cm/s) | $`C`$ | $`\lambda`$ | $`\delta`$ (cm²/Vs · V²/cm²) |
|---|---|---|---|---|
| electrons | 4.75e7 | 580 | 0.125 | 5.82e14 |
| holes | 9.925e6 | 2947 | 0.0317 | 2.0546e14 |

$`C`$ is Lombardi's 1988 value divided by 300 K, because the temperature is
written as $`T/300`$ (1.74e5/300 = 580). $`F_\perp`$ is the field
perpendicular to the edge, taken from the potential gradient *inside the
semiconductor* (one-sided at the interface: the oxide field is not the
channel field; `grad_semi`).

**Worked example.** An electron edge at the interface ($`D = 1`$),
$`N = 10^{17}`$ cm⁻³, $`F_\perp = 0.5`$ MV/cm:
- $`\mu_{ac} = 95 + 580\cdot133.4/79.4 = 1069`$ cm²/Vs
- $`\mu_{sr} = 5.82\times10^{14}/2.5\times10^{11} = 2328`$ cm²/Vs
- With $`\mu_b = 727`$: $`\mu = (1/727 + 1/1069 + 1/2328)^{-1} = 365`$ cm²/Vs

The empirical universal curve (Takagi et al. 1994, fitted by Chen et al.
1996), $`540/(1 + (E_\text{eff}/0.9\ \text{MV/cm})^{1.85})`$, gives 404
cm²/Vs at $`E_\text{eff}`$ = 0.5 MV/cm. Section 12 compares a simulated
NMOS's field-effect mobility with that curve and finds it within 18 %.
Switch: `M_LB`.

## 2.5 The 4H-SiC inversion channel

SiC MOSFET channels are far worse than silicon's. The interface carries
traps and charge, and measured field-effect mobilities of NO-annealed
devices peak at 30-40 cm²/Vs. For 4H-SiC electrons the program uses the
Lombardi form with the parameters of Uhnevionak's thesis (FAU Erlangen,
2015, its 34 nm-oxide set):
- Surface phonons: $`B`$ = 1e6 cm/s, $`C`$ = 1.077e4 (3.23e6/300),
  $`\lambda`$ = 0.0284.
- Roughness: $`\mu_{sr} = (F^2/\delta + F^3/\eta)^{-1}`$ with $`\delta`$ =
  1.7e13 and $`\eta`$ = 1.7e29.
- Coulomb scattering on the interface charge $`N_C`$ (per cm², fixed plus
  trapped charge at the nearest interface node), as a third term in the
  same sum:

```math
\mu_C = \mu_1\frac{T}{300}\,\frac{1 + \left[n/\left(n_\text{tr}(N_A)\,(N_C/N_0)^{e_1}\right)\right]^{\nu}}{(N_C/N_0)^{e_2}\,\left[1 - e^{-(F_\perp/E_0)^{\gamma}}\right]}
```

with $`\mu_1`$ = 40 cm²/Vs, $`\nu`$ = 1.5, $`N_0`$ = 1e11 cm⁻², $`e_1`$ = 1,
$`e_2`$ = 0.5, $`E_0`$ = 2e5 V/cm, $`\gamma`$ = 2. The value $`n_\text{tr}`$
is interpolated log-log in the thesis's Table 5 (2.8e16 to 1.55e18
cm⁻³ for $`N_A`$ = 1e15 to 5e17). Screening by the channel's own electrons
($`n`$) weakens the Coulomb term as the gate voltage rises. That makes the
mobility peak and then fall.

Section 21 checks the formula against the thesis's Eq. 26 (1e-15). Its
long-channel NMOS reaches a peak field-effect mobility of 34.5 cm²/Vs
(measured 30-40) and 12 cm²/Vs at 1 MV/cm (measured 10-20). These
parameters were *checked against*, not fitted to, measured devices.

## 2.6 Anisotropy (4H-SiC)

Hexagonal SiC conducts differently along its c-axis. From the review of
Burin et al. (2024), $`\mu_\perp/\mu_\parallel`$ = 0.83 ± 0.07 for electrons
(faster along c) and 1.15 ± 0.04 for holes. The parameters in 2.2 are the
across-c values. An edge along the c-axis (the wafer normal in the vertical
templates) has its mobility multiplied by $`\mu_\parallel/\mu_\perp`$. On
the prism mesh the tensor is projected on each edge. Section 20 checks bars
along and across c: the resistance ratios come out 0.83 and 1.15 to 1e-6.

## 2.7 Strain

Stress changes the band structure, and with it the mobility
(piezoresistance). The elastic solver and the factors are in
[chapter 9](09-process-strain-hot-carriers.md). Here it is only a
multiplier per node and direction (`Dev.smu`), averaged onto each edge
before velocity saturation.

## Where it is

| | |
|---|---|
| low-field mobility | `mob_low` |
| velocity saturation, driving field | `mob_hf`, `heat_field`, `heat_field_d` |
| surface mobility, Coulomb | `lombardi`, `coul_inv`, `ntrans_sic`, `grad_semi` |
| edge mobility assembly | `upd_mob_ref` |
| parameters | `mat_init` |
| switches | `M_VSAT`, `M_LB` (`main.py`); the c-axis: Solver page, `CAXES` |

## Checked by

Sections 7 (long-channel NMOS against $`\mu Q_\text{inv}V_{DS}/L`$,
+1.25 %), 12 (Lombardi against the universal curve), 18 (Masetti and
SiC holes, exact), 20 (anisotropy), 21 (SiC channel) and 27 (the
velocity-saturation derivatives in the Jacobian against the residual's
change).
