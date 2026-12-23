# 3. Generation and recombination

[Theory guide](README.md) · previous: [2. Transport and mobility](02-transport-and-mobility.md) · next: [4. Contacts and interfaces](04-contacts-and-interfaces.md)

The $`G - R`$ term of the continuity equations decides what makes a diode
leak, what limits a bipolar transistor's gain, what breaks a junction down
and what lets a tunnel diode conduct. This chapter covers each process
the core models: its formula, its parameters, and a number to check it by.
Light, the other generation source, is in [chapter 8](08-light-and-heat.md).

| process | rate | switch |
|---|---|---|
| Shockley-Read-Hall (mid-gap) | $`R_\text{SRH}`$, lifetimes falling with doping | always on; `M_TAU` for $`\tau(N)`$ |
| Auger | $`(C_nn + C_pp)(np - n_i^2)`$ | always on |
| radiative | $`B(np - n_i^2)`$ | always on |
| deep levels (defects) | SRH per level, with trapped charge | when defects are added; `M_TRD` for dynamics |
| impact ionisation | $`(\alpha_n\lvert J_n\rvert + \alpha_p\lvert J_p\rvert)/q`$ | `M_II` |
| band-to-band tunnelling, local | $`AF^Pe^{-B/F}D`$ | `M_BTB` |
| band-to-band tunnelling, non-local | the same along real paths, as a net recombination | `M_BTBNL` |

## 3.1 Shockley-Read-Hall recombination

A level deep in the gap captures an electron, then a hole, and a pair is
gone. In reverse it emits both, and a pair is born. For a single level at
mid-gap:

```math
R_\text{SRH} = \frac{np - n_{i,\text{eff}}^2}{\tau_p(n + n_{i,\text{eff}}) + \tau_n(p + n_{i,\text{eff}})}
```

