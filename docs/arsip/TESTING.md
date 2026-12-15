# Skenario pengujian demo Sewain

## Pengujian otomatis

Pasang dependensi uji (termasuk kebutuhan aplikasi) lalu jalankan pytest dari
folder proyek agar seluruh tes, termasuk dua file seed di root, ditemukan:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-uji.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Tes seed juga dapat dijalankan tanpa paket pytest dengan runner bawaan Python:

```powershell
python -m unittest -v test_seed_transaksi test_seed_owner_kpi
```

Suite unittest aplikasi yang telah ada di `tests/` dapat dijalankan terpisah:

```powershell
python -m unittest discover -s tests -v
```

Semua tes database menggunakan SQLite sementara dan tidak mengubah database demo.

## Akun demo

| Peran | Username | Password |
|---|---|---|
| Petugas / Piket UKM 1 — Alvina Anggi | `alvina` | `alvina123` |
| Petugas / Piket UKM 2 — Mei Saroh | `meisaroh` | `meisaroh123` |
| Kepala / Divisi Logistik — Nailil Muna | `nailil` | `nailil123` |
| Owner / Ketua UKM — Ayu Wulandari | `ayu` | `ayu123` |

## Rekap black-box testing

Hasil berikut berasal dari pengujian workflow pada database SQLite sementara
serta pemeriksaan UI lokal. Suite `python -m pytest -q` telah dijalankan ulang
setelah sinkronisasi; **46 tes lulus**.
Screenshot UI disimpan di `../screenshot/uji/` dan hanya berisi data simulasi.

| No. | Masukan dan langkah | Hasil yang diharapkan | Hasil aktual | Status | Bukti |
|---:|---|---|---|---|---|
| 1 | Login dengan `ayu` / `ayu123`. | Owner masuk ke dashboard tanpa menu operasional. | Login berhasil; hanya menu Dasbor KPI Owner tampil. | LULUS | `test_default_accounts_use_sha256_and_expected_roles`; [evidence_owner_dashboard.png](../screenshot/uji/evidence_owner_dashboard.png) |
| 2 | Login dengan username yang tidak terdaftar. | Login ditolak dan alasan tampil. | Login ditolak dengan pesan “Username tidak ditemukan.” | LULUS | `test_login_failure_is_logged_for_unknown_and_known_users`; [evidence_login_failed.png](../screenshot/uji/evidence_login_failed.png) |
| 3 | Daftarkan akun baru dengan nama, username, dan password valid. | Akun dibuat sebagai Petugas dan sandi tersimpan sebagai hash. | Akun Petugas berhasil dibuat; hash diuji tidak sama dengan password teks biasa. | LULUS | `test_registration_and_self_service_password_change_are_audited` |
| 4 | Ganti sandi memakai sandi saat ini yang salah. | Perubahan ditolak dan sandi lama tetap berlaku. | Fungsi mengembalikan kesalahan “Password saat ini salah.” | LULUS | `test_registration_and_self_service_password_change_are_audited` |
| 5 | Konfirmasi sandi baru dengan nilai berbeda. | Perubahan ditolak. | Konfirmasi tidak cocok ditolak sebelum sandi berubah. | LULUS | `test_registration_and_self_service_password_change_are_audited` |
| 6 | Sebagai Petugas, panggil pembatalan transaksi aktif. | Akses ditolak; transaksi dan stok tidak berubah. | Petugas ditolak; status transaksi tetap dan stok hanya pulih pada pembatalan resmi. | LULUS | `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock`; [evidence_petugas_history.png](../screenshot/uji/evidence_petugas_history.png) |
| 7 | Sebagai Kepala, batalkan transaksi aktif dengan alasan. | Status batal, pelaku/waktu/alasan tersimpan, stok kembali sekali. | Semua jejak pembatalan tersimpan dan stok pulih. | LULUS | `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock`; [evidence_cancelled_history_row.png](../screenshot/uji/evidence_cancelled_history_row.png) |
| 8 | Batalkan transaksi tanpa mengisi alasan. | Aksi ditolak dan transaksi tidak berubah. | Database menolak alasan kosong. | LULUS | `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock` |
| 9 | Owner membuka periode yang berisi transaksi batal. | Transaksi tetap terlihat, tetapi pendapatannya nol. | KPI pendapatan mengecualikan transaksi batal; status batal tetap masuk hitungan transaksi. | LULUS | `test_owner_is_read_only_and_owner_metrics_are_period_filtered`; [evidence_owner_transactions.png](../screenshot/uji/evidence_owner_transactions.png) |
| 10 | Owner mencoba membuat transaksi, mengelola akun, dan mengubah inventaris. | Semua aksi ditolak oleh pemeriksaan sisi database. | Seluruh operasi mutasi ditolak untuk role Owner. | LULUS | `test_owner_is_read_only_and_owner_metrics_are_period_filtered` |
| 11 | Pilih rentang laporan untuk perbandingan Owner. | Bulan penuh dibandingkan dengan bulan penuh sebelumnya; bulan berjalan sampai tanggal ini dibandingkan sampai tanggal kalender yang sama; rentang biasa memakai durasi sama. | Periode sebelumnya mengikuti jenis rentang dan tidak menghasilkan selisih hari yang keliru. | LULUS | `test_owner_comparison_uses_calendar_months_and_month_to_date`; [evidence_owner_comparison.png](../screenshot/uji/evidence_owner_comparison.png) |
| 12 | Bandingkan KPI pendapatan, tren, tabel transaksi, dan isi CSV. | Total menggunakan transaksi dan aturan perhitungan yang sama. | Jumlah tabel, tren, dan CSV sama dengan KPI untuk pendapatan periode. | LULUS | `test_owner_is_read_only_and_owner_metrics_are_period_filtered` |
| 13 | Inisialisasi database demo yang baru. | Data fiktif mencakup dua periode dan satu transaksi batal dengan jejak lengkap. | Dua periode terisi; transaksi batal memiliki pembuat, pembatal, waktu, dan alasan. | LULUS | `test_new_database_seeds_simulated_transactions_across_periods`; [evidence_cancelled_history_row.png](../screenshot/uji/evidence_cancelled_history_row.png) |
| 14 | Sebagai Petugas, tambah/edit/hapus inventaris atau kategori. | Aksi master data ditolak. | Operasi tambah, ubah, dan hapus ditolak untuk Petugas. | LULUS | `test_petugas_cannot_change_master_inventory` |
| 15 | Ubah role/status akun lalu gunakan sesi lama. | Sesi lama tidak dapat menjalankan aksi setelah role berubah/nonaktif. | Sesi kedaluwarsa ditolak oleh pemeriksaan role dan status aktif di database. | LULUS | `test_kepala_can_manage_accounts_and_stale_role_is_rejected`; `test_status_and_single_active_role_are_enforced` |
| 16 | Migrasikan database legacy yang berisi transaksi. | Data bisnis dipertahankan dan kolom pelacakan tersedia. | Transaksi lama tetap ada; skema pelacakan pembatalan ditambahkan. | LULUS | `test_legacy_database_migration_preserves_business_rows_and_seeds_accounts` |
| 17 | Kembalikan transaksi terlambat dengan tanggal valid. | Status selesai, pelaku tercatat, denda sesuai periode. | Pengembalian, nama petugas, dan denda tercatat sesuai perhitungan. | LULUS | `test_return_records_actor_and_period_metrics` |

Screenshot di atas adalah bukti tampilan lokal. Jalankan ulang suite setelah
perubahan kode dan ambil screenshot baru sebelum digunakan sebagai bukti
pengumpulan final.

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
