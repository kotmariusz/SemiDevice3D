# SemiDevice3D agent toolkit and AI assistant

`semiagent.py` is a set of tools that does without the window what the editor, ▶ Run and
↔ Sweep do, and checks the physics before and after a run. It is written for an AI
assistant (every command has a `--json` output), and it is just as usable by hand. On top
of it the repository carries a Claude agent and a skill, so Claude can design, check, run,
debug and judge devices for you.

> **Status: experimental, like the rest of SemiDevice3D.** The checks are
> estimates from closed-form theory; the simulations are checked against textbook theory,
> not against measurements of real devices.

## Quick start

In a terminal in the program's folder (Windows: `py` instead of `python3`):

```bash
python3 semiagent.py info                                    # program, core, threads
python3 semiagent.py templates --search "power mosfet"       # the template library
python3 semiagent.py new pn --Na 1e17 --Nd 1e16 --bias 0.5 -o pn.json --check
python3 semiagent.py run pn.json --out pn_run --assess       # solve, then judge
```

Open `pn.json` with File → Open device (its description, with the design numbers, is on
the Device page) or `pn_run/results.npz` with File → Open results (fields and curves
without solving).

## Commands

| Command | What it does | Writes |
|---|---|---|
| `info` | version, core library, CPU threads, free memory | - |
| `templates [--search W] [--group G]` | the template library with short descriptions | - |
| `show DEVICE` | regions, contacts (EOT, metals, barriers), profiles, mesh size, models, sweep | - |
| `families [NAME]` | the parametric families and their parameters | - |
| `new FAMILY --param value … -o FILE [--check]` | a complete device from a few numbers | device `.json` |
| `derive DEVICE --set PATH=VALUE … -o FILE` | a template / file with edits | device `.json` |
| `check DEVICE` | the physics before a run (nothing is solved); exit code 1 on errors | - |
| `run DEVICE [--out DIR] [--amr] [--cap [--cap-f HZ]] [--selfheat SINKS] [--no-sweep] [--threads N] [--method M] [--assess]` | bias point + sweep; `--cap-f`: the C-V's capacitances from small-signal AC at that frequency (a high-frequency C-V); `--selfheat "Drain=0"`: the self-heated bias point (heat map, T_max, R_th, the current at the device temperature) | `device.json`, `results.npz`, `sweep.csv`, `iv.png`, `params.json`, `summary.txt` |
| `ac DEVICE [--in T] [--out-terminal T\|none] [--f0 --f1 --ppd] [--bias T=V] [--sweep T:V0:V1:N]` | small-signal AC at the bias (or along a bias sweep): Y(f), f_T, f_max, g_m, g_ds, C_in, C_rss; a one-port's C(f), G(f) | `ac.csv`, `ac.png`, `params.json` |
| `assess RUN_DIR or results.npz` | the results against theory and typical values | - |
| `diagnose DEVICE [--sweep] [--budget S] [--method M]` | why it does not converge; a remedy that works | - |
| `grid DEVICE --vary PATH=v1,v2 [--vary2 …] [--auto-bv] -o FILE [--run]` | a comparison grid; `--auto-bv` makes every cell a breakdown sweep (reverse, to 1.15 × its own estimated BV, avalanche on) | comparison `.json` (+ `_results/`) |
| `grid-run FILE [--force] [--method M]` | solve a grid's missing cells (overnight runs) | `_results/cell_*.npz` |
| `tune DEVICE --vary PATH=LO:HI[:log] --target "METRIC=V" [--target "M>=V"] [--minimize M] [--set PATH=V] [--budget N] [-o DIR]` | search device parameters for targets: a root search (one parameter, one `=` target), golden section or Nelder-Mead otherwise; every run kept; best.json |
| `calibrate DEVICE --data v_i.csv --fit PATH=LO:HI[:log] [--terminal T] [--scale log|lin]` | fit parameters to a measured I-V (Levenberg-Marquardt on log|I|): values, standard errors, fitted.json |
| `transient DEVICE [--shape … --freq … --R … --L … --C … --Rload … --stabilize --netlist FILE --light-pulse "td,tr,tw,tf" --tau … --area … --heat SINKS --heat-dt K --heat-start steady --heat-stop K] [-o DIR] [--assess]` | time-domain run (the core's transient solver): reverse recovery, switching, rectification, stabilized cycles, the device in a circuit netlist, a photodiode's response to a light pulse; `--heat`: the temperature map in time (0.3.4) | `results.npz`, `transient.csv`, `transient.png`, `device.json`, `params.json` |
| `zth DEVICE --sinks SINKS [--bias …] [--t0 S] [--t1 S] [--points N] [-o DIR]` | the thermal impedance Z_th(t) of the bias point (0.3.4), a Foster network fitted to it | `zth.csv`, `zth.png`, `device.json`, `params.json` |
| `bv DEVICE [--terminal T] [--bias T=V,…] [--open T,…] [--sign blocking\|positive\|negative] [--vmax V] [--tol X] [-o DIR]` | the breakdown voltage of a terminal from the avalanche gain (0.4): seconds, silicon or wide-gap, an IGBT's or an open base's transistor action included; `--open Base`: BV_CEO, `--open Emitter`: BV_CBO | `bv.csv`, `bv.png`, `device.json`, `params.json` |
| `rugged uis\|sc\|tlp\|hbm DEVICE [the test's numbers] [--area MM2 \| --width UM] [--sinks S] [--search] [--currents I1,I2,…] [-o DIR] [--assess]` | what the device takes (0.4), with the heat in time: an inductor's energy in avalanche, a short circuit, an ESD pulse (TLP, human body model); `--search`: the limit (`tlp`: the I-V curve of pulses) | as `transient`; a search: `runs.csv`, `rugged.png`, `device.json`, `params.json` |
| `mc DEVICE [--seeds N] [--start S] [-o DIR] [--threads N] [--no-plot]` | Monte-Carlo over seeds (0.3.4): the device's sweep once per seed, every random seed (grains, random dopants, rough edges, oxide) moved on by S, S + 1, …; the mean, σ and range of V_th, SS, I_on, I_off (decades), BV, R_on | `mc.csv`, `mc.json`, `mc.png`; up to 36 seeds also `mc_grid.json` (+ `_results/`), a grid the window opens |
| `waveform DEVICE --terminal T --shape sine …` | quasi-static response to V(t) (a quick sketch) | `waveform.csv`, `.png`, `.json` |
| `cut DEVICE [--path 'x,y,z; x,y,z; …'] [--name P] [--straight] [--bias T=V,…] [--out FILE.csv]` | the bias point sampled along a path (a smooth curve through the points, or straight segments; default: the device's saved path): the bands, densities, net doping, \|E\|, the field along the path and the critical field, per sample's region; the field-line breakdown estimate | `*_cut.csv` |
| `memory DEVICE [--analysis window\|ispp\|retention\|sram] [--program V,t] [--erase V,t] [--ispp V0,dV,tp,n] [--bake T_C,years] [--points N] [--out FILE.csv]` | a memory template (0.3.2): a floating-gate or charge-trap cell's program and erase transients and threshold window, ISPP, retention at a bake; the 6T SRAM half-cell's hold and read static noise margins, trip point and write margin | `FILE.csv` (transients or curves) |
| `light DEVICE [--out FILE.png] [--json]` | where the device's light enters and what it makes, without a solve (0.3.2): the lit fraction of the face, the reflected share, the absorbed fraction, the photocurrent if every pair is collected (`J_max_A_cm2`, `responsivity_max_A_W`), `one_over_alpha_um` of each lit semiconductor, the generation against depth under the most-lit window (`depth_um`, `G_cm3_s`, `absorbed_above`) and the transient's light pulse; the light is shown as if on when it is switched off (`on` says) | the Light view `.png` |
| `hot DEVICE [--bias T=V,…] [--gate G] [--drain D] [--age T1,T2,…] [--monitor VD,VG0,VG1,N] [--forward] [--K K] [--n N] [--out FILE.csv]` | hot carriers of a planar MOSFET: the lucky-electron gate current, the substrate-current estimate; with `--age`, ageing at that bias (interface traps at the drain end, the monitor curve again after each time: ΔV_th, Δg_m, the lifetime) | `FILE.csv` (with `--age`) |

`DEVICE` is a device file (`.json`), a results file (`.npz`), a run folder or a template
name (exact or a unique part of it: `"IRLZ44N), diffused"`).

`--method auto|newton|gummel` (run, diagnose, grid-run, transient) overrides the device's
solver (`solver.method`, default `auto`: the coupled Newton method where a direct solver fits
the mesh, the Gummel loop where it fails and on large 3-D meshes; see the manual, How the core
works). `run` reports which one solved the bias point (`Newton` / `Gummel` iterations), and
every sweep point records it (`dcm` in the results: 1 Newton, 2 Gummel, 4 Gummel after Newton
failed).

### Families (`new`)

| Family | Builds | Design rules |
|---|---|---|
| `pn` | abrupt p-n diode in any material, 1-D column, anode on top | layer thicknesses leave room for the depletion at the largest reverse bias; `--bias` sets ▶ Run's voltage; `--sweep iv/forward/reverse/breakdown` (breakdown: impact ionisation on, sweep to 1.15 × BV) |
| `pin` | p⁺ / drift / n⁺ power diode | `--bv 600` picks the drift doping (ionisation integral) and thickness (non-punch-through, +10 %) |
| `schottky` | metal on n or p layer, ohmic back | barrier from the metal table or the Cowley-Sze pinning model |
| `moscap` | MOS capacitor, any stack and metal | gate sweep from V_FB − 1.5 V to V_th + 1.5 V with C-V on |
| `nmos`, `pmos` | planar bulk MOSFET, 2-D section | body doping for a target V_th (`--vth`); MLDA for thin oxides, Lombardi on, tunnelling below 2 nm EOT; description gives λ and L/λ |
| `npn`, `pnp` | vertical BJT with extrinsic base | Gummel or output sweep; design estimates of β and the Kirk current |
| `resistor` | uniform bar | analytic R = L/(qµNA) and the velocity-saturation field |

### Editing by path (`derive`, `grid`)

`regs[1].doping=2e17`, `regs[n drift].doping=…` (a label, or a unique part of it),
`regs[*].mat=4H-SiC` (every semiconductor region), `cons[Gate].V=1.2`,
`cons[Gate].stack=SiO2 0.5, HfO2 2`, `cons[Gate].metal=TiN`, `implants[0].peak=5e17`,
`sweep.Ve=-600`, `sweep.N=121`, `sweep.cap=true`, `solver.avalanche=true`, `solver.btbt=true`
(band-to-band tunnelling), `solver.T=400`, `solver.tau0=1e-7`, `Nx=80`, `light.on=true`,
`light.spectrum=mono`, `light.wl=850`, `light.P=10` (W/m²), `light.suns=1`, `light.face=y-`,
`light.R=0.03`, `light.shade=false`, `solver.trapdyn=true` (trap dynamics in transients),
`sweep.drive=current` with `sweep.I0=1e-12`, `sweep.I1=3e-5` (a current source on the swept
terminal, A per cell: snapback), `sweep.drive="load line"` with `sweep.R=1e6` (Ω per cell),
`sweep.drive="arc length"` with `sweep.I1=…` (the curve itself, through folds in V and I).
Shortcuts: `--bias "Gate=1,Drain=0.05"`,
`--sweep "tgt=Gate,Vs=0,Ve=1.2,N=49"`, `--material Si=4H-SiC`, `--scale-mesh 1.5`.

## What `check` computes

From the device file alone (no solving), with the solver's own material parameters:

- **Doping islands**: connected n- and p-type parts of the semiconductor, which contacts
  touch them, which gates sit over them; islands with no contact (they float: an open base, an
  IGBT's or a thyristor's n⁻ layer. Since 0.4 a device that blocks with one is solved directly; its
  breakdown voltage includes the transistor it opens - `bv`).
- **Junctions**: for every touching n/p pair, along a line through it (both orientations
  when the junction has two large faces): V_bi, the depletion width at 0 V and at the
  largest reverse voltage the bias point and the sweep apply, the peak field, punch-through
  (the depletion reaches the next junction at another potential), reach-through (it reaches
  a contact), pinch-off (a neck between two layers at the same potential, e.g. a JFET neck
  or a JBS gap), and the avalanche breakdown voltage by the ionisation integral - against
  those voltages and the impact-ionisation switch; the band-to-band tunnelling current of
  the local model on the same field (inside the energy window between the two sides'
  quasi-Fermi levels) and the voltage where it reaches 1 A/cm² - a warning when it matters
  and the `btbt` switch is off, and which mechanism comes first. Mesh lines across each
  depletion layer.
- **Light** (a `light` block that is on): the share of the entering photons the
  semiconductor absorbs and the photocurrent that makes at most (q × pairs made per area of
  the lit face); warnings when contacts shade the whole face or nothing on the path absorbs
  (only Si, GaAs and Ge have absorption data).
- **Gates** (oxide boundary conditions): V_FB, long-channel V_th, maximum depletion, the
  oxide field over the bias conditions, the channel length and natural length λ (L/λ),
  whether the gate sweep reaches V_th; model advice (MLDA, Lombardi, tunnelling).
- **Deep levels** (Defects): each level's thermal emission rates e_n = σ_n v_th N_c
  exp(−E/kT), e_p and emission time at the device's temperature (`deep_levels` in the
  facts); in a transient, a note when a level is slower than a hundredth of the run and
  `trapdyn` is off (it would lag in reality), or its emission times when it is on; a note
  when `trapdyn` is on without deep levels or outside a transient.
- **Contacts**: metal "ohmic" contacts on light doping (they rectify), Schottky contacts on
  heavy doping (they tunnel), contacts touching no semiconductor, shorts.
- **Mesh and cost**: node count and memory; **sweep**: terminal, range and steps. A region or
  contact with a round or slanted outline (a corner radius, a tapered side, a round wire) on the
  rectangular mesh: `mesh.staircase` (⚠; 0.3.2) names them and the mesh step over each outline,
  since every edge becomes a staircase of mesh cells (the triangular mesh, `mesh: "tri"`,
  follows it; `facts.staircase` lists them).

Levels: ✖ error (cannot run, or meaningless), ⚠ warning (likely a wrong or misleading
result), ℹ note, ✔ passed. The same check is in the program: Analysis → Check the device's
physics….

## What `assess` compares

Convergence of the bias point and every sweep point; then, depending on the sweep: diode
ideality and J₀ against Shockley's theory for that structure (neutral widths, the core's
mobility, lifetimes and band-gap narrowing); Schottky barrier from J₀ against the metal's;
BV against the 1-D ionisation integral; R_on,sp against the material's unipolar limit at
that BV; MOSFET subthreshold swing against 59.5 mV/dec·(1 + C_dep/C_ox) and the thermionic
limit, V_th against the long-channel value, field-effect mobility against the universal
curve, I_on/I_off; β, collector ideality, f_T and the Kirk current of a BJT; C_max against
C_ox. Under light: J_sc, V_oc, FF and the efficiency (AM1.5G), the fill factor against
Green's closed form for an ideal diode with that V_oc, the share of the pairs made that the
contacts collect; a photodiode's responsivity and external quantum efficiency (monochromatic
light). With a current, load-line or arc-length sweep (`sweep.drive`): snapback - the
trigger point (V_t1, I_t1) and the holding point (V_h, I_h). It ends with the
mesh-confidence advice.

