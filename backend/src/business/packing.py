from collections import defaultdict

import numpy as np

from .odormap import distances


BLOCK = 256


def medoid(coordinates):
    """Index of the point with the smallest summed distance to its peers."""
    totals = np.zeros(len(coordinates))
    for start in range(0, len(coordinates), BLOCK):
        block = distances(coordinates[start:start + BLOCK], coordinates)
        totals[start:start + BLOCK] = block.sum(axis=1)
    return int(np.argmin(totals))


def select(items, coordinates, slots, keys):
    supported = [index for index, item in enumerate(items) if item["support"] == "受支持"]
    if not supported:
        return []
    # Decants of one liquid share a single candidacy: the group may fill at
    # most one bottle slot, represented by its best-ranked bottle.
    groups = {}
    for index in supported:
        key = keys[index]
        current = groups.get(key)
        if current is None or (items[index]["reference_distance"], items[index]["case_id"]) < (
                items[current]["reference_distance"], items[current]["case_id"]):
            groups[key] = index
    pool = sorted(groups.values(), key=lambda index: items[index]["case_id"])
    points = coordinates[pool]
    reference_distance = np.array([items[index]["reference_distance"] for index in pool])
    case_rank = np.arange(len(pool))  # pool is already sorted by case_id

    by_accord = defaultdict(list)
    for position, index in enumerate(pool):
        by_accord[items[index]["accord"]].append(position)
    representatives = {}
    for accord, positions in by_accord.items():
        sub = np.array(positions)
        representatives[accord] = sub[medoid(points[sub])]

    chosen = [min(representatives.values(),
                  key=lambda position: (reference_distance[position], items[pool[position]]["case_id"]))]
    nearest = np.full(len(pool), np.inf)
    selected = np.zeros(len(pool), dtype=bool)
    while len(chosen) < min(slots, len(pool)):
        nearest = np.minimum(nearest, distances(points, points[[chosen[-1]]]).ravel())
        selected[chosen[-1]] = True
        covered = {items[pool[position]]["accord"] for position in chosen}
        uncovered = [position for accord, position in representatives.items() if accord not in covered]
        if uncovered:
            # Keep the kit spread across accords before filling within one.
            pick = min(uncovered, key=lambda position: (
                -nearest[position], reference_distance[position], items[pool[position]]["case_id"]))
        else:
            order = np.lexsort((case_rank, reference_distance, -nearest))
            pick = next(position for position in order if not selected[position])
        chosen.append(int(pick))
    return [items[pool[position]] for position in chosen]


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
