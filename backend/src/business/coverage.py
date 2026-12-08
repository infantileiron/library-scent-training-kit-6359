import numpy as np

from .odormap import distances


class Coverage:
    def __init__(self, reference, training, holdout, holdout_rows):
        self.reference = reference
        self.training = training
        self.accords = sorted({row["accord"] for row in training})
        self.gates = {}
        for accord in self.accords:
            relevant = holdout[[row["accord"] == accord for row in holdout_rows]]
            index = self.indices(accord)
            nearest = distances(relevant, reference[index]).min(axis=1)
            self.gates[accord] = max(0.05, float(np.quantile(nearest, 0.95)))

    def indices(self, accord):
        return [index for index, row in enumerate(self.training) if row["accord"] == accord]

    def assess(self, row, vector):
        accord = row["accord"]
        if accord not in self.gates:
            return {
                "support": "未有该香型参考",
                "reference_bottle": None,
                "reference_distance": None,
                "coverage_limit": None,
            }
        index = self.indices(accord)
        nearest = distances(vector[None, :], self.reference[index])[0]
        position = int(np.argmin(nearest))
        distance = float(nearest[position])
        return {
            "support": "受支持" if distance <= self.gates[accord] else "盲评超出参考范围",
            "reference_bottle": self.training[index[position]]["case_id"],
            "reference_distance": round(distance, 5),
            "coverage_limit": round(self.gates[accord], 5),
        }
