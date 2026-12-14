from datetime import date
import tempfile
import unittest
from pathlib import Path

from core import db
import data_awal
import isi_contoh
import seed_owner_kpi
import seed_transaksi


class TestSeedOwnerKpi(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_db_path = db.DB_PATH
        db.DB_PATH = Path(self.temp_dir.name) / "sewain-kpi-test.db"
        data_awal.isi()
        seed_transaksi.isi_transaksi(date(2026, 12, 14))
        self.prepared_database = db

    def tearDown(self):
        db.DB_PATH = self.previous_db_path
        self.temp_dir.cleanup()

    def test_owner_kpi_aggregates_seeded_rentals_fines_popular_items_and_low_stock(self):
        db = self.prepared_database
        summary = seed_owner_kpi.isi_skenario(date(2026, 12, 14))
        owner = db.verify_user("ayu", "ayu123")
        start, end = summary["rentang"]
        report = db.owner_dashboard_data(start, end, owner)

        expected = db.query(
            """SELECT
            SUM(CASE WHEN p.status!='Dibatalkan'
                THEN d.harga_satuan*d.jumlah ELSE 0 END) AS sewa,
            SUM(CASE WHEN p.status!='Dibatalkan'
                THEN COALESCE(r.total_denda,0) ELSE 0 END) AS denda,
            SUM(p.status='Dipinjam') AS dipinjam,
            SUM(p.status='Selesai') AS selesai,
            SUM(p.status='Dibatalkan') AS dibatalkan
            FROM peminjaman p
            LEFT JOIN detail_peminjaman d ON d.peminjaman_id=p.id
            LEFT JOIN pengembalian r ON r.peminjaman_id=p.id
            WHERE p.tanggal_pinjam BETWEEN ? AND ?""",
            (start, end),
        )[0]
        self.assertEqual(summary["transaksi"], 12)
        self.assertEqual(
            db.query(
                """SELECT COUNT(DISTINCT substr(tanggal_pinjam,1,7)) AS n
                FROM peminjaman WHERE catatan LIKE 'SEED-KPI-v1:%'"""
            )[0]["n"],
            3,
        )
        self.assertLessEqual(
            db.query(
                """SELECT MAX(r.tanggal_pengembalian) AS latest_return
                FROM peminjaman p JOIN pengembalian r ON r.peminjaman_id=p.id
                WHERE p.catatan LIKE 'SEED-KPI-v1:%'
                  AND substr(p.tanggal_pinjam,1,7)='2026-12'"""
            )[0]["latest_return"],
            "2026-12-14",
        )
        self.assertGreater(expected["sewa"], 0)
        self.assertGreater(expected["denda"], 0)
        self.assertGreater(expected["dipinjam"], 0)
        self.assertGreater(expected["selesai"], 0)
        self.assertGreater(expected["dibatalkan"], 0)
        self.assertEqual(report["total_pendapatan_sewa"], expected["sewa"])
        self.assertEqual(report["total_denda"], expected["denda"])
        self.assertEqual(report["status_transaksi"]["Dipinjam"], expected["dipinjam"])
        self.assertEqual(report["status_transaksi"]["Selesai"], expected["selesai"])
        self.assertEqual(report["status_transaksi"]["Dibatalkan"], expected["dibatalkan"])

        expected_top = db.query(
            """SELECT d.kode_barang AS kode,d.nama_barang AS nama,
            COUNT(DISTINCT p.id) AS frekuensi,SUM(d.jumlah) AS unit_disewa
            FROM detail_peminjaman d JOIN peminjaman p ON p.id=d.peminjaman_id
            WHERE p.tanggal_pinjam BETWEEN ? AND ? AND p.status!='Dibatalkan'
            GROUP BY d.kode_barang,d.nama_barang
            ORDER BY frekuensi DESC,unit_disewa DESC,d.nama_barang LIMIT 1""",
            (start, end),
        )[0]
        self.assertGreater(expected_top["frekuensi"], 0)
        self.assertEqual(report["top_inventaris"][0]["kode"], expected_top["kode"])
        self.assertEqual(
            report["top_inventaris"][0]["frekuensi"], expected_top["frekuensi"]
        )
        low_stock_codes = db.query("SELECT kode FROM inventaris WHERE tersedia<=2")
        self.assertGreater(len(low_stock_codes), 0)
        self.assertEqual(report["stok_menipis"], len(low_stock_codes))


    def test_owner_kpi_seed_is_idempotent(self):
        prepared_database = self.prepared_database
        first = seed_owner_kpi.isi_skenario(date(2026, 12, 14))
        stock = prepared_database.query(
            "SELECT kode,tersedia FROM inventaris ORDER BY kode"
        )

        second = seed_owner_kpi.isi_skenario(date(2026, 12, 14))

        self.assertEqual(second, first)
        self.assertEqual(
            prepared_database.query(
                """SELECT COUNT(*) AS n FROM peminjaman
                WHERE catatan LIKE 'SEED-KPI-v1:%'"""
            )[0]["n"],
            12,
        )
        self.assertEqual(
            prepared_database.query(
                "SELECT kode,tersedia FROM inventaris ORDER BY kode"
            ),
            stock,
        )

    def test_owner_kpi_seed_near_month_start_has_no_future_returns(self):
        seed_owner_kpi.isi_skenario(date(2027, 1, 1))
        current_month_returns = self.prepared_database.query(
            """SELECT r.tanggal_pengembalian FROM peminjaman p
            JOIN pengembalian r ON r.peminjaman_id=p.id
            WHERE p.catatan LIKE 'SEED-KPI-v1:%'
              AND substr(p.tanggal_pinjam,1,7)='2027-01'"""
        )

        self.assertEqual(current_month_returns, [])

    def test_orchestrator_is_idempotent(self):
        first = isi_contoh.isi(date(2026, 12, 14))
        stock = self.prepared_database.query(
            "SELECT kode,tersedia FROM inventaris ORDER BY kode"
        )

        second = isi_contoh.isi(date(2026, 12, 14))

        self.assertEqual(second, first)
        self.assertEqual(
            self.prepared_database.query(
                "SELECT kode,tersedia FROM inventaris ORDER BY kode"
            ),
            stock,
        )
