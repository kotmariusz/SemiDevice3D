# 1. Bands, potentials and carrier statistics

[Theory guide](README.md) · next: [2. Transport and mobility](02-transport-and-mobility.md)

This chapter covers how the simulator decides how many electrons and holes
sit at a point once it knows the potentials there. It also covers the
material data behind that: band gaps, densities of states, electron
affinities, band-gap narrowing, Fermi-Dirac statistics, incomplete
ionisation and quantum confinement. Everything here is local. A node's
densities follow from its own potentials and its own material and doping.
The equations that connect nodes come in the next chapters.

## 1.1 Three potentials per point

The simulator does not track the densities $`n`$ and $`p`$ as such. At every
mesh node it keeps three potentials:

| symbol | name | what it means |
|---|---|---|
| $`\psi`$ | electrostatic potential | moves both bands rigidly: $`E_c = -q\psi - \chi`$ |
| $`\varphi_n`$ | electron quasi-Fermi potential | $`E_{Fn} = -q\varphi_n`$, the level electrons fill up to |
| $`\varphi_p`$ | hole quasi-Fermi potential | $`E_{Fp} = -q\varphi_p`$, the level holes fill down to |

In equilibrium the two quasi-Fermi potentials coincide and are flat. Under
bias they split: $`\varphi_n - \varphi_p`$ measures how far the electrons and
holes are from equilibrium with each other. An applied terminal voltage *is*
a quasi-Fermi potential: an ohmic contact at $`V`$ pins
$`\varphi_n = \varphi_p = V`$ at its nodes ([chapter 4](04-contacts-and-interfaces.md)).

**The gauge.** A potential is only defined up to a constant. Simulatoriusz puts
$`\psi = 0`$ at the intrinsic level of the device's *reference material*,
which is the first semiconductor listed. Its "intrinsic work function"

```math
C_\text{ref} = \chi_r + \frac{E_{g,r}}{2} + \frac{kT}{2q}\ln\frac{N_{c,r}}{N_{v,r}}
```

is the energy from the vacuum level to that intrinsic level (`Dev.Cref`,
`mat_prepare`). A metal with work function $`\Phi_m`$ then sits at
$`\Phi_m - C_\text{ref}`$ volts relative to it, which is where work-function
differences, flat-band voltages and Schottky barriers come from.

## 1.2 Densities in Boltzmann statistics

With the band edges $`E_c = -q\psi - \chi`$ and $`E_v = E_c - E_g`$, the
non-degenerate densities are

```math
n = N_c \exp\!\left(\frac{-q\varphi_n - E_c}{kT}\right),
\qquad
p = N_v \exp\!\left(\frac{E_v + q\varphi_p}{kT}\right),
\qquad
np = n_i^2 \exp\!\left(\frac{\varphi_p - \varphi_n}{V_T}\right)
```

with $`V_T = kT/q`$ (25.852 mV at 300 K) and
$`n_i = \sqrt{N_cN_v}\,e^{-E_g/2kT}`$. The core stores each material's
densities of states and band edges, relative to the reference, as two
logarithms. That keeps every evaluation inside the exponent's range:

```math
\ln n = \ell_c + \frac{\psi - \varphi_n}{V_T},
\qquad
\ln p = \ell_v + \frac{\varphi_p - \psi}{V_T},
\qquad
\ell_c = \ln N_c + \frac{\chi - C_\text{ref}}{V_T},
\quad
\ell_v = \ln N_v + \frac{C_\text{ref} - \chi - E_g}{V_T}
```

(`Mat.lnc`, `Mat.lnv`; `nK`, `pK` in `semiconductor_3d.c`). Band-gap
narrowing, quantum confinement and Fermi-Dirac statistics each add a
correction to $`\ell_c`$ and $`\ell_v`$ node by node (sections 1.4-1.7).
That is why a single formula carries all of them into the
Scharfetter-Gummel flux ([chapter 5](05-discretisation.md)). The exponent
is clamped to $`[-230, 150]`$, so densities stay between $`10^{-100}`$ and
$`10^{65}`$ m⁻³. That floor is far below any density that matters: $`n_i`$
of AlGaN is about $`10^{-8}`$ m⁻³.

