# Method

How the search works, and where it departs from
[Sun, Song and Wang (2015)](http://dx.doi.org/10.1515/ijnaoe-2015-0069).

---

## The loop

```
  24 hulls from a Latin hypercube       ego.spread_samples
         │   hulls that break a geometry rule are dropped first
         ▼
  OpenFOAM at 0° and 4°                 foam.simulate
         │   drag at 0°, static margin from both angles
         ▼
  Kriging for drag, Kriging for margin  kriging.Kriging
         ▼
  GA picks the next hull                genetic.maximise
         │   expected improvement × chance of being stable
         └──► simulate it, refit, repeat
```

The search stops after 10 added hulls, or after three in a row that each gain less than 1%.

---

## What the GA does

The GA never calls OpenFOAM. It searches the Kriging model, which answers in microseconds,
for the hull with the highest expected improvement. This is the paper's arrangement.

| Step | Choice |
|---|---|
| Population | 60 hulls, 50 generations |
| Selection | By rank |
| Crossover | Blend of two parents, 90% of children |
| Mutation | Gaussian, shrinking each generation |
| Survival | The two best hulls carry over unchanged |
| Rules | Any hull that passes ranks above any hull that fails |

---

## Differences from the paper

| Topic | Paper | Here | Why |
|---|---|---|---|
| Goal | Highest lift-to-drag | Lowest drag at 0° | Agradut is powered and neutrally buoyant |
| Parameters | 10 free | 6 free, 4 fixed | Fewer simulations |
| `t1`, `t2` ranges | 0.09–0.15, 0.20–0.30 | Swapped | Table 2 contradicts Figures 3 and 11 |
| `CR` | Centre length / half span | Wing root chord / centre length | The printed `CR` is the inverse of `AR` |
| `AR` range | 1.0–1.5 | 0.7–1.1 | The tube does not fit in a shorter body |
| Kriging | Passes through every point | Small noise term | CFD results carry mesh noise |
| Rules | None | Volume, tube, outline, stability | The hull has to hold real parts |
| Solver | Fluent, 2.3 M cells | OpenFOAM, see [`cfd.md`](cfd.md) | Free, and scriptable |

---

## Known limits

- **The centre of gravity is assumed**, not measured. It sits at the centroid of the enclosed
  volume. Stability results change if the real one is further aft.
- **The volume rule can look like a gain.** The start hull holds 4.46 L and the limit is 4.0 L,
  so the search can cut drag by shrinking. Always quote `agradut compare`, which uses equal
  volume.
- **Shell thickness is not modelled.** The 5 mm tube clearance has to cover it.
