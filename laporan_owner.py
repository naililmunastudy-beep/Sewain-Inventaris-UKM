"""Agregasi KPI dan ekspor laporan strategis Owner."""

import pandas as pd

from core import db


KOLOM_CSV_OWNER = (
    "Kode Transaksi",
    "Tanggal Transaksi",
    "Penyewa",
    "Barang",
    "Status",
    "Dibuat oleh",
    "Dibatalkan oleh",
    "Waktu pembatalan",
    "Alasan pembatalan",
    "Pendapatan Sewa",
    "Pendapatan Denda",
    "Total Pendapatan",
)


def rekap_owner(tanggal_mulai, tanggal_akhir, actor):
    """Ambil KPI, tren, distribusi status, stok prioritas, dan transaksi Owner."""
    return db.owner_dashboard_data(tanggal_mulai, tanggal_akhir, actor)


def ekspor_csv_owner(transaksi):
    """Bentuk CSV dari rincian transaksi yang sama dengan sumber KPI Owner."""
    rows = [
        {
            "Kode Transaksi": row["kode"],
            "Tanggal Transaksi": row["tanggal_pinjam"],
            "Penyewa": row["penyewa"],
            "Barang": row["barang"] or "-",
            "Status": row["status"],
            "Dibuat oleh": row["created_by"] or "-",
            "Dibatalkan oleh": row["canceled_by"] or "-",
            "Waktu pembatalan": row["canceled_at"] or "-",
            "Alasan pembatalan": row["cancellation_reason"] or "-",
            "Pendapatan Sewa": int(row["pendapatan_sewa"]),
            "Pendapatan Denda": int(row["pendapatan_denda"]),
            "Total Pendapatan": int(row["total_pendapatan"]),
        }
        for row in transaksi
    ]
    return pd.DataFrame(rows, columns=KOLOM_CSV_OWNER).to_csv(index=False)
