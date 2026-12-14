"""Cetak ringkasan laporan dan KPI dari database SQLite SEWAIN."""

import argparse
from datetime import date

from core import db
import laporan
import laporan_owner


def main(argv=None):
    today = date.today()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mulai",
        default=today.replace(day=1).isoformat(),
        help="Tanggal awal periode ISO (default: awal bulan ini)",
    )
    parser.add_argument(
        "--akhir",
        default=today.isoformat(),
        help="Tanggal akhir periode ISO (default: hari ini)",
    )
    args = parser.parse_args(argv)
    start = date.fromisoformat(args.mulai).isoformat()
    end = date.fromisoformat(args.akhir).isoformat()

    if not db.DB_PATH.is_file():
        parser.error(
            f"Database {db.DB_PATH} belum tersedia. Jalankan aplikasi atau isi_contoh.py terlebih dahulu."
        )
    heads = db.query(
        """SELECT id,nama_lengkap,username,role,status
        FROM users WHERE role='kepala' AND status='Aktif' ORDER BY id LIMIT 1"""
    )
    owners = db.query(
        """SELECT id,nama_lengkap,username,role,status
        FROM users WHERE role='owner' AND status='Aktif' ORDER BY id LIMIT 1"""
    )
    if not heads or not owners:
        parser.error("Akun Kepala dan Owner aktif harus tersedia untuk menjalankan rekap.")

    operational = laporan.rekap_operasional(start, end, heads[0])
    strategic = laporan_owner.rekap_owner(start, end, owners[0])
    print(f"Database : {db.DB_PATH}")
    print(f"Periode  : {start} s.d. {end}")
    print("\nLAPORAN OPERASIONAL")
    print(f"Transaksi total       : {operational['total_transaksi']}")
    print(f"Transaksi selesai     : {operational['transaksi_selesai']}")
    print(f"Transaksi dibatalkan  : {operational['transaksi_dibatalkan']}")
    print(f"Unit sedang disewa    : {operational['barang_disewa']}")
    print(f"Pendapatan sewa       : Rp{operational['total_sewa']:,}".replace(",", "."))
    print(f"Total denda           : Rp{operational['total_denda']:,}".replace(",", "."))
    print(
        f"Total pendapatan      : Rp{operational['total_pendapatan']:,}".replace(",", ".")
    )

    print("\nDASHBOARD KPI OWNER")
    print(f"Total unit inventaris : {strategic['total_inventaris']}")
    print(f"Total penyewaan       : {strategic['total_transaksi']}")
    print(
        "Pendapatan sewa      : "
        f"Rp{strategic['total_pendapatan_sewa']:,}".replace(",", ".")
    )
    print(f"Pendapatan denda      : Rp{strategic['total_denda']:,}".replace(",", "."))
    print(f"Pemanfaatan inventaris: {strategic['persentase_pemanfaatan']:.1f}%")
    print("Status transaksi     :", strategic["status_transaksi"])
    print(f"Barang dengan stok <=2: {strategic['stok_menipis']}")
    print(
        "Total pada rincian/CSV: "
        f"Rp{sum(row['total_pendapatan'] for row in strategic['transaksi']):,}"
        .replace(",", ".")
    )
    print(
        "Kolom CSV Owner      :",
        ", ".join(laporan_owner.KOLOM_CSV_OWNER),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
