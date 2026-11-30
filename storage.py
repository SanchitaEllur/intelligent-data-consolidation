"""Local SQLite workspace. Serialized writes use optimistic version checks."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from io import BytesIO
from threading import RLock

import pandas as pd

from access import Principal
from records import fingerprint

SCHEMA = """
CREATE TABLE IF NOT EXISTS datasets (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, csv BLOB NOT NULL,
 method TEXT DEFAULT 'ML', low REAL DEFAULT 0.50, high REAL DEFAULT 0.95,
 revision INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit (
 seq INTEGER PRIMARY KEY, dataset TEXT NOT NULL REFERENCES datasets(id),
 at TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), action TEXT NOT NULL,
 a TEXT DEFAULT '', b TEXT DEFAULT '', reason TEXT DEFAULT '');
"""


class PublicWorkspace:
    """One in-memory database owned by one Streamlit session."""

    def __init__(self):
        self.lock = RLock()
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.key = seed_reference(self)


@contextmanager
def connection(path):
    if isinstance(path, PublicWorkspace):
        with path.lock, path.db:
            yield path.db
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        yield db
        db.commit()
    finally:
        db.close()


def register(path, frame, name, *, user: Principal):
    user.require({"admin","steward"})
    if isinstance(path, PublicWorkspace):
        raise PermissionError("Public workspaces contain generated data only.")
    from matching import validate_workload
    validate_workload(frame)
    return _register(path, frame, name, user.identity)


def seed_reference(path):
    from records import generate
    return _register(path, generate()[0], "Reference portfolio", "system:reference")


def _register(path, frame, name, actor):
    key = fingerprint(frame)
    with connection(path) as db:
        db.executescript(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        if "actor" not in {row["name"] for row in db.execute("PRAGMA table_info(audit)")}:
            db.execute("ALTER TABLE audit ADD COLUMN actor TEXT NOT NULL DEFAULT 'legacy:unknown'")
        db.execute("CREATE INDEX IF NOT EXISTS audit_dataset_seq ON audit(dataset,seq)")
        for operation in ("DELETE", "UPDATE"):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS audit_no_{operation} BEFORE {operation} ON audit
                           BEGIN SELECT RAISE(ABORT,'Audit events are append-only'); END""")
        added = db.execute("INSERT OR IGNORE INTO datasets(id,name,csv) VALUES(?,?,?)",
                           (key, name, frame.to_csv(index=False).encode())).rowcount
        if added:
            log(db, key, actor, "Import", reason=f"{len(frame)} source records")
    return key


def datasets(path):
    with connection(path) as db:
        return dict(db.execute("SELECT id,name FROM datasets ORDER BY rowid"))


def data(path, key):
    with connection(path) as db:
        blob = db.execute("SELECT csv FROM datasets WHERE id=?", (key,)).fetchone()[0]
        # Stored snapshots were validated at ingestion, including under earlier limits.
        return pd.read_csv(BytesIO(blob), dtype=str, keep_default_na=False)


def log(db, key, actor, action, a="", b="", reason=""):
    db.execute("INSERT INTO audit(dataset,actor,action,a,b,reason) VALUES(?,?,?,?,?,?)", (key, actor, action, a, b, reason))


def snapshot(db, key):
    config = dict(db.execute("SELECT method,low,high,revision FROM datasets WHERE id=?", (key,)).fetchone())
    events = [dict(r) for r in db.execute("SELECT seq,at,actor,action,a,b,reason FROM audit WHERE dataset=? ORDER BY seq", (key,))]
    decisions = {(e["a"], e["b"]): e["action"] for e in events
                 if e["action"] in {"Approve", "Reject", "Override"}}
    return config, decisions, events


def read(path, key):
    with connection(path) as db:
        db.execute("BEGIN")
        return snapshot(db, key)


def log_advice(path, key, revision, user, pair, answer):
    roles = {"public_demo"} if isinstance(path, PublicWorkspace) else {"admin", "steward", "viewer"}
    user.require(roles)
    with connection(path) as db:
        db.execute("BEGIN IMMEDIATE")
        actual = db.execute("SELECT revision FROM datasets WHERE id=?", (key,)).fetchone()[0]
        if actual != revision:
            raise ValueError("The matching policy or decisions changed. Refresh and request advice again.")
        details = {k: answer[k] for k in ("recommendation", "evidence", "protected", "status", "model", "prompt")}
        details["values"] = {k: answer["values"][k] for k in answer["evidence"]}
        log(db, key, user.identity, "AI advice", *pair, reason=json.dumps(dict(details, revision=revision)))


def change(path, key, revision, *, user: Principal, settings=None, pair=None, action=None, reason="", frame=None, scored=None):
    roles = {"admin"} if settings is not None else {"admin", "steward"}
    user.require({"public_demo"} if isinstance(path, PublicWorkspace) else roles)
    if len(reason) > 1000:
        raise ValueError("Limit decision reasons to 1,000 characters.")
    from master import resolve
    with connection(path) as db:
        db.execute("BEGIN IMMEDIATE")
        cfg, decisions, _ = snapshot(db, key)
        if revision != cfg["revision"]:
            raise ValueError("Another change was saved. Refresh and try again.")
        if settings is not None:
            method, low, high = settings
            if method not in ("ML", "Fuzzy", "Deterministic") or not 0 < low < high <= 1:
                raise ValueError("Use thresholds with 0 < review < automatic ≤ 1.")
            db.execute("UPDATE datasets SET method=?,low=?,high=? WHERE id=?", (*settings, key))
            log(db, key, user.identity, "Policy", reason=f"{method}, review {low:.2f}, automatic {high:.2f}")
        else:
            a, b = sorted(pair)
            if action not in ("Approve", "Reject", "Override") or (action == "Override" and not reason.strip()):
                raise ValueError("Select a valid action and give a reason for an override.")
            row = scored.loc[scored.a.eq(a) & scored.b.eq(b)]
            if row.empty:
                raise ValueError("Unknown candidate.")
            if decisions.get((a, b)) == "Reject" and action != "Reject":
                raise ValueError("A rejected pair cannot be merged.")
            if action == "Approve" and row.iloc[0][cfg["method"]] < cfg["low"]:
                raise ValueError("A below-threshold match needs an override reason.")
            decisions[a, b] = action
            resolve(frame, scored, decisions, cfg["method"], cfg["low"], cfg["high"])
            log(db, key, user.identity, action, a, b, reason.strip())
        db.execute("UPDATE datasets SET revision=revision+1 WHERE id=?", (key,))
