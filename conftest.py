import pytest

from core import db
import data_awal


@pytest.fixture
def sewain_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "sewain-test.db")
    data_awal.isi()
    return {
        "db": db,
        "petugas": db.verify_user("alvina", "alvina123"),
        "petugas_kedua": db.verify_user("meisaroh", "meisaroh123"),
        "kepala": db.verify_user("nailil", "nailil123"),
        "owner": db.verify_user("ayu", "ayu123"),
    }
