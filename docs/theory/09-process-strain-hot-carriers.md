# 9. Process, strain, hot carriers and variability

[Theory guide](README.md) · previous: [8. Light and heat](08-light-and-heat.md) · next: [10. Memory and tunnel devices](10-memory-and-tunnel-devices.md)

Modern CMOS is shaped as much by the process as by the layout: implanted
and annealed doping profiles, mechanical stress built in on purpose, and
the damage that hot carriers do over years of use. This chapter covers the
three models added in 0.3.1 and what 0.3.3 added to them: skewed implant
profiles, boron that crosses the gate oxide, relaxed SiGe, stress at the
device's real width and an ageing law fitted to measurements; and the
randomness of 0.3.4 - grains, random dopants, rough edges and process
defects (9.4). They feed the core through quantities the earlier chapters
already have: the doping $`N_D`$, $`N_A`$ of every node, the mobility and
band edges, a contact's work function, and interface traps.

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

**Skewed profiles: Pearson IV** (0.3.3). A real range distribution is not
symmetric. Light ions such as boron, which the heavier silicon atoms
scatter back, trail towards the surface and peak deeper than $`R_p`$
(negative skewness); heavy ones such as arsenic trail into the depth
(positive). Two more moments describe it, the
skewness $`\gamma`$ and the kurtosis $`\beta`$ (the Gaussian has 0 and 3).
The Pearson family is the set of densities whose logarithmic derivative is
a ratio of a line to a quadratic; with $`u = x - R_p`$,

```math
\frac{d\ln f}{du} = \frac{u - a}{b_0 + a\,u + b_2u^2},
\qquad
A = 10\beta - 12\gamma^2 - 18,
```

```math
a = -\frac{\gamma\,\Delta R_p(\beta + 3)}{A},\qquad
b_0 = -\frac{\Delta R_p^2(4\beta - 3\gamma^2)}{A},\qquad
b_2 = -\frac{2\beta - 3\gamma^2 - 6}{A}
```

(Hobler, Langer and Selberherr 1987). Written as
$`(b_0 + au + b_2u^2)f' = (u - a)f`$, multiplied by $`u^k`$ ($`k`$ = 0 to
3) and integrated by parts, the equation ties the first four moments to
$`a, b_0, b_2`$; the three formulas are that system solved.
Type IV is the branch where $`b_0 + au + b_2u^2`$ has no real root, so
$`\ln f`$ integrates to a logarithm plus an arctangent and the density has
one peak and two tails; the code raises $`\beta`$ just inside that branch
where it is asked for less (Elderton and Johnson 1969). The profile is
normalised over $`x \ge 0`$, so the whole dose stays in the silicon, and
an anneal convolves it with a Gaussian of variance $`2Dt`$ mirrored at the
surface, as above. A recipe implant of kind *pearson* takes $`\gamma`$ and
$`\beta`$ from a shape table per ion and energy; where the table has none,
they are 0 and 3 and the profile is the Gaussian.
`tools/range_table.py` computes all four moments of an ion in amorphous
silicon by a binary-collision Monte Carlo (the method of TRIM: screened
nuclear collisions, Lindhard-Scharff electronic stopping), or reads SRIM's
range tables. Section 48 builds a profile with $`R_p`$ 600 nm,
$`\Delta R_p`$ 60 nm, $`\gamma = -0.6`$, $`\beta = 4`$ and measures its
moments back: the mean and straggle within 2e-5, $`\gamma = -0.600`$,
$`\beta = 3.995`$; after $`Dt = 900`$ nm² its variance has grown by
exactly $`2Dt`$.

**Boron through the gate oxide** (0.3.3). A p⁺ poly gate is doped with
boron, and a hot anneal drives some of it through a thin gate oxide into
the channel below: the n-type body is compensated and $`|V_{th}|`$ falls.
The oxide is a slab of thickness $`l`$. On its top side the boron sits at
$`C_0 = N_B/m`$, the poly's doping over the segregation coefficient
($`m = C_\text{Si}/C_{\text{SiO}_2} = 0.3`$, Grove, Leistiko and Sah 1964);
the silicon below takes up whatever arrives (a sink, $`C = 0`$). That is
the time-lag problem of diffusion through a membrane (Crank 1975), whose
dose through after a time $`t`$ has two exact series, one for short times
(images of the source) and one for long times (Fourier modes):

