from unittest.mock import patch

import pytest

from core import db
import laporan
from views import audit_log, common, manajemen_akun


def _buat_penyewa(actor, nim="2700101"):
    return db.tambah_penyewa(
        nim,
        "Penyewa Uji",
        "081234567890",
        f"{nim}@example.test",
        "Teknik Elektro",
        "D3-Teknik Informatika",
        actor,
    )


def _buat_sewa(actor, penyewa_id, tanggal="2026-12-01", jatuh_tempo="2026-12-04"):
    item = db.query(
        "SELECT id,kategori_id,tersedia FROM inventaris WHERE kode='AUD-901'"
    )[0]
    kode = db.create_loan(
        penyewa_id,
        tanggal,
        jatuh_tempo,
        [(item["id"], 1)],
        actor=actor,
    )
    loan = db.query("SELECT id FROM peminjaman WHERE kode=?", (kode,))[0]
    return loan["id"], item


def test_petugas_dapat_mencatat_penyewa_sewa_dan_pengembalian(sewain_db):
    petugas = sewain_db["petugas"]
    penyewa_id = _buat_penyewa(petugas)
    loan_id, item = _buat_sewa(petugas, penyewa_id)

    assert db.query(
        "SELECT tersedia FROM inventaris WHERE id=?", (item["id"],)
    )[0]["tersedia"] == item["tersedia"] - 1
    result = db.return_loan(loan_id, "2026-12-06", actor=petugas)
    loan = db.query(
        "SELECT status,created_by,returned_by FROM peminjaman WHERE id=?",
        (loan_id,),
    )[0]

    assert result["lama_terlambat"] == 2
    assert result["total_denda"] == 2 * db.DENDA_PER_HARI
    assert (loan["status"], loan["created_by"], loan["returned_by"]) == (
        "Selesai",
        "alvina",
        "alvina",
    )
    assert db.query(
        "SELECT tersedia FROM inventaris WHERE id=?", (item["id"],)
    )[0]["tersedia"] == item["tersedia"]


def test_petugas_ditolak_dari_master_pembatalan_akun_dan_audit(sewain_db):
    petugas = sewain_db["petugas"]
    kepala = sewain_db["kepala"]
    item = db.query(
        "SELECT id,kategori_id,nama,jumlah,tersedia,harga,kondisi,lokasi "
        "FROM inventaris WHERE kode='AUD-901'"
    )[0]
    penyewa_id = _buat_penyewa(petugas)
    loan_id, _ = _buat_sewa(petugas, penyewa_id)
    before_inventory = db.query(
        "SELECT kode,nama,jumlah,tersedia FROM inventaris WHERE id=?",
        (item["id"],),
    )[0]
    before_users = db.query("SELECT COUNT(*) AS n FROM users")[0]["n"]

    with pytest.raises(PermissionError, match="Akses ditolak"):
        db.create_inventory(
            "Barang petugas", item["kategori_id"], 1, 1000, "Baik", "Gudang", petugas
        )
    with pytest.raises(PermissionError, match="Akses ditolak"):
        db.update_inventory(
            item["id"],
            "Nama terlarang",
            item["kategori_id"],
            item["jumlah"],
            item["harga"],
            item["kondisi"],
            item["lokasi"],
            petugas,
        )
    with pytest.raises(PermissionError, match="Akses ditolak"):
        db.delete_inventory(item["id"], petugas)
    with pytest.raises(PermissionError, match="Akses ditolak"):
        db.cancel_loan(loan_id, "Pembatalan tanpa izin", petugas)
    with pytest.raises(PermissionError, match="Akses ditolak"):
        db.create_managed_user(
            "Akun Terlarang", "akun_terlarang", "password123", "petugas", petugas
        )
    with pytest.raises(PermissionError, match="Akses ditolak"):
        db.assert_role(petugas, {"kepala"})
    with pytest.raises(PermissionError, match="Akses ditolak"):
        laporan.rekap_operasional("2026-12-01", "2026-12-31", petugas)

    class FakeStreamlit:
        session_state = {"current_user": petugas}

        def __init__(self):
            self.errors = []

        def error(self, message):
            self.errors.append(message)

    fake_st = FakeStreamlit()
    with patch.object(common, "st", fake_st):
        assert audit_log.render() is None
        assert manajemen_akun.render() is None
    assert len(fake_st.errors) == 2
    assert all("Akses ditolak" in message for message in fake_st.errors)

    assert db.query(
        "SELECT kode,nama,jumlah,tersedia FROM inventaris WHERE id=?",
        (item["id"],),
    )[0] == before_inventory
    assert db.query("SELECT COUNT(*) AS n FROM users")[0]["n"] == before_users
    assert db.query(
        "SELECT status FROM peminjaman WHERE id=?", (loan_id,)
    )[0]["status"] == "Dipinjam"


