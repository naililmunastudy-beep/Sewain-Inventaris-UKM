import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from core import db


class DatabaseWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_db_path = db.DB_PATH
        db.DB_PATH = Path(self.temp_dir.name) / "core" / "sewain.db"
        db.init_db()
        self.admin = db.verify_user("admin", "admin123")
        self.petugas = db.verify_user("petugas", "petugas123")

    def tearDown(self):
        db.DB_PATH = self.previous_db_path
        self.temp_dir.cleanup()

    def _create_rental(self):
        student = db.get_student_by_nim("2401001")
        item = db.query(
            "SELECT id,tersedia FROM inventaris WHERE kode='ATB-001'"
        )[0]
        code = db.create_loan(
            student["id"],
            "2026-12-01",
            "2026-12-04",
            [(item["id"], 1)],
            actor=self.petugas,
        )
        return code, item

    def test_default_users_use_sha256_and_have_expected_roles(self):
        self.assertEqual(self.admin["role"], "admin")
        self.assertEqual(self.petugas["role"], "petugas")
        self.assertEqual(
            db.query(
                "SELECT password_hash FROM users WHERE username='admin'"
            )[0]["password_hash"],
            hashlib.sha256(b"admin123").hexdigest(),
        )

    def test_registration_login_and_password_change_are_audited(self):
        account = db.register_user("Operator Demo", "operator_demo", "secret123")
        self.assertIsNone(db.verify_user("operator_demo", "wrong-pass"))
        user = db.verify_user("operator_demo", "secret123")
        self.assertEqual(user["role"], "petugas")

        with self.assertRaisesRegex(ValueError, "Kode pemulihan salah"):
            db.reset_password("operator_demo", "wrong-code", "newsecret123")
        next_recovery_code = db.reset_password(
            "operator_demo",
            account["recovery_code"],
            "newsecret123",
        )
        self.assertIsNone(db.verify_user("operator_demo", "secret123"))
        user = db.verify_user("operator_demo", "newsecret123")
        self.assertIsNotNone(user)
        with self.assertRaisesRegex(ValueError, "Kode pemulihan salah"):
            db.reset_password(
                "operator_demo",
                account["recovery_code"],
                "othersecret123",
            )

        with self.assertRaisesRegex(ValueError, "Password saat ini salah"):
            db.change_password(user, "wrong-pass", "anothersecret")
        db.change_password(user, "newsecret123", "anothersecret")
        self.assertIsNone(db.verify_user("operator_demo", "newsecret123"))
        self.assertIsNotNone(db.verify_user("operator_demo", "anothersecret"))
        self.assertTrue(next_recovery_code)
        self.assertEqual(
            db.query(
                """SELECT COUNT(*) AS total FROM audit_logs
                WHERE username='operator_demo' AND aksi IN (
                  'akun_dibuat','password_direset','password_diubah'
                )"""
            )[0]["total"],
            3,
        )

    def test_admin_can_reset_default_account_and_issues_recovery_code(self):
        recovery_code = db.admin_reset_password(
            "petugas",
            "changed123",
            self.admin,
        )
        self.assertIsNone(db.verify_user("petugas", "petugas123"))
        self.assertIsNotNone(db.verify_user("petugas", "changed123"))
        next_code = db.reset_password(
            "petugas",
            recovery_code,
            "changed456",
        )
        self.assertTrue(next_code)
        self.assertIsNotNone(db.verify_user("petugas", "changed456"))

    def test_existing_database_migrates_users_and_loan_status_without_dropping_data(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        original_path = db.DB_PATH
        db.DB_PATH = legacy_path
        try:
            conn = sqlite3.connect(legacy_path)
            conn.execute(
                """CREATE TABLE users(
                id INTEGER PRIMARY KEY,nama_lengkap TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,
                created_at TEXT)"""
            )
            conn.execute(
                """INSERT INTO users
                VALUES(1,'Admin UKM','admin',?,'2026-01-01')""",
                (hashlib.sha256(b"admin123").hexdigest(),),
            )
            conn.execute(
                """CREATE TABLE peminjaman(
                id INTEGER PRIMARY KEY,status TEXT,
                tanggal_rencana_kembali TEXT)"""
            )
            conn.execute(
                "INSERT INTO peminjaman VALUES(1,'Dikembalikan','2026-01-02')"
            )
            conn.commit()
            conn.close()

            with db.connect() as migrated:
                status = migrated.execute(
                    "SELECT status FROM peminjaman WHERE id=1"
                ).fetchone()["status"]
                user_columns = {
                    row["name"] for row in migrated.execute("PRAGMA table_info(users)")
                }
                loan_columns = {
                    row["name"]
                    for row in migrated.execute("PRAGMA table_info(peminjaman)")
                }

            self.assertEqual(status, "Selesai")
            self.assertTrue({"role", "recovery_hash"}.issubset(user_columns))
            self.assertTrue(
                {"created_by", "returned_by", "canceled_by"}.issubset(loan_columns)
            )
            self.assertIsNotNone(db.verify_user("admin", "admin123"))
            self.assertIsNotNone(db.verify_user("petugas", "petugas123"))
        finally:
            db.DB_PATH = original_path

    def test_rental_stock_audit_and_reseed_preserve_stock(self):
        code, item = self._create_rental()
        available = db.query(
            "SELECT tersedia FROM inventaris WHERE id=?",
            (item["id"],),
        )[0]["tersedia"]
        self.assertEqual(available, item["tersedia"] - 1)

        db.init_db()
        self.assertEqual(
            db.query(
                "SELECT tersedia FROM inventaris WHERE id=?",
                (item["id"],),
            )[0]["tersedia"],
            available,
        )
        loan = db.query(
            "SELECT status,created_by FROM peminjaman WHERE kode=?",
            (code,),
        )[0]
        self.assertEqual((loan["status"], loan["created_by"]), ("Dipinjam", "petugas"))
        self.assertEqual(
            db.query(
                "SELECT COUNT(*) AS total FROM audit_logs WHERE aksi='transaksi_dibuat'"
            )[0]["total"],
            1,
        )

    def test_petugas_cannot_cancel_and_admin_cancel_restores_stock(self):
        code, item = self._create_rental()
        loan = db.query(
            "SELECT id FROM peminjaman WHERE kode=?",
            (code,),
        )[0]
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.cancel_loan(loan["id"], "Salah input", self.petugas)

        db.cancel_loan(loan["id"], "Salah input", self.admin)
        canceled = db.query(
            """SELECT status,canceled_by,cancellation_reason
            FROM peminjaman WHERE id=?""",
            (loan["id"],),
        )[0]
        self.assertEqual(
            (
                canceled["status"],
                canceled["canceled_by"],
                canceled["cancellation_reason"],
            ),
            ("Dibatalkan", "admin", "Salah input"),
        )
        self.assertEqual(
            db.query(
                "SELECT tersedia FROM inventaris WHERE id=?",
                (item["id"],),
            )[0]["tersedia"],
            item["tersedia"],
        )
        self.assertEqual(
            db.query("SELECT COUNT(*) AS total FROM peminjaman")[0]["total"],
            1,
        )

    def test_petugas_cannot_delete_inventory(self):
        item = db.query(
            "SELECT id FROM inventaris WHERE kode='ATB-001'"
        )[0]
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.delete_inventory(item["id"], self.petugas)

    def test_return_records_actor_and_period_metrics(self):
        code, item = self._create_rental()
        loan = db.query(
            "SELECT id FROM peminjaman WHERE kode=?",
            (code,),
        )[0]
        db.return_loan(
            loan["id"],
            "2026-12-05",
            {},
            actor=self.petugas,
        )

        result = db.query(
            "SELECT status,returned_by FROM peminjaman WHERE id=?",
            (loan["id"],),
        )[0]
        self.assertEqual((result["status"], result["returned_by"]), ("Selesai", "petugas"))
        stats = db.dashboard_stats("2026-12-01", "2026-12-31")
        self.assertEqual(stats["total_transaksi"], 1)
        self.assertEqual(stats["transaksi_selesai"], 1)
        self.assertEqual(stats["barang_disewa"], 0)
        self.assertEqual(stats["total_denda"], db.DENDA_PER_HARI)
        self.assertEqual(
            db.query(
                "SELECT tersedia FROM inventaris WHERE id=?",
                (item["id"],),
            )[0]["tersedia"],
            item["tersedia"],
        )

    def test_invalid_date_and_insufficient_stock_are_rejected(self):
        student = db.get_student_by_nim("2401001")
        item = db.query(
            "SELECT id,tersedia FROM inventaris WHERE kode='ATB-001'"
        )[0]
        with self.assertRaisesRegex(ValueError, "tidak boleh lebih awal"):
            db.create_loan(
                student["id"],
                "2026-12-02",
                "2026-12-01",
                [(item["id"], 1)],
                actor=self.petugas,
            )
        with self.assertRaisesRegex(ValueError, "Stok tersedia tidak cukup"):
            db.create_loan(
                student["id"],
                "2026-12-01",
                "2026-12-04",
                [(item["id"], item["tersedia"] + 1)],
                actor=self.petugas,
            )

    def test_student_identifiers_and_phone_reject_spaces_and_symbols(self):
        with self.assertRaisesRegex(ValueError, "NIM hanya boleh berisi angka"):
            db.tambah_penyewa(
                "12.34",
                "Nama Demo",
                "08123456789",
                "demo@example.com",
                "Teknik Elektro",
                "D3-Teknik Informatika",
                self.admin,
            )
        with self.assertRaisesRegex(ValueError, "Nomor telepon hanya boleh"):
            db.tambah_penyewa(
                "1234",
                "Nama Demo",
                "0812 345 678",
                "demo@example.com",
                "Teknik Elektro",
                "D3-Teknik Informatika",
                self.admin,
            )


if __name__ == "__main__":
    unittest.main()
