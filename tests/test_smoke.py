from fastapi.testclient import TestClient


def test_all_tabs_load(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_DB_PATH", str(tmp_path / "test.db"))
    import importlib, app.config, app.db
    importlib.reload(app.config)
    app.db.DB_PATH = str(tmp_path / "test.db")

    from app.main import app as fastapi_app
    with TestClient(fastapi_app) as client:
        for tab in ["library", "search", "knowledge", "decisions", "voice", "ask", "history"]:
            r = client.get(f"/{tab}")
            assert r.status_code == 200, f"/{tab} returned {r.status_code}"
            assert tab.capitalize().encode() in r.content, f"/{tab} missing heading"


def test_root_redirects_to_library(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_DB_PATH", str(tmp_path / "test.db"))
    import importlib, app.config, app.db
    importlib.reload(app.config)
    app.db.DB_PATH = str(tmp_path / "test.db")

    from app.main import app as fastapi_app
    with TestClient(fastapi_app, follow_redirects=False) as client:
        r = client.get("/")
        assert r.status_code in (301, 302, 307, 308)
        assert r.headers["location"].endswith("/library")
