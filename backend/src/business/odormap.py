import numpy as np


MAX_LANDMARKS = 192


def distances(a, b):
    a_squared = np.einsum("ij,ij->i", a, a)[:, None]
    b_squared = np.einsum("ij,ij->i", b, b)[None, :]
    squared = a_squared + b_squared - 2 * (a @ b.T)
    return np.sqrt(np.maximum(squared, 0), out=squared)


class OdorMap:
    def __init__(self, reference):
        if len(reference) < 2:
            raise ValueError("独立参考香液不足，无法建立二维香型地图")
        self.center = reference.mean(axis=0)
        self.scale = reference.std(axis=0)
        self.scale[self.scale < 1e-9] = 1.0
        self.reference = self.standardize(reference)
        index = np.linspace(0, len(reference) - 1, min(MAX_LANDMARKS, len(reference)), dtype=int)
        self.landmarks = self.reference[index]
        squared = np.square(distances(self.landmarks, self.landmarks))
        np.fill_diagonal(squared, 0.0)
        self.column_mean = squared.mean(axis=0)
        self.overall_mean = squared.mean()
        gram = -0.5 * (squared - self.column_mean[None, :] - self.column_mean[:, None] + self.overall_mean)
        values, vectors = np.linalg.eigh(gram)
        if values[-2] < 1e-9:
            raise ValueError("参考瓶的盲评变化不足，无法建立二维香型地图")
        basis = vectors[:, -2:][:, ::-1]
        for column in range(2):
            anchor = np.argmax(np.abs(basis[:, column]))
            if basis[anchor, column] < 0:
                basis[:, column] *= -1
        self.projector = basis / np.sqrt(values[-2:][::-1])
        self.coordinates = gram @ self.projector

    def standardize(self, observations):
        return (observations - self.center) / self.scale

    def project(self, observations):
        squared = np.square(distances(observations, self.landmarks))
        inner = -0.5 * (squared - squared.mean(axis=1, keepdims=True) - self.column_mean + self.overall_mean)
        return inner @ self.projector

    def holdout_stress(self, observations):
        actual = distances(observations, self.landmarks)
        projected = distances(self.project(observations), self.coordinates)
        norm = np.linalg.norm(actual)
        if norm == 0:
            return 0.0
        return float(np.linalg.norm(actual - projected) / norm)
