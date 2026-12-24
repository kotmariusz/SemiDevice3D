# Changelog

Up to 0.3.4 the program was called SemiSim 3D. The entries below keep the
names of their time.

## 0.4.0 (2026-12-24) - breakdown voltage from the avalanche gain, power ruggedness (avalanche energy, short circuit, ESD pulses), a 650 V GaN HEMT with field plates; blocking devices solved directly, avalanche in the time domain

- **A new name: SemiDevice3D**, 3D semiconductor device simulator. Up to
  0.3.4 the program was called SemiSim 3D. I later found out that
  [SemiSim](https://github.com/StunningLlama/SemiSim), an interactive 2D
  semiconductor simulator, already had that name. The two projects are not
  connected, and I'm sorry for any confusion. What changes with it:
  - The command is `semidevice3d` (it was `semisim3d`), the launchers and
    shortcuts carry the new name, and the installers take away the old ones
    of the same folder.
  - Settings are taken over from `~/.semisim3d.json` on the first start and
    kept in `~/.semidevice3d.json` from then on.
  - Devices, results and comparison grids saved by earlier versions open as
    before. Files saved by 0.4 carry the new name in their `format` field
    (`semidevice3d-device`), so 0.3.4 and earlier do not open them.
  - Environment variables start with `SEMIDEVICE3D_` instead of `SEMISIM_`;
    the old names are not read any more.
  - The repository is https://github.com/kotmariusz/SemiDevice3D; links to
    the old address lead there.
- The README, the sources and the program's Help say whom to write to if your
  work is used here without a citation, if you would rather not have it used,
  or if the name gets in the way of yours.
- **Windows and macOS again.** The 0.3.x patches were made for Linux and WSL2;
  0.4 is checked on all three. `SEMIDEVICE3D_WCUR` set from Python now reaches
  the core on Windows as well. A core that `semiagent.py` has to build first (the
  first call after an update) no longer writes its messages into the JSON
  on standard output; they go to standard error. A gcc with the `win32` thread
  model (conda-forge's, for example) is no longer used: a core built with it
  damaged the program's memory when a run ended, and the window could close by
  itself. WinLibs POSIX and MSYS2's gcc have the other model. The release (with the
  Windows zip) waits for all three systems.
- **Every run starts from equilibrium.** Run, Sweep, transient and AC runs used
  to go on from the last result whenever only voltages had changed; now they
  start from all contacts at 0 V, so the same settings give the same result
  whatever was run before. `Continue from last result`, a tick next to the
  Stop button (also in the Run menu and on the Solver page), brings the old
  way back for the device in the editor: faster for small voltage steps, and
  the way to keep a state that depends on the history (a thyristor that has
  latched). It is off at every start and for every new device. The points of
  one sweep follow each other as before. The status bar says `continued`
  also after a sweep, a transient or an AC run that went on from the last
  result. The button on the red strip of a failed run is now called
  `Run again in small steps`, which is what it does.
- **Python 3.9 on Windows** stopped at the start with "SyntaxError: Non-UTF-8
  code starting with '\xe2' in file main.py". The file is fine: that Python
  reads a program in pieces and trips over a character that a piece cuts in
  two. The program files now name their encoding, which avoids it. The
  installers open the window once at the end of their self-test (`main.py
  --check-start`), so a program that cannot start shows up there and not at
  the first double click.
- **macOS: a crash at the second or third run** (GitHub's first run on a Mac
  found it, before the release). LLVM's OpenMP library, which the solver uses
  there, goes wrong when a thread that has used it for the new matrix solver
  ends; the window started a new thread for every run. All runs share one
  thread now that stays until the program ends, also in `semiagent.py`. Linux
  and Windows use gcc's library, which does not have the fault.
- **`install.sh` on a fresh Ubuntu or WSL** stopped at building the solver when
  gcc was there without the C library's headers. It tries the compiler now and
  installs `libc6-dev` with it; the message of a failed build names both.
- `validate.py` failed one check on some processors (section 38, the
  conductance peak of a deep level): at 1 kHz the round-off of the driven
  terminal's current can be as high as the peak. The check reads the terminal
  at rest now, where that round-off is about 1000 times smaller. The solver
  is unchanged.
- **The editor's pages come to rest**: at some drawer widths and text sizes a
  page (Defects, Solver, Sweep, Contacts) made one of its fields wider, then
  narrower, then wider again without end, which kept a processor core busy
  and could hold up the window. A width is also found in fewer tries now, so
  a page opens faster in a narrow drawer.
- **The comparison window's maps** did not adapt to a new window size with
  Matplotlib 3.6 (Ubuntu 24.04's own version) and older.
- **Analysis → Breakdown and ruggedness** (agent `bv` and `rugged`): how much
  voltage a device blocks, and what it takes. Settings are kept with the
  device (`transient.test`), each run can go to the Sweep page, results show
  on the Transient tab with a verdict line; plots and CSV in the window.
- **Breakdown voltage** without a sweep and without a resolved current. The
  device is solved with the avalanche off - a state exists at every voltage -
  and the *avalanche gain* of that state is computed: the pairs that one pair
  makes on its way out, the largest eigenvalue of the generation's response
  (the ionisation integral, in three dimensions). The breakdown is where it
  reaches 1. Taken twice: with the potential as it stands, and with the
  potential free to answer (*loop gain*), which includes the transistor that
  the avalanche opens in an IGBT, a thyristor or an open base. Three abrupt
  junctions in Si, 4H-SiC and GaN agree with the ionisation integral to
  0.06 %; 1 s (a 1-D diode) to a few minutes (an IGBT). It names where the
  pairs are made and the voltage from which 1 mA/cm² flows without any
  avalanche (punch-through). Core `api3_calc_ii_gain`, `api3_calc_ii_loop`.
- **Power ruggedness**: transients with the heat in time, a small netlist and
  a verdict. *Avalanche energy (UIS)*: an inductor empties through the
  blocking device; E_AS, V_AV, t_AV, T_max. *Short circuit*: the gate opens
  onto the full supply; peak current, energy per area, withstand time. *TLP*
  and *HBM*: ESD pulses from a 50 Ω line and from 100 pF behind 1.5 kΩ; the
  TLP curve with V_t1, V_h, R_on and I_t2. A test fails when the hottest node
  passes 1500 K, a contact's metal melts, the voltage collapses with the
  current still flowing (thermal breakdown), or the current grows again after
  a short circuit's turn-off. **Find the limit** searches the largest
  current, the longest pulse or the highest pre-charge that a device takes.
- Five templates, "Ruggedness": a 55 V Si power MOSFET in avalanche (25 A and
  470 µH: 203 mJ, the IRLZ44N's data sheet gives 210; limit 33.6 A), a 1200 V
  SiC MOSFET (the source's aluminium melts after 4.7 µs at 800 V and 15 V) and
  a 1200 V Si IGBT in short circuit, a grounded-gate NMOS under TLP pulses
  (V_t1 9.2 V, V_h 4.1 V, I_t2 6.8 mA/µm) and under an HBM pulse (1.6 kV).
- **Field plate: 650 V GaN HEMT (off-state)** (template): gate and source
  field plates over a compensated buffer, 882 V; without the plates 237 V.
  The off-state of GaN HEMTs used to stall above ~20 V.
- **Faster, with the same results.** Sweeps and transients of the 132 templates
  take 3270 s instead of 7900 s on one core; a template is typically 3 times
  faster (112 of them at least 2 times, 3-D FinFETs and nanowires 1 to 1.6
  times). Bias points take 311 s instead of 546 s. The currents of 2329 sweep
  points above 1 pA agree: half of them within 1e-12, 99 % within 2e-5, the
  largest difference 4e-4 where the old value was the less converged one.
  Nothing in the models or the tolerances changed; the program was in C
  before, and the time was in the methods:
  - A device that is the same in every z-layer (the 2-D templates) is
    computed on one layer for all of them, whichever solver is chosen, in
    transients, AC and heat too. The layers are compared node by node first.
  - The sparse direct solver works in blocks that fit the processor's caches
    and shares its tree between cores: 2-4x faster, the same numbers on any
    number of cores.
  - The multigrid sweeps of 3-D and triangular meshes take one pass where
    they took two.
  - A small terminal current that went on creeping after the potentials had
    settled cost tens of iterations, or a voltage step called failed. The
    continuity equations are now solved further there, which also brings the
    currents closer to their converged values (the 12 nm gate-all-around
    transistor at 0.65 V was 0.04 % off).
  - The mesh of a cell with halo and LDD implants is laid out in 0.3 s
    instead of 16 s, and an ESD test no longer spends 400 steps on a voltage
    that only round-off moves before its pulse starts.
- **Blocking devices are solved directly.** Where the leakage is lost
  (10^-36 to 10^-96 carriers per cm³ in a SiC or GaN depletion layer) the
  coupled Newton crept along with the depletion edge. Such a device now
  takes a loop of Poisson's equation and one direct solve per continuity
  equation, an elimination without a single subtraction (Grassmann, Taksar
  and Heyman), which keeps every density right to its last digits. Used in a
  wide-gap device whose currents lie below their resolution, and in any
  blocking device where Newton fails (an IGBT or a thyristor in forward
  blocking, an open base or emitter). The SiC JBS diode's sweep takes half a
  minute instead of more than six, the C4D's three minutes on one core instead
  of forty on four, the 4H-SiC PiN's six seconds. `SEMIDEVICE3D_DIRECT=0` in the
  environment turns it off.
- A sweep that crosses the breakdown of such a device is followed back to a
  gain of 1 and reports that voltage; the I-V tab draws the gain beside the
  current (dash-dotted).
- **Voltage sweeps climb the avalanche knee from below.** The gain of a few
  states on the way out tells where the breakdown lies. The sweep steps up to
  it, 4/5 of what is left each time, and from there a current drive takes it
  through the knee to its next voltage: every point of the knee converges. The
  BV that the I-V tab reports is the voltage at which the gain reaches 1, the
  same as before within 0.1 % where the knee was traced. The 1N4148's sweep
  takes 10 s instead of 3 minutes, the NPN's BV_CES 1½ minutes instead of 7½,
  the planar junction with a field plate 2½ instead of 4½, the LDMOS with one
  3½ instead of 15-30.
- **Newton's method next to a breakdown.** Two of its shortcuts did not hold
  where an avalanche multiplies them. Carriers that a balance of drift and
  diffusion holds (at the edges of a depletion layer, in the tail that a p⁺
  region's holes reach into the junction) follow the potential exponentially;
  the linear update left them out of balance by a flux that the avalanche model
  took for a current, up to four times the real one. And the derivatives of the
  velocity saturation were missing from the avalanche's part of the Jacobian.
  The knee of a 60 V power MOSFET, which converged by a factor of two per
  iteration at 0.2 µA and not at all at 1 µA, now takes 4 iterations a point.
- **Blocking sweeps in coarse steps**, on devices that were not made for one. The
  ruggedness templates' power MOSFET, swept from 0 to 90 V, solves every point
  and reads 63.7 V (0.3.4 stopped at 68 V); their IGBT to 1600 V in 50 V steps
  1354 V (0.3.4: 7.8 V, a step of its leakage taken for the knee); the
  grounded-gate NMOS 8.57 V and its snapback at 9.14 V; the SiC MOSFET 1816 V
  (no end after 12 minutes in 0.3.4). Each takes 10 to 60 s.
- **Fixed: states past the breakdown that do not exist.** Where the leakage lies
  near the resolution of the currents, a solver took it, hardly multiplied, for
  the solution above the breakdown: a 3 µm diode that breaks down at 51.88 V
  showed 5e-5 A/cm² at 52.2 V, and in 3 V steps its sweep ended there. The gain
  tells, and such a point counts as failed.
- **Fixed: currents next to the breakdown.** The Gummel loop ended before the
  multiplication had settled: a multiplied leakage came out up to three times
  too small (the 1N4148 at −115 V: 6 instead of 20 fA), a current past the knee
  up to 1 %. Newton takes such a state the rest of the way.
- **Folds.** Where an I-V bends back at a high current (the carriers' own charge
  or a parasitic transistor), no higher voltage has a state on that branch. The
  sweep now follows the curve until the voltage has come back by 2 %, keeps
  those points, ends there and says where it folds (I-V tab, Results log;
  `semiagent.py`: `sweep.folds_back_at_V`). The BV of a knee that snaps back
  before the current has grown a hundredfold is its trigger again (the NPN's
  BV_CES: 34.3 V), and the trigger is found when it is the knee's first point.
- **Field plates in a sweep.** A plate on the swept electrode's net moves
  together with it. It used to be stepped first, and for a moment the plate and
  the electrode stood at different voltages, which shifts the breakdown: a
  junction on its avalanche branch fell back to the leakage. The planar junction
  with a plate takes under a second per point below its breakdown instead of
  four, with the same currents.
- **Fixed: the breakdown of an open base (BV_CEO), too high since 0.2.9.** A
  sweep with an open terminal and impact ionisation balanced that terminal
  only to the resolution of the contact fluxes, which is as large as its
  leakage: an open base that had already run away passed as balanced at 0 V,
  and the sweep went on. The balance now uses the currents of the weight
  functions and is closed to a ten-thousandth of the largest one, and the
  step in which the current jumps is halved five times. The NPN template's
  BV_CEO is 12.2 V (it was 21 V), in 51 s instead of 209. The breakdown row
  of the BJT design grid changes with it: 2.6, 12.2 and 11.7 V instead of 3.5,
  21.5 and 18.2 V, and f_T·BV_CEO 33, 67 and 74 GHz·V (the stepped collector
  is now the best). Its bundled results are recomputed.
- The level of a floating region (an open emitter, an IGBT's base) is
  extrapolated in the direct solver: with little leakage it used to creep, a
  step of kT/q or less per round.
- **Avalanche in the time domain.** Transients with impact ionisation used to
  stop, or to run through the breakdown (a 21 V diode reached 190 V at
  20 V/ns). A failed time level is tried again with the trace carriers' own
  start and then with the generation's exact derivatives; a step that would
  need a negative density takes backward Euler; and the avalanche's growth
  rate limits the step while the current grows from the leakage to one that
  the circuit sees. What is left is physical: a fast edge overshoots
  (delayed breakdown). Core `api3_tr_growth`, `api3_tr_neg`.
- 4H-SiC at high temperature: v_sat ∝ (T/300)^−0.46 and β = 1.20
  (T/300)^0.88 (Hatakeyama et al. 2013), a phonon factor for the avalanche
  (ħω = 0.19 eV: breakdown voltage +5 % at 600 K). At 300 K nothing changes.
- **Changed results.** Silicon's hole ionisation has two field ranges; with
  the phonon factor they no longer met at 4·10⁵ V/cm away from 300 K, and the
  coefficient jumped there. The limit now moves with the factor. Breakdown
  voltages of a 10¹⁶ cm⁻³ junction rise by 0.3 % at 350 K, 0.8 % at 400 K and
  2.5 % at 600 K; none at 300 K.
- The templates that run in time say which button starts them (`⏱ Transient`,
  F6): `▶ Run` solves their bias point.
- A netlist or a transient source knows a thyristor's and an IGBT's terminals
  by their role; `semiagent.py assess` judges ruggedness runs (the energy
  against ½LI²·V_AV/(V_AV − V_DD), the temperature between two closed forms,
  the withstand time against its class).
- validate.py: section 52 (breakdown voltage from the gain: three
  semiconductors, an NPN's BV_CES, BV_CEO and BV_CBO, the GaN HEMT's plates, a
  voltage sweep through the knee and to a fold, a current drive from just below the
  breakdown, a power MOSFET swept in 4 V steps; 18 checks) and section 53
  (ruggedness: E_AS, a half-space's temperature, delayed breakdown, an HBM
  discharge into a diode, the TLP load line; 9 checks).
- **Turn-on numbers of a switching run.** Where the gate is turned off again,
  the on-current was read partly from that turn-off's falling edge, and t_r,
  t_d(on), di/dt and E_on went with it. `Circuit: switching times, Si power
  MOSFET` now gives 24.25 A (was 13.7), t_r 1.9 ns (0.77) and E_on 0.29 µJ
  (0.11), whatever time steps the run took. The double-pulse templates are
  not affected.
- **Fixed in the window**, found by clicking through every page, tab, menu
  and template:
  - Numbers. Changing one field of a contact, region, layer or profile rounded
    all the others: contact edges moved by a mesh line in 15 templates. The
    ideality factor of a lit solar cell left the photocurrent in (0.82; now
    1.00). A device saved in the small-signal AC mode could not be opened. The
    AC input of a bipolar was its emitter; it is the base. Forms and the run
    refuse `nan`, `inf`, negative dopings, ranges outside the face and domain
    sizes no device has.
  - Runs. Stop at the very start of a ruggedness run gave an error, or a
    verdict "FAILED" for a test that had not run; it says "NO VERDICT". AC runs
    and the state before t = 0 show their progress. A triangular mesh of more
    than 40,000 points per cross-section, which froze the window for minutes,
    is refused with the numbers to reduce. A sweep stopped before its first
    point says so, instead of `0 of 0 points converged`.
  - A new device takes nothing from the one before: its line cuts, AC and
    transient curves, results in the Analysis windows and the status line.
  - Files. Templates with a "/" in their name could not be saved under the
    proposed name. Exports that cannot be written say why. Results chosen in
    Open device, and a device in Open results, open. Errors in the program
    itself are in the run log, not only in a terminal.
  - Plots. A field that is the same everywhere is one colour, not stripes of
    round-off. Titles, axis labels and legends keep clear of each other in the
    I-V, Transient, AC, Field, Compare and Analysis plots, and are not cut off
    when a window or a strip leaves the plots little room. The 3-D view of a
    device loaded right after the start stays clear of the map beside it. The
    Analysis windows follow the theme and the text size, and open inside the
    screen.
  - Pages. All of them fit the editor panel, also with larger text: Defects
    and Solver ran past its edge, and fields shrank to three characters, or
    stayed short after the panel was made wider. Rows of controls above the
    plots wrap in a small window; the toolbar keeps all its buttons and the
    progress in sight (the device's name gets shorter). Tables are as wide as
    their texts. The red strip of a failed run shows all its lines. Ctrl+A
    selects all on Linux. Tk's own dialogs and the text under the mouse can be
    read in the dark theme, and the bright frames round some fields are gone.
  - `tests/gui_smoke.py`: five steps for these.

## 0.3.4 (2026-12-21) - the heat in time (electro-thermal transient, layers below a heat sink, Z_th); grains, process defects and statistical variability with a Monte-Carlo over seeds; runs that repeat bit for bit

- Runs that continue from the previous solution: one that fails is
  solved once more from equilibrium by itself (as Run → Forget solution),
  and the status bar and log say so; a continued sweep or AC run checks
  its start the same way. A run goes on from the solver's state only while
  the core still holds this device's mesh and contacts (another device
  left in the core used to be solved and reported as converged). The
  core no longer takes a state with NaN in it for converged (the update
  norm's fmax passed over NaN): such a sub-step fails. Before, a run going
  on from a state that did not fit showed NOT CONVERGED in 0.0 s until
  Forget solution. `tests/gui_smoke.py` checks all three.
- The same run gives the same result every time. The core's parallel
  sums (dot products, norms, the Anderson acceleration of the Gummel
  loop, the generation totals) used OpenMP `reduction(+)`, which adds the
  threads' partial sums in the order the threads finish: the last bits
  changed from run to run, and a solve not far from failing took another
  path each time - the Tunnel FET template from equilibrium took 117 to
  343 Gummel iterations on 4 threads, and the same run could fail once and
  pass the next time (after Forget solution). The sums now add fixed blocks
  in a fixed order: the same bits on every run and with any number of
  threads (the Tunnel FET: 112 iterations each time on 1, 2 and 4 threads).
  A device above 16 384 nodes still depends on the thread count through its
  ILU blocks, the same for every run on one machine.
- A new device starts from equilibrium, and a blue strip above the plots
  says so until the next run: after start-up, a template (also the one
  loaded again), a variant or a device file.
- The red strip of a failed Run (not avalanche) has a **Run again from
  equilibrium** button: the bias point once more from equilibrium on
  another, careful path - running the normal path again would fail the
  same way. When gates and other terminals both change, the terminals go
  first, then the gates; the sub-steps start at half the normal length
  (50 mV, 150 mV with Newton) and grow by at most 2x, without the sweep
  predictor; twice the Gummel iterations, and the loop waits 150
  iterations, not 60, for its residual to halve; with impact ionisation or
  band-to-band tunnelling six failed sub-steps in a row, not three, end
  it, and a failed sub-step below 1 mV ends any path. The Tunnel FET
  template with its gates at 1.5 V: the normal path fails (the Gummel
  loops of the drain's first sub-steps stop gaining within 60 iterations),
  the careful one solves in 19 s. Core `api3_set_careful`.
- The heat in time (electro-thermal transient). Sweep page → Transient →
  **Heat in time** (agent `transient DEVICE --heat "Drain=..."` with
  `--heat-dt`, `--heat-start steady` and `--heat-stop`; device files
  `transient.heat`): the lattice temperature map is stepped with the
  device. Each time level's heat drives a step of the heat equation
  ρc(T) ∂T/∂t − ∇·(κ(T)∇T) = H, and the new map goes into the models for
  the next level; a step that would move a node by more than max ΔT/step
  (2 K) is cut and taken again. The heat capacity c(T) is Palankovski's law
  (Si, Ge, GaAs, InP, SiO2, Si3N4; 4H-SiC and GaN fitted to c_p at 300 and
  600 K and the Dulong-Petit limit). The run starts at the ambient (a pulse
  into a cold device) or from the t = 0 bias point's own steady map. The
  Transient tab's **Temperature** panel shows the hottest node, the
  heat-weighted mean rise and the heat made; the time slider shows each
  snapshot's map (3D Slicer, `lattice T`); results files keep `tr_Tmax`,
  `tr_Tw`, `tr_Ph`, `tr_Pout`, `tr_Eth`. A run stops when the hottest node
  passes 1500 K, or the set `heat.Tstop`, and says the device runs away.
  The heat made equals the heat stored plus the heat out of the sinks to
  rounding (the agent's `heat.energy`).
- The temperature map in the models. Each semiconductor node takes a
  copy of its material at its own temperature (rounded to 0.05 K, up to
  16 384 copies): band gap, densities of states, n_i, mobility, saturation
  velocity, impact ionisation, lifetimes. The current between two nodes at
  different temperatures follows the quasi-Fermi levels (no current at
  equilibrium however the temperature varies). Used by the heat in time and
  by the new self-heating check box **temperature map in the models (each
  node at its own T)** (`solver.selfheat.local`): Run solves the bias point,
  puts its heat map into the models and solves again until no node moves by
  more than 0.05 K - not one uniform device temperature as before.
- Layers below a heat sink: a sink's value can list the die, the die
  attach and the package below the contact, then the R_th below the last
  one, e.g. `Drain=248um Si + 50um solder + 1.27mm Cu + 0.14`. They store
  and carry heat in a 1-D chain of sub-layers under the contact (no
  current), in the steady heat map, the self-heated bias point, the heat in
  time and Z_th. Materials: Si, SiC, GaN, GaAs, Ge, InP, Cu, Al, Mo, Ag,
  solder (SAC305), SnPb, AuSn, silver sinter, AlN, Al2O3, Si3N4, thermal
  grease, FR4; thicknesses in nm, um, mm or mil.
- Analysis → **Thermal impedance Z_th at this bias** (agent `zth DEVICE
  --sinks "Drain=..."`): the hottest node's rise over the power after the
  present solution's heat is switched on at t = 0 - the datasheet's
  single-pulse Z_th curve - with the steady R_th and a Foster RC network
  fitted to it (R_i ≥ 0 by non-negative least squares); die values when the
  Sweep page names a power device area.
- Five templates in the new group **Electro-thermal (heat in time)**: a
  MOSFET short circuit (25 V for 10 µs, 84 A: 386 K at the end of the
  pulse, the current 16 % down), a PiN diode surge current (300 A, 10 ms
  half-sine: 422 K after the peak), an NPN that runs away in time (warms for
  30 ms, then 400 to 900 K in 12 µs) and the same NPN on a good heat sink
  (settles at 304 K), and the Z_th of a power MOSFET die on a TO-220 tab
  (4.15 K/W steady, 0.46 K/W at 1 ms).
- `validate.py` section 50 (13 checks): a uniform 350 K map against the
  device built at 350 K, no current at equilibrium across a 300 to 400 K
  gradient, Kirchhoff, Z_th of a bar and of a layered bar against the exact
  series, the energy balance, the heated start, a PiN's heat in time to its
  steady state against the self-heated bias point, runaway against a stable
  sink, the Foster fit. `tests/test_agent.py` and `tests/gui_smoke.py`
  check the new commands and windows.
- Grains (Defects page → **Grains (polycrystalline films)**; device files
  `meta.grains`): the metal of a contact or a semiconductor region cut into
  Poisson-Voronoi grains of a mean size (equiaxed, or in columns along an
  axis), from a seed. A metal grain takes a work function: from its
  orientation (sets TiN 4.6/4.4 eV 60/40 %, TaN, MoN after Dadgour et al.
  2010, or your own list) or a Gaussian spread σ around the contact's own
  (Schottky barrier patches). The core holds a work-function shift per node
  (`api3_set_dwf`), used wherever the contact's work function is: the gate
  condition, the Schottky barrier, thermionic emission and tunnelling. A
  semiconductor's grain boundaries are sheets of gap states (D_it across
  the gap, or N_t of an acceptor and a donor level at midgap: Seto's
  trapping boundaries), on each node's share of the boundary's true area
  (the staircase of mesh faces projected on the boundary's normal). The
  run log says what was drawn.
- Variability (Defects page → **Variability**; `meta.variability`), from
  one seed: random discrete dopants (a Poisson number in every control
  volume, each dopant's charge spread over a cloud of half the mean dopant
  spacing, after Sano et al. 2002; the dopants kept exactly), rough gate
  edges (Gaussian-correlated edge profiles of an rms and a correlation
  length; each node's gate area covers the moved edges, and the source and
  drain doping can follow them) and a rough gate oxide (the thickness as a
  correlated field, each node's gate capacitance scaled). Rough edges and
  oxides need the rectangular mesh.
- Analysis → **Monte-Carlo over seeds** (agent `mc DEVICE --seeds N`): the
  device's sweep once per seed, every seed moved on by 0, 1, 2 ..., as a
  comparison grid (2-36 seeds) with the view **Spread over seeds**:
  histograms and the mean, σ and range of V_th, SS, I_on and I_off (in
  decades), BV and R_on. The agent writes `mc.csv`, `mc.json` and `mc.png`
  (and the grid, which Compare devices opens with its results); `run`
  lists what each random part drew.
- Process defects (a new library category): epitaxial spike (the n+
  substrate's dopant up into the epitaxial layer, a cone), doping spike
  (p+), diffusion pipe (emitter dopant down a dislocation), seam (a sheet
  of states where growth fronts meet) and keyhole void (left in a trench
  fill). New shapes cone and ellipsoid; a doped defect of any shape sets
  its own doping in place of the host's.
- Five templates in the new group **Grains, process defects &
  variability**: a 45 nm NMOS with a TiN gate of 10 nm grains (16 seeds:
  V_th 0.326 V, σ 25 mV - Dadgour's estimate for 16 grains is 24.5 mV),
  the same NMOS with random dopants and rough gate edges (σ 18 mV, the
  mean 12 mV below the smooth device), a poly-Si resistor whose grain
  boundaries trap carriers (3.7 MΩ at 50 mV against 22 kΩ for
  single-crystal silicon), a Schottky diode on a patchy metal (σ 0.1 eV:
  J0 200 times higher, ideality 1.61 against 1.11) and a p+n diode with
  an epitaxial spike 3 µm into its drift layer (BV 36.0 V against
  51.9 V).
- `validate.py` section 51 (17 checks): a work-function shift on every
  gate node against the same shift of the gate voltage (6e-14 V), the
  barrier of trapping grain boundaries against the exact sheet-charge
  solution (Seto's depletion approximation plus the Debye tail: −0.16 %),
  their area and states, a tilted boundary on a staircase mesh (−0.08 %),
  random dopants (the Poisson draw, the dopants kept, the counts'
  variance), the same and another seed, a TiN gate's 60 % share, rough
  edges and surfaces (rms, autocorrelation), a rough gate's area and oxide.
  `tests/gui_smoke.py` and `tests/test_agent.py` check the new pages,
  device files and the `mc` command.
- A DC Newton step that ends with a quasi-Fermi level outside the span
  of the terminals' levels (impossible without generation: the maximum
  principle) has it clamped and is solved again. The inversion electrons
  of a MOS capacitor - a floating population, a nearly singular mode of
  the Jacobian - settled up to 1000 times too low on a gcc 15 build (the
  compiler of GitHub's Ubuntu runners), and `validate.py` section 12
  failed there; gcc 13 and gcc 15 now agree to 5 digits. Not with light,
  impact ionisation, band-to-band tunnelling, a temperature map or in a
  transient. Newton also takes a step at its round-off floor as
  converged only with freshly factored Jacobians.
- Terminal currents keep more digits. The band-edge difference along a
  mesh edge no longer carries the last digit of ln N_c, which a gcc 15
  build rounded one way in the equations and another way in the terminal
  currents: 2.3e-16 A at each n+ contact of the 100 nm planar NMOS of the
  short-channel grid (0.14 % of its off-state current), 1.5e-6 of the
  collector current in the sum over a BJT's terminals at V_BE 0.55 V
  (now 2e-9). `validate.py` sections 8 and 24 failed there on it.
- `validate.py`: section 50's zero current with a temperature gradient is
  compared with the state's resolution floor (a gcc 15 build gives 1.6e-19
  A, gcc 13 5e-25 A), section 29's netlist against the built-in circuit to
  5e-4 (the two take a few different time steps after code changes).
- The I-V summary (I-V tab, agent) no longer finds a tunnel (Esaki) peak in
  currents under the resolution floor or above 3 V (the snapback of a
  breakdown, sorted by voltage, looked like a peak and a valley), and the
  agent no longer fits a diode ideality to the branch that broke down (a
  reverse sweep's noise reported a peak-to-valley ratio of 1e284; a knee
  traced by current an ideality of 0.5 or 1.5, which also hid the reverse
  current).
- A transient driven only from an insulated gate (e.g. a gate pulse with
  the drain held) no longer reports a reverse-recovery time and charge for
  the gate: the gate current is the displacement current of its oxide.

## 0.3.3 (2026-12-17) - CMOS accuracy (poly-gate depletion, boron penetration, 45 nm high-k/metal gates, non-local impact ionisation); SiGe relaxation and stress at the device's width; hot-carrier ageing fitted to measurements; field plates; the thyristor's gate swept through latching

- Poly-silicon gates (Contacts page: a face gate's **Poly gate (cm⁻³)**;
  agent `cons[...].poly`): the gate's own surface depletes (or accumulates) under
  the gate charge. The core solves the 1-D Poisson equation in the poly at
  each gate node: V_G' - ψ_s = Q/C_ox + ψ_poly(Q), with
  Q = s·√(2qε N V_T)·√(e^-u + u - 1), inside Newton (no poly inversion). The
  n+ poly NMOS at 65 nm loses 11 % of its on-current (461 against 517 µA/µm),
  the p+ poly PMOS 8 % (327 against 356); `validate.py` checks the gate drop
  against the closed form to 1e-4 V.
- Boron penetration through a thin gate oxide (`main.boron_penetration`):
  boron from a p+ poly gate through the oxide during an anneal (diffusion in
  SiO2 after Aoyama et al. 1993/1995, segregation 0.3 at the poly side, the
  time-lag slab solution; fluorine speeds it, nitrogen slows it - factors of
  the template, marked as assumptions) and the dose that reaches the channel,
  spread over a depth. Template variant: 8e11 cm⁻² from BF2 poly on plain SiO2
  after 30 min at 1000 °C moves the 65 nm PMOS's |V_th| by 34 mV and triples
  its off-current.
- 45 nm high-k / metal-gate set: `45nm NMOS, high-k/metal gate` (0.7 nm SiO2
  + 2.0 nm HfO2, EOT 1.05 nm, TiN 4.15 eV: 821 µA/µm on, 6.7 nA/µm off at
  1.0 V, gate 0.8 nA/µm), `45nm PMOS, high-k/metal gate` (572 µA/µm, gate 0.3
  pA/µm), each with a 1.2 nm SiON + poly twin (the gate current 16 times
  higher), and `45nm CMOS inverter, high-k/metal gate`. `65nm PMOS, p+ poly
  gate (depletion, boron penetration)` with metal and boron variants.
- Implant profiles: a Pearson IV shape (`pearson4`, kind "pearson":
  range, straggle, skewness and kurtosis) as well as the Gaussian, with the
  dose kept in the silicon; `tools/range_table.py`, a small binary-collision
  range calculator and an SRIM table reader, to fill the range table.
- Non-local impact ionisation (Solver page: **Impact ionisation non-local**,
  agent `solver.ii_nonlocal`): carriers need a distance to heat up, so the field
  that drives ionisation relaxes along the current, λ u·∇F_eff + F_eff = F,
  λ = v_sat τ_w (32 nm electrons, 21 nm holes); carriers entering from a
  contact, an insulator or the domain's edge start cold. A wide p+n junction
  barely changes (51.4 against 51.8 V); a 100 nm intrinsic layer breaks down
  8 % higher (7.32 against 6.79 V), the dead-space effect. Its knee is not
  traced by a current drive; the breakdown voltage is then where the run
  stops.
- SiGe relaxation (Regions page, Strain row: **SiGe relaxed**, agent
  `strain.relax`):
  a fraction of the misfit relieved by dislocations, or `mb`, the
  Matthews-Blakeslee equilibrium (h_c 13.4 nm for Si0.8Ge0.2; the strain a
  thicker film keeps falls as ln(h)/h). The 65 nm PMOS's eSiGe stress -0.35
  GPa when fully strained, -0.13 GPa with `mb`.
- Stress at the device's width (**3-D at the device's width**, agent
  `strain.full3d`):
  the stress solve runs in 3-D across half the device's width (Lz) between
  trenches of oxide (width, depth and an optional intrinsic stress, ~-0.3 GPa
  for HDP oxide), and the device gets the stress averaged over its width. A 1
  µm wide device matches the plane-strain solve to 0.1 %; at 100 nm the stress
  liner's σxx rises 7 %, and a -0.4 GPa trench turns the across-width
  stress from -0.06 to -0.18 GPa.
- Hot-carrier ageing fitted to a measurement (*Analysis → Hot carriers*:
  **Measured ΔV_th**, **Fit K, n to measured**; agent `hot ... --fit
  file.csv`): K and n of the ageing law found from measured ΔV_th(t) at the
  stress bias, through the device's own damage-to-ΔV_th relation (simulated,
  not linearised), Gauss-Newton on log ΔV_th; n can be kept. Data made with
  K 4e11, n 0.5 come back as 3.91e11 and 0.497 (rms 0.013 decades).
- Field plates: `Field plate: planar p+n junction edge` - the anode's metal
  run on 3 µm past its window over 400 nm of field oxide raises the edge's
  breakdown from 39.9 to 44.8 V (75 % to 84 % of the parallel-plane
  junction's), the peak field moved from the junction's curve to the
  plate's end; a no-plate variant. `Field plate: LDMOS drain extension
  (off-state)` - a lateral DMOS whose drift (1.4e16 under 400 nm of field
  oxide: 2.1e12 cm⁻², twice the RESURF dose) breaks down at 56.4 V at the
  oxide's source-side edge; the gate run on 3 µm over the field oxide raises
  it to 130.8 V. At the RESURF dose (variants C and D) the drift holds 153 V
  by itself and the plate costs voltage (136 V: a new peak at its end, more
  of the voltage on the drain side) - plates pay where the drift is above
  RESURF. Plates on the GaN HEMTs are not in this release: their off-state
  does not converge above ~20 V yet.
- The thyristor's gate is swept through latching: `RW: BT151 thyristor`'s
  sweep now follows the I-V curve by arc length (Sweep page: Drive = **arc
  length**, Keller 1977) - the gate voltage turns back at the latching point
  and the sweep goes on along the latched branch: 74 of 74 points in about 40
  s, V_GT 0.62 V, still latched at V_G = 0 (1700 A/cm²). Any sweep can use it
  (an S-shaped or snapback curve).
- Sweeps through an avalanche knee have a budget (`KNEE_FAILS`, 12 failed
  solves) and climb by current after two failed retries: the NPN avalanche
  BV_CES template's sweep takes 261 s instead of 690 s, with the same BV.
- Solver: Newton no longer accepts a state reached with reused factors
  whose residual has grown more than 1e5 times above its best. Before, a
  large final ("polishing") step there was taken for the round-off stirring
  of a floating region and skipped. In a MOS capacitor at threshold (an
  inversion layer with no contact and no recombination), those steps let the
  electrons' quasi-Fermi level drift ~0.2 V a step until the layer had
  emptied (the residual grew 2e7 times or more), and the surface potential
  came out 6 mV high: on Windows CI (`validate.py` section 6), and here in
  4 of 81 slightly shifted grids and gate voltages. Now such a step fails
  and the Gummel loop takes over: 0 of 81. (Real stirring, at a Schottky
  contact, stays below ~750 times.)
- Agent: `check` notes a poly gate, the stress options and the non-local
  ionisation; `run` prints the stress solve; `--set strain.relax=mb` and
  `strain.full3d=true` work on a device without a strain section.
- validate.py: section 48 (16 checks: the poly gate's drop against its
  closed form, the Pearson IV moments and an anneal's added variance, the
  boron penetration series and its steady limit, the non-local ionisation on
  a wide and a thin junction, the 45 nm currents and the SiON twin's gate
  current, the poly and boron shifts at 65 nm) and section 49 (9 checks: a
  relaxed SiGe film, Matthews-Blakeslee, the 3-D stress against plane strain
  and with a stressed trench, the ageing fit's round trip, the thyristor's
  arc-length sweep): 522 checks, 638 with the 116 templates.
  `tests/check_release.py` runs sections 48 and 49 too; `tests/test_agent.py`
  section 21 (the new device-file keys, `check`'s notes, the measured-data
  reader, the Pearson IV moments, the new templates); a GUI smoke step for
  the poly gate, the device-file options, the ageing fit and the thyristor.
- Docs: the manual's and the physics overview's 0.3.3 sections, the agent
  guide, the sources (Huang & Arora, Aoyama, Mistry, Robertson, Okuto-Crowell,
  Hayat, Matthews-Blakeslee, People-Bean, Hobler, Baliga, Ludikhuize, Keller);
  the physics overview's film eigenstrain is -σ0(1 - ν)/E (biaxial).
- Theory guide (`docs/theory/`): 0.3.3's models derived with worked
  examples - non-local impact ionisation (chapter 3), poly depletion and
  high-k stacks (4), the knee budget and the thyristor's gate by arc length
  (6), Pearson IV profiles, boron through the gate oxide, relaxed SiGe, the
  3-D stress and the ageing fit (9), field plates and RESURF (11); chapter 12
  maps sections 48 and 49. Chapter 9's film eigenstrain corrected to
  -σ0(1 - ν)/E, as the code has always had it.

### Fixes since 0.3.2 (already on GitHub's main)

- Transients: where BDF2's history would leave less than 10 % of a trace
  carrier's density (below 1e-4 of the local n + p + |N|, collapsing by more
  than ~10 times a step: the last electrons swept out of a photodiode's
  absorber once its light goes off), that node's storage term moves to
  backward Euler (a smooth blend, entirely below 5 %, so that runs a
  round-off apart stay a round-off apart). BDF2 asked for a negative
  density there, which Newton cannot reach: the light-pulse template had 20+
  failed Newton solves after the light went off, and with a core built by
  gcc 15 (GitHub's Ubuntu 26.04 runner) it stopped on a state that is no
  solution - a false current of 21 A against 41 µA, which failed the GUI
  smoke test. Now no solve fails and the run takes half the time; the same
  pulse through a 50 Ω load, which glitched after the light went off, gives
  41.3 µA with a 3.5 ns rise. `validate.py` section 47 checks the failures
  (497 checks, 607 with the templates); the theory guide's chapter 7
  explains it.
- `validate.py` section 33: the 2 V point of the uniform-field check compares
  the current inside the intrinsic layer with q∫G(F)·window dx (0.01 %). Its
  terminal current, 2e-5 A/cm², is under the 1e19 contacts' resolution floor
  (35-160 % of it, the core's own estimate) and moved by -7 to +5 % with the
  mesh and the CPU, so the old 5 % tolerance failed on GitHub's CI runners. All
  four voltages now use a 1 % tolerance; 4-8 V still read the terminal current.
- Docs: `CITATION.cff` (GitHub's "Cite this repository") brought up to 0.3.2 -
  released 13 Dec, 110 templates, 496 checks, the 0.3.1 and 0.3.2 models in
  its abstract; the README opens with what is new in 0.3.2 (the history is in
  this file) and a CI badge; two incomplete citations in `docs/SOURCES.md`
  completed (the 4H-SiC channel mobilities: Vidarsson et al. 2023, Kimoto et
  al. 2004); the manual's and Help's template and check counts.
- Docs: a theory guide in `docs/theory/`, twelve chapters that go model by
  model through what the program computes - bands and statistics, transport
  and mobility, generation and recombination, contacts and interfaces, the
  discretisation (the Scharfetter-Gummel flux derived, terminal currents and
  their resolution), the solvers, time, circuits and AC, light and heat,
  process, strain and hot carriers, memory and tunnel devices, the numbers
  taken from a solution, and every section of `validate.py` - each with the
  equations, the parameter values in the code, a worked example to redo by
  hand against the simulator, where it is in the code and the checks that
  test it. Linked from the README and `docs/PHYSICS.md`. The manual's row for
  section 33 gives the avalanche diode's temperature coefficient as a range,
  +10 to +13 mV/K (it said +10.7): the breakdown voltage is extrapolated at
  the runaway and the coefficient came out 10.3 on one machine, 12.7 on
  another.

## 0.3.2 (2026-12-13) - memory cells (NAND floating gate, charge trap, 6T SRAM); band-to-band tunnelling along paths (Esaki diode, tunnel FET); stacked GAA nanosheets and nanowires; a soft-recovery diode; sweeps through the avalanche knee; real contacts on the SiC JBS; solver fixes

What was planned for 0.3.3 is in this release too (the roadmap now ends at 0.3.4).

- Memory cells (new module `semimemory.py`, *Analysis → Memory cell…*,
  `semiagent.py memory`). Each column of the gate stack gets its own
  tunnelling currents (Tsu-Esaki with WKB, direct and Fowler-Nordheim,
  electrons and holes) from the solved cell. A floating gate (a floating
  equipotential whose charge is set) is programmed and erased in time
  (steps of at most 5 mV of floating-gate potential), V_th from transfer
  curves and the coupling relation; ISPP; retention at a bake. A silicon
  nitride trap layer captures the carriers that tunnel into its bands and
  loses them by Poole-Frenkel emission and trap-to-band tunnelling (electron
  traps with a spread of depths, hole traps, recombination; emitted carriers
  captured again on their way and held at the layer's edges unless they
  tunnel out). The 6T SRAM half-cell gives the hold and read butterflies,
  their static noise margins (Seevinck), the read bump, the trip point and
  the bit-line write margin. A stored charge can be set for a plain Run or
  Sweep and travels with the device file.
- Memory templates (a new group): `NAND flash: floating-gate cell` (12 nm
  Al2O3 inter-poly dielectric: coupling 0.55, program 18 V 1 ms to V_th
  3.79 V, erase -18 V to -2.81 V, window 6.6 V, ISPP slope ~1, no retention
  loss through an ideal oxide) and its 20 nm IPD twin (coupling 0.45, window
  3.7 V); `NAND flash: charge-trap cell (TANOS)` (program 17 V 1 ms to 5.97
  V, erase -17 V 10 ms to 2.43 V, window 3.5 V, -2.7 V after 10 years at
  85 °C) and `(SONOS)` (2 nm tunnel oxide, +-10 V: window 3.2 V, the erase
  saturated by the gate's electrons, 88 % of the charge gone in 10 years);
  `6T SRAM cell (65 nm, half-cell)` (hold SNM 419 mV, read SNM 209 mV, write
  margin 0.175 V) and its cell-ratio-1 twin.
- Band-to-band tunnelling along non-local paths (Solver page; models bit
  13, `btbt_nonlocal`): each node follows the band edges along the field to
  where the conduction and valence bands reach each energy of its cell, and
  each path gets Kane's two-band WKB integral of the real band profile; the
  net rate couples the occupations at the two ends and enters Newton
  implicitly. Forward tunnel current (Esaki) and its valley come out; the
  local models have neither. The I-V tab and the agent read a tunnel
  diode's peak, valley, peak-to-valley ratio and negative resistance.
  Templates: `Esaki tunnel diode (Ge)` (peak 160 A/cm² at 0.08 V, valley at
  0.34 V; A/B with the local model) and `Tunnel FET (Si, double gate)` (SS
  38 mV/dec).
- Stacked gate-all-around FETs: `GAA nanosheet stack (3 sheets)` (three 30
  x 5 nm sheets, L_g 12 nm, inner spacers, 104 µA per stack at 0.7 V, SS 80
  mV/dec) and `GAA nanowire stack (3 wires)` (three 8 nm wires, 38 µA, SS 77
  mV/dec), A/B twins at the same pitch, full 3-D on the prism mesh.
- Loading a template sets the Solver page and the sweep options back to the
  defaults every template is made and checked with (300 K, the iteration
  limits and tolerances, the automatic solver, C-V, mesh refinement, continue
  from the previous solution) and the Results log lists what it changed: a
  temperature, the Gummel solver or C-V left from the device before could
  stop a template from converging. Every template's bias point was run one
  after another in one session over such leftovers: all 110 converge.
  `tests/template_cycle.py` does this on any computer (`--sweep` runs what
  F6 runs, `--reverse` the menu backwards; a breakdown sweep whose last
  points past the knee do not converge, as the BJT design templates' open-base
  sweeps end, counts as passed). Every template's own sweep, transient or AC
  run that way: all pass (the C4D's 39-minute sweep checked on its own)
  but the thyristor's gate sweep (2-3 points at latching, 0.62-0.75 V, as
  in 0.3.1; its description says so).
- Curved or slanted outlines (a corner radius, a tapered side, a round wire)
  on the rectangular mesh become staircases of mesh cells: the Results log
  says so when such a device opens or its mesh is switched to rectangular,
  and the agent's check warns (`mesh.staircase`, with the mesh step over each
  outline). All 8 templates with such outlines already use the triangular
  mesh.
- Halo V_th roll-off grid: the 65 nm NMOS at L = 30-130 nm with and without
  the halo, now each at V_D = 0.05 and 1.2 V (20 cells, results included),
  and a `V_th and DIBL vs L` view (constant-current V_th at 100 nA·W/L). With
  the halo the linear V_th rises from 0.25 V at 130 nm to 0.39 V at 30 nm as
  the gate shortens - the reverse short-channel effect the halo is there for,
  not a mesh effect (the rectangular and triangular meshes agree within 6
  mV); at V_D = 1.2 V it peaks at 45 nm (0.29 V) and falls at 30 nm, where
  DIBL (108 mV/V) wins. Without the halo V_th falls all the way.
- Light view (*Analysis → Light: where it enters and what it makes…*, the
  Solver page's `Show the light…`, `semiagent.py light`): the section along
  the light with the incoming, shaded and reflected light, the generation it
  makes, the 1/α depth, the generation and absorbed share against depth, and
  the transient's light pulse; the absorbed fraction and the most a full
  collection could give (A/W).
- Template `Transient: photodiode light pulse (BPW34 class)`: a 20 ns pulse
  of 850 nm light into the BPW34-class PIN at −5 V gives 41.4 µA, 1.5 ns rise
  and fall, 98.4 % collected; at −1 V (A/B) 36.5 µA, 7.0 / 11.8 ns, 94 %.
- Transient: a `max step` field (the Transient page, `transient.dtmax`); a
  light pulse limits the step to a hundredth of the pulse and half its
  shortest edge unless it is set; a time level far from the step's own
  extrapolation (more than its local error scale; a false Newton solution
  on a step much shorter than the history) is solved again with a shorter
  step. A transient on a device the window has just set up starts from its
  solved DC state, as the agent and the comparison grid start it: from the
  unsolved initial guess a circuit's operating-point search crawled (the
  MOSFET double-pulse templates spent over 10 minutes before their first
  step and looked stuck; now about 10 s).
- A knee with snapback that the sweep climbs by a current drive (the NPN
  avalanche template's BV_CES: the voltage falls back to ~32 V while the
  current rises) gives the snapback's trigger as BV, 34.3 V; it read 22 V,
  a tenfold rise of the resolved leakage far below the knee. That sweep now
  goes on along the high-current branch to ~55 V and takes 10-15 minutes
  (0.3.1: 47 s, stopping at the knee); its description says so.

- Soft-recovery diode in circuit netlists: `Dname a k model=lm tau= tm= [is= n= cj=]`
  (Lauritzen and Ma 1991). The stored charge is split into q_E and q_M with an
  internal node q_M/T_M, so the reverse-recovery current tails off with
  τ T_M/(τ + T_M); its DC is the plain diode's. Every transient with a recovery
  now also gives the Lauritzen-Ma diode that recovers like it (`lm_tau`,
  `lm_tm`; `main.lm_fit` from I_F, di/dt, I_RM and the tail's decay), shown in
  the Results log and in the agent's assessment (`compact.lm`). A netlist with
  diodes and no device ports finds its operating point.
- Templates (110 now, with the ones above): `Transient: PiN recovery, snappy (40 um drift)` (I_RM
  −22 A, softness 0.68, fitted τ 391 ns, T_M 43 ns) and `... soft (100 um
  drift)` (softness 2.6) as A/B twins; `Circuit: double-pulse test, Si power
  MOSFET, soft-recovery diode` (E_on 7.05 µJ and a 34.7 A peak against 7.53 µJ
  and 40.7 A with the plain diode of the same charge). `NMOS`, `PMOS` and
  `CMOS Inverter (0.25um)` gain an A/B variant built from implants (halo, LDD,
  spacers) by the 0.3.1 process tools.
- Breakdown: a voltage sweep with impact ionisation or band-to-band
  tunnelling on now goes through the avalanche knee. Steps towards breakdown
  are solved with the generation's exact derivatives in the Newton Jacobian
  (lagged, a leakage at the current floor let an unsettled multiplication
  pass, and no step into the knee converged from it); a failed point is
  solved again in smaller steps, and where those stall too, by a jump past
  the knee and a voltage step back; once a point lands past the knee, the
  knee is traced back down from there by a current drive and put in order
  before it, and a converged point just before it whose current the trace
  reaches at a lower voltage (a false, unsettled state) is dropped; a failed
  point followed by a converged one is solved again from that one. The I-V tab reads BV where that current is 100 times its value before
  the knee: the p+n template 51.8 V against the ionisation integral's 51.9 V
  (it used to stop with failed points and extrapolate ~52 V); the 1N4148
  template now sweeps to −121 V, 82 points all converged, BV 115.9 V (the 1-D
  integral: 116 V). The red strip's `Trace breakdown` starts its current at
  300 resolution floors at least (from round-off level a current drive cannot
  follow its own current).
- Contacts that share a net are judged settled against the net's flux, not
  each its own: the C4D template's Schottky fingers (1e-23 A each next to
  1e-2 A on the p⁺ stripes) stalled the reverse sweep at −3.6 V with
  thermionic emission and barrier tunnelling on. The C4D template now uses
  those real contact models: −1400 to +2 V, 33 of 33 points (about 40 minutes
  on 4 cores), 1020 A/cm² at +2 V, ideality 1.01.
- Fermi-Dirac statistics on the Gummel loop: in a large degenerate device the
  potentials settled while the currents kept moving at the factors' rounding
  (~1e-12 of the flux); such steps are now accepted. The LM2940 template with
  Fermi-Dirac on converges (it stalled at 40 mV): the bias point in 37
  iterations, the dropout sweep 21 of 21.
- Agent: `assess` on an `ac` folder (f_T against g_m/2πC_in and against the
  transit limit, g_m/I against q/kT, C_in against C_ox·A, f_max, a one-port's
  conductance and diffusion capacitance) and on a self-heated bias point
  (settling or runaway, the energy balance, the thermal loop gain, R_th
  against the sinks, T_max against the material's rating). `ac` writes
  device.json. `run` reports `sweep.traced_points`; results carry `idrv`.
- The drawer fits its width from 340 px: button grids of regions, implants,
  layers, contacts and defects flow into as many columns as fit, the implant
  form has at most three fields a row, the mesh and strain rows wrap.
- The rectangular-mesh failure of a shaped planar MOSFET reported on 0.3.1
  did not show here (all 22 MOSFET templates run and sweep on the box mesh);
  it waits for the device file.
- validate.py: section 44 (13 checks: the Lauritzen-Ma fit, the two PiN
  recovery templates and their fitted diodes, the LM2940 with Fermi-Dirac, the
  C4D's contact net, a p+n diode's knee and BV); sections 27 and 40 compare two
  solve paths to 1e-7 / 1e-6 instead of 1e-9 / 1e-8 (another CPU's round-off);
  section 41 follows the 1N4148 through its knee. 452 checks (552 with the
  templates). tests/check_release.py runs sections 27, 40-44 and reports the
  1N4148's BV; tests/gui_smoke.py has a 0.3.2 step (the knee in the GUI).
- validate.py: sections 45 (10 checks: the Esaki diode's peak, peak voltage
  and peak-to-valley ratio, the local model against the non-local one, the
  tunnel FET's swing and current, the GAA stacks' currents) and 46 (15
  checks: Tsu-Esaki/WKB against Fowler-Nordheim, the floating gate's V_th
  against its coupling relation, the window, the ISPP slope, retention, the
  TANOS window, the SRAM margins).
- validate.py: section 47 (19 checks: the halo grid's V_th and DIBL against
  the gate length, a fresh solve against the bundled cell, rectangular
  against triangular mesh, no curved outline on a rectangular-mesh template,
  the Light view against Beer-Lambert, the photodiode light-pulse template,
  the transient's false-level guard): 496 checks, 606 with the 110
  templates. check_release.py runs sections 27 and 40-47 and every
  template's Run in one session; test_agent.py sections 19 and 20; GUI smoke
  steps for the memory window and for the template reset, the staircase
  note, the Light window, the light pulse and the halo view.

## 0.3.1 (2026-12-09) - plots you can zoom; fields on planes and along paths; process implants, strain and hot carriers; 65 nm planar CMOS

- Plots: the face-contact bars on the maps stay inside the plot after a zoom
  (up to 0.3.0 they were drawn unclipped and floated over or under the next
  plot). The electric field is computed per material (an oxide keeps its own
  field, eps_Si/eps_ox times the silicon's) and every material's critical
  field is known: from the ionisation integral of the solver's own
  coefficients for the semiconductors (it depends on the doping), from
  McPherson's thermochemical field for the insulators.
- Field & Mobility tab: an in-plane map (|E|, log10|E|, E / E_crit, the
  mobilities) with arrows and field lines, the field's components and the
  dashed critical field on the line plot; the 3D Slicer shows |E|, its
  components and E / E_crit.
- Contour lines on every map (the Lines menu): junctions, depletion edges
  (n + p = |N_net| / 2), equipotentials, iso-lines of the quantity shown -
  on the Structure, Current, Field, Bands and Slicer maps.
- Cuts along a path: the Bands, Current and Field tabs take a path you click
  on a map (or type, Points…) - straight segments or a smooth Catmull-Rom
  curve through the points - and plot along its length; the path is saved
  with the device. `semiagent.py cut DEVICE --path 'x,y,z; ...'` writes the
  bands, densities and the field along a path to a CSV.
- Structure tab: the net doping as a map (implants included) with the
  junction lines; hover reads the doping. Results tab: one line with the peak
  field, its share of the critical field, the ionisation integral along its
  field line and a breakdown estimate from that one solution (the line's
  field scaled like an abrupt junction's depletion layer: 19.7 V from 5 V
  reverse on the PN Diode, 20.8 V simulated).
- Process implants (Regions page → Implants; device files: `implants[]`
  with `species, energy, dose, tilt, rot, nrot, masks, sig_l, ann_T, ann_t,
  ann_f`): an ion (B, BF2, In, P, As, Sb), its energy and dose give the
  projected range and straggles (a range table, approximate: within ~15-20 %
  of SRIM - type the profile by its peak and depth for exact numbers); the
  beam tilts (a tilted ion that stops at depth d entered d tan(tilt) back),
  turns in 1, 2 or 4 rotations, and is shadowed by mask boxes such as the
  gate stack (h tan(tilt)) - a halo reaches under the gate edge, the far
  side stays in the gate's shadow. An anneal adds 2 D t to every variance
  (Fair's diffusivities) with a reflecting surface; recipe implants of one
  species are capped at its electrically active limit (As 3e20, B 2e20,
  P 5e20, Sb 1e20, In 8e17 cm-3). A mask edge on the cell boundary is open
  (the gate runs on).
- Strain: process layers above the silicon (Regions page → Layers: nitride
  liners, spacers, the poly gate; mechanical only) and SiGe regions (a Si
  region with a Ge fraction: its valence-band offset 0.74 x eV and its
  lattice mismatch). An elastic solver (cubic Si rotated to the device's
  [110] channel, isotropic films, plane strain for a 2-D section; about a
  second) gives the stress at every node; typed stress (σxx, σyy, σzz) is
  the override. The stress sets each axis' low-field mobility
  (piezoresistance, Smith 1954, saturating: x1.8 electrons, x3 holes at
  most) and shifts the bands (deformation potentials: the six Δ valleys,
  the two top valence bands, Boltzmann averages). The 3D Slicer shows the
  stresses, the mobility factors and the band shifts.
- Hot carriers (Analysis → Hot carriers: gate current and ageing;
  `semiagent.py hot DEVICE [--age T1,T2,..]`): the lucky-electron gate
  current (Tam, Ko and Hu 1984: image-force and oxide-field lowered
  barrier, the energy-relaxation length, redirection, the oxide's
  scattering) over the channel, with the carriers' energy relaxing along
  it and capped at the potential drop they crossed; a substrate-current
  estimate; hot-carrier ageing (Hu et al. 1985: interface traps
  dN_it = K [t I_D/W exp(-3.7 eV / q λ E)]^n placed under the gate, the
  monitor transfer curve solved again after each stress time; ΔV_th, Δg_m
  and the lifetime to 50 mV / 10 %). K and n are process numbers: fit them
  to your measurements.
- Six 65 nm planar CMOS templates built from their process (halo B or P
  tilted 30° in four rotations, extensions, spacers, deep source/drain,
  one spike anneal): NMOS (517 uA/um, V_th 0.37 V, DIBL 51 mV/V), PMOS
  (356 uA/um), a CMOS inverter (V_M 0.60 V), an NMOS under a tensile
  nitride liner (+5 % on-current), a PMOS with embedded SiGe (+18 %) and the
  inverter with dual stress liners and eSiGe - each with an A/B variant
  (without the halo, the liner, the SiGe, the strain). Analysis → Halo: V_th
  roll-off - the NMOS at five gate lengths with and without its halo (the
  reverse short-channel effect: V_th 0.29 → 0.40 V from 130 to 30 nm with
  the halo, 0.12 → 0 V without), results included.
- Fixed: the Layers page's strain row could not be laid out (Tk refused to
  mix grid and pack).
- validate.py sections 42 (fields, paths, implants) and 43 (strain, hot
  carriers, the 65 nm templates): 439 checks in 42 sections, 536 with the
  templates; the GUI smoke test and the agent test cover the new parts.

## 0.3.0 (2026-12-07) - small-signal AC and high-frequency C-V; Fermi-Dirac statistics; self-heating (phase 1); failed runs plain to see

- Small-signal AC (Sweep page → `Small-signal AC`, the AC tab; device files:
  `ac`; `semiagent.py ac DEVICE --in T [--out-terminal T] --f0 --f1 --ppd [--sweep T:V0:V1:N]`): the
  admittance matrix Y(f) of the device at its DC bias, from the coupled
  Newton system linearised at the steady state, (J + jωC) δx = b (the
  sinusoidal steady-state analysis of Laux 1985). Every model the Newton
  Jacobian lags (field-dependent mobility, tunnelling, the metal contacts,
  avalanche) enters through an exact sparse finite-difference matrix of its
  own (coloured columns), so the small-signal equations are the derivative
  of the DC equations; GMRES with a complex direct preconditioner (the
  program's sparse LU with six real unknowns per node) converges in 4-7
  iterations up to 1 THz. Factors are reused across frequencies, the setup
  across calls. From Y: f_T (|h21| = 1), f_max (Mason's U = 1), g_m, g_ds,
  C_gg, C_gd, C_in, C_rss and C(f), G(f) of a one-port. About 1.6 s per
  frequency on the 3-D NMOS template. With trap dynamics on, the deep levels
  answer at their own rates: C and G disperse with frequency (admittance
  spectroscopy, the conductance method).
- High-frequency C-V: a sweep's `Capacitances (C-V)` takes `at f (Hz)` (device
  files: `sweep.capf`; `semiagent.py run --cap --cap-f HZ`): the capacitance
  matrix at every point from small-signal AC at that frequency instead of
  quasi-statically - an MOS capacitor's inversion layer no longer follows
  at 1 MHz, so C stays at its minimum (C_ox in series with the depletion
  layer) in inversion. The C-V panel's title (and the agent's `iv.png`)
  names the frequency.
- Fermi-Dirac statistics (Solver page; `solver.fermi_dirac`; off by
  default): n = N_c F_1/2(η), p likewise. F_1/2, its derivative and its
  inverse from a table with Hermite interpolation (relative error ~1e-14
  against quadrature on η = −10…20). The degeneracy enters as a factor
  γ = F_1/2(η)/e^η of the effective densities of states: the
  Scharfetter-Gummel flux carries it as a band parameter (the generalised
  Einstein relation), the Poisson, equilibrium and metal-contact
  equations use the exact densities, and the Newton Jacobian has the
  derivatives. An n++/n junction's built-in potential is exact; degenerate
  templates move by 0.1-1 % (the NMOS's I_D +0.2 %, the GaAs HBT's
  collector current −70 %: its p+ base is degenerate, so fewer electrons are injected at a given V_BE). `check`
  suggests it for degenerate gated or floating layers (`stats.degenerate`)
  and says when band-gap narrowing is on too (`stats.fd_bgn`: Slotboom's
  model was fitted with Boltzmann statistics, so part of the degeneracy is
  counted twice).
- Self-heating, phase 1 (Solver page → `Self-heating of the bias point`,
  heat sinks `contact = R_th`; `solver.selfheat`; `semiagent.py run
  --selfheat "Drain=0"`; off by default): after the bias point converges
  the lattice heat equation is solved on the device's mesh - Joule heat of
  the electron and hole currents along their quasi-Fermi levels and
  recombination heat q·U·(φ_p − φ_n), together exactly ΣV·I (Wachutka
  1990 without the Peltier and Thomson terms); heat leaves through the
  contacts named as sinks (R_th per area to the ambient, 0 = held at it),
  adiabatic elsewhere; κ(T) = κ_300 (T/300)^−α per material (Si 148 W/m·K,
  α 1.3: Glassbrenner & Slack). Then the device is solved again at the
  ambient plus the power-weighted mean temperature rise until that settles
  (a lumped feedback: one temperature for every electrical model). The
  map: 3D Slicer → `lattice T`; the results give P, T_max, the device
  temperature and R_th = (T_max − T_amb)/P, and say when the heated bias
  point or the heat map did not converge (agent: `ok`, `why`). Sweeps and transients stay
  isothermal; a temperature map inside the electrical models, thermal
  transients (Z_th) and the coupled electro-thermal Newton are phase 2.
- A Newton fix that matters with the new models: on a device that is the
  same along z, the quasi-Fermi levels were rebuilt from the previous
  iteration's before the layers were made equal, which could undo a carrier
  update and stall Newton (seen with Fermi-Dirac statistics on); a failed
  step's restore now resets the degeneracy factors too.
- `validate.py`: section 38 (small-signal AC: a long diode's admittance,
  the DC limit, Kirchhoff, MOS high-frequency C-V, an NMOS's g_m, g_ds, f_T,
  capacitances, and a deep level's admittance spectroscopy: C(f) and the
  G_p/ω peak at ω = 2 e_n), 39 (Fermi-Dirac: F_1/2 against quadrature and
  Joyce-Dixon, the non-degenerate limit, an n++/n junction's built-in
  potential, a degenerate bar), 40 (self-heating: uniform heating of a bar
  against the exact parabola, a slab's thermal resistance, a heat sink's
  R_th, κ(T) against the Kirchhoff-transform solution, κ → ∞, the energy
  balance of a diode and an NMOS, the feedback). `tests/test_agent.py`
  sections 14-16, and GUI smoke steps for the AC tab, the high-frequency
  C-V and Fermi-Dirac with self-heating.
- Sweep page → Transient: the light pulse's row lay on top of the circuit
  netlist's editor (both on one grid row since 0.2.9); it now sits below the
  editor, which has scroll bars for long lines and long netlists, and the
  summary line under it wraps.
- The editor drawer keeps to its width: on a 1366-pixel-wide screen it cut
  off `Small-signal AC`, several Solver-page switches (Fermi-Dirac, trap
  dynamics, surface mobility), the heat-sink and c-axis notes and the
  Transient form's right-hand fields. Long check boxes and the notes beside
  fields now wrap, the Sweep page's three modes go to a second row when
  they do not fit, and the fields of a form get narrower together when the
  drawer is narrow (back to their width when it is wide again). The
  Transient form's fields are 9 characters wide (were 11); two long section
  titles are shorter (`Regions (later rows override)`, `Doping profiles
  (implants, diffusions)`).
- Compare devices: the plots took the `figure.dpi` of a matplotlibrc (some
  set-ups use 200), so their text came out twice as large and covered the
  panels; they now draw at 100 dpi like the main window's plots.
  `tools/screenshots.py` ignores a matplotlibrc, so the pictures show
  matplotlib's own fonts.
- File → Export visible plot works on the Transient tab (since 0.2.7 it
  said the tab had no plot) and the new AC tab.
- Failed runs are plain to see. A bias point that does not converge turns
  the status bar red and opens a red strip above the plots: the voltage
  asked for, the voltage reached (the last solved state, which every tab
  shows), the likely reason and what to try; the solution plots carry a red
  `NOT converged` badge and the Results title turns red. With impact
  ionisation or band-to-band tunnelling on, a contact that stops short is
  most likely in breakdown, where a fixed voltage has no steady state: the
  strip's `Trace breakdown` button sets up and runs a current-driven sweep
  through it. A sweep whose last points failed (with impact ionisation on:
  the breakdown), a sweep with no converged point, a transient whose time
  steps failed and a small-signal AC run without a result get the strip too;
  a stopped run is amber. A thermal runaway is a red strip instead of a
  pop-up. The colour goes with the next status message.
- Solver: a failed continuation keeps only a fully solved state. Its last
  sub-step had been solved to the looser middle tolerance; near and past
  breakdown such a state can pass for converged with its avalanche current
  orders of magnitude off (the Newton update is tiny along the nearly
  singular direction): the PN Diode asked for −20 V reported −17.2 V
  reached, past its 16.2 V breakdown, with the current of 16.2 V. With
  impact ionisation or band-to-band tunnelling on, a step towards breakdown
  (one that widens the span of the terminals' voltages) now solves every
  sub-step to the full tolerance; a step back keeps the looser sub-steps,
  which can cross a fold (a snapback's high-current branch ends at its
  holding point: from there back to 0 V a sub-step has to jump to the
  low-current branch). After a failed continuation the kept sub-step is
  solved fully, or the solver goes back to the last state that was (at
  worst the start).
- Solver: a false convergence on the way back from kV blocking. The 4H-SiC
  PiN swept from −1200 V into forward bias "converged" with hole densities
  of 1e59: each step's start clamped the quasi-Fermi levels to the step's
  own voltages, so a level left at the bias the step comes back from landed
  far from the potential of a depletion layer the step had not moved yet,
  the density overflowed, the Poisson solve's line search collapsed (λ ~
  1e-12) and passed its step-size test on round-off, and the Gummel loop
  took the state for converged. Now the clamp spans the start's voltages and
  the step's, a Poisson step without real descent counts as converged only
  at the residual tolerance, and the Gummel loop accepts only states whose
  Poisson solve converged (and stops when it fails with nothing moving). The
  region shift at a step's start (each contact's region moved with its
  voltage) took the doping for the majority density: p⁺ 4H-SiC has ~6 % of
  its acceptors ionised, so its regions never moved; it compares with the
  ionised doping now.
- Templates: the PN Diode's sides are 500 nm (were 200 nm: the depletion
  layer reached both contacts at 5.4 V reverse); with impact ionisation on
  it breaks down at 20.8 V (ionisation integral 20.7 V). The 1N4148's drift
  is 3e15 cm⁻³ × 7 µm (4.3e15 × 6 µm put its avalanche BV at 90.5 V, below
  the 100 V rating), and its sweep, +1 V to −113 V with impact ionisation
  on, ends before the breakdown knee (~118 V). The C4D's Schottky segments
  are ideal contacts: with thermionic emission and barrier tunnelling its
  reverse sweep stalls near −3.6 V (a solver limit, for 0.3.1); its full
  sweep, −1400 to +2 V, takes about 30 minutes on four cores.
- Five self-heating templates (Devices → Self-heating (bias point)): the
  IRLZ44N-like cell on at V_GS 10 V, V_DS 1 V on a heat sink of 0.2 K·cm²/W
  (384 K; the current 31 % below the isothermal solve); a 600 V PiN at 0.9 V
  forward (319 K; the current 36 % above it: a hotter diode conducts more at
  a fixed voltage below ~1.14 V); an NPN at a fixed V_BE on a good heat sink
  (303 K, stable) and on a poor one (thermal runaway); an SOI LDMOS whose
  buried oxide holds 86 K of its 88 K rise. Run solves the self-heated bias
  point; sweeps stay isothermal. Device files made from them keep their heat
  sinks.
- Self-heating: the feedback reports its thermal loop gain (dT_out/dT_in
  over the last two passes: below 1 the bias point is stable, negative when
  the current falls as the device heats), stops a runaway when three passes
  in a row each heat the device more than the one before (not only above
  T_amb + 600 K), and takes the secant step when the loop gain is negative
  (no swinging back and forth); up to 30 passes (were 12). The Results tab
  has a self-heating line (device temperature, hottest node, the power and
  its change against the isothermal solve, the sinks, the loop gain); the
  agent prints the same and adds `gain`, `P_iso` and `runaway_why` to
  params.json.
- Template descriptions: all 91 follow one layout - a first line, then
  Device, Run, Look at, Expect (numbers from runs of this version), Variants
  (the A/B templates), Try, Limits (every `check` warning left in place, and
  why) and Sources - in 600-1200 characters. The Device page and Help →
  Template library show the labels in bold; the old descriptions' longer
  design notes stay in the code as comments.
- Agent: `templates` printed each template's whole description as its first
  line (it split at a literal backslash-n); it prints the first line again.
- `validate.py`: section 41 (the 4H-SiC PiN template from −1200 V back into
  forward bias: every point converged, J(+4 V) as before, a forward current
  that rises with every step; the 1N4148 sweep; the device temperatures of
  the self-heating templates and the runaway; runs back from breakdown: the
  PN Diode from a failed −25 V to −5 V, the snapback transistor from the
  top of its current sweep to 0 V). `tests/gui_smoke.py` shows a
  failed run (the strip, Trace breakdown, a thermal runaway);
  `tests/test_agent.py` checks every description's parts and the listing.
- Known limits: with Fermi-Dirac on, 57 of the 58 templates checked
  converge at their bias; the Si lateral PNP LDO (LM2940), solved by the
  Gummel loop, stalls at about 40 mV.

## 0.2.10 (2026-12-05) - the MOSFET double-pulse template in minutes (snubbers, the real die's gate charge); switching runs judged as switching

- `Circuit: double-pulse test, Si power MOSFET`, as run on a laptop: it
  stopped at 136 of 400 ns after 163 minutes, its drain overshooting to
  103 V - past the 55 V device's breakdown, with impact ionisation off -
  and ringing at ~100 MHz all the way; the report judged the MOSFET's
  turn-off as a diode's reverse recovery. Now:
  - RC snubbers across the MOSFET (3.3 Ω, 1 nF) and the freewheeling diode
    (4.7 Ω, 680 pF) damp the ringing of the 5 nH stray inductance with the
    MOSFET's output capacitance (after the turn-off) and with the diode's
    junction capacitance (after its recovery). Undamped, the time steps
    follow every cycle for hundreds of nanoseconds;
  - external C_GS 1 nF and C_GD 150 pF make up gate charge the simulated
    cell lacks (sized for R_DS(on), it has less gate-drain overlap than the
    real die: C_iss 1700 pF, C_rss 150 pF at 25 V). The turn-off's di/dt
    falls from 14.7 to at most 2.6 A/ns and the V_DS peak from 103 V to
    42 V, below the breakdown estimate of ~62 V;
  - the second turn-on at 100 ns instead of 250, the run 200 ns instead
    of 400: 401 steps, about 6 minutes on two cores. E_off 7.7 µJ,
    t_d(off) 14 ns, t_f 23 ns (the snubbers take up to 4 A while V_DS
    rises, so I_D passes 90 % before the commutation, which itself takes
    ~7 ns); E_on 7.5 µJ, t_d(on) 14 ns, t_r 10 ns, I_D peak 41 A with the
    diode's recovery.
- Switching runs judged as switching: the current of a gate-driven MOSFET
  or IGBT in a netlist goes to zero because its channel turns off, not by
  a diode's reverse recovery. Such a run (switching times or a gate
  charge) no longer carries the recovery numbers (I_RM, t_rr, Q_rr, t_a,
  t_b, softness, the stored charge, E_rec); the Transient tab and the
  comparison cells draw no I_RM line for it; `semiagent.py transient`
  prints the turn-off and the turn-on on lines of their own, with the
  current and the voltage switched. `assess` skips the recovery checks
  (`physics.qrr_charge`, `storage`, `ta`, `triangle`, `softness`,
  `kingston`, `typical.trr`) for it - results of 0.2.9 too - and reports
  the switching numbers (`physics.switching`) and the drain's voltage peak
  against the device's breakdown estimate (`physics.overshoot`; a warning,
  `physics.overshoot_bv`, when the peak passes it with impact ionisation
  off: the simulated device then blocks a voltage a real one would
  avalanche at).
- `assess` of a netlist run no longer calls the circuit "one source with a
  series R and L".
- `tests/test_agent.py` section 13: an NMOS double pulse from the command
  line (no recovery numbers, the switching assessment) and a 0.2.9 run of
  the MOSFET double pulse (no recovery checks, its 103 V peak flagged).

## 0.2.9 (2026-12-05) - circuit netlists (several terminals, a double-pulse test, a motor drive); the BJT design grid; switching and gate charge; band-to-band tunnelling; light; trap dynamics; current drive and snapback

- Circuit netlists (Sweep page → Transient → Circuit `circuit netlist
  (several terminals)`; device files: `transient.circ.kind = "net"` and
  `transient.netlist`; `semiagent.py transient --netlist FILE`): the
  device in a SPICE-like circuit of resistors, capacitors, inductors (with
  initial conditions), voltage and current sources (pulse, sine, step,
  PWL), a compact diode (Shockley, junction capacitance, diffusion charge),
  time-controlled switches, controlled sources (E, F) and a DC motor
  (armature R, L and a constant back-EMF, or the EMF from a mechanical
  model with inertia, friction and load torque). Values are die values.
  Every circuit node with device terminals on it is a port - up to four;
  the circuit is reduced to its Norton equivalent at the ports at every
  time level (its L and C by the device's own BDF formula) and the core
  solves the port voltages together with the device in the coupled Newton
  (new `api3_tr_ports`, tr_solve mode 4; the bordered system gets one
  column per port). Nodes held by ideal sources hold their terminals.
  Diodes are iterated outside the core; the step control also watches the
  circuit's capacitor voltages, inductor currents and diode charges. The
  run starts from the circuit's operating point (pseudo-transient) or from
  initial conditions. Presets: a double-pulse test, a PWM motor drive, a
  motor with its speed, the series R-L circuit, a rectifier with an RC load.
- Results: every node voltage and element current (results files, CSV,
  the Transient tab: node voltages, the device's current with the
  inductor and switch currents), the energy absorbed by every element over
  the run, the mean power and the inductor ripple over the last period,
  the energy balance (Tellegen) and the device's recovery energy E_rec.
- Templates: `Circuit: double-pulse test, PiN as the DUT` (400 V, ~10 A,
  the PiN freewheeling a 100 µH load: I_RM, t_rr, Q_rr under the switch's
  di/dt) and `Circuit: PWM motor drive, PiN freewheeling` (48 V, 20 kHz
  into R-L-EMF).
- Analysis → BJT design (also Compare devices → Examples): a 4×3 grid of
  twelve new `BJT design: …` templates - emitter crowding (one wide
  emitter / fingers / fingers with emitter ballast), the Kirk effect
  (collector 1e16 / 1e17 / a selectively implanted collector), the Early
  effect (light base / heavy base / light collector) and breakdown against
  speed (thin heavy / thick light / stepped collector, f_T·BV_CEO), each
  with its own measurement (`Characteristics`) and a map of the inside
  (`Inside the devices`), the best of each row marked. The grid computed
  for this release comes with the program (data/bjt_design, light copies).
- Validation: section 28 (the BJT grid's trends against theory: the Kirk
  current q·v_sat·N_C, V_A against the base doping, the Johnson limit; the
  bundled results reproduced) and section 29 (circuits: the netlist equals
  the built-in circuit to 1e-9, two ports and coupled ports equal their
  one-port equivalents, the energy balance, a motor drive's ripple and
  mean current, the steady speed of the mechanical model, a double-pulse
  test).
- Switching and gate charge (0.3 plan B2, C3): a gate-driven MOSFET or
  IGBT in a netlist is a two-port device (gate and drain both on circuit
  nodes). Switching numbers for every turn-off and turn-on (t_d(off), t_f,
  E_off, V_DS peak, dv/dt; t_d(on), t_r, E_on, current peak, di/dt) and,
  with a current source into the gate, the gate-charge curve (Q_gs, Q_gd,
  Miller plateau, Q_g); the Transient tab draws them. Templates: switching
  times (the IRLZ44N datasheet's resistive test), gate charge and a double
  pulse of the Si power MOSFET; presets for all three. Help → Switching
  and gate charge; validation section 30.
- Stabilized cycles for netlists (0.3 plan C4): with a periodic source or
  switch, a netlist run compares its cycles end to end (the circuit's
  inductor currents and capacitor voltages, the device's currents) and
  stops when they repeat; the slow states are extrapolated by reduced-rank
  extrapolation (a vector Aitken over the modes the cycles show) and set,
  the next cycles verifying it. A PWM motor drive settles in 11 cycles
  instead of 76 (validation section 31).
- Agent: `tune` (search device parameters for targets - `--vary
  path=lo:hi[:log]`, `--target "BV=200"`, `>=`, `<=`, `--minimize` /
  `--maximize`; a root search for one parameter and one '=' target,
  golden section or Nelder-Mead on a penalty objective otherwise; noisy
  metrics are not trusted; every run in its own folder, tune.csv,
  best.json) and `calibrate` (fit parameters to a measured I-V: bounded
  Levenberg-Marquardt on log|I|, standard errors, a warning when the
  data do not decide the parameters). Validation section 32: a PiN's
  drift doping for BV = 200 V (0.2 % off the ionisation integral), a
  diode's lifetime from its I-V (4e-5).
- The circuit's operating point at t = 0 is now found with the device's
  own DC solver (Newton on the port voltages, the device's conductances by
  differences or Broyden updates), with the circuit's inductors shorted
  and capacitors open (or held at their initial conditions); the
  pseudo-transient remains the fallback. Diodes are iterated only while
  their linearisation's current error matters; a series resistance of a
  compact diode (rs=) is now honoured.
- Band-to-band tunnelling (0.3 plan D3; Solver page → `Band-to-band
  tunnelling`, device files `solver.btbt`, core model bit 10): the local
  model of Hurkx, Klaassen and Knuvers (silicon A = 4e14 cm⁻³s⁻¹, B = 1.9e7
  V/cm × (E_g(T)/E_g(300 K))^1.5, P = 2.5; the other semiconductors scale B
  with their gap) for Zener breakdown, GIDL and tunnel FETs. The occupation
  factor is taken at the two ends of the tunnelling path (the quasi-Fermi
  levels interpolated at x ∓ E_g/2F along the field): Hurkx's factor with
  flat quasi-Fermi levels - nothing in equilibrium, generation only inside
  the energy window - which, unlike Hurkx's own, stays at 1 in a junction
  carrying a large reverse current (where n p > n_i² at the node; Hurkx's
  would stop the current near q n_i v_sat). Generation only (no forward
  Esaki current). It shares the generation map with avalanche, and sweeps
  stop at breakdown as with avalanche. The template `RW: Si Zener 5.1V
  (1N4733A)` is rebuilt for it (p+ 1e20 / n 1.6e18, 0.25 mm², both
  mechanisms): 5.12 V at 49 mA, +0.022 %/K, Z_ZT 4.7 Ω, Z_ZK 370 Ω against
  the data sheet's 5.1 V ± 5 %, −0.01…+0.04 %/K, ≤ 7 Ω, ≤ 550 Ω. The
  agent's check estimates the tunnelling current on the 1-D field and
  warns when it matters with the model off. Validation section 33: nothing
  in equilibrium; 30 nm of i-Si against the closed form (field factor ×
  energy window) within 0.001 % from 0.18 to 135 A/cm²; the temperature
  coefficient of a 2.4 V tunnelling diode (negative) and an 8.3 V
  avalanche diode (positive).
- Light (0.3 plan D5; Solver page → `Light`, device files `light`; new
  `semioptics.py`): AM1.5G (ASTM G173-03, 1000 W/m² per sun) or
  monochromatic light entering through one face, front reflectance,
  contacts shading what lies under them (or not); Beer-Lambert absorption
  with the data of Si (Green 2008), GaAs (Aspnes 1986, Papatryfonos 2021)
  and Ge (Nunley 2016), every absorbed photon one pair, the photons of each
  node's control volume counted exactly. Core: `api3_set_gopt`,
  `api3_set_light`, `api3_light_pairs` (a fixed source in the generation
  array). The I-V tab gives J_sc, V_oc, the maximum power point, FF and the
  efficiency; the Transient page's `Light pulse` (and `semiagent.py
  transient --light-pulse`) switches the light during a run - the
  photocurrent's rise and fall times and the share of the pairs collected;
  the 3D Slicer shows `log10 G light`. The solar-cell and photodiode
  templates have it on (Si Solar 3 µm: 17.8 mA/cm², 0.51 V, 81 %, 7.3 %;
  PERC 60 µm: 32.3 mA/cm², 0.60 V, 83 %, 15.9 %; BPW34 at 850 nm: 0.55 A/W;
  Ge at 1550 nm: 0.83 A/W). Agent: the check estimates the light absorbed,
  run/assess report the solar numbers, the fill factor against Green's
  closed form and the share of pairs collected. Validation section 34: the
  generation against Beer-Lambert (1e-6), a photodiode's photocurrent and a
  silicon cell's J_sc against short-layer collection (0.05 %, 0.5 %), a
  light pulse's charge, V_oc and FF against their closed forms from the
  cell's own dark I-V.
- Terminal currents by weight functions (0.3 plan A3, review item B4): in a
  steady state every carrier terminal's current is Σ over the edges of
  J_ab (w_a − w_b), w = 1 on its nodes and 0 on the other terminals', and
  ∇·(σ∇w) = 0 (σ ∝ n + p) in between - exact for a converged state and
  blind to the round-off of heavily doped contact regions (one PCG solve per
  terminal with the Poisson multigrid; gate tunnelling at interface nodes
  included). It is reported where it agrees with the contact-face flux
  within that one's floor; elsewhere (strong light) the contact flux stays,
  its floor raised to the disagreement. A diode's current at 4e-4 A/cm² is
  now the same to 2e-7 over six bias paths (3e-5 before); a reverse leakage
  of 2e-19 A per cell has a floor of 2e-6 of it (before 0.23); the floors
  of the templates' sweeps fall 100-30000×. Sweeps take 5-25 % longer.
  Not with impact ionisation or band-to-band tunnelling on (their tiny
  floors held an open-base transistor's floating base to a balance its
  solve could not meet: BV_CEO 2.2 V instead of 3.5 V).
  `SEMISIM_WCUR=0` switches it off. Validation section 35.
- Trap dynamics (0.3 plan D4; Solver page → `Trap dynamics in transients`,
  device files `solver.trapdyn`, core model bit 11; off by default): in a
  transient every deep level (Defects page, interface traps included)
  fills and empties at its own capture and emission rates, df/dt = c_n n
  (1 − f) − e_n f − c_p p f + e_p (1 − f), e = σ v_th N exp(−E/kT) by
  detailed balance. The occupancy follows the transient's BDF formula,
  local per node, so it enters Poisson's equation and the continuity
  equations (capture rates U_n, U_p) without new unknowns - coupled Newton
  and Gummel loop alike - and the step control watches it (relative to
  min(f, 1 − f)). Steady states are unchanged. The agent's check lists
  every deep level's emission rates and time, and notes a level slower than
  the transient when the switch is off. Validation section 36: after a
  filling pulse a p+/n diode's mid-depletion trap empties at e_n + e_p
  within 0.2 % at 280, 300 and 320 K, the Arrhenius plot returns E_a and
  σ_n (Lang 1974), the reverse current's DLTS tail decays at e_n within
  0.5 %, the occupancy ends at the steady state, Gummel = Newton.
- DC current drive, load lines and arc length (0.3 plan B4; Sweep page →
  `Drive`, device files `sweep.drive` = "current" | "load line" | "arc
  length" with `I0`, `I1`, `R`): the swept terminal's voltage becomes an
  unknown of the coupled Newton with the circuit equation G V + I = S (new
  `api3_dc_circuit`): a current source (it first follows the voltage from
  V start until the current reaches I start, then steps the current, log
  steps), a source behind a resistor, or pseudo-arc-length continuation
  (Keller 1977) that follows the curve itself through folds in voltage and
  current (a load line perpendicular to the tangent at every step, voltage
  steps where the curve is flat). Snapback is traced instead of jumped
  over; the I-V tab and `assess` report the trigger point (V_t1, I_t1) and
  the holding point (V_h, I_h). In these solves the avalanche generation's
  exact derivatives (fields and currents of the node and its six
  neighbours) are in the Newton Jacobian - without them a current-driven
  point at breakdown cannot be found; voltage sweeps keep it lagged (with
  it they would accept states ever closer to breakdown that are not
  solutions). Template `Snapback: NPN, base shorted to emitter (current
  drive)`: 34.3 V at 0.23 µA per cell (the voltage sweep's breakdown), back
  to 31.9 V at 5.9 µA. Validation section 37: a current source and a load
  line reproduce a voltage-driven point to 1e-8 V, the trigger equals the
  voltage sweep's breakdown within 1 %, the curve traced back down and by
  arc length is the same (2e-3).
- Breakdown from a jump in the current: every converged point now takes part,
  those whose current lies below its resolution too (counted from 4 of
  their floors). Before, a stretch of such points (macOS: 21-28 V of a
  3e16 cm⁻³ diode in the comparison grid) made the jump start at the last
  resolved point: BV 20 V instead of ~28 V.
- `tools/run_dpt_mosfet.sh`: runs the slow 2-D template `Circuit:
  double-pulse test, Si power MOSFET` (tens of minutes) on Linux or WSL and
  keeps the numbers, waveforms, results file, log and timing in
  `dpt_mosfet_run/`.
- `tests/gui_smoke.py`: `SEMISIM_SMOKE_ONLY=text` runs only the steps
  whose name contains the text (`a|b` for several); errors are reported
  with the step they came from. New steps: light on a solar cell, the
  Zener's breakdown, a gate charge in a netlist, the snapback template
  (current drive, arc length, a load line), the trap-dynamics switch.
  `tests/test_agent.py` section 12: tune and calibrate from the command
  line, light (check, run, assess, a light pulse), tunnelling in the check,
  a netlist with stabilized cycles, deep-level emission rates and the
  trap-dynamics notes, snapback points.

## 0.2.8 (2026-12-04) - coupled Newton for 2-D devices with the program's own sparse direct solver; parameter table under the plots; PI step control

- New solver choice, Solver page → `Solver` (device files: `solver.method`;
  `semiagent.py run/diagnose/grid-run/transient --method`): `auto` (the
  default) solves Poisson and both continuity equations together by
  Newton's method on (ψ, n, p) wherever a direct solver fits the mesh, and
  uses the Gummel loop where Newton fails at a short bias step and on large
  3-D and prism meshes; `newton` alone; `gummel` alone (as up to 0.2.7).
  Steady states and transients alike - before, only quasi-1-D transients
  had Newton.
- The direct solver is the program's own (no new dependency): nested
  dissection of the grid (George 1973) and a multifrontal LU with partial
  pivoting inside the fronts (Duff & Reid 1983), perturbed tiny pivots with
  iterative refinement; the banded LU stays for quasi-1-D devices. A device
  that is the same along z - a 2-D cross-section extruded along z, as the
  templates are - is solved on one z-layer: the core checks the assembled
  equations of every layer against the middle one's (every iteration) and
  gives every layer the same update; a whole 3-D mesh is factorised when it
  is small enough (20 Gflop, 1.5 GB by default; `SEMISIM_NW_FLOPS`,
  `SEMISIM_NW_MEM`).
- Newton details: scaled rows and columns; Deuflhard damping; near the
  solution the velocity-saturation mobility's derivatives are in the
  Jacobian (a GaN HEMT in saturation: 4-6 iterations instead of 40 at a
  contraction of 0.75); the factorisation is reused while the updates
  shrink threefold, and a steady state ends with a fresh step (residual at
  round-off); a state whose residual is at round-off is accepted (floating
  regions turn round-off into large updates); hopeless steps (damped to a
  few per cent, or stalled) stop early. DC continuation: 0.3 V first steps
  (the whole step after a sweep predictor), the next step from the
  predictor's error; a failed step is shortened, then left to the Gummel
  loop, and after two such failures in a row the next six steps go to the
  Gummel loop directly.
- Speed (2 cores, `tools/bench.py`): VDMOS output sweep 202 s → 7.7 s,
  transfer sweep 91 s → 16 s, GaN HEMT output 99 s → 13 s, IGBT on-state
  167 s → 10 s; VDMOS gate turn-off (20 ns) 58 s where the Gummel loop had
  done 9 ns after 560 s; IGBT turn-off with its tail (1 µs) 84 s where the
  Gummel loop gave up at 0.31 µs. The 68 templates at their default bias:
  496 s → 213 s (a few small easy devices are slower: the CMOS inverter
  1.6 → 4.3 s). The currents agree within 4e-5 - the Gummel loop's own error
  at its default tolerances: on the IGBT's on-state Newton is 4e-10 off a
  1000× tighter solution, the Gummel loop 3e-6.
- Sweep results record which solver solved each point (`dcm`: 1 Newton,
  2 Gummel, 4 Gummel after Newton failed); `semiagent.py run` reports
  Newton and Gummel iterations and the solver.
- Transient step size: PI control (Gustafsson 1994) - the last two error
  estimates set the next step, no growth right after a rejection. The PiN
  rectifier with a smoothing capacitor (stabilized cycles): 345 rejected
  steps instead of 1974, 21 s instead of 29 s, the same result within the
  step tolerance. `SEMISIM_STEPCTL=elementary` restores the old rule.
- I-V tab: `Table…` opens the parameter table in a pane under the plots
  (drag the divider; `⇱` puts it in a window of its own, `✕` closes it) -
  the values no longer cover the curves.
- `validate.py --quick`: the first two checks of every section (~2 min);
  section 27: the banded and the sparse LU, one z-layer and the whole mesh,
  Newton and the Gummel loop at tight tolerances agree; the Jacobian holds
  the mobility's derivative; Newton converges at a floating region's
  equilibrium; a 2-D transient by Newton settles on the DC solution. CI: the
  quick battery on every push, selected sections on a tag; the release step
  updates an existing release instead of failing.
- `tools/bench.py`: timing of the 2-D power-device sweeps and transients
  (`--method`, `--compare` against an earlier run).
- A compiler without OpenMP (Apple clang without Homebrew's libomp) builds
  the core single-threaded again; the new sparse solver had needed OpenMP.
- `semiagent.py waveform`: `waveform.csv` also gives each terminal's DC
  current resolution floor (`I_floor`). The agent tests judge the
  waveform's Kirchhoff sum by it instead of a fixed 1e-4 of the peak
  current, which round-off on macOS arm64 exceeded.
- Breakdown read as a solver stall: when the last steps of a reverse sweep
  could not move past the last solved voltage at all, the result said
  `BV > V` instead of `BV ≈ V (solver stall)` - the GaN diode of
  validation section 25 on some computers.
- Breakdown read from a tenfold current rise: the rise now counts from at
  least 4 current floors. Just above the floor, Newton's leakage below
  breakdown is still round-off; with clang (macOS) the 1e16 Si diode read
  about 41 V instead of 52 V.
- Still open: IGBT forward blocking does not converge with either solver
  (the floating n⁻ base); the help says so.

## 0.2.7 (2026-12-03) - transient (time-domain) simulation, stabilized cycles; agent toolkit; physics check before a run

- Transient simulation: Sweep page → `Transient` solves a device in time.
  One terminal (a contact or a net) follows a source - sine, square wave,
  pulse, step, triangle, constant or piecewise linear - through a series R
  and L, directly, or as a current source; the other contacts keep their
  voltages. The core integrates both continuity equations with their time
  derivatives and the displacement current at the contacts: backward Euler
  after every corner of the source, then variable-step BDF2, the step set by
  the local truncation error (Milne's estimate, `Accuracy`), steps landing
  on the source's corners; the run starts from the DC point (with R or L,
  the circuit's own). A device one cell across in two directions is solved
  by a coupled Newton method on potential and both densities with the
  circuit equation bordered into the same banded system (seconds); 2-D and
  3-D meshes by the Gummel loop (minutes). With Power device → Active area
  the cell is scaled to the die (currents, R and L are die values).
- Transient tab: source and terminal voltages, the current into the driven
  terminal, the charge stored in the device and the carriers along it; a
  time slider puts any of 60 stored moments into every other tab (`Show in
  all tabs`), GIF… animates the run, File → Save results keeps it. The
  numbers: reverse recovery of the last turn-off (I_RM, t_rr by IEC
  60747-2 - the line through 90 % and 25 % of I_RM - Q_rr, softness
  t_b/t_a) and, for a periodic source over the last period, the
  rectification η = (Q_f − Q_r)/(Q_f + Q_r) and the mean power. Device
  files carry the transient settings (`run`, `transient`).
- Templates `Transient: Si PiN rectifier vs frequency` (600 V, 10 mm²,
  τ = 1 µs, ±100 V sine through 10 Ω: at 100 kHz η = 0.895, I_RM −3.2 A)
  and `Transient: Si PiN reverse recovery (t_rr)` (10 A, then −52 A/µs to
  −300 V: I_RM −11.1 A, t_rr 615 ns, Q_rr 3.44 µC, softness 1.8).
- A load capacitor in the transient circuit: `Load C` in series with the
  driven terminal and `R across C` (its load), both die values; it starts
  discharged and is integrated with the device (the same BDF companion
  model, inside the coupled Newton system or the Gummel path's circuit
  iteration). The Transient tab draws its voltage; the numbers gain V_load,
  the ripple and the power into the load.
- Stabilized cycles (Sweep page → Transient, a periodic source): the run
  goes on cycle after cycle until a cycle repeats the one before - the state
  at the cycle end (every contact's current and charge, the terminal and
  load voltages, the stored electron and hole charge, exact at the cycle
  ends where the steps land) changes by less than `Tolerance`, and so does
  the distance to the periodic state estimated from how fast the changes
  shrink - or `At most` cycles have run; then `Record` cycles are kept and
  the numbers, the time slider and the maps come from them. A load
  capacitor's slow charge-up (R·C of its load, often hundreds of periods)
  is extrapolated to its limit from its voltage at the cycle ends (Aitken,
  when three changes share one ratio) and verified by the following
  cycles. The Transient tab shades the stabilized cycles, marks the
  extrapolations (▼) and has `only the stabilized cycles`; Compare devices
  keeps only the stabilized period of such a cell. New template
  `Transient: Si PiN half-wave rectifier with capacitor` (±100 V, 100 kHz,
  5 Ω into 5 µF ∥ 200 Ω): stable after 15 cycles where plain cycling needs
  84 - V_load 78.9 V, ripple 0.92 V, part of it each turn-off's Q_rr drawn
  back out of the capacitor. `semiagent.py transient --C --Rload
  --stabilize --cycle-tol --max-cycles --record-cycles --no-accel`; `assess`
  judges the stabilization, the ripple against (I_load·T + Q_rr)/C, the
  load's share of the power and a load voltage still drifting.
  validate.py section 26: R_s + C ∥ R_p on a resistor reaches the exact
  phasor solution (amplitude 2e-5, phase 5e-4°), a slow mode found by the
  extrapolation against plain cycling and the exact mean (7 cycles against
  46), the load on the Gummel path against the Newton path, the PiN
  rectifier into 1 µF by both searches (V_load within 4e-5).
- Moments put back into the core - the time slider's `Show in all tabs`, a
  transient's results file, the maps of a transient cell in Compare devices
  - were clamped to the span of the terminals' voltages at that moment. A
  plasma stored in the forward half-wave keeps quasi-Fermi potentials
  outside that span after the terminals reverse, so its holes were cut away:
  during a reverse recovery Bands and the 3D Slicer showed the n⁻ region
  nearly empty where it still held a few 10¹⁶ cm⁻³ (the Transient tab's own
  plot was right). A restored state now keeps its own quasi-Fermi range;
  validate.py section 26 checks that six moments of the recovery put back
  keep their stored hole charge (to 6e-14). The bundled `PiN rectifier:
  frequency × lifetime` results were computed again.
- Compare devices runs cells in Transient mode (maps at moments of the last
  period, I(t) over it, columns η, I_RM, t_rr, Q_rr), `Fill a row / column`
  varies the source frequency and the lifetime τ0, and a new example comes
  computed: `PiN rectifier: frequency × lifetime` - at 1 kHz all rectify, at
  1 MHz η falls to 0.78 / 0.27 / 0.09 for τ = 100 ns / 1 µs / 10 µs: the
  diode cannot block while the plasma stored in the forward half-wave is
  swept out. Each cell runs to its stabilized cycle (at 1 MHz with
  τ = 10 µs the plasma builds up over 6 periods). Help topic `Transient`.
- The short-channel grid is one of the Compare devices examples (Analysis →
  Short-channel effects opens it there): the comparison views - maps of any
  quantity on one colour scale, the transfer curves, all nine in one plot -
  next to its own three (depletion & potential, barrier along the channel,
  transfer curves with the verdicts); the separate window is gone. The
  comparison table shows only the columns some cell fills; the status line
  wraps.
- The `PN Diode` template starts at 0.6 V forward (current flows when it
  opens).
- validate.py section 26 (26 checks with those below, 1.5 min): a constant source keeps the DC
  state (to 2e-8), Kirchhoff on each contact's own flux with the
  displacement current, the charge through the anode during a reverse ramp
  equals the hole charge the junction gives up (1e-4), observed order of
  accuracy 1.0 (backward Euler) and 2.0 (BDF2), Kingston's storage time of
  a long-base diode for I_R/I_F = 0.3, 1, 3 (within 3 %), the rectifier's η
  against frequency, the reverse-recovery template.
- `semiagent.py transient` runs a device's transient (or one given on the
  command line: `--shape sine --freq 1e6 --R 10 --tau 1e-7`) into a results
  file, CSV, plot and its numbers; `assess` judges it (Q_rr against the
  plasma stored at the zero crossing, I_RM against di/dt·t_a, Kingston's
  storage time for an abrupt switch, the half period against the lifetime,
  typical t_rr of diode classes); `derive` edits the transient settings
  (`transient.wave.f=1e6`), `grid` runs time-domain cells.
- `semiagent.py`: the program without its window, for an AI assistant or a
  terminal (every command has `--json`; reference in docs/AGENT.md).
  `templates`, `show`, `families` and `new` (complete devices from a few
  numbers: p-n, PiN from a target breakdown voltage, Schottky, MOS capacitor,
  n/p-MOSFET from a target V_th, NPN/PNP, resistor - each with a description
  of its design numbers), `derive` (a template or file with edits by path:
  `regs[*].mat=4H-SiC`, `cons[Gate].stack=SiO2 0.5, HfO2 2`), `check`, `run`
  (bias point and sweep → results file, CSV, plot, extracted numbers),
  `assess`, `diagnose`, `grid` / `grid-run` (comparison grids for Analysis →
  Compare devices, `--auto-bv` sweeps each cell past its breakdown voltage)
  and `waveform` (quasi-static).
- Analysis → Check the device's physics…: before a run, from the device
  alone - doping islands and what touches them, the depletion of every
  junction at the voltages the bias point and the sweep apply, punch-through,
  reach-through and pinch-off, the avalanche breakdown voltage (ionisation
  integral with the core's coefficients) against those voltages and the
  impact-ionisation switch, MOS V_FB, V_th, oxide field and natural length,
  metal contacts that would rectify, floating regions, mesh lines across each
  depletion layer, the sweep's range and steps. On the 68 templates it finds
  no errors.
- `assess` compares a run with theory for that device: diode ideality and J₀
  (Shockley, short/long diode with the core's lifetimes and band-gap
  narrowing; PN Diode template 1.05× theory, n = 1.01), BV against the
  ionisation integral, R_on,sp against the material's unipolar limit,
  subthreshold swing, V_th and field-effect mobility of a MOSFET (NMOS: SS
  81 vs 80.5 mV/dec, V_th 0.457 vs 0.450 V), β, f_T and the Kirk current of a
  BJT, C_max against C_ox.
- `waveform`: a sine, square, pulse, triangle or piecewise-linear voltage on
  one terminal, solved as a sequence of steady states with
  I(t) = I_DC(V(t)) + dQ/dt from the terminal charges; harmonics, phase,
  energy per cycle and the frequency up to which this quasi-static picture
  holds for the device (`transient` is the full time-domain solution).
- Device files can carry a description (`desc`), shown on the Device page
  and kept when saved.
- For Claude: an agent (`.claude/agents/semisim-device-engineer.md`) and a
  skill (`.claude/skills/semisim-device-design`) with the workflow, the file
  format, physics rules and debugging advice. Help topic `Agent toolkit`.
- `tests/test_agent.py` (about a minute and a half; also in CI): the
  toolkit's material table against the core, the breakdown calculator
  against the bundled comparison results, the check on every template, every
  family (check, run, assess), derive, results files, grids, the waveform,
  the transient (reverse recovery, the circuit equation, rectification
  against frequency) and the command line. The GUI smoke test runs the
  short-channel grid in Compare devices, a transient (slider, every tab,
  GIF, results file) and the rectifier example.
- I-V tab, parameter table and comparison cells: with the observed terminal
  left on `auto`, a transfer curve was shown on the source or the drain by
  round-off (their currents are equal and opposite, so a pinned sweep could
  come out negative); equal currents now go to the terminal farther from
  0 V - the drain.
- docs/PHYSICS.md: how the simulator works - the drift-diffusion equations
  and the models in them, the box method, the Scharfetter-Gummel flux, the
  Gummel map with Anderson acceleration and the linear solvers, continuation,
  BDF time stepping with the circuit and stabilized cycles, the numbers
  taken from a solution, the checks and where each part is in the code -
  with five animations (`docs/anim/`: three Manim schematics, and a p-n
  junction from reverse to forward bias and a PiN diode's reverse recovery
  computed by the core; `docs/anim/make_gifs.py` makes them again). The
  README has a `How it works` section; the manual's `How the core works`
  covers the transient and links the page.
- Screenshots: the README's window pictures were from 0.2 to 0.2.6 (no
  Transient tab, older menus) - all fourteen made again with this version by
  `tools/screenshots.py`, which drives the program under a virtual or real
  display and grabs its window (`--list`, one name or all).
- THIRD_PARTY_NOTICES.md: the licences of the MinGW-w64 runtime libraries
  linked into the ready-made Windows core (zip), of the Python packages the
  program uses and of the tools behind the documentation's pictures; the
  README's licence section points to it. Sources: Aitken's Δ² and Skelboe's
  extrapolation of periodic steady states (stabilized cycles), the
  capacitor-input rectifier (Mohan, Undeland and Robbins), Pillow, MinGW-w64,
  Manim. CITATION.cff and the manual's title brought to 0.2.7.

## 0.2.6 (2026-11-29) - short-channel effects grid; comparison grids of your own; results files; themes and plot colours

- Analysis → Short-channel effects: a 3×3 grid of planar (bulk), FinFET
  (tri-gate, 8 nm fin) and gate-all-around (8 nm nanowire) n-FETs at
  L = 100, 30 and 12 nm, all with the same gate stack (EOT 0.94 nm),
  abrupt n+ source/drain and V_DD = 0.7 V - the nine `SCE …` templates.
  The grid computed for this release on both meshes comes with the program
  (18 light copies, 1.2 MB) and shows at once; ▶ Run missing computes cells
  on your computer (each gate-off at V_D = 0.05 and 0.7 V, and its transfer
  curve at both; some minutes for all nine on two cores), and your own
  results take the place of the bundled ones. `Fine mesh`: 2.5-3× the nodes,
  the same verdicts, SS within 0.5 %, DIBL within 6 %. Three views: vertical
  cuts along the channel with the electron density, the edges of the
  depletion regions and equipotentials (the drain's depletion region and
  field reaching the source); the lowest conduction-band edge along the
  channel (the source barrier and how much the drain lowers it); the
  transfer curves. Every panel gives L/λ (natural length), SS, DIBL and a
  verdict (works: SS ≤ 80 mV/dec and DIBL ≤ 100 mV/V). Result: planar works
  at 100 nm and fails at 30 nm (DIBL 296 mV/V, SS 107) and 12 nm (no gate
  control); the FinFET works down to 30 nm and fails at 12 nm (DIBL 224,
  SS 104); gate-all-around still works at 12 nm (DIBL 67, SS 73). Click a
  panel to open that device in the main window or to compute it. PNG export,
  and a GIF that switches V_D. Help topic `Short-channel effects` explains
  why.
- Analysis → Compare devices: a table of up to 6 × 6 devices that you fill
  yourself. Every cell is a whole device file - structure, mesh, models,
  temperature and its own sweep - put in from the editor (`Put the editor's
  device here`) or made from another cell with `Fill a row / column…`: the
  doping of a region, the material of a region or of every region of one
  material (Si → 4H-SiC → GaN), the temperature or the sweep's end voltage.
  `Same sweep for all` copies a sweep to every cell with that terminal.
  ▶ Run missing solves each cell as the Sweep button would and saves it as a
  results file next to the comparison (`<name>.json` + `<name>_results/`), so
  a long comparison can be stopped, continued or left running overnight and
  opens instantly later; a cell changed after its run is marked and counts as
  missing. Views: maps of a cut through every device (field |E|, potential,
  electron and hole densities, net doping, avalanche generation; depletion
  edges, junctions, equipotentials; one colour scale for all) at up to nine
  points of its sweep (GIF export animates the sweep), the I-V curves with BV
  and V_th (each in its panel or all in one plot), and a table of BV, the
  voltage reached, the current density there, R_on,sp, V_th, SS, the peak
  field and the run time (CSV). Any cell opens in the main window. Two
  examples, computed (their results come with the program): one p+n diode in
  Si, 4H-SiC and GaN at two drift dopings (BV 53 / 931 / 1022 V at 1e16 cm⁻³,
  14 / 304 / 333 V at 1e17), and the blocking voltage and on-resistance of
  Si VDMOS cells with three drift dopings next to a superjunction MOSFET (BV
  156 / 86 / 44 / 762 V, R_on,sp 70 / 2.9 / 0.76 / 17 mΩ·cm²). Help topic
  `Comparing devices`. Not yet: IGBT forward blocking does not converge (the
  open-base case), and the `RW: SiC MOSFET 900V` template, built for the
  on-state, punches through its thin p-body at about 75 V in blocking.
- File → Save results / Open results: one .npz file with the device, the
  solver state of every node and the contact voltages it solves, the last
  sweep and the pinned sweeps. Opening it rebuilds the mesh from the device
  (checked against the file's fingerprint) and puts the solution back -
  every tab, and a Run continues from it - without solving. Both grids keep
  one such file per cell. Written to a temporary file first, so a crash never
  leaves half a file. A light copy (`results_light_copy`: device, sweeps and
  maps without the solver state) opens with its curves and solves its state.
- Options → Theme: Dark (as before) or Light, switched at once in every open
  window, the plots and their toolbars. Options → Plot colours…: the colour
  map of every kind of map, the curve palette (SemiSim bright, colour-blind
  safe Okabe-Ito, Tableau 10, Classic matplotlib, or your own colours), the
  band edges, the short-channel grid's V_D curves and the material colours.
  Both are kept in the settings file. Help topic `Themes and plot colours`.
- The settings file keeps every key it holds when the program writes it.
- The core computes the terminal currents and current densities of a state
  that is set (api3_set_state), as at the end of a solve.
- Validation: section 24 (results files, short-channel grid) and section 25
  (comparison grid: variants, Si vs GaN breakdown, saved cells, stale results,
  light copies; the bundled grid; theme colours): 315 checks (250 without the
  templates).

## 0.2.5 (2026-11-17) - native Windows; SiC channel, ionisation and anisotropy; doping profiles

- Native Windows: `install.bat` (runs `install_win.py`) checks Python, makes a
  private environment, keeps the ready-made solver core of a release zip or
  builds one with a MinGW-w64 gcc (UCRT; statically linked, so it needs only
  Windows' own DLLs), runs a self-test and puts SemiSim 3D in the Start menu
  and on the Desktop. The program runs under `pythonw` without a console
  (messages go to `%LOCALAPPDATA%\SemiSim3D\semisim.log`), is DPI-aware and
  reads its environment knobs through the Windows API. `semibuild.py`
  rejects compilers that cannot build a usable core (MSYS/Cygwin, 32-bit,
  ARM, MSVC) with a hint, hashes the source independently of line endings,
  and can cross-build the Windows core on Linux (`--cross`). GitHub Actions
  test Ubuntu, macOS and Windows and attach a Windows zip with the core to a
  release on every `v*` tag; `tests/test_platform.py` checks the build rules
  of all three systems. The installer also works from an IDE's console
  (Spyder): it shows the output of the programs it starts, does not pass on
  the IDE's Python variables or `SEMISIM_SO`, and makes `.venv` anew when it
  is run with another Python than the one `.venv` was made from.
- 4H-SiC MOSFET channels: the surface-mobility switch (Lombardi) now works for
  4H-SiC electrons - surface phonons and roughness with the parameters of
  Uhnevionak (2015) plus Coulomb scattering on the interface charge: the
  oxide and fixed charge and the charge trapped in interface states at the
  nearest SiC/oxide interface, updated as the traps fill, screened by the
  channel electrons. A long-channel NMOS with NO-annealed band-tail traps
  peaks at a field-effect mobility of ~34 cm²/Vs and gives ~12 at 1 MV/cm
  (measured 30-40 and 10-20), and its current rises with temperature above
  threshold at N_A = 5e17. The SiC MOSFET templates use it with NO-annealed
  band-tail traps (D_edge 1.5e13); the 900 V template also has a die scaling
  (3.3 mm², 350 µm substrate): 65 mΩ at 25 °C, ~1.5x at 150 °C (datasheet
  1.38x). Templates can now carry the Sweep page's die values. The SiC
  MOSFET output sweeps now take several minutes (small steps towards
  saturation).
- 4H-SiC c-axis anisotropy: electrons move 1.20x faster along the c-axis,
  holes 0.87x (Burin et al. 2024); the c-axis is a Solver-page option
  (default y, the wafer normal), saved with the device. Vertical drift
  regions have ~17 % less resistance; mobility maps show the in-plane value.
- Incomplete ionisation (Solver page, on by default; 4H-SiC): nitrogen on its
  hexagonal and cubic sites and aluminium with doping-dependent level depths
  (Burin et al.'s compilation). At 300 K ~6 % of 1e18 cm⁻³ Al is ionised (25 %
  at 450 K), so p-type SiC is far less conductive than its doping; depletion
  ionises every dopant, so blocking fields do not change. The 3D Slicer has
  an 'ionised doping' map. Other materials stay fully ionised.
- Doping profiles (Regions page): implants and diffusions added to the
  regions - Gaussian (range, straggle) or erfc through a mask window on a
  face, spreading sideways under the mask edges. The mesh refines at the
  junctions they make; the Structure tab draws the junctions and the mask
  windows. New template 'RW: Si MOSFET 55V (IRLZ44N), diffused' (self-aligned
  p-body and n+ source, channel ~0.55 µm, V_GS(th) ~1.3 V at 250 µA per die,
  datasheet 1.0-2.0 V), an A/B twin of the box version. Device files with
  profiles are version 2.
- Solver: a floating region must be quasi-neutral before and after a
  continuity solve (nodes that a depletion edge swings across are no longer
  rescaled as floating blocks), and with incomplete ionisation the solver's
  quasi-neutral tests use the neutral majority density - SiC diodes reach
  1.2-1.4 kV from equilibrium in one ramp.
- Validation: sections 20-23 (anisotropy, SiC channel mobility, incomplete
  ionisation, doping profiles): 276 checks (220 without the templates).

## 0.2.4 (2026-11-15) - defects in the 3-D current view, steady GIFs

- Current tab: the 3-D view shows the defects of the solved device (voids
  and particles as markers, dislocations as lines, planes; their number in
  the title; `Layers…` → `Defects` hides them) - before, only the Structure
  tab drew them, so a defect could not be found in the current view.
- GIF export: one colour palette for all the frames, no dithering. Each frame
  had its own palette, so the static colour scale and map shimmered and
  drifted from frame to frame; now only the particles move (and the files
  are smaller). The README GIFs are remade with it.
- README: the still picture of the VDMOS flow is gone (the GIFs show it).
- GUI smoke test: the GIF frames share one palette; the defect template
  shows its three defects in the 3-D current view.

## 0.2.3 (2026-11-15) - the current animated in 3-D

- Current tab: `▶ Animate` with `3-D` ticked also animates the 3-D view -
  particles travel through the device along the 3-D current (the field of
  the whole device, not one plane), started with probability ∝ |J| and
  moving at a speed that grows with log |J|, measured in the drawn box so a
  thin device does not slow them. The view can be turned while it runs (the
  frame is projected at the present angle over the kept background), and
  untick `3-D arrows` to see the particles alone. `GIF…` saves the 3-D view
  too, as it is turned. The map and the 3-D view can run together or alone.
- README and manual: animated GIFs of the electron flow in the 55 V VDMOS
  cell - the map with its flowlines, and the 3-D view.
- Validation: 3-D particles in a helical field keep their distance from the
  axis (5.5e-4 after a quarter turn, in a flattened view box) and move with
  the drift: 240 checks (185 without the templates).

## 0.2.2 (2026-11-15) - current flow pictures, R_DS(on), capacitances

- Current tab: `Show` picks the total current J, the electron flow (−J_n,
  where the electrons go) or the hole flow; `Hide below` drops arrows,
  flowlines and particles where |J| is under a fraction of its maximum
  (leakage paths vanish); `log |J|` colours the map on a log scale.
- Flowlines: lines that each carry the same share of the in-plane current -
  contours of a stream function built from the finite-volume face currents
  of the solution, exact in a 2-D device (path-independent to round-off);
  in a VDMOS cell they show the electrons squeezing through the JFET neck
  and fanning out at about 45° into the drift region. Where current leaves
  the plane (3-D devices) evenly spaced streamlines are drawn and labelled.
- `▶ Animate`: particles flow along the current of the in-plane map, started
  with probability ∝ |J| and moving at a speed that grows with log |J|;
  `Particles`, `Speed`, and `GIF…` saves the animated map.
- R_DS(on): the I-V tab extracts it from an output curve (slope at
  V_DS → 0) or a transfer curve taken at a small V_DS - per simulated cell,
  specific (mΩ·cm², cell footprint) and, with the new `Power device` section
  of the Sweep page (active area, series resistance outside the mesh,
  package), for the die. Analysis → `On-resistance by region…` splits the
  dissipated power J·∇E_F over the regions (channel, JFET, drift,
  substrate) and gives each one's share R_i = P_i/I².
- Capacitances: `Capacitances (quasi-static C-V)` on the Sweep page adds the
  capacitance matrix C_ij = dQ_i/dV_j at every point (each terminal moved by
  a few mV and re-solved). A terminal's charge is Gauss's law around its part
  of the device (its contacts and the semiconductor of the same majority
  carrier connected to them), so no large node charges cancel. A MOSFET
  drain sweep gives the datasheet curves C_iss, C_oss, C_rss (new C-V panel,
  log axis) and Q_oss, E_oss, C_o(tr), C_o(er); a diode or MOS capacitor
  gives C(V). Exact at low frequency in the off state (reciprocity and
  charge conservation are reported, ~1e-6); approximate when a channel
  joins two terminals (flagged). Analysis → `Capacitances at this bias…`
  gives the full matrix. CSV export includes the curves.
- Results: the largest field in the insulators (a gate oxide) and where it
  is - the design limit of SiC trench MOSFETs.
- Defects: `Interface traps 4H-SiC/SiO2: band tail`, acceptor states rising
  exponentially towards E_c (Potbhare et al. 2006/2008: D_edge 5.7e13
  cm⁻²eV⁻¹, E_t 67 meV).
- Limitations documented: the Lombardi surface mobility is silicon only (a
  4H-SiC channel keeps its bulk mobility, so SiC channel resistance comes
  out several times too low), no c-axis mobility anisotropy, uniform
  doping only, capacitances quasi-static (no AC solver, no switching gate
  charge).
- Device files keep the C-V option and the power-device settings (checked
  when a file is opened).
- Validation: section 19 (25 checks: junction and MOS capacitance against
  the depletion formula and the exact low-frequency curve, Gauss oxide
  field, reciprocity and charge conservation of a VDMOS, C_o(tr)/C_o(er),
  R_DS(on) slope and Joule shares of a resistor bar, VDMOS flowlines against
  the drain current, particle tracking, the SiC band tail): 238 checks (183
  without the templates).

## 0.2.1 (2026-11-10) - fixes from the physics and code review

- Material parameters: silicon low-field mobility is now Masetti et al.
  1983 (it mixed Masetti's and Arora's parameters: electrons were 6–14 % too
  high at 1e16–1e17 cm⁻³, 50 % at 1e20); silicon saturation velocity and β
  follow Canali's temperature laws (v_sat,n 22 % lower at 400 K); every
  material has its own mobility temperature exponents (silicon's were used
  for all); GaAs and InP electron mobility from Sotoodeh et al. 2000.
- 4H-SiC: radiative coefficient 1.5e-12 cm³/s (it was 1e5 too small), hole
  mobility N_ref 1.76e19 cm⁻³ (it was 7.5x too small: holes 17–25 % too slow
  at 1e18–1e19), electron affinity 3.7 eV (SiC/SiO₂ offset 2.75 eV).
- Si radiative coefficient 4.73e-15 cm³/s (Trupke 2003); the neutron-damage
  (Perugia) traps take the cross-sections of the cited paper; AlGaN bowing
  cited to the right paper.
- Avalanche: a bias point counts as converged only when the impact-
  ionisation generation has settled (its total and the extrapolated rest of
  the multiplication series) or lies below the current resolution; currents
  just below breakdown crept up by 15–25 % on re-solving, now by a few per
  cent at most, and that remaining uncertainty is added to the resolution
  floor. The breakdown voltages are unchanged.
- I-V analysis: the diode ideality uses kT/q at the sweep's temperature and
  fits the straightest two decades (no series-resistance roll-off); V_th
  subtracts V_DS/2 in the linear region and uses √I_D in saturation; SS is
  the steepest decade above the resolution floor; f_T is taken per interval
  at the right collector current (the Kirk peak sat at the wrong current on
  coarse sweeps); the extraction functions are module-level and tested.
- Results: the convergence flag belongs to the solution shown (pinned and
  A/B results showed the last solve's), and the Kirchhoff line checks the
  contacts' own fluxes (it was zero by construction).
- Robustness: more than 32 contacts or 16 materials is an error (they were
  dropped silently); device files are checked before they are applied (a bad
  file leaves the editor unchanged and names the field); Run refuses
  non-positive sizes, inverted regions and temperatures outside 20–2000 K;
  the core's grid and node getters return NaN for a bad index instead of
  crashing.
- Help and manual: limitations (Boltzmann statistics, full ionisation, no
  negative differential mobility, breakdown above the ionisation data's
  field range, low-current accuracy, limits) and the About text updated.
- Validation: section 18 (25 checks: mobility tables, temperature, limits,
  the extraction functions on exact curves) and a coarse-sweep f_T check:
  213 checks (158 without the templates).

## 0.2 (2026-11-09) - still a test version

- Three new templates:
  - `RW: Si PNP power BJT 250V (MJ21193)` and `RW: Si NPN power BJT 250V
    (MJ21194)`: a 3-D section of a vertical power transistor with a comb
    (interdigitated) emitter - emitter and base-contact fingers joined by
    bus bars; shows current crowding, high injection and quasi-saturation,
    with hFE inside the datasheet limits.
  - `RW: Si lateral PNP LDO 1A (LM2940)`: one round-emitter cell of the
    lateral PNP pass transistor of a bipolar LDO regulator, on the
    triangular mesh; its sweep shows dropout (saturation, rising base and
    substrate current).
- MIT licence ([LICENSE](LICENSE)) and a citation file
  ([CITATION.cff](CITATION.cff)); a note on trademarks and part numbers.
- Sources: the datasheets and patents behind the new templates, Hauser,
  Kirk and Webster for the effects they show, five citations that were
  missing (Ibbetson, Vegard, Fang-Howard, Dowell-Jarratt,
  Sutherland-Hodgman) and updated company names; the Lombardi
  surface-mobility parameters are traced to Lombardi et al. (1988), with an
  open-access paper that lists them.
- Impact ionisation (avalanche breakdown) in the core: Chynoweth law with
  the van Overstraeten - de Man coefficients for Si (GaAs, 4H-SiC and GaN
  from the literature), an optical-phonon temperature factor, F along the
  current; Solver page switch, `log10 G avalanche` in the 3D Slicer, and an
  avalanche breakdown voltage in the I-V tab instead of the old heuristic
  knee (kept for runs with the model off).
- BJT analysis in the I-V tab: every sweep point stores the device's
  electron and hole charge; Gummel sweeps get a third panel with the current
  gain and the quasi-static f_T against I_C (Kirk effect: the fall past the
  f_T peak); output curves get the Early voltage.
- Current tab: `Contact` and the panel 'Current under a contact' - the
  current density through a contact node by node (emitter current
  crowding), with max/mean and centre/edge ratios.
- Comparing designs: `Pin sweep` and `Pins…` (reference curves drawn under
  later sweeps, with their own parameters; show/hide, rename, colour,
  remove, CSV, show the fields of a pin) and `A/B compare…` (capture two
  designs - whole editor state - or two variants of a template, run the
  same sweep on both).
- Visibility: `Panels ▾` on every plot tab hides panels (the rest get the
  room); `Layers…` (Structure and Current tabs) hides regions, contacts and
  defects in the 3-D view (optionally in the section), sets the opacity of
  each part - or of all regions and all contacts (see-through contacts) -
  and can show the insulators in 3-D.
- Current tab: the device structure under the current arrows - `Map`:
  `|J|`, `structure` or `|J| + structure` in the in-plane map, `Structure in
  3-D` around the 3-D arrows, with its own `Opacity` slider (parts hidden or
  given an opacity in `Layers…` keep it).
- I-V tab `Table…`: the parameters of the last sweep and the pinned sweeps
  side by side (V_th, SS, I_on/I_off, n, J_0, V_A, BV, β, f_T, V_M, noise
  margins …) with the temperature and physics models of each, differences
  from a chosen reference column (mV, ×, %), copy as tab-separated text,
  CSV export.
- Five templates with A/B variants (55 in all), group `BJT effects &
  breakdown`: Kirk effect (collector 1e16 / 1e17), emitter current crowding
  (one 20 um emitter / four 5 um fingers), Early effect (base 5e16 / 2e17),
  Si p+n avalanche diode (impact ionisation on / off), NPN BV_CBO / BV_CES /
  BV_CEO.
- A floating terminal whose swept terminal is the one observed (the open
  base of BV_CEO) is plotted as an I-V curve with the open terminal's
  voltage. With impact ionisation on, sweeps end after two failed points in
  a row.
- Device files remember the impact-ionisation switch; the old files open as
  before.
- Validation: section 17 (avalanche breakdown against the ionisation
  integral and Baliga's closed form, its temperature dependence, the stored
  charge, the transit time of a short-base diode, the Early-voltage and f_T
  extraction); section 9 covers the 55 templates (187 checks with
  `--templates`).

## 0.1 (2026-10-08) - first public version (test version)

The first public release. SemiSim 3D was developed privately before this
(internal versions 7.x); 0.1 starts the public numbering.

- 3-D drift-diffusion core in C with OpenMP: box method on graded
  rectangular meshes or triangular prisms, Scharfetter-Gummel fluxes,
  Newton-Poisson with multigrid CG, BiCGSTAB with aggregation multigrid, a
  Gummel map with Anderson acceleration, adaptive bias continuation with a
  sweep predictor, adaptive mesh refinement.
- Physics: heterojunctions, band-gap narrowing, doping- and field-dependent
  mobility with surface mobility, SRH/Auger/radiative recombination, quantum
  confinement (MLDA), gate tunnelling, metal contacts with real barrier
  heights, GaN polarisation, defects (deep levels, interface traps, voids,
  particles, dislocations, radiation damage).
- Python/Tk interface: device editor, 47 templates, bias points and sweeps,
  nets and floating terminals, 3-D structure and solution views, I-V
  analysis, help with the full manual.
- Linux, WSL2 and macOS: `install.sh`, automatic build of the core
  (`semibuild.py`), CI on Ubuntu and macOS.
- Validation: `validate.py`, 167 checks against closed-form theory (47 templates).

Known gaps: see Limitations in [docs/MANUAL.md](docs/MANUAL.md#limitations).
