# 7. Time, circuits and small-signal AC

[Theory guide](README.md) · previous: [6. Solvers](06-solvers.md) · next: [8. Light and heat](08-light-and-heat.md)

A steady state answers "what current flows at this bias". Switching,
reverse recovery, a rectifier or a photodiode's pulse response need the
time derivatives back in the equations; a converter needs the device inside
a circuit; and an RF figure of merit needs the response to a small sine.
This chapter covers the three: transient simulation, circuits, and
small-signal AC. The short tour is in
[PHYSICS.md](../PHYSICS.md#5-time-transient-simulation).

## 7.1 Why implicit time stepping

The continuity equations keep $`\partial n/\partial t`$ and $`\partial p/\partial t`$;
Poisson's equation has no time derivative (the field follows the charge at
once, which is exact below optical frequencies). The time scales of a
device are far apart:

| process | time scale | example |
|---|---|---|
| dielectric relaxation $`\varepsilon/\sigma`$ | 10⁻¹⁵-10⁻¹² s | 6·10⁻¹⁵ s in n⁺ Si at 10¹⁹ cm⁻³; 5·10⁻¹² s at 10¹⁵ |
| transit through a channel or base | 10⁻¹²-10⁻⁹ s | |
| carrier lifetime | 10⁻⁹-10⁻⁴ s | a PiN's stored plasma |
| circuit (L/R, RC, a PWM period) | 10⁻⁹-10⁻³ s | a motor drive |

An explicit method (forward Euler) is stable only for steps below the
fastest scale, so a microsecond of reverse recovery would take 10⁹ steps.
The system is stiff. Implicit methods are stable for any step and let the
accuracy of the slow parts set the step.

## 7.2 BDF formulas

Simulatoriusz uses backward differentiation formulas: the derivative at the new
time is the slope of the polynomial through the new and the held levels.
On a variable step $`h`$, with $`\omega = h/h_\text{prev}`$:

```math
\text{BDF1:}\quad \left.\frac{\partial n}{\partial t}\right|_{t+h} \approx \frac{n(t+h) - n(t)}{h},
```

```math
\text{BDF2:}\quad \left.\frac{\partial n}{\partial t}\right|_{t+h} \approx \frac{1}{h}\left[\frac{1+2\omega}{1+\omega}\,n(t+h) - (1+\omega)\,n(t) + \frac{\omega^2}{1+\omega}\,n(t-h_\text{prev})\right].
```

(For $`\omega = 1`$ BDF2 is the familiar $`(3n_{k+1} - 4n_k + n_{k-1})/2h`$.)
Both are A-stable: a decaying mode decays in the numerical solution for any
step. BDF1 also damps the fastest modes completely (L-stable), which is why
it is used for the two steps after every corner of the input (a switching
edge), where BDF2 would ring. Everywhere else BDF2 gives second-order
accuracy. Section 26 measures the order on fixed steps: 0.99 for BDF1,
2.01 for BDF2.

**One time level is one steady-state solve** with a storage term in every
box: the continuity equation of node $`k`$ at $`t + h`$ becomes

```math
\sum_b A_{kb}\,J_{n,kb} = q\,V_k\left[\frac{a_0\,n_k + a_1\,n_k^{(0)} + a_2\,n_k^{(1)}}{h} + R_k - G_k\right],
```

with $`(a_0, a_1, a_2)`$ the BDF coefficients and $`n^{(0)}`$, $`n^{(1)}`$
the held levels. The storage term adds $`V_k a_0/h`$ to the diagonal,
which makes each level better conditioned than a steady state (a floating
region is anchored by its stored charge). The coupled Newton method solves
each level where it fits the mesh, the Gummel loop otherwise.

**Positivity.** BDF2 can ask for a negative density. Its history part,
$`-(a_1 n^{(0)} + a_2 n^{(1)})/a_0`$, is the density the node would have
with no flux and no recombination; for $`\omega = 1`$ it is
$`(4n^{(0)} - n^{(1)})/3`$, negative once the density fell more than
fourfold in the last step. Trace carriers do that: when a photodiode's
light goes off, the last electrons near the p⁺ side of the absorber fall by
orders of magnitude a step. No positive density satisfies that node's
equation, so Newton (its update keeps densities positive) stalls, or stops
on a state that is no solution, and the steps after it carry a false
current. So for a trace carrier (both held densities below $`10^{-4}`$ of
the local $`n + p + |N|`$) whose history part falls below 10 % of
$`n^{(0)}`$, that node's storage term moves to BDF1, which keeps a
decaying density positive - entirely below 5 %. The switch is a smooth
blend (also fading out between $`10^{-4}`$ and $`2\cdot10^{-4}`$), so
two runs a round-off apart stay a round-off apart: section 29's PiN
recovery solved as a netlist and with the built-in circuit agrees to
1.5e-9 (a hard switch flipped at different nodes on one compiler, and the
runs took different steps: 1e-4). Such carriers do not matter
to the step control (it holds every density to rtol of that scale), so the
step keeps its order, and the terminal currents still add up to zero
(within 1.1e-6 of the peak in section 26's reverse recovery; the limit
there is 1e-5). A density that matters and collapses as fast fails the
step, and the step control shortens it. Without this the light-pulse template's Newton failed
over 20 times after the light went off, and a core built by gcc 15 took
one wrong state there: a spike of amperes against 41 µA. With it none fail
(section 47), the run takes half the time, and the same pulse through a
50 Ω load (which used to glitch) gives 41.3 µA with a 3.5 ns rise.

