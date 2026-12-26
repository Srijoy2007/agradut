"""Mesh and solve a hull in OpenFOAM through Docker."""

import os
import re
import subprocess
from dataclasses import dataclass, replace
from importlib.resources import files
from pathlib import Path

import numpy as np

from . import config as cfg
from .export import write_triangles

IMAGE = "opencfd/openfoam-default:2406"
BASHRC = "/usr/lib/openfoam/openfoam2406/etc/bashrc"
FIELDS = ("U", "p", "k", "omega", "nut")


@dataclass(frozen=True)
class Mesh:
    """Cell levels halve the size each step, starting from half the body length."""

    surface: int = 6
    curve: int = 7
    edge: int = 8
    near: int = 4
    wake: int = 3
    # NOTE: Thickness of the outermost wall layer as a fraction of the local surface cell.
    last_layer: float = 0.4
    layers: int = 5
    growth: float = 1.25


COARSE = Mesh()


@dataclass(frozen=True)
class Body:
    """A surface to simulate. The flow is solved for z >= 0 only."""

    vertices: np.ndarray
    faces: np.ndarray
    length: float
    centre: float
    # NOTE: Set `slab` to simulate a wing section between two symmetry planes.
    slab: float | None = None

    @classmethod
    def from_hull(cls, hull):
        return cls(*hull.mesh(), hull.length, hull.centroid())


@dataclass(frozen=True)
class Load:
    """Forces in newtons and pitching moment in newton metres, for the whole body."""

    drag: float
    lift: float
    moment: float
    normal: float
    # NOTE: Largest swing in drag over the averaging window, as a fraction of the mean.
    drag_swing: float


def _fill(name, values):
    text = (files("agradut") / "templates" / name).read_text()
    text = re.sub(r"@(\w+)@", lambda m: str(values[m[1]]), text)
    return text


def _write(folder, name, values, target=None):
    folder.mkdir(parents=True, exist_ok=True)
    source = name if name.endswith(".sh") else f"{name}.foam"
    (folder / (target or name)).write_text(_fill(source, values))


def _vector(x, y, z):
    return f"{x:.8g} {y:.8g} {z:.8g}"


def _mesh_values(body, mesh, cores):
    size = body.length / 2
    low, high = body.vertices.min(0), body.vertices.max(0)
    pad = 0.15 * body.length
    x0, x1, y1 = -10 * body.length, 15 * body.length, 10 * body.length
    z1 = body.slab or 10 * body.length
    top = min(high[2] + pad, z1)
    side, extra = "(4 5 6 7)", ""
    if body.slab:
        side, extra = "", "symmetryFar { type symmetryPlane; faces ((4 5 6 7)); }"
    # NOTE: An offset seed point avoids landing exactly on a cell face.
    inside = _vector(x0 + 0.313 * size, 0.137 * size, 0.271 * min(size, z1))
    return {
        "x0": x0, "x1": x1, "y0": -y1, "y1": y1, "z1": z1,
        "nx": round((x1 - x0) / size), "ny": round(2 * y1 / size), "nz": max(1, round(z1 / size)),
        "farSide": side, "extraPatch": extra, "inside": inside,
        "near0": _vector(low[0] - pad, low[1] - pad, -1),
        "near1": _vector(high[0] + pad, high[1] + pad, top),
        "wake0": _vector(low[0] - 2 * pad, low[1] - 2 * pad, -1),
        "wake1": _vector(high[0] + 2 * body.length, high[1] + 2 * pad, top + pad),
        "surfaceLevel": mesh.surface, "curveLevel": mesh.curve, "edgeLevel": mesh.edge,
        "nearLevel": mesh.near, "wakeLevel": mesh.wake,
        "layers": mesh.layers, "lastLayer": mesh.last_layer, "growth": mesh.growth,
        "minLayers": 0.1, "cores": cores,
    }


def _flow_values(body, speed, angle, iterations, cores):
    a = np.radians(angle)
    k = 1.5 * (0.01 * speed) ** 2
    return {
        "velocity": _vector(speed * np.cos(a), speed * np.sin(a), 0),
        "k": f"{k:.6g}", "omega": f"{k / cfg.VISCOSITY:.6g}", "viscosity": f"{cfg.VISCOSITY:.8g}",
        "density": cfg.DENSITY, "centre": _vector(body.centre, 0, 0),
        "iterations": iterations, "cores": cores,
    }