## Time domain: `transient`

`transient DEVICE` runs the device's Transient settings (Sweep page → Transient, the
`transient` block of a device file; the `Transient: …` templates have them) or a source
given on the command line: `--terminal`, `--shape sine|square|pulse|step|triangle|dc|pwl`,
`--low/--high` (V; A for a current source), `--freq`, `--duty`, `--rise/--fall/--delay/--width`,
`--pwl "t,v; t,v"`, `--circuit RL|V|I`, `--R`/`--L` (die values), a load capacitor in series
with the terminal `--C` (F, die; starts discharged) with `--Rload` across it (Ω, die),
`--periods` or `--t-end`, `--rtol` (local error per step, 1e-3), and two device edits: `--tau`
(SRH lifetime of every semiconductor, s) and `--area` (die area, mm²).

`--stabilize` (a periodic source) runs cycle after cycle until a cycle repeats the one before -
the state at the cycle end (every contact's current and charge, the terminal and load
voltages, the stored electron and hole charge) changes by less than `--cycle-tol` (1e-3,
relative to each quantity's peak or swing over the cycle), and so does the distance to the
periodic state estimated from how fast those changes shrink - or `--max-cycles` (100) have run;
then it records `--record-cycles` (1) more, and the numbers, plot and files are of those. A load
capacitor's slow charge-up is extrapolated to its limit (Aitken, from its voltage at the cycle
ends) and the next cycles verify it; `--no-accel` cycles plainly. Keep `--cycle-tol` ≥ `--rtol`. The core integrates the drift-diffusion
equations in time (BDF1/BDF2 with error-controlled steps, the displacement current at the
contacts, the circuit in the same Newton system for quasi-1-D devices; a 2-D/3-D mesh takes
minutes). It writes `results.npz` (File → Open results: the Transient tab and its time
slider), `transient.csv` (t, source, terminal voltage and currents, stored electron and hole
charge), `transient.png` and `params.json` with the numbers: I_RM, t_rr (IEC 60747-2),
Q_rr, softness, I_F and di/dt at the turn-off, the stored plasma then; for a periodic source
η = (Q_f − Q_r)/(Q_f + Q_r) and the mean power over the last period; with a load capacitor
V_load, the ripple, the power into the load (the csv gains `V_load`); stabilized: after how many
cycles, the last change and the distance estimate (`params.json` → `transient.stats.steady`).