**An avalanche in time (0.4).** Past the breakdown voltage a trace of carriers
multiplies as $`e^{st}`$ and grows over tens of e-folds, from the leakage to a
current that the circuit sees. A long implicit step is blind to that. The state
in which nothing has grown yet solves its equations just as well, and the
error estimate, which does not see a trace, accepts it: a 21 V diode on a
20 V/ns ramp used to reach 190 V. So with impact ionisation on, every accepted
level is asked for its growth rate $`s`$. It is the loss rate that, added to
both continuity equations, brings the avalanche gain
([11.4](11-extracting-numbers.md#114-breakdown)) back to 1. A step with
$`hs > 0.5`$ is taken again with $`0.35/s`$, until the avalanche carries a tenth
of the run's largest current. What is left is physics: the avalanche needs time
to build up, so a fast edge overshoots the breakdown voltage (*delayed
breakdown*). Section 53 ramps a bare diode at 50 V/ns and compares the
overshoot with a run in 20 ps steps: −0.3 %.

**Terminal currents in time** are the conduction current (chapter 5) plus
the displacement current, the time derivative of the electrode's charge:

```math
I_c = I_{\text{cond},c} + \frac{a_0\,Q_c + a_1\,Q_c^{(0)} + a_2\,Q_c^{(1)}}{h},
```

$`Q_c`$ from Gauss's law (the flux of $`\mathbf D`$ out of the electrode's
nodes). Because the same BDF formula serves the charges and the storage
terms, the currents of all terminals add up to zero at every step (section
26: within 1.1e-6 of the peak, median 3e-9). A gate's current in a
switching transient is entirely displacement current.

## 7.3 Step-size control

**The error estimate** (Milne's device). Before solving the new level, the
program extrapolates the held levels to $`t + h`$ by a polynomial (linear
for BDF1, quadratic for BDF2). The difference between the solved level
and that prediction is proportional to the local truncation error:

```math
\text{LTE} \approx \frac{K_\text{BDF}}{K_\text{BDF} + K_\text{pred}}\,\big(x_{\text{solved}} - x_{\text{pred}}\big),
```

with $`K`$ the error constants of the method and of the extrapolation for
the actual steps (Hairer and Wanner 1996). The error of a step is the
largest of three numbers: the volume-weighted RMS of the density errors,
each relative to the node's charge scale $`n + p + |N_D - N_A|`$; the RMS
of the potential errors over a voltage scale (which grows with the
voltages the run has seen); and a tenth of the largest single error. With
trap dynamics on, every trap occupancy adds its own error.

**The step.** A step is rejected when the error exceeds `rtol` (default
10⁻³) and retried shorter. After an accepted step the next follows from a
PI controller (Gustafsson 1994), which uses the last two error estimates
$`e_k`$, $`e_{k-1}`$ (in units of `rtol`) and the order $`p`$:

```math
h_{k+1} = h_k \cdot 0.9\; e_k^{-0.3/(p+1)} \left(\frac{e_{k-1}}{e_k}\right)^{0.4/(p+1)},
\qquad \text{clipped to } [0.5,\,2].
```

The second factor damps the grow-reject cycles of the simple rule
$`h \propto e^{-1/(p+1)}`$. A step never exceeds `dt_max` (by default a
40th of the source's period or a 200th of the run) and never steps over a
corner of the input: corners are hit exactly.

**Worked example: Kingston's storage time** (section 26). A long-base p⁺n
diode with lifetime $`\tau = 100`$ µs carries $`I_F`$ and is switched to a
reverse current $`I_R`$. The stored holes keep the junction forward-biased
for the storage time $`t_s`$, given by Kingston (1954):

```math
\operatorname{erf}\sqrt{t_s/\tau} = \frac{1}{1 + I_R/I_F}.
```

| $`I_R/I_F`$ (as run) | $`t_s`$ (closed form) | $`t_s`$ (simulated) | difference |
|---|---|---|---|
| 0.30 | 71.65 µs | 72.44 µs | +1.1 % |
| 1.01 | 22.58 µs | 22.83 µs | +1.1 % |
| 3.04 | 4.97 µs | 5.13 µs | +3.1 % |

Kingston's formula assumes low injection and a perfectly long base; the
remaining difference is of that order.

## 7.4 Circuits

**Built-in circuits.** One terminal can be driven by a voltage source
through a series $`R`$ and $`L`$, by a current source, and optionally
through a load capacitor with a resistor across it. In the Newton path the
circuit adds one unknown (the terminal voltage) and one equation, solved
together with the device.

**Netlists.** A SPICE-like netlist (R, L, C, voltage and current sources
with pulse, sine, step and piecewise-linear waves, compact diodes, switches,
controlled sources, a DC motor) is written in modified nodal analysis: the
node voltages and the currents of voltage sources and inductors are the
unknowns, each element adds its stamp to $`\mathbf A\mathbf x = \mathbf b`$,
and reactive elements use the same BDF formula as the device. At every
time level the circuit is reduced to its Norton equivalent at the device's
ports (up to four),

```math
\mathbf G\,\mathbf V + \mathbf I = \mathbf S,
```

where $`\mathbf V`$ are the port voltages and $`\mathbf I`$ the currents
into the device. The port voltages join the coupled Newton system as one
bordered column per port. Section 29 checks the netlist against the
built-in circuit (1e-9), the energy balance by Tellegen's theorem (the
power of all elements and the device sums to 1e-10 of the largest), and a
motor's steady speed (1e-11).

**The Lauritzen-Ma diode** (0.3.2). A plain compact diode has no reverse
recovery beyond its junction capacitance. The Lauritzen-Ma model (1991)
splits the stored charge into a junction part $`q_E`$ and a stored part
$`q_M`$ that must flow out before the junction can block:

```math
q_E(v) = I_s\,(\tau + T_M)\left(e^{v/nV_T} - 1\right),
\qquad
i = \frac{q_E - q_M}{T_M},
\qquad
\frac{dq_M}{dt} = i - \frac{q_M}{\tau},
```

with $`\tau`$ the carrier lifetime and $`T_M`$ the transit time. In a
steady state $`q_M = \tau i`$, so $`i = q_E/(\tau + T_M) = I_s(e^{v/nV_T} - 1)`$:
the same DC curve as a plain diode. (Lauritzen and Ma write
$`q_E = I_s\tau(e^{v/nV_T} - 1)`$; the factor $`\tau + T_M`$ keeps the DC
curve independent of $`T_M`$.) In the netlist the model has an internal
node $`u = q_M/T_M`$ (in amperes). The `lm_fit` tool recovers $`\tau`$ and
$`T_M`$ from a simulated recovery (section 44: back to the known values),
so a full device simulation of a PiN diode can be turned into a compact
model for circuit runs. The double-pulse template with the fitted diode
gives $`E_\text{on}`$ = 7.05 µJ and a peak of 34.7 A, against 7.53 µJ and
40.7 A with a plain diode.

## 7.5 Stabilized cycles

With a periodic source the answer wanted is usually the periodic state.
**Stabilized cycles** run cycle after cycle until a cycle repeats the one
before: the end-of-cycle state (every contact's current and charge, the
terminal and load voltages, the stored electron and hole charge) must
match the start within the tolerance, and so must the estimated remaining
distance. When the changes shrink geometrically with ratio $`\rho`$, a
last change $`d`$ leaves a distance of about $`d\,\rho/(1-\rho)`$.

A smoothing capacitor makes this slow: it charges by a small fraction per
cycle. Its cycle-end voltages then approach the limit geometrically, and
Aitken's $`\Delta^2`$ extrapolation jumps to it:

```math
V_\infty \approx V_k - \frac{(V_k - V_{k-1})^2}{V_k - 2V_{k-1} + V_{k-2}},
```

applied once four cycle ends since the last jump shrink consistently (ratios
between 0.3 and 0.999 that agree within $`(1 - r)/4`$); the cycles after
the jump verify it. Sections 26 and 31: a slow mode with $`\tau`$ = 5
periods is found in 7 cycles instead of 46, a PWM motor drive's mean
current to 2e-5 in 11 cycles instead of 76.

## 7.6 Small-signal AC

At a steady state $`\mathbf x_0`$, apply a small sinusoidal voltage
$`\delta V e^{j\omega t}`$ to one terminal. The state responds as
$`\delta\mathbf x\,e^{j\omega t}`$, and linearising the transient equations
$`\mathbf F(\mathbf x) + \mathbf C\,\dot{\mathbf x} = 0`$ gives

```math
\left(\mathbf J + j\omega\,\mathbf C\right)\delta\mathbf x = -\frac{\partial\mathbf F}{\partial V}\,\delta V,
```

with $`\mathbf J`$ the steady-state Jacobian and $`\mathbf C`$ the storage
matrix (the derivatives of the stored charges). This is the sinusoidal
steady-state analysis of Laux (1985). It is exact to first order at every
frequency, unlike a quasi-static capacitance, which assumes the carriers
follow the signal at once.

* **The lagged terms** that the Newton iteration evaluates from the last
  state (field-dependent mobility, tunnelling, the metal contacts,
  avalanche) are put into $`\mathbf J`$ exactly, as a sparse matrix of
  finite differences with coloured columns. So at $`\omega \to 0`$ the
  admittance equals the DC conductance (section 38: 1e-4).
* **The solve.** The complex system (six real unknowns per node) is
  solved by GMRES, preconditioned by complex LU factors from the program's
  own sparse solver; one factorisation serves several frequencies.
* **The output.** The terminal currents for a signal on each port give
  the admittance matrix $`\mathbf Y(\omega)`$. From it: capacitances
  $`C = \operatorname{Im}Y/\omega`$, $`f_T`$ where the current gain
  $`|h_{21}| = |Y_{21}/Y_{11}|`$ falls to 1, and $`f_\text{max}`$ where
  Mason's unilateral gain
  ```math
  U = \frac{|Y_{21} - Y_{12}|^2}{4\left(\operatorname{Re}Y_{11}\operatorname{Re}Y_{22} - \operatorname{Re}Y_{12}\operatorname{Re}Y_{21}\right)}
  ```
  falls to 1.

**Worked example: a long diode's admittance.** For a long p⁺n diode in
forward bias, the minority-carrier diffusion equation with
$`e^{j\omega t}`$ gives

```math
Y(\omega) = G_0\sqrt{1 + j\omega\tau},
```

with $`G_0 = dI/dV`$ the DC conductance. For $`\omega\tau \ll 1`$,
$`Y \approx G_0 + j\omega\,G_0\tau/2`$: the diffusion capacitance
$`C_d = G_0\tau/2`$. At $`\omega\tau = 1`$, $`Y/G_0 = 1.099 + 0.455j`$:
the conductance has risen by 10 % and the capacitance has fallen to
$`0.455\,G_0\tau`$, 91 % of its low-frequency value, because the stored
holes far from the junction no longer follow the signal. Section 38
checks $`\operatorname{Re}Y`$ against this (with the $`\coth`$ of a
finite base) within 1 %.

**Other checks in section 38.** A MOS capacitor at 1 MHz: in inversion the
minority carriers cannot follow, so $`C`$ falls to $`C_\text{ox}`$ in
series with $`\varepsilon/W_\text{max}`$ (within 3 %), while at low
frequency it rises back towards $`C_\text{ox}`$. An NMOS: $`f_T`$ within
25 % of the quasi-static estimate $`g_m/(2\pi C_{gg})`$. A deep level: the
peak of $`G_p/\omega`$ at $`\omega = 2.00\,e_n`$, the trap's emission rate,
as admittance spectroscopy predicts.

## Where it is

| | |
|---|---|
| BDF storage terms (BDF1 where BDF2 would ask for a negative density), displacement current | `tr_hist`, `tr_store`, `contact_charges`, `tr_displacement`, `api3_tr_*` (the growth rate: `api3_tr_growth`) (`semiconductor_3d.c`) |
| time loop, error control, PI controller | `run_transient`, `run_netlist` (`main.py`) |
| netlists, MNA, Lauritzen-Ma | `parse_netlist`, `_NL` (`lm_qe`, `diode`), `lm_fit`, `tr_lm_tail` (`main.py`) |
| stabilized cycles | `run_transient(steady=...)`, `_geo_ratio` (`main.py`) |
| small-signal AC | `api3_ac`, `api3_ac_field` (core), `cap_matrix_ac` (`main.py`) |

## Checked by

Sections 26 (transients: order, Kirchhoff, Kingston, stabilized cycles),
29-31 (netlists, gate drivers, stabilized cycles of a netlist), 36 (trap
dynamics in time), 38 (small-signal AC), 44 (the Lauritzen-Ma fit and
the soft and snappy PiN templates), 47 (the photodiode light pulse:
photocurrent, rise, no false spike, no failed Newton solves) and 53 (an
avalanche in time).
