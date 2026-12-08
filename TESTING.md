# Skenario pengujian demo UAS Sewain

Jalankan pengujian otomatis dari folder proyek:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Database pengujian dibuat terpisah di direktori sementara; database demo tidak
diubah. Untuk pengujian manual, jalankan `streamlit run app.py` dan gunakan:

| Skenario | Langkah | Hasil yang diharapkan |
|---|---|---|
| Login dengan sandi salah | Masuk menggunakan `admin` dan sandi yang salah. | Login ditolak dengan pesan kesalahan; menu aplikasi tidak tampil. |
| Daftar akun | Daftarkan nama, username baru, password minimal 6 karakter, dan konfirmasi yang sama. Simpan kode pemulihan yang ditampilkan. | Akun tersimpan sebagai `petugas`; password dan kode pemulihan disimpan dalam bentuk hash SHA-256; pengguna dapat login. |
| Lupa password | Di halaman login, masukkan username, kode pemulihan, password baru, dan konfirmasinya. Coba gunakan kode yang sama lagi. | Password berubah dan kode pemulihan dirotasi; kode lama ditolak. Akun bawaan tanpa kode pemulihan hanya dapat direset oleh Admin. |
| Hak akses petugas | Login sebagai `petugas` / `petugas123`, buka Riwayat, lalu coba batalkan nota aktif; coba pula hapus inventaris. | Kedua aksi ditolak dengan pesan “Akses ditolak: Hanya Admin yang memiliki izin untuk aksi ini.”; data dan stok tidak berubah. |
| Catat sewa & pengurangan stok | Sebagai petugas, pilih penyewa, barang tersedia, jumlah, dan tanggal kembali yang tidak lebih awal dari tanggal sewa. Simpan nota. | Nota dibuat dengan status `Dipinjam`, `created_by` terisi, stok tersedia turun sesuai jumlah, serta audit transaksi dan perubahan stok tercatat. |
| Pembatalan nota & pengembalian stok | Sebagai admin, batalkan nota aktif dengan alasan yang diisi. | Nota tetap ada di riwayat dengan status `Dibatalkan`; alasan dan `canceled_by` tersimpan, stok kembali, dan audit pembatalan tercatat. |
| Pengembalian | Sebagai petugas, proses pengembalian nota aktif dengan tanggal kembali yang valid. | Status menjadi `Selesai`, `returned_by` terisi, stok kembali, denda dihitung, dan aktivitas tercatat. |
| Filter periode dasbor | Pilih tanggal mulai dan akhir, lalu cocokkan kartu metrik dengan seluruh baris transaksi pada periode tersebut. | Total transaksi, barang aktif disewa, selesai, batal, dan denda mengikuti transaksi dengan tanggal sewa dalam rentang yang dipilih. Rentang terbalik ditolak. |
| Unduh CSV | Di Riwayat, pilih status dan cari nama/kode; unduh CSV. Di Laporan, pilih periode lalu unduh CSV penyewaan. | Berkas CSV UTF-8 memuat data yang sama dengan hasil filter/tabel yang ditampilkan. |
| Database baru | Jalankan aplikasi dengan database `core/sewain.db` yang belum ada. | Tabel, kategori/inventaris contoh, akun admin, dan akun petugas dibuat otomatis; rerun berikutnya tidak mengembalikan stok yang telah berubah. |

Akun bawaan untuk demo:

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Petugas | `petugas` | `petugas123` |

