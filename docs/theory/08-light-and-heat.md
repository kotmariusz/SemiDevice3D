# 8. Light and heat

[Theory guide](README.md) · previous: [7. Time, circuits and AC](07-time-circuits-ac.md) · next: [9. Process, strain, hot carriers and variability](09-process-strain-hot-carriers.md)

Two sources of energy that are not a terminal voltage: photons that make
electron-hole pairs, and the heat a current leaves behind. Both enter the
equations of chapters 1-3 through a term that the rest of the program
already handles: light as a generation rate in the continuity equations,
heat as the lattice temperature in every material parameter.

## 8.1 Optical generation

**The model** (`semioptics.py`). Light enters through one face of the
domain and travels straight along that axis. A fraction $`R`$ is reflected
at the front; contacts on the lit face shade what lies under them (unless
the light is set to pass them); insulators are transparent. In a
semiconductor the photon flux of wavelength $`\lambda`$ falls by
Beer-Lambert,

```math
\Phi(\lambda, d) = (1 - R)\,\Phi_0(\lambda)\,e^{-\int_0^d \alpha(\lambda, x)\,dx},
```

and every absorbed photon makes one electron-hole pair:

```math
G(d) = \sum_\lambda \alpha(\lambda)\,\Phi(\lambda, d).
```

Not included: free-carrier absorption, multiple reflections and
interference (no thin-film optics), photon recycling.

**Exact on any mesh.** Evaluating $`\alpha\Phi`$ at the nodes would lose
photons on a coarse mesh where $`\alpha h \gtrsim 1`$ (blue light in silicon
is absorbed within 0.1 µm). Instead, each node's generation is the number
of photons absorbed inside its control length divided by that length:

```math
G_k = \frac{1}{\ell_k}\sum_\lambda \Phi_\lambda\left(e^{-\tau_{k-1/2}} - e^{-\tau_{k+1/2}}\right),
\qquad
\tau_{k\pm1/2} = \text{optical depth at the box faces}.
```

The generation then adds up to the photons the semiconductor absorbs,
exactly (section 34: 1e-9).

**Data.** Absorption tables at 300 K for Si (Green 2008, 250-1450 nm),
GaAs (Aspnes et al. 1986 and Papatryfonos et al. 2021 at the band edge) and
Ge (Nunley et al. 2016), interpolated in $`\log\alpha`$; $`\alpha = 0`$
beyond the band edge. The spectrum is monochromatic (a wavelength and a
power) or AM1.5G (ASTM G173-03, 10 nm bins from 280 to 2000 nm, scaled in
suns). Other semiconductors have no absorption data here and stay dark.

**Worked example: a p-i-n photodiode** (section 34). 10 µm of intrinsic
silicon between thin p⁺ and n⁺ layers, at −5 V, lit with 10 W/m² at
600 nm. Silicon's $`\alpha`$ at 600 nm is 4175 cm⁻¹ ($`1/\alpha = 2.40`$ µm).

* Photon flux: $`\Phi_0 = P\lambda/hc = 10 \times 600\text{e-}9/(6.626\text{e-}34 \times 3.00\text{e}8) = 3.02\times10^{19}`$ m⁻² s⁻¹.
* Absorbed in 10.2 µm: $`1 - e^{-10.2/2.40} = 98.6`$ %.
* Ideal photocurrent: $`q\Phi_0 \times 0.986 = 0.477`$ mA/cm², a
  responsivity of $`0.477/1.0 = 0.48`$ A/W (the ideal $`\lambda/1240`$ nm
  gives 0.484 A/W at full absorption).
* Simulated: 0.4668 mA/cm². The difference to the 0.4766 mA/cm² of pairs
  made is the pairs made in the 100 nm p⁺ and n⁺ layers that recombine at
  the contacts; the check computes the collection of those layers in
  closed form and agrees to −0.05 %.

