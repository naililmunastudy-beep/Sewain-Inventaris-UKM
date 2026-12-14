"""Orkestrasi pengisian database demo SEWAIN secara idempoten."""

from datetime import date

import data_awal
import seed_owner_kpi
import seed_transaksi


def isi(hari=None):
    hari = hari or date.today()
    master = data_awal.isi()
    transaksi = seed_transaksi.isi_transaksi(hari)
    kpi = seed_owner_kpi.isi_skenario(hari)
    return {
        "master": master,
        "transaksi": len(transaksi),
        "kpi": kpi,
    }


if __name__ == "__main__":
    print(isi())
