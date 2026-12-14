# Hasil Pengujian SEWAIN

Semua uji memakai data simulasi. Jalankan otomatisasi dari root proyek:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tes backend menggunakan SQLite sementara. Bukti visual yang tersedia berada di
`tests/evidence_*.png`. Hasil aktual untuk instalasi bersih pada mesin lain dan
URL live harus diisi setelah dilakukan; repositori ini belum memiliki URL live.

| No. | Kondisi awal dan langkah/input | Hasil yang diharapkan | Hasil aktual/status | Bukti |
|---:|---|---|---|---|
| 1 | Login `ayu` dengan password benar. | Owner aktif berhasil masuk ke Dasbor KPI saja. | Lulus; diverifikasi pada uji akun dan role. | `test_default_accounts_use_sha256_and_expected_roles`; `evidence_owner_dashboard.png` |
| 2 | Login username tidak terdaftar. | Login ditolak dan kegagalan tercatat. | Lulus; username tidak dikenal ditolak. | `test_login_failure_is_logged_for_unknown_and_known_users` |
| 3 | Login akun aktif dengan password salah. | Login ditolak dan data akun tidak berubah. | Lulus; kegagalan password tercatat. | `test_login_failure_is_logged_for_unknown_and_known_users`; `evidence_login_failed.png` |
| 4 | Ganti password dengan password saat ini salah. | Penolakan; hash lama tetap dapat digunakan. | Lulus; ditolak sebelum pembaruan. | `test_registration_and_self_service_password_change_are_audited` |
| 5 | Ganti password dengan konfirmasi berbeda. | Penolakan; password tidak berubah. | Lulus; konfirmasi tidak cocok ditolak. | `test_registration_and_self_service_password_change_are_audited` |
| 6 | Daftarkan Petugas dengan data valid. | Akun aktif dibuat dan password berupa hash. | Lulus; SHA-256 dan audit tercatat. | `test_registration_and_self_service_password_change_are_audited` |
| 7 | Petugas membuka menu utama. | Hanya enam menu operasional tampil; menu administrasi tidak ada. | Lulus pada pemisahan menu dan pembatasan halaman Petugas. | `app.py`; `TESTING.md` |
| 8 | Petugas memanggil fungsi pembatalan nota aktif. | Ditolak backend; status nota dan stok tetap sama. | Lulus; Petugas tidak dapat membatalkan. | `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock`; `evidence_petugas_history.png` |
| 9 | Owner mencoba membuat sewa, mengubah inventaris, dan mengelola akun. | Semua mutasi ditolak backend; data tidak berubah. | Lulus; role Owner bersifat baca-saja. | `test_owner_is_read_only_and_owner_metrics_are_period_filtered` |
| 10 | Petugas mencoba membuat/mengubah master inventaris. | Ditolak backend; inventaris tetap sama. | Lulus. | `test_petugas_cannot_change_master_inventory` |
| 11 | Kepala membatalkan nota aktif dengan alasan. | Soft-cancel menyimpan pelaku/waktu/alasan dan memulihkan stok sekali. | Lulus; seluruh jejak tersimpan. | `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock`; `evidence_cancelled_history_row.png` |
| 12 | Kepala membatalkan tanpa alasan. | Ditolak dan transaksi tetap aktif. | Lulus; alasan wajib diisi. | `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock` |
| 13 | Owner memilih periode berisi transaksi selesai dan batal. | Pendapatan batal nol; transaksi batal tetap dihitung di distribusi status. | Lulus; sumber KPI dan rincian sejalan. | `test_owner_is_read_only_and_owner_metrics_are_period_filtered`; `evidence_owner_transactions.png` |
| 14 | Cocokkan KPI, tren, rincian transaksi, dan CSV Owner. | Total sewa/denda/pendapatan konsisten; nota batal bernilai nol. | Lulus; agregasi serta ekspor memakai sumber transaksi yang sama. | `test_owner_is_read_only_and_owner_metrics_are_period_filtered`; `test_owner_csv_module_keeps_cancelled_rows_at_zero_revenue` |
| 15 | Pilih periode dengan nol transaksi atau pembanding nol. | Nilai periode nol ditampilkan; tidak ada pembagian nol/persentase palsu. | Periode kosong ditangani sebagai nol; pembanding tersedia dengan panjang setara. | `test_owner_is_read_only_and_owner_metrics_are_period_filtered` |
| 16 | Inisialisasi database demo baru. | Data fiktif aktif, selesai, batal tersebar di tiga bulan; stok prioritas tersedia. | Lulus pada tes seed dan audit pembatalan. | `test_new_database_seeds_simulated_transactions_across_periods` |
| 17 | Transfer Owner atau Kepala ke pengguna aktif/pengurus baru. | Pejabat lama nonaktif, hanya satu jabatan aktif, audit transfer tersimpan. | Lulus; transfer langsung dan promosi Petugas teruji. | `test_direct_and_internal_jabatan_transfer`; `test_status_and_single_active_role_are_enforced` |
| 18 | Return transaksi terlambat. | Status selesai, stok pulih, pelaku dan denda sesuai tarif. | Lulus. | `test_return_records_actor_and_period_metrics` |
| 19 | Migrasikan database legacy yang memiliki nota. | Data bisnis tetap ada; kolom jejak dan akun resmi tersedia. | Lulus; transaksi legacy tidak dihapus. | `test_legacy_database_migration_preserves_business_rows_and_seeds_accounts` |
| 20 | Instalasi bersih di folder baru dan jalankan aplikasi. | Dependensi terpasang, pytest dan Streamlit berjalan tanpa traceback. | Belum diverifikasi di mesin bersih lain; lakukan sebelum pengumpulan. | Langkah instalasi di `README.md` |
| 21 | Akses URL live dari browser anonim dan uji seluruh role. | Aplikasi publik aktif, data simulasi terisi, CSV dapat diunduh. | Belum tersedia; URL live belum dikonfigurasi. | Isi setelah deployment. |

Hasil verifikasi setelah perubahan: **24 tes lulus** dengan pytest pada
environment yang memasang `requirements-uji.txt`. Instalasi bersih pada mesin
lain dan pemeriksaan URL live tetap perlu dilakukan setelah deployment.
