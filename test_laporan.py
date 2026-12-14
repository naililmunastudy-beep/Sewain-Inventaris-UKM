import csv
import io

import pandas as pd

from core import db
import coba_laporan
import laporan
from views.common import loan_rows


def _buat_transaksi(sewain_db, tanggal, jatuh_tempo, nim="2609001"):
    student = db.get_student_by_nim(nim)
    item = db.query(
        "SELECT id FROM inventaris WHERE kode='AUD-901'"
    )[0]
    code = db.create_loan(
        student["id"],
        tanggal,
        jatuh_tempo,
        [(item["id"], 1)],
        actor=sewain_db["petugas"],
    )
    return db.query("SELECT id FROM peminjaman WHERE kode=?", (code,))[0]["id"]


def test_rekap_filter_tanggal_pendapatan_denda_status_dan_csv(sewain_db):
    completed_id = _buat_transaksi(sewain_db, "2026-11-04", "2026-11-06")
    db.return_loan(completed_id, "2026-11-09", actor=sewain_db["petugas"])
    cancelled_id = _buat_transaksi(
        sewain_db, "2026-11-18", "2026-11-20", nim="2609002"
    )
    db.cancel_loan(cancelled_id, "Perubahan jadwal kegiatan.", sewain_db["kepala"])
    _buat_transaksi(sewain_db, "2026-12-01", "2026-12-04", nim="2609003")

    november = laporan.rekap_operasional(
        "2026-11-01", "2026-11-30", sewain_db["kepala"]
    )
    assert november["total_transaksi"] == 2
    assert november["transaksi_selesai"] == 1
    assert november["transaksi_dibatalkan"] == 1
    assert november["barang_disewa"] == 0
    assert november["total_sewa"] == 125000
    assert november["total_denda"] == 3 * db.DENDA_PER_HARI
    assert november["total_pendapatan"] == 125000 + 3 * db.DENDA_PER_HARI

    december = laporan.rekap_operasional(
        "2026-12-01", "2026-12-31", sewain_db["kepala"]
    )
    assert december["total_transaksi"] == 1
    assert december["transaksi_selesai"] == 0
    assert december["transaksi_dibatalkan"] == 0
    assert december["total_sewa"] == 125000
    assert december["total_denda"] == 0

    column_map = (
        ("kode", "Kode"),
        ("nim", "NIM"),
        ("nama", "Nama penyewa"),
        ("barang", "Barang"),
        ("tanggal_pinjam", "Tanggal Sewa"),
        ("tanggal_rencana_kembali", "Rencana Kembali"),
        ("tanggal_pengembalian", "Tanggal Kembali"),
        ("lama_terlambat", "Terlambat (Hari)"),
        ("total_denda", "Denda"),
        ("status", "Status"),
        ("created_by", "Dibuat oleh"),
        ("returned_by", "Dikembalikan oleh"),
        ("canceled_by", "Dibatalkan oleh"),
        ("canceled_at", "Waktu pembatalan"),
        ("cancellation_reason", "Alasan pembatalan"),
        ("catatan", "Catatan"),
    )
    rows = loan_rows(
        "p.tanggal_pinjam BETWEEN ? AND ?", ("2026-11-01", "2026-11-30")
    )
    frame = pd.DataFrame(
        [{label: row[source] for source, label in column_map} for row in rows],
        columns=[label for _, label in column_map],
    )
    csv_text = laporan.ekspor_csv(frame).decode("utf-8-sig")
    exported = list(csv.DictReader(io.StringIO(csv_text)))

    assert list(exported[0]) == [label for _, label in column_map]
    assert len(exported) == 2
    assert {row["Status"] for row in exported} == {"Selesai", "Dibatalkan"}
    assert sum(float(row["Denda"]) for row in exported if row["Denda"]) == (
        3 * db.DENDA_PER_HARI
    )


def test_skrip_coba_laporan_mencetak_rekap_dan_kpi(sewain_db, capsys):
    status = coba_laporan.main(["--mulai", "2026-11-01", "--akhir", "2026-11-30"])

    output = capsys.readouterr().out
    assert status == 0
    assert "LAPORAN OPERASIONAL" in output
    assert "DASHBOARD KPI OWNER" in output
    assert "Kolom CSV Owner" in output
    assert "Total penyewaan       : 0" in output