```math
Q = 4C_0\sqrt{Dt}\sum_{k\ge0}\operatorname{ierfc}\frac{(2k+1)\,l}{2\sqrt{Dt}}\quad (\tau < \tfrac12),
\qquad
Q = C_0\,l\left[\tau - \frac16 - \frac{2}{\pi^2}\sum_{n\ge1}\frac{(-1)^n}{n^2}e^{-n^2\pi^2\tau}\right]\quad(\tau \ge \tfrac12),
```

with $`\tau = Dt/l^2`$ and $`\operatorname{ierfc}z = e^{-z^2}/\sqrt\pi - z\operatorname{erfc}z`$.
At long times the flux is steady, $`DC_0/l`$, and the dose is that flux
times $`t`$ less the time lag $`l^2/6D`$ it took to fill the slab. Boron's
diffusivity in dry SiO₂ is
$`D = 1.83\times10^{-2}\,\text{cm}^2/\text{min}\cdot e^{-3.82\,\text{eV}/kT}`$
(Aoyama et al. 1993), times a factor for the fluorine of a BF₂-implanted
gate (10 assumed; fluorine speeds it up) and one for the nitrogen of an
oxynitride (below 1; nitrogen blocks it). The dose enters the channel as
an erfc of the anneal's diffusion length in silicon.

**Worked example: the 65 nm PMOS's oxide.** 1.9 nm of SiO₂ under a BF₂
gate of 10²⁰ cm⁻³, 30 minutes at 1000 °C ($`kT`$ = 0.1097 eV):
- $`D = 3.05\times10^{-4}\,e^{-3.82/0.1097} = 2.3\times10^{-19}`$ cm²/s, ×10
  for the fluorine: $`2.3\times10^{-18}`$ cm²/s.
- $`\sqrt{Dt}`$ = 0.644 nm, $`\tau`$ = 0.115: the short-time series, and its
  first term is enough (the next one is at three times the argument).
- $`z = l/2\sqrt{Dt}`$ = 1.475, $`\operatorname{ierfc}z = 0.00952`$;
  $`C_0 = 10^{20}/0.3 = 3.3\times10^{20}`$ cm⁻³.
- $`Q = 4 \times 3.3\times10^{20} \times 6.44\times10^{-8} \times 0.00952 = 8.2\times10^{11}`$ cm⁻².

That is what the program gives (section 48: 8.18·10¹¹). If all of it sat
at the surface it would move the threshold by $`qQ/C_\text{ox}`$ = 72 mV;
spread over the anneal's erfc (74 nm in silicon), it lowers $`|V_{th}|`$ of
the 65 nm PMOS by 34 mV (0.260 to 0.225 V) and lets 2.9 times the
off-current through. The
dependence is steep: through an oxynitride whose nitrogen slows boron
tenfold, the same anneal lets 1.2·10² cm⁻² through, nothing at all.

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
film's intrinsic stress $`\sigma_0`$, as the isotropic eigenstrain

```math
\varepsilon_0 = -\frac{\sigma_0\,(1-\nu)}{E}.
```

