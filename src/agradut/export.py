"""Write a hull to STL for simulation or STEP for CAD."""

import numpy as np

from .geometry import CHORD_STATIONS


def write_stl(hull, path, scale=1.0):
    """Binary STL in metres. Use scale=1000 for slicers, which expect millimetres."""
    vertices, faces = hull.mesh()
    write_triangles(vertices * scale, faces, path)


def write_triangles(vertices, faces, path):
    """Binary STL of any triangle surface."""
    t = vertices[faces]
    normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-30)
    layout = [("normal", "<f4", 3), ("corners", "<f4", (3, 3)), ("attribute", "<u2")]
    records = np.zeros(len(faces), dtype=layout)
    records["normal"], records["corners"] = normals, t
    with open(path, "wb") as f:
        f.write(b"Agradut hull".ljust(80))
        f.write(np.uint32(len(faces)).tobytes())
        f.write(records.tobytes())


def hull_solid(hull, sections=20):
    """Lofted CadQuery solid in millimetres."""
    import cadquery as cq

    wires = []
    for z in np.linspace(0, hull.half_span, sections):
        s = CHORD_STATIONS[::4]
        x = (hull.leading_edge(z) + hull.chord(z) * s) * 1000
        y = hull.half_thickness(s, z) * 1000
        points = np.r_[np.c_[x, y][::-1], np.c_[x, -y][1:]]
        points = [cq.Vector(px, py, z * 1000) for px, py in points]
        skin = cq.Edge.makeSpline(points)
        wires.append(cq.Wire.assembleEdges([skin, cq.Edge.makeLine(points[-1], points[0])]))
    half = cq.Solid.makeLoft(wires)
    return half.fuse(half.mirror("XY")).clean()


def write_step(hull, path):
    """STEP file in millimetres. Needs the `cad` extra."""
    hull_solid(hull).exportStep(str(path))
