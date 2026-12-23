# 5. Discretisation: from equations to numbers

[Theory guide](README.md) · previous: [4. Contacts, gates and interfaces](04-contacts-and-interfaces.md) · next: [6. Solvers](06-solvers.md)

Chapters 1-4 give partial differential equations. A computer needs a finite
set of algebraic equations instead. This chapter shows how Simulatoriusz turns one
into the other: the mesh, the box method (a finite-volume method), the
Scharfetter-Gummel current along an edge, the boundary conditions, and the
way a terminal current is read off a solution. It also says how fine a
mesh must be, and why.

[PHYSICS.md](../PHYSICS.md#2-from-equations-to-numbers-the-box-method) has
the short tour with animations. This chapter adds the derivations, the
numbers and the code.

## 5.1 Why semiconductors need a special scheme

Three properties of the equations decide the method.

* **The densities span 40 decades and more.** A contact region holds
  10¹⁹-10²⁰ cm⁻³ carriers; a depleted region next to it can hold fewer
  than 1 cm⁻³. A scheme that loses a relative accuracy of 10⁻¹⁶ in the big
  numbers loses all of the small ones.
* **The densities are exponential in the potential.** Across a junction
  $`n`$ changes by $`e`$ for every 26 mV. Over one mesh cell of a typical
  junction mesh the potential drops by several $`V_T`$, so the density
  changes by orders of magnitude between two neighbouring nodes. Any scheme
  that interpolates the density linearly between nodes is wrong there
  (5.4 shows by how much).
* **The current is a small difference of two large terms.** In equilibrium
  drift and diffusion cancel exactly; in a forward-biased junction they
  cancel to a part in 10⁶. A scheme must give exactly zero current in
  equilibrium on any mesh, or the cancellation error swamps the real
  current.

The box method answers the first property (it conserves charge exactly, so
nothing leaks between regions of very different density), and the
Scharfetter-Gummel flux answers the other two.

## 5.2 The meshes

Simulatoriusz has two kinds of mesh. The core runs the same equations on both.

**The rectangular (tensor) mesh.** Three sorted lists of coordinates,
$`x_i`$, $`y_j`$, $`z_l`$; the nodes are all their combinations. Each node
has up to six neighbours. The lists are graded (`make_grid` in `main.py`):

* **Grading by a density function.** Along each axis the program places
  $`N`$ nodes so that their density follows
  ```math
  \rho(x) = 1 + (r - 1)\sum_m \exp\!\left(-\frac{(x - x_m)^2}{2\sigma_m^2}\right),
  ```
  with $`r = 8`$ (eight times denser at a refinement plane than far from
  it), the $`x_m`$ at every junction, material interface, implant junction
  and defect plane, and $`\sigma_m`$ half the distance to the next plane
  (capped at 5 % of the length). The nodes are the inverse of the
  cumulative density at equal steps (`graded_grid`): a smooth grading with
  no sudden jumps in spacing.
* **Boundary layers.** At an oxide-covered face (an inversion or
  accumulation layer) and at every insulator face inside the device, a
  geometric layer of lines starts 0.5 nm from the surface and grows by 1.3
  per step; at a metal-semiconductor face the first step is 0.25 nm (the
  barrier of a contact on 10¹⁹ cm⁻³ is only a few nanometres thick).
* **Pinned interfaces.** Every insulator face and every buried electrode
  face gets a pair of nodes 0.5 nm apart, one on each side. The box-method
  face between them, halfway, is the interface, so a 100 nm oxide is 100 nm
  thick on any mesh. (Without the pair, a coarse mesh snapped one side of a
  trench oxide to the previous grid line: a symmetric IGBT cell conducted
  70 % more on one side.)
* **Explicit nodes.** A template can name exact node positions, for
  example both faces of a 1 nm gate oxide, and clear every other node from
  a range so a thin stack contains exactly the template's layers.

**The triangular-prism mesh.** For round and sloped shapes (nanowires,
fins with rounded corners, trench bottoms) a 2-D Delaunay triangulation of
the cross-section is extruded along one axis (`semimesh.py`). Points are
the tensor mesh's points near features, thinned away from them, plus rows
of points along every curved outline (a node pair straddling each
interface, a geometric boundary layer on the semiconductor side, the metal
row on a gate). 5.6 gives the geometry of its control volumes.

On both meshes every node belongs to exactly one region. A node on a plane
shared by two regions belongs to the region above it (half-open boxes,
`span_idx`), the same rule for regions and contacts, so two regions never
share a node and a contact touches only its own region's nodes.

## 5.3 The box method

Each node $`k`$ owns a control volume $`\Omega_k`$ (its "box"). On the
tensor mesh it is the cell between the mid-planes to its neighbours, with
side lengths

```math
L_{x,i} = \tfrac12\,(x_{i+1} - x_{i-1}), \qquad
L_{x,0} = \tfrac12\,(x_1 - x_0), \qquad
L_{x,N-1} = \tfrac12\,(x_{N-1} - x_{N-2}),
```

and the same along $`y`$ and $`z`$. A node on the domain boundary owns a
half cell (a quarter at an edge, an eighth at a corner). The volume is
$`V_k = L_x L_y L_z`$, and the face towards the $`x`$ neighbour has the
area $`A = L_y L_z`$.

Every equation of chapter 2 has the form "divergence of a flux = source".
Integrate it over $`\Omega_k`$ and apply Gauss's theorem:

```math
\int_{\Omega_k} \nabla\cdot\mathbf F\,dV = \oint_{\partial\Omega_k} \mathbf F\cdot d\mathbf A
\;\approx\; \sum_{b\,\in\,\text{nbrs}(k)} A_{kb}\,F_{kb} = \int_{\Omega_k} S\,dV \approx V_k\,S_k .
```

$`F_{kb}`$ is the flux density along the edge from $`k`$ to $`b`$ through
the face they share. Two approximations are made: the flux is constant over
each face, and the source is constant over the box. Everything else is
exact.

**Poisson's equation.** The flux is the displacement $`\mathbf D = -\varepsilon\nabla\psi`$,
approximated along the edge of length $`h_{kb}`$:

```math
\sum_b \frac{A_{kb}}{h_{kb}}\,\bar\varepsilon_{kb}\,(\psi_b - \psi_k) + q\,V_k\,(p_k - n_k + N_{D,k}^+ - N_{A,k}^- + N_{f,k} + \rho_{t,k}/q) = 0,
\qquad
\bar\varepsilon_{kb} = \frac{2\,\varepsilon_k\,\varepsilon_b}{\varepsilon_k + \varepsilon_b}.
```

The harmonic mean is not a choice of taste. When the two nodes are in
different materials, the interface is the face halfway between them, and
the edge is two capacitors in series, each of length $`h/2`$:

```math
\frac{h}{\bar\varepsilon} = \frac{h/2}{\varepsilon_k} + \frac{h/2}{\varepsilon_b}.
```

Example: a Si node ($`\varepsilon_r = 11.7`$) and an SiO₂ node (3.9) give
$`\bar\varepsilon_r = 5.85`$, half way between neither. The normal
component of $`\mathbf D`$ is then continuous across the interface, as it
must be.

**The continuity equations.** The flux is the current density along the
edge (5.4), the source is recombination, generation and storage:

```math
\sum_b A_{kb}\,J_{n,kb} = q\,V_k\left(R_k - G_k + \frac{\partial n_k}{\partial t}\right),
\qquad
\sum_b A_{kb}\,J_{p,kb} = -q\,V_k\left(R_k - G_k + \frac{\partial p_k}{\partial t}\right),
```

with $`J_{kb}`$ counted positive out of box $`k`$. Insulator and metal nodes
have no continuity equation (their rows are the identity), and a
semiconductor node couples only to semiconductor neighbours. So no carrier
crosses into an oxide except through the tunnelling terms of
[chapter 4](04-contacts-and-interfaces.md#46-tunnelling-through-gate-stacks),
which enter as sources at the interface nodes.

**Conservation.** The flux that leaves box $`k`$ through a face is exactly
the flux that enters box $`b`$ through the same face, because both use the
same $`A_{kb}\,F_{kb}`$. Summed over all boxes, the interior fluxes cancel
pairwise. So the discrete equations conserve charge and carriers exactly,
on any mesh, however coarse. Two consequences are used all the time: the
terminal currents add up to zero (Kirchhoff) to round-off, and a terminal's
current can be read as the flux out of its contact nodes (5.7).

**Free surfaces** need no code. A face with nothing beyond it carries no
flux, so the boundary node's half box simply has one face less: zero
normal flux of $`\mathbf D`$, $`\mathbf J_n`$ and $`\mathbf J_p`$. A
symmetry plane of the device is therefore a free surface, and half a
symmetric device can be simulated.

## 5.4 The current along an edge: Scharfetter-Gummel

The continuity equations need $`J_{n,kb}`$ from the nodal values. The
derivation is short and worth doing once.

**Derivation.** Write the electron current with the quasi-Fermi potential
([chapter 2](02-transport-and-mobility.md)) and the densities of
[chapter 1](01-bands-and-statistics.md), $`n = \exp(\ell_c + (\psi - \varphi_n)/V_T)`$:

```math
J_n = -q\,\mu_n\,n\,\frac{d\varphi_n}{dx}
    = q\,\mu_n V_T\left(\frac{dn}{dx} - n\,\frac{du}{dx}\right),
\qquad u = \frac{\psi}{V_T} + \ell_c .
```

$`u`$ is the electron's band potential in units of $`V_T`$: the
electrostatic potential plus every band parameter that changes along the
edge (the material's $`\chi`$ and $`N_c`$, band-gap narrowing, the quantum
correction and the Fermi-Dirac factor, all folded into $`\ell_c`$ by
[chapter 1](01-bands-and-statistics.md#18-what-the-solver-sees)).

Now assume, along the edge from node $`a`$ ($`x = 0`$) to node $`b`$
($`x = h`$) only, that $`J_n`$, $`\mu_n`$ and the slope $`du/dx = \Delta/h`$
are constant, with $`\Delta = u_b - u_a`$. The equation is then a linear
first-order ODE for $`n(x)`$,

```math
\frac{dn}{dx} - \frac{\Delta}{h}\,n = \frac{J_n}{q\,\mu_n V_T},
```

whose solution with $`n(0) = n_a`$ is
$`n(x) = -c\,h/\Delta + (n_a + c\,h/\Delta)\,e^{\Delta x/h}`$, $`c = J_n/(q\mu_n V_T)`$.
Setting $`n(h) = n_b`$ and solving for $`J_n`$:

```math
\boxed{\;J_{n,ab} = \frac{q\,\mu_n V_T}{h}\Big[\,n_b\,B(\Delta) - n_a\,B(-\Delta)\,\Big],
\qquad
\Delta = \frac{\psi_b - \psi_a}{V_T} + \ell_{c,b} - \ell_{c,a},
\qquad
B(x) = \frac{x}{e^{x} - 1}\;}
```

For holes, $`p = \exp(\ell_v + (\varphi_p - \psi)/V_T)`$ gives the same
with the roles of the nodes swapped and the band term of the valence band:

```math
J_{p,ab} = \frac{q\,\mu_p V_T}{h}\Big[\,p_a\,B(\Delta_p) - p_b\,B(-\Delta_p)\,\Big],
\qquad
\Delta_p = \frac{\psi_b - \psi_a}{V_T} - (\ell_{v,b} - \ell_{v,a}).
```

$`J_{ab}`$ is the conventional current density in the direction from
$`a`$ to $`b`$. This is the flux of Scharfetter and Gummel (1969).

**What the formula does.**

* **No field** ($`\Delta = 0`$, $`B = 1`$): $`J = q\mu V_T (n_b - n_a)/h`$,
  plain diffusion.
* **Equilibrium** ($`\varphi_n`$ constant, so $`n_b = n_a e^{\Delta}`$): since
  $`e^{\Delta} B(\Delta) = B(-\Delta)`$, the bracket is exactly zero, for any
  $`\Delta`$ and any $`h`$. Drift and diffusion cancel exactly on every mesh.
* **Strong field**: for $`\Delta \gg 1`$, $`B(\Delta) \to 0`$ and
  $`B(-\Delta) \to \Delta`$, so $`J \to -q\mu n_a\,\Delta V_T/h`$: pure drift,
  carried by the upstream node only (upwinding).
* **Positivity**: both weights are positive, so the matrix of the
  continuity equation (fixed $`\psi`$) is an M-matrix. Positive generation
  gives positive densities, whatever the mesh.

**Worked example: the same edge with a linear interpolation.** Take
$`n`$ linear between the nodes instead (central differences). That is the
first-order expansion of the Scharfetter-Gummel formula,
$`J \propto (n_b - n_a) - \tfrac{\Delta}{2}(n_a + n_b)`$. In equilibrium,
$`n_b = n_a e^\Delta`$, it gives a false current. As a fraction of the
diffusion term $`q\mu V_T (n_b - n_a)/h`$, which drift should cancel:

| $`\Delta`$ (drop over the edge) | $`B(\Delta)`$ | $`B(-\Delta)`$ | Scharfetter-Gummel | central differences |
|---|---|---|---|---|
| 0.5 (13 mV) | 0.771 | 1.271 | 0 | −2.1 % |
| 1 (26 mV) | 0.582 | 1.582 | 0 | −8.2 % |
| 2 (52 mV) | 0.313 | 2.313 | 0 | −31 % |
| 4 (103 mV) | 0.075 | 4.075 | 0 | −107 % |
| 8 (207 mV) | 0.0027 | 8.003 | 0 | −300 % |

A real junction mesh has edges with 4-8 $`V_T`$. Worse, the coefficient of
$`n_b`$ in node $`a`$'s equation is $`1 - \Delta/2`$, which turns
negative for $`\Delta > 2`$: the scheme then produces oscillating and
negative densities. To keep central differences usable the mesh would
need $`|\Delta| < 2`$ on every edge (a "cell Péclet number" below 2): in a
junction at 10¹⁹ cm⁻³ that is a spacing well below 0.1 nm. The
Scharfetter-Gummel flux has no such limit.

**Where it is approximate.** The exponential profile is exact when the
current and the field are constant along the edge. Recombination along the
edge (the current changes) and curvature of the potential (the field
changes) make it an approximation, of second order in $`h`$ for smooth
solutions. The adaptive refinement of 5.8 measures exactly that.

**Evaluating $`B(x)`$.** Near $`x = 0`$ the formula $`x/(e^x - 1)`$ is
0/0. The core uses the series $`1 - x/2 + x^2/12`$ for $`|x| < 10^{-6}`$,
`expm1` elsewhere (which keeps full relative accuracy for small $`x`$),
and the limits $`0`$ and $`-x`$ beyond $`|x| = 700`$ where the exponential
would overflow. Its derivative, for the Newton Jacobian, is
$`B'(x) = B(x)\,(1 - B(x) - x)/x`$.

**The mobility of an edge.** $`\mu`$ in the formula belongs to the edge,
not to a node: the low-field mobility of the two nodes, reduced by surface
scattering and by velocity saturation in the field that drives the carriers
along that edge ([chapter 2](02-transport-and-mobility.md#23-velocity-saturation)).

### Fermi-Dirac statistics

With Fermi-Dirac statistics ([1.5](01-bands-and-statistics.md#15-fermi-dirac-statistics))
the density is $`n = N_c\,\gamma_n\,e^{\eta}`$, with the degeneracy factor
$`\gamma_n = F_{1/2}(\eta)/e^{\eta} \le 1`$. The current is still
$`-q\mu n\nabla\varphi_n`$, but $`\nabla n`$ now relates to $`\nabla\eta`$
through the generalised Einstein relation. Simulatoriusz carries
$`f_n = \ln\gamma_n`$ as one more band parameter in $`\ell_c`$ (the
variant Koprucki and Gärtner 2013 discuss among other Scharfetter-Gummel
schemes for Fermi-Dirac statistics). The flux keeps its form, the
equilibrium current stays exactly zero, and $`f_n`$ is updated from the
densities at every iteration. Section 39 checks the built-in potential of
an n⁺⁺/n junction (exact to 1e-4 V) and a degenerate bar's current (1e-6).

## 5.5 Boundary conditions in the discrete equations

| boundary | Poisson row | continuity rows |
|---|---|---|
| ohmic contact node | identity: $`\psi`$ = the neutral value at $`V`$ (`neutral_psi`) | identity: $`n`$, $`p`$ in equilibrium at $`\varphi = V`$ |
| ideal Schottky contact | identity: $`\psi = V + C_\text{ref} - \Phi_m`$ | identity: equilibrium densities at $`\psi`$ and $`V`$ |
| thermionic-emission contact | identity, as Schottky | ordinary unknowns; the exchange with the metal is a source $`\pm q\,v(n - n_0)A`$ |
| metal node inside an insulator | identity: $`\psi = V + C_\text{ref} - \Phi_m`$ | none |
| face gate (Robin) | ordinary row + $`A\,[C_{ox}(V_G' - \psi_k) + Q_{ox}]`$ | ordinary |
| free surface | ordinary row (half box) | ordinary row (half box) |
| insulator node | ordinary row ($`\varepsilon`$, fixed charge) | identity (no carriers) |

An "identity" row fixes the value: the unknown appears with coefficient 1
and the known value on the right. `neutral_psi` solves the node's charge
neutrality $`p - n + N_D - N_A + N_f + \rho_t/q = 0`$ for $`\psi`$, in closed
form ($`\operatorname{asinh}`$) for complete ionisation and Boltzmann
statistics, by a safeguarded Newton iteration with traps, incomplete
ionisation or Fermi-Dirac statistics. The Robin row is where the face gate
of [4.4](04-contacts-and-interfaces.md#44-mos-gates) enters: the oxide is a
capacitor $`C_{ox} = \varepsilon_{ox}/t_{ox}`$ per area between the surface
node and the gate.

## 5.6 The prism mesh's control volumes

On a triangular mesh the box of node $`k`$ is its Voronoi cell: the points
closer to $`k`$ than to any other node. Its faces are the perpendicular
bisectors of the edges, and two facts make it the right partner for the
box method:

* **The face is perpendicular to the edge.** The flux through it is the
  normal flux, which the Scharfetter-Gummel formula along the edge gives.
  So the 1-D derivation of 5.4 holds unchanged.
* **The coupling is geometric.** The coefficient of an edge is (dual face
  area / edge length), exactly as on the tensor mesh, and the core runs the
  same code on both meshes (Bank, Rose and Fichtner 1983).

In 2-D the length of the Voronoi face of edge $`e`$ follows from the two
triangles that share it, with $`\alpha`$ and $`\beta`$ the angles opposite
the edge:

```math
d_e = \frac{L_e}{2}\,(\cot\alpha + \cot\beta).
```

A Delaunay triangulation has $`\alpha + \beta \le \pi`$ for every interior
edge, so $`d_e \ge 0`$: the couplings are non-negative and the discrete
equations keep the M-matrix property of 5.4. An edge on the boundary has
one triangle only, and an obtuse angle opposite it gives a negative
$`d_e`$; the mesher keeps such triangles away from the boundary (no long
bare edges next to a refined row) and drops any edge whose dual length is
not positive. The cell area is the sum of $`\tfrac14 L_e d_e`$ over the
node's edges; where that signed Voronoi area is below 20 % of a mixed
(Voronoi and barycentric) area, the mixed area is used. The prism cells
are then the 2-D cells times the 1-D cells of the extrusion axis.

The mesher reports the smallest angle, the number of obtuse triangles and
of negative couplings, and the area error (the cells against the domain).
Section 13 shows the two meshes agree: a prism mesh that keeps every tensor
node gives the tensor mesh's currents to 1e-5 (the same equations on the
same points); the thinned prism mesh gives them within about 1 %; and a
round MOS capacitor on the prism mesh matches the radial Poisson-Boltzmann
solution to 1-4 mV, at least five times closer than a staircase of the same
circle on the rectangular mesh.

## 5.7 Terminal currents

**The contact flux.** A terminal's current is the flux out of its contact
nodes into the device:

```math
I_c = \sum_{k \in c}\;\sum_{b \notin c} A_{kb}\,(J_{n,kb} + J_{p,kb})
\;+\;\text{tunnelling and emission terms}.
```

By conservation (5.3) the currents of all terminals add up to zero. But
this sum has a weak point: in a heavily doped contact region both terms of
the Scharfetter-Gummel bracket are huge and the current is their small
difference. Take an n⁺ contact at 10¹⁹ cm⁻³, $`\mu = 100`$ cm²/Vs, an edge
of 1 nm: each term is $`q\mu V_T n/h \approx 4\times10^{7}`$ A/cm². The
continuity solve resolves relative densities to about 10⁻¹⁴, so the
difference carries a round-off of a few 10⁻⁶ A/cm² per face. The core
therefore reports with every current a **resolution floor**,
$`3\times10^{-14}`$ times the sum of the magnitudes of the terms (`api3_get_contact_Ifloor`),
and a current below its floor is noise.

**Kirchhoff as a second estimate.** The same current is minus the sum of
the other terminals' currents, whose floors can be far lower (a p⁺ anode
against a lightly doped cathode). Each terminal reports the better
resolved of the two. If the terminals' sum misses zero by more than the
floors allow (a partly converged state), the floors are scaled up to match:
honest error bars.

**Weight functions.** For a steady state the core has a third and much
better estimate (Yoder, Gärtner and Fichtner 1996). Choose any function
$`w`$ on the nodes with $`w = 1`$ on the nodes of contact $`c`$ and
$`w = 0`$ on every other contact's nodes. Sum the total current over the
edges, each weighted by the difference of $`w`$ across it:

```math
\sum_{\text{edges } ab} A_{ab}\,J_{ab}\,(w_a - w_b)
= \sum_k w_k \sum_b A_{kb} J_{kb}
= I_c + \sum_{k\,\text{free}} w_k\,r_k ,
```

where the second form regroups the sum by nodes and $`r_k`$ is the net
total current out of a free node's box. In a steady state $`r_k = 0`$
(electrons and holes are created and destroyed in pairs, and nothing is
stored), so the weighted sum is the terminal current, for any $`w`$. The
freedom is the point. Simulatoriusz chooses $`w`$ to solve
$`\nabla\cdot(\sigma\nabla w) = 0`$ with the conductance
$`\sigma \propto n + p`$ on each edge. In a heavily doped region
$`\sigma`$ is large, so $`w`$ is almost constant there, $`w_a - w_b \approx 0`$,
and the huge terms that carried the round-off drop out. The current is
then read where the device is resistive and the current is well resolved.

The weighted current is used where it agrees with the contact flux within
the contact flux's floor; its own floor is then its own round-off.
Section 35 shows the gain: a forward diode at 0.45 V reached by six paths
gives one current to 2.5e-7 (the contact flux alone scattered by 4e-5),
equal to the current inside the depletion region to 1e-7, and a reverse
leakage of 2e-19 A per cell has a floor of 2e-6 of itself (the contact
flux's floor was a quarter of it).

**When the contact flux stays.** The weighted current is not used during
a transient (the displacement current has its own evaluation, chapter 7)
nor with impact ionisation or band-to-band tunnelling on. Then the contact
flux and its floor are what a solution has. This is behind a real case,
section 33 in 0.3.2: across 30 nm of intrinsic silicon at 2 V, tunnelling
generates only 2×10⁻⁵ A/cm², while the 10¹⁹ cm⁻³ contact regions carry
Scharfetter-Gummel terms about 10¹⁴ times larger. The terminal current's
floor was 35-160 % of the current itself, and the reported value moved by
−7 to +5 % with the node count and with the CPU's rounding (the cause of
an 89/90 result on GitHub's runners). The current inside the layer,
$`J_n + J_p`$ at 47-63 nm, is far from the contacts and matches
$`q\int G\,dx`$ to 0.01 % on any mesh; the check now reads it there when
the floor is more than 1 % of the current.

**Current densities for plots.** Maps and cuts show a current density
vector per node: on the tensor mesh the mean of the two face fluxes along
each axis, on the prism mesh a least-squares fit to the fluxes of all the
node's edges, $`\mathbf J = (\sum_e A_e \mathbf t_e\mathbf t_e^\mathsf{T})^{-1}\sum_e A_e \mathbf t_e j_e`$.
These are for display; terminal currents never use them.

## 5.8 How fine must the mesh be?

The box method conserves on any mesh and the Scharfetter-Gummel flux is
stable on any mesh. Accuracy is a separate question. The scales to resolve:

| feature | scale | example |
|---|---|---|
| space charge at a doping $`N`$ | Debye length $`L_D = \sqrt{\varepsilon V_T/(qN)}`$ | Si: 129 nm at 10¹⁵, 12.9 nm at 10¹⁷, 1.29 nm at 10¹⁹ cm⁻³ |
| inversion or accumulation layer | 1-3 nm | first line 0.5 nm from the oxide, growth 1.3 |
| barrier of a metal contact | a few nm on 10¹⁹ cm⁻³ | first line 0.25 nm |
| diffusion of minority carriers | diffusion length, µm | coarse is fine |
| uniform field (a depleted drift region) | none: the potential is linear | coarse is fine |

The rule of thumb: a mesh cell should not be much larger than the Debye
length where there is space charge, and an interface needs its own
boundary layer.

**Adaptive refinement** (`amr_run`, `amr_marks` in `main.py`) checks a
solution against this. At every node and along each axis it measures how
far a potential leaves the straight line through its two neighbours:

```math
\eta = \frac{1}{V_T}\left|\,u_k - \frac{h_+\,u_{k-1} + h_-\,u_{k+1}}{h_- + h_+}\right|,
```

for the electrostatic potential, the band edges and the quasi-Fermi
potentials (the carrier ones only where that carrier is within two decades
of the majority, in one material). This is the curvature times
$`h^2`$, the size of the error the exponential and linear profiles of 5.4
leave. A uniform field gives $`\eta = 0`$; unresolved space charge, an
inversion layer or current crowding give large values. Where
$`\eta > 1`$ (one $`V_T`$), the interval is split into
$`\lceil\sqrt{\eta}\rceil`$ parts (at most 8, since the deviation falls as
$`h^2`$), the solution is interpolated onto the new mesh and solved again,
up to three passes and twice the starting node count. Section 16: a coarse
p⁺/n diode of 15 nodes over 10 µm is 3.0 % off a 3000-node mesh; after
refinement 0.04 %. A JFET at its default bias lands within 2 % of a mesh
2.5 times finer everywhere, and a mesh that already resolves the solution
gets no new lines.

## Where it is

| | |
|---|---|
| grading, boundary layers, pinned nodes | `graded_grid`, `make_grid`, `insert_layer` (`main.py`) |
| prism mesh, Voronoi geometry | `semimesh.py` (`_extrude`, the cotangent weights) |
| box sizes, neighbours | `fv_len`, `nbr`, `volume` (`semiconductor_3d.c`) |
| Poisson rows | `poisson_eval`, `poisson_core_g` |
| Scharfetter-Gummel flux, continuity rows | `B`, `dB`, `face_flux`, `cont_assemble`, `face_flux_g`, `cont_assemble_g` |
| boundary values | `apply_bc`, `neutral_psi` |
| terminal currents | `terminal_currents`, `report_currents`, `weighted_currents` |
| adaptive refinement | `amr_marks`, `amr_run` (`main.py`) |

## Checked by

Sections 1 (equilibrium: $`np = n_i^2`$ to 1e-14, $`V_\text{bi}`$ to
1e-11 V, which only an exact equilibrium flux gives), 2-3 (depletion width
and the Shockley diode), 13 (prism against tensor mesh, round geometry),
16 (adaptive refinement), 33 (the in-layer current), 35 (weight
functions) and 39 (the Fermi-Dirac flux).
