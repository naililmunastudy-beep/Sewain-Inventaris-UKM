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
| Operasional Alvina dan Mei | Login bergantian menggunakan `alvina` dan `meisaroh`; buka Dashboard, Inventaris, Data Penyewa, Penyewaan Baru, Pengembalian, dan Riwayat Penyewaan. | Sidebar hanya menampilkan enam menu tersebut secara berurutan. Dashboard berisi stok tersedia/total unit, unit dipinjam, transaksi periode ini, dan keterlambatan tanpa kartu pendapatan. Keduanya dapat mencatat penyewa, menyewakan/mengembalikan barang, mencetak nota PNG, dan mengganti sandi sendiri. |
| Petugas read-only master | Login sebagai `alvina`; buka Inventaris dan coba cari kontrol tambah/edit/hapus barang atau kategori. | Petugas hanya melihat daftar inventaris dan kategori; kontrol perubahan master tidak ditampilkan. Pemanggilan aksi database petugas tetap ditolak dengan pesan akses ditolak. |
| Petugas membatalkan nota dan ekspor | Sebagai `alvina`, buka Riwayat dengan transaksi `Dipinjam`. | Tombol pembatalan dan unduh CSV tidak tersedia; catatan untuk melapor kepada Kepala Divisi Logistik tampil. Nota transaksi tetap dapat diunduh. Jika aksi batal dicoba lewat fungsi database, tampil pesan akses ditolak dan stok tidak berubah. |
| Membuat penyewaan | Sebagai petugas, buat nota memakai NIM angka, barang tersedia, jumlah valid, dan tanggal kembali tidak lebih awal dari tanggal sewa. | Nota `Dipinjam` tercatat dengan `created_by`, stok berkurang, dan audit aktivitas/stock tersedia. Nota PNG dapat diunduh. |
| Pengembalian | Sebagai petugas, proses transaksi aktif menggunakan tanggal kembali yang valid. | Transaksi menjadi `Selesai`, `returned_by` tercatat, stok kembali, denda dihitung, dan aktivitas masuk audit log. |
| Kepala mengelola inventaris | Login sebagai `kepala`, lalu tambah, edit, dan hapus barang yang tidak sedang disewa. | Perubahan berhasil, stok/validasi tetap berlaku, dan perubahan inventaris tercatat. |
| Kepala membatalkan nota salah input | Login sebagai `nailil`, pilih nota `Dipinjam`, isi alasan pembatalan, lalu konfirmasi. | Status menjadi `Dibatalkan` tanpa menghapus transaksi; `canceled_by='nailil'` dan alasan tersimpan; stok dipulihkan tepat satu kali dan audit log bertambah. |
| Kepala mengelola akun | Sebagai `nailil`, buka Manajemen Akun Pengguna, buat akun dengan role `petugas`, `kepala`, atau `owner`, lalu ubah role akun lain. | Akun dan role tersimpan dengan validasi dan jejak audit. Kepala tidak dapat mengubah role akunnya sendiri. Menu ini tidak dapat dibuka petugas atau owner. |
| Owner KPI read-only | Login sebagai `ayu`; ubah periode pada Dasbor KPI Owner dan pilih tren harian/mingguan. | KPI, pendapatan denda, persentase pemanfaatan barang, tren, barang teratas, peringatan stok `<= 2`/habis `0`, dan CSV laporan mengikuti data; hanya menu KPI dan ganti sandi yang tersedia. |
| Owner akses operasional ditolak | Sebagai `ayu`, coba buka Dashboard Operasional, Inventaris, Data Penyewa, Penyewaan Baru, Pengembalian, Riwayat, Laporan, Audit Log, atau Manajemen Akun. | Halaman operasional tidak ada di navigasi dan penayangan langsung ditolak dengan pesan akses ditolak; data tidak berubah. |
| Filter dan ekspor CSV | Sebagai Kepala, di Riwayat/Laporan pilih periode serta status (`Semua`, `Dipinjam`, `Selesai`, atau `Dibatalkan`), lalu unduh CSV. | Isi CSV sesuai filter aktif. Petugas dapat memfilter dan melihat Riwayat, tetapi tidak dapat mengunduh CSV; Owner hanya dapat mengunduh ringkasan KPI/laporan yang tersedia secara read-only. |
| Migrasi database lama | Jalankan aplikasi pada database lama yang berisi transaksi/barang dan akun legacy. | Data barang/transaksi tetap ada, kolom pelacakan baru tersedia, akun bawaan lama (`admin`, `admin1`, `petugas`, `kepala`, `owner`, dan `wulan`) dihapus, lalu empat akun resmi disetel dengan nama, role, dan sandi awal yang benar. Akun pendaftaran lain tetap ada. |

