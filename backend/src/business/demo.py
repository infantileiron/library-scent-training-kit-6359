from random import Random

from .notation import DIMENSIONS


CENTERS = {
    "柑橘": (8.1, 6.6, 2.5, 1.7, 2.0, 3.1),
    "花香": (3.3, 2.7, 8.5, 1.9, 1.6, 6.6),
    "木香": (2.2, 4.3, 2.2, 8.2, 5.9, 2.7),
}


def rows():
    random = Random(21491)
    result = []
    for code, (accord, center) in zip("CFW", CENTERS.items()):
        for index in range(32):
            lift = random.gauss(0, 0.52)
            values = [round(baseline + lift * (1 if j % 2 == 0 else -1) + random.gauss(0, 0.19), 2)
                      for j, baseline in enumerate(center)]
            result.append({"case_id": f"SR-{code}-{index:02}", "cohort": "history",
                           "accord": accord, **dict(zip(DIMENSIONS, values))})
        for index, offset in enumerate((0.0, 0.012, 0.18, 0.32), 1):
            result.append({"case_id": f"SR-{code}-V{index}", "cohort": "candidate", "accord": accord,
                           **dict(zip(DIMENSIONS, (v + offset for v in center)))})
    result.extend([
        {"case_id": "SR-W-OD", "cohort": "candidate", "accord": "木香",
         **dict(zip(DIMENSIONS, (8.7, 8.1, 8.4, 7.8, 8.2, 8.5)))},
        {"case_id": "SR-NEW-01", "cohort": "candidate", "accord": "松柏",
         **dict(zip(DIMENSIONS, (3.9, 6.6, 1.3, 7.0, 4.0, 3.6)))},
    ])
    return result
