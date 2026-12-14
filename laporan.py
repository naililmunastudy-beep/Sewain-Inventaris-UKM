"""Rekap laporan operasional Divisi Logistik."""

from datetime import date

from core import db


def rekap_operasional(tanggal_mulai, tanggal_akhir, actor):
    """Ambil ringkasan operasional periode, khusus untuk akun Kepala aktif."""
    db.assert_role(actor, {"kepala"})
    try:
        mulai = date.fromisoformat(str(tanggal_mulai))
        akhir = date.fromisoformat(str(tanggal_akhir))
    except (TypeError, ValueError) as error:
        raise ValueError("Periode tanggal tidak valid.") from error
    if mulai > akhir:
        raise ValueError("Tanggal mulai tidak boleh melewati tanggal akhir.")
    return db.dashboard_stats(mulai.isoformat(), akhir.isoformat())


def ekspor_csv(frame):
    """Ekspor rekap yang telah difilter dengan encoding yang ramah spreadsheet."""
    return frame.to_csv(index=False).encode("utf-8-sig")
