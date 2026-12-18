# Screenshot UAS SEWAIN

Folder screenshot dokumentasi yang kanonis adalah
[`docs/screenshot/`](../docs/screenshot/README.md); gambar panduan berada pada
`docs/screenshot/panduan/` dan bukti pengujian pada `docs/screenshot/uji/`.
README ini dipertahankan sebagai rujukan lama. Jangan menaruh password rahasia,
data nyata, atau database lokal pada folder screenshot.

## Daftar gambar wajib

| Berkas | Halaman/langkah tangkapan layar |
|---|---|
| `01_login.png` | Form Login, tombol masuk, dan akun aktif yang diuji. |
| `02_dashboard_petugas.png` | Dashboard Petugas beserta ringkasan operasional. |
| `03_inventaris.png` | Daftar Inventaris beserta stok tersedia, jumlah, dan harga. |
| `04_penyewaan_baru_nota.png` | Form Penyewaan Baru serta nota PNG hasil transaksi. |
| `05_pengembalian.png` | Proses pengembalian, kondisi barang, denda, dan bukti PNG. |
| `06_riwayat_penyewaan.png` | Filter riwayat, status, jejak pembuat/pengembalian/pembatalan. |
| `07_manajemen_akun_serah_terima.png` | Manajemen Akun, status, dan tab Serah Terima Jabatan. |
| `08_log_aktivitas.png` | Log Aktivitas dan tombol unduh CSV. |
| `09_dashboard_kpi_owner.png` | Dashboard KPI Owner, filter, grafik, tabel prioritas, dan ekspor CSV. |

## Cara mengambil screenshot

1. Ikuti petunjuk di [`docs/screenshot/README.md`](../docs/screenshot/README.md).
2. Script Playwright menyimpan tangkapan ke `docs/screenshot/panduan/`.
3. Gambar valid tidak ditimpa kecuali opsi `--overwrite` digunakan.

## Ekspor ERD ke PNG

1. Buka `../docs/erd-sewain.drawio` melalui Draw.io/app.diagrams.net atau
   ekstensi Draw.io di VS Code.
2. Pilih **Arrange > Layout** atau atur posisi agar semua entitas terbaca.
3. Pilih **File > Export as > PNG**.
4. Simpan ekspor sebagai `../docs/erd-sewain.png` bila PNG diperlukan pada
   lampiran presentasi/PDF.
5. Gunakan ukuran ekspor lebar, latar transparan, dan skala minimal 200% agar teks
   kolom terbaca.
