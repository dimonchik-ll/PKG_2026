import numpy as np


def translation_matrix(dx: float, dy: float, dz: float):
    matrix = np.eye(4)
    matrix[:3, 3] = [dx, dy, dz]
    return matrix


def scaling_matrix(sx: float, sy: float, sz: float):
    return np.diag([sx, sy, sz, 1.0])


def rotation_matrix(point: np.ndarray, direction: np.ndarray, angle: float):
    length = np.linalg.norm(direction)
    if length == 0:
        raise ValueError("Укажите хотя бы одну ненулевую координату направления оси.")

    x, y, z = direction / length
    radians = np.radians(angle)
    cosine = np.cos(radians)
    sine = np.sin(radians)
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    rotation = np.eye(4)
    rotation[:3, :3] = cosine * np.eye(3) + (1 - cosine) * np.outer([x, y, z], [x, y, z]) + sine * skew

    return translation_matrix(*point) @ rotation @ translation_matrix(*(-point))


def transform_vertices(vertices: np.ndarray, matrix: np.ndarray):
    coordinates = np.column_stack((vertices, np.ones(len(vertices))))
    transformed = coordinates @ matrix.T
    return transformed[:, :3]
