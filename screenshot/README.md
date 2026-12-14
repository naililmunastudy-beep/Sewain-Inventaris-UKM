# Screenshot UAS SEWAIN

Folder ini menyiapkan tempat tangkapan layar aplikasi yang dijalankan
(`streamlit run app.py`). Jangan menaruh password rahasia, data nyata, atau
database lokal pada folder ini.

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

1. Jalankan aplikasi lokal dan login dengan akun demo yang sesuai.
2. Gunakan data simulasi, pastikan URL dan halaman telah terbuka penuh.
3. Ambil tangkapan layar dengan pembesaran browser yang wajar.
4. Simpan file persis dengan nama pada tabel di atas.
5. Perbarui nama file pada referensi panduan jika nama baru dipakai.

## Ekspor ERD ke PNG

1. Buka `../docs/erd-sewain.drawio` melalui Draw.io/app.diagrams.net atau
   ekstensi Draw.io di VS Code.
2. Pilih **Arrange > Layout** atau atur posisi agar semua entitas terbaca.
3. Pilih **File > Export as > PNG**.
4. Simpan ekspor sebagai `../docs/erd-sewain.png` bila PNG diperlukan pada
   lampiran presentasi/PDF.
5. Gunakan ukuran ekspor lebar, latar transparan, dan skala minimal 200% agar teks
   kolom terbaca.