**Worked example: $`n_i`$ of silicon.** At 300 K the code's silicon has
$`E_g = 1.170 - 4.73\times10^{-4}\,T^2/(T + 636) = 1.1245`$ eV,
$`N_c = 2.86\times10^{19}`$ and $`N_v = 3.10\times10^{19}`$ cm⁻³:

```math
n_i = \sqrt{2.86\times10^{19}\cdot 3.10\times10^{19}}\;
\exp\!\left(-\frac{1.1245}{2\cdot 0.025852}\right)
= 2.98\times10^{19}\cdot 3.58\times10^{-10}
= 1.07\times10^{10}\ \text{cm}^{-3}
```

That is Green's (1990) value, $`1.08\times10^{10}`$ cm⁻³, from whose paper
the $`N_c`$, $`N_v`$ pair comes. The later reassessment of Altermatt et al.
(J. Appl. Phys. 93, 1598, 2003) gives $`9.65\times10^{9}`$ cm⁻³, about
10 % lower. The program keeps Green's set. Band-gap narrowing (1.4) raises
the effective $`n_i`$ in doped regions far more than that difference.

**Worked example: a junction's built-in potential.** For a symmetric
1e17 cm⁻³ junction,
$`V_\text{bi} = V_T\ln(N_AN_D/n_i^2) = 0.02585\cdot\ln(10^{34}/1.14\times10^{20}) = 0.830`$ V.
The simulator gets this number exactly, because in equilibrium its
solution *is* the Boltzmann relation above with flat quasi-Fermi levels.
Validation section 1 checks it to $`10^{-11}`$ V, together with
$`np = n_i^2`$ at every node.

## 1.3 Material parameters

Every semiconductor's band gap follows Varshni's law,
$`E_g(T) = E_g(0) - aT^2/(T + b)`$. The densities of states scale as
$`(T/300)^{3/2}`$ (silicon has its own exponents: $`N_c \propto T^{1.58}`$,
$`N_v \propto T^{1.85}`$). The values in `mat_init`, at 300 K:

| material | $`E_g(0)`$ eV | $`a`$ eV/K | $`b`$ K | $`E_g(300)`$ eV | $`\chi`$ eV | $`\varepsilon_r`$ | $`N_c`$ cm⁻³ | $`N_v`$ cm⁻³ | $`n_i`$ cm⁻³ |
|---|---|---|---|---|---|---|---|---|---|
| Si | 1.170 | 4.73e-4 | 636 | 1.1245 | 4.05 | 11.7 | 2.86e19 | 3.10e19 | 1.07e10 |
| Ge | 0.742 | 4.77e-4 | 235 | 0.662 | 4.00 | 16.2 | 1.04e19 | 6.0e18 | 2.2e13 |
| GaAs | 1.519 | 5.405e-4 | 204 | 1.4225 | 4.07 | 12.9 | 4.37e17 | 8.68e18 | 2.2e6 |
| InP | 1.4236 | 3.63e-4 | 162 | 1.353 | 4.38 | 12.5 | 5.7e17 | 1.1e19 | 1.1e7 |
| 4H-SiC | 3.265 | 6.5e-4 | 1300 | 3.228 | 3.7 | 9.7 | 1.73e19 | 2.64e19 | 1.6e-8 |
| GaN | 3.507 | 9.09e-4 | 830 | 3.435 | 4.1 | 8.9 | 2.3e18 | 4.6e19 | 1.5e-10 |
| Al₀.₃Ga₀.₇As | 1.882 | 5.58e-4 | 295 | 1.798 | 3.827 | 12.24 | 7.2e17 | 1.05e19 | - |
| Al₀.₂₅Ga₀.₇₅N | 3.990 | 9.09e-4 | 830 | 3.918 | 3.76 | 8.8 | 3.2e18 | 4.6e19 | - |

