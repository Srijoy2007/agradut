# Designing Agradut’s blended-wing body

Dec 26, 2026 · @Strix

**Use the paper’s method, but change its goal.** Sun, Song and Wang (2015) optimised a glider for lift-to-drag ratio. Agradut’s vehicle is powered and close to neutrally buoyant, so it should minimise drag at cruise while still holding its electronics.

## What to copy and what to change

The paper’s search method transfers directly. Its goal, size and flow assumptions do not.

| Step | In the paper | For Agradut |
| --- | --- | --- |
| Vehicle | 50–70 kg glider at 2 m/s | 80 cm span, powered, 1 m/s cruise |
| Goal | Highest lift-to-drag ratio | Lowest cruise drag that still fits the hardware |
| Shape | 10 parameters, NACA 0012 sections | Same scheme, 6 parameters free and the rest fixed |
| Hardware fit | Not included | A hard rule, checked before any simulation |
| First samples | 45, by Latin hypercube | About 24 |
| Surrogate | Kriging | The same model, usually called a Gaussian process |
| Next design | Genetic algorithm maximises expected improvement | Same, weighted by the chance of meeting the rules |
| Extra samples | 12, then no further gain | About 10, or stop when gains fall below simulation error |
| Flow solver | Fluent, 2.3 million cells | OpenFOAM, coarse mesh to search and fine mesh to confirm |
| Physical test | None on the vehicle | Tow test of a printed model |

The paper gained 7% over its starting shape (L/D 17.49 to 18.73). Expect a modest gain like that, not a dramatic one.

## The design goal

**Minimise drag at 1 m/s with zero lift, at a fixed internal volume.** A glider turns lift into forward motion, so lift-to-drag decides its range. A neutrally buoyant vehicle with thrusters needs almost no lift, so drag decides its range.

```latex
\min_{x}\; D(x)\quad\text{at } U = 1\ \text{m/s},\ \alpha = 0
\qquad\text{subject to}\qquad V(x)\ge V_{\min},\;\; \text{tube fits},\;\; \frac{dC_m}{d\alpha}<0
```

The volume rule is essential. Without it the optimiser simply shrinks the vehicle.

Report lift-to-drag as a second result, because a future ocean version may glide.

### The torpedo will probably win on drag

Friction-only estimates at 1 m/s, both holding 4.4 litres:

| Shape | Estimated drag |
| --- | --- |
| Blended wing body, 80 cm span, 40 cm long | about 1.3 N |
| Torpedo, length six times diameter | about 0.5 N |

The wing shape has roughly twice the skin area. Its case must therefore rest on what wings add: gliding, resistance to rolling, and wide spacing for side-looking sensors. Simulate the torpedo too and show the result, because a judge may ask.

## The shape in six numbers

**Fix the span at 80 cm and let six numbers vary.** Five of them had the most effect on performance in the paper. The sixth, AR, sets the length and so the space inside.

![Diagram: Six numbers reshape the body, everything else stays fixed (Starting shape from above, nose at the top, drawn to scale)](images/chart-66d73a6ac75aa026.png)

*The text below describes the image above and may be incomplete or inexact.*

+ n1: nose width
  + 63 mm sealed tube
  + n2: body width
  + wing joint (fixed)
  + sweep angle
  + t1: centre thickness
  + t2: wing
  + centre length: 40 cm
  + set by AR
+ half span: 40 cm

| Parameter | What it controls | Start | Range to search |
| --- | --- | --- | --- |
| t1 | Centre thickness ÷ local length | 0.25 | 0.20–0.30 |
| t2 | Wing thickness ÷ local length | 0.11 | 0.09–0.15 |
| n1 | How blunt or pointed the nose is | 0.15 | 0.12–0.18 |
| n2 | How wide the body is before the wing | 0.32 | 0.25–0.38 |
| Sweep | How far the wings angle back | 35° | 30–40° |
| AR | Half span ÷ centre length | 1.0 | 0.7–1.1 |

Hold the rest constant for the first run:

- **Wing joint (n3):** 0.45 of the half span
- **Wing root position (DR):** 0.40 of the centre length
- **Taper (TR):** 0.30
- **Wing root length:** 0.45 of the centre length

The AR range is lower than the paper’s 1.0–1.5 because a longer body is thicker, and the electronics tube needs that height. At AR 1.2 a 20 cm tube no longer fits, even with the thickest centre.

**To build the 3D shape:**

1. Draw the front and rear edges of the body as cubic Bezier curves that meet the straight wing edges smoothly.
2. Place a NACA 0012 section at about 20 positions from centre to tip.
3. Stretch each section’s thickness from t1 at the centre to t2 at the wing joint, then hold t2 to the tip.
4. Loft through the sections, mirror the half and close the tips.
5. Export one watertight STL for simulation and one STEP file for CAD.

