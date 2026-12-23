# How Simulatoriusz works: the physics and the numerics

This page explains what the simulator computes and how it gets there: the
equations, how they are put on a mesh, how the system is solved, how time
enters, what numbers are taken from a solution, and how all of it is
checked. It is written for a reader who knows a little semiconductor physics
and wants to see inside. The compact list of what the core implements is in
the manual ([How the core works](MANUAL.md#how-the-core-works)), what it
does not model under [Limitations](MANUAL.md#limitations), and every model's
source in [SOURCES](SOURCES.md). The [theory guide](theory/README.md) is the
long version: twelve chapters with the derivations, the parameter values,
worked examples and the checks of every model.

The two animations computed by the simulator show converged solutions of
the core, frame by frame; the three drawn with Manim are schematics. How to
make them again: [the animations](#9-the-animations-on-this-page).

1. [The model: drift-diffusion](#1-the-model-drift-diffusion)
2. [From equations to numbers: the box method](#2-from-equations-to-numbers-the-box-method)
3. [The current along an edge: Scharfetter-Gummel](#3-the-current-along-an-edge-scharfetter-gummel)
4. [Solving the nonlinear system](#4-solving-the-nonlinear-system)
5. [Time: transient simulation](#5-time-transient-simulation)
6. [Numbers from a solution](#6-numbers-from-a-solution)
7. [How it is checked](#7-how-it-is-checked)
8. [Where it is in the code](#8-where-it-is-in-the-code)
9. [The animations on this page](#9-the-animations-on-this-page)

## 1. The model: drift-diffusion

Every point of a semiconductor carries three unknowns: the electrostatic
potential $`\psi`$ and the quasi-Fermi potentials $`\varphi_n`$,
$`\varphi_p`$ of the electrons and holes. Three equations tie them together.

**Poisson's equation**: the potential follows the charge,

```math
\nabla\cdot\left(\varepsilon\,\nabla\psi\right) = -q\left(p - n + N_D^+ - N_A^-\right) - \rho_\text{traps} - \rho_\text{fixed}
```

**Continuity**: carriers are conserved, apart from generation $`G`$ and
recombination $`R`$,

```math
\frac{\partial n}{\partial t} = \frac{1}{q}\,\nabla\cdot\mathbf J_n + G - R,
\qquad
\frac{\partial p}{\partial t} = -\frac{1}{q}\,\nabla\cdot\mathbf J_p + G - R
```

**Drift-diffusion currents**: drift in the field plus diffusion down the
density gradient (Einstein's relation $`D = \mu\,kT/q`$), which together
make the current flow down the gradient of the quasi-Fermi potential,

```math
\mathbf J_n = q\mu_n n\,\mathbf E + qD_n\nabla n = -q\mu_n n\,\nabla\varphi_n,
\qquad
\mathbf J_p = q\mu_p p\,\mathbf E - qD_p\nabla p = -q\mu_p p\,\nabla\varphi_p
```

**Carrier densities** (Boltzmann statistics) close the system: with
$`V_T = kT/q`$ and the band edges $`E_c = -q\psi - \chi`$,
$`E_v = E_c - E_g`$,

```math
n = N_c \exp\!\left(\frac{-q\varphi_n - E_c}{kT}\right),
\qquad
p = N_v \exp\!\left(\frac{E_v + q\varphi_p}{kT}\right)
```

Everything else the program models enters these four lines as a
coefficient or a source:

| Effect | Model (sources in [SOURCES](SOURCES.md)) | Enters as |
|---|---|---|
| Mobility | Masetti (Si), Caughey-Thomas/Arora (other materials), velocity saturation per edge; Lombardi surface mobility; 4H-SiC c-axis anisotropy | $`\mu_n`$, $`\mu_p`$ |
| Recombination | SRH with doping-dependent lifetimes, Auger, radiative; SRH through every deep level | $`R`$ |
| Avalanche | Chynoweth law, $`G = (\alpha_n\lvert J_n\rvert + \alpha_p\lvert J_p\rvert)/q`$ | $`G`$ |
| Heterojunctions, band-gap narrowing, quantum confinement (MLDA), image force | the band edges and densities of states of each node | $`E_c`$, $`E_v`$, $`N_c`$, $`N_v`$ |
| Incomplete ionisation (4H-SiC) | Boltzmann occupancy of the dopant levels | $`N_D^+`$, $`N_A^-`$ |
| Traps, interface states, oxide charge | occupancy from SRH statistics | $`\rho_\text{traps}`$, $`\rho_\text{fixed}`$, $`R`$ |
| Ohmic contacts | $`\varphi_n = \varphi_p = V`$, $`\psi`$ from charge neutrality | boundary values |
| MOS gates | the oxide as a capacitor $`C_\text{ox}(V_G' - \psi_s)`$, or a meshed insulator | boundary flux |
| Schottky contacts, gate oxides | thermionic emission; Tsu-Esaki/WKB tunnelling | contact currents |

An applied voltage is a quasi-Fermi potential: an ohmic terminal at $`V`$
pins both $`\varphi_n`$ and $`\varphi_p`$ to $`V`$ at its nodes. The
potential is measured from the intrinsic level of the first semiconductor.

## 2. From equations to numbers: the box method

![Box method: a graded mesh, one node's box, the fluxes through its faces and the balance they make](anim/box_method.gif)

The device is covered by a mesh: a graded rectangular grid (fine where
junctions, gates and interfaces are, coarse elsewhere, and on request refined
where the solution bends), or triangular prisms that follow round and sloped
outlines (a 2-D Delaunay triangulation extruded along one axis). Each node
$`k`$ owns a box: on the rectangular grid the cell between the mid-planes to
its neighbours, on the prism mesh the Voronoi cell of the triangulation. Each
equation is integrated over the box, and Gauss's theorem turns the divergence
into a sum of fluxes through the faces:

```math
\sum_{b} A_{kb}\,F_{kb} = V_k\,S_k
```

with $`A_{kb}`$ the area of the face between node $`k`$ and its neighbour
$`b`$, $`h_{kb}`$ their distance and $`V_k`$ the box's volume. For
Poisson's equation the flux is the electric displacement through the face
and the source is the charge:

```math
\sum_b \frac{A_{kb}}{h_{kb}}\,\varepsilon_{kb}\left(\psi_b - \psi_k\right) + V_k\,\rho_k = 0
```

($`\varepsilon_{kb}`$ the harmonic mean of the two sides), and for the
electrons

```math
\sum_b A_{kb}\,J_{n,kb} = q\,V_k\left(R_k - G_k + \frac{\partial n_k}{\partial t}\right)
```

What leaves box $`k`$ through a face enters its neighbour, so charge and
carriers are conserved exactly, whatever the mesh. That is why the terminal
currents of a solution add up to zero (Kirchhoff) to round-off, and why a
terminal's current can be taken as the flux out of its contact nodes. A free
surface is a face through which nothing flows; an interface between two
materials is a face with a material on each side.

## 3. The current along an edge: Scharfetter-Gummel

![Scharfetter-Gummel: the density between two nodes, linear interpolation against the exponential profile, for a growing potential drop](anim/sg_flux.gif)

The flux through a face needs the current density on the edge between two
nodes. The densities change by orders of magnitude over a few nanometres, so
a linear interpolation between the nodes is badly wrong: on any practical
mesh it gives oscillating, even negative densities. Scharfetter and Gummel
solved the 1-D drift-diffusion equation exactly along the edge, for a
constant field and a constant current between the two nodes. The density
between them is then an exponential, and the current

```math
J_{n,ab} = \frac{q\,\mu_n V_T}{h}\Big[\,n_b\,B(\Delta) - n_a\,B(-\Delta)\,\Big],
\qquad
\Delta = \frac{\psi_b - \psi_a}{V_T},
\qquad
B(x) = \frac{x}{e^{x} - 1}
```

(the hole current the same with the roles of $`a`$ and $`b`$ swapped). With
no field it is plain diffusion, $`J \propto n_b - n_a`$; with a strong
field one of the two Bernoulli weights vanishes and the density of the
upstream node is carried along (upwinding). The densities stay positive and
the flux is exact for the exponential profiles a junction has, whatever the
mesh spacing.

In the core $`\Delta`$ also carries the band edges' change along the edge
(heterojunctions, band-gap narrowing, quantum confinement, the image-force
barrier), so a graded band is part of the same formula. The mobility is
taken per edge: the low-field value of the two nodes, reduced by velocity
saturation in the field that drives the carriers along that edge.

## 4. Solving the nonlinear system

With three unknowns per node, a 100,000-node device is a nonlinear system
of 300,000 equations. The core has two ways to solve it: **Newton's method
on all equations at once** where a direct linear solver fits the mesh (the
default, `auto`, since 0.2.8), and the **Gummel map** - one equation at a
time, the others held, repeated until nothing changes, and accelerated -
for everything else (large 3-D meshes, prism meshes) and as the fallback.

### The coupled Newton method

The unknowns are $`\psi`$, $`n`$ and $`p`$ of every node, and every
iteration solves the linearised system

```math
J(x_k)\,\Delta x = -F(x_k), \qquad x_{k+1} = x_k + \lambda_k\,\Delta x
```

where $`F`$ is the box-method residual of the three equations (section 2)
and $`J`$ its Jacobian: a 3 × 3 block for every node and each of its six
neighbours - the derivatives of the Scharfetter-Gummel fluxes, of the
recombination, of trapped and ionised charge. The rows are scaled by their
largest entry and the columns by $`V_T`$ for $`\psi`$ and by the
densities for $`n`$, $`p`$, so that 40 decades of density look alike to the
solver. The step length $`\lambda_k`$ comes from Deuflhard's natural
monotonicity test: a step is cut back until the next simplified Newton
correction (the same factors, the new residual) has shrunk.

* **The linear solver** is the program's own. A device one cell across in
  two directions gives a banded matrix (LAPACK-style banded LU). Otherwise
  the grid is ordered by **nested dissection** (George 1973): the box is cut
  in two by a plane of nodes across its longest side, the halves are cut the
  same way down to boxes of 16 nodes, and the planes are numbered last. The
  factorisation is **multifrontal** (Duff and Reid 1983): every box and
  every cutting plane is a small dense matrix (a front) that receives the
  updates of its children, is factorised with partial pivoting among its own
  rows, and passes its Schur complement to its parent. Fill stays in the
  fronts: for a 2-D layer of 4,000 nodes one factorisation is ~2·10⁸
  operations and 14 MB, ~10 ms. The fronts are worked through in blocks that
  fit the processor's caches (Goto and van de Geijn 2008), separate branches
  of the tree and the blocks of a large front on several cores; every number
  comes from the same operations in the same order on any number of cores,
  so the result does not depend on it.
* **2-D devices.** A device built as a 2-D cross-section extruded along z
  has the same solution in every z-layer. Before a solve the core compares
  the layers of the device itself - materials, doping, charge, traps, light,
  strain, contacts, node by node, to 10⁻¹⁰ (0.4) - and when all are the same
  it computes one of them, as wide as the whole device: the equations, the
  mobilities, the currents, every part of the work and not the linear system
  alone. The solution is handed out for every layer, and one node that
  differs brings the whole mesh back. (Up to 0.3.4 the whole mesh was
  assembled and only its linear system reduced to one layer.)
* **Lagged terms.** Mobility, avalanche generation, tunnelling and the
  metal-contact exchange are re-evaluated at every iteration from the
  current state. The velocity-saturation mobility of each edge depends on
  the quasi-Fermi potential and $`\psi`$ at its two nodes only; near the
  solution its derivatives join the Jacobian - without them a saturated
  channel converges linearly (a GaN HEMT at 0.75 per iteration, 40
  iterations; with them in 4-6). Far from the solution they are left out:
  the lagged iteration is the more robust there.
* **Carriers in balance** (0.4). At the edges of a depletion layer, and in the
  tail that the holes of a p⁺ region reach into the junction's peak field, a
  strong drift and a strong diffusion cancel, and the density follows the
  potential as $`e^{\mp\psi/V_T}`$. A linear update leaves the two out of
  balance by the square of the relative change: nothing to those carriers, but
  thousands of times a leakage. The avalanche model takes that flux for a
  current and the peak field multiplies it, so that the next iteration answers
  to an avalanche that is not there (four times the real one on a 34 V diode's
  knee; a current drive ended 0.2 V off, or nowhere). With impact ionisation on,
  the share of a density that is in balance (1 less its flux over the larger of
  the flux's two parts) therefore moves by $`e^{y}-1`$ instead of its linear
  update $`y`$. The last steps, once no potential moves by more than a microvolt,
  are linear again: at a fixed potential the equations are linear in the
  densities, and $`y`$ solves them exactly.
* **Reused factors.** While the updates shrink at least threefold per
  iteration, the next one reuses the last factorisation (a simplified
  Newton step costs a solve, ~10 % of a factorisation); the final step of a
  steady state is always a fresh one, which takes the residual to round-off.
* **Convergence.** The update must fall below the tolerance (1e-8 V by
  default) and the terminal currents must have settled. A state whose
  scaled residual is at round-off is accepted whatever the update says: in
  a floating region (no contact to its majority carriers) the Jacobian is
  nearly singular and round-off alone produces updates of 10⁻⁴ V.
* **Continuation and fallback.** As for the Gummel loop below, a bias is
  reached in steps, the next from the extrapolation of the last two; the
  step grows by the square root of the target over the first Newton update
  (the predictor's error). A Newton step that is damped to a few per cent
  three times, or stalls, fails early; the bias step is shortened, and
  where it still fails the Gummel loop takes over from the step's start.

Newton's error falls quadratically, so its last update bounds it; the
Gummel loop converges linearly and stops when its updates are small, which
can leave it short of the solution by more than the update suggests. On
the IGBT template's on-state at 4.4 V, both at their default tolerances
against a solution 1000× tighter: Newton 4·10⁻¹⁰, the Gummel loop 3·10⁻⁶.

| benchmark (2 cores) | Gummel loop | coupled Newton |
|---|---|---|
| VDMOS output sweep, 21 points (14,608 nodes) | 202 s | 7.7 s |
| VDMOS transfer sweep, 21 points | 91 s | 16 s |
| GaN HEMT output sweep, 21 points (8,976 nodes) | 99 s | 13 s |
| IGBT on-state sweep, 26 points (19,776 nodes) | 167 s | 10 s |
| VDMOS gate turn-off transient, 20 ns | > 560 s (stopped at 9 of 20 ns) | 58 s |
| IGBT turn-off transient with tail, 1 µs | gave up at 0.31 µs after 420 s | 84 s |

(`tools/bench.py`; the currents agree within 4·10⁻⁵, the Gummel loop's own
error.)

### The Gummel map

```mermaid
flowchart LR
    X["state x = (ψ, φn, φp)"] --> M["mobility, recombination<br/>and band data from x"]
    M --> N["electron continuity<br/>(linear at fixed ψ)"]
    M --> P["hole continuity<br/>(linear at fixed ψ)"]
    N --> S["Poisson at the new φn, φp<br/>(Newton)"]
    P --> S
    S --> G["g(x) = (ψ*, φn*, φp*)"]
    G --> A["Anderson mixing of<br/>the last ≤ 12 iterates"]
    A --> C{"converged?"}
    C -- no --> X
    C -- yes --> R["bands, fields, currents"]
```

* **Continuity** is linear in the densities once the potential is fixed:
  one sparse linear system per carrier. The densities span 40 decades and
  more (10¹⁹ cm⁻³ in a contact region, far below 1 cm⁻³ in a depleted
  one), so the system is
  solved for the density divided by a per-node scale, with each row scaled
  too: the linear solver's tolerance then means the same relative accuracy
  for every node. Solver: BiCGSTAB, preconditioned with an algebraic
  multigrid built by aggregation (its prolongation weighted with the
  Slotboom factors, so that the coarse levels see the exponential
  densities). A small terminal current can go on creeping when the potentials
  have long settled, since these solves stop a little short of it (the
  substrate current of a lateral PNP, 1 nA beside 300 nA in the collector);
  from then on they are carried to 10⁻¹⁰ (0.4).
* **Poisson** at fixed quasi-Fermi potentials is nonlinear (the densities
  depend exponentially on $`\psi`$): Newton's method with a backtracking line
  search; each Newton step is a symmetric positive definite system, solved
  by conjugate gradients with an aggregation multigrid preconditioner.
  Trapped charge and its derivative enter the Newton step.
* **Anderson acceleration** treats one sweep through the equations as a
  fixed-point map $`x \mapsto g(x)`$ on the whole state and combines the
  last iterates (up to 12) into the next one, the way a secant method
  would. A plain Gummel loop converges slowly under strong injection, where
  the equations are strongly coupled; Anderson mixing makes it practical.
* **The maximum principle**: in a steady state no quasi-Fermi potential can
  lie outside the range of the terminal voltages, so the iterates are
  clamped to it. A continuation step's start is clamped to the range of its
  own voltages and the target's together: clamped to the target's alone, a
  level left at the bias the step comes from can land far from the
  potential of a depletion layer the step has not moved yet, and the
  density overflows (seen on a 4H-SiC PiN on its way back from −1200 V).
* **Continuation**: a bias is reached in steps, each starting from the
  extrapolation of the previous ones; gates are ramped before drains, and
  a sweep's next point starts from the secant prediction through the last
  two. A failed step is retried shorter; where the iteration count is set by
  the Gummel contraction rather than by the step length, fewer and longer
  steps are taken. Steps on the way are solved to a looser tolerance (they
  only have to lead to the target), except on the way towards breakdown
  (a step that widens the span of the terminals' voltages) with impact
  ionisation or band-to-band tunnelling on: near breakdown a loosely solved
  state can pass for converged with its current orders of magnitude off.
  On the way back they stay loose, so a step can cross a fold (from a
  snapback's high-current branch, which ends at the holding point, back to
  the low-current branch). When a bias cannot be reached, the solve keeps
  the last state solved to the full tolerance - its last step, solved
  fully once more, or an earlier one - and reports the voltage it reached.
* **Terminal currents** are the flux balance of each contact's nodes.
  They add up to zero over all terminals; each terminal reports the better
  resolved of its own flux and minus the sum of the others, with a
  round-off resolution floor (currents below it are marked as noise). A
  solve has settled when no terminal current moves by more than its floor
  between iterations. Contacts that share a net (the Schottky fingers and
  p⁺ stripes of a JBS anode) are one terminal: since 0.3.2 each is judged
  against the flux of its whole net - a finger carrying 1e-23 A next to
  stripes that carry 1e-2 A jitters by 1e-26 A, which is nothing to the
  terminal but failed against the finger's own flux (the C4D template's
  stall at −3.6 V with thermionic-emission contacts).
* **Fermi-Dirac statistics on the Gummel loop** (0.3.2): the degeneracy
  factors follow the densities at every iteration, so in a large degenerate
  device the potentials settle to round-off while the currents keep moving
  by ~1e-12 of their flux - about the 4·r/V_T that the factors' own
  rounding allows. When the potentials and densities have settled, an
  intermediate continuation step is accepted on them, and the last step on
  currents settled to that level (the LM2940 cell, which stalled at 40 mV,
  now converges in 37 iterations).
* **The avalanche knee** (0.3.2): near breakdown the current rises by
  decades within a fraction of a volt, and a fixed voltage inside the knee
  is so ill-conditioned that an iteration which lags the generation
  stalls; worse, below the knee the leakage sits at the current's
  resolution floor, so a lagged multiplication is accepted before it has
  settled, and from such a state no step into the knee converges. A
  voltage sweep with impact ionisation (or band-to-band tunnelling) on
  therefore solves its steps towards breakdown with the generation's exact
  derivatives in the Newton Jacobian, retries a failed point in smaller
  steps (if those stall too: a jump past the knee and a voltage step back),
  and once a point lands past the knee (over 100× the last good
  current) traces the knee back down from there with a current drive -
  a current source is well posed where a voltage source is not. A step
  whose current falls is solved again with the generation lagged: with the
  exact derivatives a point close to breakdown can accept a state that is
  no solution (a tiny update no longer means a small residual).
* **The knee from below** (0.4). A sweep with impact ionisation knows the
  breakdown voltage before it gets there. The avalanche gain $`g`$ of the
  states on the way out (*The avalanche gain and the breakdown voltage*, below)
  is nearly straight as $`\ln g`$ against $`1/V`$, and the voltage where it
  reaches 1 is the knee's vertical asymptote. Below it a steady state exists at
  every voltage, the leakage multiplied by $`1/(1-g)`$. The sweep steps up to
  it, each time by 4/5 of what is left and to five times the current, until
  that current stands a thousand times above its resolution; from there a
  current drive takes it through the knee to the sweep's next voltage. The start
  matters: next to the breakdown the round-off of the currents is multiplied
  like the leakage, and from a current of a hundred resolution floors a current
  drive does not find its first point. A leakage that does not grow with the
  gain, at its floor or on another way than the avalanche, shows no knee: the
  sweep ends within 0.25 % of the breakdown, because the solvers of such a
  device take a minute and more for a step where $`1-g`$ is a thousandth. The
  drift region's carriers move at their saturation velocity in the knee, so the
  derivatives of the avalanche's generation contain those of the mobility too:
  without them the knee of a 60 V power MOSFET converged by a factor of two per
  iteration at 0.2 µA and not at all at 1 µA, with them in 4 iterations per
  point.
* **States that do not exist** (0.4). Above the breakdown only the carriers' own
  space charge or a series resistance holds the current. A state there that
  carries less than 1 mA/cm² while its gain is 1 or more is the leakage, not
  multiplied, which a solver took for the solution: it counts as failed.
* **What the Gummel loop leaves of the multiplication** (0.4). The loop lags the
  generation: a round adds the fraction $`1-g`$ of what is missing, and the loop
  ends when a round changes little. A multiplied leakage came out up to three
  times too small that way, a current past the knee up to 1 %. The potential is
  right by then, and at a given potential the pairs' equations are nearly
  linear, so a few Newton steps with the generation's derivatives take the
  state the rest of the way.
* **Folds** (0.4). At a high current the avalanche's own carriers shape the
  field. The electrons that cross an n drift compensate its donors and then
  outnumber them, the field grows again at the far end, and pairs are made at
  both ends for less voltage (Egawa 1966); or the current opens a parasitic
  transistor. The voltage then falls while the current rises, and above the fold
  a voltage sweep has no next point. A current drive follows the curve; once the
  voltage has come back by 2 %, its highest value is reported as the voltage at
  which the device snaps back. A 1.7 µm drift of 2e16 cm⁻³ breaks down at 33.8 V
  and folds at 45.1 V (validate.py section 52); a drift that is depleted from
  end to end before the breakdown has no rising branch at all, and folds where
  it breaks down (3.7 µm, 1e15 cm⁻³: 95.7 V).
* **Blocking devices whose leakage is lost** (0.4): a GaN HEMT or a SiC
  MOSFET that is switched off holds $`10^{-36}`$ to $`10^{-96}`$ carriers per
  cm³ in its depletion layers. The coupled Newton then starts from the
  quasi-Fermi levels of carriers that are not there; where the potential
  moves next they come back as a charge that pins it, and the depletion edge
  creeps by about a volt per iteration. Such a device takes another path: a
  Gummel loop in which Poisson's equation is solved with every carrier too
  thin to matter taken out of the way, and each continuity equation is solved
  *directly*, in unknowns in which the elimination loses nothing. In the
  unknowns (outflow coefficient) × (density) the matrix of one carrier's
  equation is a conservation law - what leaves a node arrives in its
  neighbours or is lost - so each pivot can be summed up from the entries of
  its column instead of being what a subtraction leaves (Grassmann, Taksar
  and Heyman 1985; O'Cinneide 1993). Every number stays a sum of terms of one
  sign, and each density comes out right to its last digits, whether it is
  $`10^{20}`$ or $`10^{-90}`$, also in a floating region whose only way out is
  a junction leaking $`10^{-30}`$ of its internal fluxes. A step of 50 V
  takes 2-5 rounds. (A floating region that only a trickle reaches - an open
  emitter behind a punched-through base - closes a nearly constant fraction of
  its remaining distance per round instead; once two rounds in a row show the
  same ratio its level jumps to the limit of that geometric series, Aitken's
  extrapolation, and the next rounds confirm it.) It goes first in a wide-gap device whose terminal
  currents lie below their resolution, and gets its turn in any device that
  blocks (no terminal above 1 mA/cm²) where the Newton path fails: an IGBT
  or a thyristor in forward blocking, whose base floats between two
  junctions.

Each frame below is one converged solve of this loop: a 1-D silicon p-n
junction (10¹⁷ cm⁻³ on both sides) with the anode stepped from −2 V to
+0.75 V. In reverse the space-charge region widens and empties; forward,
the quasi-Fermi levels split by $`qV`$ across the junction
($`np = n_i^2 e^{qV/kT}`$, the law of the junction), the minority carriers
are injected and the current rises exponentially.

![A Si p-n junction from -2 V to +0.75 V: bands and quasi-Fermi levels, electron and hole densities, the current](anim/pn_bias.gif)

## 5. Time: transient simulation

In a transient the time derivatives in the continuity equations are kept.
They are replaced by backward differentiation formulas (BDF): with the step
$`h`$ and the ratio $`\omega = h/h_\text{prev}`$ of the step to the one
before, the second-order formula on a variable step is

```math
\left.\frac{\partial n}{\partial t}\right|_{t+h} \approx \frac{1}{h}\left[\frac{1+2\omega}{1+\omega}\,n(t+h) - (1+\omega)\,n(t) + \frac{\omega^2}{1+\omega}\,n(t-h_\text{prev})\right]
```

(BDF1, backward Euler, for the steps after a corner of the input). Every
time level is then a nonlinear solve like a steady state, with a storage
term in every box. Poisson's equation holds at every instant: the field
follows the charge at once, and the current through a terminal is its
conduction current plus the displacement current, the time derivative of
its electrode's charge (by Gauss's law, with the same BDF formula, so the
terminal currents still add up to zero at every step).

```mermaid
flowchart TD
    H["held levels: the last two accepted states"] --> Q["predict the new level<br/>(polynomial through the held levels)"]
    Q --> L["solve the new level: Poisson + continuity<br/>with the BDF storage terms and the circuit"]
    L --> E{"local error ≤ rtol?"}
    E -- yes --> K["accept; the error sets the next step"]
    E -- no --> J["reject; shorter step"]
    J --> L
    K --> H
```

* **Step size.** The local truncation error is estimated from the
  difference between the new level and the polynomial extrapolation of the
  held levels (Milne's device); the step is accepted when it is below
  `rtol` and the next step follows from it. The observed order of accuracy
  is checked: 0.99 for backward Euler and 2.01 for BDF2 (validate.py
  section 26).
* **Solver.** Wherever the coupled Newton method of section 4 fits the mesh
  (a quasi-1-D device, a 2-D device, a small 3-D mesh), a time level is
  solved by it, the storage terms added to the Jacobian's diagonal;
  mobility, avalanche, tunnelling and the metal-contact exchange are
  re-evaluated at every iteration but held in the Jacobian. Large 3-D meshes
  use the Gummel loop of section 4 with the storage terms in (slower:
  minutes to hours).
* **Levels that fail** (0.4) are tried again from their start before the step
  is given up. First with the trace carriers' own start: minority carriers
  swept out of an n⁺ region extrapolate to $`10^{-16}`$ cm⁻³ and leave a
  singular matrix, so they are taken from their own continuity equation and
  keep pivots of their own size. Then with the avalanche generation's exact
  derivatives in the Jacobian - a device that clamps its circuit in
  breakdown has a gain near 1, and a generation that lags the iteration
  converges as slowly as $`\text{gain}^k`$. What helped stays on for the rest
  of the run. And where a depletion edge sweeps a node empty faster than the
  steps follow, the second-order formula's history
  $`(1+\omega)\,n(t) - \omega^2/(1+\omega)\,n(t-h_\text{prev})`$ goes
  negative and asks for a negative density: that step is taken with backward
  Euler, whose history is the density itself.
* **An avalanche that starts from nothing** (0.4). Past the breakdown voltage
  a trace of carriers multiplies as $`e^{st}`$ and takes tens of e-folds from
  the leakage to a current that the terminals see. The state *without* that
  current solves the implicit equations of a long step just as well, so a
  step longer than $`1/s`$ skips the growth, and the error estimate, blind to
  a trace, lets the voltage run away (a 21 V diode reached 190 V at 20 V/ns).
  With impact ionisation on, each accepted level is therefore asked for its
  growth rate $`s`$: the loss rate which, added to both continuity equations,
  brings the avalanche gain (below) back to 1. A step with $`hs > 0.5`$ is
  taken again with $`0.35/s`$, and the next one is at most $`0.4/s`$, until
  the avalanche carries a tenth of the run's largest current and the error
  estimate sees it. What remains is physical: a voltage that rises within a
  nanosecond overshoots, because the avalanche needs that time to build up
  from the leakage (delayed breakdown).
* **The circuit.** One terminal is driven by a source through a series
  $`R`$ and $`L`$, or by a current source; optionally a load capacitor
  $`C`$ (with a resistor across it) in series. In the Newton path the
  circuit adds one unknown, the terminal voltage, and one equation, solved
  together with the device; in the Gummel path a secant iteration finds the
  terminal voltage that satisfies the circuit. A circuit netlist (since
  0.2.9: R, L, C, sources, compact diodes, switches, a DC motor) is reduced
  at every time level to its Norton equivalent at up to four device ports,
  $`G V + I = S`$, and the port voltages join the coupled Newton system -
  one bordered column per port.
* Dopant ionisation stays in equilibrium with the carriers at every
  instant. Deep traps do too, unless trap dynamics is on (since 0.2.9):
  then every level's occupancy $`f`$ is a state of its own, filled and
  emptied at its capture and emission rates by the same BDF formula,
  $`\partial f/\partial t = c_n n (1-f) + e_p (1-f) - (e_n + c_p p) f`$,
  with its derivatives in the Newton rows of its node.

The animation is the template `Transient: Si PiN reverse recovery (t_rr)`:
a 600 V diode carries 10 A, then the source swings to −300 V. The current
falls through zero, but the electron-hole plasma stored in the n⁻ region
(a few 10¹⁶ cm⁻³, hundreds of times its doping) keeps the diode conducting
backwards until it is swept out from the anode side and recombines; then the
junction blocks and the current dies away. The run keeps the solved state at
evenly spaced moments, and each frame puts one of them back into the core.

![Reverse recovery of a Si PiN diode: the current and voltage, and the stored electron-hole plasma swept out of the drift region](anim/reverse_recovery.gif)

### Stabilized cycles

![Stabilized cycles: cycle-end values approaching the periodic state, and the extrapolated jump to their limit](anim/stabilized_cycles.gif)

With a periodic source the interesting answer is usually the periodic state
reached after the start-up has died away. With **Stabilized cycles** on, the
run goes on cycle after cycle until a cycle repeats the one before: the
state at the end of a cycle - every contact's current and charge, the
terminal and load voltages, the stored electron and hole charge - must
differ from the state at its start by less than the tolerance (each
relative to its peak or swing over the cycle), and so must the estimated distance
to the periodic state. When the changes shrink geometrically with ratio
$`\rho`$, the remaining distance is about $`d\,\rho/(1-\rho)`$ for a last
change $`d`$.

A smoothing capacitor makes this slow: it charges by a small fraction per
cycle (a 5 µF capacitor with 200 Ω across it takes about 80 cycles). Its
voltage at the cycle ends then approaches its limit geometrically, and
Aitken's $`\Delta^2`$ extrapolation jumps there,

```math
V_\infty \approx V_k - \frac{(V_k - V_{k-1})^2}{V_k - 2V_{k-1} + V_{k-2}}
```

once four cycle ends since the last jump shrink consistently: the ratios
$`r`$ of the last two changes lie between 0.3 and 0.999 and agree to within
$`(1-r)/4`$. The cycles after the jump verify it: the run only stops when a whole cycle
repeats. The capacitor template is stable after about 15 cycles instead of
77; validate.py compares the extrapolated search with plain cycling and
with the exact phasor solution of an RC circuit around a resistor bar.

### Small-signal AC (0.3.0)

At a steady state $`x_0`$ the device equations are $`F(x_0) = 0`$, and a
small voltage $`\delta V\,e^{j\omega t}`$ on one terminal moves the state by
$`\delta x\,e^{j\omega t}`$ with

```math
\left(J + j\omega\,C\right)\delta x = -\frac{\partial F}{\partial V}\,\delta V,
```

$`J`$ the Jacobian of the steady state and $`C`$ the storage matrix of the
transient (the time derivatives of the charges) - the sinusoidal
steady-state analysis of Laux (1985). The terms the Newton iteration lags
(field-dependent mobility, tunnelling, the metal contacts, avalanche) are
added to $`J`$ exactly, as a sparse matrix of finite differences with
coloured columns, so at $`\omega \to 0`$ the admittance is the DC
conductance. The complex system is solved by GMRES, preconditioned by the
complex factors of the program's own sparse direct solver (six real unknowns
per node), which serve many frequencies. The terminal currents of every
port give the admittance matrix $`Y(\omega)`$; from it $`f_T`$ ($`|h_{21}| = 1`$),
$`f_\text{max}`$ (Mason's $`U = 1`$) and $`C(\omega) = \text{Im}\,Y/\omega`$.

### Fermi-Dirac statistics (0.3.0)

With the switch on, $`n = N_c F_{1/2}(\eta_n)`$. It is written as
Boltzmann's density times a degeneracy factor,

```math
n = N_c\,e^{\eta_n}\,\gamma_n, \qquad \gamma_n = \frac{F_{1/2}(\eta_n)}{e^{\eta_n}} \le 1,
```

and $`\ln\gamma_n`$ joins the band parameters that the Scharfetter-Gummel
flux already carries (band-gap narrowing, quantum potential): an exact
equilibrium and the generalised Einstein relation follow. The Poisson,
equilibrium and metal-contact equations use the exact densities, and the
Newton Jacobian has $`\partial\ln\gamma/\partial n`$.

### Self-heating (0.3.0, phase 1)

After a bias point the lattice temperature solves
$`-\nabla\cdot(\kappa(T)\nabla T) = H`$ on the same mesh (the box method,
Picard iterations for $`\kappa(T)`$). Every edge's heat is its current times
the drop of its quasi-Fermi potential, and every node adds the recombination
heat:

```math
H = \sum_\text{edges} \tfrac12\left[I_n(\varphi_{n,a}-\varphi_{n,b}) + I_p(\varphi_{p,a}-\varphi_{p,b})\right] + q\,U\,(\varphi_p - \varphi_n)\,\Delta V ,
```

which sums exactly to $`\sum V_c I_c`$ (Wachutka 1990, without the Peltier
and Thomson terms). The device is then solved again at the ambient plus the
power-weighted mean rise until that temperature settles.

### The temperature map in the models and the heat in time (0.3.4)

Each semiconductor node takes a copy of its material at its own
temperature, rounded to 0.05 K (*thermal bins*: band gap, effective
densities of states, $`n_i`$, mobility, saturation velocity, impact
ionisation, lifetimes all at that $`T`$; at most 16 384 copies). An edge
between nodes at $`T_a \ne T_b`$ is a Scharfetter-Gummel edge with the
mean inverse thermal voltage and a term that keeps the flux zero when the
quasi-Fermi level is flat (the drift of $`\ln n`$ along the edge):

```math
\frac1{V_{T,e}} = \tfrac12\left(\frac1{V_{T,a}} + \frac1{V_{T,b}}\right),\qquad
u_a = \frac{\psi_a}{V_{T,e}} - \tfrac12\Delta\!\left(\frac{1}{V_T}\right)\left(\psi - V_T\ln\frac{n}{N_c}\right)_{\!a}
```

so $`J_n = -q\mu n\,\nabla\varphi_n`$ holds and a device in equilibrium
carries no current however its temperature varies (checked to $`10^{-24}`$ A).
The term enters the Newton Jacobian through the densities.

In time, the heat equation with $`\rho c(T)`$:

```math
\rho c(T)\,\frac{\partial T}{\partial t} - \nabla\cdot(\kappa(T)\nabla T) = H ,\qquad
c(T) = c_{300} + c_1\,\frac{(T/300)^\beta - 1}{(T/300)^\beta + c_1/c_{300}}
```

(Palankovski 2000, sec. 3.2.4), backward Euler with the time level's heat
$`H(t+\Delta t)`$ from the last accepted map - a staggered coupling, first
order in the step; the step is cut when a node would move by more than
$`\Delta T_\text{max}`$ (default 2 K), and the new map goes into the models
for the next level. Per step the box method's heat made equals the heat
stored, $`\sum C_k (T_k - T_k^0)`$, plus the heat into the sinks, exactly.
The linear systems: CG preconditioned by an incomplete Cholesky with a
modified diagonal (DIC), Picard iterations for $`\kappa(T)`$ and $`c(T)`$.

**Layers below a heat sink**: a 1-D chain of sub-layers under the contact's
whole area $`A`$ (thicknesses $`h_j`$ from 0.1 µm, each next 1.25x), coupled
to every contact node $`k`$ by $`A_k\,2\kappa_0/h_0`$, to each other by
$`A/(h_j/2\kappa_j + h_{j+1}/2\kappa_{j+1})`$ and to the ambient by
$`A/(h_\text{last}/2\kappa_\text{last} + R_\text{th})`$, with capacities
$`\rho c_j A h_j`$; solved in the same system (the chain's nodes after the
device's in the DIC ordering). A heated start sets them to the steady chain
under the contact's mean temperature.

**Z_th**: the bias point's heat held from $`t = 0`$, BDF2 steps of at most a
quarter of the time reached; $`Z_\text{th}(t) = (T_\text{max}(t) - T_\text{amb})/P`$.
A Foster network $`\sum_i R_i(1 - e^{-t/\tau_i})`$ on fixed $`\tau_i`$ (two
per decade) with $`R_i \ge 0`$ by non-negative least squares (Lawson and
Hanson 1974).

### Grains and variability (0.3.4)

**Grains** are a Poisson-Voronoi tessellation: seed points of intensity
$`1/d`$, $`4/\pi d^2`$ or $`6/\pi d^3`$ (one, two or three resolved axes;
$`d`$ the mean grain diameter, so a grain has the measure of a ball of
diameter $`d`$) over the film's box grown by one grain on every side, and a
node belongs to its nearest seed. A grain of a contact metal takes a work
function $`\phi_g`$ - drawn from the orientations' probabilities, or
$`\phi_m + \sigma\xi`$ with $`\xi`$ normal - and the core holds the shift
$`\Delta\phi_k = \phi_g - \phi_m`$ for each of the contact's nodes
(`api3_set_dwf`); every place that uses the contact's work function uses
$`\phi_m + \Delta\phi_k`$ instead (the gate condition, the Schottky
barrier, thermionic emission and tunnelling at that node).

A grain boundary in a semiconductor is a sheet of gap states. Node $`k`$
holds the boundary area

```math
A_k = \sum_{f} \tfrac12\,A_f\,\left|\hat n_{ab}\cdot\hat e_f\right| ,\qquad
\hat n_{ab} = \frac{\mathbf s_b - \mathbf s_a}{\lVert\mathbf s_b - \mathbf s_a\rVert}
```

over the mesh faces $`f`$ (area $`A_f`$, edge direction $`\hat e_f`$) to a
node of another grain: the staircase of faces between two grains, each
projected on the boundary's normal (the bisector of the seeds
$`\mathbf s_a`$, $`\mathbf s_b`$), adds up to the boundary's true area (a
tilted plane on a 2.5 nm mesh: within 0.08 %). Its states are $`N_t A_k/V_k`$
per level. With $`N_t`$ at midgap in a p-type grain the donor level empties
(an acceptor level in n-type fills): the boundary holds $`qN_t`$ and the
holes are pushed out on both sides. In the depletion approximation the
barrier is Seto's $`qN_t^2/8\varepsilon N`$; with the holes' Debye tail the
first integral of Poisson's equation gives

```math
u - 1 + e^{-u} = \frac{q N_t^2}{8\varepsilon N V_T},\qquad V_B = u V_T
```

(p 1e18, $`N_t`$ 2e12 cm⁻²: 0.1027 V against Seto's 0.0773 V; the simulated
barriers are within 0.16 %).

**Random dopants**: the number in each control volume is Poisson,
$`n_k \sim \mathrm{Poisson}(N_k V_k)`$, and $`\rho_k = n_k/V_k`$ is spread
by diffusion on the graph of neighbouring nodes of the same material,
$`\sigma^2 = 2Dt`$, in explicit conservative steps ($`\sum_k V_k\rho_k`$
exact) up to the cloud width $`\sigma = \tfrac12\bar N^{-1/3}`$ (0.5-20 nm).
A dopant's charge then acts by the long-range part of its Coulomb
potential only; point charges would make wells that trap the carriers of a
drift-diffusion model (Sano et al. 2002).

**Rough edges and oxides**: a profile with zero mean, standard deviation
$`\Delta`$ and the Gaussian autocorrelation $`e^{-d^2/\Lambda^2}`$ is white
noise on a grid of step $`\le\Lambda/4`$ convolved with
$`e^{-2u^2/\Lambda^2}`$ and scaled (in two dimensions the separable
kernel). The two edges of a gate, $`a(w) = B_\text{lo} + \delta_\text{lo}(w)`$
and $`b(w) = B_\text{hi} + \delta_\text{hi}(w)`$ along its width $`w`$, give
each surface node the gate area

```math
A_k = \left|[a(w_k), b(w_k)] \cap [x_k^-, x_k^+]\right|\,\Delta w_k ,
```

the part of its control area the moved gate covers (an edge between two
nodes counts); a rough oxide scales it by $`t_0/(t_0 + \Delta t_k)`$ (the
node's gate capacitance), with $`t_0 + \Delta t_k \ge t_0/4`$.

**Monte-Carlo**: seed $`i`$ of a run moves every seed on by $`i`$; the
spread is the sample standard deviation over the seeds (currents in
decades), which over $`n`$ seeds has a relative uncertainty of about
$`1/\sqrt{2(n-1)}`$ (18 % for 16 seeds). Dadgour's estimate for a gate of
$`N_g`$ grains with work functions $`\phi_i`$ of probabilities $`p_i`$,
$`\sigma_{\phi} = \sqrt{\sum p_i(\phi_i - \bar\phi)^2/N_g}`$, gives 24.5 mV for
the 45 nm TiN gate (16 grains); its Monte-Carlo gives 25 mV.

### Fields, critical fields and breakdown from one solution (0.3.1)

The field $`\mathbf E = -\nabla\psi`$ is differenced only between nodes of
one material (one-sided at a material boundary), so an oxide keeps its own
field. Each semiconductor node's critical field is the peak field of a
one-sided abrupt junction on its doping at breakdown, where the ionisation
integral (the solver's impact-ionisation coefficients) reaches one; an
insulator's is its dielectric strength (McPherson 2003). The Results tab follows the field line
through the peak field, integrates the ionisation along it and estimates the
breakdown voltage by scaling that line's field like an abrupt junction's
depletion layer ($`E \to kE(x/k)`$, the drop $`\to k^2`$ times) until the
integral is one.

### The avalanche gain and the breakdown voltage (0.4)

At a given potential the avalanche is linear: the pairs generated somewhere,
$`g(\mathbf r)`$, drift apart, and on their way out they make others,
$`g' = Kg`$. $`K`$ is applied by solving both continuity equations for the
source $`g`$ and taking the generation that the two currents cause. The steady
state

```math
g = g_\text{leak} + K g
```

exists as long as the largest eigenvalue of $`K`$ - the **avalanche gain**,
the number of pairs that one pair makes before it has left, once their
distribution has settled - is below 1; it multiplies the leakage by
$`1/(1-\text{gain})`$ and, however small the leakage, has no solution at 1.
In one dimension that condition is the ionisation integral; $`K`$ is the same
thing in three. The eigenvalue comes from a small Krylov space of $`K`$, whose
solves reuse the factors of section 4's direct continuity solve, so it costs
about as much as one bias point. The space is built again from the distribution
that it found until the eigenvalue stands to 10⁻⁴: where two places of a device
have nearly the same gain (the cell of a power MOSFET), the first one still mixes
them and lies up to 1 % high.

The breakdown voltage tool solves the device with the avalanche model *off*,
where a state exists at every voltage, and looks for gain = 1. No current has
to be resolved: a SiC diode that leaks $`10^{-20}`$ A gives its breakdown
voltage as exactly as a silicon one (three abrupt junctions in Si, 4H-SiC and
GaN agree with the ionisation integral of the depletion approximation's field
to 0.06 %).

**The loop gain.** The potential does not stand still when the avalanche's
carriers collect in a region they cannot leave (holes in a p base, electrons in
an n base): they open the junction beside it, and what that injects ionises
again. The same Krylov space is therefore built
a second time with $`K`$ applied through the *coupled* system: the pairs feed
both continuity equations of the Newton matrix (with Poisson's equation, the
contacts and the circuit's terminals in it), and the currents change with all
three unknowns. The largest eigenvalue is now the gain of the avalanche and the
transistors together: for an open base it reaches 1 where
$`(M-1)\,\beta = 1`$, the textbook condition for BV_CEO; for a thyristor or an
IGBT where the middle junction's avalanche closes the loop of its two
transistors. The device breaks down at the lower of the two voltages. The loop
gain is linear: it says where the off state becomes unstable at the currents
of that state, the leakage without avalanche. An open base's β grows with the
current, and the leakage that the avalanche multiplies is larger; a sweep of
such a device therefore runs away a little earlier (the NPN template at 12.2 V
against 12.7 V; at 2.5 V the thin-collector design of the BJT grid has a loop
gain of 0.50 without avalanche in the state and 0.62 with it).

A sweep uses the gain too: a step of a blocking device that ends beyond gain 1
is followed back to where it is 1, and the sweep reports that voltage as the
breakdown.

### Ruggedness tests (0.4)

Avalanche energy, short circuit, TLP and HBM are transients with the heat in
time (above) and a small netlist: an inductor with an ideal freewheel for UIS,
a stiff supply with a stray inductance for the short circuit, a 50 Ω line with
its pulse, a capacitor behind 1.5 kΩ and 5 µH. What the run is checked against:

* **UIS**: the inductor's current falls at $`(V_{AV}-V_{DD})/L`$, so the
  energy in the device is $`E_{AS} = \tfrac12 L I^2\,V_{AV}/(V_{AV}-V_{DD})`$
  (0.07 % in validate.py). The power falls linearly from
  $`P_0 = V_{AV}I`$ to zero in $`t_{AV}`$; made at the surface of a thick slab,
  that raises the surface by at most
  $`\Delta T = 0.532\,P_0\sqrt{t_{AV}}\,/\sqrt{\kappa\rho c}`$, at
  $`t_{AV}/2`$ (1.9 % in validate.py, whose heat is made within 3 µm).
* **Short circuit**: at constant power, $`\Delta T = 1.128\,P_0\sqrt{t}\,/
  \sqrt{\kappa\rho c}`$ bounds the temperature from above; the heat spread
  evenly over the drift layer and its diffusion length bounds it from below.
* **The end of a device.** The hottest node at 1500 K; a contact's hottest
  point at the melting point of its metal; after a short circuit's turn-off a
  current that grows again (the leakage of the hot blocking junction feeds
  itself: $`dP/dT`$ exceeds what the heat's path carries away); in avalanche a
  voltage below 60 % of its peak for good while the current still flows. This
  last one is thermal breakdown: at 700-750 K the pairs that heat generates in
  the junction's depletion layer carry the whole current, no avalanche is
  needed any more and the voltage collapses.

Every cell of the die carries the same current here. Real failures start in
one cell, one filament or one hot spot, so real limits are lower.

### Materials at high voltage and temperature (0.4)

* **4H-SiC, saturation velocity.** Electrons: $`v_\text{sat} = 2.2\times10^7
  (T/300)^{-0.46}`$ cm/s and $`\beta = 1.20\,(T/300)^{0.88}`$ (Hatakeyama et
  al. 2013); a short-circuited SiC MOSFET sees 600-1200 K, where the constant
  values used before gave 40-90 % too much. The values at 300 K are unchanged.
* **4H-SiC, impact ionisation.** The phonon factor
  $`\gamma = \tanh(\hbar\omega/2kT_0)/\tanh(\hbar\omega/2kT)`$ with
  $`\hbar\omega = 0.19`$ eV scales both the coefficients' $`a`$ and $`b`$, as
  for silicon: 1 at 300 K, the breakdown voltage +5 % at 600 K.
* **Silicon holes.** Van Overstraeten and de Man give holes two sets of
  coefficients, below and above $`4\times10^5`$ V/cm. With the phonon factor
  both sets shift, and at $`T \ne 300`$ K the two laws no longer met at that
  field: the coefficient jumped there. The switch now sits at
  $`\gamma E_0`$, where they do meet. At 300 K nothing changes; the breakdown
  voltage of a 1e16 junction rises by 0.3 % at 350 K, 0.8 % at 400 K and 2.5 %
  at 600 K.

### Process implants (0.3.1)

A recipe (ion, energy $`E`$, dose $`\Phi`$) takes the projected range
$`R_p`$, its straggle $`\Delta R_p`$ and the lateral straggle
$`\Delta R_\perp`$ from a range table (interpolated in $`\log E`$;
approximate, within ~15-20 % of SRIM; BF2 is boron at 11/49 of the energy).
A beam tilted by $`\theta`$ stops at the depth $`R_p\cos\theta`$ with the
vertical variance $`(\Delta R_p\cos\theta)^2 + (\Delta R_\perp\sin\theta)^2`$;
an ion found at depth $`d`$ entered the surface $`d\tan\theta`$ back along
the beam, so the mask window and each mask box (height $`h`$, shadow
$`h\tan\theta`$) are applied at the entry point with Gaussian edges of the
lateral straggle (products of error functions). Rotations (1, 2 or 4) share
the dose. An anneal at $`T`$ for $`t`$ adds $`2Dt`$ to every variance
(Fair's intrinsic diffusivities, an enhancement factor for transient
enhanced diffusion) and reflects the profile at the surface (an image
term); as implanted, the Gaussian is renormalised so that the whole dose
stays in the silicon. Recipe implants of one species add up and are capped
at the species' electrically active concentration.

### Strain (0.3.1)

Linear elasticity on a tensor grid of hexahedra (trilinear, $`2\times2\times2`$
Gauss points), the silicon and SiGe cubic with the crystal rotated into the
device's axes ($`x = [110]`$, $`y = [001]`$, $`z = [1\bar10]`$), the films
isotropic. The loads are eigenstrains: a SiGe region's lattice mismatch
$`(0.20x + 0.027x^2)/5.431`$ (Dismukes 1964) and a film's intrinsic stress
$`\sigma_0`$ ($`\varepsilon_0 = -\sigma_0(1-\nu)/E`$, isotropic: the eigenstrain that leaves a
biaxially clamped film at $`\sigma_0`$). Symmetry
planes at the $`x`$ and $`z`$ faces (the device repeats mirrored), the bottom
held; a device uniform along $`z`$ is solved in plane strain. Matrix-free
conjugate gradients with a Jacobi preconditioner, the element matrices
summed per material as Kronecker products. The stress at the nodes sets

- each axis' low-field mobility by piezoresistance,
  $`\mu_i/\mu_{i,0} = 1 - \sum_j \pi_{ij}\sigma_{jj}`$ with Smith's
  coefficients rotated to $`[110]`$, saturating (at most ×1.8 for
  electrons, ×3 for holes, at least ×0.4);
- the band edges by deformation potentials: the six $`\Delta`$ valleys
  shift by $`\Xi_d\,\mathrm{tr}\,\varepsilon + \Xi_u\varepsilon_{ii}`$ and
  $`E_c`$ moves by their Boltzmann average; the two top valence bands by
  $`a_v\,\mathrm{tr}\,\varepsilon \pm \sqrt{b^2/2\,\sum(\varepsilon_{ii}-\varepsilon_{jj})^2 + d^2\sum\varepsilon_{ij}^2}`$,
  $`E_v`$ their average. A SiGe node takes its valence-band offset
  $`0.74x`$ eV instead. The shifts enter the core as changes of the band
  parameters, so the densities, the barriers and the currents see them.

### Hot carriers (0.3.1)

The lucky-electron gate current (Tam, Ko and Hu 1984) over the
semiconductor under a top-face gate:

```math
I_g = W \iint \frac{|J|}{\lambda_r}\, e^{-\Phi_b/w}\, e^{-y/\lambda}\, P_\text{ox}\, F_V \,dx\,dy ,
```

with $`\lambda = 9.2`$ nm, $`\lambda_r = 61.6`$ nm,
$`\Phi_b = 3.2 - \beta\sqrt{E_\text{ox}} - \alpha E_\text{ox}^{2/3}`$ eV where
the oxide field attracts the carrier (plus the oxide drop where it repels
it), $`P_\text{ox} = e^{-y_0/3.2\,\text{nm}}`$. The mean energy $`w`$ relaxes
along the channel, $`dw/dx = qE_J - w/\lambda`$ ($`E_J`$ the field along the
current where it accelerates the carrier), and is capped at the potential
drop crossed since the source barrier; $`F_V`$ lets only a 0.1 eV tail
beyond that drop over the barrier. Holes: $`\Phi_b = 4.6`$ eV,
$`\lambda = 5`$ nm (assumed). The substrate current estimate is Hu's
$`I_\text{sub} = 2 I_D (\lambda E_m/\Phi_i) e^{-\Phi_i/\lambda E_m}`$,
$`\Phi_i = 1.3`$ eV, with the same cap. Ageing: interface traps
$`\Delta N_{it} = K[t\,(I_D/W)\,e^{-3.7\,\text{eV}/w}]^n`$ (Hu et al. 1985)
along the channel become interface-trap defects under the gate (a constant
$`D_{it} = \Delta N_{it}/1.12`$ eV across the gap, acceptor-like above
midgap); the monitor transfer curve is solved again after each stress time.

### Band-to-band tunnelling along paths (0.3.2)

The local models (Hurkx, Kane) give each node a generation from its own
field. With `btbt_nonlocal` on (models bit 13), each node of the
rectangular mesh whose field is above 5e4 V/cm follows the band edges
along the field both ways: for sub-energies $`E`$ in its cell's span
($`w = F h_u`$ wide, $`h_u`$ the cell's size along the field) a path runs
up the potential to $`x_2`$, where the conduction band has come down to
$`E`$, and back to $`x_1`$, where the valence band has come up to $`E`$.
Its rate is Kane's with the two-band WKB integral of the real band
profile,

```math
G = A\left(\frac{F_a}{1\ \text{V/cm}}\right)^{P} \exp\!\left(-\frac{8B}{\pi E_g^{3/2}}\int_{x_1}^{x_2}\sqrt{\frac{\varepsilon\,(E_g-\varepsilon)}{E_g}}\,dx\right),\quad F_a = \frac{E_g}{x_2-x_1},\ \varepsilon = E - E_v(x),
```

which is $`A F^P e^{-B/F}`$ wherever the field is uniform. A path that
leaves the semiconductor or is longer than 40 nm does not exist. The net
rate couples the occupations at the path's ends: the electron leaves the
valence band at $`x_1`$ (hole quasi-Fermi level there) for the conduction
band at $`x_2`$ (electron quasi-Fermi level there),

```math
R = -G\,\big(\langle f_v\rangle - \langle f_c\rangle\big),
```

with the Fermi factors averaged over the cell's span, so the narrow
forward window of a tunnel diode (qV wide, a fraction of a nanometre at
MV/cm) counts in full on any mesh. The term enters the continuity
equations implicitly, like SRH (its derivatives in $`n`$ and $`p`$ are
positive). Forward bias makes $`R`$ change sign: the Esaki current, which
the local models do not have, and the valley once the bands stop
overlapping. The prism mesh uses the local path.

### Memory cells (0.3.2)

`semimemory.py` drives the solver for the memory templates. Each column
of the gate stack (a node of the storage layer's footprint) gets its own
1-D tunnelling currents, Tsu-Esaki with WKB through its layers (direct
and Fowler-Nordheim, electrons and holes):

```math
J = \frac{q\,m_s\,kT}{2\pi^2\hbar^3}\int T(E)\,\ln\frac{1+e^{(E_{F1}-E)/kT}}{1+e^{(E_{F2}-E)/kT}}\,dE .
```

**Floating gate.** The floating gate is a `Metal (incl.)` region (an
equipotential); its charge $`Q`$ is a uniform charge density put on its
nodes. $`dQ/dt = -(I_\text{tun} - I_\text{blk})`$ is integrated with
steps of at most 5 mV of floating-gate potential; between full solves
(every 0.1 V) the column readings move with the linear response measured
at the last solve. The threshold voltage comes from transfer curves of
the charged cell (100 nA·W/L at V_D = 0.1 V) and, between them, from the
coupling relation $`V_{th} = V_{th0} - Q/C_{CG}`$ with $`C_{CG}`$ and
$`\alpha_G = C_{CG}/C_T`$ measured at the fresh threshold bias. Program
saturates where the blocking layer leaks what the tunnel oxide injects;
the ISPP slope $`dV_{th}/dV_\text{pgm}`$ is 1 while the tunnel current
alone sets the charge.

**Charge trap.** The Si3N4 layer holds electron traps (a Gaussian of
depths, $`E_t \pm \sigma_E`$ below its conduction band) and hole traps on
every node of every column. Carriers tunnel into its bands (from the
channel or the gate), cross it along the field and are captured on the
way (cross-sections $`\sigma_n, \sigma_p`$; an electron meeting a trapped
hole recombines, $`\sigma_r`$). Trapped carriers leave by Poole-Frenkel
emission, $`\nu_0 \exp(-(E_t - \beta\sqrt F)/kT)`$, and by trap-to-band
tunnelling through the nitride's gap and the outer oxide; the empty traps
capture emitted carriers again on their way, and the band offsets at the
layer's edges hold them unless they tunnel out. The occupations advance by
an exponential integrator with the rates held over a step. $`V_{th}`$ is
read from transfer curves at the ends of each pulse; between reads, from
the charge-centroid relation $`\Delta V_{th} = -\sum \sigma_j s_j`$
($`s_j`$ the elastance from the gate) over the columns above the channel,
scaled to the reads.

**SRAM.** The 6T half-cell holds the pass gate, the pull-down and the
pull-up with Q floating and QB driven: its transfer curves V_Q(V_QB) at
hold (WL = 0) and read (WL = BL = V_DD) are mirrored into butterflies; the
static noise margin is the side of the largest square in the smaller lobe
(Seevinck, List and Lohstroh 1987). The write margin: with Q = '1' and
QB = 0, the bit line is swept down until V_Q falls to the read curve's
trip point.

### CMOS accuracy, 3-D stress, ageing fit (0.3.3)

**Poly-silicon gate.** A face (Robin) gate of doped poly-Si carries its own
band bending $`\psi_p`$ in series with the oxide. From the poly's 1-D
Poisson equation with its majority carriers only (Boltzmann, no poly
inversion), the gate charge per area and $`\psi_p`$ are tied by

```math
Q = s\,Q_0\,g(u),\qquad \psi_p = s\,u\,\frac{kT}{q},\qquad g(u)=\operatorname{sign}(u)\sqrt{e^{-u}+u-1},\qquad Q_0=\sqrt{2q\varepsilon_\text{Si}N_\text{poly}kT}
```

($`s = +1`$ for n+ poly, $`-1`$ for p+), and the gate condition becomes
$`V_G' - \psi_s = Q/C_\text{ox} + \psi_p(Q)`$, solved for $`Q`$ at every node
of the gate (a safeguarded Newton in $`u`$); its derivative,
$`dQ/dV = (1/C_\text{ox} + (kT/q)/(Q_0 g'(u)))^{-1}`$, the oxide's
capacitance in series with the poly's depletion layer, goes into the
Jacobian, the AC matrix and the oxide field. At the same charge in the
silicon a poly gate needs exactly $`\psi_p(Q)`$ more than a metal of its
work function - section 48 checks that to 1e-4.

**Boron through the gate oxide.** The oxide is a slab of thickness $`l`$
with the gate's boron on its top side, $`C_0 = N_B/m`$ ($`m = 0.3`$, Grove
1964), and the silicon a sink: the dose through after $`t`$ is the time-lag
solution (Crank 1975), $`Q = 4C_0\sqrt{Dt}\sum_k \operatorname{ierfc}\frac{(2k+1)l}{2\sqrt{Dt}}`$
for $`\tau = Dt/l^2 < 1/2`$, else
$`Q = C_0 l\,[\tau - 1/6 - (2/\pi^2)\sum_n (-1)^n n^{-2} e^{-n^2\pi^2\tau}]`$,
$`D = 1.83\times10^{-2}\,\text{cm}^2/\text{min}\;e^{-3.82\,\text{eV}/kT}`$
(Aoyama 1993) times a fluorine factor (BF2 gates, assumed 10) and a
nitrogen factor (oxynitride, < 1). The dose enters the channel as an erfc
of the anneal's diffusion length.

**Non-local impact ionisation.** The ionisation coefficients take an
effective field that relaxes along the carrier's path,

```math
\lambda_c\,(\hat u_c\cdot\nabla)F_\text{eff} + F_\text{eff} = F_c ,
```

the energy balance along the path written as a field: $`\hat u_c`$ the
direction of the carrier's motion, $`F_c`$ the field along it (signed: a
carrier climbing a barrier cools), $`\lambda = v_\text{sat}\tau_w`$ the
energy-relaxation length, 32 nm for electrons and 21 nm for holes
($`\tau_w`$ 0.3 / 0.25 ps). Upwind differences along each axis, Gauss-Seidel
sweeps in the eight index orders; carriers entering from a surface, an
insulator or the domain's edge start cold. In a uniform field
$`F_\text{eff} = F`$ (the measured coefficients unchanged); over a thin
multiplication region the carriers need $`\sim\lambda`$ before they ionise
(the dead space) and breakdown moves up.

**SiGe relaxation.** Misfit dislocations at a SiGe layer's bottom take a
share $`R`$ of its misfit $`f`$ in the plane of the interface: the eigenstrain
is $`\operatorname{diag}(f(1-R),\,f,\,f(1-R))`$. Matthews and Blakeslee's
balance gives the strain a layer $`h`$ thick keeps,
$`\varepsilon(h) = b(1-\nu/4)(\ln(h/b)+1)/(4\pi(1+\nu)h)`$ ($`b = a/\sqrt2`$,
60° dislocations), so $`R = 1-\varepsilon(h)/f`$ beyond the critical
thickness $`h_c`$ where $`\varepsilon(h_c) = f`$ - an equilibrium, the
upper bound of a metastable layer.

**Stress at a finite width.** A device uniform along $`z`$ is otherwise
solved in plane strain. In 3-D the mechanical mesh runs from the middle of
the width ($`L_z/2`$, a mirror plane) to its edge and across half the
trench isolation (an oxide with its own intrinsic stress), graded towards
the edge; the layers that span the width run on over the isolation. The
electrical nodes take the width-averaged stress.

**Ageing fit.** For an exponent $`n`$ the damage's shape along the channel
is $`R(x)^n`$, $`R = (I_D/W)e^{-3.7\,\text{eV}/w}`$, and only its amount
$`A = Kt^n`$ grows; the simulated $`|\Delta V_{th}| = g_n(A)`$ is mapped on
a few amounts spanning the measured range. The measured log-log slope
$`m`$ gives $`n = m/(d\ln g/d\ln A)`$ (repeated until it settles), then
$`\ln K`$ is the least-squares fit of $`\ln|\Delta V_{th}| = \ln g_n(Kt^n)`$.

## 6. Numbers from a solution

| Number | How it is computed |
|---|---|
| Band diagram, fields, densities | directly from $`\psi`$, $`\varphi_n`$, $`\varphi_p`$ at the nodes |
| Terminal current | flux balance of the contact nodes (above), per simulated cell; × cells per die for power devices |
| Threshold voltage | maximum-$`g_m`$ linear extrapolation, constant current (100 nA·W/L), or $`\sqrt{I_D}`$ extrapolation in saturation |
| Subthreshold swing | the steepest decade of the transfer curve above the current floor |
| Capacitances | quasi-static: the electrode charges (Gauss's law) of two solves at $`V \pm \delta V`$, as a matrix; or at a frequency: $`\text{Im}\,Y/\omega`$ from small-signal AC |
| Transit frequency $`f_T`$ | AC tab: where $`|h_{21}| = 1`$; I-V tab (BJT sweeps): quasi-static, $`g_m / (2\pi\,C_\text{in})`$ with $`C_\text{in}`$ from the stored charge |
| Breakdown voltage | where the current runs away with impact ionisation on; without a current, where the avalanche gain reaches 1 (0.4, above); from one solution: the field-line estimate (above) |
| $`R_\text{DS(on)}`$, $`R_\text{on,sp}`$ | 1 / slope of the output curve near $`V_{DS} = 0`$; times the cell's area |
| $`t_\text{rr}`$, $`Q_\text{rr}`$, $`I_\text{RM}`$ | IEC 60747-2: from the zero crossing to where the line through 90 % and 25 % of $`I_\text{RM}`$ reaches zero |
| Rectification $`\eta`$, ripple, load voltage | over the last (stabilized) period |

Details and the exact rules: the manual's sections on the I-V tab, the
parameter table and the Transient tab.

## 7. How it is checked

`python3 validate.py` runs the core against closed-form theory and exact
solutions: 587 checks in 52 sections (about 25 minutes);
`--templates` adds section 9, every one of the 132 templates at its default
bias: 704 checks. Each check prints its value, the reference and the
tolerance. Some of them:

| Check | Agreement |
|---|---|
| Built-in potential of a p-n junction, $`np = n_i^2`$ in equilibrium | exact (1e-11 V, 1e-14) |
| Depletion width of an abrupt junction, 1-60 V, against the depletion approximation | within 0.05 % |
| Long-base diode current against Shockley's theory | within 0.5 % |
| Schottky diodes against Crowell-Sze thermionic emission | within 0.22 % |
| Prism mesh against the rectangular mesh (same device) | 1e-5 at every node |
| Avalanche breakdown against the ionisation integral | sweep within 0.2 %; avalanche gain (Si, 4H-SiC, GaN) within 0.06 % |
| Avalanche energy of an unclamped inductor against $`\tfrac12LI^2V_{AV}/(V_{AV}-V_{DD})`$; the junction's heating against a half-space | 0.07 %; 1.9 % |
| BDF1 / BDF2: observed order of accuracy | 0.99 / 2.01 |
| Diode storage time against Kingston's formula | within 3 % |
| Stabilized cycles of an RC load against the phasor solution | 2e-5 |
| Long-diode admittance $`G_0\sqrt{1+j\omega\tau}\coth(W/L^*)`$ (small-signal AC) | within 1 % |
| A deep level's conductance peak against $`\omega = 2e_n`$ (Losee) | 2.00 $`e_n`$ |
| Degenerate n++/n built-in potential (Fermi-Dirac) | exact (1e-4 V) |
| Uniform Joule heating of a bar against the parabola; $`\kappa(T)`$ by the Kirchhoff transform | 2e-11; 3e-6 |
| Tsu-Esaki/WKB tunnelling through 7 nm SiO2 against Fowler-Nordheim, 8-12 MV/cm | within 4.3 % |
| Floating-gate V_th from transfer curves against the coupling relation | within 12 mV |
| Ge Esaki diode: forward peak, peak voltage ≈ a third of the band overlap; Si TFET swing | 160 A/cm² at 0.08 V; 38 mV/dec |
| Grain-boundary barrier (p 1e18, $`N_t`$ 2e12 cm⁻²) against the sheet-charge solution | within 0.16 % |
| A grain's work-function shift against the same shift of the gate voltage | 6e-14 V |

The full table with every section and its result is in the manual
([Validation](MANUAL.md#validation)), the references in
[SOURCES](SOURCES.md#validation-references-validatepy). The checks compare
the program with theory, not with measurements of real devices: that is the
largest open point (see [Status](../README.md#status)).

## 8. Where it is in the code

| Part | Where |
|---|---|
| Rectangular graded mesh | `graded_grid` in `main.py` |
| Triangular-prism mesh (Delaunay, Voronoi boxes) | `semimesh.py` |
| Material data, models | `mat_init` and the model functions in `semiconductor_3d.c` |
| Box method, Scharfetter-Gummel flux | `face_flux`, `cont_assemble`, `poisson_eval` in `semiconductor_3d.c` |
| Newton for Poisson, CG, BiCGSTAB, multigrid | `poisson_newton`, `pcg`, `bicgstab_core` |
| Coupled Newton: Jacobian, damping, factor reuse | `nw_assemble`, `nw_solve`, `dc_step` in `semiconductor_3d.c` |
| Sparse direct solver: nested dissection, multifrontal LU, its dense kernels | `sp_analyse`, `sp_factor`, `sp_solve`, `dg_*`, `kern` |
| One z-layer for a device that is the same in all | `zlay_same`, `zlay_one`, `zlay_full` |
| Gummel map with Anderson acceleration | `gummel` |
| Continuation, terminal currents | `cont_path`, `report_currents` |
| Blocking devices: the direct continuity solves; the avalanche gain, the loop gain, the growth in time | `gum_direct`, `sp_factor_cons`; `av_gain`, `avk_loop`, `api3_tr_growth` in `semiconductor_3d.c` |
| Breakdown voltage from the gain; ruggedness tests | `gain_breakdown`; `rug_*` in `main.py` |
| Transient: storage terms, BDF, coupled Newton, circuit | `api3_tr_*`, `nw_solve` in `semiconductor_3d.c` |
| Transient driver: steps, error control, stabilized cycles | `run_transient` in `main.py` |
| Sweeps, adaptive refinement | `run_sweep`, `amr_run` in `main.py` |
| Numbers from solutions | `cmp_metrics`, `tr_metrics`, `cap_matrix` in `main.py` |
| Checks | `validate.py` |
| Command-line toolkit | `semiagent.py` ([AGENT](AGENT.md)) |

## 9. The animations on this page

All five are made for this page by the scripts in [`anim/`](anim/):

* `box_method.gif`, `sg_flux.gif`, `stabilized_cycles.gif` - schematics
  drawn with [Manim Community](https://www.manim.community/) (MIT licence)
  from `anim/scenes.py`; the stabilized-cycles numbers are illustrative
  (a ratio of 0.93), the formulas are the core's.
* `pn_bias.gif` (`anim/pn_bias.py`) and `reverse_recovery.gif`
  (`anim/reverse_recovery.py`) - computed by Simulatoriusz's core and drawn
  with Matplotlib; they need only the program itself.

```bash
python3 docs/anim/make_gifs.py --all          # all five (the Manim ones need manim, LaTeX and ffmpeg)
python3 docs/anim/make_gifs.py pn_bias reverse_recovery
```

Manim needs its own installation (`pip install manim`, with LaTeX for the
formulas; see its documentation); it is used only to make these pictures
and is not needed to run Simulatoriusz.