That is the eigenstrain that leaves the film at $`\sigma_0`$ when it is
held flat on a rigid substrate, the way a film's intrinsic stress is
measured (by the wafer's bow): held in its plane
($`\varepsilon_{xx} = \varepsilon_{zz} = 0`$) and free across it
($`\sigma_{yy} = 0`$), Hooke's law gives
$`0 = \varepsilon_0 + \sigma(1-\nu)/E`$ in each in-plane direction, so
$`\sigma = -E\varepsilon_0/(1-\nu)`$. For the +1.5 GPa nitride liner
($`E`$ = 220 GPa, $`\nu`$ = 0.27) $`\varepsilon_0 = -0.50`$ %. (Before
0.3.3 this guide wrote $`(1-2\nu)`$, the factor of a film clamped in all
three directions; the code has always used $`(1-\nu)`$.) Symmetry planes at
the $`x`$ and $`z`$ faces (the device repeats mirrored), the bottom held,
plane strain for a device uniform along $`z`$. Matrix-free conjugate
gradients with a Jacobi preconditioner.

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

**Relaxed SiGe** (0.3.3). A SiGe layer grown thick enough lets misfit
dislocations form at its bottom interface, and they take a share $`R`$ of
the misfit $`f`$ in the plane of the interface. The eigenstrain becomes
$`\operatorname{diag}(f(1-R),\,f,\,f(1-R))`$ (nothing changes across the
interface), and the film above keeps the stress $`-Mf(1-R)`$: the 25 %
film relaxed by 40 % holds −1.621 × 0.6 = −0.973 GPa, which section 49
finds exactly. $`R`$ is typed, or taken from Matthews and Blakeslee's
balance (1974): a dislocation forms when the strain energy it releases
exceeds its own line energy, and the strain a layer $`h`$ thick keeps in
equilibrium is

```math
\varepsilon_\text{MB}(h) = \frac{b\,(1-\nu/4)\,\left(\ln(h/b) + 1\right)}{4\pi\,(1+\nu)\,h},
\qquad b = \frac{a}{\sqrt2} = 0.384\ \text{nm},\ \nu = 0.28
```

(60° dislocations on {111}). Below the critical thickness $`h_c`$, where
$`\varepsilon_\text{MB}(h_c) = f`$, the layer keeps all its misfit; above,
$`R = 1 - \varepsilon_\text{MB}(h)/f`$.

**Worked example.** Si₀.₈Ge₀.₂: $`f = (0.04 + 0.00108)/5.431 = 0.756`$ %.
Solving $`h = A(\ln(h/b) + 1)`$ with
$`A = b(1-\nu/4)/(4\pi(1+\nu)f) = 2.94`$ nm by fixed-point iteration
gives $`h_c`$ = 13.4 nm. A 35 nm Si₀.₇₅Ge₀.₂₅ source/drain
($`f`$ = 0.952 %) would keep $`\varepsilon_\text{MB}(35\ \text{nm})`$ =
0.350 % and so relax by 63 %. Layers grown cold stay metastable far past
$`h_c`$ (People and Bean 1985), so this $`R`$ is an upper bound.

**Stress at the device's width** (0.3.3). A device uniform along $`z`$ is
solved in plane strain: infinitely wide. A real transistor is a strip of
width $`W`$ between trench isolation, whose oxide has its own intrinsic
stress, and the liners run on over it. With *3-D* on, the mechanical mesh
runs from the middle of the width (a mirror plane) to its edge and across
half the trench, graded towards the edge, and the electrical nodes take
the stress averaged over the width. Section 49 checks both limits: at
1 µm the middle has the plane-strain stress (σ_xx −0.4743 GPa in both,
and σ_xx and σ_zz within 0.07 % of it); at 100 nm a −0.4 GPa trench squeezes the width
direction, σ_zz −0.182 against −0.059 GPa in plane strain.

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
carriers' mean energy. In Simulatoriusz $`w`$ is not the local $`q\lambda E`$ but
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

**Fitting $`K`$ and $`n`$ to measurements** (0.3.3). For a given $`n`$ the
damage keeps its shape along the channel, $`R(x)^n`$ with
$`R = (I_D/W)\,e^{-\Phi_\text{it}/w(x)}`$, and only its amount
$`A = Kt^n`$ grows. So the simulated shift is one function of one number,
$`|\Delta V_{th}| = g_n(A)`$, mapped by solving the device at a few amounts
that span the measured shifts. On a log-log plot the measurements have a
slope $`m`$, and by the chain rule

```math
m = \frac{d\ln|\Delta V_{th}|}{d\ln t} = \frac{d\ln g_n}{d\ln A}\cdot n
\quad\Rightarrow\quad n = \frac{m}{d\ln g_n/d\ln A},
```

which is repeated until $`n`$ settles (the map depends on $`n`$ through the
shape). Where the shift is linear in the trap density, $`d\ln g/d\ln A = 1`$
and $`n`$ is the measured slope itself. Then $`\ln K`$ is the least-squares
fit of $`\ln|\Delta V_{th}| = \ln g_n(Kt^n)`$ over the points. Section 49
ages the 65 nm NMOS with $`K = 4\cdot10^{11}`$, $`n = 0.5`$ and fits the
result back: $`K = 3.91\cdot10^{11}`$ (−2.2 %), $`n = 0.497`$, 0.013 decades
rms.

**Limits.** The lucky-electron model is a heuristic. It has no energy
distribution of its own and no electron-electron scattering beyond the
0.1 eV tail, so it says more about trends (field, length, bias) than
about absolute gate currents. The damage is localised near the drain,
so its effect on $`V_{th}`$ is small for a narrow damaged region:
calibrate $`K`$ and $`n`$ against a measured device before trusting a
lifetime.

## 9.4 Grains and variability

The models above make every device the same. At tens of nanometres it is
not: a metal gate is a few grains, each with its own work function, a
poly-silicon film traps carriers at its grain boundaries, and every
transistor has its own number of dopants and its own edges. 0.3.4 draws
these from a seed, so a device is one sample of a statistical population,
and runs the population as a Monte-Carlo.

**Grains.** The grains are cells of a Poisson-Voronoi tessellation: seed
points scattered at random with intensity $`\lambda`$ over the film (and
one grain beyond it on every side, so the edge is not special), each
point of the film belonging to its nearest seed. The intensity sets the
mean grain: with $`d`$ the mean diameter,

```math
\lambda_1 = \frac{1}{d},\qquad \lambda_2 = \frac{4}{\pi d^2},\qquad \lambda_3 = \frac{6}{\pi d^3}
```

in one, two or three dimensions (one grain per line segment, disc or ball
of diameter $`d`$). A film resolves the axes it is wider than a tenth of a
grain along; a columnar film is not cut along its column axis.

**A grain's work function.** Each metal grain draws an orientation, and
with it a work function $`\phi_i`$ of probability $`p_i`$ (TiN: 4.6 eV
for ⟨200⟩, 60 %, and 4.4 eV for ⟨111⟩, 40 %, Dadgour et al. 2010). The
gate of $`N_g`$ grains has the mean work function
$`\bar\phi_g = \sum_j a_j\phi_j`$ (area shares $`a_j`$) and, as the
shares of $`N_g`$ independent grains are multinomial,

```math
\sigma_{\bar\phi} = \frac{1}{\sqrt{N_g}}\sqrt{\sum_i p_i\,(\phi_i - \bar\phi)^2}
= \frac{|\phi_1 - \phi_2|\sqrt{p(1-p)}}{\sqrt{N_g}}\ \ \text{(two orientations)} .
```

For the 45 nm template's gate, 35 × 35 nm under 10 nm grains
($`N_g = 1225/78.5 \approx 16`$): $`0.2\,\text{eV}\cdot\sqrt{0.24/16} = 24.5`$ mV.
To first order $`V_{th}`$ moves with the gate's work function, so this is
also the spread of $`V_{th}`$; the Monte-Carlo over 16 seeds gives 25 mV.
It does more than average: where the grains of low work function form a
path from source to drain the channel opens there first, and where the
high ones sit across the channel they block it. With 60 % of the area at
the high work function, the current has to cross high grains, and the
mean $`V_{th}`$ is 18 mV above the uniform gate's at the same mean work
function. In the core, each node of the contact carries the shift
$`\Delta\phi_k = \phi_{g(k)} - \phi_m`$, and the gate condition of
[4.4](04-contacts-and-interfaces.md#44-mos-gates) uses $`\phi_m + \Delta\phi_k`$ node by node.

**Trapping grain boundaries (Seto 1975).** A boundary between two grains
of a semiconductor is a sheet of $`N_t`$ gap states per area. In a p-type
grain of doping $`N`$, donor-like states at midgap give up their electrons
to the valence band: the boundary takes the charge $`qN_t`$ and pushes the
holes away on both sides, over a depletion width $`W = N_t/2N`$ each,
while $`W`$ is less than half a grain. Gauss's law gives the field at the
sheet, $`E_0 = qN_t/2\varepsilon`$ to each side, and the depletion
approximation the barrier

```math
V_B^\text{Seto} = \frac{qNW^2}{2\varepsilon} = \frac{qN_t^2}{8\varepsilon N} .
```

The holes do not stop at $`W`$: their Boltzmann tail lifts the barrier by
about $`V_T`$. The first integral of Poisson's equation from the neutral
grain ($`\psi = 0`$, $`E = 0`$) to the sheet, with $`p = Ne^{-u}`$ and
$`u = \psi/V_T`$,

```math
\tfrac12\varepsilon E^2 = qNV_T\left(u - 1 + e^{-u}\right)
\quad\Longrightarrow\quad
u_B - 1 + e^{-u_B} = \frac{qN_t^2}{8\varepsilon NV_T} = \frac{V_B^\text{Seto}}{V_T} ,
```

is exact for this sheet. *Worked example*: p 1e18 cm⁻³, $`N_t = 2\times10^{12}`$
cm⁻², $`\varepsilon = 11.7\varepsilon_0`$: $`V_B^\text{Seto} = 0.0773`$ V, so
$`u_B - 1 + e^{-u_B} = 2.991`$, $`u_B = 3.972`$ and $`V_B = 0.1027`$ V. The
simulated barriers of a 600 nm bar of 150 nm grains are 0.10253 V
(−0.16 %, section 51). On the mesh the boundary's states sit on the two
nodes beside it, each with half of every face between them: the faces of
a staircase boundary, each projected on the boundary's normal
$`\hat n`$ (weight $`|\hat n\cdot\hat e|`$), add up to its true area.
The barrier that the majority carriers must cross is what makes
poly-silicon resistive: the 1 µm n 1e18 line of the template has 3.7 MΩ at
50 mV against 22 kΩ for the same line of single-crystal silicon.

**Random discrete dopants.** A volume $`V`$ of doping $`N`$ holds a
Poisson number of dopants, mean and variance $`NV`$. Drawn per control
volume, $`n_k \sim \text{Poisson}(N_kV_k)`$, this is the shot noise of the
doping: a 35 nm channel's depletion region holds a few hundred acceptors,
and their count and places move $`V_{th}`$. A dopant cannot be a point
charge in drift-diffusion: on a fine mesh its Coulomb well, $`q/4\pi\varepsilon r`$,
traps carriers as no real electron is trapped (it would be a bound
state, a quantum effect). Sano et al. (2002) split the potential into a
long-range part, which belongs to the drift-diffusion potential, and a
short-range part, which belongs to the scattering. The long-range part
is the potential of a smoothed charge; here each dopant's charge is
spread by diffusion on the mesh to a cloud of $`\sigma = \tfrac12\bar N^{-1/3}`$
(half the mean spacing of the dopants, 0.5-20 nm), a step that keeps
$`\sum_k V_k\rho_k`$ - the number of dopants - exactly.

**Rough edges and oxide.** Lithography leaves a gate's edges ragged: an
edge position $`\delta(w)`$ along the width, of standard deviation
$`\Delta`$ and correlation length $`\Lambda`$, with the Gaussian
autocorrelation

```math
\langle\delta(w)\,\delta(w + s)\rangle = \Delta^2\,e^{-s^2/\Lambda^2}
```

(Asenov et al. 2003). Such a profile is white noise convolved with a
Gaussian kernel: the convolution of the kernel $`e^{-2u^2/\Lambda^2}`$ with
itself is $`\propto e^{-s^2/\Lambda^2}`$, the autocorrelation asked for;
the profile is then scaled to the rms (section 51: rms within 0.2 %, the
autocorrelation at $`s = \Lambda`$ 0.369 against $`e^{-1} = 0.368`$). The two
edges are independent profiles, so the local gate length
$`L(w) = L + \delta_\text{hi}(w) - \delta_\text{lo}(w)`$ has the standard
deviation $`\sqrt2\,\Delta`$. A rough oxide is the same in two dimensions:
the thickness $`t_0 + \Delta t(x, z)`$ changes each node's gate capacitance
as $`t_0/(t_0 + \Delta t)`$.

**How many seeds.** The sample standard deviation $`s`$ of $`n`$ samples of
a normal population has the relative standard error

```math
\frac{\sigma_s}{\sigma} \approx \frac{1}{\sqrt{2(n-1)}}
```

(18 % for 16 seeds, 7 % for 100). A Monte-Carlo of 16 seeds tells a spread
of 25 mV from one of 18 mV, not 25 from 23. Pelgrom's law, $`\sigma \propto
1/\sqrt{WL}`$, says how the spread falls with the gate's area: the 35 nm
wide section of the templates is a narrow device; a 1 µm wide one averages
29 times the grains and dopants, $`\sqrt{29} = 5.4`$ times less spread.

**Process defects.** A doped defect replaces the host's doping in its
shape: an epitaxial spike is the substrate's n⁺ carried up into the drift
layer of a diode, a cone whose tip thins the layer and crowds the field
(the junction breaks down early there, Baliga 2019, ch. 3: in the
template a spike 3 µm up into a 4 µm, $`10^{16}`$ cm⁻³ layer lowers BV
from 51.9 to 36.0 V, and the ionisation integral of a whole layer 1 µm
thin gives 33 V); a diffusion
pipe is the emitter's dopant down a dislocation through a transistor's
base. A seam is a sheet of gap states, as a grain boundary; a keyhole
void an inclusion ([3.4](03-generation-and-recombination.md#34-deep-levels-defects-and-traps)) with
surface states.

## Where it is

| | |
|---|---|
| range table, diffusivities, implant profiles | `RANGE_SI`, `DIFF_SI`, `implant_range`, `implant_Dt`, `Implant` (`main.py`) |
| Pearson IV, range moments | `pearson4`, `pearson_profile`, `RANGE_SHAPE_SI` (`main.py`); `tools/range_table.py` |
| boron through the gate oxide | `boron_penetration`, `boron_pen_implant` (`main.py`) |
| elasticity, piezoresistance, deformation potentials | `semistrain.py` |
| SiGe relaxation, Matthews-Blakeslee, 3-D stress | `sige_relaxed`, `mb_strain`, `mb_critical`, `device_stress` (`semistrain.py`) |
| lucky-electron gate current, substrate current, ageing, the fit | `semihot.py` (`calibrate`); agent command `hot` (`--fit`) |
| grains, Voronoi cells, work-function sets, boundary areas, rough profiles, dopant counts | `Grains`, `WF_SETS`, `grain_map`, `grain_work_functions`, `gb_area`, `rough_profile`, `rough_field`, `rdf_counts` (`semidefects.py`) |
| grains and variability in a device, the Monte-Carlo | `_apply_grains`, `_rdf_apply`, `_rough_gate`, `var_settings`, `with_seed`, `mc_comparison`, `mc_stats` (`main.py`); core `api3_set_dwf`; agent command `mc` |

## Checked by

Sections 23 (doping profiles), 42 (implant dose, tilt, shadow, active
limit, mask edge), 43 (SiGe stress, piezoresistance, the damage law and
the 65 nm numbers: halo +0.32 V on $`V_{th}`$, liner +4.7 %, eSiGe +18 %),
48 (the Pearson IV moments, the boron series and the 65 nm PMOS's boron
shift), 49 (relaxed SiGe, Matthews-Blakeslee, the 3-D stress, the
ageing fit) and 51 (a grain's work function against the gate voltage, the
grain-boundary barrier against the sheet-charge solution, boundary areas,
random dopants, seeds, the TiN share, rough edges and oxide).
