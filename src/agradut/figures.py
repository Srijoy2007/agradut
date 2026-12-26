"""Figures for the README, modelled on the paper. Needs the `figures` extra.

python -m agradut.figures docs/images                      geometry and 3D renders
python -m agradut.figures docs/images --case CASE_FOLDER   adds mesh and pressure from OpenFOAM
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv

from . import config as cfg
from .geometry import Hull
from .report import BLUE, GREY

pv.OFF_SCREEN = True
INK = "#222222"
SIDE, TOP, FRONT = (0, 0, 1), (0, 1, 0), (-1, 0, 0)


def surface(hull):
    vertices, faces = hull.mesh()
    return pv.PolyData.from_regular_faces(vertices, faces)


def tube(hull):
    """The sealed tube, centred in the space the geometry rule finds."""
    return pv.Cylinder(center=(sum(hull.tube_space()) / 2, 0, 0), direction=(1, 0, 0),
                       radius=cfg.TUBE_DIAMETER / 2, height=cfg.TUBE_LENGTH, resolution=80)


def shot(items, direction, up, size, zoom=1.0, parallel=True):
    """Render (mesh, options) pairs and return the cropped image."""
    plotter = pv.Plotter(off_screen=True, window_size=size, lighting="three lights")
    plotter.set_background("white")
    for mesh, options in items:
        plotter.add_mesh(mesh, **options)
    if parallel:
        plotter.enable_parallel_projection()
    plotter.view_vector(direction, up)
    plotter.camera.zoom(zoom)
    plotter.enable_anti_aliasing("ssaa")
    image = plotter.screenshot(return_img=True)
    plotter.close()
    inked = (image < 250).any(2)
    rows, columns = np.flatnonzero(inked.any(1)), np.flatnonzero(inked.any(0))
    return image[max(rows[0] - 15, 0) : rows[-1] + 15, max(columns[0] - 15, 0) : columns[-1] + 15]


def save_image(image, path):
    plt.imsave(path, image)


def draw_hero(hull, path):
    paint = {"color": "#5b9be3", "smooth_shading": True, "split_sharp_edges": True, "specular": 0.3}
    save_image(shot([(surface(hull), paint)], (-1.0, 0.75, 0.9), (0, 1, 0), (1600, 1000)), path)


def draw_views(hull, path):
    body = surface(hull)
    paint = {"color": "#b9c2cc", "smooth_shading": True, "split_sharp_edges": True}
    glass = {**paint, "color": "#5b9be3", "opacity": 0.3}
    panels = [
        ("Top", shot([(body, paint)], TOP, (-1, 0, 0), (1400, 1000))),
        ("Electronics tube inside", shot(
            [(body, glass), (tube(hull), {"color": "#e08a3c"})], (-1, 0.9, 0.8), (0, 1, 0), (1400, 1000)
        )),
        ("Front", shot([(body, paint)], FRONT, (0, 1, 0), (1400, 600))),
        ("Side", shot([(body, paint)], SIDE, (0, 1, 0), (1400, 600))),
    ]
    figure, axes = plt.subplots(2, 2, figsize=(11, 7), height_ratios=[2.2, 1])
    for axis, (title, image) in zip(axes.flat, panels):
        axis.imshow(image)
        axis.set_title(title, loc="left", fontsize=11)
        axis.axis("off")
    _save(figure, path)


def draw_planform(hull, path):
    """Counterpart of Figure 2 in the paper."""
    b, c = hull.half_span * 100, hull.length * 100
    z = np.linspace(0, hull.half_span, 600)
    figure, axis = plt.subplots(figsize=(9, 6))
    for edge in (hull.leading_edge, hull.trailing_edge):
        axis.plot(z * 100, edge(z) * 100, color=BLUE, lw=2.5)
        axis.plot(-z * 100, edge(z) * 100, color=GREY, lw=1, ls="--")
    tip = [hull.leading_edge(hull.half_span) * 100, hull.trailing_edge(hull.half_span) * 100]
    axis.plot([b, b], tip, color=BLUE, lw=2.5)

    n1, n2 = hull.params[2] * b, hull.params[3] * b
    joint = hull.joint * 100
    for line, end in ((hull._front, 0), (hull._rear, c)):
        def wing(value, line=line):
            return (line[0] + line[1] * value / 100) * 100
        control = np.array([[0, end], [n1, end], [n2, wing(n2)], [joint, wing(joint)]])
        axis.plot(*control.T, color=INK, lw=0.9, marker="o", ms=5)
        axis.plot([0, n2], [wing(0), wing(n2)], color=GREY, lw=1, ls=":")
    axis.plot([0, 0], [-1, c + 1], color=INK, lw=0.8, ls="-.")

    def measure(start, end, label, offset, ha="center", va="center"):
        axis.annotate("", start, end, arrowprops={"arrowstyle": "<->", "color": INK, "lw": 0.9})
        middle = (np.array(start) + end) / 2 + offset
        axis.text(*middle, label, ha=ha, va=va, fontsize=10, color=INK)

    measure((0, -2), (n1, -2), "$z_1$", (0, -1.4))
    measure((0, 22.5), (n2, 22.5), "$z_2$", (0, -1.4))
    measure((0, 33.5), (joint, 33.5), "$z_3$", (0, -1.4))
    measure((0, tip[1] + 3), (b, tip[1] + 3), "half span $b_t$", (0, 1.6))
    measure((-22, 0), (-22, c), "$c_t$", (-1.6, 0))
    front, rear = hull._front[0] * 100, hull._rear[0] * 100
    measure((-3, 0), (-3, front), "$d$", (-1.4, 0))
    measure((-3, front), (-3, rear), "$c_{root}$", (-2.6, 0))
    measure((b + 1.5, tip[0]), (b + 1.5, tip[1]), "$c_{tip}$", (0.6, 0), ha="left")
    level = hull.leading_edge(0.27) * 100
    axis.plot([27, 37], [level, level], color=GREY, lw=0.9)
    axis.text(34.5, level + 1.7, r"sweep $\alpha$", fontsize=10, color=INK, ha="left")
    axis.set(aspect="equal", xlim=(-42, 48), ylim=(tip[1] + 7, -5))
    axis.axis("off")
    _save(figure, path)


def draw_thickness(hull, path):
    """Counterpart of Figure 3 in the paper."""
    z = np.linspace(0, hull.half_span, 400)
    ratio, share = hull.thickness_ratio(z), z / hull.half_span
    figure, axis = plt.subplots(figsize=(8, 3.6))
    axis.fill_between(share, ratio * hull.chord(z) * 1000, color="#c9cdd2")
    axis.set(xlabel="Fraction of half span", ylabel="Thickness (mm)", xlim=(0, 1), ylim=(0, None))
    other = axis.twinx()
    other.plot(share, ratio, color=BLUE, lw=2.2)
    other.set_ylim(0, 0.3)
    other.set_ylabel("Thickness / local length", color=BLUE)
    axis.text(0.06, 25, "thickness", color=INK)
    other.text(0.6, hull.t2 + 0.015, "relative thickness", color=BLUE)
    axis.spines["top"].set_visible(False)
    other.spines["top"].set_visible(False)
    _save(figure, path)


def read_case(case):
    marker = Path(case) / "view.foam"
    marker.touch()
    reader = pv.POpenFOAMReader(str(marker))
    reader.case_type = "reconstructed"
    reader.set_active_time_value(reader.time_values[-1])
    return reader.read()["boundary"]


def draw_mesh(case, path):
    """Counterpart of Figure 5 in the paper: the mesh on the symmetry plane."""
    plane = read_case(case)["symmetry"].extract_surface(algorithm="dataset_surface")
    figure, axes = plt.subplots(1, 2, figsize=(12, 5))
    corners = plane.points[:, :2] * 100
    faces, start = plane.faces, 0
    polygons = []
    while start < len(faces):
        polygons.append(corners[faces[start + 1 : start + 1 + faces[start]]])
        start += faces[start] + 1
    windows = [("Around the hull", (-15, 60), (-31, 31)), ("Wall layers at the nose", (-0.8, 4), (-2, 2))]
    for axis, (title, xlim, ylim) in zip(axes, windows):
        shown = [p for p in polygons if p[:, 0].max() > xlim[0] and p[:, 0].min() < xlim[1]
                 and p[:, 1].max() > ylim[0] and p[:, 1].min() < ylim[1]]
        axis.add_collection(matplotlib.collections.PolyCollection(
            shown, facecolor="none", edgecolor=INK, linewidth=0.25))
        axis.set(xlim=xlim, ylim=ylim, aspect="equal", xlabel="x (cm)", ylabel="y (cm)")
        axis.set_title(title, loc="left", fontsize=11)
    _save(figure, path)


def draw_pressure(case, path, speed=cfg.SPEED):
    """Counterpart of Figure 9 in the paper: pressure on the upper and lower skin."""
    half = read_case(case)["hull"].extract_surface(algorithm="dataset_surface")
    half["Cp"] = half.point_data["p"] / (0.5 * speed**2)
    whole = half.merge(half.reflect((0, 0, 1)))
    limits = (-0.8, 0.8)
    paint = {"scalars": "Cp", "cmap": "coolwarm", "clim": limits, "show_scalar_bar": False,
             "lighting": False}
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
    for axis, title, direction in zip(axes, ("Upper skin", "Lower skin"), (TOP, (0, -1, 0))):
        axis.imshow(shot([(whole, paint)], direction, (-1, 0, 0), (1400, 1000)))
        axis.set_title(title, loc="left", fontsize=11)
        axis.axis("off")
    scale = matplotlib.cm.ScalarMappable(matplotlib.colors.Normalize(*limits), "coolwarm")
    figure.colorbar(scale, ax=axes, shrink=0.75, extend="both", label="Pressure coefficient")
    figure.savefig(path, dpi=130)
    plt.close(figure)


def _save(figure, path):
    figure.tight_layout()
    figure.savefig(path, dpi=130)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description="Draw the README figures.")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--case", type=Path, help="solved OpenFOAM angle folder, such as a4_v1")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    hull = Hull(cfg.START)
    for name, draw in (("hull-3d", draw_hero), ("hull-views", draw_views),
                       ("planform", draw_planform), ("thickness", draw_thickness)):
        draw(hull, args.folder / f"{name}.png")
    if args.case:
        draw_mesh(args.case, args.folder / "mesh.png")
        draw_pressure(args.case, args.folder / "pressure.png")


if __name__ == "__main__":
    main()
