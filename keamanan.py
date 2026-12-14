"""Helper autentikasi dan keamanan akun SEWAIN."""

import hashlib
import hmac


def hash_password(password):
    """Hash sandi dengan SHA-256 untuk kompatibilitas database SEWAIN."""
    return hashlib.sha256(str(password).encode("utf-8")).hexdigest()


def verify_password(password, password_hash):
    """Bandingkan sandi dengan hash tersimpan tanpa perbandingan waktu variabel."""
    if not isinstance(password_hash, str):
        return False
    return hmac.compare_digest(hash_password(password), password_hash)


def validasi_login(username, password):
    """Autentikasi hanya mengembalikan akun berstatus Aktif."""
    from core.db import verify_user

    return verify_user(username, password)


def ganti_password_sendiri(
    actor, password_saat_ini, password_baru, konfirmasi_password
):
    """Verifikasi sandi saat ini sebelum memperbarui sandi akun sendiri."""
    from core.db import change_password

    return change_password(
        actor,
        password_saat_ini,
        password_baru,
        konfirmasi_password,
    )


def catat_aktivitas(actor, aksi, detail=""):
    """Catat aktivitas akun yang aktif pada audit log."""
    from core.db import record_activity

    return record_activity(actor, aksi, detail)
