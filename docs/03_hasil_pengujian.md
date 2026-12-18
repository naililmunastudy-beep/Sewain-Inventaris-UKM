# Pengujian Sistem dan Evaluasi SEWAIN

**Bagian Pengujian Sistem dan Evaluasi — Mei Saroh**

Pengujian memakai data simulasi dan SQLite sementara; database operasional
`core/sewain.db` tidak digunakan oleh suite pytest. Pola penyusunan skenario
mengacu pada contoh UAS di
[iggbudi/uasp](https://github.com/iggbudi/uasp), lalu disesuaikan dengan
alur penyewaan dan skema SEWAIN.

## Cara menjalankan

Dari direktori root repository:

```powershell
python -m pip install -r requirements-uji.txt
python -m pytest -q
```

Skrip pemeriksaan angka laporan dan KPI dapat dijalankan pada database SEWAIN
yang sudah diinisialisasi:

```powershell
python coba_laporan.py
python coba_laporan.py --mulai 2026-11-01 --akhir 2026-11-30
```

Secara default skrip membaca awal bulan sampai hari ini. Lokasi database
mengikuti `SEWAIN_DB_PATH` jika variabel tersebut diatur, atau `core/sewain.db`
jika tidak. Pastikan database memiliki akun Kepala dan Owner aktif.

## Matriks skenario dan hasil aktual

| No. | Modul / kondisi awal | Input dan tindakan | Hasil yang diharapkan | Hasil aktual | Status |
|---:|---|---|---|---|---|
| 1 | `test_data_awal.py`; database SQLite baru | Jalankan `data_awal.isi()`. | Empat akun resmi memiliki role yang tepat dan 12 kode inventaris SEWAIN dimuat dengan stok serta tarif valid. | Empat akun aktif (`alvina`, `meisaroh`, `nailil`, `ayu`) dan 12 kode barang UAS ditemukan; hash akun cocok dengan nilai SHA-256 seed. | LULUS / PASS |
| 2 | `test_data_awal.py`; data awal sudah tersedia | Jalankan seed untuk kedua kalinya. | Seed tidak menggandakan inventaris. | Jumlah barang pada 12 kode seed tetap 12. | LULUS / PASS |
| 3 | `test_keamanan.py`; akun Petugas aktif | Login dengan sandi benar, sandi salah, dan username tidak dikenal. | Login valid diterima; dua percobaan tidak valid ditolak. | Login valid mengembalikan akun; sandi salah dan username asing mengembalikan `None`. | LULUS / PASS |
| 4 | `test_keamanan.py`; akun Petugas aktif | Kepala menonaktifkan `alvina`, kemudian coba login dengan sandi benar. | Akun Nonaktif tidak dapat login. | Login ditolak dan status akun tetap `Nonaktif`. | LULUS / PASS |
| 5 | `test_keamanan.py`; akun demo | Periksa nilai password di database. | Sandi tidak tersimpan sebagai teks biasa. | Nilai tersimpan berbeda dari sandi asli, berupa hash 64 karakter dan sama dengan hash SHA-256 yang diharapkan. | LULUS / PASS |
| 6 | `test_keamanan.py`; akun Petugas aktif | Ganti sandi dengan sandi lama yang salah atau konfirmasi yang berbeda. | Kedua perubahan ditolak dan hash awal tidak berubah. | Kedua input ditolak dengan validasi yang sesuai; hash lama tetap tersimpan. | LULUS / PASS |
| 7 | `test_keamanan.py`; hash awal tidak berubah | Ganti sandi dengan sandi lama dan konfirmasi yang cocok. | Hash baru tersimpan, sandi lama tidak berlaku, dan aktivitas tercatat. | Login sandi lama ditolak, sandi baru diterima, dan audit memuat `password_diubah`. | LULUS / PASS |
| 8 | `test_hak_akses.py`; Petugas aktif | Tambah penyewa, buat penyewaan, lalu proses pengembalian terlambat. | Operasi berjalan, stok kembali, status selesai dan denda dihitung Rp1.500 per hari. | Pengembalian setelah dua hari terlambat menghasilkan denda Rp3.000; stok dan jejak Petugas benar. | LULUS / PASS |
| 9 | `test_hak_akses.py`; Petugas memiliki akses inventaris baca | Coba tambah, ubah, dan hapus inventaris. | Mutasi ditolak di backend dan data inventaris tidak berubah. | Ketiga aksi menghasilkan `PermissionError`; snapshot inventaris tetap sama. | LULUS / PASS |
| 10 | `test_hak_akses.py`; terdapat nota `Dipinjam` | Petugas mencoba membatalkan nota. | Akses ditolak; status nota dan stok tidak berubah. | Pembatalan ditolak dan nota tetap `Dipinjam`. | LULUS / PASS |
| 11 | `test_hak_akses.py`; sesi Petugas | Coba manajemen akun, laporan Kepala, dan halaman Log Aktivitas. | Akses manajemen/audit ditolak, bukan hanya disembunyikan dari navigasi. | API role dan guard halaman menolak akses; tidak ada pengguna atau transaksi yang berubah. | LULUS / PASS |
| 12 | `test_hak_akses.py`; Kepala aktif | Buat kategori dan barang, ubah barang, lalu hapus keduanya. | CRUD master berhasil dan data terhapus sesuai urutan. | Kategori dan barang berhasil dibuat, diperbarui, lalu dihapus oleh Kepala. | LULUS / PASS |
| 13 | `test_laporan.py`; nota aktif dalam periode November | Kepala membatalkan nota dengan alasan. | Nota menjadi soft-cancel dan tidak masuk pendapatan, tetapi tetap terhitung dalam status. | Rekap November memuat satu nota batal dengan pendapatan sewa nol dan status batal tetap dihitung. | LULUS / PASS |
| 14 | `test_hak_akses.py`; satu Kepala dan satu Owner aktif | Serah terima Owner langsung dan serah terima Kepala kepada Petugas aktif. | Pemegang lama Nonaktif dan hanya satu akun aktif untuk masing-masing jabatan. | `ayu` dan `nailil` Nonaktif; pengganti aktif pada role baru; audit mencatat dua serah terima. | LULUS / PASS |
| 15 | `test_hak_akses.py`; Owner aktif | Baca KPI Owner dan coba perubahan data inventaris, penyewa, transaksi, akun, serta halaman Kepala. | KPI dapat dibaca; seluruh mutasi bisnis ditolak tanpa perubahan data. | KPI periode berhasil dibaca; seluruh operasi tulis ditolak dan jumlah akun, stok, serta transaksi tetap sama. | LULUS / PASS |
| 16 | `test_laporan.py`; transaksi November dan Desember tersedia | Rekap dua rentang tanggal terpisah. | Transaksi, pendapatan sewa, denda, dan status hanya berasal dari rentang terpilih. | November: 2 transaksi, sewa Rp125.000, denda Rp4.500; Desember hanya memuat satu transaksi aktif dengan sewa Rp125.000. | LULUS / PASS |
| 17 | `test_laporan.py`; rekap operasional November | Bentuk CSV laporan penyewaan. | Header sesuai kolom laporan, tanpa kolom indeks tambahan; baris sesuai filter tanggal/status. | CSV memuat 16 kolom yang diminta dan dua baris sesuai periode November. | LULUS / PASS |
| 18 | `test_owner.py`; dua sewa selesai dan satu sewa batal | Hitung kartu KPI, tren harian, dan pendapatan. | Nilai kartu dan tren sinkron; nota batal tidak menambah pendapatan. | Total transaksi 3; sewa Rp250.000; denda Rp3.000; jumlah tren sama dengan KPI; pendapatan nota batal nol. | LULUS / PASS |
| 19 | `test_owner.py`; distribusi status 2 selesai dan 1 batal | Hitung persentase legenda donut. | Persentase status berjumlah 100% dan status nol tetap terlihat. | Selesai 67%, batal 33%, dipinjam 0%; jumlah hitungan status cocok dengan total transaksi. | LULUS / PASS |
| 20 | `test_owner.py`; barang disewa berulang dan stok simulasi tersedia | Periksa ranking barang dan indikator stok. | Ranking berdasar frekuensi; semua barang dengan stok tersedia `<= 2` terdeteksi. | `AUD-901` berada di peringkat pertama dengan dua transaksi; jumlah stok rendah cocok dengan query SQLite. | LULUS / PASS |
| 21 | `test_owner.py`; rentang tanggal tanpa transaksi | Minta rekap Owner dan CSV. | KPI/status bernilai nol, tren dan rincian kosong, ekspor tetap memiliki header. | Seluruh agregat nol, daftar kosong, dan CSV berisi satu baris header. | LULUS / PASS |
| 22 | `test_alur_ui.py`; database simulasi baru | Login melalui AppTest sebagai Petugas, buka Inventaris dan Data Penyewa; tambah penyewa melalui form; lanjutkan transaksi melalui fungsi backend yang dipakai UI; buka Riwayat dan Dashboard. | Halaman dapat dibuka tanpa exception; penyewa dan transaksi tercatat, denda serta ringkasan dashboard sesuai. | Login, navigasi, dan form penyewa diuji melalui AppTest; fungsi backend membuat sewa dan pengembalian terlambat; status, denda, stok, pelaku, dan empat metrik dashboard diverifikasi. | LULUS / PASS |
| 23 | `test_laporan.py`; database sementara berisi akun resmi | Jalankan `coba_laporan.main()` untuk suatu periode. | Terminal menampilkan rekap operasional, KPI Owner, dan struktur kolom CSV. | Skrip mengembalikan kode 0 dan mencetak kedua ringkasan serta header CSV Owner. | LULUS / PASS |
| 24 | Deployment aplikasi | Buka URL live dan jalankan seluruh alur. | Aplikasi publik dapat diakses dan data simulasi siap diuji. | URL live belum dikonfigurasi pada repository; pengujian live belum dapat dilakukan. | BELUM DIUJI |

## Hasil pytest

Perintah `python -m pytest -q` dijalankan dari root repository:

```text
............................................                             [100%]
44 passed in 16.46s
```

Seluruh modul yang ditambahkan untuk bagian ini lulus pada eksekusi yang sama:

| Modul | Kasus baru | Status |
|---|---:|---|
| `test_data_awal.py` | 1 | LULUS / PASS |
| `test_hak_akses.py` | 4 | LULUS / PASS |
| `test_keamanan.py` | 2 | LULUS / PASS |
| `test_laporan.py` | 2 | LULUS / PASS |
| `test_owner.py` | 2 | LULUS / PASS |
| `test_alur_ui.py` | 1 | LULUS / PASS |

Total ada 12 tes baru; 32 tes lain dari suite yang sudah tersedia juga lulus.
Suite ini menguji backend SQLite terisolasi, dan AppTest memverifikasi login,
navigasi, serta input penyewa melalui antarmuka.

## Bukti screenshot pengujian

Enam berkas berikut sudah tersedia sebelumnya di `tests/`, dapat dibuka sebagai
PNG, dan disalin utuh ke folder dokumentasi screenshot. Daftar ini merujuk
berkas bukti yang ada; bukan klaim bahwa skenario tersebut dijalankan ulang
selama pembuatan screenshot panduan.

![Baris riwayat transaksi dibatalkan](screenshot/uji/evidence_cancelled_history_row.png)

![Bukti login gagal](screenshot/uji/evidence_login_failed.png)

![Perbandingan KPI Owner](screenshot/uji/evidence_owner_comparison.png)

![Dashboard Owner](screenshot/uji/evidence_owner_dashboard.png)

![Rincian transaksi Owner](screenshot/uji/evidence_owner_transactions.png)

![Riwayat Petugas](screenshot/uji/evidence_petugas_history.png)

## Evaluasi dan batas verifikasi

Pengujian mendukung bahwa aturan bisnis utama SEWAIN berjalan konsisten: stok
berkurang saat penyewaan dan pulih saat pengembalian, denda dihitung berdasarkan
hari keterlambatan, transaksi batal tidak dihitung sebagai pendapatan, dan
otorisasi diperiksa kembali oleh backend. KPI, tren, distribusi status, ranking
barang, stok rendah, dan ekspor Owner berasal dari periode serta sumber data
yang sama. Petugas hanya menjalankan operasi harian, Kepala dapat mengelola
master dan kepengurusan, sedangkan Owner dapat membaca KPI tanpa menulis data
bisnis.

Eksekusi lokal ini memakai Python 3.14.7, pytest 9.2.0, dan Streamlit 1.65.0.
Spesifikasi repository menargetkan Python 3.12; pengujian instalasi bersih
khusus Python 3.12 belum dilakukan. URL live belum tersedia sehingga verifikasi
deployment juga belum dilakukan. Kedua hal tersebut harus dituntaskan sebelum
menyatakan aplikasi siap dinilai secara publik.
