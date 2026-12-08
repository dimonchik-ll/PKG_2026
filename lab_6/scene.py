import numpy as np
from matplotlib.figure import Figure
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Line3DCollection


def draw_scene(vertices: np.ndarray, edges: np.ndarray, elevation: int, azimuth: int):
    figure = Figure(figsize=(8, 5), facecolor="#f5f8fa", layout="constrained")
    axes = figure.add_subplot(projection="3d", facecolor="#f5f8fa")
    axes.add_collection3d(Line3DCollection(vertices[edges], colors="#116b72", linewidths=1.2))

    radius = max(3, np.ceil(np.max(np.abs(vertices)) * 1.15))
    axes.plot([-radius, radius], [0, 0], [0, 0], color="#ad524a", linewidth=1)
    axes.plot([0, 0], [-radius, radius], [0, 0], color="#42885c", linewidth=1)
    axes.plot([0, 0], [0, 0], [-radius, radius], color="#526fb2", linewidth=1)
    axes.set(xlim=(-radius, radius), ylim=(-radius, radius), zlim=(-radius, radius),
             xlabel="X", ylabel="Y", zlabel="Z")
    axes.set_box_aspect((1, 1, 1), zoom=0.93)
    axes.view_init(elev=elevation, azim=azimuth)
    return figure


def draw_projection(vertices: np.ndarray, edges: np.ndarray, plane: str):
    coordinates = {"Oxy": (0, 1), "Oxz": (0, 2), "Oyz": (1, 2)}
    horizontal, vertical = coordinates[plane]
    projected = vertices[:, [horizontal, vertical]]
    radius = max(3, np.ceil(np.max(np.abs(vertices)) * 1.15))

    figure = Figure(figsize=(4, 4), layout="constrained")
    axes = figure.add_subplot()
    axes.set_axisbelow(True)
    axes.grid(color="#e0e6ea")
    axes.axhline(0, color="#819097", linewidth=1)
    axes.axvline(0, color="#819097", linewidth=1)
    axes.add_collection(LineCollection(projected[edges], colors="#116b72", linewidths=1.2, zorder=3))
    axes.set(xlim=(-radius, radius), ylim=(-radius, radius), aspect="equal",
             xlabel="XYZ"[horizontal], ylabel="XYZ"[vertical], title=plane)
    return figure
