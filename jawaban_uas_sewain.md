# Jawaban UAS — SEWAIN

Dokumen jawaban proyek UAS Sistem Penyewaan Inventaris UKM (SEWAIN), disusun
berdasarkan kondisi kode dan pengujian repository pada 14 Desember 2026.
Dokumen ini menjadi ringkasan analisis, desain, dan bukti implementasi; status
yang belum tersedia dinyatakan apa adanya, bukan diisi dengan asumsi.

## Identitas proyek

| Keterangan | Isi |
|---|---|
| Mata kuliah | Pemrograman Bisnis dan Perancangan Sistem Administrasi |
| Kelas / semester | ABT-3D / Gasal 2026/2027 |
| Studi kasus | SEWAIN — Sistem Penyewaan Inventaris UKM |
| Kelompok | 5 |
| Anggota | Alvina Anggi, Mei Saroh, Nailil Muna, Ayu Wulandari |
| Teknologi | Python, Streamlit, SQLite, pandas, Altair |
| Repository | [naililmunastudy-beep/Sewain-Inventaris-UKM](https://github.com/naililmunastudy-beep/Sewain-Inventaris-UKM) |
| Referensi pola UAS | [iggbudi/uasp](https://github.com/iggbudi/uasp) |
| URL aplikasi live | Belum dikonfigurasi pada repository; pengujian pada dokumen ini adalah lokal. |

### Pembagian fokus penjelasan anggota

Pembagian fokus berikut menghubungkan setiap anggota dengan materi presentasi
UAS. Rincian ini adalah susunan penjelasan untuk demo, bukan catatan historis
kontribusi per commit.

| Anggota | Area tanggung jawab |
|---|---|
| Alvina Anggi | Alur operasional Petugas, pencatatan transaksi, dan umpan balik penggunaan |
| Mei Saroh | Inventaris, data penyewa, alur pengembalian, serta konsistensi stok |
| Nailil Muna | Pengawasan transaksi, pengelolaan akun, dan pembatalan beralasan |
| Ayu Wulandari | Pengelolaan data simulasi, persiapan pengujian, dokumentasi UAS, serta evaluasi KPI Owner |

## Ringkasan masalah dan tujuan sistem

SEWAIN membantu pengurus UKM mengelola inventaris yang disewakan kepada
mahasiswa untuk kegiatan organisasi. Sistem menyimpan data barang dan kategori,
master penyewa, nota, detail barang, pengembalian, denda, pengguna, serta audit
aktivitas.

Masalah bisnis yang ditangani:

1. Ketersediaan inventaris sulit dipastikan ketika pencatatan peminjaman dan
   pengembalian tidak terhubung dengan stok.
2. Koreksi atau pembatalan nota tanpa penanggung jawab dan alasan mengurangi
   keterlacakan.
3. Pengurus membutuhkan ringkasan penyewaan, pendapatan sewa/denda, barang
   populer, dan stok menipis untuk menetapkan prioritas tindak lanjut.

Tujuan sistem adalah menjaga data operasional dan stok konsisten, membedakan
hak Petugas, Kepala, dan Owner, serta menyediakan informasi yang membantu
pengambilan keputusan. Seluruh akun, mahasiswa, dan transaksi seed adalah
data simulasi.

## 1. Analisis sistem

### Peran dan kebutuhan pengguna

| Peran aplikasi | Akun demo | Kebutuhan | Batas kewenangan |
|---|---|---|---|
| Petugas / operasional | `alvina`, `meisaroh` | Melihat inventaris, mendaftarkan penyewa, membuat nota, mengembalikan barang, dan melihat riwayat operasional | Tidak mengubah master inventaris atau akun; tidak membatalkan transaksi |
| Kepala / pengawas | `nailil` | Mengelola master dan akun, meninjau audit, serta membatalkan transaksi aktif dengan alasan | Perubahan dan pembatalan tetap tercatat; tidak menghapus riwayat fisik |
| Owner / pengambil keputusan | `ayu` | Membaca dashboard KPI, rincian, dan laporan strategis | Read-only untuk data bisnis; boleh mengganti sandi sendiri |

### Alur bisnis utama

1. Pengguna masuk dengan akun individual. Sistem memeriksa status dan
   kredensial sebelum menampilkan menu sesuai role.
2. Petugas memilih penyewa dari master, menentukan barang dan jumlah, lalu
   sistem memvalidasi stok. Nota `Dipinjam` dan detail snapshot dibuat;
   jumlah `tersedia` berkurang.
3. Saat pengembalian, sistem memvalidasi tanggal, merekam kondisi tiap barang,
   mengubah nota menjadi `Selesai`, mencatat petugas pengembali, memulihkan
   stok, dan menghitung denda keterlambatan.
4. Kepala dapat membatalkan nota yang masih `Dipinjam` dengan mengisi alasan.
   Nota berubah menjadi `Dibatalkan`, stok dipulihkan satu kali, dan identitas
   pembuat/pembatal, waktu, alasan, serta audit log tetap tersimpan.
5. Owner memilih rentang laporan untuk membaca KPI periode, tren, status,
   barang terpopuler, dan peringatan stok yang tersedia saat ini.

### Aturan bisnis utama

- Tanggal kembali rencana tidak boleh lebih awal daripada tanggal sewa.
- Stok tersedia tidak boleh negatif; transaksi mengurangi stok dan
  pengembalian atau pembatalan yang sah memulihkannya.
- Denda adalah Rp1.500 per hari terlambat. Pengembalian tepat pada atau
  sebelum tanggal rencana menghasilkan denda nol.
- Satu transaksi hanya memiliki satu catatan pengembalian.
- Pembatalan hanya berlaku untuk transaksi `Dipinjam`, memerlukan alasan, dan
  tidak menghapus nota.
- Nota batal tampil pada rekap status, tetapi tidak menghasilkan pendapatan.
- Data contoh dan seed tidak boleh digunakan sebagai data penyewa atau
  keuangan nyata.

## 2. Rancangan basis data

### ERD tekstual

```text
kategori 1 ───────── * inventaris
mahasiswa 1 ──────── * peminjaman 1 ──────── * detail_peminjaman
                                                   * ───── 0..1 inventaris
peminjaman 1 ────── 0..1 pengembalian
users menyimpan akun dan role; audit_logs menyimpan jejak aktivitas.
```

### Kamus data ringkas

| Tabel | Kolom penting | Fungsi dan hubungan |
|---|---|---|
| `users` | `id`, `nama_lengkap`, `username`, `password_hash`, `role`, `status`, `created_at` | Akun individual dengan role `petugas`, `kepala`, atau `owner`; akun berstatus `Aktif`/`Nonaktif` |
| `kategori` | `id`, `kode`, `nama`, `keterangan` | Referensi kategori inventaris |
| `inventaris` | `id`, `kode`, `nama`, `kategori_id`, `jumlah`, `tersedia`, `harga`, `kondisi`, `lokasi` | Data inventaris, jumlah total dan tersedia, tarif/nilai harga, kondisi dan lokasi |
| `mahasiswa` | `id`, `nim`, `nama`, `jurusan`, `prodi`, `no_hp`, `email` | Master penyewa; NIM unik dan dipakai oleh nota |
| `peminjaman` | `id`, `kode`, `mahasiswa_id`, `tanggal_pinjam`, `tanggal_rencana_kembali`, `status`, `created_by`, `returned_by`, `canceled_by`, `canceled_at`, `cancellation_reason`, `alasan_batal` | Header transaksi dan jejak pelaku |
| `detail_peminjaman` | `peminjaman_id`, `inventaris_id`, `kode_barang`, `nama_barang`, `harga_satuan`, `jumlah`, `kondisi_barang` | Snapshot barang dan nilai satuan pada saat transaksi |
| `pengembalian` | `peminjaman_id`, `tanggal_pengembalian`, `status_pengembalian`, `lama_terlambat`, `denda_per_hari`, `total_denda`, `kondisi_barang`, `catatan` | Informasi pengembalian dan denda; satu baris maksimal untuk setiap nota |
| `audit_logs` | `waktu`, `username`, `role`, `aksi`, `detail` | Riwayat aktivitas login, transaksi, perubahan stok, akun, dan pembatalan |

Skema awal dan migrasi berada di `core/db.py` serta `core/migrations.py`.
Kunci unik, pemeriksaan relasi, dan transaksi SQLite menjaga integritas data.
Detail transaksi menyimpan kode, nama, dan nilai satuan sebagai snapshot agar
nota lama tetap dapat dibaca ketika data inventaris berubah.

## 3. Matriks hak akses dan keamanan

| Tindakan | Petugas | Kepala | Owner | Alasan bisnis |
|---|---:|---:|---:|---|
| Melihat inventaris dan data penyewa | Ya | Ya | Tidak | Petugas menjalankan proses; Kepala mengawasi; Owner memakai ringkasan KPI |
| Membuat penyewaan dan pengembalian | Ya | Ya | Tidak | Operasi dilakukan Petugas; Kepala dapat membantu proses operasional |
| Melihat riwayat operasional | Ya | Ya | Tidak | Riwayat rinci dibatasi untuk pelaksana dan pengawas |
| Mengubah master inventaris/kategori | Tidak | Ya | Tidak | Perubahan master memerlukan kontrol pengawas |
| Membatalkan transaksi dengan alasan | Tidak | Ya | Tidak | Mencegah koreksi tanpa otorisasi dan jejak |
| Mengelola akun dan role | Tidak | Ya | Tidak | Menjaga tata kelola akun di bawah pengawasan |
| Membaca Dashboard KPI Owner dan laporan | Tidak | Tidak | Ya | Informasi strategis bersifat baca-saja untuk Owner |
| Membaca log aktivitas | Tidak | Ya | Tidak | Log digunakan untuk pengawasan operasional |
| Mengganti sandi sendiri | Ya | Ya | Ya | Setiap pengguna menjaga akun individual |

Pemeriksaan role dilaksanakan di backend melalui operasi `core/db.py`, bukan
hanya menyembunyikan tombol. Pemeriksaan memvalidasi bahwa ID, username, role,
dan status akun masih cocok dengan data database.

Contoh penolakan server-side yang diuji:

| Akun → tindakan | Hasil aktual | Data yang dipastikan tetap |
|---|---|---|
| `alvina` (Petugas) → `cancel_loan(...)` | Ditolak dengan `PermissionError` | Nota tetap aktif sebelum Kepala memproses pembatalan; stok tidak berubah |
| `ayu` (Owner) → `create_loan(...)` | Ditolak dengan `PermissionError` | Jumlah nota dan stok |
| `ayu` (Owner) → `create_inventory(...)` | Ditolak dengan `PermissionError` | Daftar inventaris |
| Sesi lama Petugas → membuat transaksi setelah role berubah | Ditolak karena role sesi tidak lagi cocok | Transaksi dan stok |

Password disimpan sebagai hash SHA-256 sesuai implementasi repository. Login
gagal dan perubahan akun/sandi dicatat di audit log. Password demo di bawah
hanya untuk data simulasi lokal; jangan digunakan untuk layanan nyata.

## 4. Dasbor Keputusan Bisnis Owner

### Empat pertanyaan uji

**01 — Siapa pembacanya dan keputusan apa yang diambil?**

Pembacanya adalah Ayu Wulandari sebagai Owner. Dashboard membantu menentukan
barang yang perlu diperiksa atau ditambah, menilai barang yang sering disewa,
memantau pola denda, serta meninjau alasan pembatalan.

**02 — Apa definisi KPI dan dari mana sumber datanya?**

Sumber data adalah `peminjaman`, `detail_peminjaman`, `pengembalian`, dan
`inventaris`.

| KPI | Definisi sesuai kode |
|---|---|
| Total penyewaan dan status | Hitung nota menurut status dan tanggal sewa; status batal tetap dihitung sebagai status |
| Pendapatan sewa | Jumlah `detail_peminjaman.harga_satuan × jumlah` untuk nota bukan batal |
| Pendapatan denda | Jumlah `pengembalian.total_denda` untuk nota bukan batal |
| Pemanfaatan inventaris | Rasio unit-hari penyewaan terhadap kapasitas unit-hari inventaris pada periode |
| Tren pendapatan | Agregat pendapatan sewa dan denda menurut tanggal penyewaan |
| Barang paling sering disewa | Frekuensi nota dan unit per barang; nota batal dikecualikan |
| Stok menipis | Jumlah barang dengan stok `tersedia <= 2`; kondisi dihitung saat ini |

**Catatan tarif:** data seed menyediakan tarif sewa harian pada kolom
`inventaris.harga`, tetapi alur perhitungan pendapatan aktual dalam
`core/db.py` memakai `harga_satuan × jumlah` dan tidak mengalikan lama sewa.
Karena itu angka pendapatan pada aplikasi menggambarkan nilai satuan per unit
sesuai kode yang tersedia, bukan tarif harian dikali jumlah hari. Hal ini
dinyatakan agar interpretasi KPI akurat.

**03 — Kapan periode dan bagaimana pembandingnya?**

Owner memilih tanggal mulai dan akhir. Bulan kalender penuh dibandingkan
dengan bulan kalender penuh sebelumnya; filter bulan berjalan dari tanggal 1
sampai hari ini dibandingkan dengan tanggal 1 sampai tanggal kalender yang
sama pada bulan sebelumnya (disesuaikan ke hari terakhir jika bulan tersebut
lebih pendek). Rentang tanggal lain dibandingkan dengan rentang sebelumnya
berdurasi sama. Pendapatan dan status mengikuti tanggal penyewaan; stok rendah
adalah snapshot kondisi kini sehingga tidak berubah ketika filter periode
diganti. Rentang kosong memiliki agregat nol dan daftar transaksi/tren kosong,
bukan nilai bisnis buatan.

**04 — Lalu apa tindak lanjutnya?**

Pengurus mengecek fisik barang yang stoknya dua unit atau kurang, membandingkan
stok dengan frekuensi penyewaan, kemudian mempertimbangkan penambahan atau
perawatan. Kepala meninjau alasan transaksi batal dan pola denda. Dampak
tindakan dipantau pada periode berikutnya.

### Grafik, tabel, dan konsistensi ekspor

Dashboard menyediakan Tren Pendapatan Sewa vs Pendapatan Denda, Status
Penyewaan, daftar Stok Inventaris, Barang Paling Sering Disewa, rincian nota
periode, rekomendasi tindak lanjut, dan ekspor laporan CSV. Fungsi
`owner_dashboard_data` merupakan sumber rekap yang dipakai dashboard. CSV
Owner dibentuk dari rincian transaksi periode yang sama. Tes database
memeriksa bahwa transaksi batal bernilai pendapatan nol dan jumlah rincian
transaksi/CSV konsisten dengan KPI.

## 5. Data awal dan simulasi

### Dua belas barang inventaris seed

Tarif berikut disimpan sebagai nilai harga satuan pada skema saat ini; kondisi
awal seluruh barang adalah `Baik`.

| Kode | Kategori | Barang | Stok | Tarif (Rp/hari) |
|---|---|---|---:|---:|
| AUD-901 | Audio | Speaker Aktif 12 Inci | 6 | 125.000 |
| AUD-902 | Audio | Mikrofon Nirkabel | 8 | 45.000 |
| FTG-901 | Fotografi | Kamera Dokumentasi | 4 | 175.000 |
| VIS-901 | Visual | Proyektor Presentasi | 3 | 150.000 |
| LOG-901 | Logistik | Tenda Lipat UKM | 5 | 100.000 |
| LOG-902 | Logistik | Kursi Lipat | 20 | 10.000 |
| LGT-901 | Pencahayaan | Lampu Sorot LED | 5 | 65.000 |
| MSK-901 | Musik | Gitar Akustik | 4 | 50.000 |
| KOM-901 | Komunikasi | Handy Talky | 8 | 30.000 |
| KLS-901 | Kelistrikan | Kabel Roll 25 Meter | 2 | 25.000 |
| SKR-901 | Sekretariat | Laptop Administrasi | 3 | 120.000 |
| ATB-901 | Atribut | Rompi Panitia | 2 | 15.000 |

### Berkas seed dan cara menjalankan

- `data_awal.py` menyiapkan empat akun resmi, 12 inventaris, dan enam
  penyewa simulasi. Data master yang sudah ada tidak dihapus atau digandakan.
- `seed_transaksi.py` membuat nota aktif, selesai tepat waktu, selesai
  terlambat, dan batal oleh Kepala. Operasi memanggil fungsi database untuk
  menjaga stok, pengembalian, denda, dan audit.
- `seed_owner_kpi.py` menambah data tiga bulan untuk mengisi agregat KPI,
  termasuk transaksi selesai, denda, dan batal.
- `isi_contoh.py` menjalankan seed master, transaksi, lalu KPI.

Jalankan dari root repository:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-test.txt
python isi_contoh.py
python -m streamlit run app.py
```

Akun simulasi: `alvina` / `alvina123` (Petugas), `meisaroh` / `meisaroh123`
(Petugas), `nailil` / `nailil123` (Kepala), dan `ayu` / `ayu123` (Owner).
Skrip seed transaksi dan KPI menggunakan kode catatan batch tetap agar
pengulangan tidak menggandakan nota atau mengubah stok kembali.

## 6. Pengujian

### Ringkasan eksekusi

Pada 14 Desember 2026, dua perintah berikut berhasil:

```text
python -m unittest discover -s tests -v
Ran 21 tests ... OK

python -m unittest -v test_seed_transaksi test_seed_owner_kpi
Ran 6 tests ... OK
```

Sebanyak 29 kasus unittest lulus pada dua suite tersebut. Paket `pytest` tidak
terpasang pada interpreter yang digunakan dan pengunduhannya gagal karena
koneksi DNS ke PyPI; oleh sebab itu dokumen ini tidak mengklaim hasil eksekusi
pytest. File tes seed menggunakan `unittest.TestCase` dan dapat ditemukan oleh
pytest setelah paket tersedia.

### Skenario uji dan hasil aktual

| No. | Skenario dan input | Hasil yang diharapkan | Hasil aktual / bukti |
|---:|---|---|---|
| 1 | Login akun resmi dan periksa hash | Role cocok, hash bukan password teks | Lulus; `test_default_accounts_use_sha256_and_expected_roles` |
| 2 | Login username tidak dikenal atau password salah | Login ditolak dan kegagalan dicatat | Lulus; `test_login_failure_is_logged_for_unknown_and_known_users` |
| 3 | Daftar Petugas dan ganti sandi dengan sandi saat ini benar | Akun tersimpan dengan hash; sandi baru dapat dipakai | Lulus; `test_registration_and_self_service_password_change_are_audited` |
| 4 | Ganti sandi dengan password lama salah atau konfirmasi berbeda | Permintaan ditolak tanpa mengganti sandi | Lulus; `test_registration_and_self_service_password_change_are_audited` |
| 5 | Petugas mencoba membatalkan nota aktif | Akses ditolak; nota dan stok tidak berubah | Lulus; `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock` |
| 6 | Kepala membatalkan nota dengan alasan | Status, pembatal, waktu, alasan tersimpan dan stok pulih | Lulus; `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock` |
| 7 | Kepala mencoba pembatalan tanpa alasan | Aksi ditolak dan transaksi tetap aktif | Lulus; `test_petugas_cannot_cancel_and_kepala_cancel_restores_stock` |
| 8 | Petugas mencoba menambah, mengubah, dan menghapus inventaris | Mutasi master ditolak di backend | Lulus; `test_petugas_cannot_change_master_inventory` |
| 9 | Owner mencoba transaksi, pembatalan, inventaris, atau kelola akun | Mutasi ditolak; data bisnis tidak berubah | Lulus; `test_owner_is_read_only_and_owner_metrics_are_period_filtered` |
| 10 | Ganti role/status pengguna lalu pakai sesi lama | Sesi lama tidak lolos pemeriksaan backend | Lulus; `test_kepala_can_manage_accounts_and_stale_role_is_rejected`, `test_status_and_single_active_role_are_enforced` |
| 11 | Buat penyewaan dengan stok tersedia | Nota/detail terbentuk dan stok berkurang | Lulus; `test_rental_stock_audit_and_reseed_preserve_stock` |
| 12 | Kembalikan transaksi terlambat | Status selesai, stok pulih, denda sesuai hari | Lulus; `test_return_records_actor_and_period_metrics` |
| 13 | Coba tanggal tidak valid atau jumlah melebihi stok | Input ditolak tanpa transaksi tidak sah | Lulus; `test_invalid_date_and_insufficient_stock_are_rejected` |
| 14 | Inisialisasi database demo baru | Data simulasi lintas periode dan nota batal tersedia | Lulus; `test_new_database_seeds_simulated_transactions_across_periods` |
| 15 | Owner membandingkan periode yang tidak memiliki transaksi | Nilai pembanding nol dan rentang yang sesuai jenis periode dihitung | Lulus; `test_owner_is_read_only_and_owner_metrics_are_period_filtered`, `test_owner_comparison_uses_calendar_months_and_month_to_date` |
| 16 | Cocokkan KPI, transaksi batal, tren, dan CSV | Nilai agregat konsisten; nota batal tidak berpendapatan | Lulus; `test_owner_is_read_only_and_owner_metrics_are_period_filtered` |
| 17 | Seed master diulang pada database sementara | Akun, barang, dan penyewa tidak berduplikasi | Lulus; `test_initial_seed_contains_official_accounts_and_twelve_inventory_items` |
| 18 | Seed transaksi diulang | Nota simulasi tidak bertambah dan stok tidak berubah lagi | Lulus; `test_seed_transaksi_is_idempotent_and_preserves_stock` |
| 19 | Seed KPI dan orkestrator diulang | Rekap, stok, dan jumlah nota tetap sama | Lulus; `test_owner_kpi_seed_is_idempotent`, `test_orchestrator_is_idempotent` |
| 20 | Cocokkan pendapatan, status, barang populer, dan stok rendah KPI | Hasil dashboard sama dengan query data sumber | Lulus; `test_owner_kpi_aggregates_seeded_rentals_fines_popular_items_and_low_stock` |
| 21 | Akses melalui URL aplikasi publik | Aplikasi terbuka tanpa traceback dan semua role dapat diuji | Belum dapat dinilai; URL live belum dikonfigurasi di README/repository |
| 22 | Instalasi bersih pada folder baru dan jalankan pytest | Dependensi terpasang dan tes lulus | Belum dapat dinilai; instalasi pytest terhalang DNS PyPI pada sesi ini |
| 23 | Bandingkan bulan penuh, month-to-date, dan rentang tanggal biasa | Pembanding masing-masing full month, tanggal setara bulan lalu, atau rentang berdurasi sama | Lulus; `test_owner_comparison_uses_calendar_months_and_month_to_date` |

Pengujian UI yang terdokumentasi dan screenshot simulasi tersedia di `tests/`.
Tabel di atas membedakan pengujian backend yang benar-benar dijalankan dari
validasi deployment yang belum tersedia.

### Menjalankan pengujian

```powershell
python -m pip install -r requirements-test.txt
python -m pytest -q
```

Tes seed juga dapat dijalankan dengan Python standar:

```powershell
python -m unittest -v test_seed_transaksi test_seed_owner_kpi
python -m unittest discover -s tests -v
```

## 7. Jawaban spesifikasi UAS U01–U15

| Kode | Jawaban SEWAIN dan bukti |
|---|---|
| U01 | Aplikasi mempertahankan alur inventaris, penyewaan, pengembalian, data penyewa, riwayat, laporan, dan dashboard. Suite database menguji operasi utama. Catatan evaluasi UTS dosen tidak terdapat di repository yang tersedia sehingga status koreksi UTS tertentu tidak dinyatakan. |
| U02 | Pembatalan adalah soft-cancel: nota disimpan sebagai `Dibatalkan` dengan pembuat, pembatal, waktu, alasan dan pengembalian stok. |
| U03 | Login, logout, dan ganti sandi tersedia. Password disimpan sebagai hash SHA-256, bukan teks biasa. |
| U04 | Tiga role bisnis tersedia: Petugas, Kepala, dan Owner; akun demo terpisah untuk masing-masing pengguna. |
| U05 | Operasi database memeriksa role, ID, username, dan status aktif; aksi tidak berizin diuji melalui fungsi backend. |
| U06 | Kepala mengelola akun; log aktivitas menyimpan pelaku dan kejadian; nota menyimpan jejak pembuat/pengembali/pembatal. |
| U07 | Dashboard Owner dirancang untuk menjawab siapa yang membaca, definisi KPI, periode/pembanding, dan tindak lanjut. |
| U08 | Dashboard membedakan metrik berbasis periode dengan stok inventaris saat ini. |
| U09 | Bulan penuh dibandingkan dengan bulan penuh sebelumnya; bulan berjalan sampai tanggal hari ini dibandingkan dengan tanggal yang sama bulan sebelumnya; rentang biasa memakai durasi sama. Nilai pembanding nol tidak menghasilkan persentase buatan. |
| U10 | Dashboard memuat grafik tren dan status serta tabel stok/barang populer dan rincian transaksi. |
| U11 | Rekap dashboard dan CSV bersumber dari fungsi data Owner; transaksi batal tidak dihitung sebagai pendapatan. |
| U12 | `isi_contoh.py` mengorkestrasi data master, transaksi, dan seed KPI lintas tiga bulan. Database uji menggunakan file sementara. |
| U13 | Tersedia 23 skenario verifikasi dan 29 tes unittest lulus. Ini belum membuktikan seluruh skenario black-box UI atau hasil eksekusi pytest; paket pytest tidak dapat diinstal pada sesi ini. |
| U14 | Repository memiliki `README.md`, `requirements.txt`, `.gitignore`, dokumentasi ini, dan petunjuk pengujian. Verifikasi instalasi bersih/pytest tertunda oleh kendala jaringan yang dicatat secara eksplisit. |
| U15 | URL aplikasi live belum dikonfigurasi pada repository. Karena itu akses publik dan demo end-to-end live belum diklaim berhasil. |

### Ringkasan status kesesuaian

| Area | Status pemeriksaan |
|---|---|
| Skema database, akun, role, pembatalan, stok, dan audit | Terimplementasi; cakupan backend diuji pada suite unittest |
| Seed master/transaksi/KPI | Terimplementasi dan idempoten untuk pemanggilan berulang; tanggal hasil pengembalian tidak melewati tanggal simulasi |
| Tarif harian sebagai dasar pendapatan sewa | Belum sepenuhnya sesuai: rekap saat ini memakai tarif satuan × jumlah unit, tidak mengalikan lama sewa |
| Pengujian pytest dan black-box UAS | Parsial: unittest lulus, tetapi pytest belum dijalankan dan pengujian UI belum mencakup bukti terstruktur lengkap untuk seluruh 15 skenario |
| Dokumen `docs/01` sampai `docs/04` | Belum tersusun dalam folder `docs/`; ringkasan saat ini berada di dokumen jawaban dan `TESTING.md` |
| Instalasi bersih | Belum diuji di folder baru pada sesi ini |
| URL live dan demo publik | Belum tersedia/terverifikasi |

## 8. Panduan demo berdasarkan role

1. **Petugas:** masuk sebagai `alvina` atau `meisaroh`; buka Inventaris dan
   Data Penyewa; buat nota menggunakan penyewa simulasi; tunjukkan status
   `Dipinjam` dan stok berkurang; proses pengembalian untuk menunjukkan status
   `Selesai`, stok pulih, serta denda.
2. **Kepala:** masuk sebagai `nailil`; tinjau inventaris/akun dan Log Aktivitas;
   batalkan satu nota aktif dengan alasan; tunjukkan kolom pembatal dan
   perubahan stok.
3. **Owner:** masuk sebagai `ayu`; ubah periode dashboard; jelaskan KPI periode,
   kondisi stok saat ini, tren pendapatan, status, barang populer, dan CSV.
   Tegaskan bahwa Owner tidak mempunyai menu mutasi data bisnis.
4. **Pengujian:** tunjukkan output unittest dan file tes. Pengujian URL live
   tidak dapat didemonstrasikan sebelum URL publik tersedia.

## 9. Referensi dan alat bantu

- Spesifikasi proyek UAS Pemrograman Bisnis dan Perancangan Sistem
  Administrasi, ABT-3D, Semester Gasal 2026/2027.
- Repository referensi struktur: [iggbudi/uasp](https://github.com/iggbudi/uasp).
  Struktur dan pola seed diadaptasi untuk domain penyewaan; domain Persediaan
  ATK tidak disalin sebagai kebutuhan bisnis SEWAIN.
- Repository implementasi: [naililmunastudy-beep/Sewain-Inventaris-UKM](https://github.com/naililmunastudy-beep/Sewain-Inventaris-UKM).
- Copilot digunakan sebagai alat bantu penyusunan seed, pengujian, dan
  dokumentasi. Kelompok bertanggung jawab meninjau dan memahami kode serta
  memverifikasi klaim dan bukti sebelum presentasi.
