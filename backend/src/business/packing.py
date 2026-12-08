from collections import defaultdict

import numpy as np


def select(items, coordinates, slots):
    by_accord = defaultdict(list)
    index = {item["case_id"]: i for i, item in enumerate(items)}
    for item in items:
        if item["support"] == "受支持":
            by_accord[item["accord"]].append(item)
    if not by_accord:
        return []

    def distance(a, b):
        return float(np.linalg.norm(coordinates[index[a["case_id"]]] - coordinates[index[b["case_id"]]]))

    representatives = [min(group, key=lambda item: (sum(distance(item, peer) for peer in group), item["case_id"]))
                       for group in by_accord.values()]
    first = min(representatives, key=lambda item: (item["reference_distance"], item["case_id"]))
    selected = [first]
    eligible = [item for group in by_accord.values() for item in group]
    while len(selected) < min(slots, len(eligible)):
        covered_accords = {item["accord"] for item in selected}
        pool = [item for item in representatives if item["accord"] not in covered_accords]
        if not pool:
            pool = [item for item in eligible if item not in selected]
        selected.append(min(pool, key=lambda item: (-min(distance(item, prior) for prior in selected),
                                                       item["reference_distance"], item["case_id"])))
    return selected


def issue(items, selected):
    bottle_slots = {item["case_id"]: i for i, item in enumerate(selected, 1)}
    for item in items:
        slot = bottle_slots.get(item["case_id"])
        item["bottle_slot"] = slot
        if slot:
            item["action"] = "入盒贴签"
        elif item["support"] == "受支持":
            item["action"] = "留作替补"
        else:
            item["action"] = "补做盲评"
    return items
