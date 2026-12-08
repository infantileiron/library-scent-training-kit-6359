from .coverage import Coverage
from .notation import distinct_liquids, kit_options, liquid_key, matrix, reference_split
from .odormap import OdorMap
from .packing import issue, select


def calculate(rows, options):
    slots = kit_options(options)
    candidates = sorted((row for row in rows if row["cohort"] == "candidate"), key=lambda row: row["case_id"])
    if not candidates:
        raise ValueError("配样工作单至少需要一瓶待配香样")
    history = [row for row in rows if row["cohort"] == "history"]
    training, holdout = reference_split(history)
    # Reference, stress, and gates are computed on distinct liquids: renumbered
    # decants of one liquid must not double-count as independent evidence.
    training_liquids = distinct_liquids(training)
    holdout_liquids = distinct_liquids(holdout)
    odor_map = OdorMap(matrix(training_liquids))
    holdout_matrix = odor_map.standardize(matrix(holdout_liquids))
    vectors = odor_map.standardize(matrix(candidates))
    coordinates = odor_map.project(vectors)
    coverage = Coverage(odor_map.reference, training_liquids, holdout_matrix, holdout_liquids)
    assessments = coverage.assess_many(candidates, vectors)
    items = []
    for row, coordinate, assessment in zip(candidates, coordinates, assessments):
        items.append({
            "case_id": row["case_id"], "accord": row["accord"],
            **assessment,
            "map_x": round(float(coordinate[0]), 5),
            "map_y": round(float(coordinate[1]), 5),
        })
    keys = [liquid_key(row) for row in candidates]
    selected = select(items, coordinates, slots, keys)
    covered = sorted({item["accord"] for item in selected})
    insufficient = sorted(accord for accord in coverage.accords if accord not in coverage.gates)
    return {
        "metrics": {"reference_bottles": len(training), "holdout_bottles": len(holdout),
                    "reference_liquids": len(training_liquids), "holdout_liquids": len(holdout_liquids),
                    "map_landmarks": len(odor_map.landmarks), "holdout_stress": round(odor_map.holdout_stress(holdout_matrix), 6),
                    "kit_slots": slots, "filled_slots": len(selected),
                    "covered_accords": covered, "unfilled_reference_accords": sorted(set(coverage.accords) - set(covered)),
                    "insufficient_evidence_accords": insufficient,
                    "blind_review_bottles": sum(item["support"] != "受支持" for item in items)},
        "items": issue(items, selected),
    }
