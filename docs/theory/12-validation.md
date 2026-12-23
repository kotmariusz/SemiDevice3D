# 12. How it is checked

[Theory guide](README.md) · previous: [11. Extracting numbers](11-extracting-numbers.md)

A simulator is only as good as the evidence that it solves the equations
it claims to solve. Simulatoriusz's evidence is `validate.py`: 587 checks in 52
sections that build a device on the core, solve it and compare the result
with a closed-form solution of the same physics. This chapter explains
the method, derives the main closed forms, and lists every section with
the chapter of this guide that covers its physics. The table with the
exact results of the current release is in the
[manual](../MANUAL.md#validation), the references in
[SOURCES](../SOURCES.md#validation-references-validatepy).

## 12.1 The method

**Each check compares a number with a reference and a tolerance**, and
prints all three:

```
  [PASS] photodiode: the pairs the light makes in the semiconductor against Beer-Lambert
         (600 nm, 1/alpha 2.40 um): 2.97442e+07 vs 2.97442e+07  (+0.000 %, tol 0.0001 %)
```

The tolerance is set by the reference, not by the solver:

* **Exact references** (an identity the discrete equations must keep):
  equilibrium, charge conservation, Kirchhoff, energy balance, two
  solver paths on the same equations. The tolerance is a few orders above
  round-off: 1e-14 to 1e-6.
* **Analytic approximations** (the depletion approximation, Shockley's
  diode, Kingston's storage time): the tolerance is the size of the
  approximation's own error, which the check's comment states. The
  simulation is the more exact of the two, and a check that passed with a
  much smaller tolerance would be a coincidence.
* **Typical or measured values** (a datasheet threshold, a published
  mobility): a range, stated as such.
* **Regressions**: a bug that was fixed (a sweep that stalled at a knee, a
  false convergence) gets a check that runs the case again.

**Running it.**

| command | what | time (2-4 cores) |
|---|---|---|
| `python3 validate.py` | sections 1-8 and 10-53 | about 60 min |
| `python3 validate.py --quick` | the first two checks of every section (what GitHub's CI runs on every push) | a few min |
| `python3 validate.py --only 3,33` | chosen sections | |
| `python3 validate.py --templates` | + section 9: every template solves at its default bias (715 checks, 132 templates) | about 65 min |
| `python3 tests/check_release.py` | the release checks: sections 27, 40-53, the quick battery, agent and GUI tests, every template in one session | about 80 min |

**What it does not do.** The checks compare the program with theory, not
with measurements of real devices. A few checks touch measured values
(the SiC channel mobility, an IRLZ44N-like threshold, a SiC die's
on-resistance at 150 °C, the Fowler-Nordheim slope of thermal SiO₂), but a
systematic comparison with measured devices is the largest open point of
the project.

## 12.2 The main closed forms

**Equilibrium** (section 1). With no applied voltage, every quasi-Fermi
level is flat and zero; then $`np = n_i^2`$ at every node and the
built-in potential of a junction is

```math
V_\text{bi} = \frac{kT}{q}\ln\frac{N_A N_D}{n_i^2}.
```

The discrete equations hold this exactly because the Scharfetter-Gummel
flux is exactly zero in equilibrium
([5.4](05-discretisation.md#54-the-current-along-an-edge-scharfetter-gummel)):
1e-11 V and 1e-14.

**The depletion approximation** (section 2). An abrupt junction depleted
to a width $`W`$ with no free carriers inside and none missing outside:

```math
W = \sqrt{\frac{2\varepsilon\,(V_\text{bi} + V_R)}{q}\left(\frac{1}{N_A} + \frac{1}{N_D}\right)},
\qquad
E_\text{max} = \frac{2\,(V_\text{bi} + V_R)}{W}.
```

A symmetric Si junction at 10¹⁷ cm⁻³ ($`V_\text{bi}`$ = 0.830 V): 0.218 µm
at 1 V, 0.529 µm at 10 V, 1.25 µm at 60 V. The approximation ignores the
carrier tails at the depletion edges (a few Debye lengths, which shorten
the effective $`V_\text{bi}`$ by about $`2kT/q`$); the simulated width is
within 0.05 % of the formula with $`V_\text{bi} + V_R - 2kT/q`$ under
the root.

**Shockley's diode** (section 3). Minority carriers injected at the
depletion edges ($`n_p = n_{p0}e^{qV/kT}`$, the law of the junction)
diffuse and recombine in the neutral regions:

```math
J = J_0\left(e^{qV/kT} - 1\right),
\qquad
J_0 = q\,n_i^2\left(\frac{D_n}{L_n N_A}\coth\frac{W_p}{L_n} + \frac{D_p}{L_p N_D}\coth\frac{W_n}{L_p}\right).
```

Valid at low injection without recombination in the depletion region:
the check stays at 0.45-0.55 V, where both hold, and agrees within 0.5 %.

**The MOS capacitor** (section 6). Flat band at
$`V_{FB} = \Phi_{ms} - Q_f/C_{ox}`$; strong inversion at the surface
potential $`\psi_s = 2\phi_F`$, with
$`V_T = V_{FB} + 2\phi_F + \sqrt{2\varepsilon q N_A\,2\phi_F}/C_{ox}`$
([4.4](04-contacts-and-interfaces.md#44-mos-gates) works the numbers).
The flat band is exact (0.06 mV); the inversion charge's slope
$`dQ/dV_G`$ is 0.96 $`C_{ox}`$, below 1 because the inversion layer has a
capacitance of its own in series with the oxide.

**The long-channel MOSFET** (section 7). In the linear region
$`I_D = \mu\,Q_\text{inv}\,(W/L)\,V_{DS}`$ with the simulated inversion
charge and mobility: +1.25 %.

**Thermionic emission** (section 14). A Schottky diode on n-Si
([4.3](04-contacts-and-interfaces.md#43-metal-contacts-schottky-barriers)):
$`J = A^{**}T^2 e^{-q\Phi_B/kT}(e^{qV/kT} - 1)`$ (Crowell and Sze), within
0.22 %.

**The ionisation integral** (sections 17, 25, 44). Breakdown is where
$`\int_0^W \alpha_n e^{-\int_0^x(\alpha_n - \alpha_p)dx'}dx = 1`$ for the
simulated field ([3.5](03-generation-and-recombination.md#35-impact-ionisation-avalanche)):
the swept BV within 0.2 %. Against Baliga's closed fit for an abrupt Si
junction (a power law of the doping) the simulated BV is 1-3 % lower, the
accuracy of the fit.

The others are derived where their physics is: Kingston (7.3), the long
diode's admittance (7.6), Beer-Lambert collection (8.1), the heat
equation's parabola and Kirchhoff transform (8.2), the SiGe film's
stress and the Matthews-Blakeslee thickness (9.2), the Pearson IV
moments and boron's time-lag series (9.1), the poly gate's depletion
charge (4.4), the relaxed ionisation integral (3.5), Fowler-Nordheim and
the floating gate's coupling (10.1, 10.2).

## 12.3 Every section

| § | what is compared | against | agreement | guide |
|---|---|---|---|---|
| 1 | Si p-n junction in equilibrium | $`V_\text{bi}`$, $`np = n_i^2`$ | 1e-11 V, 1e-14 | 1, 5 |
| 2 | abrupt junction, 1-60 V: depletion width | depletion approximation | 0.05 % | 12.2 |
| 3 | long-base p⁺/n diode, 0.45-0.55 V | Shockley | 0.5 % | 12.2 |
| 4 | 4H-SiC junction to 2 kV: peak field | depletion approximation | 0.34 % | 1, 12.2 |
| 5 | AlGaAs/GaAs, AlGaN/GaN heterojunctions | $`V_\text{bi}`$, $`\Delta E_c = \Delta\chi`$ | exact | 1, 4 |
| 6 | MOS capacitor | flat band, $`\psi_s(V_T) = 2\phi_F`$, inversion charge | 0.06 mV; 0.96 $`C_{ox}`$ | 4 |
| 7 | long-channel NMOS, linear | $`\mu Q_\text{inv}V_{DS}/L`$ | +1.25 % | 2, 11 |
| 8 | 2-D BJT with BGN and $`\tau(N)`$ | base current against the Gummel number | 0.45 % | 1, 3 |
| 9 | (`--templates`) every template at its default bias | converges | all | - |
| 10 | CMOS inverter, FinFET | $`V_T`$, $`V_M`$, SS, DIBL | typical values | 11 |
| 11 | gate tunnelling | Tsu-Esaki kernel, thin SiO₂, high-k, Fowler-Nordheim | 0.01 %; 81 A/cm² at 1 V; slope 2.25e10 V/m | 4 |
| 12 | MLDA, Lombardi | $`\Delta V_{th}`$, centroid; universal mobility | +57 mV, 0.82 nm; 18 % | 1, 2 |
| 13 | prism mesh, round MOS capacitor | the tensor mesh; radial Poisson-Boltzmann | 1e-5; 1 %; 1-4 mV | 5 |
| 14 | Schottky diodes, contact resistivity, Al on n⁺/n⁻ | Crowell-Sze; Tsu-Esaki | 0.22 %; 0.3-5 % over 8 decades | 4 |
| 15 | defects: compensation, trap lifetime, $`D_{it}`$, oxide charge, void, particle | closed forms | exact ... 1.25 % | 3, 4 |
| 16 | adaptive refinement, sweep predictor | finer meshes; plain continuation | 3.0 % → 0.04 %; same currents | 5, 6 |
| 17 | avalanche breakdown, 400 K, stored charge, transit time, $`V_A`$, $`f_T`$ | ionisation integral, Baliga; charge control | 0.2 %; 3 %; 0.03 % | 3, 6, 11 |
| 18 | Masetti, Schaffer, $`n_i`$, $`V_\text{bi}`$ at 250/400 K, ideality, $`V_{th}`$, SS | formulas | exact ... 0.15 % | 1, 2, 11 |
| 19 | junction and MOS capacitance, oxide field, $`R_\text{DS(on)}`$, flowlines, reciprocity | depletion formula, exact LF C-V, Gauss | 0.03 %; 1e-6 | 11 |
| 20 | 4H-SiC c-axis anisotropy | resistance ratios | exact (1e-6) | 2 |
| 21 | 4H-SiC channel mobility | Uhnevionak's Coulomb term; measured $`\mu_{FE}`$ 30-40 | 1e-15; 34.5 cm²/Vs | 2 |
| 22 | incomplete ionisation in SiC | closed-form neutrality | 1e-15 | 1 |
| 23 | doping profiles, junction depth, dose, sheet resistance | the profile formulas | 2e-16; 0.1 nm; −0.37 % | 9 |
| 24 | device files, short-channel grid | the same mesh and solution bit for bit | 7e-12 V | - |
| 25 | comparison grid, bundled results, Si and GaN BV | Baliga | −1.4 % | 3, 11 |
| 26 | transients: DC hold, Kirchhoff, charge, order, Kingston, rectifier, stabilized cycles | exact identities; Kingston; phasor solution | 2e-8 ... 3.1 % | 7 |
| 27 | coupled Newton: banded, sparse, one-layer paths; Jacobian | each other; the Gummel loop | 1e-9; 1e-6 | 6 |
| 28 | BJT grid: crowding, Kirk, Early, Johnson | $`q v_\text{sat} N_C`$; Johnson's limit | below the limit | 11 |
| 29 | netlists: equivalents, inductor, Tellegen, motor drive, double pulse | built-in circuits; energy balance | 1e-9; 1e-10 | 7 |
| 30 | gate drivers: gate charge, double pulse | DC states | 1e-6; Miller plateau −1.0 % | 7 |
| 31 | stabilized cycles of a netlist | plain cycling | 2e-5 (11 cycles against 76) | 7 |
| 32 | agent `tune` and `calibrate` | the ionisation integral; a known lifetime | −0.8 %; 1e-6 | - |
| 33 | band-to-band tunnelling: equilibrium, uniform field, temperature coefficients | zero; $`q\int G\,dx`$ | 2e-16; 0.01 % | 3, 5 |
| 34 | light: Beer-Lambert, photodiode, pulse, solar cell | closed forms | 1e-9; −0.05 %; −0.5 %; 1.1 mV | 8 |
| 35 | terminal currents by weight functions | path independence; the current inside the device | 2.5e-7; 1e-7 | 5 |
| 36 | trap dynamics: filling pulse, Arrhenius, DLTS | $`e_n = \sigma_n v_{th} N_c e^{-E/kT}`$ | 0.2 %; $`E_a`$ 0.400 eV | 3 |
| 37 | current drive, load line, snapback, arc length | voltage-driven points | 1e-8 V; 1 % | 6 |
| 38 | small-signal AC: diode, MOS capacitor at 1 MHz, NMOS, deep level | $`G_0\sqrt{1 + j\omega\tau}\coth`$; HF C-V; $`\omega = 2e_n`$ | 1 %; 3 %; 2.00 $`e_n`$ | 7 |
| 39 | Fermi-Dirac: $`F_{1/2}`$, inverse, n⁺⁺/n junction, degenerate bar | quadrature; Joyce-Dixon | 2e-14; exact (1e-4 V) | 1, 5 |
| 40 | self-heating: parabola, $`R_\text{th}`$, $`\kappa(T)`$, energy balance, feedback | closed forms; Kirchhoff transform | 2e-11 ... 1e-6 | 8 |
| 41 | regressions: SiC PiN to −1200 V, 1N4148 knee, self-heating templates, runs back from breakdown | every point converged; the descriptions' values | - | 6 |
| 42 | fields, one-solution BV, path cuts, implants with tilt, shadow, anneal | depletion approximation; sweep; dose | −6.9 %; 19.7 V against 20.8 V; 0.7 % | 9, 11 |
| 43 | SiGe stress, piezoresistance, hot-carrier damage, 65 nm numbers | $`M\varepsilon_0`$; Smith | −1.621 GPa exact; 0.003 % | 9 |
| 44 | Lauritzen-Ma fit, PiN recovery, LM2940 with Fermi-Dirac, C4D net, p⁺n knee | known τ, $`T_M`$; ionisation integral | exact; 51.84 V (51.9) | 6, 7 |
| 45 | non-local BTBT: Esaki diode, local against non-local, tunnel FET, GAA stacks | band overlap; reference numbers | 160 A/cm², PVCR 8600; 37.5 mV/dec | 3, 10 |
| 46 | memory: Tsu-Esaki against Fowler-Nordheim, coupling relation, window, ISPP, retention, TANOS, SRAM | closed forms; reference numbers | 2.6-4.2 %; 12 mV; slope 1.03 | 10 |
| 47 | halo grid, rectangular against triangular mesh, Light view, photodiode pulse (no failed Newton solves), false-level guard | each other; Beer-Lambert | 6 mV; 1e-3 | 5, 7, 8, 11 |
| 48 | CMOS accuracy: the poly gate's drop (n⁺ and p⁺ gates), Pearson IV moments and an anneal's added variance, boron penetration through the gate oxide, non-local impact ionisation (wide p⁺n junction, 100 nm PIN), 45 nm high-k/metal-gate NMOS and PMOS, the SiON/poly twin's gate current, the 65 nm poly gate's on-current loss and boron's $`V_{th}`$ shift | $`\psi_\text{poly}(Q)`$; the four moments, $`+2Dt`$; Crank's series; the local model; reference numbers | 1.3e-4 V; 2e-5, $`\beta`$ 3.995; 51.38 against 51.83 V, 7.32 against 6.79 V; 821 and 572 µA/µm; gate ×16; −8.2 %; 34 mV | 3, 4, 9, 11 |
| 49 | SiGe relaxation (a 40 %-relaxed film, Matthews-Blakeslee), 3-D stress of a finite-width device against plane strain, the ageing fit's round trip, the thyristor's arc-length gate sweep | $`M\varepsilon_0`$; $`\varepsilon_\text{MB}(h_c) = f`$; plane strain; the $`K`$ and $`n`$ the data were made with; every point converged | exact; 13.4 nm; 0.07 %; $`K`$ −2.2 %, $`n`$ 0.497; $`V_{GT}`$ 0.62 V, 69 points | 6, 9 |
| 50 | electro-thermal in time: a uniform 350 K map against the device built at 350 K, no current at equilibrium across 300 → 400 K, Kirchhoff, $`Z_\text{th}`$ of a bar and of a layered bar, the energy balance, a heated start, a PiN in time to its steady state, runaway against a stable sink, the Foster fit | the device at 350 K; detailed balance; the exact series; $`\sum C\Delta T`$ + the heat out; the steady map | 3e-12; under the resolution floor; 2.2e-3; 1e-10; 0.006 K; 1 % | 8 |
| 51 | grains and variability: a work-function shift on every gate node against the gate voltage, the barrier of trapping grain boundaries, their area and states, a tilted boundary on a staircase mesh, random dopants (Poisson draw, the dopants kept, the counts' variance), seeds, the TiN share, rough edges and surfaces, a rough gate's area and oxide | $`V_G - \Delta\phi`$; $`u - 1 + e^{-u} = qN_t^2/8\varepsilon NV_T`$; the plane's area; Poisson; 60 %; $`\Delta`$, $`e^{-1}`$ | 6e-14 V; −0.16 %; −0.08 %; 0.8 σ, exact; 60.1 %; 0.1 %, 0.369 | 9 |
| 52 | breakdown from the avalanche gain: a Si and a 4H-SiC junction below breakdown, $`BV`$ of Si, 4H-SiC and GaN junctions, a thousand times the leakage, a sweep's runaway; an NPN's $`BV_\text{CEO} < BV_\text{CES} < BV_\text{CBO}`$; a GaN HEMT with and without field plates; voltage sweeps through the knee and to a fold | the ionisation integral; the same $`BV`$; $`(M_n-1)\beta = 1`$; a dense current drive | −0.5 %; +0.06 %, +0.01 %, +0.01 %; 0.001 %; 12.7 / 35.0 / 55.5 V, 0.84; 882 against 237 V; −0.001 %, every point converged | 3, 6, 11 |
| 53 | ruggedness: an unclamped inductor's energy, a junction's heating, delayed breakdown at 50 V/ns, an HBM discharge, a TLP pulse's load line, a short circuit's energy balance | $`\tfrac12LI^2V_{AV}/(V_{AV}-V_{DD})`$; the half-space; 20 ps steps; the R-L-C circuit; $`V + RI`$ | +0.07 %; −2.0 %; −0.3 %; +0.05 %; exact; −0.01 % | 7, 8 |

## 12.4 Reading a failure

A failed check prints its value, its reference and its tolerance; the
comment in `validate.py` above it says what the reference assumes. Four
kinds of failure have happened:

* **A physics or code change** moves a number past its tolerance: the
  check is doing its job.
* **The reference's assumption breaks** at some bias: the check must say
  where its reference holds (the Shockley check stays below high
  injection; the depletion check accounts for the carrier tails).
* **The number is under the resolution of what is measured**. Section 33's
  2 V point failed on GitHub's runners in 0.3.2: the terminal current there
  is under its round-off floor, and moved by ±7 % with the mesh and the
  CPU. The fix was to measure the current where it is resolved, inside the
  layer ([5.7](05-discretisation.md#57-terminal-currents)), not to widen
  the tolerance.
* **The reference is right, the path to it is not unique.** In 0.3.4 a
  gcc 15 build (GitHub's runners) took other rounding paths than gcc 13:
  section 50's zero current at equilibrium came out 1.6e-19 A instead of
  5e-25 A, both under the state's resolution floor, so the check now
  compares the current with that floor. After a change of the core's code,
  section 29's netlist and its built-in circuit took 552 and 548 time
  steps, as the step control retried at other moments (1.6e-4 apart, now
  within 5e-4). And a MOS capacitor's
  inversion electrons, a floating population with nothing to fix their
  quasi-Fermi level but the equations, settled 1000 times too low on gcc
  15: the core now clamps a quasi-Fermi level that leaves the span of the
  terminals' levels after a Newton step and solves again (the maximum
  principle; not with generation - light, impact ionisation,
  band-to-band tunnelling - or in time).

## Where it is

`validate.py` (one function per section, `s1_...` to `s53_...`, the
helper `check`), `tests/check_release.py`, `tests/template_cycle.py`, and
the CI workflow `.github/workflows/ci.yml` (the quick battery on every
push, on Ubuntu, Windows and macOS).
