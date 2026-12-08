import numpy as np


def create_letter_o(segments: int = 32):
    vertices = []
    edges = []

    for depth in (-0.35, 0.35):
        for radius_x, radius_z in ((1.5, 2.0), (0.95, 1.4)):
            start = len(vertices)
            for i in range(segments):
                angle = 2 * np.pi * i / segments
                vertices.append((radius_x * np.cos(angle), depth, radius_z * np.sin(angle)))
                edges.append((start + i, start + (i + 1) % segments))

    for i in range(segments):
        edges.append((i, segments + i))
        edges.append((2 * segments + i, 3 * segments + i))
        edges.append((i, 2 * segments + i))
        edges.append((segments + i, 3 * segments + i))

    return np.array(vertices), np.array(edges)
