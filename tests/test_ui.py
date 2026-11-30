from pathlib import Path

from streamlit.testing.v1 import AppTest

import storage
from records import generate


def test_workspace_journey(tmp_path, monkeypatch):
    db = tmp_path / "journey.sqlite"
    monkeypatch.setenv("ENTITY360_DB", str(db))
    monkeypatch.setenv("LLM_API_KEY", "")
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=90).run()
    assert not app.exception
    for page in ["Data Sources","Data Quality","Entity Matching","Review Queue","Golden Records","Model Performance","Audit Logs"]:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception and app.title[0].value == page
        if page == "Model Performance":
            next(b for b in app.button if b.label=="Run offline evaluation").click().run()
            assert not app.exception and any(m.label=="Delivered explanation accuracy" for m in app.metric)
        if page == "Review Queue":
            next(b for b in app.button if b.label=="Ask Match Assistant").click().run()
            assert not app.exception and app.info
            key = next(iter(storage.datasets(db)))
            cfg, decisions, events = storage.read(db,key)
            assert cfg["revision"] == 0 and not decisions and events[-1]["action"] == "AI advice"
            next(b for b in app.button if b.label=="Save decision").click().run()
            assert not app.exception and app.success
    key = next(iter(storage.datasets(db)))
    assert storage.read(db,key)[2][-1]["action"] == "Approve"
    app.sidebar.radio[0].set_value("Data Sources").run()
    sample = generate()[0].iloc[:4]
    app.file_uploader[0].upload("sample.csv", sample.to_csv(index=False).encode(), "text/csv").run()
    app.checkbox[0].check().run()
    next(b for b in app.button if b.label=="Import portfolio").click().run()
    assert not app.exception and app.success
    imported_key = app.sidebar.selectbox[0].value
    assert imported_key != key and len(storage.data(db, imported_key)) == 4
    app.sidebar.radio[0].set_value("Entity Matching").run()
    app.selectbox[0].select("Fuzzy")
    next(b for b in app.button if b.label=="Apply policy").click().run()
    assert not app.exception and storage.read(db, imported_key)[0]["method"] == "Fuzzy"
