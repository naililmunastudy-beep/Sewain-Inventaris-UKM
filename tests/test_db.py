import csv
import hashlib
import io
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

from core import db
import keamanan
import database
import laporan
import laporan_owner
from views import dashboard
from views import common as view_common
from views.dasbor_owner import (
    _format_utilization_comparison,
    _owner_report_csv,
    _render_period_comparison,
)
from views import riwayat


class DatabaseWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_db_path = db.DB_PATH
        db.DB_PATH = Path(self.temp_dir.name) / "core" / "sewain.db"
        db.init_db(seed_demo_data=False)
        self.petugas = db.verify_user("alvina", "alvina123")
        self.kepala = db.verify_user("nailil", "nailil123")
        self.owner = db.verify_user("ayu", "ayu123")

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

    def test_default_accounts_use_sha256_and_expected_roles(self):
        expected = {
            "alvina": ("Alvina Anggi", "alvina123", "petugas"),
            "meisaroh": ("Mei Saroh", "meisaroh123", "petugas"),
            "nailil": ("Nailil Muna", "nailil123", "kepala"),
            "ayu": ("Ayu Wulandari", "ayu123", "owner"),
        }
        for username, (name, password, role) in expected.items():
            user = db.verify_user(username, password)
            self.assertEqual((user["nama_lengkap"], user["role"]), (name, role))
            stored_hash = db.query(
                "SELECT password_hash FROM users WHERE username=?",
                (username,),
            )[0]["password_hash"]
            self.assertEqual(stored_hash, hashlib.sha256(password.encode()).hexdigest())

    def test_registration_and_self_service_password_change_are_audited(self):
        db.register_user("Operator Demo", "operator_demo", "secret123")
        stored_hash = db.query(
            "SELECT password_hash FROM users WHERE username='operator_demo'"
        )[0]["password_hash"]
        self.assertEqual(stored_hash, hashlib.sha256(b"secret123").hexdigest())
        self.assertIsNone(db.verify_user("operator_demo", "wrong-pass"))
        user = db.verify_user("operator_demo", "secret123")
        self.assertEqual(user["role"], "petugas")
        with self.assertRaisesRegex(ValueError, "Akun pengguna tidak valid"):
            db.change_password(user["id"], "secret123", "anothersecret")
        with self.assertRaisesRegex(ValueError, "Semua kolom kata sandi wajib diisi"):
            db.change_password(user, "", "anothersecret", "anothersecret")
        with self.assertRaisesRegex(ValueError, "Semua kolom kata sandi wajib diisi"):
            db.change_password(user, "secret123", "", "")
        with self.assertRaisesRegex(ValueError, "Semua kolom kata sandi wajib diisi"):
            db.change_password(user, "secret123", "anothersecret", "")
        with self.assertRaisesRegex(ValueError, "Password saat ini salah"):
            db.change_password(user, "wrong-pass", "anothersecret")
        with self.assertRaisesRegex(ValueError, "Konfirmasi password baru tidak cocok"):
            db.change_password(user, "secret123", "anothersecret", "differentsecret")
        with self.assertRaisesRegex(ValueError, "Password baru tidak boleh sama"):
            db.change_password(user, "secret123", "secret123")
        db.change_password(user, "secret123", "anothersecret")
        self.assertIsNotNone(db.verify_user("operator_demo", "anothersecret"))
        actions = db.query(
            """SELECT aksi FROM audit_logs WHERE username='operator_demo'
            ORDER BY id"""
        )
        self.assertIn("akun_dibuat", [row["aksi"] for row in actions])
        self.assertIn("login_gagal", [row["aksi"] for row in actions])
        self.assertIn("password_diubah", [row["aksi"] for row in actions])

    def test_direct_and_internal_jabatan_transfer(self):
        direct = db.transfer_jabatan(
            "owner",
            nama_pengganti="Ketua UKM Baru",
            username_pengganti="ketua_ukm_baru",
            password_pengganti="ownerbaru123",
            actor=self.kepala,
        )
        self.assertEqual(direct["old_holder"]["username"], "ayu")
        self.assertEqual(direct["new_holder"]["username"], "ketua_ukm_baru")
        ayu = db.query(
            "SELECT status FROM users WHERE username='ayu'"
        )[0]["status"]
        new_owner = db.verify_user("ketua_ukm_baru", "ownerbaru123")
        self.assertEqual(ayu, "Nonaktif")
        self.assertEqual((new_owner["role"], new_owner["status"]), ("owner", "Aktif"))

        internal = db.transfer_jabatan(
            "kepala",
            petugas_username="alvina",
            actor=self.kepala,
        )
        internal_head = db.verify_user("alvina", "alvina123")
        nailil = db.query(
            "SELECT status FROM users WHERE username='nailil'"
        )[0]["status"]
        self.assertEqual((internal_head["role"], internal_head["status"]), ("kepala", "Aktif"))
        self.assertEqual(nailil, "Nonaktif")

    def test_status_and_single_active_role_are_enforced(self):
        replacement = db.create_managed_user(
            "Ketua Baru",
            "ketua_baru",
            "ketua123",
            "kepala",
            self.kepala,
        )
        active_heads = db.query(
            "SELECT COUNT(*) AS total FROM users "
            "WHERE role='kepala' AND status='Aktif'"
        )[0]["total"]
        nailil = db.query(
            "SELECT status FROM users WHERE username='nailil'"
        )[0]["status"]
        self.assertEqual(active_heads, 1)
        self.assertEqual(nailil, "Nonaktif")
        self.assertIsNotNone(replacement["id"])
        self.assertIsNone(db.verify_user("nailil", "nailil123"))

        db.set_user_status("alvina", "Nonaktif", db.verify_user("ketua_baru", "ketua123"))
        self.assertIsNone(db.verify_user("alvina", "alvina123"))
        status = db.query(
            "SELECT status FROM users WHERE username='alvina'"
        )[0]["status"]
        self.assertEqual(status, "Nonaktif")

        active_kepala = db.verify_user("ketua_baru", "ketua123")
        db.update_user_role("ayu", "owner", active_kepala)
        active_owners = db.query(
            "SELECT COUNT(*) AS total FROM users "
            "WHERE role='owner' AND status='Aktif'"
        )[0]["total"]
        ayu_status = db.query(
            "SELECT status FROM users WHERE username='ayu'"
        )[0]["status"]
        self.assertEqual(active_owners, 1)
        self.assertEqual(ayu_status, "Aktif")

    def test_login_failure_is_logged_for_unknown_and_known_users(self):
        self.assertIsNone(db.verify_user("missing_user", "bad-password"))
        self.assertIsNone(db.verify_user("alvina", "bad-password"))
        failures = db.query(
            "SELECT username,role FROM audit_logs WHERE aksi='login_gagal'"
        )
        self.assertEqual(
            {(row["username"], row["role"]) for row in failures},
            {("missing_user", "unknown"), ("alvina", "petugas")},
        )

    def test_legacy_database_migration_preserves_business_rows_and_seeds_accounts(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        original_path = db.DB_PATH
        db.DB_PATH = legacy_path
        try:
            conn = sqlite3.connect(legacy_path)
            conn.execute(
                """CREATE TABLE users(
                id INTEGER PRIMARY KEY,nama_lengkap TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'petugas'
                    CHECK(role IN ('admin','petugas')),
                recovery_hash TEXT,created_at TEXT)"""
            )
            conn.execute(
                """INSERT INTO users
                (id,nama_lengkap,username,password_hash,role,recovery_hash,created_at)
                VALUES(1,'Admin UKM','admin',?,'admin',NULL,'2026-01-01')""",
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
                    row["name"] for row in migrated.execute("PRAGMA table_info(peminjaman)")
                }

            self.assertEqual(status, "Selesai")
            self.assertEqual(
                {
                    "id", "nama_lengkap", "username", "password_hash",
                    "role", "status", "created_at",
                },
                user_columns,
            )
            self.assertTrue(
                {
                    "created_by",
                    "returned_by",
                    "canceled_by",
                    "canceled_at",
                    "alasan_batal",
                }
                .issubset(loan_columns)
            )
            self.assertIsNone(db.verify_user("admin", "admin123"))
            self.assertEqual(db.verify_user("nailil", "nailil123")["role"], "kepala")
            self.assertEqual(db.verify_user("ayu", "ayu123")["role"], "owner")
        finally:
            db.DB_PATH = original_path

    def test_migration_removes_legacy_accounts_and_preserves_registered_users(self):
        conn = sqlite3.connect(db.DB_PATH)
        try:
            conn.execute(
                "DELETE FROM schema_migrations "
                "WHERE version='official_personnel_accounts_v1'"
            )
            conn.execute(
                """UPDATE users SET nama_lengkap='Ayu Wulan',role='petugas',
                password_hash=? WHERE username='ayu'""",
                (hashlib.sha256(b"old-password").hexdigest(),),
            )
            for username in ("admin", "admin1", "petugas", "kepala", "owner", "wulan"):
                conn.execute(
                    """INSERT INTO users
                    (nama_lengkap,username,password_hash,role)
                    VALUES(?,?,?,?)""",
                    (
                        f"Akun lama {username}",
                        username,
                        hashlib.sha256(b"changed-password").hexdigest(),
                        "petugas",
                    ),
                )
            conn.execute(
                """INSERT INTO users
                (nama_lengkap,username,password_hash,role)
                VALUES(?,?,?,?)""",
                (
                    "Akun Petugas",
                    "petugas_lama",
                    hashlib.sha256(b"custom-password").hexdigest(),
                    "petugas",
                ),
            )
            conn.commit()
        finally:
            conn.close()
        db.init_db()
        for username in ("admin", "admin1", "petugas", "kepala", "owner", "wulan"):
            self.assertIsNone(db.verify_user(username, "changed-password"))
        self.assertIsNotNone(db.verify_user("petugas_lama", "custom-password"))
        ayu = db.verify_user("ayu", "ayu123")
        self.assertEqual((ayu["nama_lengkap"], ayu["role"]), ("Ayu Wulandari", "owner"))
        db.change_password(ayu, "ayu123", "ayu-new-password")
        db.init_db()
        self.assertIsNotNone(db.verify_user("ayu", "ayu-new-password"))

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
        self.assertEqual((loan["status"], loan["created_by"]), ("Dipinjam", "alvina"))
        self.assertEqual(
            db.query(
                "SELECT COUNT(*) AS total FROM audit_logs WHERE aksi='transaksi_dibuat'"
            )[0]["total"],
            1,
        )

    def test_petugas_cannot_cancel_and_kepala_cancel_restores_stock(self):
        code, item = self._create_rental()
        loan = db.query("SELECT id FROM peminjaman WHERE kode=?", (code,))[0]
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.cancel_loan(loan["id"], "Salah input", self.petugas)

        with self.assertRaisesRegex(ValueError, "Alasan pembatalan wajib"):
            db.cancel_loan(loan["id"], "   ", self.kepala)
        db.cancel_loan(loan["id"], "Salah input", self.kepala)
        canceled = db.query(
            """SELECT status,canceled_by,canceled_at,cancellation_reason,alasan_batal
            FROM peminjaman WHERE id=?""",
            (loan["id"],),
        )[0]
        self.assertEqual(
            (
                canceled["status"],
                canceled["canceled_by"],
                canceled["cancellation_reason"],
                canceled["alasan_batal"],
            ),
            ("Dibatalkan", "nailil", "Salah input", "Salah input"),
        )
        self.assertTrue(canceled["canceled_at"])
        self.assertEqual(
            db.query("SELECT tersedia FROM inventaris WHERE id=?", (item["id"],))[0][
                "tersedia"
            ],
            item["tersedia"],
        )
        self.assertEqual(
            db.query("SELECT COUNT(*) AS total FROM peminjaman")[0]["total"], 1
        )

    def test_petugas_cannot_change_master_inventory(self):
        item = db.query(
            "SELECT id,kategori_id FROM inventaris WHERE kode='ATB-001'"
        )[0]
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.delete_inventory(item["id"], self.petugas)
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.create_inventory(
                "Inventaris petugas",
                item["kategori_id"],
                1,
                1000,
                "Baik",
                "Gudang",
                self.petugas,
            )
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.update_inventory(
                item["id"],
                "Nama baru",
                item["kategori_id"],
                1,
                1000,
                "Baik",
                "Gudang",
                self.petugas,
            )
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.create_category("Kategori uji", "", self.petugas)

    def test_petugas_can_register_renters_but_cannot_manage_existing_records(self):
        penyewa_id = db.tambah_penyewa(
            "2402001",
            "Penyewa Operasional",
            "081234567890",
            "penyewa@example.com",
            "Teknik Elektro",
            "D3-Teknik Informatika",
            self.petugas,
        )
        self.assertEqual(db.get_penyewa(penyewa_id)["nama"], "Penyewa Operasional")
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.ubah_penyewa(
                penyewa_id,
                "Nama Baru",
                "081234567890",
                "penyewa@example.com",
                "Teknik Elektro",
                "D3-Teknik Informatika",
                self.petugas,
            )

    def test_owner_is_read_only_and_owner_metrics_are_period_filtered(self):
        code, _ = self._create_rental()
        loan_id = db.query(
            "SELECT id FROM peminjaman WHERE kode=?",
            (code,),
        )[0]["id"]
        db.return_loan(loan_id, "2026-12-05", {}, actor=self.petugas)
        canceled_code, _ = self._create_rental()
        canceled_id = db.query(
            "SELECT id FROM peminjaman WHERE kode=?",
            (canceled_code,),
        )[0]["id"]
        db.cancel_loan(canceled_id, "Salah input", self.kepala)
        data = db.owner_dashboard_data(
            "2026-12-01",
            "2026-12-31",
            self.owner,
        )
        self.assertEqual(data["total_transaksi"], 2)
        self.assertGreater(data["total_inventaris"], 0)
        self.assertEqual(data["total_pendapatan_sewa"], 15000)
        self.assertEqual(data["total_denda"], 1500)
        self.assertEqual(data["status_transaksi"]["Selesai"], 1)
        self.assertEqual(data["status_transaksi"]["Dibatalkan"], 1)
        self.assertEqual(data["tren"][0]["pendapatan_sewa"], 15000)
        self.assertEqual(data["tren"][0]["pendapatan_denda"], 1500)
        self.assertTrue(data["top_inventaris"])
        completed_row = next(
            row for row in data["transaksi"] if row["status"] == "Selesai"
        )
        canceled_row = next(
            row for row in data["transaksi"] if row["status"] == "Dibatalkan"
        )
        self.assertEqual(completed_row["pendapatan_sewa"], 15000)
        self.assertEqual(completed_row["pendapatan_denda"], 1500)
        self.assertEqual(completed_row["total_pendapatan"], 16500)
        self.assertEqual(
            (
                canceled_row["pendapatan_sewa"],
                canceled_row["pendapatan_denda"],
                canceled_row["total_pendapatan"],
                canceled_row["canceled_by"],
            ),
            (0, 0, 0, "nailil"),
        )
        self.assertTrue(canceled_row["canceled_at"])
        self.assertEqual(
            sum(row["total_pendapatan"] for row in data["transaksi"]),
            data["total_pendapatan"],
        )
        self.assertEqual(
            sum(row["pendapatan_sewa"] for row in data["tren"]),
            data["total_pendapatan_sewa"],
        )
        self.assertEqual(
            sum(row["pendapatan_denda"] for row in data["tren"]),
            data["total_denda"],
        )
        export_rows = list(
            csv.DictReader(io.StringIO(_owner_report_csv(data["transaksi"])))
        )
        self.assertEqual(
            sum(int(row["Total Pendapatan"]) for row in export_rows),
            data["total_pendapatan"],
        )
        self.assertEqual(
            data["perbandingan_periode"]["total_transaksi"],
            0,
        )
        current_start = date.fromisoformat("2026-12-01")
        current_end = date.fromisoformat("2026-12-31")
        previous_start, previous_end = map(
            date.fromisoformat,
            data["periode_sebelumnya"],
        )
        self.assertEqual(previous_end, current_start - timedelta(days=1))
        self.assertEqual(previous_start, date(2026, 11, 1))
        self.assertEqual(previous_end, date(2026, 11, 30))
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.owner_dashboard_data("2026-12-01", "2026-12-31", self.kepala)
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.owner_dashboard_data("2026-12-01", "2026-12-31", self.petugas)
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.create_loan(
                db.get_student_by_nim("2401001")["id"],
                "2026-12-01",
                "2026-12-04",
                [(db.query("SELECT id FROM inventaris WHERE kode='ATB-001'")[0]["id"], 1)],
                actor=self.owner,
            )
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.cancel_loan(1, "tidak berhak", self.owner)
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.return_loan(1, "2026-12-05", {}, actor=self.owner)
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.create_inventory(
                "Barang owner",
                db.query("SELECT id FROM kategori LIMIT 1")[0]["id"],
                1,
                1000,
                "Baik",
                "Gudang",
                self.owner,
            )
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.create_managed_user(
                "Owner", "new_owner", "password123", "owner", self.owner
            )

    def test_owner_comparison_uses_calendar_months_and_month_to_date(self):
        full_month = db.owner_dashboard_data(
            "2026-12-01",
            "2026-12-31",
            self.owner,
        )
        self.assertEqual(
            full_month["periode_sebelumnya"],
            ("2026-11-01", "2026-11-30"),
        )

        today = date.today()
        month_start = today.replace(day=1)
        previous_month_end = month_start - timedelta(days=1)
        previous_month_start = previous_month_end.replace(day=1)
        previous_month_same_day = previous_month_start.replace(
            day=min(today.day, (previous_month_end - previous_month_start).days + 1)
        )
        month_to_date = db.owner_dashboard_data(
            month_start.isoformat(),
            today.isoformat(),
            self.owner,
        )
        self.assertEqual(
            month_to_date["periode_sebelumnya"],
            (
                previous_month_start.isoformat(),
                previous_month_same_day.isoformat(),
            ),
        )

        arbitrary_range = db.owner_dashboard_data(
            "2026-12-05",
            "2026-12-10",
            self.owner,
        )
        self.assertEqual(
            arbitrary_range["periode_sebelumnya"],
            ("2026-11-29", "2026-12-04"),
        )

    def test_new_current_period_rental_does_not_change_previous_period_metrics(self):
        current_start = "2026-12-01"
        current_end = "2026-12-14"
        previous_start = "2026-11-01"
        previous_end = "2026-11-14"

        class FrozenDate(date):
            @classmethod
            def today(cls):
                return cls(2026, 12, 14)

        with patch("core.db.date", FrozenDate):
            before = db.owner_dashboard_data(
                current_start,
                current_end,
                self.owner,
            )
        item = db.query(
            "SELECT id FROM inventaris WHERE kode='ATB-001'"
        )[0]
        db.create_loan(
            db.get_student_by_nim("2401001")["id"],
            "2026-12-14",
            "2026-12-20",
            [(item["id"], 1)],
            actor=self.petugas,
        )
        with patch("core.db.date", FrozenDate):
            after = db.owner_dashboard_data(
                current_start,
                current_end,
                self.owner,
            )

        previous_before = before["perbandingan_periode"]
        previous_after = after["perbandingan_periode"]
        for metric in (
            "total_transaksi",
            "total_pendapatan_sewa",
            "total_denda",
            "total_pendapatan",
            "persentase_pemanfaatan",
        ):
            self.assertEqual(previous_after[metric], previous_before[metric])
        self.assertEqual(after["periode_sebelumnya"], (previous_start, previous_end))
        self.assertEqual(after["total_transaksi"], before["total_transaksi"] + 1)
        self.assertEqual(
            after["total_pendapatan_sewa"],
            before["total_pendapatan_sewa"] + 15000,
        )
        self.assertGreater(
            after["persentase_pemanfaatan"],
            before["persentase_pemanfaatan"],
        )
        self.assertEqual(
            sum(row["pendapatan_sewa"] for row in after["tren"]),
            after["total_pendapatan_sewa"],
        )
        self.assertEqual(
            after["status_transaksi"]["Dipinjam"],
            before["status_transaksi"]["Dipinjam"] + 1,
        )
        self.assertEqual(
            len(after["transaksi"]),
            len(before["transaksi"]) + 1,
        )
        with patch("views.dasbor_owner.st.altair_chart") as render_chart:
            _render_period_comparison(
                after,
                previous_after,
                (current_start, current_end),
                (previous_start, previous_end),
            )
        chart = render_chart.call_args.args[0]
        previous_chart_rows = chart.data[
            chart.data["Periode"] == "Periode sebelumnya"
        ].set_index("Jenis pendapatan")["Pendapatan"]
        self.assertEqual(
            previous_chart_rows.to_dict(),
            {
                "Sewa": previous_after["total_pendapatan_sewa"],
                "Denda": previous_after["total_denda"],
            },
        )

    def test_owner_utilization_comparison_matches_rounded_kpi_values(self):
        self.assertEqual(
            _format_utilization_comparison(0.84, 0.485),
            ("0.8%", "0.5%", "+0.3%"),
        )
        self.assertEqual(
            _format_utilization_comparison(0.485, 0.84),
            ("0.5%", "0.8%", "-0.3%"),
        )

    def test_new_database_seeds_simulated_transactions_across_periods(self):
        test_db_path = Path(self.temp_dir.name) / "demo" / "sewain.db"
        previous_db_path = db.DB_PATH
        db.DB_PATH = test_db_path
        try:
            test_db_path.parent.mkdir(parents=True, exist_ok=True)
            test_db_path.touch()
            db.connect().close()
            db.init_db()
            rows = db.query(
                """SELECT p.tanggal_pinjam,p.status,p.created_by,p.canceled_by,
                p.canceled_at,p.cancellation_reason
                FROM peminjaman p ORDER BY p.tanggal_pinjam"""
            )
            self.assertEqual(len(rows), 3)
            self.assertEqual(len({row["tanggal_pinjam"][:7] for row in rows}), 3)
            canceled = next(row for row in rows if row["status"] == "Dibatalkan")
            self.assertEqual(canceled["created_by"], "alvina")
            self.assertEqual(canceled["canceled_by"], "nailil")
            self.assertTrue(canceled["canceled_at"])
            self.assertTrue(canceled["cancellation_reason"])
            self.assertTrue(
                "simulasi" in canceled["cancellation_reason"].casefold()
            )
            active = next(row for row in rows if row["status"] == "Dipinjam")
            self.assertEqual(active["created_by"], "alvina")
            self.assertEqual(active["tanggal_pinjam"], date.today().isoformat())
            self.assertEqual(
                db.query(
                    "SELECT tersedia FROM inventaris WHERE kode='AUD-004'"
                )[0]["tersedia"],
                0,
            )
        finally:
            db.DB_PATH = previous_db_path

    def test_kepala_can_manage_accounts_and_stale_role_is_rejected(self):
        db.create_managed_user(
            "Pengguna Demo", "pengguna_demo", "secret123", "petugas", self.kepala
        )
        old_session = db.verify_user("pengguna_demo", "secret123")
        db.update_user_role("pengguna_demo", "owner", self.kepala)
        self.assertEqual(db.verify_user("pengguna_demo", "secret123")["role"], "owner")
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            db.create_loan(
                db.get_student_by_nim("2401001")["id"],
                "2026-12-01",
                "2026-12-04",
                [(db.query("SELECT id FROM inventaris WHERE kode='ATB-001'")[0]["id"], 1)],
                actor=old_session,
            )
        with self.assertRaisesRegex(ValueError, "role akun sendiri"):
            db.update_user_role("nailil", "owner", self.kepala)

    def test_return_records_actor_and_period_metrics(self):
        code, item = self._create_rental()
        loan = db.query("SELECT id FROM peminjaman WHERE kode=?", (code,))[0]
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
        self.assertEqual((result["status"], result["returned_by"]), ("Selesai", "alvina"))
        stats = db.dashboard_stats("2026-12-01", "2026-12-31")
        self.assertEqual(stats["total_transaksi"], 1)
        self.assertEqual(stats["transaksi_selesai"], 1)
        self.assertEqual(stats["barang_disewa"], 0)
        self.assertEqual(stats["total_denda"], db.DENDA_PER_HARI)
        self.assertEqual(
            stats["tersedia"],
            db.query("SELECT COALESCE(SUM(tersedia),0) AS total FROM inventaris")[0][
                "total"
            ],
        )
        self.assertEqual(
            db.query("SELECT tersedia FROM inventaris WHERE id=?", (item["id"],))[0][
                "tersedia"
            ],
            item["tersedia"],
        )

    def test_invalid_date_and_insufficient_stock_are_rejected(self):
        student = db.get_student_by_nim("2401001")
        item = db.query("SELECT id,tersedia FROM inventaris WHERE kode='ATB-001'")[0]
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
                self.kepala,
            )

    def test_public_security_and_reporting_modules_use_backend_authorization(self):
        self.assertEqual(database.verify_user("alvina", "alvina123"), self.petugas)
        self.assertIsNone(keamanan.validasi_login("alvina", "wrong-password"))
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            laporan.rekap_operasional("2026-12-01", "2026-12-31", self.owner)
        with self.assertRaisesRegex(PermissionError, db.PESAN_AKSES_DITOLAK):
            laporan_owner.rekap_owner(
                "2026-12-01",
                "2026-12-31",
                self.kepala,
            )
        self.assertEqual(
            laporan.rekap_operasional(
                "2026-12-01",
                "2026-12-31",
                self.kepala,
            )["total_transaksi"],
            0,
        )

    def test_owner_csv_module_keeps_cancelled_rows_at_zero_revenue(self):
        code, _ = self._create_rental()
        loan_id = db.query("SELECT id FROM peminjaman WHERE kode=?", (code,))[0]["id"]
        db.cancel_loan(loan_id, "Simulasi pembatalan", self.kepala)
        summary = laporan_owner.rekap_owner(
            "2026-12-01",
            "2026-12-31",
            self.owner,
        )
        csv_rows = list(
            csv.DictReader(
                io.StringIO(laporan_owner.ekspor_csv_owner(summary["transaksi"]))
            )
        )
        canceled = next(row for row in csv_rows if row["Status"] == "Dibatalkan")
        self.assertEqual(
            (
                canceled["Pendapatan Sewa"],
                canceled["Pendapatan Denda"],
                canceled["Total Pendapatan"],
            ),
            ("0", "0", "0"),
        )

    def test_owner_empty_period_and_month_to_date_comparison(self):
        empty = laporan_owner.rekap_owner(
            "2025-01-01",
            "2025-01-31",
            self.owner,
        )
        self.assertEqual(empty["total_transaksi"], 0)
        self.assertEqual(empty["total_pendapatan"], 0)
        self.assertEqual(empty["tren"], [])
        self.assertEqual(empty["transaksi"], [])

        today = date.today()
        start = today.replace(day=1)
        mtd = laporan_owner.rekap_owner(
            start.isoformat(),
            today.isoformat(),
            self.owner,
        )
        previous_start, previous_end = map(
            date.fromisoformat,
            mtd["periode_sebelumnya"],
        )
        expected_end_day = min(today.day, (start - timedelta(days=1)).day)
        self.assertEqual(previous_start.day, 1)
        self.assertEqual(previous_end.day, expected_end_day)
        with self.assertRaisesRegex(ValueError, "Nomor telepon hanya boleh"):
            db.tambah_penyewa(
                "1234",
                "Nama Demo",
                "0812 345 678",
                "demo@example.com",
                "Teknik Elektro",
                "D3-Teknik Informatika",
                self.kepala,
            )


