import json
import math
from hashlib import sha256
from uuid import uuid4

from sqlalchemy import Column, DateTime, Integer, String, Table, Text, func, select, text
from sqlalchemy.dialects.postgresql import insert

from src.audit import record
from src.business.notation import DIMENSIONS
from src.keys import structure_key
from src.storage import metadata

datasets = Table(
    "datasets", metadata,
    Column("id", String(32), primary_key=True),
    Column("name", String(150), nullable=False),
    Column("checksum", String(64), unique=True, nullable=False),
    Column("structure", String(64)),
    Column("size", Integer, nullable=False),
    Column("payload", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)
SUMMARY = [datasets.c[key] for key in ("id", "name", "checksum", "size", "created_at")]


def unit_factor(reference_rows, candidate_rows):
    """Global scale s with candidate ≈ s·reference, or None if the sheets differ
    by more than a unit conversion. Scores rounded to two decimals are allowed."""
    reference = sorted(reference_rows, key=lambda row: row["case_id"])
    candidate = sorted(candidate_rows, key=lambda row: row["case_id"])
    if len(reference) != len(candidate):
        return None
    sum_reference = sum_candidate = 0.0
    for old, new in zip(reference, candidate):
        if any(old[key] != new[key] for key in ("case_id", "cohort", "accord")):
            return None
        for dimension in DIMENSIONS:
            sum_reference += old[dimension]
            sum_candidate += new[dimension]
    if sum_reference <= 0 or sum_candidate <= 0:
        return None
    factor = sum_candidate / sum_reference
    if not math.isfinite(factor) or factor <= 0:
        return None
    for old, new in zip(reference, candidate):
        for dimension in DIMENSIONS:
            expected = factor * old[dimension]
            if abs(new[dimension] - expected) > 0.0051 + 1e-9 * abs(expected):
                return None
    return factor


def save_dataset(conn, name, rows, actor):
    payload = json.dumps(sorted(rows, key=lambda row: row["case_id"]), ensure_ascii=False,
                         sort_keys=True, separators=(",", ":"), allow_nan=False)
    checksum = sha256(payload.encode("utf-8")).hexdigest()
    existing = conn.execute(select(*SUMMARY).where(datasets.c.checksum == checksum)).mappings().one_or_none()
    if existing is not None:
        return dict(existing), False, "exact"
    structure = structure_key(rows)
    # Serialize equivalent imports so a rescaled sheet cannot fork the dataset.
    conn.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 49))"), {"key": structure})
    peers = conn.execute(select(*SUMMARY, datasets.c.payload)
                         .where(datasets.c.structure == structure)).mappings()
    for peer in peers:
        if unit_factor(json.loads(peer["payload"]), rows) is not None:
            return {key: peer[key] for key in peer.keys() if key != "payload"}, False, "unit_conversion"
    query = (
        insert(datasets).values(id=uuid4().hex, name=name, checksum=checksum, structure=structure,
                                size=len(rows), payload=payload)
        .on_conflict_do_nothing(index_elements=[datasets.c.checksum]).returning(*SUMMARY)
    )
    inserted = conn.execute(query).mappings().one_or_none()
    if inserted is not None:
        record(conn, actor, "dataset_imported", inserted["id"])
        return dict(inserted), True, "created"
    existing = conn.execute(select(*SUMMARY).where(datasets.c.checksum == checksum)).mappings().one()
    return dict(existing), False, "exact"


def list_datasets(conn, limit, offset):
    query = select(*SUMMARY).order_by(datasets.c.created_at.desc(), datasets.c.id).limit(limit).offset(offset)
    return [dict(row) for row in conn.execute(query).mappings()]


def read_dataset(conn, dataset_id):
    row = conn.execute(select(datasets).where(datasets.c.id == dataset_id)).mappings().one_or_none()
    if row is None:
        return None
    return [*json.loads(row["payload"])]
