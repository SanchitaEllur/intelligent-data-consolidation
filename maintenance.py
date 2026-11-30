"""Copy and verify an Intelligent Data Consolidation database using SQLite's online backup API."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile


def verify(db):
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Database integrity check failed.")
    db.execute("SELECT id,name,csv,method,low,high,revision FROM datasets LIMIT 0")
    db.execute("SELECT seq,dataset,at,action,a,b,reason FROM audit LIMIT 0")


def snapshot(source, destination):
    source, destination = Path(source).resolve(strict=True), Path(destination).resolve()
    if destination.exists():
        raise FileExistsError(f"Choose a new destination: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, suffix=".sqlite", delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(staged)) as dst:
                src.backup(dst)
                verify(dst)
        if os.name == "nt":
            # Windows rename is atomic and refuses an existing destination.
            os.rename(staged, destination)
        else:
            os.link(staged, destination)
    finally:
        staged.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["backup", "restore"])
    parser.add_argument("source", type=Path)
    parser.add_argument("new_destination", type=Path)
    args = parser.parse_args()
    snapshot(args.source, args.new_destination)
    print(f"Verified {args.operation} at {args.new_destination}")
