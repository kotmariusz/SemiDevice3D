# 10. Memory cells and tunnel devices

[Theory guide](README.md) · previous: [9. Process, strain, hot carriers and variability](09-process-strain-hot-carriers.md) · next: [11. Extracting numbers](11-extracting-numbers.md)

The 0.3.2 devices whose operation is tunnelling: flash cells, which store
charge by tunnelling it through an oxide, and tunnel diodes and tunnel
FETs, whose current is band-to-band tunnelling. The 6T SRAM cell and the
GAA stacks came in the same release and close the chapter. The tunnelling
physics is in chapters 3 and 4
([3.7](03-generation-and-recombination.md#37-band-to-band-tunnelling-along-paths-non-local-032),
[4.6](04-contacts-and-interfaces.md#46-tunnelling-through-gate-stacks));
this chapter is about how the program uses it to simulate a device that
works in time or by a margin, not at one bias point.

## 10.1 Tunnelling through a gate stack, column by column

`semimemory.py` reads the solved cell column by column under the gate:
the semiconductor surface, the tunnel oxide, the storage layer, the
blocking layer, the control gate. Each column gets its own 1-D current
density (Tsu and Esaki 1973),

```math
J = \frac{4\pi q\,m_s\,kT}{h^3}\int T(E)\,\ln\frac{1 + e^{(E_{F1} - E)/kT}}{1 + e^{(E_{F2} - E)/kT}}\,dE,
```

with the WKB transmission through the trapezoids of the layers,

```math
T(E) = \exp\!\left(-2\int \kappa\,dx\right),
\qquad
\kappa = \frac{\sqrt{2 m_t\,(U(x) - E)}}{\hbar},
```

$`U(x)`$ the barrier the solved potential gives each layer. The band
offsets and tunnelling masses are the core's own:

| insulator | barrier to Si's conduction band | $`m_t`$ (electrons) | $`\varepsilon_r`$ |
|---|---|---|---|
| SiO₂ | 3.10 eV | 0.42 $`m_0`$ | 3.9 |
| Al₂O₃ | 2.70 eV | 0.35 $`m_0`$ | 9.0 |
| HfO₂ | 1.50 eV | 0.18 $`m_0`$ | 22 |
| Si₃N₄ | 2.00 eV | 0.50 $`m_0`$ | 7.5 |

One formula covers direct tunnelling (the carrier sees the whole oxide),
Fowler-Nordheim tunnelling (the oxide's band falls below the carrier's
energy within the oxide, a triangular barrier) and their temperature
dependence. In the Fowler-Nordheim limit it reduces to
$`J = A F^2 e^{-B/F}`$; section 46 compares the two for 7 nm of SiO₂ at
8-12 MV/cm and finds the integral within 2.6-4.2 % of the closed form.

## 10.2 The floating-gate cell

**The capacitor model.** A floating gate (FG) is a conductor surrounded by
insulators: the tunnel oxide below (capacitance $`C_\text{tun}`$ to the
channel), the inter-poly dielectric above ($`C_{CG}`$ to the control
gate), and fringing to source and drain. With a charge $`Q`$ on it, its
potential is

```math
V_{FG} = \alpha_G\,V_{CG} + \frac{Q}{C_T},
\qquad
\alpha_G = \frac{C_{CG}}{C_T},
\qquad
C_T = C_{CG} + C_\text{tun} + C_\text{fringe}.
```

The control gate sees a threshold shifted by the stored charge:

```math
\Delta V_{th} = -\frac{Q}{C_{CG}}.
```

**Worked example: the template's cell.** 7 nm of SiO₂ below, 12 nm of
Al₂O₃ above. Per area, $`C_\text{tun} \propto 3.9/7 = 0.557`$ and
$`C_{CG} \propto 9.0/12 = 0.750`$ (in units of $`\varepsilon_0`$/nm), so
the parallel-plate coupling is $`0.750/1.307 = 0.574`$. The simulated
coupling, measured by perturbation at the threshold bias, is 0.55: the
fringing fields to source and drain add to $`C_T`$. With 20 nm of Al₂O₃:
$`0.45/1.007 = 0.447`$, simulated 0.45.

A program pulse of 18 V for 1 ms stores 9.0·10¹² electrons/cm²:

```math
\Delta V_{th} = \frac{qN}{C_{CG}} = \frac{1.602\times10^{-19} \times 9.0\times10^{12}}{8.854\times10^{-14} \times 9.0 / 1.2\times10^{-6}\ \text{cm}} = \frac{1.44\times10^{-6}}{6.64\times10^{-7}} = 2.17\ \text{V}.
```

The simulated $`V_{th}`$ goes from 1.67 to 3.79 V, a shift of 2.12 V.

**Why program saturates.** As electrons pile up, $`V_{FG}`$ falls, the
tunnel oxide field drops and Fowler-Nordheim injection falls steeply.
Meanwhile the blocking layer's field rises, and it starts to leak. The
charge stops growing where the blocking layer leaks what the tunnel oxide
injects (after about 0.1 ms at 18 V in the template).

**The ISPP slope.** Incremental step pulse programming raises the program
voltage by $`\Delta V_\text{pgm}`$ per pulse. If each pulse programs until
the tunnel field falls back to the same value, $`V_{FG}`$ ends at the same
level after every pulse:

```math
\alpha_G\,\Delta V_\text{pgm} + \frac{\Delta Q}{C_T} = 0
\quad\Rightarrow\quad
\Delta V_{th} = -\frac{\Delta Q}{C_{CG}} = \frac{\alpha_G C_T}{C_{CG}}\,\Delta V_\text{pgm} = \Delta V_\text{pgm}.
```

The slope is 1 whatever the coupling, a classic result (Pavan et al. 1997)
and a test of the simulation: the template gives 1.0 from 15.5 to 17.5 V and
0.74 at 18.5 V, where the blocking layer starts to leak.

**How it is simulated.** The FG is a `Metal (incl.)` region (an
equipotential that keeps the charge put in it). Each step solves the
cell's 2-D electrostatics with the present charge, reads every column,
and integrates $`dQ/dt = -(I_\text{tun} - I_\text{blk})`$ with steps of at
most 5 mV of FG potential; between full solves (every 0.1 V) the column
potentials move linearly with the charge, their sensitivities measured by a
second solve. $`V_{th}`$ is read from transfer curves of the charged cell
(100 nA·W/L at $`V_D`$ = 0.1 V) at the ends of a pulse and from the coupling
relation in between; the two agree within about 15 mV.

| floating-gate template | fresh $`V_{th}`$ | program 18 V, 1 ms | erase −18 V, 10 ms | window |
|---|---|---|---|---|
| 12 nm Al₂O₃ IPD ($`\alpha_G`$ 0.55) | 1.67 V | 3.79 V | −2.81 V | 6.6 V |
| 20 nm Al₂O₃ IPD ($`\alpha_G`$ 0.45) | 2.05 V | 3.12 V | −0.54 V | 3.7 V |

The lower coupling puts less of the gate voltage across the tunnel oxide,
and Fowler-Nordheim punishes that exponentially.

## 10.3 The charge-trap cell

A charge-trap cell stores electrons in traps of a silicon nitride layer
instead of a conductor. The charge does not spread, so a defect in the
tunnel oxide drains only its neighbourhood. The model per column of the
stack:

* **Traps.** Electron traps (a Gaussian of depths $`E_t \pm \sigma_E`$ below
  the nitride's conduction band) and hole traps on every node of the layer.
* **Injection and capture.** Carriers tunnel into the nitride's bands
  from the channel or the gate, cross it along the field and are captured
  on the way (cross-sections $`\sigma_n`$, $`\sigma_p`$); an electron that
  meets a trapped hole recombines ($`\sigma_r`$).
* **Loss.** Trapped carriers leave by Poole-Frenkel emission,
  $`\nu_0\exp(-(E_t - \beta\sqrt F)/kT)`$ (the field lowers the trap's
  barrier), and by trap-to-band tunnelling through the nitride's gap and the
  outer oxide. Emitted carriers can be captured again on their way, and the
  band offsets at the layer's edges hold them unless they tunnel out.
* **Time.** The occupations advance by an exponential integrator with the
  rates held over a step, which stays stable for rates that differ by many
  orders of magnitude.
* **Threshold.** From transfer curves at the ends of each pulse; in
  between, from the charge centroid,
  $`\Delta V_{th} = -\sum_j \sigma_j\,s_j`$ ($`\sigma_j`$ the trapped sheet
  charge at depth $`j`$, $`s_j`$ its elastance from the gate), scaled to the
  reads.

| template | program | erase | window | retention, 10 years at 85 °C |
|---|---|---|---|---|
| TANOS (4 nm SiO₂, 6 nm Si₃N₄, 10 nm Al₂O₃, TaN) | 17 V: 5.97 V | −17 V: 2.43 V | 3.5 V | −2.7 V (57 % of the charge kept) |
| SONOS (2 nm SiO₂, 5 nm Si₃N₄, 5 nm SiO₂, n⁺ poly) | 10 V: 3.37 V | −10 V: 0.18 V | 3.2 V | 88 % of the charge lost |

The comparison shows the history of the cell. SONOS's 2 nm tunnel oxide
lets holes in easily (erase below the fresh $`V_{th}`$) but also lets the
stored electrons out (back-tunnelling: a quarter of the charge is gone
within a second). TANOS's 4 nm oxide keeps them, at the price of a slow
erase that stays above the fresh threshold, and its Al₂O₃ and TaN stop the
gate's electrons from flowing back in during erase. The trap parameters are
typical nitride values, not a fit to one process.

## 10.4 The 6T SRAM cell

An SRAM cell is two cross-coupled inverters. It holds its state as long as
a disturbance at one node cannot flip the other. The program simulates one
half-cell (pass gate, pull-down and pull-up, with Q floating and QB driven),
solves its transfer curve $`V_Q(V_{QB})`$ at hold (word line off) and at
read (word line and bit line at $`V_{DD}`$), and mirrors it into a
butterfly plot. The two halves are taken identical.

**Static noise margin** (Seevinck, List and Lohstroh 1987). The side of the
largest square that fits inside the smaller lobe of the butterfly: the
largest DC noise voltage, applied to both nodes in the worst direction,
that the cell survives. In the read condition the pass gate pulls the
"0" node up (the read bump), which shrinks the lobes.

**Write margin.** With Q = 1 and QB = 0, the bit line is swept down until
$`V_Q`$ falls to the read curve's trip point: how far below $`V_{DD}`$ the
bit line must go to flip the cell.

| 65 nm half-cell | hold SNM | read SNM | read bump | write margin |
|---|---|---|---|---|
| pass gate 70 nm, pull-down 45 nm | 419 mV | 209 mV | 0.18 V | 0.175 V |
| pass gate 45 nm (cell ratio ~1) | | 190 mV | 0.21 V | 0.19 V |

A stronger pass gate makes reading worse and writing easier: the
read-write trade-off of every SRAM design.

## 10.5 The Esaki diode

Two degenerate sides of a p-n junction put the conduction band of the n
side opposite the valence band of the p side. Electrons tunnel straight
across the narrow junction, from filled states into empty ones, when
forward bias lines them up.

**Hand estimate.** In Ge doped 10²⁰ cm⁻³ on both sides (Fermi-Dirac,
[1.5](01-bands-and-statistics.md#15-fermi-dirac-statistics)): on the n side
$`n/N_c = 10^{20}/1.04\times10^{19} = 9.6`$ gives $`E_F - E_c = 5.3\,kT = 0.137`$ eV;
on the p side $`p/N_v = 16.7`$ gives $`E_v - E_F = 7.8\,kT = 0.201`$ eV.
The bands overlap by about 0.34 eV at zero bias. Forward bias slides the
two Fermi seas past each other: the tunnel current peaks at a fraction of
that overlap (the textbook rule is about a third, 0.11 V) and ends when the
overlap is gone, near 0.34 V.

**Simulated** (non-local band-to-band tunnelling, section 45): a peak of
160 A/cm² at +0.08 V, negative differential resistance, a valley of
0.02 A/cm² near +0.34 V, a peak-to-valley ratio of about 8600, then the
ordinary diffusion current. The local model (Hurkx) gives almost nothing
forward (2·10⁻⁶ A/cm²): it evaluates the generation from the local field
and the local densities, and has no way to know that the electron at one
end of the path has an empty state waiting at the other. Measured Ge
diodes show ratios of 5-20, because trap-assisted excess current fills the
valley; that current is not modelled.

## 10.6 The tunnel FET

A MOSFET cannot switch faster than 60 mV/decade at 300 K: the current is
carried by electrons over a barrier, and their Boltzmann tail falls by a
decade every $`\ln 10 \cdot kT/q`$ = 60 mV. A tunnel FET (p⁺ source,
intrinsic channel, n⁺ drain) is turned on by the gate pulling the channel's
conduction band below the source's valence band. Only electrons inside
that energy window tunnel, so the band edge cuts off the Boltzmann tail
and the swing can be steeper.

The silicon double-gate template (10 nm body, $`L_g`$ = 50 nm, EOT 1 nm)
reaches 37.5 mV/dec at its steepest, over a few decades, then the slope
softens. Its on-current is tiny (2.4·10⁻⁹ A per cell at 1.2 V), because
silicon's gap is wide and indirect: the reason real tunnel FETs use Ge or
III-V sources. The local model, by contrast, overestimates the current at
low gate voltage (the field at the junction alone switches it on) and
smears the turn-on.

## 10.7 GAA stacks: sheets and wires

Two 3-D templates on the prism mesh compare the two gate-all-around
geometries at the same pitch: three 30 × 5 nm nanosheets and three 8 nm
nanowires, $`L_g`$ = 12 nm, EOT 0.87 nm, $`V_{DD}`$ = 0.7 V.

| | on-current per stack | wrapped perimeter | per µm of perimeter | SS | DIBL |
|---|---|---|---|---|---|
| 3 nanosheets | 104 µA | 3 × 70 = 210 nm | 495 µA/µm | 80 mV/dec | 97 mV/V |
| 3 nanowires | 38.4 µA | 3 × 25.1 = 75 nm | 509 µA/µm | 77 mV/dec | 78 mV/V |

Per micrometre of gate perimeter the two carry almost the same current:
the channel is the inversion layer under the gate, and both have it all
round. The sheets win on current in the same footprint (2.7×); the wires
win on electrostatics (lower DIBL, a slightly steeper swing, 8× less
leakage), because a thin round body is controlled from every side.

## Where it is

| | |
|---|---|
| column tunnelling, floating gate, charge trap, SRAM | `semimemory.py`; GUI Analysis → Memory cell; agent `memory` |
| non-local band-to-band tunnelling | `M_BTBNL`, `btnl_*` (`semiconductor_3d.c`) |
| templates | `T_nand_fg`, `T_tanos`, `T_sonos`, `T_sram65`, `T_esaki_ge`, `T_tfet_si`, `_gaa_stack` (`main.py`) |

## Checked by

Sections 11 (gate tunnelling), 45 (Esaki diode, tunnel FET, the local
model against the non-local one, the GAA stacks) and 46 (Tsu-Esaki against
Fowler-Nordheim, the floating gate against its coupling relation, the
window, the ISPP slope, retention, the charge-trap cells and the SRAM
margins).