## Conditions every design must meet

**Reject a shape before simulating it if it fails any geometry rule.** These checks take almost no computing time; a flow simulation may take an hour.

| Rule | Starting limit | Checked by |
| --- | --- | --- |
| Sealed tube fits | 63 mm outer diameter, 20 cm long, 5 mm clearance all round | Geometry |
| Enclosed volume | At least 4 litres | Geometry |
| Printable | Thinnest trailing edge 1.5 mm; splits into pieces that fit your printer | Geometry |
| Smooth outline | Body never narrower than the wing joint; no kinks | Geometry |
| Pitch stability | Nose-up tilt creates a nose-down moment about the centre of gravity | Simulation at 0° and 4° |
| Balance | Total weight equals buoyancy, trimmed with foam and ballast | Weight table |

Confirm the tube size and volume against your real parts first. Every result depends on them.

### Starting shape, estimated

- **Size:** 80 cm span, 40 cm long, 10 cm thick at the centre
- **Volume:** 4.4 litres
- **Tube space:** a 63 mm tube fits up to about 21 cm long
- **Drag at 1 m/s:** 0.6–1.3 N, depending on whether the flow over the skin is smooth or turbulent

**Space is tight.** With the same thickness ratio and a length of 27 cm (AR 1.5, the paper’s upper limit), the tube does not fit at all.

**Buoyancy is tight too.** The shell floods, so it adds little lift. A 63 mm × 21 cm tube displaces only about 0.65 litres and can support about 0.65 kg. Motors, battery and shell will need foam in the wings.

### Features to leave out of the first run

The SubSight Ray render shows camera domes, a tail fin and a two-lobed nose. The paper’s shape has none of these. Optimise the clean body first, then add each feature and measure its extra drag. Drop the silicone skin and the in-wing sonar array from the January version.

## Simulation set-up

**Use a coarse mesh to rank designs and a fine mesh only for the finalists.**

| Setting | Searching | Confirming |
| --- | --- | --- |
| Solver | OpenFOAM, steady, incompressible | Same |
| Model | Half the body, symmetry plane down the middle | Same |
| Water domain | 10 body lengths ahead, 15 behind, 10 to the sides | Same |
| Mesh | About 0.5–1 million cells | Three meshes, the finest 3 million or more |
| First cell at the skin | About 0.6 mm, with wall functions | About 0.02 mm, fully resolved |
| Turbulence model | k-ω SST, as in the paper | k-ω SST and the transition version, kOmegaSSTLM |
| Angles | 0° and 4° | 0°, 2°, 4°, 6°, 8° |
| Speed | 1 m/s | 0.5, 1 and 1.5 m/s |

**Why two turbulence models:** at 1 m/s the Reynolds number is about 400,000 at the centre and 54,000 at the tips. Flow there may be partly smooth, while the paper assumes it is turbulent everywhere. That choice alone moves the friction estimate from 0.6 N to 1.3 N. If the two models rank the finalists differently, say so.

**Validate first.** Repeat the paper’s check: simulate a plain NACA 0012 section at a Reynolds number of 1 million and compare it with published data. The paper matched lift well but not drag, so record your own drag error.

**Your GPU won’t help much here.** Standard OpenFOAM runs on the CPU, so core count and memory set the pace.

## The optimisation loop

**The loop learns from every simulation and picks the next shape most likely to beat the best so far.** This is the paper’s Efficient Global Optimization, with your design rules added.

1. **Sample.** Generate several hundred shapes by Latin hypercube, discard those that break a geometry rule, and keep 24 that are well spread out.
2. **Simulate.** Run each at 0° and 4°. Save drag, lift, pitching moment, volume and mesh quality.
3. **Fit.** Train one Gaussian process for drag and one for pitch stability. Each gives a prediction and its uncertainty.
4. **Check the fit.** Leave out one design at a time and predict it. If the errors are as large as the differences between designs, add samples before going on.
5. **Choose.** Use a genetic algorithm to find the shape with the highest score below.
6. **Repeat.** Simulate that shape, add it to the data and refit.
7. **Stop.** Finish after 10 extra designs, or when three in a row improve by less than your mesh error.

```latex
\text{score}(x)=\underbrace{\Big[(D_{\text{best}}-\hat D)\,\Phi(u)+s\,\varphi(u)\Big]}_{\text{expected improvement}}\times P(\text{stable}),
\qquad u=\frac{D_{\text{best}}-\hat D}{s}
```

Here D̂ is the predicted drag and s is its uncertainty. The signs are flipped from the paper because you are minimising drag, not maximising lift-to-drag. Geometry rules are applied exactly, so they need no probability.

**What to call it:** “constrained Bayesian optimisation of a parametric shape”. A genetic algorithm runs inside it, but calling it generative AI would invite a question you can’t answer well.

