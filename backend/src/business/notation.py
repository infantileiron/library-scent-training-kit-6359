from collections import defaultdict

import numpy as np


DIMENSIONS = ("fresh", "green", "floral", "woody", "spice", "sweet")


def matrix(rows):
    measurements = np.asarray([[row[dimension] for dimension in DIMENSIONS] for row in rows], dtype=float)
    if not np.isfinite(measurements).all() or (measurements < 0).any() or (measurements > 10).any():
        raise ValueError("盲评量表的六个维度必须为 0–10 分")
    return measurements


def liquid_key(row):
    """Identical decants share all six scores; merely similar liquids stay distinct."""
    return (row["accord"],) + tuple(row[dimension] for dimension in DIMENSIONS)


def distinct_liquids(rows):
    """One representative bottle (smallest case_id) per exact liquid group."""
    representatives = {}
    for row in rows:
        current = representatives.get(liquid_key(row))
        if current is None or row["case_id"] < current["case_id"]:
            representatives[liquid_key(row)] = row
    return sorted(representatives.values(), key=lambda row: row["case_id"])


def reference_split(history):
    by_accord = defaultdict(list)
    for row in history:
        by_accord[row["accord"]].append(row)
    if len(by_accord) < 2 or any(len(group) < 10 for group in by_accord.values()):
        raise ValueError("参考至少含两个香型，各香型至少 10 瓶盲评")
    training, holdout = [], []
    for accord in sorted(by_accord):
        groups = defaultdict(list)
        for row in by_accord[accord]:
            groups[liquid_key(row)].append(row)
        ordered = sorted(groups.values(), key=lambda group: min(row["case_id"] for row in group))
        # Decants of one liquid stay on the same side: a duplicate may not
        # act as reference and as independent validation at the same time.
        for index, group in enumerate(ordered):
            target = holdout if index % 5 == 0 else training
            target.extend(group)
    if not training:
        raise ValueError("参考瓶均为同一香液的重复分装，无法建立独立参考")
    return training, holdout


def kit_options(options):
    unexpected = options.keys() - {"kit_slots"}
    if unexpected:
        raise ValueError("未知配样参数：" + ", ".join(sorted(unexpected)))
    slots = options.get("kit_slots", 4)
    if type(slots) is not int or not 1 <= slots <= 12:
        raise ValueError("样盒瓶位应为 1–12 的整数")
    return slots
