# Skenario pengujian demo Sewain

## Pengujian otomatis

Jalankan dari folder proyek agar modul `core` ditemukan:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Tes database menggunakan SQLite sementara dan tidak mengubah database demo.

## Akun demo

| Peran | Username | Password |
|---|---|---|
| Petugas / Piket UKM 1 — Alvina Anggi | `alvina` | `alvina123` |
| Petugas / Piket UKM 2 — Mei Saroh | `meisaroh` | `meisaroh123` |
| Kepala / Divisi Logistik — Nailil Muna | `nailil` | `nailil123` |
| Owner / Ketua UKM — Ayu Wulandari | `ayu` | `ayu123` |

## Skenario manual multi-role

Jalankan `streamlit run app.py`, lalu uji:

| Skenario | Langkah | Hasil yang diharapkan |
|---|---|---|
| Login gagal | Masukkan username tidak terdaftar atau password salah. | Login ditolak dengan pesan spesifik; sidebar tidak tampil; percobaan masuk tercatat di audit log. |
| Daftar akun mandiri | Dari halaman login pilih Daftar Akun, lalu isi nama, username tanpa spasi, password minimal 6 karakter, dan konfirmasi yang cocok. | Form tidak menyediakan pilihan role; akun selalu dibuat sebagai `petugas`, password tersimpan sebagai SHA-256, dan pendaftaran tercatat di audit log. |
| Operasional Alvina dan Mei | Login bergantian menggunakan `alvina` dan `meisaroh`; buka Dashboard, Inventaris, Data Penyewa, Penyewaan Baru, Pengembalian, dan Riwayat Penyewaan. | Keduanya dapat melihat stok dan transaksi, mencatat penyewa, menyewakan/mengembalikan barang, mencetak nota PNG, dan mengganti sandi sendiri. Tidak ada akses KPI Owner, laporan, audit log, atau manajemen akun. |
| Petugas read-only master | Login sebagai `alvina`; buka Inventaris dan coba cari kontrol tambah/edit/hapus barang atau kategori. | Petugas hanya melihat daftar inventaris; kontrol perubahan master tidak ditampilkan. Pemanggilan aksi database petugas tetap ditolak dengan pesan akses ditolak. |
| Petugas membatalkan nota | Sebagai `alvina`, buka Riwayat dan pilih transaksi `Dipinjam`. | Tombol pembatalan tidak tersedia; jika aksi dicoba lewat fungsi database, tampil pesan akses ditolak dan stok tidak berubah. |
| Membuat penyewaan | Sebagai petugas, buat nota memakai NIM angka, barang tersedia, jumlah valid, dan tanggal kembali tidak lebih awal dari tanggal sewa. | Nota `Dipinjam` tercatat dengan `created_by`, stok berkurang, dan audit aktivitas/stock tersedia. Nota PNG dapat diunduh. |
| Pengembalian | Sebagai petugas, proses transaksi aktif menggunakan tanggal kembali yang valid. | Transaksi menjadi `Selesai`, `returned_by` tercatat, stok kembali, denda dihitung, dan aktivitas masuk audit log. |
| Kepala mengelola inventaris | Login sebagai `kepala`, lalu tambah, edit, dan hapus barang yang tidak sedang disewa. | Perubahan berhasil, stok/validasi tetap berlaku, dan perubahan inventaris tercatat. |
| Kepala membatalkan nota salah input | Login sebagai `nailil`, pilih nota `Dipinjam`, isi alasan pembatalan, lalu konfirmasi. | Status menjadi `Dibatalkan` tanpa menghapus transaksi; `canceled_by='nailil'` dan alasan tersimpan; stok dipulihkan tepat satu kali dan audit log bertambah. |
| Kepala mengelola akun | Sebagai `nailil`, buka Manajemen Akun Pengguna, buat akun dengan role `petugas`, `kepala`, atau `owner`, lalu ubah role akun lain. | Akun dan role tersimpan dengan validasi dan jejak audit. Kepala tidak dapat mengubah role akunnya sendiri. Menu ini tidak dapat dibuka petugas atau owner. |
| Owner KPI read-only | Login sebagai `ayu`; ubah periode pada Dasbor KPI Owner dan pilih tren harian/mingguan. | KPI, pendapatan denda, persentase pemanfaatan barang, tren, barang teratas, peringatan stok `<= 2`/habis `0`, dan CSV laporan mengikuti data; hanya menu KPI dan ganti sandi yang tersedia. |
| Owner akses operasional ditolak | Sebagai `ayu`, coba buka Dashboard Operasional, Inventaris, Data Penyewa, Penyewaan Baru, Pengembalian, Riwayat, Laporan, Audit Log, atau Manajemen Akun. | Halaman operasional tidak ada di navigasi dan penayangan langsung ditolak dengan pesan akses ditolak; data tidak berubah. |
| Filter dan ekspor CSV | Di Riwayat/Laporan, pilih periode serta status (`Semua`, `Dipinjam`, `Selesai`, atau `Dibatalkan`), lalu unduh CSV. | Isi CSV sesuai filter aktif; owner dapat mengunduh ringkasan KPI dan laporan secara read-only. |
| Migrasi database lama | Jalankan aplikasi pada database lama yang berisi transaksi/barang dan akun legacy. | Data barang/transaksi tetap ada, kolom pelacakan baru tersedia, akun bawaan lama (`admin`, `admin1`, `petugas`, `kepala`, `owner`, dan `wulan`) dihapus, lalu empat akun resmi disetel dengan nama, role, dan sandi awal yang benar. Akun pendaftaran lain tetap ada. |
