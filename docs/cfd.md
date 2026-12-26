# CFD

How each hull is simulated, and how far to trust the numbers.

---

## Set-up

| Setting | Value |
|---|---|
| Solver | OpenFOAM v2406 `simpleFoam`, steady, in Docker |
| Turbulence | k-ω SST, turbulent everywhere |
| Domain | Half body, 10 lengths ahead, 15 behind, 10 to each side |
| Mesh | `snappyHexMesh`, 5 wall layers, 387,002 cells for the start hull |
| Wall treatment | Spalding wall function |
| Angles | 0° and 4° on one mesh, by turning the inflow |
| Averaging | Last 50 iterations |

---

## Start hull

1 m/s, coarse mesh, 200 iterations or fewer.

| Quantity | 0° | 4° |
|---|---|---|
| Drag | 1.216 N | 1.576 N |
| Lift | 0.001 N | 13.72 N |

Static margin: **+0.146** of the centre length. Positive is stable. The centre of gravity is
assumed to sit at the centroid of the enclosed volume.

---

## Validation: NACA 0012 at Re = 1 million

Same mesh settings as the hull. Reference values are read off Figure 6(b) of the paper.

| Drag coefficient at 0° | Value |
|---|---|
| Measured, smooth | about 0.0055 |
| Paper, Fluent | about 0.0077 |
| Measured, standard roughness | about 0.0092 |
| **Ours, coarse mesh** (223,077 cells) | **0.0121** |
| **Ours, finer mesh** (792,610 cells) | **0.0119** |

**The mesh is not the main cause of the gap.** Halving the cells changed drag by 1.4%.

**Full turbulence explains part of it.** The ITTC 1957 line gives 0.0094 for flat-plate friction
on both sides at this Reynolds number, before any pressure drag. Our friction part is 0.0092 on
the finer mesh. The smooth measurements include laminar flow, which this model cannot produce.

**Pressure drag is unexplained.** It is 0.0027 on the finer mesh, 22% of the total. It may be too
high.

At 4° on the coarse mesh the lift coefficient is 0.396. Thin-aerofoil theory gives 0.439.

### What this means

- Treat drag in newtons as an upper estimate until the transition model and tow test are done.
- Differences between hulls below about 2% are not meaningful.
- This mesh check was on the wing section. The hull still needs its own.

---

## Run time

About 10 minutes per hull on a Core 7 240H in power-saver mode, so about 6 hours for 35 hulls.
