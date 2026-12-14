import csv
import io

import pytest

from core import db
import laporan_owner
from views.dasbor_owner import _render_status_legend


def _buat_sewa(actor, nim, code, start, due, return_date=None):
    student = db.get_student_by_nim(nim)
    item = db.query("SELECT id FROM inventaris WHERE kode=?", (code,))[0]
    loan_code = db.create_loan(
        student["id"],
        start,
        due,
        [(item["id"], 1)],
        actor=actor,
    )
    loan_id = db.query(
        "SELECT id FROM peminjaman WHERE kode=?", (loan_code,)
    )[0]["id"]
    if return_date:
        db.return_loan(loan_id, return_date, actor=actor)
    return loan_id


def test_kpi_owner_tren_status_top_stok_rendah_dan_csv(sewain_db, monkeypatch):
    petugas = sewain_db["petugas"]
    _buat_sewa(petugas, "2609001", "AUD-901", "2026-11-04", "2026-11-06", "2026-11-08")
    _buat_sewa(petugas, "2609002", "AUD-901", "2026-11-10", "2026-11-12", "2026-11-12")
    cancelled_id = _buat_sewa(
        petugas, "2609003", "LOG-902", "2026-11-15", "2026-11-17"
    )
    db.cancel_loan(cancelled_id, "Perubahan jadwal simulasi.", sewain_db["kepala"])

    result = laporan_owner.rekap_owner(
        "2026-11-01", "2026-11-30", sewain_db["owner"]
    )
    assert result["total_inventaris"] == db.query(
        "SELECT COALESCE(SUM(jumlah),0) AS n FROM inventaris"
    )[0]["n"]
    assert result["total_transaksi"] == 3
    assert result["total_pendapatan_sewa"] == 2 * 125000
    assert result["total_denda"] == 2 * db.DENDA_PER_HARI
    assert result["total_pendapatan"] == 2 * 125000 + 2 * db.DENDA_PER_HARI
    total_units = db.query(
        "SELECT COALESCE(SUM(jumlah),0) AS n FROM inventaris"
    )[0]["n"]
    assert result["persentase_pemanfaatan"] == pytest.approx(
        6 * 100 / (total_units * 30)
    )
    assert result["status_transaksi"] == {
        "Dipinjam": 0,
        "Selesai": 2,
        "Dibatalkan": 1,
    }
    assert result["total_transaksi"] == sum(result["status_transaksi"].values())

    assert sum(row["pendapatan_sewa"] for row in result["tren"]) == (
        result["total_pendapatan_sewa"]
    )
    assert sum(row["pendapatan_denda"] for row in result["tren"]) == (
        result["total_denda"]
    )
    assert len(result["tren"]) == 3
    assert result["top_inventaris"][0]["kode"] == "AUD-901"
    assert result["top_inventaris"][0]["frekuensi"] == 2

    low_stock = db.query("SELECT COUNT(*) AS n FROM inventaris WHERE tersedia<=2")[0]["n"]
    assert result["stok_menipis"] == low_stock
    assert result["stok_menipis"] >= 1
    assert any(
        item["nama"] == "Kabel Roll 25 Meter" and item["stok"] <= 2
        for item in result["stok_inventaris"]
    )

    canceled = next(
        row for row in result["transaksi"] if row["status"] == "Dibatalkan"
    )
    assert (
        canceled["pendapatan_sewa"],
        canceled["pendapatan_denda"],
        canceled["total_pendapatan"],
    ) == (0, 0, 0)

    csv_output = laporan_owner.ekspor_csv_owner(result["transaksi"])
    exported = list(csv.DictReader(io.StringIO(csv_output)))
    assert tuple(exported[0]) == laporan_owner.KOLOM_CSV_OWNER
    assert len(exported) == result["total_transaksi"]
    assert sum(int(row["Total Pendapatan"]) for row in exported) == (
        result["total_pendapatan"]
    )
    assert next(row for row in exported if row["Status"] == "Dibatalkan")[
        "Total Pendapatan"
    ] == "0"

    class FakeStreamlit:
        def __init__(self):
            self.markdown_values = []

        def markdown(self, value, **kwargs):
            self.markdown_values.append(value)

    from views import dasbor_owner

    fake_st = FakeStreamlit()
    monkeypatch.setattr(dasbor_owner, "st", fake_st)
    _render_status_legend(result["status_transaksi"])
    legend = "".join(fake_st.markdown_values)
    assert "Dipinjam" in legend and "0%" in legend
    assert "Selesai" in legend and "67%" in legend
    assert "Dibatalkan" in legend and "33%" in legend


def test_kpi_owner_periode_kosong_mengembalikan_nol(sewain_db):
    result = laporan_owner.rekap_owner(
        "2025-01-01", "2025-01-31", sewain_db["owner"]
    )

    assert result["total_transaksi"] == 0
    assert result["total_pendapatan_sewa"] == 0
    assert result["total_denda"] == 0
    assert result["total_pendapatan"] == 0
    assert result["status_transaksi"] == {
        "Dipinjam": 0,
        "Selesai": 0,
        "Dibatalkan": 0,
    }
    assert result["tren"] == []
    assert result["top_inventaris"] == []
    assert result["transaksi"] == []
    assert len(laporan_owner.ekspor_csv_owner(result["transaksi"]).splitlines()) == 1