**Computing time:** 34 designs at two angles is 68 runs. At 30 minutes each that is 34 hours; at an hour each it is 68. Time one run before fixing the numbers.

## What counts as proof

**An optimiser finds the best shape it tried; only a measurement shows that the shape works.** An MIT-led team shows why this matters. Their printed glider matched simulation in a wind tunnel within 4.5% on average. In a pool, one design reached a glide ratio of 2.5 against 7 predicted, which they blamed mainly on friction from shell details ([paper](https://arxiv.org/html/2505.00222v1)).

Collect this evidence in order:

1. **Solver check:** NACA 0012 against published data, with your error stated.
2. **Mesh check:** drag on three mesh sizes, showing how much it still changes.
3. **Fair comparison:** starting shape, best shape and torpedo at equal volume, all on the fine mesh.
4. **Real gain:** the improvement is larger than the mesh error. If it isn’t, report no clear gain.
5. **Robustness:** the best shape still wins at 0.5 and 1.5 m/s.
6. **Tow test:** measured drag on a printed model against the prediction.

### A cheap tow test

Pull the model through a pool with a thread over a pulley and a falling weight. Once the speed is steady, the pull equals the drag. At full size and 1 m/s, expect 0.6–1.3 N, the pull of about 60–130 g.

- Test the string and any support without the model, and subtract that force.
- Repeat each speed five times and show the spread.
- A half-size model must move twice as fast to match the same flow conditions.

### The claim you can defend

> We searched a six-parameter family of blended-wing shapes under our real packaging limits. This is the best design found, and here is how its measured drag compares with our prediction.

## Schedule

**Let simulations run overnight so the days stay free for the search software.** The search demo still comes first if the two compete for time.

![Chart: The shape freezes on 4 January so it can be printed and towed (Shape work, 27 December to 9 January)](images/chart-f42d37e67ddbed12.png)

+ 27 Dec · 30 Dec · 2 Jan · 5 Jan · 8 Jan
+ Shape builder and rules · 27 Dec to 28 Dec
+ Solver check, time one run · 28 Dec to 29 Dec
+ 24 sample designs, overnight · 29 Dec to 31 Dec
+ Optimisation loop, 10 designs · 1 Jan to 2 Jan
+ Fine mesh and torpedo · 3 Jan to 4 Jan
+ Shape frozen (highlighted) · 4 Jan
+ Print and seal the model · 5 Jan to 7 Jan
+ Tow test · 8 Jan to 9 Jan

- **Srijoy:** shape builder, simulations, optimiser and results.
- **Soumy:** tube and parts measurements, a CAD check of the geometry, splitting and printing the shell, and the tow rig.

### If one run takes too long

| Time per run | Plan |
| --- | --- |
| Up to 30 minutes | Full plan: 6 parameters, 34 designs |
| 30–60 minutes | Same designs; use the 4° run only on the best 10 |
| Over 60 minutes | 4 parameters (t1, t2, n1, AR), 20 designs |

If the optimiser isn’t working by 2 January, use the best of the sampled designs. That is still a fair result: “best of 24 simulated shapes”.

## Inconsistencies in the paper to avoid copying

**Three details don’t agree within the paper, so don’t copy its tables directly.**

- **t1 and t2 ranges look swapped.** Table 2 gives t1 as 0.09–0.15 and t2 as 0.20–0.30. Figures 3 and 11 show a thick centre (t1) and a thin wing (t2). The ranges in this document follow the figures.
- **AR and CR can’t both be free as printed.** Table 1 defines them as exact inverses, yet Table 2 gives both independent ranges. This document replaces CR with wing root length ÷ centre length, which fits the drawing in Figure 2.
- **The n1 axis in Figure 11(b) doesn’t match its range in Table 2.** Use the direction of the finding, that a sharper nose helps, and not the plotted values.

The sensitivity ranking also comes from lift-to-drag on a larger glider. Recalculate it for drag on your own data.

## Sources

- Sun, Song and Wang (2015), [Parametric geometric model and shape optimization of an underwater glider with blended-wing-body](http://dx.doi.org/10.1515/ijnaoe-2015-0069). The base method.
- [AI-Enhanced Automatic Design of Efficient Underwater Gliders](https://arxiv.org/html/2505.00222v1). Printed shells tested in a wind tunnel and pool.
- [Shape Optimization for Blended-Wing-Body Underwater Gliders with Structure Constraint](https://research.buaa.edu.cn/zh/publications/shape-optimization-for-blended-wing-body-underwater-gliders-with-/). Treats the pressure hull as a constraint, so that idea is not new. Only the abstract was read.

Volume, drag, tube-fit and buoyancy figures are hand estimates made for this document, not simulation results. Search ranges and mesh sizes are starting choices to test.