Insulators have no carriers. Their gap and affinity only set the band
offsets that gate tunnelling sees ([chapter 4](04-contacts-and-interfaces.md)):

| insulator | $`E_g`$ eV | $`\chi`$ eV | $`\varepsilon_r`$ | conduction-band offset to Si | tunnelling mass e / h ($`m_0`$) |
|---|---|---|---|---|---|
| SiO₂ | 9.0 | 0.95 | 3.9 | 3.10 eV | 0.42 / 0.33 |
| Al₂O₃ | 6.8 | 1.35 | 9.0 | 2.70 eV | 0.35 / 0.35 |
| HfO₂ | 5.8 | 2.55 | 22 | 1.50 eV | 0.18 / 0.20 |
| Si₃N₄ | 5.1 | 2.05 | 7.5 | 2.00 eV | 0.50 / 0.50 |

A void is vacuum ($`\varepsilon_r = 1`$, a 10 eV "gap"). A metal particle
is an insulator with $`\varepsilon_r = 1000`$. That makes it an
equipotential with no net charge, which is what a floating conductor is
([defects](../MANUAL.md#defects)).

**Heterojunctions** follow Anderson's electron-affinity rule:
$`\Delta E_c = \Delta\chi`$ and $`\Delta E_v = \Delta E_g - \Delta\chi`$. Each
alloy's $`\chi`$ was set from the commonly quoted band-offset split.
Al₀.₃Ga₀.₇As against GaAs is 65:35, so $`\Delta E_c = 0.243`$ eV.
AlGaN against GaN takes 70 % of the gap difference, so
$`\Delta E_c = 0.34`$ eV. Validation section 5 checks $`V_\text{bi}`$ and
$`\Delta E_c = \Delta\chi`$ at both heterojunctions. Both come out exact.

## 1.4 Band-gap narrowing

Heavy doping shrinks the gap: the dopant band merges with the band edge,
and the carriers screen each other. Simulatoriusz uses the apparent band-gap
narrowing of Klaassen, Slotboom and de Graaff (1992), a function of the
total doping $`N = N_D + N_A`$:

```math
\Delta E_g = E_\text{bgn}\left[\ln\frac{N}{N_\text{ref}} + \sqrt{\ln^2\frac{N}{N_\text{ref}} + C}\right],
\qquad
E_\text{bgn} = 6.92\ \text{meV},\ N_\text{ref} = 1.3\times10^{17}\ \text{cm}^{-3},\ C = 0.5
```

| $`N`$ (cm⁻³) | 1e17 | 1e18 | 1e19 | 1e20 |
|---|---|---|---|---|
| $`\Delta E_g`$ (meV) | 3.4 | 29.1 | 60.5 | 92.2 |
| $`n_{i,\text{eff}}/n_i = e^{\Delta E_g/2kT}`$ | 1.07 | 1.76 | 3.22 | 5.95 |

The narrowing is split evenly between the two bands: $`E_c`$ moves down
and $`E_v`$ up by $`\Delta E_g/2`$ each. So both $`\ell_c`$ and $`\ell_v`$
get $`+\Delta E_g/2kT`$ (`bgn_half`), and
$`n_{i,\text{eff}}^2 = n_i^2 e^{\Delta E_g/kT}`$.

Why it matters: the minority-carrier density in a heavily doped emitter is
$`n_{i,\text{eff}}^2/N`$, ten times $`n_i^2/N`$ at 1e19 cm⁻³. That sets the
base current and the current gain of a BJT. Section 8 checks a 2-D BJT's
base current against the Gummel-number formula with band-gap narrowing,
within 0.45 %. Only silicon has narrowing data in the program. Switch:
`M_BGN` (on by default).

## 1.5 Fermi-Dirac statistics

At high doping or strong inversion the Boltzmann formula overcounts,
because states near the band edge fill up. With `M_FD` on (0.3.0), the
density is

```math
n = N_c\,\mathcal F_{1/2}(\eta_n),
\qquad
\eta_n = \frac{-q\varphi_n - E_c}{kT},
\qquad
\mathcal F_{1/2}(\eta) = \frac{2}{\sqrt\pi}\int_0^\infty \frac{\sqrt x\,dx}{1 + e^{x - \eta}}
```

The core keeps the Boltzmann form and puts the difference into a
*degeneracy factor*, $`\gamma_n = \mathcal F_{1/2}(\eta_n)/e^{\eta_n}`$. Its
logarithm joins $`\ell_c`$ like band-gap narrowing does (`fdn`, `fdp`).
That keeps the Scharfetter-Gummel flux the same formula. It becomes the
"generalised Einstein relation" variant of Koprucki and Gärtner (2013),
with the degeneracy carried as a band parameter.

| $`\eta`$ | -3 | 0 | 3 | 10 |
|---|---|---|---|---|
| $`\mathcal F_{1/2}(\eta)`$ | 0.0489 | 0.765 | 4.49 | 24.1 |
| $`\gamma = \mathcal F_{1/2}/e^\eta`$ | 0.983 | 0.765 | 0.223 | 0.0011 |

So at $`\eta = 0`$ (Fermi level at the band edge, $`n \approx 0.77\,N_c`$)
the Boltzmann density would be 30 % too high. Ten $`kT`$ inside the band,
it would be about 900 times too high.

**How $`\mathcal F_{1/2}`$ is computed** (`fd_F12`):
- Below $`\eta = -1`$, the alternating series $`\sum (-1)^{k+1}e^{k\eta}/k^{3/2}`$.
- From -1 to 80, a table with a step of 1/64 made by Simpson quadrature,
  with cubic Hermite interpolation between its points.
- Above 80, the Sommerfeld expansion.

The relative error is below $`10^{-10}`$. Validation section 39 compares
it with an independent quadrature: $`2\times10^{-14}`$. The inverse
(`fd_inv`) is Newton's method from a Joyce-Dixon start, and section 39
checks it against Joyce and Dixon's own series. With the factors frozen,
the small-signal AC analysis keeps their derivatives in the Jacobian
(`g_fd_frozen`).

## 1.6 Incomplete ionisation

In silicon, the common dopants are 45-55 meV from their band and fully
ionised at room temperature. In 4H-SiC, aluminium sits about 0.2 eV above
the valence band, and a large part of it stays neutral. With `M_INC` on
(by default; only materials with level data are affected), the ionised
densities are

```math
N_D^+ = N_D\sum_s \frac{w_s}{1 + g_D\,\dfrac{n}{N_c}\,e^{\Delta E_{D,s}/kT}},
\qquad
N_A^- = \frac{N_A}{1 + g_A\,\dfrac{p}{N_v}\,e^{\Delta E_A/kT}},
\qquad
\Delta E = \Delta E_0 - \alpha N^{1/3}
```

For 4H-SiC (`mat_init`, from the compilation of Burin et al. 2024):
- Nitrogen sits on two lattice sites with weights 1:1: hexagonal at 70.9
  meV and cubic at 123.7 meV, with $`\alpha`$ = 3.38e-8 and 4.65e-8 eV·cm and
  $`g_D = 2`$.
- Aluminium sits at 225 meV, with $`\alpha = 3.2\times10^{-8}`$ eV·cm and
  $`g_A = 4`$.

The $`N^{1/3}`$ term is the level moving towards the band as dopants get
closer together. $`N_D^+`$ and $`N_A^-`$ replace $`N_D`$ and $`N_A`$ in
Poisson's equation. Their derivatives with respect to $`\psi`$ go into
the Newton matrix, so the solve keeps converging quadratically.

**Worked example: p-type 4H-SiC at 300 K.** In uncompensated material
$`p = N_A^-`$, which is a quadratic in $`p`$. The formula gives:

| $`N_A`$ (cm⁻³) | 1e16 | 1e17 | 1e18 | 1e19 |
|---|---|---|---|---|
| $`\Delta E_A`$ (eV) | 0.218 | 0.210 | 0.193 | 0.156 |
| ionised | 31 % | 13 % | 6.0 % | 3.9 % |

So a p⁺ SiC layer conducts like one doped ten or more times more lightly.
Section 22 checks neutral p- and n-SiC at 300 and 450 K against this
closed-form neutrality, to $`10^{-15}`$.

## 1.7 Quantum confinement (MLDA)

In an inversion layer, the carriers are squeezed against the oxide within
a few nanometres. Quantum mechanics keeps the density near zero at the
wall itself. Classical drift-diffusion puts the peak right at the
interface. The *modified local-density approximation* of Paasch and
Übensee (1982) corrects this with a factor on the density of states that
depends only on the distance $`z`$ from the wall:

```math
N_c \rightarrow N_c\left[1 - e^{-(z/\lambda)^2}\right],
\qquad
\lambda = \frac{\hbar}{\sqrt{2mkT}}
```

For silicon at 300 K, $`\lambda`$ = 1.27 nm for the Δ₂ valleys
($`m_l = 0.916`$) and 2.79 nm for the Δ₄ valleys ($`m_t = 0.19`$).
Each valley keeps its Boltzmann share of the density of states: 1/3 and
2/3. Holes use heavy and light populations, 0.84 at $`m = 0.29`$ and 0.16
at $`m = 0.20`$.

The factor is averaged over each node's cell, not sampled at the node
(`mlda_pop`). Otherwise a coarse mesh would miss the whole correction. At
a corner the factors of the two walls multiply, which is exact for
Boltzmann statistics. The logarithm joins $`\ell_c`$, $`\ell_v`$ as
`qcn`, `qcp`.

Effect: the charge centroid moves about 1 nm away from the interface. The
effective oxide is thicker, and the threshold rises. Section 12 finds
+57 mV and a centroid of 0.82 nm on its test MOSFET. Stern's
self-consistent results and the Fang-Howard estimate are the references.
Switch: `M_QC`.

## 1.8 What the solver sees

Put together, each node's densities are

```math
n_k = \exp\!\left(\ell_c + b_k + q_{c,k} + f_{n,k} + \frac{\psi_k - \varphi_{n,k}}{V_T}\right)
```

where $`b_k`$ is half the band-gap narrowing, $`q_{c,k}`$ the MLDA
logarithm and $`f_{n,k}`$ the Fermi-Dirac logarithm. The hole density has
the same form, and every term is a per-node number. In the
[discretisation](05-discretisation.md), the change of
$`\ell_c + b + q_c + f_n`$ along an edge acts like an extra potential drop.
It pushes carriers away from a narrower-gap region, an interface or a
degenerate layer exactly as a field would.

## Where it is

| | |
|---|---|
| material data | `mat_init` (`semiconductor_3d.c`) |
| gauge, band logarithms | `mat_prepare`, `lncK`, `lnvK`, `nK`, `pK` |
| band-gap narrowing | `bgn_half` |
| Fermi-Dirac | `fd_F12`, `fd_inv`, `fd_lngam`, `fd_update` |
| incomplete ionisation | `ion_eval`, `ion_build` |
| MLDA | `mlda_pop`, `mlda_factor`, `walls_tensor` |
| switches | `M_BGN`, `M_FD`, `M_INC`, `M_QC` (`main.py`) |

## Checked by

Validation sections 1 (equilibrium junction), 5 (heterojunctions),
8 (BJT with band-gap narrowing), 12 (MLDA), 18 ($`n_i`$, $`V_\text{bi}`$ at
250 and 400 K), 22 (incomplete ionisation) and 39 (Fermi-Dirac). Results
are in the [manual's table](../MANUAL.md#validation), sources in
[SOURCES](../SOURCES.md#band-structure-and-statistics).
