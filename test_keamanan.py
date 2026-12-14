import hashlib

import pytest

from core import db
import keamanan


def test_login_valid_salah_dan_akun_nonaktif_ditolak(sewain_db):
    petugas = keamanan.validasi_login("alvina", "alvina123")
    assert petugas["role"] == "petugas"
    assert keamanan.validasi_login("alvina", "password-salah") is None
    assert keamanan.validasi_login("username_tidak_ada", "apa saja") is None

    db.set_user_status("alvina", "Nonaktif", sewain_db["kepala"])
    assert keamanan.validasi_login("alvina", "alvina123") is None
    assert db.query(
        "SELECT status FROM users WHERE username='alvina'"
    )[0]["status"] == "Nonaktif"


def test_password_tersimpan_sebagai_hash_dan_ganti_sandi_dicatat(sewain_db):
    user = sewain_db["petugas"]
    old_password = "alvina123"
    stored_hash = db.query(
        "SELECT password_hash FROM users WHERE username='alvina'"
    )[0]["password_hash"]
    assert stored_hash != old_password
    assert stored_hash == hashlib.sha256(old_password.encode()).hexdigest()
    assert len(stored_hash) == 64

    with pytest.raises(ValueError, match="Password saat ini salah"):
        keamanan.ganti_password_sendiri(
            user, "salah-password", "password-baru-123", "password-baru-123"
        )
    with pytest.raises(ValueError, match="Konfirmasi password baru tidak cocok"):
        keamanan.ganti_password_sendiri(
            user, old_password, "password-baru-123", "konfirmasi-berbeda"
        )
    assert db.query(
        "SELECT password_hash FROM users WHERE username='alvina'"
    )[0]["password_hash"] == stored_hash

    keamanan.ganti_password_sendiri(
        user, old_password, "password-baru-123", "password-baru-123"
    )
    changed_hash = db.query(
        "SELECT password_hash FROM users WHERE username='alvina'"
    )[0]["password_hash"]
    assert changed_hash == hashlib.sha256(b"password-baru-123").hexdigest()
    assert keamanan.validasi_login("alvina", old_password) is None
    assert keamanan.validasi_login("alvina", "password-baru-123")["id"] == user["id"]

    audit = db.query(
        """SELECT aksi FROM audit_logs WHERE username='alvina'
        ORDER BY id"""
    )
    actions = [row["aksi"] for row in audit]
    assert "login_berhasil" in actions
    assert "login_gagal" in actions
    assert "password_diubah" in actions
