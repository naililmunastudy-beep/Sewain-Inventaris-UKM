"""Tambahkan tiga bulan transaksi fiktif untuk mengisi KPI Owner SEWAIN."""

from calendar import monthrange
from datetime import date, timedelta

from core import db
import data_awal
from seed_transaksi import _actor, _bulan_bergeser, _complete_loan, _ensure_loan


PREFIX_CATATAN = "SEED-KPI-v1"
BARANG_POPULER = ("AUD-902", "LOG-902", "KOM-901", "LGT-901")


def _tanggal_periode(akhir, month_offset, day):
    bulan = _bulan_bergeser(akhir.replace(day=1), month_offset)
    last_day = monthrange(bulan.year, bulan.month)[1]
    result = bulan.replace(day=min(day, last_day))
    return min(result, akhir) if month_offset == 0 else result


def isi_skenario(hari=None):
    """Buat penyewaan selesai/denda dan nota batal pada bulan berjalan dan dua bulan lalu."""
    hari = hari or date.today()
    data_awal.isi()
    petugas = _actor("alvina")
    petugas_kedua = _actor("meisaroh")
    kepala = _actor("nailil")
    hasil = []

    for offset in (-2, -1, 0):
        requested_days = (3, 8, 12, 14)
        scenarios = []
        return_offsets = (2, 4, 5)
        for scenario_index, requested_day in enumerate(requested_days):
            candidate = _tanggal_periode(hari, offset, requested_day)
            if offset == 0 and scenario_index < len(return_offsets):
                latest_return = hari - timedelta(days=return_offsets[scenario_index])
                if candidate > latest_return:
                    candidate = latest_return
                if candidate.month != hari.month:
                    continue
            scenarios.append((scenario_index, candidate))

        for scenario_index, start in scenarios:
            key = f"{start:%Y%m}-{scenario_index + 1:02d}"
            note = f"{PREFIX_CATATAN}:{key}"
            due = start + timedelta(days=2)
            item_code = BARANG_POPULER[scenario_index % len(BARANG_POPULER)]
            loan = _ensure_loan(
                note,
                f"260900{(scenario_index % 6) + 1}",
                start,
                due,
                ((item_code, 1 + (scenario_index % 2)),),
                petugas,
            )
            if scenario_index == len(requested_days) - 1:
                if loan["status"] == "Dipinjam":
                    db.cancel_loan(
                        loan["id"],
                        "Data simulasi: peminjaman ganda dibatalkan Kepala.",
                        actor=kepala,
                    )
                elif loan["status"] != "Dibatalkan":
                    raise RuntimeError(f"Nota KPI {loan['kode']} bukan nota batal.")
            else:
                late_days = 0 if scenario_index % 2 == 0 else scenario_index + 1
                _complete_loan(
                    loan,
                    due + timedelta(days=late_days),
                    petugas_kedua,
                )
            hasil.append(db.query(
                "SELECT id,kode,status,created_by,canceled_by FROM peminjaman WHERE id=?",
                (loan["id"],),
            )[0])
    return {
        "transaksi": len(hasil),
        "status": {
            status: sum(row["status"] == status for row in hasil)
            for status in ("Dipinjam", "Selesai", "Dibatalkan")
        },
        "rentang": [
            _bulan_bergeser(hari.replace(day=1), -2).isoformat(),
            hari.isoformat(),
        ],
    }


if __name__ == "__main__":
    print(isi_skenario())