$`n_{i,\text{eff}}`$ is the node's own intrinsic density, with band-gap
narrowing ([1.4](01-bands-and-statistics.md#14-band-gap-narrowing)). The
sign does the work: in forward bias $`np > n_i^2`$ and pairs recombine; in
a depleted region $`np \ll n_i^2`$, so $`R \approx -n_i/(\tau_n + \tau_p)`$, a
generation. That generation is a reverse-biased diode's leakage:
$`J_\text{gen} = qn_iW/(\tau_n + \tau_p)`$.

**Lifetimes against doping.** With `M_TAU` (on by default) both lifetimes
are divided by $`1 + N/N_\text{ref}`$, where $`N = N_D + N_A`$. This is the
Scharfetter relation, in the form of Fossum and Lee (1982), with
$`N_\text{ref}`$ = 1e16 cm⁻³ for silicon. The base lifetimes in `mat_init`:

| | Si | Ge | GaAs | InP | 4H-SiC | GaN | AlGaAs | AlGaN |
|---|---|---|---|---|---|---|---|---|
| $`\tau_{n0}`$ | 10 µs | 1 ms | 1 ns | 10 ns | 1 µs | 10 ns | 1 ns | 1 ns |
| $`\tau_{p0}`$ | 10 µs | 1 ms | 1 ns | 10 ns | 100 ns | 10 ns | 1 ns | 1 ns |

These are typical values, and lifetime depends on how a wafer was made more
than on anything else. The device editor sets a region's own lifetime, and
the defect library adds real deep levels (3.4).

**Worked example.** Silicon at 1e17 cm⁻³ has
$`\tau = 10\ \mu\text{s}/(1 + 10) = 0.91\ \mu\text{s}`$. The diffusion length
of minority electrons there is $`L_n = \sqrt{D_n\tau} = \sqrt{0.02585\cdot727\cdot0.91\times10^{-6}}\ \text{cm} = 41\ \mu\text{m}`$.
Section 3 checks a long-base p⁺/n diode against Shockley's diode equation
built on such numbers, within 0.5 %.

## 3.2 Auger recombination

Three carriers meet. One pair recombines and hands its energy to the third
carrier. The rate grows with the cube of the density, so Auger recombination
takes over in heavily doped emitters and in the flooded base of a power
diode in conduction:

```math
R_\text{Auger} = (C_nn + C_pp)\,(np - n_i^2)
```

| | Si | Ge | GaAs, InP, GaN, alloys | 4H-SiC |
|---|---|---|---|---|
| $`C_n`$ (cm⁶/s) | 2.8e-31 | 1e-30 | 1e-31 | 5e-31 |
| $`C_p`$ (cm⁶/s) | 9.9e-32 | 1e-30 | 1e-31 | 2e-31 |

Silicon's values are Dziewior and Schmid's (1977), and 4H-SiC's Galeckas et
al.'s (1997). Worked example: minority holes in 1e19 cm⁻³ n⁺ silicon live
$`1/(C_nN^2) = 1/(2.8\times10^{-31}\cdot10^{38}) = 36`$ ns. That is shorter
than SRH's 1 µs there, so Auger sets the emitter's lifetime.

## 3.3 Radiative recombination

An electron falls straight into a hole and emits a photon:
$`R_\text{rad} = B(np - n_i^2)`$. It matters in direct-gap materials, where
it makes LEDs work. In silicon it is tiny.

| | Si | Ge | GaAs | InP | 4H-SiC | GaN | AlGaAs | AlGaN |
|---|---|---|---|---|---|---|---|---|
| $`B`$ (cm³/s) | 4.73e-15 | 6.4e-14 | 1.5e-10 | 8.5e-11 | 1.5e-12 | 1.1e-10 | 5e-11 | 1e-10 |

Silicon's is Trupke et al.'s (2003). In 1e17 cm⁻³ silicon the radiative
lifetime is $`1/(BN)`$ = 2.1 ms, against SRH's 0.91 µs. In GaAs at the
same doping it is 67 ns. The program does not follow the light that
comes out; the LED template shows where it is made (the radiative rate in
the 3-D slicer).

## 3.4 Deep levels: defects and traps

Real defects are not all at mid-gap, and they hold charge. Every defect
species in the library is a level with:
- a type: acceptor (negative when it holds an electron), donor (positive
  when empty) or neutral;
- an energy, measured from $`E_c`$, from $`E_v`$ or from the intrinsic
  level;
- capture cross sections $`\sigma_n`$, $`\sigma_p`$.

A node can carry any number of species. The capture coefficients are
$`c = \sigma v_\text{th}`$, with $`v_\text{th} = \sqrt{3kT/m^*}`$ from the
node material's masses. Detailed balance gives the emission rates
$`e_n = c_nn_1`$ and $`e_p = c_pp_1`$, where $`n_1`$ and $`p_1`$ are the
densities with the Fermi level at the trap level.

In the steady state each level's occupancy and recombination are

```math
f = \frac{c_nn + c_pp_1}{c_n(n + n_1) + c_p(p + p_1)},
\qquad
R = N_t\,\frac{c_nc_p\,(np - n_i^2)}{c_n(n + n_1) + c_p(p + p_1)}
```

The charge $`-N_tf`$ (acceptor) or $`+N_t(1 - f)`$ (donor) goes into
Poisson's equation. Its derivatives go into the Newton step, so a heavily
trapped region still converges.

**Trap dynamics** (`M_TRD`, transients only). A level that fills and empties
slower than the device switches is the cause of DLTS signals and of the
current collapse of GaN HEMTs. With the switch on, every level follows its
own rate equation:

```math
\frac{df}{dt} = c_nn(1 - f) - e_nf - c_ppf + e_p(1 - f)
```

The occupancy is discretised with the transient's BDF formula. At the new
time level it is then a local function of that node's $`n`$ and $`p`$:
$`f = (\Delta t(c_nn + e_p) - a_1f_0 - a_2f_1)/(a_0 + \Delta t\,S)`$, with
$`S = c_nn + e_n + c_pp + e_p`$. So no new unknowns are needed: the node's
rows get the capture rates and the charge of that $`f`$ directly
(`trap_dyn`).

**Worked example (section 36).** An electron trap at $`E_c - 0.40`$ eV with
$`\sigma_n`$ = 1e-15 cm² sits in the middle of a depletion region. After a
filling pulse it empties at
$`e_n = \sigma_nv_\text{th}N_ce^{-0.40\,\text{eV}/kT}`$, the textbook
emission rate (Lang 1974). The simulated decay matches it within 0.2 % at
280, 300 and 320 K. Its Arrhenius plot returns $`E_a`$ = 0.400 eV and
$`\sigma_n`$ within 0.2 %.

## 3.5 Impact ionisation (avalanche)

A carrier accelerated by a strong field can knock an electron out of the
valence band. The new pair is accelerated in turn, and above a critical
field the multiplication runs away: avalanche breakdown. The generation is

```math
G_\text{ii} = \frac{\alpha_n\lvert\mathbf J_n\rvert + \alpha_p\lvert\mathbf J_p\rvert}{q},
\qquad
\alpha(F) = \gamma\,a\,\exp\!\left[-\left(\frac{\gamma\,b}{F}\right)^{m}\right],
\qquad
\gamma = \frac{\tanh(\hbar\omega/2kT_0)}{\tanh(\hbar\omega/2kT)}
```

$`\alpha`$ is the number of pairs per unit length a carrier makes (Chynoweth
1958). $`F`$ is the field *along each carrier's current*,
$`\lvert\mathbf E\cdot\mathbf J\rvert/\lvert\mathbf J\rvert`$. A carrier
moving across the field gains no energy, so a transverse field must not
ionise. $`\gamma`$ carries the temperature (Crowell and Sze 1966): phonons
scatter more at high $`T`$, carriers reach the threshold less often, and
breakdown voltage rises.

| material | electrons $`a`$ (1/cm), $`b`$ (V/cm) | holes $`a`$, $`b`$ | $`m`$ | $`\hbar\omega`$ | source |
|---|---|---|---|---|---|
| Si | 7.03e5, 1.231e6 | 1.582e6, 2.036e6 (F < 400 kV/cm); 6.71e5, 1.693e6 above | 1 | 63 meV | van Overstraeten and de Man 1970 |
| GaAs | 2.99e5, 6.848e5 | 2.215e5, 6.57e5 | 1.6 / 1.75 | - | Bulman 1983 (Quay's fit) |
| 4H-SiC (c-axis) | 1.76e8, 3.30e7 | 3.41e8, 2.50e7 | 1 | - | Hatakeyama 2004 |
| GaN | 2.11e9, 3.689e7 | 4.39e6, 1.8e7 | 1 | - | Ji, Ercan, Chowdhury 2019 |

Only silicon has a phonon energy, so only silicon's breakdown moves with
temperature. Ge, InP and the alloys have no ionisation data.

Silicon's coefficients at three fields:

| $`F`$ (kV/cm) | 200 | 300 | 500 |
|---|---|---|---|
| $`\alpha_n`$ (1/cm) | 1.5e3 | 1.2e4 | 6.0e4 |
| $`\alpha_p`$ (1/cm) | 60 | 1.8e3 | 2.3e4 |

**Breakdown and the ionisation integral.** In a depletion region of width
$`W`$ the multiplication diverges when

```math
\int_0^W \alpha_p\,\exp\!\left[-\int_0^x(\alpha_p - \alpha_n)\,dx'\right]dx = 1
```

**Worked example.** A one-sided abrupt p⁺/n junction with $`N_D`$ = 1e16
cm⁻³ has a triangular field, $`F(x) = F_\text{max}(1 - x/W)`$ with
$`W = \varepsilon F_\text{max}/qN_D`$. Solving the integral for
$`F_\text{max}`$ gives 417 kV/cm and $`BV = F_\text{max}W/2 \approx`$ 55 V.
Baliga's closed fit, $`BV = 5.34\times10^{13}N_D^{-3/4}`$, gives 53.4 V. The
simulator's own sweep of that diode gives 52.7 V (section 25). Section 17
checks BV within 0.2 % of the ionisation integral at 1e16 and 1e17 cm⁻³ and
at 400 K, where BV rises 1.21×.

The program finds BV in a sweep where the current is 100 times its
pre-breakdown leakage. By Miller's law, $`M = 1/(1 - (V/BV)^n)`$, the
multiplication rises from 10 to infinity within a few per cent of BV, so
the criterion barely depends on the factor chosen.

**Numerically**, the generation depends on the currents, which depend on
the generation: a positive feedback that is singular at breakdown. Away
from the knee, $`G_\text{ii}`$ is re-evaluated every iteration (lagged).
Near it, the sweeps put its exact derivatives into the Newton Jacobian and
trace the knee with a current drive
([chapter 6](06-solvers.md#65-sweeps-and-the-avalanche-knee)).

**Non-local impact ionisation (0.3.3).** The coefficients above were
measured in fields that stay uniform over many ionisation lengths, where
a carrier's energy follows the field. Drift-diffusion knows the field,
not the energy. A carrier entering a high field needs a distance to heat
up and keeps its energy for a while after it leaves, so in a
multiplication region thinner than about 100 nm the local model ionises
too early and breaks down too low (the "dead space", Okuto and Crowell
1972; Hayat et al. 1992). The energy balance along the carrier's path $`s`$
is

```math
\frac{dw}{ds} = qF_s - \frac{w - w_0}{\lambda},\qquad \lambda = v_\text{sat}\,\tau_w,
```

with $`F_s = \mathbf E\cdot\mathbf J/\lvert\mathbf J\rvert`$ the field along
the motion (signed: a carrier climbing a barrier cools) and $`\tau_w`$ the
energy-relaxation time. Written with the field that would give the same
energy in a uniform field, $`F_\text{eff} = (w - w_0)/(q\lambda)`$, it is

```math
\lambda\,(\hat{\mathbf u}\cdot\nabla)F_\text{eff} + F_\text{eff} = F_s ,
```

$`\hat{\mathbf u}`$ the direction of motion (electrons against
$`\mathbf J_n`$, holes along $`\mathbf J_p`$), and $`\alpha`$ is taken at
$`F_\text{eff}`$ instead of $`F`$. In a uniform field $`F_\text{eff} = F`$,
so long devices and the measured coefficients are unchanged. From a place
where the carriers enter cold, a step to a field $`F_0`$ gives

```math
F_\text{eff}(x) = F_0\left(1 - e^{-x/\lambda}\right):
```

a carrier needs about $`2\lambda`$ to reach 86 % of the field. The program
takes $`\lambda`$ = 1.07e7 cm/s × 0.3 ps = 32 nm for electrons and 8.37e6
cm/s × 0.25 ps = 21 nm for holes (Canali's saturated velocities, typical
energy-relaxation times; the lengths are this program's choice of the
scale, not a fit). The equation is solved on the mesh with upwind
differences along each axis, by Gauss-Seidel sweeps in the eight index
orders, after each update of the generation; carriers that enter the
semiconductor from a surface, an insulator or the domain's edge start
cold. It runs on rectangular meshes only (a triangular mesh keeps the
local model).

*Worked example: a 100 nm PIN.* Take a uniform field $`F_0 = V/W`$ over
$`W`$ = 100 nm, electrons entering cold at the p⁺ side and holes at the n⁺
side, and find where the ionisation integral, written for those
directions, reaches one:

```math
\int_0^W \alpha_p\,\exp\!\left[\int_x^W(\alpha_n - \alpha_p)\,dx'\right]dx = 1.
```

With $`\alpha`$ at $`F_0`$ it gives 7.52 V; with $`\alpha_n`$ at
$`F_0(1 - e^{-x/\lambda_n})`$ and $`\alpha_p`$ at
$`F_0(1 - e^{-(W-x)/\lambda_p})`$, 8.60 V: 14 % higher. The simulator
(section 48) gives 6.79 V local and 7.32 V non-local, 8 % higher. Its
field reaches a few nm into the p⁺ and n⁺ layers, which makes the
multiplying region a little longer than 100 nm (hence the lower local
value) and lets the electrons enter the i-layer warm: the relaxed field
the program prints rises from 0.11 $`F_0`$ at the p⁺ edge to 0.81 $`F_0`$ at
50 nm, as $`1 - 0.89\,e^{-x/\lambda_n}`$ says. On a wide p⁺n junction (1e16,
$`W`$ about 2.6 µm, far longer than $`\lambda`$) the two models agree within
1 %: 51.38 V non-local against 51.83 V local.

Near the knee the program holds the neighbours' share of
$`F_\text{eff}`$ from the last update and puts only the node's own
dependence into the Jacobian. On a thin layer that is not enough for the
current drive to trace the knee, and the BV comes from the runaway of the
voltage sweep instead (11.4, rule 3): the 100 nm PIN's multiplication is
35 at 7.0 V and 168 at 7.25 V.

## 3.6 Band-to-band tunnelling, local model

In a field of about 1 MV/cm the bands tilt so steeply that an electron can
tunnel straight from the valence band into the conduction band a few
nanometres away. That is Zener breakdown, gate-induced drain leakage, and
the leakage of very heavily doped junctions. The local model of Hurkx,
Klaassen and Knuvers (1992) gives the pair generation per volume from the
local field:

```math
G_\text{BTB} = A\left(\frac{F}{1\ \text{V/cm}}\right)^{P}\exp\!\left(-\frac{B}{F}\right)D
```

For silicon $`A`$ = 4e14 cm⁻³s⁻¹, $`B`$ = 1.9e7 V/cm and $`P`$ = 2.5.
$`B`$ follows the gap as $`E_g^{3/2}`$, Kane's exponent: it is scaled by
$`(E_g(T)/1.1245\ \text{eV})^{3/2}`$, which gives the Zener diode its negative
temperature coefficient. The program uses the same law to estimate the
other semiconductors. $`P`$ = 2 for direct gaps and 2.5 for indirect ones.

The occupation factor $`D`$ says whether a valence electron at one end of
the path finds an empty conduction state at the other. The tunnelling path
through a node is $`l = E_g/qF`$ long, along the field. Simulatoriusz evaluates the
occupations at its two ends, $`x_{1,2} = x \mp (l/2)\,\mathbf u`$, at the
energy of the node's mid-gap:

```math
D = f_v(x_1) - f_c(x_2),
\qquad
f_v = \frac{1}{1 + (p/n_i)\,e^{\Delta_p}},
\qquad
f_c = \frac{1}{1 + (n_i/n)\,e^{\Delta_n}}
```

$`\Delta_p`$ and $`\Delta_n`$ are the changes of the quasi-Fermi potentials
(in $`kT`$) between the node and the path's ends, interpolated tri-linearly
on the rectangular mesh. With flat quasi-Fermi levels this reduces to
Hurkx's own $`(n_i^2 - np)/((n + n_i)(p + n_i))`$. Taking the ends matters
in a junction carrying a large reverse current. There the drifting
carriers raise $`np`$ above $`n_i^2`$ at the node, and Hurkx's factor would
turn generation into recombination. At the path's ends the bands are still
full and empty. $`D`$ is clamped to $`[0, 1]`$: the local model generates
only, and the forward (Esaki) current needs the non-local model.

| $`F`$ (MV/cm) | 0.5 | 1 | 2 |
|---|---|---|---|
| $`AF^Pe^{-B/F}`$ (cm⁻³s⁻¹), Si | 2.2e12 | 2.2e21 | 1.7e26 |

**Worked example.** A 10 nm region at 1 MV/cm generates
$`qGW = 1.6\times10^{-19}\cdot2.2\times10^{21}\cdot10^{-6}`$ = 3.6e-4 A/cm².
Doubling the field multiplies it by 76,000. Section 33 builds a p⁺/i/n⁺
diode with 30 nm of intrinsic silicon and checks the current against
$`q\int G(F)\,\text{window}\,dx`$ computed from the solved field: within
0.01 % from 2 to 8 V. It also checks that a tunnelling diode's breakdown
voltage falls with temperature (−0.66 mV/K for a 2.4 V diode on 3·10¹⁸ cm⁻³:
the gap shrinks) while an avalanche diode's rises (about +10 to +13 mV/K for
an 8.4 V diode on 3·10¹⁷ cm⁻³: phonons take more of the carriers' energy).
The solver stops converging where the avalanche current runs away, so that
voltage is extrapolated from 1/I, and the coefficient moves by a few mV/K
between machines (10.3 on one, 12.7 on another). That sign
change is why Zener diodes near 5-6 V, where both mechanisms share the
current, have the smallest temperature coefficient.

## 3.7 Band-to-band tunnelling along paths (non-local, 0.3.2)

The local model assumes the field is the same along the whole tunnelling
path. In an Esaki diode or a tunnel FET the field changes over a few
nanometres, and that assumption fails badly. With `M_BTBNL` the core
follows real paths through the solved bands (`btnl_paths`):
- For each node, the cell's span of energies around its mid-gap is split
  into sub-energies $`E`$.
- From the node it walks up the potential, in steps of 0.2 nm, to where the
  conduction band has come down to $`E`$, and down the potential to where the
  valence band has come up to $`E`$. A path longer than 40 nm, or one that
  leaves the semiconductor, does not exist.
- Each path's rate uses Kane's two-band WKB exponent through the actual
  band profile (with band-gap narrowing, confinement and heterojunction
  offsets on the way):

```math
G = A\left(\frac{F_a}{1\ \text{V/cm}}\right)^{P}\exp\!\left(-\frac{8B}{\pi E_g^{3/2}}\int_{x_1}^{x_2}\sqrt{\frac{\epsilon\,(E_g(x) - \epsilon)}{E_g(x)}}\,dx\right),
\qquad
F_a = \frac{E_g}{l}
```

with $`\epsilon = E - E_v(x)`$. In a uniform field the integral is
$`\pi E_g^{3/2}/8F`$ and the rate is the local $`AF^Pe^{-B/F}`$ again, with
the same parameters. The two models agree where they should.

The occupation is no longer clamped. The term is a net *recombination*
$`R = -G_0D`$, implicit in the node's densities, with the occupations
averaged over the energies the cell spans:
- Forward bias of a degenerate junction: the conduction band at one end is
  filled up to energies where the valence band at the other end is empty.
  $`D < 0`$, and electrons tunnel into the empty states. That is the Esaki
  tunnel current.
- Reverse bias: the term is Zener generation.

The forward window is only $`qV`$ wide, a fraction of a nanometre at MV/cm.
The averaging over the cell lets it count in full on any mesh. When the
bands stop overlapping, the paths stop existing, and the current falls to
the valley. Where both models are on, the non-local one replaces the local.

**Checked by section 45.** The Ge Esaki diode template peaks at 160 A/cm²
at 0.08 V, with a peak-to-valley ratio of 8600. The local model gives less
than 1e-4 of that at the peak (it has no forward current) and 2.3× the
current in reverse. The Si tunnel FET reaches a swing of 37.5 mV/dec, below
the 60 mV/dec that a thermionic MOSFET cannot beat at 300 K.

## Where it is

| | |
|---|---|
| SRH, Auger, radiative | `recomb`, `tauf` |
| deep levels | `traps_build`, `trap_eval`, `trap_dyn`, `trap_f_new`, `trap_coef` |
| impact ionisation | `ii_alpha`, `ii_alpha_d`, `ii_update` |
| non-local impact ionisation (0.3.3) | `ii_relax`, `ii_feff`, `api3_set_ii_nonlocal`; `II_LAM`, `ii_nonlocal` (`main.py`, the Solver page) |
| local tunnelling | `btbt_F`, `btbt_D` (in the generation update with `ii_update`) |
| non-local tunnelling | `btnl_paths`, `btnl_rec`, `btnl_avg` |
| parameters | `mat_init` |

## Checked by

Sections 3 (Shockley diode), 15 (defects: compensation, trap-limited
lifetime, D_it swing), 17 and 25 (avalanche breakdown), 33 (local
tunnelling), 36 (trap dynamics), 41 and 44 (the knee in sweeps), 45
(non-local tunnelling) and 48 (non-local impact ionisation on a wide
junction and a 100 nm PIN).
