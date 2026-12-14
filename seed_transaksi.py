"""Tambahkan skenario transaksi penyewaan fiktif SEWAIN secara idempoten."""

from calendar import monthrange
from datetime import date, timedelta

from core import db
import data_awal


PREFIX_CATATAN = "SEED-TRANSAKSI-v1"


def _bulan_bergeser(hari, selisih):
    month_index = hari.year * 12 + hari.month - 1 + selisih
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    return date(year, month, min(hari.day, monthrange(year, month)[1]))


def _actor(username):
    user = db.query(
        "SELECT id,nama_lengkap,username,role,status FROM users WHERE username=?",
        (username,),
    )
    if not user or user[0]["status"] != "Aktif":
        raise RuntimeError(f"Akun demo {username!r} harus tersedia dan Aktif.")
    return user[0]


def _loan_for_note(note):
    rows = db.query(
        "SELECT id,kode,status,catatan FROM peminjaman WHERE catatan=?",
        (note,),
    )
    return rows[0] if rows else None


def _ensure_loan(note, nim, start_date, due_date, item_codes, actor):
    loan = _loan_for_note(note)
    if loan:
        return loan
    student = db.get_student_by_nim(nim)
    if student is None:
        raise RuntimeError(f"Penyewa simulasi dengan NIM {nim} belum tersedia.")
    items = []
    for code, quantity in item_codes:
        rows = db.query("SELECT id FROM inventaris WHERE kode=?", (code,))
        if not rows:
            raise RuntimeError(f"Barang simulasi {code} belum tersedia.")
        items.append((rows[0]["id"], quantity))
    code = db.create_loan(
        student["id"],
        start_date.isoformat(),
        due_date.isoformat(),
        items,
        catatan=note,
        actor=actor,
    )
    return db.query(
        "SELECT id,kode,status,catatan FROM peminjaman WHERE kode=?", (code,)
    )[0]


def _complete_loan(loan, return_date, actor):
    if loan["status"] == "Dipinjam":
        return db.return_loan(loan["id"], return_date.isoformat(), actor=actor)
    if loan["status"] == "Selesai":
        row = db.query(
            """SELECT lama_terlambat,total_denda FROM pengembalian
            WHERE peminjaman_id=?""",
            (loan["id"],),
        )
        if not row:
            raise RuntimeError(f"Riwayat pengembalian nota {loan['kode']} tidak ada.")
        return row[0]
    raise RuntimeError(f"Status nota {loan['kode']} tidak sesuai skenario selesai.")


def isi_transaksi(hari=None):
    """Buat nota aktif, selesai tepat waktu, terlambat, dan batal oleh Kepala."""
    hari = hari or date.today()
    data_awal.isi()
    petugas = _actor("alvina")
    petugas_kedua = _actor("meisaroh")
    kepala = _actor("nailil")
    bulan_lalu = _bulan_bergeser(hari.replace(day=1), -1)
    dua_bulan_lalu = _bulan_bergeser(hari.replace(day=1), -2)

    scenarios = (
        {
            "key": "aktif",
            "nim": "2609001",
            "start": hari,
            "duration": 5,
            "return_after": None,
            "items": (("AUD-901", 1),),
            "creator": petugas,
        },
        {
            "key": "selesai-tepat-waktu",
            "nim": "2609002",
            "start": bulan_lalu.replace(day=5),
            "duration": 3,
            "return_after": 0,
            "items": (("VIS-901", 1),),
            "creator": petugas,
        },
        {
            "key": "selesai-terlambat",
            "nim": "2609003",
            "start": dua_bulan_lalu.replace(day=10),
            "duration": 2,
            "return_after": 3,
            "items": (("FTG-901", 1),),
            "creator": petugas_kedua,
        },
        {
            "key": "dibatalkan-kepala",
            "nim": "2609004",
            "start": hari.replace(day=min(2, hari.day)),
            "duration": 4,
            "return_after": "cancel",
            "items": (("LOG-901", 1),),
            "creator": petugas,
        },
    )

    results = []
    for scenario in scenarios:
        note = f"{PREFIX_CATATAN}:{scenario['key']}"
        start = scenario["start"]
        due = start + timedelta(days=scenario["duration"])
        loan = _ensure_loan(
            note,
            scenario["nim"],
            start,
            due,
            scenario["items"],
            scenario["creator"],
        )
        outcome = scenario["return_after"]
        if outcome == "cancel":
            if loan["status"] == "Dipinjam":
                db.cancel_loan(
                    loan["id"],
                    "Data simulasi: perubahan jadwal kegiatan UKM.",
                    actor=kepala,
                )
            elif loan["status"] != "Dibatalkan":
                raise RuntimeError(f"Nota {loan['kode']} bukan nota batal.")
        elif outcome is not None:
            _complete_loan(loan, due + timedelta(days=outcome), petugas_kedua)
        elif loan["status"] != "Dipinjam":
            raise RuntimeError(f"Nota aktif {loan['kode']} berubah status.")
        results.append(db.query(
            "SELECT id,kode,status,created_by,canceled_by FROM peminjaman WHERE id=?",
            (loan["id"],),
        )[0])
    return results


if __name__ == "__main__":
    for transaksi in isi_transaksi():
        print(transaksi)
