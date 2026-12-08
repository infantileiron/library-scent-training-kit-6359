import numpy as np

from .odormap import distances


# A coverage gate needs at least this many independent holdout liquids of the
# same accord; duplicate decants of one liquid count once.
MIN_HOLDOUT_LIQUIDS = 5
BLOCK = 256


def blocked_nearest(query, reference):
    nearest = np.full(len(query), np.inf)
    position = np.zeros(len(query), dtype=int)
    for start in range(0, len(query), BLOCK):
        block = distances(query[start:start + BLOCK], reference)
        nearest[start:start + BLOCK] = block.min(axis=1)
        position[start:start + BLOCK] = block.argmin(axis=1)
    return nearest, position


class Coverage:
    def __init__(self, reference, training, holdout, holdout_rows):
        self.reference = reference
        self.training = training
        self.accords = sorted({row["accord"] for row in training})
        self.holdout_accords = {row["accord"] for row in holdout_rows}
        self.evidence = {}
        self.gates = {}
        for accord in self.accords:
            mask = np.array([row["accord"] == accord for row in holdout_rows])
            liquids = int(mask.sum())
            self.evidence[accord] = liquids
            if liquids < MIN_HOLDOUT_LIQUIDS:
                continue
            relevant = holdout[mask]
            nearest, _ = blocked_nearest(relevant, reference[self.indices(accord)])
            self.gates[accord] = max(0.05, float(np.quantile(nearest, 0.95)))

    def indices(self, accord):
        return [index for index, row in enumerate(self.training) if row["accord"] == accord]

    def assess_many(self, rows, vectors):
        results = [None] * len(rows)
        for accord in sorted({row["accord"] for row in rows}):
            positions = [index for index, row in enumerate(rows) if row["accord"] == accord]
            if accord not in self.accords:
                support = "同组证据不足" if accord in self.holdout_accords else "未有该香型参考"
                for index in positions:
                    results[index] = {
                        "support": support,
                        "reference_bottle": None,
                        "reference_distance": None,
                        "coverage_limit": None,
                    }
                continue
            nearest, position = blocked_nearest(vectors[positions], self.reference[self.indices(accord)])
            gate = self.gates.get(accord)
            training_index = self.indices(accord)
            for offset, index in enumerate(positions):
                distance = float(nearest[offset])
                if gate is None:
                    support = "同组证据不足"
                else:
                    support = "受支持" if distance <= gate else "盲评超出参考范围"
                results[index] = {
                    "support": support,
                    "reference_bottle": self.training[training_index[position[offset]]]["case_id"],
                    "reference_distance": round(distance, 5),
                    "coverage_limit": None if gate is None else round(gate, 5),
                }
        return results

    def assess(self, row, vector):
        return self.assess_many([row], vector[None, :])[0]