## Skenario regenerasi kepengurusan & single active role

| Skenario | Langkah | Hasil yang diharapkan |
|---|---|---|
| Serah terima Owner | Login sebagai `nailil`, buka **Manajemen Akun Pengguna > Ubah Role & Serah Terima Jabatan**, pilih akun ketua baru, lalu ubah role menjadi `owner`. | Akun `ayu` lama dinonaktifkan, akun ketua baru aktif sebagai satu-satunya `owner`, dan audit mencatat nama pejabat lama serta baru. Pesan sukses serah terima Owner tampil. |
| Serah terima Kepala | Login sebagai `nailil`, pilih akun pengganti aktif di tab serah terima, ubah role menjadi `kepala`, lalu konfirmasi. | Akun `nailil` dinonaktifkan, akun pengganti aktif sebagai satu-satunya `kepala`, audit mencatat serah terima, dan sesi Nailil langsung dibersihkan lalu aplikasi kembali ke halaman login. |
| Penonaktifan Petugas lama | Login sebagai Kepala aktif, buka **Status Akun**, pilih petugas lama, ubah status menjadi `Nonaktif`, lalu simpan. | Akun petugas tidak dapat login dan sesi aktifnya otomatis ditolak saat reload; transaksi lama, kolom pelaku, serta nama di audit log tetap utuh. |
| Pengaktifan kembali Petugas | Pada tab **Status Akun**, pilih petugas yang `Nonaktif` dan ubah status menjadi `Aktif`. | Petugas dapat login kembali tanpa membuat atau menghapus baris akun lama. Perubahan status tercatat di audit log. |
| Login akun Nonaktif | Coba login memakai akun yang telah dinonaktifkan. | Login ditolak dengan pesan demisioner: akun dinonaktifkan dan pengguna diminta menghubungi Kepala Divisi Logistik aktif. |
| Pembatasan pemegang jabatan | Tambah atau ubah beberapa akun menjadi `owner`/`kepala`. | Database tidak pernah memiliki lebih dari satu akun aktif pada masing-masing role `owner` dan `kepala`. Akun pemegang lama tetap tersimpan dengan status `Nonaktif`. |
| Histori tetap utuh | Setelah serah terima Owner/Kepala atau penonaktifan Petugas, buka Riwayat, Laporan, dan Log Aktivitas. | Nama pengguna lama tetap muncul pada `Dibuat oleh`, `Dikembalikan oleh`, `Dibatalkan oleh`, dan audit log lama; proses regenerasi tidak menghapus riwayat transaksi. |
| Daftar pengurus baru langsung | Di tab Serah Terima Jabatan, pilih sumber **Daftarkan Pengurus Baru Langsung**, isi nama, username baru, dan password, lalu proses transfer untuk Owner atau Kepala. | Username duplikat ditolak, akun baru tersimpan langsung sebagai Owner/Kepala aktif, pejabat lama dinonaktifkan, dan audit mencatat nama A serta nama B. Transfer Kepala memicu auto-logout. |
| Promosi petugas aktif | Di tab Serah Terima Jabatan, pilih sumber **Pilih dari Petugas Aktif yang Sudah Ada**, pilih staf, lalu proses transfer. | Role petugas terpilih berubah menjadi Owner/Kepala aktif, pejabat lama dinonaktifkan, dan audit mencatat nama kedua pejabat. Transfer Kepala memicu auto-logout. |
