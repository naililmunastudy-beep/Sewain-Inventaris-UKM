# SEWAIN — Sistem Penyewaan Inventaris UKM

**URL aplikasi live:** [https://sewain-inventaris-ukm.streamlit.app/](https://sewain-inventaris-ukm.streamlit.app/)
**Repositori:** [naililmunastudy-beep/Sewain-Inventaris-UKM](https://github.com/naililmunastudy-beep/Sewain-Inventaris-UKM)

SEWAIN membantu Divisi Logistik UKM mengelola inventaris, data penyewa,
penyewaan, pengembalian, denda, dan laporan. Seluruh akun, penyewa, dan
transaksi contoh adalah data simulasi.

Dokumen jawaban: [Jawaban UAS SEWAIN](docs/arsip/jawaban_uas_sewain.md).

## Anggota kelompok

| Anggota | Peran dalam proyek |
|---|---|
| Nailil Muna | Anggota Kelompok 5 |
| Alvina Anggi Fitria | Anggota Kelompok 5 |
| Mei Saroh | Anggota Kelompok 5 |
| Ayu Wulandari | Anggota Kelompok 5 |

## Peran aplikasi dan akun demo

| Peran | Tanggung jawab dan akses | Username demo | Password simulasi |
|---|---|---|---|
| Petugas | Melihat enam menu operasional, mencatat penyewa/transaksi, memproses pengembalian, dan melihat riwayat. Tidak dapat mengubah inventaris, mengelola akun, atau membatalkan transaksi. | `alvina` / `mei` | `alvina123` / `meisaroh123` |
| Kepala | Mengelola inventaris dan akun, membuat laporan, meninjau audit, dan membatalkan transaksi dengan alasan. Hanya satu Kepala aktif pada satu waktu. | `nailil` | `nailil123` |
| Owner | Membaca Dasbor KPI, tren, prioritas stok, rincian, dan CSV; tidak mengubah data bisnis. Hanya satu Owner aktif pada satu waktu. | `ayu` | `ayu123` |

Akun tersebut hanya untuk demo lokal berbasis data fiktif. Password disimpan
sebagai hash SHA-256, bukan teks biasa. Pengguna dapat mendaftar sebagai Petugas
dan mengganti sandi sendiri dari sidebar. Database lama dimigrasikan tanpa
menghapus transaksi atau stok. Ganti password demo sebelum aplikasi digunakan
di lingkungan non-demo.

## Pembagian Tugas Tim (Pengembangan)

| Anggota | Tanggung jawab dan berkas utama |
|---|---|
| **Nailil** | Arsitektur inti, logika basis data, migrasi skema otomatis, keamanan sandi, dan integrasi deployment Streamlit Cloud (`app.py`, `core/db.py`, `core/migrations.py`, `keamanan.py`, `views/manajemen_akun.py`). |
| **Alvina** | Perancangan ERD, kamus data, alur operasional antarmuka, dan dokumentasi panduan pengguna (`docs/01_erd_dan_kamus_data.md`, `docs/erd/`, `docs/04_panduan_pengguna.md`, `views/inventaris.py`). |
| **Ayu** | Skrip data awal, simulasi/seeding transaksi KPI Owner, dan pelaporan ekspor CSV (`data_awal.py`, `isi_contoh.py`, `seed_owner_kpi.py`, `seed_transaksi.py`, `laporan_owner.py`, `views/dasbor_owner.py`). |
| **Mei** | Skenario pengujian otomatis (`pytest`), validasi hak akses, dan bukti uji/tangkapan layar (`test_*.py`, `tests/test_db.py`, `docs/03_hasil_pengujian.md`, `docs/screenshot/uji/`). |

## Arsitektur dan struktur repository

Struktur repository memisahkan antarmuka, database, keamanan, dan laporan
sesuai kebutuhan alur bisnis SEWAIN.

```text
app.py                 Entry point Streamlit dan navigasi berdasarkan role
database.py            Antarmuka database SQLite (implementasi di core/db.py)
keamanan.py            Hash, autentikasi, ganti password, dan audit aktivitas
laporan.py             Ringkasan operasional Kepala dan ekspor CSV
laporan_owner.py       KPI, perbandingan, dan ekspor CSV Owner
data_awal.py           Seed akun, inventaris, dan penyewa simulasi
seed_transaksi.py      Seed nota contoh multi-status
seed_owner_kpi.py      Seed historis KPI tiga bulan
isi_contoh.py          Orkestrasi seluruh seed UAS
core/
  db.py                Skema, migrasi, transaksi, role backend, dan seed demo
  migrations.py        Migrasi schema dan akun resmi
  styles.py            Tema aplikasi
  utils.py             Validasi penyewa dan konstanta bisnis
views/                 Halaman autentikasi, operasional, administrasi, dan KPI
assets/
  sewain_logo.png      Logo aplikasi
  sewain_logo_transparent.png
tests/                 Uji otomatis
docs/
  erd/
    erd-sewain.drawio  Sumber ERD yang dapat diedit
    erd-sewain.png     Gambar ERD
    README.md          Pratinjau dan petunjuk pembaruan ERD
  screenshot/
    panduan/             Screenshot panduan pengguna
    uji/               Bukti visual pengujian
    README.md          Indeks screenshot yang tersedia dan diperlukan
  arsip/               Instruksi dan dokumen pendukung
  01_erd_dan_kamus_data.md
  02_rancangan_akses_dan_dasbor.md
  03_hasil_pengujian.md
  04_panduan_pengguna.md
requirements.txt       Dependensi aplikasi
requirements-uji.txt   Dependensi aplikasi dan pytest
```

![ERD SEWAIN](docs/erd/erd-sewain.png)

Gambar ERD tersedia sebagai [PNG](docs/erd/erd-sewain.png). Sumber Draw.io
yang dapat diedit dan petunjuk pembaruan gambar tersedia di
[folder dokumentasi ERD](docs/erd/README.md).

![Matriks Multi-Role SEWAIN](docs/screenshot/matriks-multi-role.png)

Screenshot panduan yang tersedia: [Login](docs/screenshot/panduan/01_login.png),
[Dashboard Petugas](docs/screenshot/panduan/02_dashboard_petugas.png),
[Inventaris](docs/screenshot/panduan/03_inventaris.png),
[Penyewaan baru](docs/screenshot/panduan/04_penyewaan_baru_nota.png),
[Pengembalian](docs/screenshot/panduan/05_pengembalian.png),
[Riwayat](docs/screenshot/panduan/06_riwayat_penyewaan.png),
[Manajemen akun](docs/screenshot/panduan/07_manajemen_akun_serah_terima.png),
[Log aktivitas](docs/screenshot/panduan/08_log_aktivitas.png), dan
[KPI Owner](docs/screenshot/panduan/09_dashboard_kpi_owner.png).

Tabel utama SQLite: `users` (termasuk status Aktif/Nonaktif), `kategori`,
`inventaris`, `mahasiswa` (master penyewa), `peminjaman` (nota penyewaan),
`detail_peminjaman`, `pengembalian`, dan `audit_logs`. Nama tabel lama
dipertahankan agar migrasi dan transaksi yang telah ada tidak rusak.
Pembatalan nota bersifat soft-cancel: status, pembuat, pembatal, waktu, alasan,
dan pemulihan stok disimpan tanpa menghapus transaksi.

Dashboard Owner menampilkan rentang tanggal, KPI, perbandingan periode,
tren pendapatan, rincian transaksi, dan rekomendasi. Persentase pemanfaatan
membandingkan unit-hari penyewaan dengan total unit-hari inventaris. Transaksi
batal tidak dihitung sebagai pendapatan, tetapi tetap tampil pada ringkasan
status. Semua aksi login, transaksi, stok, akun, dan sandi dicatat pada audit
log. Denda keterlambatan adalah Rp1.500 per hari.

Menu Data Penyewa menyimpan NIM, nama, jurusan, program studi, nomor telepon,
dan email. Jurusan dan program studi wajib diisi; form Penyewaan Baru memakai
data penyewa dari master.

## Instalasi dan menjalankan lokal

Gunakan Python 3.12 dan jalankan perintah dari folder yang berisi `app.py`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Database SQLite berada di `core/sewain.db`. Aplikasi menginisialisasi akun,
master simulasi, dan transaksi demo ketika database baru atau belum memiliki
transaksi. Seed demo mencakup transaksi aktif, selesai, dan batal dalam tiga
periode kalender.
Untuk memperkaya demo presentasi dengan 12 barang seed SEWAIN serta transaksi
dan KPI tambahan, jalankan orkestrator berikut dari root repository:

```powershell
.\.venv\Scripts\python.exe isi_contoh.py
```

Seed UAS dapat dijalankan berulang tanpa menggandakan nota atau mengurangi stok
kembali. Database lokal yang sudah berisi transaksi tidak di-reset oleh
orkestrator.

### Uji lokal dan reset database

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-uji.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Tes seed juga dapat dijalankan dengan Python bawaan:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_seed_transaksi test_seed_owner_kpi
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Untuk menginisialisasi ulang database lokal, hentikan aplikasi lalu jalankan:

```powershell
.\.venv\Scripts\python.exe -c "from core import db; db.init_db(reset=True)"
```

Untuk pengujian database baru tanpa transaksi demo:

```powershell
.\.venv\Scripts\python.exe -c "from core import db; db.init_db(reset=True, seed_demo_data=False)"
```

Atur `SEWAIN_DB_PATH` untuk mengarahkan SQLite ke lokasi sementara yang berbeda.
Jangan mengunggah database lokal atau file rahasia ke repository.

## Dokumentasi tugas akhir

- [ERD dan kamus data](docs/01_erd_dan_kamus_data.md)
- [Rancangan akses dan Dasbor KPI](docs/02_rancangan_akses_dan_dasbor.md)
- [Hasil skenario pengujian](docs/03_hasil_pengujian.md)
- [Panduan pengguna](docs/04_panduan_pengguna.md)
- [Catatan pengujian tambahan](docs/arsip/TESTING.md)

## Deploy ke Streamlit Community Cloud

Pilih repositori ini dan set **Main file path** ke `app.py`. Streamlit memasang
paket dari `requirements.txt`. URL live aplikasi: [sewain-inventaris-ukm.streamlit.app](https://sewain-inventaris-ukm.streamlit.app/).
Uji akses publik serta semua akun demo setelah deployment.

SQLite pada hosting gratis dapat ter-reset saat container dibangun ulang.
Aplikasi menginisialisasi ulang data simulasi ketika diperlukan. Untuk
penggunaan produksi, pilih penyimpanan persisten atau database eksternal.

## Alat Bantu

- Dokumentasi resmi Python (`sqlite3`, `hashlib`), Streamlit, pandas, Altair,
  dan pytest.
- Copilot SDK di VS Code digunakan untuk membantu meninjau struktur, menyusun
  kode, tes, dan dokumentasi. Kelompok bertanggung jawab memahami dan memeriksa
  hasil akhir.
