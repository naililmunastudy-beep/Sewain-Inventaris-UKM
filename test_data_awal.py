import hashlib

from core import db
import data_awal


def test_seed_memuat_empat_akun_resmi_dan_dua_belas_inventaris(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "data-awal.db")

    hasil = data_awal.isi()

    assert hasil == {"akun": 4, "barang": 12, "penyewa": 6}
    akun = db.query(
        """SELECT username,nama_lengkap,role,status,password_hash
        FROM users WHERE username IN ('alvina','meisaroh','nailil','ayu')
        ORDER BY username"""
    )
    assert [(row["username"], row["role"], row["status"]) for row in akun] == [
        ("alvina", "petugas", "Aktif"),
        ("ayu", "owner", "Aktif"),
        ("meisaroh", "petugas", "Aktif"),
        ("nailil", "kepala", "Aktif"),
    ]
    password_by_user = {
        "alvina": "alvina123",
        "meisaroh": "meisaroh123",
        "nailil": "nailil123",
        "ayu": "ayu123",
    }
    assert all(
        row["password_hash"]
        == hashlib.sha256(password_by_user[row["username"]].encode()).hexdigest()
        for row in akun
    )

    inventory = db.query(
        """SELECT kode,nama,jumlah,tersedia,harga,kondisi
        FROM inventaris
        WHERE kode IN (
            'AUD-901','AUD-902','FTG-901','VIS-901','LOG-901','LOG-902',
            'LGT-901','MSK-901','KOM-901','KLS-901','SKR-901','ATB-901'
        )
        ORDER BY kode"""
    )
    assert len(inventory) == 12
    assert {row["kode"] for row in inventory} == {
        row[0] for row in data_awal.DATA_INVENTARIS
    }
    assert all(
        row["nama"]
        and row["jumlah"] > 0
        and row["tersedia"] == row["jumlah"]
        and row["harga"] > 0
        and row["kondisi"] in db.KONDISI_BARANG
        for row in inventory
    )

    data_awal.isi()
    assert db.query(
        """SELECT COUNT(*) AS n FROM inventaris
        WHERE kode IN (
            'AUD-901','AUD-902','FTG-901','VIS-901','LOG-901','LOG-902',
            'LGT-901','MSK-901','KOM-901','KLS-901','SKR-901','ATB-901'
        )"""
    )[0]["n"] == 12
