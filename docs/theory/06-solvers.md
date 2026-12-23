# 6. Solving the equations

[Theory guide](README.md) · previous: [5. Discretisation](05-discretisation.md) · next: [7. Time, circuits and AC](07-time-circuits-ac.md)

Chapter 5 turned the device into a system of nonlinear algebraic
equations, three per node. This chapter is about solving it: Newton's
method and the direct linear solver behind it, the Gummel map for meshes
too large for a direct solver, continuation from one bias to the next, the
special case of the avalanche knee, and the other ways to drive a terminal
(current, load line, arc length, floating). The short version, with the
benchmark table, is in
[PHYSICS.md](../PHYSICS.md#4-solving-the-nonlinear-system).

## 6.1 The system

With $`N`$ nodes the unknowns are three per node, and the residual
$`\mathbf F(\mathbf x)`$ stacks the box-method balance of every node:

```math
\mathbf F(\mathbf x) = \begin{pmatrix} F_\psi \\ F_n \\ F_p \end{pmatrix} = \mathbf 0,
\qquad
F_{\psi,k} = \sum_b \frac{A_{kb}\bar\varepsilon_{kb}}{h_{kb}}(\psi_b - \psi_k) + q V_k\,\rho_k/q,
\quad
F_{n,k} = \sum_b A_{kb} J_{n,kb} - q V_k (R_k - G_k),\ \dots
```

A 2-D MOSFET of 10,000 nodes is 30,000 equations; a 3-D FinFET of 200,000
nodes is 600,000. Two things make the system hard:

* **It is strongly nonlinear.** The densities are exponential in the
  potentials: a 0.1 V error in $`\psi`$ is a factor 50 in $`n`$.
* **It is badly scaled.** Densities run from 10⁻²⁰ to 10²⁰ cm⁻³ in one
  device, potentials from millivolts to kilovolts.

Simulatoriusz has two solvers. The **coupled Newton method** solves all three
equations at once; it is the default (`auto`) wherever a direct linear
solver fits the mesh. The **Gummel map** solves one equation at a time; it
takes large 3-D meshes and prism meshes, and it finishes any step the
Newton method cannot (after two such steps in a row it keeps the next few
steps).

## 6.2 The coupled Newton method

**The iteration.** Linearise $`\mathbf F`$ at the current guess and solve
for the correction:

```math
\mathbf J(\mathbf x_k)\,\Delta\mathbf x = -\mathbf F(\mathbf x_k),
\qquad
\mathbf x_{k+1} = \mathbf x_k + \lambda_k\,\Delta\mathbf x,
\qquad
\mathbf J = \frac{\partial \mathbf F}{\partial \mathbf x}.
```

The unknowns are $`\psi`$, $`n`$ and $`p`$. $`\mathbf J`$ has a 3 × 3
block for every node and each neighbour: the derivatives of the
Scharfetter-Gummel fluxes (through $`B`$ and $`B'`$ of
[5.4](05-discretisation.md#54-the-current-along-an-edge-scharfetter-gummel)),
of recombination and of trapped and ionised charge. The mobility,
avalanche generation, tunnelling and contact exchange are evaluated from
the current state at every iteration; near the solution the derivatives of
the velocity-saturated mobility join $`\mathbf J`$ too (without them a
saturated channel converges only linearly).

**Scaling.** Each row is divided by its largest entry, the $`\psi`$
columns are multiplied by $`V_T`$ and the density columns by the node's
densities. In these units a relative change of 10⁻³ in a density of
10⁻¹⁰ cm⁻³ and in one of 10²⁰ cm⁻³ look the same to the linear solver.

**Damping.** Far from the solution a full Newton step can overshoot (a
density pushed through zero, a potential far outside the bias range). The
step length $`\lambda_k \le 1`$ comes from Deuflhard's natural
monotonicity test: after a step, compute the simplified Newton correction
$`\overline{\Delta\mathbf x} = -\mathbf J(\mathbf x_k)^{-1}\mathbf F(\mathbf x_{k+1})`$
(the same factors, a new right-hand side, so it is cheap) and accept the
step if $`\|\overline{\Delta\mathbf x}\| < \|\Delta\mathbf x\|`$; otherwise
cut $`\lambda`$ and try again. The test works in the space of corrections,
so it does not depend on how the equations happen to be scaled.

**Convergence.** Near the solution Newton's error squares at every step.
A worked example: the `PN Diode` template (48 × 20 × 6 nodes), stepped
from 0.85 V to 0.90 V, the largest density update (relative) per
iteration:

| iteration | fresh factors every step | factors reused while updates shrink | Gummel map |
|---|---|---|---|
| 1 | 4.3e-1 | 4.3e-1 | 1.9e-2 |
| 2 | 1.1e-1 | 6.1e-2 (reused) | 1.9e-3 |
| 3 | 4.2e-3 | 4.6e-2 | 1.8e-4 |
| 4 | 3.2e-5 | 1.2e-3 (reused) | 1.3e-5 |
| 5 | 2.7e-9 | 1.5e-4 (reused) | 6.2e-7 |
| 6 | round-off (residual 4e-15) | 1.7e-5 (reused) | 8.6e-8 |
| 7 | | ... 9 more | 6.5e-9 |

All three give the same current, 5.7343e-6 A. The first column shows the
quadratic convergence: 4.2e-3 → 3.2e-5 → 2.7e-9, the number of correct
digits doubling. The second column reuses the last factorisation while
each update shrinks at least threefold: each iteration costs a
back-substitution (about a tenth of a factorisation), and the convergence
is linear (a factor of about 8 per step); the last step always uses fresh
factors, which takes the residual to round-off. On a quasi-1-D diode like
this the Gummel map is quick too. On a power device it is not: see 6.4.

A step is converged when the update falls below the tolerance (10⁻⁸ V by
default) and the terminal currents have settled within their resolution
floors. A state whose scaled residual is already at round-off is accepted
whatever the update says: in a floating region (no contact to its majority
carriers) the Jacobian is nearly singular and round-off alone makes updates
of 10⁻⁴ V. Newton's last update bounds its error; that is why on the IGBT
template at 4.4 V the Newton current is within 4·10⁻¹⁰ of a solution 1000×
tighter, the Gummel loop's within 3·10⁻⁶ (both at default tolerances).

## 6.3 The direct linear solver

Every Newton iteration solves $`\mathbf J\,\Delta\mathbf x = -\mathbf F`$
exactly, by LU factorisation. The program has its own solver (no external
library), with three paths:

* **Banded** (a device one cell across in two directions, quasi-1-D):
  LAPACK-style banded LU with partial pivoting.
* **Nested dissection + multifrontal** (George 1973; Duff and Reid 1983).
  The grid is cut in two by a plane of nodes across its longest side, each
  half again, down to boxes of 16 nodes; the planes are numbered last. The
  factorisation works on small dense matrices (fronts), one per box and per
  cutting plane, which receive the updates of their children, are factorised
  with partial pivoting among their own rows, and pass their Schur
  complement to their parent.
* **One z-layer.** A 2-D cross-section extruded along $`z`$ has the same
  equations in every layer once its state is the same in every layer. The
  core checks this on the assembled system, solves the middle layer's 2-D
  system and gives every layer its update: about 50× cheaper than the 3-D
  factorisation.

**Why big 3-D meshes go to the Gummel map.** For a 2-D grid of $`N`$
nodes, nested dissection needs about $`N^{3/2}`$ operations and
$`N\log N`$ storage; in 3-D the cutting planes are large and the cost grows
as $`N^2`$ operations and $`N^{4/3}`$ storage. A 2-D layer of 4,000 nodes
factorises in ~2·10⁸ operations, 14 MB and 30 ms. In a 3-D mesh of
46 × 46 × 46 nodes (97,000) the first cutting plane alone has 2,116 nodes,
6,348 unknowns, and its dense front costs $`\tfrac23\,6348^3 \approx 1.7\cdot10^{11}`$
operations. The core accepts a factorisation up to 2·10¹⁰
operations and 1.5 GB (`SIMULATORIUSZ_NW_FLOPS`, `SIMULATORIUSZ_NW_MEM`); beyond that
the Gummel map takes the mesh.

## 6.4 The Gummel map

The Gummel map (Gummel 1964) solves the three equations one at a time with
the other two held, repeats until nothing changes, and is accelerated.
The unknowns are now $`\psi`$, $`\varphi_n`$, $`\varphi_p`$.

**Poisson's equation at fixed quasi-Fermi potentials** is nonlinear,
because $`n`$ and $`p`$ depend exponentially on $`\psi`$:

```math
\nabla\cdot(\varepsilon\nabla\psi) = -q\left(p(\psi, \varphi_p) - n(\psi, \varphi_n) + N\right),
\qquad
\frac{\partial\rho}{\partial\psi} = -\frac{q\,(n + p)}{V_T}.
```

It is solved by Newton's method with a backtracking line search. Each step
is a symmetric positive definite system ($`-\partial\rho/\partial\psi`$
only adds to the diagonal), solved by conjugate gradients with an
aggregation multigrid preconditioner. The $`n + p`$ term is what makes
the decoupled iteration work at all: it is the screening of a potential
change by the carriers, so the Poisson step already "knows" how the
densities will respond at fixed quasi-Fermi levels.

**The continuity equations at fixed $`\psi`$** are linear in $`n`$ (and
in $`p`$): the Scharfetter-Gummel weights depend only on $`\psi`$. One
sparse linear system per carrier, which is solved for $`u_k = n_k/s_k`$
with a per-node scale $`s_k`$ (the present density) and each row scaled
too, so the solver's tolerance means the same relative accuracy at
10¹⁹ cm⁻³ and at 10⁻¹⁰ cm⁻³. The solver is BiCGSTAB (van der Vorst
1992), preconditioned by an algebraic multigrid built by aggregation whose
prolongation is weighted by the Slotboom factors $`e^{\psi/V_T}`$ (Slotboom
1973), so the coarse levels see the exponential densities.

**Anderson acceleration.** One sweep through the three equations is a map
$`\mathbf x \mapsto g(\mathbf x)`$ of the whole state; the solution is its
fixed point. A plain Gummel loop iterates $`\mathbf x_{k+1} = g(\mathbf x_k)`$
and converges linearly, at a rate set by how strongly the equations are
coupled. Anderson acceleration (Anderson 1965; Walker and Ni 2011) keeps the
last $`m \le 12`$ residuals $`\mathbf f_i = g(\mathbf x_i) - \mathbf x_i`$
and takes the combination that would have cancelled them best:

```math
\boldsymbol\gamma = \arg\min_{\boldsymbol\gamma}\Big\|\mathbf f_k - \sum_{i} \gamma_i\,\Delta\mathbf f_i\Big\|,
\qquad
\mathbf x_{k+1} = g(\mathbf x_k) - \sum_i \gamma_i\,\Delta g_i ,
```

with $`\Delta`$ the differences between successive iterates. It is a
multi-secant method: on a linear map it is equivalent to GMRES. The
history depth drops when RAM is short (each level stores the whole state).

**When it is fast and when it is slow.** At low injection the three
equations barely talk to each other and the map contracts by 10× or more
per iteration (the table in 6.2: seven iterations). Under strong injection
(a forward-biased PiN, an IGBT on-state, a saturated channel) the carriers
set the potential and the potential sets the carriers; the plain map then
contracts by 0.9-0.99 per iteration, and even with Anderson mixing it
needs many iterations. The benchmarks in PHYSICS.md show the price: an
IGBT on-state sweep of 26 points, 167 s against 10 s with Newton.

**The maximum principle.** In a steady state without external generation
no quasi-Fermi potential can lie outside the range of the terminal
voltages (a classical result for the drift-diffusion equations). The Gummel loop clamps its iterates to that
range, which keeps the densities from overflowing in early iterations. A
continuation step's start is clamped to the range of its own voltages and
the target's together.

**Lagged generation.** Impact ionisation and band-to-band tunnelling enter
the Gummel loop as a source computed from the previous iterate. The
multiplication then builds up as a geometric series whose ratio is the
ionisation integral (0.8-0.95 near breakdown), so the core tracks the total
generation, extrapolates the rest of the series, and accepts only when
both the change and the remainder are below the tolerance.

## 6.5 Sweeps and the avalanche knee

**Continuation.** A bias far from the present one is reached in steps.
Each step starts from a prediction: the first from a region shift (the
quasi-neutral region attached to each ohmic contact moves rigidly with its
contact's voltage), later ones from the linear extrapolation of the last
two solutions. Gates are ramped before drains. A step that converges in
few iterations makes the next one longer (by the square root of the target
over the first Newton update, the predictor's error); a failed step is
retried shorter. Steps on the way are solved to a looser tolerance, since
they only have to lead to the target. A sweep's next point starts from the
secant through the last two points (section 16: the same currents with
671 instead of 829 iterations on an NMOS output sweep).

**Why breakdown is hard.** Near avalanche breakdown the multiplication is

```math
M = \frac{1}{1 - I_\text{ion}}, \qquad I_\text{ion} = \int_0^W \alpha\,e^{-\int_0^x(\alpha_n - \alpha_p)dx'}\,dx
```

([3.5](03-generation-and-recombination.md#35-impact-ionisation-avalanche)).
At $`I_\text{ion} = 0.99`$, $`M = 100`$; at 0.999, $`M = 1000`$. A change
of a tenth of a percent in the integral, a few tens of millivolts, changes
the current tenfold. The 1N4148 template's current rises from 5·10⁻¹⁴ to
7·10⁻⁷ A between 115.5 and 116.5 V. At a fixed voltage inside this knee
the Jacobian is nearly singular along one direction (the multiplication
mode): a tiny update no longer means a small residual, and a solver that
lags the generation stalls. Worse, below the knee the leakage sits at the
current's resolution floor (5.7), so a lagged multiplication can be
accepted before it has settled, and from such a false state no step into
the knee converges.

**What the sweep does** (`run_sweep(trace=True)`, the GUI and agent turn it
on when impact ionisation or band-to-band tunnelling is on):

1. Steps towards breakdown are solved with the generation's exact
   derivatives in the Newton Jacobian, and each is solved fully (no loose
   intermediate steps). A point whose current falls is solved again with
   the generation lagged.
2. A failed point is retried in smaller steps from the last good one (a
   quarter of the way first, halved after a failure down to 1/256), then by
   jumping 1, 2 or 4 steps past it and coming back, then from an earlier
   state.
3. Once a point lands past the knee (over 100× the last good current), the
   knee is traced back down from there with a current drive. A current
   source is well posed where a voltage source is not: $`dV/dI`$ is small
   where $`dI/dV`$ is huge. The traced points go in before the high
   point, and points just before the knee that the trace reaches at a lower
   voltage are dropped as false, unsettled states.
4. A failed point followed by a converged one is solved again from that
   one, downwards.

The breakdown voltage is then read where the current is 100× its value
before the knee (or, for a knee with snapback, at the trigger point). The
1N4148 sweep from +1 to −121 V converges at every point (81-82 points
with the traced knee) and gives BV = 115.9 V; the p⁺n avalanche template
gives 84 of 84 points and 51.84 V. Section 41 runs the
1N4148 sweep and section 17 compares breakdown voltages with the
ionisation integral (within 0.2 %).

**A budget for the knee (0.3.3).** Every failed solve costs the solver its
whole search of shorter steps, 10 to 60 s on a 2-D device, and a knee that
will not converge by voltage can eat many of them. Since 0.3.3 the retries
of steps 1 and 2 share a budget: twelve failed solves above 3 V
(`KNEE_FAILS`). Past it there are no more retries, and the sweep ends at
its usual limit of failed points as an untraced sweep would. And once two
of the shorter steps have failed before any knee is traced, the sweep
climbs the knee by a current drive from the last good point at once
(where that point's current is 30 floors above round-off, so a current
source can move it) instead of halving the step further. The NPN's
avalanche $`BV_\text{CES}`$ sweep, which climbs into snapback, went from 690
to 261 s with the same BV.

**The knee from below (0.4).** The steps above find the knee by running into
it. Since 0.4 a voltage sweep knows where it lies before it gets there. The
largest eigenvalue of the avalanche's response, the *gain*, is 1 at the
breakdown voltage and can be computed for any state below it
([11.4](11-extracting-numbers.md#114-breakdown)); the gains of a few states on
the way out are extrapolated to 1. The sweep steps up to that voltage, 4/5 of
what is left each time, and from there a current drive takes it through the
knee to its next voltage. The search of steps 1 to 4 and its budget remain for
what this path cannot take. The 1N4148's sweep went from 178 to about 10 s
and the NPN's $`BV_\text{CES}`$ from about 7½ to 2 minutes, with breakdown
voltages within 0.1 % where the knee had been traced before.

Two more uses of the same number:

* A state *past* the breakdown that carries the leakage only does not exist.
  The gain, above 1, tells, and the point counts as failed.
* Where the carriers' own charge or a parasitic transistor bends the I-V
  back, no higher voltage has a state on that branch. The sweep follows the
  curve until the voltage has come back by 2 %, ends there and reports the
  fold. The NPN shorted from base to emitter breaks down at 34.3 V and folds
  back at 54.7 V.

**Newton's update next to a breakdown (0.4).** An avalanche multiplies the
errors of a step as faithfully as the carriers. Two shortcuts showed there.
In the tail of a junction, drift and diffusion balance and the density
follows the potential exponentially, $`n \propto e^{\psi/V_T}`$. A linear
update changes it by $`n\,\delta\psi/V_T`$ instead of
$`n\,(e^{\delta\psi/V_T} - 1)`$, and what is missing, of second order in
$`\delta\psi`$, is a flux that the avalanche takes for a current. The update
of such carriers is now the exponential one. And the avalanche's part of the
Jacobian now has the derivatives of the velocity saturation. The knee of a 60 V
power MOSFET, which did not converge at 1 µA, takes 4 iterations per point.

## 6.6 Other ways to drive a terminal

**Floating terminals.** A terminal with no source (an inverter output, an
open base) must carry zero current. Its voltage is found by a safeguarded
secant search, the Illinois variant of regula falsi (Dowell and Jarratt
1971), with every evaluation continuing from the previous solution. By the
maximum principle the root lies between the lowest and highest applied
voltages, so the bracket is known before any evaluation.

How well the current must be zero depends on what flows inside. An open base
in a blocking transistor is held by leakages of $`10^{-15}`$ A or less, which
is as small as the resolution of a contact's flux ([5.7](05-discretisation.md#57-terminal-currents)).
From 0.2.9 to 0.3.4 the balance was accepted at that resolution, so an open
base that had already run away passed as balanced at 0 V, and the sweep went on
to 21 V in the NPN template. Since 0.4 the balance uses the currents of the
weight functions and is closed to a ten-thousandth of the largest one:
$`BV_\text{CEO}`$ = 12.2 V, next to the one-dimensional estimate of 11.8 V.
Section 52 checks it against $`(M_n - 1)\,\beta = 1`$.

**Current source.** In the coupled Newton method the terminal's voltage
becomes one more unknown, with the equation $`I(V) = I_\text{set}`$.
The terminal first follows its voltage until its current reaches the
starting value, then the current is stepped (log steps across decades).

**Load line.** A source behind a resistor: $`V + R\,I = V_s`$. The
operating point slides along the line as on a curve tracer.

**Arc length** (Keller 1977). The curve is followed by its own length,
through folds in voltage and in current. Each point is predicted along the
tangent and corrected on the line through the prediction perpendicular to
it, in the plane of $`V`$ (over a tenth of the window) and
$`\operatorname{asinh}(I/I_0)`$ ($`I_0`$ a thousand current floors, so a
step changes a resolved current by a share of itself).

These drives are how a snapback is traced. The template `Snapback: NPN,
base shorted to emitter (current drive)` triggers at 34.3 V and 0.23 µA
per cell and falls back to a holding point of 31.9 V at 5.9 µA; a voltage
sweep jumps across that fold. Section 37 checks a current source and a load
line against a voltage-driven point (1e-8 V) and the trigger against the
voltage sweep's breakdown (within 1 %).

**A thyristor's gate (0.3.3).** A fold can be in the control terminal's own
voltage. In a thyristor held in forward blocking (anode at 2 V), raising
the gate voltage makes the cathode junction inject, and the anode current
rises exponentially with $`V_G`$ until the gains of the npn and pnp halves
add up to one: the trigger. Past it the pair holds itself on, and the
gate voltage that goes with the rising anode current *falls*: the curve
turns back in $`V_G`$. A voltage sweep of the gate has no solution near
the top of that fold and jumps to the latched branch, with failed points
on the way (the BT151 template lost 2-3 points there and took 10 to 20
minutes). The arc-length drive follows the fold: the template `RW: Si
thyristor 800V (BT151)` (Drive = arc length) goes up to $`V_{GT}`$ = 0.62 V at 3 µA per cell
and back to $`V_G = 0`$ latched, about 1700 A/cm² at the gate voltage that
blocked 3e-11 A/cm² at the start: 74 points, all converged, in about 40 s.
Section 49 runs it from the template's blocking state: $`V_{GT}`$ 0.623 V,
69 points, every one converged, and an anode current 5.6e10 times its
blocking value at the end ($`V_G`$ = −0.06 V).

## 6.7 Blocking devices: a direct solve without a subtraction (0.4)

A SiC or GaN device that blocks holds $`10^{-36}`$ to $`10^{-96}`$ carriers per
cm³ in its depletion layer. The coupled Newton method works with quasi-Fermi
levels, and those of carriers that are not there mean nothing: where the
potential moves next, they come back as a charge that pins it, and the
depletion edge creeps by about a volt per iteration.

Such a device takes a loop of Poisson's equation, with every carrier too thin to
matter taken out of it, and one *direct* solve per continuity equation. What
makes the direct solve possible is its form. Take as unknowns
$`y_i = d_i n_i`$, the density times the sum $`d_i`$ of node $`i`$'s outflow
coefficients. The equation of one carrier is then a conservation law,

```math
y_i - \sum_{j \ne i} p_{ij}\,y_j = g_i, \qquad p_{ij} \ge 0, \qquad \sum_i p_{ij} \le 1,
```

where $`p_{ij}`$ is the share of what leaves node $`j`$ that arrives in node
$`i`$, and the rest of each column goes to a contact or recombines. Gaussian
elimination would compute each pivot as $`1 -`$ (something close to 1) and lose
every digit there. But the pivot is also what the column has left: the sum of
the shares to the nodes not yet eliminated plus the share lost. Computed that way
(Grassmann, Taksar and Heyman 1985), the elimination has no subtraction at
all. Every number is a sum of terms of one sign, and each density comes out
right to its last digits, be it $`10^{20}`$ or $`10^{-90}`$.

*By hand.* Two nodes in a row, each sending half to the other and half to a
contact, with one pair generated per second in the first. Node 1's column:
$`\tfrac12`$ to node 2 and $`\tfrac12`$ lost. Eliminating node 1 passes
$`\tfrac12\cdot\tfrac12 = \tfrac14`$ of what node 2 sends back to node 2. The
usual pivot is $`1 - \tfrac14 = \tfrac34`$. Without a subtraction: node 2 loses
$`\tfrac12`$ itself, and $`\tfrac12\cdot\tfrac12 = \tfrac14`$ through node 1,
$`\tfrac34`$ in all. Then $`y_2 = \tfrac12 / \tfrac34 = \tfrac23`$ and
$`y_1 = 1 + \tfrac12 y_2 = \tfrac43`$; the contacts take
$`\tfrac12(\tfrac43 + \tfrac23) = 1`$, all of it. Here both ways are exact. When
the loss is $`10^{-30}`$ instead of $`\tfrac12`$, $`1 -`$ (something) is 0 in
double precision and the sum is still $`10^{-30}`$.

A step of 50 V takes 2 to 5 rounds. The loop goes first in a wide-gap device
whose terminal currents lie below their resolution, and gets its turn in any
blocking device where Newton's method fails (an IGBT or a thyristor in forward
blocking, whose base floats between two junctions).
`SIMULATORIUSZ_DIRECT=0` in the environment switches it off. The SiC JBS diode's
blocking sweep takes half a minute instead of more than six.

## 6.8 What "converged" means

| quantity | default | meaning |
|---|---|---|
| potential tolerance | 10⁻⁸ V | the largest $`\psi`$ update of the last iteration |
| continuity tolerance | 10⁻⁶ | relative density change (Gummel loop) |
| terminal currents | settled within their floors | no current moves by more than its resolution floor between iterations |
| Newton residual at round-off | 10⁻¹² (scaled) | accepted whatever the update says |
| impact ionisation (Gummel) | 10⁻⁴ of the total generation | change and extrapolated remainder |

When a bias cannot be reached, the solve keeps the last state solved to
the full tolerance and reports the voltage it reached
(`api3_get_contact_Vsolved`); the GUI shows such a point as failed rather
than plotting a half-converged one.

## Where it is

| | |
|---|---|
| coupled Newton, damping, factor reuse | `nw_*` functions, `NW_CHORD`, `NW_DMU` (`semiconductor_3d.c`) |
| banded and sparse direct solvers | `band_lu`, `sp_analyse` and the multifrontal code |
| Gummel loop, Anderson | `gummel`, `aa_step`, `poisson_newton`, `solve_cont`, `bicgstab`, `pcg` |
| multigrid | `mg_setup`, `vcycle`, `gmg_setup`, `gvcycle` |
| continuation | `cont_path`, `dc_step`, `region_shift` |
| blocking devices, direct continuity solves | `dg_*` functions, `DG_MODE` (`semiconductor_3d.c`) |
| avalanche gain | `api3_calc_ii_gain`, `api3_calc_ii_loop` |
| sweeps, knee, drives | `run_sweep`, `run_sweep_circuit`, `run_sweep_arclength`, `solve_floating`, `KNEE_FAILS` (`main.py`) |
| method switch | `api3_set_method` (0 auto, 1 Newton, 2 Gummel); GUI Solver page |

## Checked by

Sections 16 (sweep predictor), 17 and 41 (breakdown and the knee), 27
(the Newton paths against each other and against the Gummel loop, the
Jacobian against finite differences), 37 (current drive, load line,
snapback, arc length), 44 (Fermi-Dirac on the Gummel loop, contacts that
share a net), 49 (the thyristor's gate sweep by arc length) and 52 (sweeps through a
breakdown and to a fold, the open base).
