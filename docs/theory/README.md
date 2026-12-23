# Simulatoriusz theory guide

This guide explains, model by model, what Simulatoriusz computes and how: the
physics behind each equation, the parameter values the program uses, the
numerical method that solves it, where it lives in the code, a worked
example to check by hand against the simulator, and the check in
`validate.py` that tests it. It is written for a final-year engineering or
physics student, or an engineer who wants to know what is inside before
trusting a number.

It is the long version of [PHYSICS.md](../PHYSICS.md), which is a short
tour with animations. The [manual](../MANUAL.md) says how to use the
program, and [SOURCES](../SOURCES.md) lists every paper and dataset behind
the models.

## Chapters

**The physics**

1. [Bands and statistics](01-bands-and-statistics.md): the three
   potentials, densities, material parameters, band-gap narrowing,
   Fermi-Dirac statistics, incomplete ionisation, quantum confinement
2. [Transport and mobility](02-transport-and-mobility.md): the
   drift-diffusion equations, low-field mobility, velocity saturation,
   surface mobility, the 4H-SiC channel, anisotropy
3. [Generation and recombination](03-generation-and-recombination.md):
   SRH, Auger, radiative, deep levels, impact ionisation (local and
   non-local), band-to-band tunnelling (local and along paths)
4. [Contacts, gates and interfaces](04-contacts-and-interfaces.md): ohmic
   and Schottky contacts, thermionic emission, MOS gates (poly depletion,
   high-k stacks), interface charge, gate tunnelling, heterojunctions

**The numerics**

5. [Discretisation](05-discretisation.md): meshes, the box method, the
   Scharfetter-Gummel flux derived, boundary conditions, terminal currents
   and their resolution, how fine a mesh must be
6. [Solvers](06-solvers.md): Newton's method and the direct solver, the
   Gummel map with Anderson acceleration, continuation, the avalanche knee,
   current and arc-length drives, a direct solve for blocking devices
7. [Time, circuits and AC](07-time-circuits-ac.md): BDF time stepping and
   error control, netlists and the Lauritzen-Ma diode, stabilized cycles,
   small-signal AC, an avalanche in time

**Beyond drift-diffusion**

8. [Light and heat](08-light-and-heat.md): optical generation, solar
   cells and photodiodes, self-heating, the heat in time and Z_th,
   avalanche energy and short circuit
9. [Process, strain, hot carriers and variability](09-process-strain-hot-carriers.md):
   ion implantation (Pearson IV profiles) and annealing, boron through
   the gate oxide, mechanical stress (relaxed SiGe, 3-D), the
   lucky-electron model, ageing and its fit to measurements; grains
   (work functions, trapping boundaries), random dopants, rough edges and
   process defects
10. [Memory and tunnel devices](10-memory-and-tunnel-devices.md):
    floating-gate and charge-trap flash, the 6T SRAM, the Esaki diode, the
    tunnel FET, GAA stacks

**Using the results**

11. [Extracting numbers](11-extracting-numbers.md): threshold, swing,
    DIBL, ideality, breakdown and edge terminations, capacitances,
    $`f_T`$, reverse recovery
12. [How it is checked](12-validation.md): the method, the main closed
    forms, and all 52 sections of `validate.py` mapped to the chapters

## How to read it

Each chapter stands on its own, but chapter 1 sets the notation and
chapter 5 the discretisation that every later chapter uses. Each ends with
two short sections: **Where it is** (the functions in the code) and
**Checked by** (the sections of `validate.py`).

The worked examples are meant to be redone with a calculator and then
compared with the simulator: open the template the example names, run it,
and read the number in the GUI or with the agent
(`python3 semiagent.py run "PN Diode"`). Where the simulator and the hand
calculation differ, the text says why.

## Notation and conventions

| symbol | meaning | unit |
|---|---|---|
| $`\psi`$ | electrostatic potential | V |
| $`\varphi_n`$, $`\varphi_p`$ | electron and hole quasi-Fermi potentials | V |
| $`n`$, $`p`$ | electron and hole densities | cm⁻³ |
| $`N_D^+`$, $`N_A^-`$ | ionised donors and acceptors | cm⁻³ |
| $`E_c`$, $`E_v`$, $`E_g`$, $`\chi`$ | band edges, gap, electron affinity | eV |
| $`N_c`$, $`N_v`$, $`n_i`$ | effective densities of states, intrinsic density | cm⁻³ |
| $`V_T = kT/q`$ | thermal voltage | 0.02585 V at 300 K |
| $`\mathbf J_n`$, $`\mathbf J_p`$ | electron and hole current densities | A/cm² |
| $`\mu_n`$, $`\mu_p`$ | mobilities | cm²/Vs |
| $`R`$, $`G`$ | net recombination, generation | cm⁻³ s⁻¹ |
| $`\varepsilon`$ | permittivity | F/cm |
| $`h`$, $`A`$, $`V_k`$ | edge length, face area, box volume (chapter 5) | |

* **Units.** The equations are written in the units engineers quote:
  cm, cm⁻³, A/cm², V/cm. The code works in SI units (m, m⁻³) inside the
  core; the text converts where it matters.
* **Gauge.** $`\psi = 0`$ at the intrinsic level of the first
  semiconductor of the device ([1.1](01-bands-and-statistics.md#11-three-potentials-per-point)).
  An applied terminal voltage is a quasi-Fermi potential.
* **Signs.** A current is positive into the device through its terminal.
  Along a mesh edge from node $`a`$ to node $`b`$, $`J_{ab}`$ is the
  conventional current density in that direction.
* **Temperature.** 300 K unless stated.
* **Math.** Equations use GitHub's math rendering (LaTeX between a dollar
  sign and a backtick for inline math, `math` code blocks for displays), so
  they render on GitHub and in most Markdown viewers that support it.

## What this guide is not

It is not a textbook: it explains the physics as far as needed to see what
the program does and why, and points to the textbooks and papers in
[SOURCES](../SOURCES.md) for the rest (Sze and Ng; Selberherr; Taur and
Ning; Baliga for power devices; Kimoto and Cooper for SiC). And the checks
it describes compare the program with theory, not with measured devices
([12.1](12-validation.md#121-the-method)).
