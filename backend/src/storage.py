import json

from sqlalchemy import MetaData, create_engine, text

from src.keys import options_key, structure_key
from src.settings import DATABASE_URL

metadata = MetaData()
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={"connect_timeout": 5})


def migrate(conn):
    """Bring databases created before plan deduplication up to date."""
    conn.execute(text("ALTER TABLE runs ADD COLUMN IF NOT EXISTS options_key VARCHAR(64)"))
    conn.execute(text("ALTER TABLE datasets ADD COLUMN IF NOT EXISTS structure VARCHAR(64)"))
    pending = conn.execute(text("SELECT id, dataset_id, options FROM runs WHERE options_key IS NULL")).mappings()
    groups = {}
    for row in pending:
        groups.setdefault((row["dataset_id"], options_key(row["options"])), []).append(row["id"])
    for (dataset_id, key), ids in groups.items():
        # Only unique plans are backfilled; legacy duplicates keep a NULL key.
        if len(ids) == 1:
            conn.execute(text("UPDATE runs SET options_key = :key WHERE id = :id"), {"key": key, "id": ids[0]})
    pending = conn.execute(text("SELECT id, payload FROM datasets WHERE structure IS NULL")).mappings()
    for row in pending:
        conn.execute(text("UPDATE datasets SET structure = :key WHERE id = :id"),
                     {"key": structure_key(json.loads(row["payload"])), "id": row["id"]})
    conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_runs_dataset_options "
                      "ON runs (dataset_id, options_key)"))
    conn.execute(text("CREATE INDEX IF NOT EXISTS ix_datasets_structure ON datasets (structure)"))


def initialize():
    # The transaction lock makes schema creation safe during concurrent API restarts.
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(1373212001)"))
        metadata.create_all(conn)
        migrate(conn)


def ping():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
