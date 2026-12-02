import json
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import assistant_advice
import storage
from access import Principal
from records import generate

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def open_page(app, page):
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    assert app.title[0].value == page


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def shared_listener(monkeypatch):
    original = st.get_option
    monkeypatch.setattr(st, "get_option", lambda key: "0.0.0.0" if key == "server.address" else original(key))


def test_public_sessions_are_isolated_and_synthetic(tmp_path, monkeypatch):
    shared_listener(monkeypatch)
    monkeypatch.delenv("ENTITY360_MODE", raising=False)
    private_db = tmp_path / "private.sqlite"
    frame, _ = generate()
    admin = Principal("private-owner", "admin")
    private_key = storage.register(private_db, frame.iloc[:3], "Private portfolio", user=admin)
    monkeypatch.setenv("ENTITY360_DB", str(private_db))
    for name, value in {"LLM_API_KEY":"stub", "LLM_BASE_URL":"https://example.invalid/v1", "LLM_MODEL":"stub"}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(assistant_advice, "urlopen", lambda *a, **k: pytest.fail("Public provider call"))

    original = storage.connection
    def public_only(path):
        assert isinstance(path, storage.PublicWorkspace), "Public app accessed a disk database"
        return original(path)

    with monkeypatch.context() as public:
        public.setattr(storage, "connection", public_only)
        sessions = [AppTest.from_file(APP, default_timeout=45) for _ in range(2)]
        for app in sessions:
            app.secrets["deployment"] = {"mode":"public_demo"}
            app.run()
            assert not app.exception and app.title[0].value == "Overview"
            assert not app.sidebar.selectbox
        first, second = sessions
        a, b = (app.session_state.public_workspace for app in sessions)
        assert a is not b
        assert set(storage.datasets(a)) == set(storage.datasets(b)) == {a.key}
        assert len(storage.data(a, a.key)) == 1000
        open_page(first, "Data Sources")
        assert not first.file_uploader
        open_page(first, "Review Queue")
        click(first, "Ask Match Assistant")
        event = storage.read(a, a.key)[2][-1]
        assert event["action"] == "AI advice" and json.loads(event["reason"])["status"] == "local"
        click(first, "Save decision")
        assert list(storage.read(a, a.key)[1].values()) == ["Approve"]
        open_page(first, "Entity Matching")
        first.selectbox[0].select("Fuzzy")
        click(first, "Apply policy")
        assert storage.read(a, a.key)[0]["method"] == "Fuzzy"
        open_page(first, "Model Performance")
        next(slider for slider in first.slider if slider.label == "Proposed automatic cutoff").set_value(.8).run()
        assert not first.exception
        assert all(button.label != "Evaluate configured provider" for button in first.button)
        open_page(second, "Audit Logs")
        assert [e["action"] for e in storage.read(b, b.key)[2]] == ["Import"]
        assert storage.read(b, b.key)[0]["method"] == "ML"
        open_page(first, "Golden Records")
        assert all(button.label != "Download golden records" for button in first.get("download_button"))

    assert storage.read(private_db, private_key)[0]["revision"] == 0
    with pytest.raises(PermissionError):
        storage.change(private_db, private_key, 0, user=Principal("visitor", "public_demo"),
                       settings=("ML", .4, .9))
    with pytest.raises(PermissionError):
        storage.register(a, frame, "Forbidden", user=admin)


@pytest.mark.parametrize("mode", ["demo", "production"])
def test_explicit_secure_modes_take_precedence(tmp_path, monkeypatch, mode):
    shared_listener(monkeypatch)
    monkeypatch.setenv("ENTITY360_MODE", mode)
    db = tmp_path / "workspace.sqlite"
    monkeypatch.setenv("ENTITY360_DB", str(db))
    app = AppTest.from_file(APP)
    app.secrets["deployment"] = {"mode":"public_demo"}
    app.run()
    assert not app.exception and app.error and not db.exists()
    assert "public_workspace" not in app.session_state