def test_kepala_memiliki_crud_inventaris_dan_serah_terima_jabatan(sewain_db):
    kepala = sewain_db["kepala"]
    category_id = db.query(
        "SELECT id FROM kategori WHERE nama='Audio'"
    )[0]["id"]
    category_code, extra_category_id = db.create_category(
        "Kategori Uji", "Kategori sementara", kepala
    )
    assert category_code.startswith("KAT-")

    code = db.create_inventory(
        "Mikrofon Uji", category_id, 3, 5000, "Baik", "Gudang UKM", kepala
    )
    inventory_id = db.query(
        "SELECT id FROM inventaris WHERE kode=?", (code,)
    )[0]["id"]
    updated_code = db.update_inventory(
        inventory_id,
        "Mikrofon Uji Diperbarui",
        category_id,
        4,
        6000,
        "Rusak Ringan",
        "Sekretariat",
        kepala,
    )
    assert db.query(
        "SELECT nama,jumlah,tersedia,harga,kondisi,lokasi FROM inventaris WHERE id=?",
        (inventory_id,),
    )[0] == {
        "nama": "Mikrofon Uji Diperbarui",
        "jumlah": 4,
        "tersedia": 4,
        "harga": 6000,
        "kondisi": "Rusak Ringan",
        "lokasi": "Sekretariat",
    }
    db.delete_inventory(inventory_id, kepala)
    db.delete_category(extra_category_id, kepala)
    assert db.query(
        "SELECT COUNT(*) AS n FROM inventaris WHERE kode=?", (updated_code,)
    )[0]["n"] == 0
    assert db.query(
        "SELECT COUNT(*) AS n FROM kategori WHERE id=?", (extra_category_id,)
    )[0]["n"] == 0

    owner_transfer = db.transfer_jabatan(
        "owner",
        nama_pengganti="Owner Pengganti",
        username_pengganti="owner_pengganti",
        password_pengganti="ownerbaru123",
        actor=kepala,
    )
    assert owner_transfer["old_holder"]["username"] == "ayu"
    assert db.query(
        "SELECT status FROM users WHERE username='ayu'"
    )[0]["status"] == "Nonaktif"
    assert db.verify_user("owner_pengganti", "ownerbaru123")["role"] == "owner"
    assert db.query(
        "SELECT COUNT(*) AS n FROM users WHERE role='owner' AND status='Aktif'"
    )[0]["n"] == 1

    head_transfer = db.transfer_jabatan(
        "kepala",
        petugas_username="meisaroh",
        actor=kepala,
    )
    assert head_transfer["old_holder"]["username"] == "nailil"
    assert db.query(
        "SELECT status FROM users WHERE username='nailil'"
    )[0]["status"] == "Nonaktif"
    new_head = db.verify_user("meisaroh", "meisaroh123")
    assert (new_head["role"], new_head["status"]) == ("kepala", "Aktif")
    assert db.query(
        "SELECT COUNT(*) AS n FROM users WHERE role='kepala' AND status='Aktif'"
    )[0]["n"] == 1
    assert db.query(
        "SELECT COUNT(*) AS n FROM audit_logs WHERE aksi='serah_terima_jabatan'"
    )[0]["n"] == 2


def test_owner_dapat_membaca_kpi_tetapi_tidak_dapat_memutasi_data(sewain_db):
    owner = sewain_db["owner"]
    penyewa_id = _buat_penyewa(sewain_db["petugas"])
    loan_id, item = _buat_sewa(sewain_db["petugas"], penyewa_id)
    before_users = db.query("SELECT COUNT(*) AS n FROM users")[0]["n"]
    before_inventory = db.query(
        "SELECT tersedia FROM inventaris WHERE id=?", (item["id"],)
    )[0]["tersedia"]
    before_loans = db.query("SELECT COUNT(*) AS n FROM peminjaman")[0]["n"]

    report = db.owner_dashboard_data("2026-12-01", "2026-12-31", owner)
    assert report["total_transaksi"] == 1
    for action in (
        lambda: db.create_inventory(
            "Barang Owner", item["kategori_id"], 1, 1000, "Baik", "Gudang", owner
        ),
        lambda: db.create_loan(
            penyewa_id,
            "2026-12-02",
            "2026-12-04",
            [(item["id"], 1)],
            actor=owner,
        ),
        lambda: db.return_loan(loan_id, "2026-12-06", actor=owner),
        lambda: db.cancel_loan(loan_id, "Tidak berizin", owner),
        lambda: db.tambah_penyewa(
            "2700102",
            "Penyewa Owner",
            "081234567891",
            "owner@example.test",
            "Teknik Elektro",
            "D3-Teknik Informatika",
            owner,
        ),
        lambda: db.create_managed_user(
            "Akun Owner", "akun_owner", "password123", "petugas", owner
        ),
        lambda: db.assert_role(owner, {"kepala"}),
    ):
        with pytest.raises(PermissionError, match="Akses ditolak"):
            action()

    assert db.query("SELECT COUNT(*) AS n FROM users")[0]["n"] == before_users
    assert db.query(
        "SELECT tersedia FROM inventaris WHERE id=?", (item["id"],)
    )[0]["tersedia"] == before_inventory
    assert db.query("SELECT COUNT(*) AS n FROM peminjaman")[0]["n"] == before_loans
    assert db.query(
        "SELECT status FROM peminjaman WHERE id=?", (loan_id,)
    )[0]["status"] == "Dipinjam"
