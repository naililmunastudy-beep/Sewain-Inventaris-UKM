import tempfile
from datetime import date
import unittest
from pathlib import Path

from core import db
import data_awal
import seed_transaksi


class TestSeedTransaksi(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_db_path = db.DB_PATH
        db.DB_PATH = Path(self.temp_dir.name) / "sewain-test.db"
        data_awal.isi()
        self.seeded_database = db

    def tearDown(self):
        db.DB_PATH = self.previous_db_path
        self.temp_dir.cleanup()

    def test_seed_transaksi_records_each_status_and_audit_history(self):
        seeded_database = self.seeded_database
        result = seed_transaksi.isi_transaksi(date(2026, 12, 14))

        self.assertEqual(
            {row["status"] for row in result},
            {"Dipinjam", "Selesai", "Dibatalkan"},
        )
        loans = seeded_database.query(
            """SELECT p.id,p.kode,p.status,p.created_by,p.canceled_by,
            p.canceled_at,p.cancellation_reason,p.alasan_batal
            FROM peminjaman p WHERE p.catatan LIKE 'SEED-TRANSAKSI-v1:%'"""
        )
        self.assertEqual(len(loans), 4)
        self.assertEqual({row["created_by"] for row in loans}, {"alvina", "meisaroh"})
        cancelled = next(row for row in loans if row["status"] == "Dibatalkan")
        self.assertEqual(cancelled["canceled_by"], "nailil")
        self.assertTrue(cancelled["canceled_at"])
        self.assertEqual(cancelled["cancellation_reason"], cancelled["alasan_batal"])
        self.assertIn("simulasi", cancelled["cancellation_reason"].casefold())

        details = seeded_database.query(
            """SELECT d.peminjaman_id,d.kode_barang,d.jumlah,d.harga_satuan
            FROM detail_peminjaman d JOIN peminjaman p ON p.id=d.peminjaman_id
            WHERE p.catatan LIKE 'SEED-TRANSAKSI-v1:%'"""
        )
        self.assertEqual(len(details), 4)
        self.assertTrue(
            all(row["jumlah"] == 1 and row["harga_satuan"] > 0 for row in details)
        )
        returned = seeded_database.query(
            """SELECT p.status,r.lama_terlambat,r.denda_per_hari,r.total_denda
            FROM peminjaman p JOIN pengembalian r ON r.peminjaman_id=p.id
            WHERE p.catatan LIKE 'SEED-TRANSAKSI-v1:%'"""
        )
        self.assertEqual(len(returned), 2)
        self.assertEqual(
            sorted(row["total_denda"] for row in returned),
            [0, 3 * db.DENDA_PER_HARI],
        )
        self.assertTrue(
            all(
                row["total_denda"] == row["lama_terlambat"] * row["denda_per_hari"]
                for row in returned
            )
        )
        stock = {
            row["kode"]: (row["jumlah"], row["tersedia"])
            for row in seeded_database.query(
                """SELECT kode,jumlah,tersedia FROM inventaris
                WHERE kode IN ('AUD-901','VIS-901','FTG-901','LOG-901')"""
            )
        }
        self.assertEqual(
            stock,
            {
                "AUD-901": (6, 5),
                "VIS-901": (3, 3),
                "FTG-901": (4, 4),
                "LOG-901": (5, 5),
            },
        )
        self.assertEqual(
            seeded_database.query(
                """SELECT COUNT(*) AS n FROM audit_logs
                WHERE detail LIKE '%SEED-TRANSAKSI-v1:%'"""
            )[0]["n"],
            0,
        )
        self.assertGreaterEqual(
            seeded_database.query(
                """SELECT COUNT(*) AS n FROM audit_logs
                WHERE aksi IN ('transaksi_dibuat','transaksi_dikembalikan',
                               'transaksi_dibatalkan')"""
            )[0]["n"],
            6,
        )

    def test_initial_seed_contains_official_accounts_and_twelve_inventory_items(self):
        seeded_database = self.seeded_database
        accounts = seeded_database.query(
            """SELECT username,role,status FROM users
            WHERE username IN ('alvina','meisaroh','nailil','ayu')
            ORDER BY username"""
        )
        self.assertEqual(
            [(row["username"], row["role"], row["status"]) for row in accounts],
            [
                ("alvina", "petugas", "Aktif"),
                ("ayu", "owner", "Aktif"),
                ("meisaroh", "petugas", "Aktif"),
                ("nailil", "kepala", "Aktif"),
            ],
        )
        inventory = seeded_database.query(
            """SELECT kode,jumlah,tersedia,harga,kondisi FROM inventaris
            WHERE kode LIKE '%-901' OR kode IN ('AUD-902','LOG-902')"""
        )
        self.assertEqual(len(inventory), 12)
        self.assertTrue(
            all(
                row["jumlah"] > 0
                and row["tersedia"] == row["jumlah"]
                and row["harga"] > 0
                and row["kondisi"] in db.KONDISI_BARANG
                for row in inventory
            )
        )
        data_awal.isi()
        self.assertEqual(
            seeded_database.query(
                """SELECT COUNT(*) AS n FROM inventaris
                WHERE kode LIKE '%-901' OR kode IN ('AUD-902','LOG-902')"""
            )[0]["n"],
            12,
        )
        self.assertEqual(
            seeded_database.query(
                "SELECT COUNT(*) AS n FROM mahasiswa WHERE nim LIKE '260900_'"
            )[0]["n"],
            6,
        )

    def test_seed_transaksi_is_idempotent_and_preserves_stock(self):
        seeded_database = self.seeded_database
        first = seed_transaksi.isi_transaksi(date(2026, 12, 14))
        stock_after_first = seeded_database.query(
            "SELECT kode,tersedia FROM inventaris WHERE kode IN "
            "('AUD-901','VIS-901','FTG-901','LOG-901') ORDER BY kode"
        )

        second = seed_transaksi.isi_transaksi(date(2026, 12, 14))

        self.assertEqual([row["kode"] for row in second], [row["kode"] for row in first])
        self.assertEqual(
            seeded_database.query(
                """SELECT COUNT(*) AS n FROM peminjaman
                WHERE catatan LIKE 'SEED-TRANSAKSI-v1:%'"""
            )[0]["n"],
            4,
        )
        self.assertEqual(
            seeded_database.query(
                "SELECT kode,tersedia FROM inventaris WHERE kode IN "
                "('AUD-901','VIS-901','FTG-901','LOG-901') ORDER BY kode"
            ),
            stock_after_first,
        )
