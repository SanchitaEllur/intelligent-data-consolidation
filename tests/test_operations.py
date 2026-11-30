import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import storage
from access import Principal, authorize
from maintenance import snapshot
from records import generate, read_csv, spreadsheet_csv

ADMIN = Principal("issuer#owner", "admin")
STEWARD = Principal("issuer#reviewer", "steward")
VIEWER = Principal("issuer#reader", "viewer")


def test_oidc_policy():
    claims = dict(sub="immutable", iss="https://issuer", exp=time.time()+100)
    assert authorize(claims, claims["iss"], {"immutable":"steward"}).role == "steward"
    for changed, roles in [({"iss":"wrong"},{"immutable":"admin"}), ({"exp":0},{"immutable":"admin"}),
                           ({"exp":None},{"immutable":"admin"}), ({},{}), ({},{"immutable":"other"})]:
        with pytest.raises(PermissionError):
            authorize({**claims, **changed},"https://issuer",roles)


def test_production_fails_closed(tmp_path,monkeypatch):
    db = tmp_path/"never.sqlite"
    monkeypatch.setenv("ENTITY360_MODE","production")
    monkeypatch.setenv("ENTITY360_DB",str(db))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py")).run()
    assert not app.exception and app.error and not db.exists()


def test_shared_viewer_session(tmp_path, monkeypatch):
    db = tmp_path/"shared.sqlite"
    monkeypatch.setenv("ENTITY360_MODE", "production")
    monkeypatch.setenv("ENTITY360_DB", str(db))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=60)
    app.secrets["auth"] = dict(client_id="test",client_secret="test",cookie_secret="x"*36,
                               redirect_uri="https://example.test/oauth2callback",
                               server_metadata_url="https://issuer.test/discovery")
    app.secrets["workspace"] = dict(issuer="https://issuer.test",roles={"reader":"viewer"})
    app.user["is_logged_in"] = False
    app.run()
    assert not app.exception and any(b.label=="Sign in to your workspace" for b in app.button)
    assert not db.exists()
    app.user.update(is_logged_in=True, iss="https://issuer.test",sub="reader",exp=time.time()+500)
    app.run()
    assert not app.exception and app.title[0].value == "Overview"
    app.sidebar.radio[0].set_value("Entity Matching").run()
    assert next(b for b in app.button if b.label=="Apply policy").disabled
    assert next(b for b in app.button if b.label=="Save decision").disabled


def test_migration_audit_and_roles(tmp_path):
    db = tmp_path/"old.sqlite"
    with sqlite3.connect(db) as conn:
        conn.executescript(storage.SCHEMA)
        conn.execute("INSERT INTO datasets(id,name,csv) VALUES('old','old',X'00')")
        conn.execute("INSERT INTO audit(dataset,action) VALUES('old','Import')")
    f = generate()[0].iloc[:3]
    with pytest.raises(PermissionError):
        storage.register(db,f,"sample",user=VIEWER)
    key = storage.register(db,f,"sample",user=STEWARD)
    assert storage.read(db,"old")[2][0]["actor"] == "legacy:unknown"
    assert storage.read(db,key)[2][0]["actor"] == STEWARD.identity
    for user in (STEWARD,VIEWER):
        with pytest.raises(PermissionError):
            storage.change(db,key,0,user=user,settings=("ML",.45,.9))
    with pytest.raises(PermissionError):
        storage.change(db,key,0,user=VIEWER,action="Approve")
    with storage.connection(db) as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE audit SET actor='other'")


def test_concurrency_and_recovery(tmp_path):
    db = tmp_path/"live.sqlite"
    key = storage.register(db,generate()[0].iloc[:3],"synthetic",user=ADMIN)
    def write(low):
        try:
            storage.change(db,key,0,user=ADMIN,settings=("ML",low,.95))
            return True
        except ValueError:
            return False
    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(write,[.4,.6])) == 1
    backup, restored = tmp_path/"backup.sqlite", tmp_path/"restored.sqlite"
    snapshot(db,backup)
    snapshot(backup,restored)
    assert storage.read(restored,key) == storage.read(db,key)
    assert storage.data(restored,key).equals(storage.data(db,key))
    with pytest.raises(FileExistsError):
        snapshot(backup,restored)


def test_import_limits(tmp_path):
    f = generate()[0].iloc[:510].copy()
    f["name"] = "Same name"
    with pytest.raises(ValueError,match="budget"):
        storage.register(tmp_path/"dense.sqlite",f,"dense",user=ADMIN)
    with pytest.raises(ValueError):
        read_csv(b"a,a\n1,2")
    with pytest.raises(ValueError):
        read_csv(b"x" * (4*1024*1024+1))
    f.loc[f.index[0],"name"] = "=1"
    assert "'=1" in spreadsheet_csv(f) and f.iloc[0]["name"] == "=1"