`assess RUN_DIR` (or `transient … --assess`) judges a transient: Q_rr against the plasma the
run itself stored at the zero crossing, the stored plasma against charge control (τ_HL·I_F;
emitter recombination when it is much less), I_RM against di/dt·t_a (a di/dt-controlled
recovery), Kingston's storage time for an abrupt switch-off, the softness, the half period
against the lifetime for a rectifier (with the remedies: a shorter lifetime, a Schottky
diode), the t_rr classes of real diodes; stabilized cycles (stable or not, and what to change),
the ripple against the capacitor's charge balance (I_load·T + Q_rr)/C, the load's share of
the power, and a load voltage still drifting (the start-up: `--stabilize`). A gate-driven MOSFET or
IGBT in a netlist (switching times, a double pulse, a gate charge) has no diode-recovery numbers
or checks - its current goes to zero because the channel turns off (since 0.2.10; `assess` skips
them for 0.2.9 results too): `assess` reports the switching numbers (`physics.switching`) and
judges the drain's voltage peak against the device's breakdown estimate (the 1-D ionisation
integral of its blocking junction): `physics.overshoot` below it, `physics.overshoot_bv` close
to or above it - a warning with impact ionisation off, when the simulated device blocks a
voltage a real one would avalanche at. `derive` edits the transient settings with
paths such as `transient.wave.f=1e6`, `transient.circ.R=5`; `grid DEVICE --vary
"transient.wave.f=1e3,1e5,1e6" --vary2 "solver.tau0=1e-7,1e-6,1e-5"` makes the frequency ×
lifetime grid of the Compare devices example.