class PetugasViewAccessTests(unittest.TestCase):
    def test_dashboard_metrics_hide_financial_summary_only_for_petugas(self):
        stats = {
            "tersedia": 7,
            "unit": 10,
            "total_transaksi": 4,
            "terlambat": 1,
            "barang_disewa": 2,
            "transaksi_selesai": 3,
            "transaksi_dibatalkan": 1,
            "total_pendapatan": 125000,
        }

        petugas_metrics = dashboard._dashboard_metrics(stats, "petugas")
        kepala_metrics = dashboard._dashboard_metrics(stats, "kepala")

        self.assertEqual(len(petugas_metrics), 4)
        self.assertEqual(petugas_metrics[0], ("Stok tersedia / total unit", "7 / 10"))
        self.assertEqual(petugas_metrics[1], ("Unit sedang dipinjam", 3))
        self.assertNotIn("pendapatan", str(petugas_metrics).casefold())
        self.assertIn("Total Pendapatan (Sewa & Denda)", [m[0] for m in kepala_metrics])

    def test_dashboard_actor_values_normalize_null_nan_and_empty_strings(self):
        for value in (None, float("nan"), "", "   "):
            self.assertEqual(dashboard._display_actor(value), "-")
        self.assertEqual(dashboard._display_actor("alvina"), "alvina")

    def test_petugas_direct_access_uses_pimpinan_denial_message(self):
        class FakeStreamlit:
            session_state = {"current_user": {"role": "petugas"}}

            def __init__(self):
                self.errors = []

            def error(self, message):
                self.errors.append(message)

        fake_st = FakeStreamlit()
        with patch.object(view_common, "st", fake_st):
            self.assertFalse(view_common.require_roles({"kepala"}))

        self.assertEqual(
            fake_st.errors,
            ["Akses ditolak: Menu ini hanya dapat diakses oleh pimpinan/admin."],
        )

    def test_petugas_history_table_omits_dataframe_export_toolbar(self):
        fake_st = MagicMock()
        with patch.object(riwayat, "st", fake_st):
            riwayat._render_history_table(object(), is_petugas=True)

        fake_st.table.assert_called_once()
        fake_st.dataframe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
