from commerce_one.web.server import get_db_path


def test_get_db_path_prefers_environment_variable(monkeypatch, tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    monkeypatch.setenv("COMMERCE_ONE_DB", str(db_path))

    assert get_db_path() == db_path
