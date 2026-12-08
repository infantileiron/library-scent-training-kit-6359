import json
from hashlib import sha256


def options_key(options):
    canonical = json.dumps(options, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def structure_key(rows):
    """Fingerprint of everything except the six scores; invariant under unit conversion."""
    canonical = json.dumps(
        sorted((row["case_id"], row["cohort"], row["accord"]) for row in rows),
        separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()
