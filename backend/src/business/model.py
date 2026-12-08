from .coverage import Coverage
from .notation import kit_options, matrix, reference_split
from .odormap import OdorMap
from .packing import issue, select


def calculate(rows, options):
    slots = kit_options(options)
    candidates = sorted((row for row in rows if row["cohort"] == "candidate"), key=lambda row: row["case_id"])
    if not candidates:
        raise ValueError("配样工作单至少需要一瓶待配香样")
    history = [row for row in rows if row["cohort"] == "history"]
    training, holdout = reference_split(history)
    odor_map = OdorMap(matrix(training))
    holdout_matrix = odor_map.standardize(matrix(holdout))
    vectors = odor_map.standardize(matrix(candidates))
    coordinates = odor_map.project(vectors)
    coverage = Coverage(odor_map.reference, training, holdout_matrix, holdout)
    items = []
    for row, vector, coordinate in zip(candidates, vectors, coordinates):
        items.append({
            "case_id": row["case_id"], "accord": row["accord"],
            **coverage.assess(row, vector),
            "map_x": round(float(coordinate[0]), 5),
            "map_y": round(float(coordinate[1]), 5),
        })
    selected = select(items, coordinates, slots)
    covered = sorted({item["accord"] for item in selected})
    return {
        "metrics": {"reference_bottles": len(training), "holdout_bottles": len(holdout),
                    "map_landmarks": len(odor_map.landmarks), "holdout_stress": round(odor_map.holdout_stress(holdout_matrix), 6),
                    "kit_slots": slots, "filled_slots": len(selected),
                    "covered_accords": covered, "unfilled_reference_accords": sorted(set(coverage.accords) - set(covered)),
                    "blind_review_bottles": sum(item["support"] != "受支持" for item in items)},
        "items": issue(items, selected),
    }
