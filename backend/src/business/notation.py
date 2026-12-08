from collections import defaultdict

import numpy as np


DIMENSIONS = ("fresh", "green", "floral", "woody", "spice", "sweet")


def matrix(rows):
    measurements = np.asarray([[row[dimension] for dimension in DIMENSIONS] for row in rows], dtype=float)
    if not np.isfinite(measurements).all() or (measurements < 0).any() or (measurements > 10).any():
        raise ValueError("盲评量表的六个维度必须为 0–10 分")
    return measurements


def reference_split(history):
    by_accord = defaultdict(list)
    for row in history:
        by_accord[row["accord"]].append(row)
    if len(by_accord) < 2 or any(len(group) < 10 for group in by_accord.values()):
        raise ValueError("参考至少含两个香型，各香型至少 10 瓶盲评")
    training, holdout = [], []
    for accord, rows in sorted(by_accord.items()):
        for index, row in enumerate(sorted(rows, key=lambda row: row["case_id"])):
            target = holdout if index % 5 == 0 else training
            target.append(row)
    return training, holdout


def kit_options(options):
    unexpected = options.keys() - {"kit_slots"}
    if unexpected:
        raise ValueError("未知配样参数：" + ", ".join(sorted(unexpected)))
    slots = options.get("kit_slots", 4)
    if type(slots) is not int or not 1 <= slots <= 12:
        raise ValueError("样盒瓶位应为 1–12 的整数")
    return slots
