# Agradut

**Shape optimisation for a small blended-wing-body underwater vehicle.**

Agradut is a powered, neutrally buoyant vehicle with an 80 cm span and a 1 m/s cruise.
This repository searches for the hull with the least drag that still holds the electronics.
The method is Efficient Global Optimization from
[Sun, Song and Wang (2015)](http://dx.doi.org/10.1515/ijnaoe-2015-0069): simulate a few hulls,
fit a Kriging model, and let a genetic algorithm pick the next one.

![Start hull in 3D](docs/images/hull-3d.png)

> Every figure below shows the **starting hull**, not an optimised one.

---

## Status

| Part | State |
|---|---|
| Hull from six numbers, STL and STEP export | Working |
| Geometry rules: tube, volume, outline | Working, with placeholder part sizes |
| Kriging and GA search | Working, tested on quick estimates |
| OpenFOAM runs in Docker | Working |
| NACA 0012 validation | Mesh error 1.4%, drag reads about 30% high, see [`docs/cfd.md`](docs/cfd.md) |
| 24-hull CFD search | Not started |
| Mesh study, transition model, tow test | Not started |

No optimised hull is claimed yet. If a number isn't in [`docs/cfd.md`](docs/cfd.md), we don't
claim it.

---

## The hull

![Top, front and side views, with the electronics tube inside](docs/images/hull-views.png)

**Figure 1.** The start hull: 80 cm span, 40 cm long, 10 cm thick, 4.46 L. The orange cylinder
is the 63 mm × 20 cm sealed tube.

![Planform with Bezier control points](docs/images/planform.png)

**Figure 2.** The outline. Two cubic Bezier curves blend the body into straight wings. The dots
are their control points.

![Thickness along the span](docs/images/thickness.png)

**Figure 3.** Every section is a stretched NACA 0012, thick at the centre and thin at the wing.

---

## The search

```mermaid
flowchart TD
    A[24 hulls from a Latin hypercube] --> B{Pass the geometry rules?}
    B -- no --> X[Dropped]
    B -- yes --> C[OpenFOAM at 0° and 4°]
    C --> D[Fit Kriging for drag and stability]
    D --> E[GA picks the next hull]
    E --> F{Stopping rule met?}
    F -- no --> C
    F -- yes --> G[Compare at equal volume]
```

**Figure 4.** The loop. The GA searches the Kriging model, not OpenFOAM, so it is fast.
Details are in [`docs/method.md`](docs/method.md).

---

## Simulation

![Mesh on the symmetry plane](docs/images/mesh.png)

**Figure 5.** The coarse mesh, 387,002 cells, with five wall layers on the skin.

![Pressure on the upper and lower skin](docs/images/pressure.png)

**Figure 6.** Pressure at 1 m/s and 4° nose-up. Low pressure along the upper leading edge of the
wing makes the lift.

---

## Quickstart

Requires Python 3.11 or newer. Simulations also need Docker.

```bash
git clone https://github.com/Srijoy2007/agradut.git
cd agradut
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

agradut demo runs/demo          # whole search on quick estimates, no Docker
```

### Real search

```bash
agradut sample runs/first       # start hull and 24 samples
agradut search runs/first       # simulate, add hulls, stop when gains dry up
agradut plot runs/first         # outlines, progress, sensitivity
agradut compare runs/first      # start, best and torpedo at equal volume
```

Results are saved after every hull. If a run is interrupted, use the same `search` command to
carry on.

### CAD export

```bash
pip install -e ".[cad]"
python -c "from agradut import config, export, geometry; \
export.write_step(geometry.Hull(config.START), 'start.step')"
```

### Figures

```bash
pip install -e ".[figures]"
python -m agradut.figures docs/images --case <study>/cfd/d00/a4_v1
```

### Tests

```bash
pytest -q
ruff check .
```

---

## Repository layout

```
src/agradut/
├── config.py        # every number the team may change, read this first
├── geometry.py      # six numbers to a hull
├── rules.py         # tube, volume and outline checks
├── export.py        # STL and STEP
├── kriging.py       # surrogate model
├── genetic.py       # genetic algorithm
├── ego.py           # sampling, expected improvement, stopping rule
├── estimate.py      # quick physics, for testing only
├── foam.py          # OpenFOAM through Docker
├── bodies.py        # torpedo and NACA 0012 section
├── study.py         # designs.csv and one STL per hull
├── report.py        # plots and the equal-volume comparison
├── figures.py       # README figures and 3D renders
├── cli.py           # the agradut command
└── templates/       # OpenFOAM case files

docs/                # design, method, CFD
tests/
```

---

## Before the real search

1. Measure the electronics tube and set `TUBE_DIAMETER`, `TUBE_LENGTH` and `MIN_VOLUME` in
   `config.py`. The start hull has 3 mm of spare tube length.
2. Measure the centre of gravity. Pitch stability depends on it.
3. Run the start hull on the finer mesh, to check the mesh error on the hull itself.

---

## Comments in code

Every comment starts with one of four tags. A test fails if one doesn't.

| Tag | Use |
|---|---|
| `NOTE:` | Why the code is the way it is |
| `TODO:` | Work still to do |
| `FIX:` | Known bug |
| `WARN:` | Easy to misuse or misread |

---

## Documentation

- [`docs/design.md`](docs/design.md): goal, rules, evidence and schedule
- [`docs/method.md`](docs/method.md): the search, and where it differs from the paper
- [`docs/cfd.md`](docs/cfd.md): simulation settings, results and validation