def _docker(folder, script):
    """Run a case script in the container as the current user."""
    command = [
        "docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "--network", "none",
        "--env", "HOME=/tmp", "--volume", f"{Path(folder).resolve()}:/case", "--entrypoint", "bash",
        IMAGE, "-c", f"source {BASHRC}; bash /case/{script}",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        logs = sorted(Path(folder, script).parent.glob("log.*"), key=lambda p: p.stat().st_mtime)
        tail = "\n".join(logs[-1].read_text().splitlines()[-25:]) if logs else result.stderr
        raise RuntimeError(f"{script} failed in {folder}:\n{tail}")


def build_mesh(body, folder, mesh=COARSE, cores=8):
    """Create the mesh in `folder` and return its cell count."""
    folder = Path(folder)
    values = _mesh_values(body, mesh, cores)
    values |= _flow_values(body, cfg.SPEED, 0, 1, cores)
    system = folder / "system"
    for name in ("blockMeshDict", "surfaceFeatureExtractDict", "snappyHexMeshDict",
                 "decomposeParDict", "controlDict", "fvSchemes", "fvSolution"):
        _write(system, name, values)
    _write(folder, "mesh.sh", values)
    surface = folder / "constant" / "triSurface"
    surface.mkdir(parents=True, exist_ok=True)
    write_triangles(body.vertices, body.faces, surface / "hull.stl")
    _docker(folder, "mesh.sh")
    return int(re.search(r"\n\s+cells:\s+(\d+)", (folder / "log.checkMesh").read_text())[1])


def solve(body, folder, angle, speed=cfg.SPEED, iterations=250, cores=8):
    """Solve one angle of attack on the mesh in `folder`."""
    folder = Path(folder)
    name = f"a{angle:g}_v{speed:g}"
    case = folder / name
    values = _flow_values(body, speed, angle, iterations, cores)
    for item in ("controlDict", "fvSchemes", "fvSolution", "decomposeParDict"):
        _write(case / "system", item, values)
    for item in ("transportProperties", "turbulenceProperties"):
        _write(case / "constant", item, values)
    for item in FIELDS:
        _write(case / "0", item, values)
    _write(case, "solve.sh", values)
    link = case / "constant" / "polyMesh"
    if not link.is_symlink():
        link.symlink_to("../../constant/polyMesh")
    _docker(folder, f"{name}/solve.sh")
    return read_load(case, angle, mirrored=body.slab is None)


def _table(path):
    rows = path.read_text().replace("(", " ").replace(")", " ").splitlines()
    return np.array([r.split() for r in rows if r.strip() and not r.startswith("#")], dtype=float)


def read_load(case, angle, mirrored=True, window=50):
    """Average the last `window` iterations. Doubles the half body when `mirrored`."""
    folder = Path(case) / "postProcessing" / "forces" / "0"
    scale = 2 if mirrored else 1
    force = _table(folder / "force.dat")[-window:, 1:3] * scale
    moment = _table(folder / "moment.dat")[-window:, 3] * scale
    a = np.radians(angle)
    drag = force @ [np.cos(a), np.sin(a)]
    lift = force @ [-np.sin(a), np.cos(a)]
    return Load(drag.mean(), lift.mean(), moment.mean(), force[:, 1].mean(),
                np.ptp(drag) / abs(drag.mean()))


def static_margin(low, high, length):
    """Distance from the centre of gravity back to the neutral point, over the length.

    With x aft and y up, lift behind the centre of gravity gives a positive moment about z,
    which pushes the nose down. A positive margin is therefore stable.
    """
    return (high.moment - low.moment) / (high.normal - low.normal) / length


def simulate(hull, folder, mesh=COARSE, angles=(0.0, 4.0), iterations=250, cores=8):
    """Return drag at the first angle, the static margin, and the worst drag swing."""
    body = Body.from_hull(hull)
    build_mesh(body, folder, mesh, cores)
    low, high = (solve(body, folder, a, iterations=iterations, cores=cores) for a in angles)
    swing = max(low.drag_swing, high.drag_swing)
    return low.drag, static_margin(low, high, hull.length), swing


def refined(mesh, steps=1):
    """Same layout with cells halved `steps` times. Wall layers shrink with the surface cells."""
    names = ("surface", "curve", "edge", "near", "wake")
    finer = {n: getattr(mesh, n) + steps for n in names}
    return replace(mesh, **finer)
