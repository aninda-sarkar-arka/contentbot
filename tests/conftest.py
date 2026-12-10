import importlib
import pytest


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv("CB_DB_PATH", db_path)
    import app.config
    importlib.reload(app.config)
    import app.db
    app.db.init_db()
    return db_path