A 1 ns light pulse on the same diode gives a collected charge equal to the
steady photocurrent times the pulse (within 0.2 %), with rise and fall times of
about 150 ps, set by the holes' transit across 10 µm at their saturation
velocity (10 µm / 8.4·10⁶ cm/s = 119 ps).

**Worked example: a silicon solar cell** (section 34). 200 µm of p-type
silicon (10¹⁶ cm⁻³), a 300 nm n⁺ emitter, a 1 µm p⁺ back-surface field,
long lifetime, AM1.5G at 1 sun with no reflection or shading:

| quantity | simulated | closed form |
|---|---|---|
| pairs generated (as a current) | 38.04 mA/cm² | |
| $`J_\text{sc}`$ | 35.42 mA/cm² | 35.60 (the layers' collection), −0.5 % |
| $`V_\text{oc}`$ | 0.6111 V | $`nV_T\ln(J_\text{sc}/J_0 + 1)`$ = 0.6122 V with $`n = 1.019`$, $`J_0 = 2.9\cdot10^{-12}`$ A/cm² from the dark curve |
| fill factor | 0.829 | Green's $`(v_\text{oc} - \ln(v_\text{oc} + 0.72))/(v_\text{oc} + 1)`$ = 0.827 |
| efficiency | 17.95 % | |

Most of the 2.6 mA/cm² between the pairs made and $`J_\text{sc}`$ is
lost in the heavily doped emitter, which absorbs the blue part of the
spectrum and where Auger recombination keeps the lifetime short (36 ns at
10¹⁹ cm⁻³, [3.2](03-generation-and-recombination.md#32-auger-recombination)).

**Light in time.** A transient can take a second waveform for the light
level (0 dark ... 1 the device's light settings). Each step solves at the
light level at its end, and the waveform's corners are corners of the run
(chapter 7), so a pulse edge is hit exactly. The template
`Transient: photodiode light pulse (BPW34 class)` shows one.

## 8.2 Self-heating

**The heat equation.** After a bias point the lattice temperature solves,
on the same mesh by the same box method,

```math
-\nabla\cdot\big(\kappa(T)\,\nabla T\big) = H,
\qquad
\kappa(T) = \kappa_{300}\left(\frac{T}{300\ \text{K}}\right)^{-\alpha},
```

with heat leaving through the contacts named as heat sinks (a thermal
resistance per area $`R_\text{th}`$ to the ambient, or held at it) and every
other boundary adiabatic. The conductivities:

| material | $`\kappa_{300}`$ (W/m·K) | $`\alpha`$ |
|---|---|---|
| Si | 148 | 1.30 |
| Ge | 60 | 1.25 |
| GaAs | 55 | 1.25 |
| InP | 68 | 1.40 |
| 4H-SiC | 370 (c axis) | 1.50 |
| GaN | 130 | 1.40 |
| AlGaAs (0.3), AlGaN (0.25) | 11, 20 | 0 |
| SiO₂, Al₂O₃, HfO₂, Si₃N₄ (films) | 1.4, 1.8, 1.0, 3.0 | 0 |
| metal | 237 | 0 |

The $`\kappa(T)`$ makes the equation nonlinear; it is solved by Picard
iterations (freeze $`\kappa`$, solve the linear problem by conjugate
gradients, update $`\kappa`$, repeat).

**The heat source** (Wachutka 1990, without the Peltier and Thomson
terms). The Joule heat of each edge is its current times the drop of the
quasi-Fermi potential along it, and every node adds the heat released by
recombination:

```math
H = \sum_\text{edges}\left[I_n\,(\varphi_{n,a} - \varphi_{n,b}) + I_p\,(\varphi_{p,a} - \varphi_{p,b})\right]
\;+\; \sum_k q\,U_k V_k\,(\varphi_{p,k} - \varphi_{n,k}),
```

each edge's heat split equally between its two nodes. Why the quasi-Fermi
potentials and not $`\mathbf J\cdot\mathbf E`$? Because $`\mathbf J\cdot\mathbf E`$
counts the work of the built-in field, which in equilibrium is balanced by
diffusion and heats nothing. With quasi-Fermi potentials, summation by
parts gives the identity

```math
\sum H = \sum_c V_c\,I_c,
```

the electrical power the terminals deliver. Every watt in is a watt of
heat, to round-off (section 40: 1e-9 for a diode and an NMOS).

**Worked example: a die and its thermal resistance.** A silicon die
300 µm thick, 1 mm² in area, heated on top and held at $`T_0`$ underneath:
$`R_\text{th} = t/(\kappa A) = 3\times10^{-4}/(148 \times 10^{-6}) = 2.0`$ K/W
with constant $`\kappa`$. With $`\kappa(T)`$ the Kirchhoff transform

```math
\theta = \frac{1}{\kappa_0}\int_{T_0}^{T}\kappa(T')\,dT'
\quad\Rightarrow\quad
T = T_0\left[1 + (1 - \alpha)\,\frac{\theta}{T_0}\right]^{1/(1-\alpha)}
```

turns the nonlinear problem into the linear one for $`\theta`$. If the
linear solution says 100 K of rise ($`\theta = 100`$ K at $`T_0 = 300`$ K),
silicon's $`\alpha = 1.3`$ gives $`T = 300 \times 0.9^{-3.33} = 426`$ K: a
rise of 126 K, 26 % more, because hot silicon conducts heat worse. Section
40 checks this against the transform (3e-6), the parabola of a uniformly
heated bar (2e-11), a slab's and a heat sink's $`R_\text{th}`$ (exact,
1e-6) and $`\kappa \to \infty`$ (isothermal).

**Electro-thermal feedback (phase 1, lumped).** The device is solved again
at $`T_\text{amb} + \overline{\Delta T}`$, the power-weighted mean rise of
the heat map, and the loop repeats until that temperature moves by less
than 0.05 K. Every material parameter (mobility, $`n_i`$, lifetimes,
ionisation coefficients) then sees the heated temperature. The program
tracks the thermal loop gain $`k = dT_\text{out}/dT_\text{in}`$:

* $`0 < k < 1`$: a stable heated point (the current rises with temperature,
  but not enough to run away);
* $`k < 0`$: the current falls as the device heats (a MOSFET above its
  temperature-compensation point); the iteration would swing, so it takes
  the secant step $`(T_\text{out} - T_\text{in})/(1 - k)`$;
* $`k \ge 1`$ (three growing rises in a row, or past $`T_\text{amb}`$ +
  600 K): thermal runaway, reported as such.

Section 40: the heated drain current equals the isothermal current at the
final device temperature (1e-6), as it must for a lumped model. The
lumped loop gives every electrical model one temperature; 0.3.4 puts the
map itself into the models and steps it in time (8.3).

## 8.3 The temperature map in the models, and in time (0.3.4)

**Each node at its own temperature.** The models of a material depend on
$`T`$ through many parameters at once (band gap, $`N_c`$, $`N_v`$, $`n_i`$,
mobility, saturation velocity, ionisation, lifetimes). Rather than
differentiate them all, every semiconductor node takes a copy of its
material evaluated at its own temperature, rounded to 0.05 K: a *thermal
bin*. A step of 0.25 K moved $`n_i^2`$ of silicon (which sets the
recombination) by about 4 % at once, and the time steps shrank fivefold to
follow those jumps; at 0.05 K they are 0.8 %. The copies (16 384 at most) are made as the map needs them.

**An edge between two temperatures.** The Scharfetter-Gummel flux between
nodes $`a`$ and $`b`$ at different temperatures uses the edge's mean
inverse thermal voltage $`1/V_{T,e} = (1/V_{T,a} + 1/V_{T,b})/2`$ and adds
to each node's normalised potential the term that the change of $`1/V_T`$
along the edge makes of its chemical part,

```math
u_a = \frac{\psi_a}{V_{T,e}} - \tfrac12\,\Delta\!\left(\frac1{V_T}\right)\left(\psi_a - V_{T,a}\ln\frac{n_a}{N_{c,a}}\right),
```

so that the flux vanishes exactly when the electron quasi-Fermi level is
flat, whatever the temperatures: an unbiased device with a temperature
gradient carries no current (no Seebeck current: the thermoelectric
terms are left out with the Peltier and Thomson heat). The Newton Jacobian
carries the term through the densities.

**The heat equation in time.** With the heat capacity per volume
$`\rho c(T)`$,

```math
\rho c(T)\,\frac{\partial T}{\partial t} - \nabla\cdot\big(\kappa(T)\nabla T\big) = H,
\qquad
c(T) = c_{300} + c_1\,\frac{(T/300)^\beta - 1}{(T/300)^\beta + c_1/c_{300}} ,
```

Palankovski's law (his thesis, sec. 3.2.4: Si $`c_{300}`$ = 711 J/kg·K,
$`c_1`$ = 255, $`\beta`$ = 1.85). Each time level of the device that passes
its accuracy check drives one backward-Euler step of this equation with
that level's heat from the last accepted map, and the new map goes into
the models for the next level: a staggered coupling, first order in the
step. Its error is bounded by limiting the change of any node in one step
($`\Delta T_\text{max}`$, 2 K by default): a longer step is taken again
shorter. Each step conserves energy exactly in the box method,

```math
\sum_k H_k\,\Delta t = \sum_k C_k\,(T_k - T_k^0) + \Delta t \sum_\text{sinks} G\,(T - T_\text{amb}),
```

which the agent checks after every run (`heat.energy`).

**Below the cell.** A simulated cell stops a few µm under its junction.
A heat sink's layers - the rest of the die, the die attach, the package
copper - are a 1-D chain of sub-layers under the contact's whole area,
with their own $`\kappa(T)`$ and $`\rho c(T)`$, solved in the same linear
system as the device (8.2's CG, the chain after the device in the
preconditioner's order). In 1-D with constant properties a chain is exact
in the steady state for any sub-layer count; in time its sub-layers grow
1.25x from 0.1 µm, finer than the heat front at every time it is in
them. A 10 µs pulse into the IRLZ44N-like cell: 526 K on a sink right
below the cell's 2 µm of substrate, 386 K on the real die, solder and tab.

**Thermal impedance.** Holding a bias point's heat from $`t = 0`$ in the
device at the ambient gives the step response of its hottest node,
$`Z_\text{th}(t) = (T_\text{max}(t) - T_\text{amb})/P`$ - the datasheet's
single-pulse curve. A Foster network $`\sum_i R_i (1 - e^{-t/\tau_i})`$ is
fitted with $`\tau_i`$ fixed two per decade and $`R_i \ge 0`$ by
non-negative least squares (Lawson and Hanson 1974); its terms are not
physical layers (a Cauer network would be), but it reproduces the curve
for circuit simulators.

**Runaway in time.** A device whose loop gain exceeds one (8.2) has no
steady temperature; in time it warms slowly while the heat capacity holds
it, then runs away within microseconds once the loop closes. The run stops
at 1500 K (or an earlier `Tstop`). The NPN template's runaway at 31.0 ms
matches the lumped estimate $`C\,\dot T = P_0 e^{a\Delta T} - \Delta T/R`$
(29.5 ms) to the time the die takes to spread its heat.


## 8.4 Ruggedness: what ends a power device (0.4)

A power device in a fault takes its full voltage and its full current at the
same time. The question is how hot it gets before the fault ends. The tests
under Analysis → *Breakdown and ruggedness* run it in time, with the heat of
8.3 and a small netlist.

**Avalanche energy (UIS).** A MOSFET turns off an inductor $`L`$ that carries
$`I`$ and has no freewheel diode. The current must go on, so the drain rises to
the breakdown voltage $`V_{AV}`$ and stays there while the current falls at
$`(V_{AV} - V_{DD})/L`$. The time in avalanche and the energy in the device are

```math
t_{AV} = \frac{L I}{V_{AV} - V_{DD}}, \qquad
E_{AS} = \tfrac12 V_{AV} I\,t_{AV} = \tfrac12 L I^2\,\frac{V_{AV}}{V_{AV} - V_{DD}},
```

more than the inductor held, since the supply delivers current during the fall.

*By hand.* `Ruggedness: Si power MOSFET, avalanche energy (UIS)`: 25 A,
470 µH, 25 V. The inductor holds $`\tfrac12\cdot470\cdot10^{-6}\cdot25^2`$ =
147 mJ. The run's average $`V_{AV}`$ is 91 V (63.7 V is the cold junction's
breakdown; it rises with the temperature, and the current's voltage drop adds
to it). $`E_{AS}`$ = 147 · 91/(91 − 25) = 203 mJ, and the simulation gives
203 mJ in 167 µs with the hottest node at 565 K. (The formula, which takes
$`V_{AV}`$ as constant, gives 470 µH · 25 A / 66 V = 178 µs.)

**How hot.** At constant power per area $`P_0`$, a thick slab heated at its surface
warms there by

```math
\Delta T(t) = \frac{2 P_0}{\sqrt{\pi}}\sqrt{\frac{t}{\kappa\rho c}}.
```

This square root is why a short circuit's withstand time falls with the square
of the power. In UIS the power falls linearly to zero and the surface is hottest
at $`t_{AV}/2`$, with $`\Delta T = 0.532\,P_0\sqrt{t_{AV}/\kappa\rho c}`$. Both assume
constant $`\kappa`$; in real silicon it falls as the slab warms, and the
simulation takes that in.

**The verdict.** A test fails when the hottest node reaches 1500 K (the end of
the models), when a contact reaches its metal's melting point (933 K for
aluminium), when the current grows again after a short circuit's turn-off (the
hot junction's leakage heats it faster than the heat leaves), or when the voltage
collapses while the current still flows. The last one is *thermal breakdown*:
near 700 K the pairs that heat generates in the depletion layer carry the whole
current, and no avalanche is needed any more.

Every cell of the die carries the same current here. Real failures start in one
cell or one filament, so real limits are lower.

## Where it is

| | |
|---|---|
| absorption data, spectrum, generation | `alpha`, `spectrum`, `column_generation`, `tensor_generation` (`semioptics.py`) |
| light in the core | `api3_set_light`, `gopt` (`semiconductor_3d.c`) |
| solar-cell numbers | `solar_metrics` (`main.py`) |
| heat equation, heat sources, conductivities | `api3_heat_solve`, `heat_sources`, `th_default` (`semiconductor_3d.c`) |
| feedback loop | `selfheat_point`, `heat_map` (`main.py`) |
| thermal bins, non-isothermal edges | `tb_apply`, `tb_get`, `mat_retemp`, `tb_VTe`, `tb_xd` (`semiconductor_3d.c`) |
| the heat in time, layers, Z_th | `heat_core`, `api3_th_step`, `api3_heat_layers`, `api3_heat_zth` (`semiconductor_3d.c`); `HeatRun`, `th_steady_map`, `zth_curve`, `foster_fit`, `sink_parts` (`main.py`) |
| ruggedness tests | `rug_settings`, `rug_terms` and the `rug_*` functions (`main.py`), agent `rugged` |

## Checked by

Sections 34 (light: Beer-Lambert, photodiode, pulse, solar cell), 40
(self-heating: closed-form temperature profiles, energy balance, feedback)
and 50 (the map in the models against isothermal devices, no current at
equilibrium with a gradient, Z_th against exact series with and without a
layer, the energy in time, a run to its steady state, runaway against
stable) and 53 (ruggedness: the UIS energy, the heating against the
half-space, HBM, TLP and a short circuit's energy balance).