**Stabilized cycles of a netlist.** `--stabilize` works with a netlist when one of its sources or
switches is periodic (the longest period counts): the cycles are compared end to end and the slow
states (inductor currents, capacitor voltages, a motor's speed) extrapolated; `--max-cycles`,
`--record-cycles`, `--no-accel` as for the built-in circuit.

**A light pulse: `--light-pulse "delay, rise, width, fall[, frequency]"`** (seconds, Hz)
switches the device's light (its `light` block, on) during the run - dark, then on for the
width, then dark again; the terminal is usually held (`--shape dc --high -5 --circuit V`).
The metrics give the photocurrent, its 10-90 % rise after the light's rise, its fall, and
the share of the pairs the pulse made that the contacts collected (`coll`).

**A circuit: `--netlist FILE`.** The device's terminals in a SPICE-like circuit (die values,
node 0 ground): `R`, `C`/`L` (`ic=`), `V`/`I` sources (`pulse(v0 v1 td tr tf pw [per])`,
`sin(off ampl f [td])`, `step(v0 v1 td [ramp])`, `pwl(t v …)`, a constant), `D` (compact
diode: `is= n= cj= tt=`), `S` (switch: `ctrl=wave ron= roff=`), `E`/`F` (controlled
sources), `M` (DC motor: `r= l= e=`, or `k= j= b= tl= w0=` for the speed), and the line
`device Anode=sw Cathode=dc` (terminal names or nets of the device). Up to four circuit nodes
carry device terminals (nodes held by ideal sources do not count); the coupled Newton must fit
the mesh. `--terminal` picks the terminal whose current the numbers (I_RM, t_rr, Q_rr) and the
plot use (default: the first in the device line); `--t-end` or `--periods` (of the netlist's
periodic sources) sets the length; `--stabilize` with a periodic source. The csv gains every node voltage `V(node)`
and element current `I(name)`; `params.json` → `transient.metrics` the energy of every element
over the run (`E_name`, J, negative = delivered), the energy balance `Ebal` (Tellegen: ~0),
with a periodic source the mean power `P_name` and every inductor's `Imean_L`/`ripple_L` over
the last period, and the device's recovery energy `Erec`. Templates: `Circuit: double-pulse
test, PiN as the DUT`, `Circuit: PWM motor drive, PiN freewheeling`. Write a netlist file for
the double-pulse test of a diode:

```
Vdc   dc 0   400
Lload dc sw  100u
Ls    sw s1  100n
S1    s1 0   ctrl=pwl(0 0 0.1u 0 1.1u 1 2.6u 1 3.6u 0 5u 0 6u 1 6.5u 1 7.5u 0)
Rs    sw sn  10
Cs    sn dc  4.7n
device Anode=sw Cathode=dc
```

## Time-varying inputs, quasi-static (`waveform`)

`waveform` applies V(t) - `sine`, `square`, `pulse`, `triangle` or `pwl "t:v,…"` - to one
terminal and solves the steady state at every time point (each continuing from the last).
The terminal current is I(t) = I_DC(V(t)) + dQ/dt, with the terminal charges of the
program's charge partition: the **quasi-static** large-signal picture. It reports the
device's response times and the frequency up to which the picture holds:

- a forward-biased junction stores minority charge for ~τ (Si µs): ~1/(2π·10·τ);
- a MOS capacitor's inversion layer forms by thermal generation in ~2τN/nᵢ (seconds in
  good Si) - above ~1-100 Hz a real capacitor follows the high-frequency C-V
  (`run --cap --cap-f 1e6`, since 0.3.0), not the quasi-static one;
- majority-carrier devices are limited by transit and dielectric relaxation (GHz).

It cannot show diode reverse recovery, transit-time delay or any non-quasi-static
effect - use `transient` for those.
Outputs: `waveform.csv` (V, DC current, charge, total current and the DC current's
resolution floor of every terminal),
`waveform.png` (input, current, I-V loop), `waveform.json` (harmonics, phase to V, THD,
energy per cycle, validity).

## Using it with Claude

- **Claude Code** in this repository: the agent `.claude/agents/semidevice3d-device-engineer.md`
  preloads the skill `.claude/skills/semidevice3d-device-design` (workflow, file format, physics
  rules, debugging). Ask for it by name, e.g. *"Use the semidevice3d-device-engineer agent to
  design a 1.2 kV 4H-SiC PiN diode, find its breakdown voltage and compare it with silicon."*
- **Claude apps**: the same skill can be added to your account; Claude then needs the
  program's folder (a connected folder, or a clone of the repository).

The agent works in its own folder, runs `check` before every run, reports numbers with
their theory comparison and caveats, and never changes the program's source.

## New in 0.3.0: AC, Fermi-Dirac, self-heating

- `ac NMOS` solves the bias point, then the device's linearised equations at every frequency
  (the gate is the input and the drain the output by default; `--out-terminal none` gives a
  one-port). `params.json` holds every point's `fT_Hz`, `fmax_Hz`, `gm_S`, `gds_S`, `Cin_F`,
  `Crss_F` (one-port: `C_lowf_F` and C(f), G(f)) and `ac_ok`. With `solver.trapdyn` on, deep
  levels answer at their own rates (C and G disperse; the conductance peak sits at ω = 2 e_n).
- `solver.fermi_dirac = true` switches Fermi-Dirac statistics on. `check` reports
  `stats.degenerate` (with the suggestion) when it is off and a gated or floating layer is
  degenerate, and `stats.fd_bgn` when it is on together with band-gap narrowing.
- `solver.selfheat = {"on": true, "sinks": {"Drain": 0}, "Tamb": null, "feedback": true}`
  (R_th in K cm^2/W per contact; 0 holds it at the ambient; `Tamb` null = `solver.T`), or
  `run --selfheat "Drain=0"`. The bias point's `self_heating` in `params.json`: `P_VI`,
  `P_joule`, `P_rec` (their sum is `P_VI` to 1e-6), `Tmax`, `T_dev`, `Rth` (K/W per cell),
  `its`, `gain` (the thermal loop gain dT_out/dT_in of the last two passes: below 1 the point
  is stable, negative when the current falls as the device heats; null after one pass),
  `P_iso` (the isothermal power), `sink_Rth`, `runaway` (with `runaway_why`: above T_amb +
  600 K, or three passes in a row each heating the device more than the one before), `ok`
  (false, with `why`, when the heated bias point or the heat map did not converge or the
  temperature did not settle - its numbers are then not to be quoted). The templates
  `Self-heating: ...` are ready-made cases (a MOSFET, a PiN, an NPN stable and in runaway, an
  SOI LDMOS). `check` errors: `selfheat.nosink`, `selfheat.sink` (a name that is no
  contact); `selfheat.phase1` says what the model does not do.

## New in 0.3.1: paths, implants, strain, hot carriers

- `cut "PN Diode" --path "10,20,100; 500,120,100; 990,180,100"` solves the bias point and samples
  it along a Catmull-Rom curve through the points (`--straight`: segments); without `--path` it
  uses the first path saved with the device (`--name` picks another). JSON: `samples`,
  `length_nm`, `Ec_min_eV`/`Ec_max_eV`, the breakdown estimate.
- Device files: `implants[]` take `species`, `energy` (keV), `dose` (cm^-2), `tilt`, `rot`,
  `nrot` (1, 2, 4), `masks` ([a0, a1, b0, b1, h] nm), `sig_l`, `ann_T` (°C), `ann_t` (s), `ann_f`;
  `regs[].xge` (Ge fraction of a Si region); `layers[]` (`mat` of Si3N4, SiO2, poly-Si, HfO2,
  Al2O3, TiN, W; `x0, x1, z0, z1, h0, h1` nm with h above the surface; `stress` GPa, + tensile);
  `strain` ({"on": true, "typed": null} computed, {"typed": [sxx, syy, szz]}, {"on": false}).
  `derive` edits them by path (`implants.0.dose=6e13`, `layers.3.stress=2.0`).
- `hot "65nm NMOS (halo, LDD, spacers)" --bias Drain=1.5` reports `Ig_A`, `ID_A`, `Isub_est_A`,
  `Isub_bulk_A` (with impact ionisation on), `Em_Vcm`, `x_Em_nm`, `dV_max`, `below_barrier`.
  `--age 100,1000,1e4` adds `Vth0_V`, `gm0_S`, `rows` (`t_s`, `Nit_max_cm2`, `dVth_V`, `dgm_rel`),
  `lifetime_s` (50 mV) and `lifetime_gm_s` (10 %); the monitor reads the curve with source and
  drain swapped unless `--forward`.
- The six `65nm …` templates and the halo grid (`data/comparisons/halo_vth_rolloff_65nm.json`,
  results included; `grid-run` recomputes it).

## New in 0.3.2: recovery, the knee, AC and self-heating assessed, memory cells, tunnelling

- Netlists take a soft-recovery diode, `D1 a k model=lm tau=391n tm=43n [is= n= cj=]`
  (Lauritzen-Ma: its DC is the plain diode's; the stored charge leaves with a tail). Every
  transient's metrics with a recovery carry `lm_tau`, `lm_tm` (s): the Lauritzen-Ma diode that
  recovers like the simulated one (`main.lm_fit(IF, didt, IRM, tau_rr)`), and `assess` notes it
  (`compact.lm`). Templates: `Transient: PiN recovery, snappy (40 um drift)`, `... soft (100 um
  drift)`, `Circuit: double-pulse test, Si power MOSFET, soft-recovery diode`.
- `run` with impact ionisation or band-to-band tunnelling on goes through an avalanche knee: steps
  towards breakdown are solved with the generation coupled into Newton, a failed point again in
  smaller steps (or by a jump past the knee and back), and a knee the sweep jumped is traced back
  down by a current drive; the run log names false states dropped before the knee and failed
  points solved again from above. `params.json`: `sweep.traced_points`; the arrays in `results.npz` carry `idrv` (True at the
  current-driven points) and `traced` (the first one's index); `metrics.BV_how` says "the knee
  traced by a current drive" when BV comes from those points (the current 100 x its value before
  the knee), and `metrics.extras.drive` names the drive.
- `assess` on an `ac` folder: `ac.dc`, `ac.solve`, `ac.fT_qs` (f_T against g_m / 2 pi C_in),
  `ac.gm_limit` (g_m V_T / I <= 1), `ac.fT_transit` (against v_sat / 2 pi L), `ac.Cox`, `ac.fmax`,
  one-ports `ac.G_limit`, `ac.Cdiff`. On a self-heated bias point: `selfheat.settle`,
  `selfheat.runaway`, `selfheat.energy` (heat = sum V I = heat into the sinks), `selfheat.gain`,
  `selfheat.Rth`, `selfheat.Tmax` (against the material's usual rating), `selfheat.power`.
- `NMOS`, `PMOS` and `CMOS Inverter (0.25um)` have a variant built from implants (halo, LDD,
  spacers): `show` lists it.
- `memory` (see the table): `window` gives `Vth_fresh_V`, `Vth_programmed_V`, `Vth_erased_V`,
  `window_V`, the electrons stored (per cm²; negative: holes) and for a floating gate the
  `coupling` (alpha_G, C_T, C_CG at the threshold bias), for a charge-trap cell the centroid and
  `k2d` (the 2-D factor of the 1-D charge-centroid relation); `ispp` the `slope` and every pulse;
  `retention` `loss_rel` and `dVth_V`; `sram` `snm_hold_V`, `snm_read_V`, `read_bump_V`, `trip_V`,
  `write_margin_V`, `writable`. Every result has `text`, the report the window shows. Templates:
  `NAND flash: floating-gate cell` (and a thick-IPD twin), `... charge-trap cell (TANOS)` and
  `(SONOS)`, `6T SRAM cell (65 nm, half-cell)`. Memory cells run on the rectangular mesh.
- The model `btbt_nonlocal` (solver.models: band-to-band tunnelling along non-local paths, with
  the forward Esaki current; replaces `btbt` where both are set). A forward sweep with a peak and
  a valley gives `metrics.extras.tunnel` (`Vp`, `Jp_A_cm2`, `Vv`, `Jv_A_cm2`, `PVCR`,
  `Rneg_ohm_cm2`) and `metrics.extras.reverse` (the current density at the most negative point).
  Templates: `Esaki tunnel diode (Ge)`, `Tunnel FET (Si, double gate)`, `GAA nanosheet stack
  (3 sheets)`, `GAA nanowire stack (3 wires)`.
- `light DEVICE --out light.png --json` (see the table): the Light view without the window.
  `Transient: photodiode light pulse (BPW34 class)`: `transient` gives `Iph`, `tr_ph`, `tf_ph`,
  `Qph` and `coll` (41.4 uA, 1.5 / 1.5 ns, 98.4 % at -5 V); a light pulse limits the time step
  to a hundredth of the pulse and half its shortest edge unless `transient.dtmax` (s) is set, and
  a time level far outside the step's own extrapolation is solved again with a shorter step.
- `check` warns `mesh.staircase` for curved or slanted outlines on the rectangular mesh (every
  template with one uses the triangular mesh). The halo grid now has the NMOS at V_D 0.05 and
  1.2 V with and without the halo (20 cells): the linear V_th rises as the gate shortens (the
  reverse short-channel effect), the saturation V_th peaks at 45 nm where DIBL takes over.

## New in 0.3.3: poly gates, non-local ionisation, stress options, ageing fit, field plates

- Device-file keys: `cons[].poly` (cm⁻³; a face oxide gate of doped poly-Si: its own depletion in
  series with the oxide, from the poly's 1-D Poisson solution; 0 = a metal) and `cons[].ptype`
  (`"n"` / `"p"`, default from the work function); `solver.ii_nonlocal` (`{"on": true, "lam_n":
  32, "lam_p": 21}` nm: the ionisation follows an effective field relaxed along the current, the
  dead space of thin multiplication regions); `strain.relax` (the relaxed fraction of every SiGe
  region, 0..1, or `"mb"`: Matthews-Blakeslee equilibrium for its thickness); `strain.full3d`
  (`true`: a device uniform along z is stressed in 3-D at its width Lz between trench isolation,
  `strain.sti_w`, `sti_d` nm, `sti_stress` GPa; the silicon gets the width-averaged stress).
  `derive` edits them: `--set "cons[Gate].poly=1e20" --set solver.ii_nonlocal.on=true --set
  strain.relax=mb --set strain.full3d=true`.
- `check` notes them (`contacts.poly`, `strain.full3d`, `strain.relax` with each SiGe region's
  relaxed fraction, `solver.ii_nonlocal`); `run`'s summary and `params.json` (`bias_point.stress`)
  give the stress solve: plane strain or 3-D, iterations, for 3-D the channel surface's σ in the
  middle, at the edge and averaged, and the SiGe relaxation.
- `hot DEVICE --fit "100:0.004, 1000:0.011, 1e4:0.03"` (s:V) or `--fit measured.csv` (stress time,
  ΔV_th in V; an ageing CSV of `hot --age` reads too): K and n of the ageing law fitted to measured
  ΔV_th at the stress (`--bias`) and monitor (`--monitor`) the measurement used - `fit.K`, `fit.n`,
  `fit.rms_decades`, the measured and fitted points. `--n 0.5` keeps n and fits K only.
- Templates: `45nm NMOS, high-k/metal gate`, `45nm PMOS, high-k/metal gate`, `45nm CMOS inverter,
  high-k/metal gate` (each with a 1.2 nm SiON / poly twin), `65nm PMOS, p+ poly gate (depletion,
  boron penetration)` (metal and boron-penetration variants), `Field plate: planar p+n junction
  edge` (no-plate variant), `Field plate: LDMOS drain extension (off-state)` (a drift of twice the
  RESURF dose: 56.4 V without the gate plate, 130.8 V with it; the RESURF drift's variants show the
  plate costing voltage there, 153 against 137 V). `RW: Si thyristor 800V (BT151)` now sweeps its gate by arc length.
- Sweeps into an avalanche knee spend at most 12 failed solves on it (`main.KNEE_FAILS`) and climb
  it by current after two failed retries: the NPN BV_CES sweep went from ~11 to ~4 minutes (0.4: the
  knee is climbed from the breakdown voltage itself, below).

## New in 0.3.4: the heat in time, layers below a heat sink, Z_th

- `transient DEVICE --heat "Drain=0.2"` steps the lattice temperature map with the device (each
  semiconductor node at its own temperature in the models); `--heat` alone takes the device's
  `solver.selfheat.sinks`; `--heat-dt K` the largest change of a node in one step (default 2),
  `--heat-start steady` a heated start (the t = 0 bias point's own steady map), `--heat-stop K`
  an earlier stop than 1500 K. Device files: `transient.heat = {"on": true, "sinks": {...},
  "dTmax": 2, "start": "ambient", "Tstop": 1500}`. `transient.csv` gets `T_max (K)`, the
  heat-weighted mean rise, the heat made, the heat into the sinks and the stored heat;
  `params.json` the metrics `Tpk`, `t_Tpk`, `dTpk`, `Tend`, `Eheat`, `Estored` (die values) and
  `transient.heat` (`E_in` = `E_stored` + `E_out` per cell, `runaway`, `picard`, `cg`,
  `copies_full`). `--assess` adds `heat.energy` (the balance), `heat.runaway` (an error: the run
  stopped), `heat.peak` or `heat.hot` (above ~600 K for Si, Ge, GaAs, InP, else 900 K: the models leave their fitted range) and `heat.copies` (nodes left at
  the nearest material copy).
- A heat sink's value can list layers below the contact, then the R_th below them:
  `--heat "Drain=248um Si + 50um solder + 1.27mm Cu + 0.14"` (also `--selfheat`, `--sinks`,
  `solver.selfheat.sinks`): the rest of the die, the die attach, the package's copper - heat
  capacity and conduction, no current; materials `Si SiC GaN GaAs Ge InP Cu Al Mo Ag solder SnPb
  AuSn sinter AlN Al2O3 Si3N4 grease FR4`. `check`'s `selfheat.Rth` counts them at 300 K.
- `zth DEVICE --sinks "Drain=..." [--bias ...] [--t0 1e-9] [--t1 S] [--points 61]`: the thermal
  impedance of the bias point - its heat switched on at t = 0 in the device at the ambient -
  `zth.csv` (t, Z_th of the hottest node, the heat-weighted mean rise over P, the heat out over
  P; die values with a power device area), `zth.png`, and in `params.json` `zth.Rth`, `zth.P`,
  `zth.foster` (R_i, τ_i, err: a Foster network, R_i ≥ 0). The default end time is past the
  slowest time constant, the layers' included.
- `run --selfheat` with `solver.selfheat.local = true`: the self-heated bias point with the map
  in the models node by node (not one device temperature).
- Templates `Electro-thermal: MOSFET short circuit (25 V, 10 µs)` (386 K, the current 16 % down),
  `Electro-thermal: PiN diode surge current (10 ms)` (300 A: 422 K at 6.5 ms), `Electro-thermal:
  NPN thermal runaway in time` (runs away at 31.0 ms, stops at 900 K) and `... on a good heat
  sink, in time` (304 K), `Electro-thermal: Z_th of a power MOSFET die (TO-220)` (`zth`: 4.15 K/W
  steady, 0.46 K/W at 1 ms).

## New in 0.3.4: grains, process defects, variability, Monte-Carlo

- Device files carry the random parts in `meta`: `meta.grains` is a list of films,
  `{"kind": "metal", "target": "Gate", "size": 10, "seed": 1, "columnar": "", "wf": [[4.6, 0.6],
  [4.4, 0.4]], "sigma": 0}` (a contact's metal: a work function per grain, or `sigma` in eV
  around the contact's own) or `{"kind": "semi", "target": "<region label>", "size": 100,
  "nt": 3e12, "dit": 0}` (a region's grain boundaries as sheets of gap states, cm⁻²);
  `meta.variability = {"seed": 1, "rdf": {"on": true, "regions": [], "smooth": 0}, "ler": {"on":
  true, "contact": "", "rms": 1.5, "corr": 20, "axis": "", "follow": true}, "tox": {"on": false,
  "contact": "", "rms": 0.1, "corr": 10}}` (nm; `"contact": ""` = every face gate, `smooth` 0 = half
  the mean dopant spacing). The same seeds give the same device.
- `run` lists what was drawn as `random:` lines (`params.json` `random`): the grains of each
  film with their work-function shares or the boundary area and its states, the dopants drawn
  against the mean, the gate length the rough edges left, the oxide's mean and σ.
- `mc DEVICE --seeds 16` runs the device's sweep once per seed (seed + 0 is the device
  itself); `mc.csv` has a row per seed (`kind`, `Vth`, `SS`, `Ion`, `Ioff`, `BV`, `Ron`,
  `Ilast`, converged points, time), `mc.json` the statistics (`n`, `mean`, `sd` - the sample
  σ -, `min`, `max`; currents also `lmean`, `lsd` in decades), `mc.png` the histograms. Up to 36
  seeds run as a comparison grid, `mc_grid.json` (`kind: "mc"`): Analysis → Compare devices
  opens it with its results, Show → Spread over seeds. A device with nothing random is refused.
  16 seeds give σ to about ±18 %.
- Defects: `shape` `cone` (`a` base diameter, `b` height along `axis` - negative: the tip towards
  −axis -, `c` tip diameter) and `ellipsoid` (`a`, `b`, `c` diameters); presets `Epitaxial spike
  (n+ substrate into the epi)`, `Doping spike (p+)`, `Diffusion pipe (emitter dopant down a
  dislocation)` (doped shapes: their doping in place of the host's, `density` cm⁻³), `Seam
  (merged growth fronts)`, `Keyhole void (trench fill)`.
- Templates `Variability: 45nm NMOS, TiN gate grains` (16 seeds: V_th 0.326 V, σ 25 mV),
  `Variability: 45nm NMOS, random dopants + rough edges` (σ 18 mV), `Grains: poly-Si resistor
  (grain-boundary barriers)` (3.7 MΩ at 50 mV against 22 kΩ single-crystal), `Grains: Schottky
  diode on a patchy metal` (J0 ×200, ideality 1.61) and `Process defects: p+n diode with an
  epitaxial spike` (BV 36.0 V against 51.9 V without the spike, with a `snapback` line).
- An I-V summary no longer finds an Esaki peak in currents below the resolution floor, nor a
  diode ideality on an avalanche knee (both came from noise or the reverse branch).

## New in 0.4: breakdown voltage from the avalanche gain, ruggedness tests

- `bv "RW: Si IGBT 1200V (IKW40N120)"` - the avalanche gain (pairs made per generated pair on its way
  out; 1 at the breakdown) of the device solved without avalanche, stepped past the breakdown and
  bracketed: 750 V in a minute or two, 1581 V for the C4D-class SiC JBS in 20 s. `params.json` `bv`:
  `BV`; `kind` 1 (the avalanche alone) or 2 (with the transistor it opens - a loop gain of 1; then
  `BV0` is the avalanche alone); `how` in words; `site` (nm), where most pairs are made; `Vleak`, from
  where more than 1 mA/cm² flows without avalanche (punch-through: then the BV is not what limits the
  device); the points `V`, `gain`, `gain0`, `I`. `BV_1d_estimate`: `check`'s 1-D ionisation integral of
  the junction that blocks. The terminal: the drain, collector or cathode, a thyristor's anode, or
  `--terminal`; the direction: what its junctions block. A rectangular mesh only.
- `rugged uis DEVICE --I 25 --L 470u --VDD 25 --RG 25 --area 5` - unclamped inductive switching. The test
  goes into the device file as `transient.test = {"kind": "uis", "I": 25, "L": 4.7e-4, …}`; the circuit,
  the run's length and the plotted terminal follow from it (`transient dev.json` runs it as well;
  another source or circuit drops it). Keys: `uis` I, L, VDD, RG, Von, Voff, edge, BV; `sc` V, tp, Von,
  Voff, RG, Ls, tail; `tlp` I, tr, tw, Z0; `hbm` V, C, R, L; all: Tmet (933 K), t_end, hi. A device
  without a gate gets an ideal switch beside it for `uis`; impact ionisation is switched on.
- `params.json` `rugged`: `ok`, `why` in words, `crit` (`T`: the hottest node reached 1500 K; `metal`: a
  contact's metal melts; `collapse`: the voltage fell with the current still flowing; `runaway`: the
  current grows after a short circuit's turn-off; `unfinished`: no verdict), `t_fail`; die values `EAS`,
  `IAS`, `VAV`, `tAV`, `BV0` (uis); `Ipk`, `Jpk`, `Jend` (A/cm²), `esc` (J/cm²), `t_met` (sc); `Vpk`, `Vt`,
  `It`, `Jt` (A/µm), `snap` (tlp, read at 70-90 % of the pulse); `Ipk`, `trise`, `Vpk`, `E` (hbm); `Tpk`,
  `t_Tpk` and `Tcon`, the hottest point under each contact. `--assess` compares E_AS with ½·L·I²·V_AV/(V_AV − V_DD), V_AV with
  the breakdown voltage, the heating with two closed forms, the numbers with what real parts take.
- `--search`: a cold device per pulse, the stress up or down until the largest that held and the smallest
  that failed are within `--tol` (5 %): `uis` the current, `hbm` the pre-charge, `sc` the pulse's length
  (a failure during the pulse tells it at once). `tlp --search`: the curve, `--currents 0.2,0.3,0.5`.
  `params.json` `rugged`: `lo` (the largest that held), `hi` (the smallest that failed), `points`; the curve's
  `Vt1`, `Vh`, `Ron`, `It2`, `Ifail`. `device.json` is the last stress that held. Each run takes minutes for a 2-D
  cell: give the search time.
- `check`'s `junctions` name their two islands (`p`, `n`).
- A voltage sweep with impact ionisation on finds its breakdown on the way out, from the avalanche gain,
  steps up to it and climbs the knee from there by a current drive: every point of the knee converges, and
  `metrics.BV` is the voltage at which the gain reaches 1 (`BV_how` says so). A state past it that carries only
  the leakage, not multiplied, counts as failed. `sweep.folds_back_at_V`: above this voltage the I-V has no state
  on its branch (snapback at a high current); the sweep ends there, its last points up to 2 % back from it.
- A sweep with an open terminal and impact ionisation (BV_CEO) ends two points after the open base's
  transistor runs away; `BV` is the middle of the step in which the current jumps, halved five times
  (`BV_how` says so). Results of 0.2.9 to 0.3.4 for such sweeps were too high (the NPN template 21 V
  instead of 12.2 V): run them again. `bv --open Base` reads ~4.5 % above the sweep: its loop gain is taken
  at the leakage without avalanche.
- Templates `Ruggedness: Si power MOSFET, avalanche energy (UIS)` (203 mJ at 25 A, 565 K; the limit
  33.6 A), `… SiC MOSFET 1200 V, short circuit` (3 µs at 800 V: 958 K), `… Si IGBT 1200 V, short circuit`
  (10 µs at 600 V: 522 K), `… ggNMOS ESD clamp, TLP pulse` (V_t1 9.2 V, I_t2 6.8 mA/µm) and `… human body
  model` (1.59 kV for 100 µm); `Field plate: 650 V GaN HEMT (off-state)` (882 V with its plates, 237 V
  without).

## For developers

`semiagent.py` uses only GUI-independent functions of `main.py` (`template_device_json`,
`device_from_json`, `setup_device`, `run_point`, `run_sweep`, `run_transient_dev`,
`cmp_run_cell`, the extraction functions, `save_results`, `tr_results`) and mirrors the core's material table
(`mat_init`). `tests/test_agent.py` (about a minute) checks the mirror against the core
(n_i, E_g, mobility through solved resistors), the breakdown calculator against the bundled
comparison results, the check on every template, every family (check, run, assess), derive,
results files, grids, the waveform, the transient (reverse recovery, the circuit equation,
rectification against frequency) and the command line. Change `MATERIALS` in
semiagent.py together with `mat_init()`.

A program of your own that calls the solver outside its main thread uses `main.in_worker(fn)`: one lasting
thread for all runs. A new thread for each run crashes on macOS (LLVM's OpenMP library keeps memory of a
thread that has ended).

## Tune and calibrate

`tune` runs the device (`run`: bias point and sweep) once per evaluation, each derived with the
`--vary` values (and the fixed `--set` edits) in its own folder `eval01/ …`, and reads the metrics from
the run's params (a bare name is looked up in `metrics`: `BV`, `Vth`, `SS`, `beta_max`, `VA`, …; a
dotted path reaches anything: `metrics.extras.bjt.fT_max_Hz`). One parameter and one `=` target: the
range's ends must bracket the target, then secant steps safeguarded by bisection (Illinois); a run whose
metric falls outside the bracket's values is not trusted (a noisy metric). Otherwise a penalty objective:
the targets' relative violations squared × 100, plus the metric to minimize (or minus the one to
maximize) - golden section for one parameter, Nelder-Mead in the unit cube (log axes where asked) for
more. Resolution: a metric read from a sweep is only as fine as the sweep (`--set sweep.N=241` for a
breakdown voltage). Example - the drift doping of a 300 V PiN for BV = 200 V (6 runs, 1.385e15 cm⁻³):

```
python3 semiagent.py new pin --bv 300 -o pin.json
python3 semiagent.py tune pin.json --vary "regs[0].doping=8e14:4e15:log" --target "BV=200" --set sweep.N=241
```

`calibrate` sweeps the terminal over the data's voltages for every trial and compares log|I| (or I with
`--scale lin`); the parameters move in their ranges' unit coordinates (log where asked), the Jacobian by
differences; it refuses fewer points than parameters and warns when JᵀJ is ill-conditioned (the data do
not decide the parameters separately). The data file: two columns, V and I (A for the die; a header line
is skipped).

