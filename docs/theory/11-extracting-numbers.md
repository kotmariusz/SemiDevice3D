# 11. Extracting numbers from solutions

[Theory guide](README.md) · previous: [10. Memory and tunnel devices](10-memory-and-tunnel-devices.md) · next: [12. How it is checked](12-validation.md)

A solution is a potential and two quasi-Fermi levels at every node; a
sweep is a list of terminal currents. A designer wants a threshold
voltage, a swing, a breakdown voltage, a recovery time. This chapter gives
the rule behind every number the program reports, and the textbook
relation it can be compared with. The exact options and where each number
appears in the GUI are in the [manual](../MANUAL.md); the table in
[PHYSICS.md](../PHYSICS.md#6-numbers-from-a-solution) is the summary.

## 11.1 What a node gives directly

| quantity | from |
|---|---|
| $`E_c`$, $`E_v`$ | $`-q\psi`$ plus the band parameters of the node ([1.8](01-bands-and-statistics.md#18-what-the-solver-sees)) |
| $`n`$, $`p`$ | the node's statistics at $`\psi`$, $`\varphi_n`$, $`\varphi_p`$ |
| electric field | $`-\nabla\psi`$, differenced only between nodes of one material (one-sided at a material boundary), so an oxide keeps its own field |
| current density | the edge fluxes averaged per node ([5.7](05-discretisation.md#57-terminal-currents)) |
| recombination, generation | the models of chapter 3 at the node |

**Units.** A simulation is usually one cell of a device: a slice of a
MOSFET's width, one cell of a power device. Currents are reported per
simulated cell, per area (A/cm²) for devices with a contact area, or per
width (µA/µm) for MOSFETs; "× cells per die" scales a power device's cell
to the die.

## 11.2 MOSFET numbers

**Threshold voltage** (Ortiz-Conde et al. 2002). Three methods:

* **Maximum-$`g_m`$ linear extrapolation** (the default for a linear-region
  transfer curve, $`|V_{DS}| \le 0.1`$ V). In the linear region
  $`I_D = \mu C_{ox}(W/L)(V_{GS} - V_{th} - V_{DS}/2)V_{DS}`$, a straight line
  in $`V_{GS}`$. The tangent at the point of maximum $`g_m = dI_D/dV_{GS}`$
  crosses zero at $`V_{th} + V_{DS}/2`$:
  ```math
  V_{th} = V_{GS}^* - \frac{I_D^*}{g_m^*} - \frac{V_{DS}}{2}.
  ```
* **Saturation** ($`|V_{DS}| > 0.1`$ V): $`I_D \propto (V_{GS} - V_{th})^2`$,
  so $`\sqrt{I_D}`$ is the straight line, and its tangent at the steepest
  point crosses zero at $`V_{th}`$.
* **Constant current**: the gate voltage at which $`I_D`$ reaches
  100 nA·W/L, interpolated in $`\log I_D`$. This is what a fab measures;
  it is the method for DIBL and for the memory cells.

The methods differ by tens of millivolts on the same curve (the nanosheet
stack: 0.27 V by maximum $`g_m`$, 0.31 V at 100 nA·W/L). Compare numbers
only within one method.

**Subthreshold swing.** Below threshold $`I_D \propto e^{qV_{GS}/mkT}`$
with $`m = 1 + C_\text{dep}/C_{ox}`$, so

```math
S = \frac{dV_{GS}}{d\log_{10}I_D} = \ln 10\,\frac{kT}{q}\left(1 + \frac{C_\text{dep}}{C_{ox}}\right) \ge 59.6\ \text{mV/dec at 300 K}.
```

The program reports the steepest straight line of $`\log_{10}|I_D|`$ over at
least one decade of consecutive points, all below 1 % of the largest
current and above 10 times the resolution floor (so a noisy pair near
the floor cannot fake a steep slope). The tunnel FET of
[10.6](10-memory-and-tunnel-devices.md#106-the-tunnel-fet) goes below
60 mV/dec by a different mechanism.

**DIBL.** The constant-current threshold at low and high drain voltage:

```math
\text{DIBL} = -\frac{V_{th}(V_{DS,\text{high}}) - V_{th}(V_{DS,\text{low}})}{V_{DS,\text{high}} - V_{DS,\text{low}}}\quad(\text{mV/V}).
```

**On and off current** are the transfer curve's ends; $`R_\text{DS(on)}`$ is
1/slope of the output curve near $`V_{DS} = 0`$, and
$`R_\text{on,sp}`$ is that times the cell's area (mΩ·cm²), the figure of
merit of a power device against its blocking voltage.

**Example: the 65 nm templates.** NMOS: 517 µA/µm on, 1.2 nA/µm off,
$`V_{th}`$ 0.37 V, SS 86 mV/dec, DIBL 51 mV/V; PMOS: 356 µA/µm,
24 nA/µm, $`|V_{th}|`$ 0.25 V, DIBL 72 mV/V. Without the halo the NMOS
threshold falls to 0.04 V and its off-current to 41 µA/µm: the halo is what
holds the short channel off.

## 11.3 Diodes and bipolar transistors

**Ideality factor and saturation current.** For $`I = I_0(e^{qV/nkT} - 1)`$,
a straight line of $`\ln I`$ against $`V`$ in forward bias:

```math
n = \frac{1}{V_T}\,\frac{dV}{d\ln I},
\qquad
I_0 = I\,e^{-qV/nkT}.
```

$`n = 1`$ for diffusion current, 2 for recombination in the depletion
region, and above 1 again at high injection or with series resistance. The
fit range matters and is reported with the number. The `PIN Diode`
template gives 1.00 and $`J_0`$ = 3.5·10⁻¹¹ A/cm² over 0.5-0.65 V.

**Bipolar numbers.** Current gain $`\beta = I_C/I_B`$ from a Gummel plot,
the Early voltage $`V_A`$ from the output curves' slope extrapolated to
$`I_C = 0`$, and $`f_T`$ (11.6). Section 17 checks $`V_A`$, $`f_T`$ and
$`\beta`$ extraction against curves with known values (within 0.03 %).

## 11.4 Breakdown

**From a sweep** (`avalanche_bv`). With impact ionisation on, the current
runs away at breakdown. The rules, tried in order:

1. **A stated leakage.** If the user gives a current density, BV is where
   the current reaches it (the data-sheet way), interpolated in
   $`\log J`$.
2. **A traced knee.** After a knee traced by a current drive
   ([6.5](06-solvers.md#65-sweeps-and-the-avalanche-knee)): where the
   traced current reaches 100 times the last voltage-driven point's (a
   multiplication of 100; within a fraction of a volt of the vertical
   asymptote). A knee with snapback gives its trigger voltage.
3. **The solver stops after multiplication starts.** Since
   $`J \propto M = 1/(1 - I_\text{ion})`$ and $`I_\text{ion}`$ grows smoothly
   with $`V`$, $`1/J`$ falls almost linearly to zero at BV; the last two
   converged points are extrapolated.
4. **A tenfold jump** between neighbouring converged points (a series
   resistance can keep the solver converging past breakdown).

**From one solution** (0.3.1). Without sweeping, the program follows the
field line through the peak field, integrates the ionisation along it
([3.5](03-generation-and-recombination.md#35-impact-ionisation-avalanche))
and scales the line like the depletion layer of an abrupt junction: a
voltage $`k^2`$ times larger stretches the layer by $`k`$ and raises the
field by $`k`$, $`E(x) \to k\,E(x/k)`$. BV is $`k^2`$ times the line's
present potential drop, with $`k`$ chosen so the ionisation integral
reaches one. Section 42: 19.7 V from a single solution of a junction
whose swept breakdown is 20.8 V. It is an estimate for exploring designs,
not a replacement for the sweep.

**From the avalanche gain (0.4).** The breakdown voltage can be found without
a sweep, and without resolving any current. At a given potential the
avalanche is linear: the pairs generated at some rate $`g(\mathbf r)`$ drift
apart and on their way out make others, $`g' = Kg`$. The steady state
$`g = g_\text{leak} + Kg`$ exists as long as the largest eigenvalue of $`K`$
is below 1. That eigenvalue is the **gain**, the number of pairs that one pair
makes before it has left; the leakage is multiplied by
$`1/(1 - \text{gain})`$. In one dimension gain = 1 is the ionisation integral
reaching 1; $`K`$ is the same thing in three. The tool (Analysis → *Breakdown
and ruggedness*, agent `bv`) solves the device with the avalanche off, where a
state exists at every voltage, and looks for gain = 1. Three abrupt junctions
at 1e16 agree with the integral over the depletion approximation's field:

| junction, 1e16 cm⁻³ | BV from the gain | against the integral |
|---|---|---|
| Si | 51.7 V | +0.06 % |
| 4H-SiC | 1951 V | +0.01 % |
| GaN | 2129 V | +0.01 % |

A thousand times the leakage changes the Si value by 0.001 %, since the
leakage does not enter the condition.

**The loop gain and an open base.** The potential does not stand still when
the avalanche's carriers collect where they cannot leave. Holes that collect in
an open p base open the emitter junction, and the electrons it injects ionise
again. Each electron that enters the collector junction makes $`M - 1`$
pairs; their holes flow into the base and bring back $`\beta`$ electrons each.
The loop runs away when

```math
(M - 1)\,\beta = 1,
```

long before the junction's own breakdown, where $`M \to \infty`$. The tool
therefore computes the eigenvalue a second time through the coupled system,
with the potential free to answer, and takes the lower voltage.
The NPN template: 12.7 V with the base open, 35.0 V with it shorted to the
emitter and 55.5 V for the collector junction alone. A sweep runs away a
little earlier (12.2 V), as the gain is taken at the leakage without
avalanche and $`\beta`$ grows with the current. Section 52 computes $`M`$ and
$`\beta`$ in separate solves and finds $`(M_n - 1)\,\beta`$ = 0.84 at
12.7 V (4 % in voltage for each 20 %).

**Edge terminations: field plates and RESURF (0.3.3).** A real junction
ends somewhere, and its end usually breaks first. A planar junction
diffused through an oxide window curves at its edge, with a radius about
its depth, and the field there is higher than in the plane part at the
same voltage. A **field plate**, a metal on the anode's net run out over
the field oxide, pulls the depletion layer out sideways under it: the
voltage between the plate and the silicon below is shared by the oxide
and the depleted silicon, so the surface potential falls in two steps,
one at the junction's edge and one under the plate's end, and the peak
field splits between them. The oxide under the plate's end must be thick
enough that the field there stays below the oxide's strength and the
silicon's critical field. *Field plate: planar p+n junction edge*: on
1e16 the parallel-plane junction breaks at about 52 V (51.8 V in section
48), the edge without a plate at 39.9 V (77 %), and with a 3 µm plate
over 400 nm of oxide at 44.8 V (86 %).

In a lateral device the drift region lies on a junction with the
substrate. If its dose $`Q = N_D t`$ is small, the substrate junction
depletes the whole drift from below before the lateral field reaches the
critical field, and the voltage then spreads along the drift: the
**reduced surface field**, RESURF (Appels and Vaes 1979). Depleting the
drift from one side takes a field $`qQ/\varepsilon_\text{Si}`$ at the
junction below it, and that field adds to the lateral one:

```math
\frac{qQ}{\varepsilon_\text{Si}} = 1.5\times10^5\ \text{V/cm at}\ Q = 10^{12}\ \text{cm}^{-2},
```

about half the critical field of lightly doped silicon (3e5 V/cm), which
leaves the other half to the lateral field. That is the RESURF dose,
about 1e12 cm⁻² (Ludikhuize 2000). At twice the dose the vertical field
alone reaches the critical field: the drift no longer depletes, and the
field piles up at the field oxide's edge where the gate ends. A gate run
on over the oxide as a field plate depletes the drift from above as
well. *Field plate: LDMOS drain extension (off-state)*: at twice the
RESURF dose (2.1e12 cm⁻², a drift of 1.4e16 by 1.5 µm), 56.4 V without the
plate, breaking at the oxide's source-side edge, and 130.8 V with the gate
run on 3 µm over the oxide. At the RESURF dose (7e15, about 1.05e12 cm⁻²),
153 V without the plate and 136 V with it: there the drift depletes on
its own, and the plate only adds a field peak at its own end. A plate pays
where the drift's dose is above RESURF; at or below it, it costs voltage.

These BVs come from the templates' traced sweeps (about 4 min for the
LDMOS), not from `validate.py`: a plate's effect shows only near
breakdown (section 9 solves the templates at their default bias).

**Field plates on a GaN HEMT (0.4).** A GaN HEMT that is switched off
depletes its electron gas from the gate's drain-side edge. With nothing
to spread it, the field piles up in the few tens of nanometres beside the gate:
*Field plate: 650 V GaN HEMT (off-state)* breaks down at 237 V without
plates. A plate over the nitride works as a second gate with a thicker
insulator: the gas below it empties at its own, higher pinch-off voltage, and
the field gets a second peak at the plate's end. With a gate plate alone the
template reaches 887 V, with a second plate on the source's net 882 V: the
source plate does not add voltage here, it shields the gate from the drain (a
smaller $`C_{GD}`$). The buffer below holds because carbon
compensates it; in the template that is a typed number, not a trap that charges
with time. Section 52 computes both voltages from the gain.

**Critical field of each node.** A semiconductor node's critical field is
the peak field of a one-sided abrupt junction on its doping at breakdown
(where the ionisation integral reaches one); an insulator's is its
dielectric strength, $`E_\text{bd} = 29.9\,k^{-0.65}`$ MV/cm (McPherson
et al. 2003): 12.3 MV/cm for SiO₂ ($`k`$ = 3.9), 8.1 for Si₃N₄, 7.2 for
Al₂O₃, 4.0 for HfO₂. The Fields view shows the field as a fraction of the
critical field, which points at the place that will break first.

## 11.5 Capacitances

**Quasi-static** (`cap_matrix`). The charge of each electrode is the flux
of $`\mathbf D`$ out of it (Gauss's law). Two solves at $`V_j \pm \delta V`$
give

```math
C_{ij} = -\frac{\partial Q_i}{\partial V_j}\ (i \ne j),
\qquad
C_{ii} = \frac{\partial Q_i}{\partial V_i},
```

a matrix whose rows sum to zero (charge conservation) and which is
symmetric for a reciprocal device in equilibrium. Both are reported as
checks on the extraction. "Quasi-static" means the carriers follow the
voltage at once: right for a junction and a MOS capacitor at low
frequency, wrong for an inversion layer at 1 MHz.

**At a frequency**: $`C = \operatorname{Im}Y/\omega`$ from small-signal AC
([7.6](07-time-circuits-ac.md#76-small-signal-ac)). The MOS C-V curve is the
classic example: the quasi-static curve returns to $`C_{ox}`$ in inversion,
the 1 MHz curve stays at $`C_{min}`$.

**Junction capacitance check** (section 19): $`C_j = \varepsilon A/W`$
with the depletion width of [chapter 12](12-validation.md), 0-10 V.

## 11.6 Frequency figures

**$`f_T`$** is where the short-circuit current gain falls to one. From AC:
$`|h_{21}(f_T)| = |Y_{21}/Y_{11}| = 1`$. Quasi-statically,
$`f_T = g_m/(2\pi C_\text{in})`$, with $`C_\text{in}`$ the input capacitance
from the stored charge ($`C_{gg}`$ for a MOSFET, $`dQ/dV_{BE}`$ for a BJT).
Section 38 finds the two within 25 % for an NMOS (the quasi-static estimate
ignores the channel's transit delay).

**$`f_\text{max}`$** is where Mason's unilateral gain $`U`$ falls to one
([7.6](07-time-circuits-ac.md#76-small-signal-ac)).

**Johnson's figure** (Johnson 1965). For a BJT the product
$`f_T \cdot BV_{CEO}`$ is bounded by about $`E_c v_s/2\pi`$: with
$`E_c`$ ≈ 3·10⁵ V/cm and $`v_s`$ = 10⁷ cm/s, about 480 GHz·V for silicon.
The BJT design grid compares its cells with it (section 28): every cell
stays below.

## 11.7 Switching and recovery

**Reverse recovery** (IEC 60747-2). A diode switched from forward current
to reverse voltage:

| number | definition |
|---|---|
| $`I_\text{RM}`$ | the peak reverse current |
| $`t_a`$ | from the current's zero crossing to $`I_\text{RM}`$ |
| $`t_b`$ | from $`I_\text{RM}`$ to where the line through 90 % and 25 % of $`I_\text{RM}`$ (on the way back) reaches zero |
| $`t_{rr}`$ | $`t_a + t_b`$ |
| $`Q_{rr}`$ | the charge of the reverse current over $`t_{rr}`$ |
| softness $`S`$ | $`t_b/t_a`$: above 1 soft, below 1 snappy (voltage overshoot, ringing) |

The two PiN templates show the difference: the 40 µm drift region is
snappy ($`S`$ = 0.68, $`I_\text{RM}`$ = −22 A, $`t_{rr}`$ = 257 ns), the
100 µm one soft ($`S`$ = 2.6, −20 A, 516 ns): a thicker drift region keeps
more plasma at the end of the sweep-out to carry the tail.

**Switching energy.** $`E = \int V I\,dt`$ over the turn-on or turn-off
window, per event; with a periodic source the mean power $`E/T`$ over the
last period. In the double-pulse templates, $`E_\text{on}`$ includes the
freewheeling diode's recovery current, which the MOSFET has to carry.

**Rectification.** $`\eta = (Q_f - Q_r)/(Q_f + Q_r)`$, with $`Q_f`$ and
$`Q_r`$ the forward and reverse charges over a period of a sine source: 1
for an ideal rectifier, 0 when the reverse half-wave conducts as much as
the forward one, lower than 1 when the stored charge flows back (section 26: 1.000, 0.895 and 0.270 at 1 kHz,
100 kHz and 1 MHz for the PiN rectifier).

## 11.8 Light and memory

The solar-cell numbers ($`J_\text{sc}`$, $`V_\text{oc}`$, fill factor,
efficiency), the photodiode's responsivity and pulse times are in
[8.1](08-light-and-heat.md#81-optical-generation); the memory window, the
coupling ratio, the ISPP slope, retention and the SRAM margins in
[chapter 10](10-memory-and-tunnel-devices.md).

## Where it is

| | |
|---|---|
| threshold, swing | `threshold_voltage`, `subthreshold_swing`, `vth_constant_current` (`main.py`) |
| sweep numbers | `cmp_metrics` |
| breakdown | `avalanche_bv`; the field-line estimate in the Results tab; from the gain: `api3_calc_ii_gain`, `api3_calc_ii_loop`, agent `bv` |
| field plates | `con_box(..., net=...)` (a metal on a contact's net), the templates `_fp_diode`, `_fp_ldmos` |
| capacitances | `cap_matrix`, `cap_matrix_ac` |
| transients: recovery, energy, rectification, light pulse | `tr_metrics`, `tr_rectifier`, `tr_light_pulse` |
| bipolar grid, solar cell | `bjt_metrics`, `solar_metrics` |
| agent | `semiagent.py assess` ([AGENT](../AGENT.md)) |

## Checked by

Sections 17 (BV, $`V_A`$, $`f_T`$, $`\beta`$), 18 (ideality factor, $`n_i`$,
$`V_\text{bi}`$), 19 (junction and MOS capacitance, oxide field,
$`R_\text{DS(on)}`$), 26 (rectification), 28 (the BJT grid), 34 (solar cell),
38 (AC), 42 (fields and the one-solution breakdown estimate), 44
(recovery and the Lauritzen-Ma fit) and 52 (breakdown from the gain, the
open base, the GaN HEMT's plates).
