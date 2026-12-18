# ERD dan Kamus Data SEWAIN

Dokumen ini diselaraskan dengan implementasi aktual pada `core/db.py`,
`core/migrations.py`, dan tabel SQLite yang dipakai aplikasi. Nama tabel
fisik dipertahankan untuk kompatibilitas migrasi; nama domain dipakai sebagai
label visual ERD. Beberapa atribut pada gambar memakai istilah domain agar
lebih mudah dibaca; padanan nama fisik SQLite tersedia pada kamus data di bawah.

![ERD SEWAIN](erd/erd-sewain.png)

Sumber Draw.io tersedia di [erd/erd-sewain.drawio](erd/erd-sewain.drawio).
Petunjuk memperbarui gambar tersedia pada [README ERD](erd/README.md).

Screenshot panduan: [Login](screenshot/panduan/01_login.png) ·
[Dashboard Petugas](screenshot/panduan/02_dashboard_petugas.png) ·
[Inventaris](screenshot/panduan/03_inventaris.png) ·
[Penyewaan](screenshot/panduan/04_penyewaan_baru_nota.png) ·
[Pengembalian](screenshot/panduan/05_pengembalian.png) ·
[Riwayat](screenshot/panduan/06_riwayat_penyewaan.png) ·
[Manajemen akun](screenshot/panduan/07_manajemen_akun_serah_terima.png) ·
[Log aktivitas](screenshot/panduan/08_log_aktivitas.png) ·
[Dasbor Owner](screenshot/panduan/09_dashboard_kpi_owner.png).

## Penjelasan diagram ERD

ERD memuat delapan entitas/tabel:

| Nama domain | Tabel fisik SQLite | Fungsi |
|---|---|---|
| USERS | `users` | Akun pengguna, autentikasi, role, dan status aktif. |
| INVENTARIS | `inventaris` | Master barang, jumlah unit, stok tersedia, harga, kondisi, dan lokasi. |
| PENYEWA | `mahasiswa` | Master penyewa beserta NIM dan data kontak. |
| PENYEWAAN | `peminjaman` | Header nota penyewaan dan jejak pembuat/pengembalian/pembatal. |
| DETAIL_PENYEWAAN | `detail_peminjaman` | Rincian barang, jumlah, dan snapshot nota. |
| AUDIT_LOGS | `audit_logs` | Catatan login, transaksi, stok, akun, dan serah terima jabatan. |
| KATEGORI | `kategori` | Pengelompokan barang inventaris. |
| PENGEMBALIAN | `pengembalian` | Catatan pengembalian, keterlambatan, kondisi, dan denda. |

Diagram juga memetakan tiga role:

- **Petugas**: membuat penyewa, penyewaan, dan pengembalian; melihat master serta riwayat operasional.
- **Kepala**: mengelola master, membatalkan nota aktif, mengelola akun/status, laporan, dan audit.
- **Owner**: membaca KPI, grafik, tabel prioritas, rincian, dan CSV; tidak mengubah data bisnis.

## Narasi relasi

1. `KATEGORI` berelasi 1:N dengan `INVENTARIS`. Satu kategori dapat memiliki banyak barang; satu barang hanya memiliki satu kategori. Penghapusan kategori dibatasi oleh aplikasi selama masih dipakai.
2. `PENYEWA` berelasi 1:N dengan `PENYEWAAN`. Satu penyewa dapat memiliki banyak nota; setiap nota wajib memiliki satu penyewa.
3. `PENYEWAAN` berelasi 1:N dengan `DETAIL_PENYEWAAN`. Satu nota dapat memuat banyak jenis barang. `ON DELETE CASCADE` hanya menghapus detail jika nota induk dihapus secara fisik; aplikasi normalnya memakai soft-cancel.
4. `INVENTARIS` berelasi 1:N dengan `DETAIL_PENYEWAAN`. Relasi boleh null pada detail untuk menjaga riwayat jika master inventaris dihapus. Kolom kode/nama/harga pada detail adalah snapshot nilai pada saat transaksi.
5. `PENYEWAAN` berelasi 0..1:1 dengan `PENGEMBALIAN`. Not transaksi hanya dapat memiliki satu catatan pengembalian karena `pengembalian.peminjaman_id` bersifat unik.
6. `USERS` berelasi logis 1:N dengan `PENYEWAAN` melalui `created_by`, `returned_by`, dan `canceled_by`. Kolom-kolom tersebut menyimpan **username**, bukan ID, sehingga nama tabel fisik dan migrasi tetap kompatibel. Satu pengguna dapat mencatat, mengembalikan, atau membatalkan banyak nota; jejak tetap tersimpan meskipun status pengguna kemudian menjadi `Nonaktif`.
7. `USERS` berelasi logis 1:N dengan `AUDIT_LOGS` melalui `username`. Tabel audit juga tidak menggunakan foreign key fisik agar jejak aktivitas tidak hilang jika akun berubah status atau data pengguna dimigrasikan.

## Kamus data

### Tabel `users` — USERS

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID unik akun. |
| `nama_lengkap` | TEXT | NOT NULL | — | Nama pengguna. |
| `username` | TEXT | UNIQUE, NOT NULL | — | Username login. |
| `password_hash` | TEXT | NOT NULL | — | Hash sandi, bukan sandi terbuka. |
| `role` | TEXT | NOT NULL, CHECK | `petugas` | Nilai: `petugas`, `kepala`, `owner`. |
| `status` | TEXT | NOT NULL, CHECK | `Aktif` | Nilai: `Aktif`, `Nonaktif`. |
| `created_at` | TIMESTAMP | NOT NULL | `CURRENT_TIMESTAMP` | Waktu akun dibuat. |

### Tabel `kategori` — KATEGORI

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID kategori. |
| `kode` | TEXT | UNIQUE, NOT NULL | — | Kode kategori, misalnya `KAT-001`. |
| `nama` | TEXT | UNIQUE, NOT NULL | — | Nama kategori. |
| `keterangan` | TEXT | — | `''` | Penjelasan kategori. |

### Tabel `inventaris` — INVENTARIS

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID barang. |
| `kode` | TEXT | UNIQUE, NOT NULL | — | Kode barang unik. |
| `nama` | TEXT | NOT NULL | — | Nama barang. |
| `kategori_id` | INTEGER | FK `kategori(id)`, ON DELETE SET NULL | NULL | Kategori barang. |
| `jumlah` | INTEGER | NOT NULL | `0` | Jumlah unit fisik keseluruhan. |
| `tersedia` | INTEGER | NOT NULL | `0` | Unit yang dapat disewa saat ini. |
| `harga` | INTEGER | NOT NULL | `0` | Harga sewa per unit dalam rupiah. |
| `kondisi` | TEXT | — | `Baik` | Kondisi master barang. |
| `lokasi` | TEXT | — | `''` | Lokasi penyimpanan. |

### Tabel `mahasiswa` — PENYEWA

Nama tabel fisik lama dipertahankan sebagai `mahasiswa`.

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID penyewa. |
| `nim` | TEXT | UNIQUE, NOT NULL | — | Nomor induk penyewa simulasi. |
| `nama` | TEXT | NOT NULL | — | Nama penyewa. |
| `jurusan` | TEXT | — | `''` | Jurusan penyewa. |
| `prodi` | TEXT | — | `''` | Program studi penyewa. |
| `no_hp` | TEXT | — | `''` | Nomor telepon simulasi. |
| `email` | TEXT | — | `''` | Alamat email simulasi. |

### Tabel `peminjaman` — PENYEWAAN

Nama tabel fisik lama dipertahankan sebagai `peminjaman`.

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID internal nota. |
| `kode` | TEXT | UNIQUE, NOT NULL | — | Kode nota `PJM-xxxx`. |
| `mahasiswa_id` | INTEGER | FK `mahasiswa(id)`, NOT NULL | — | Penyewa pemilik nota. |
| `tanggal_pinjam` | TEXT | NOT NULL | — | Tanggal mulai sewa ISO `YYYY-MM-DD`. |
| `tanggal_rencana_kembali` | TEXT | NOT NULL | — | Batas tanggal kembali. |
| `status` | TEXT | NOT NULL | `Dipinjam` | `Dipinjam`, `Selesai`, atau `Dibatalkan`. |
| `catatan` | TEXT | — | `''` | Catatan penyewaan. |
| `created_by` | TEXT | — | NULL | Username Petugas/Kepala pembuat nota. |
| `returned_by` | TEXT | — | NULL | Username Petugas/Kepala pengembali nota. |
| `canceled_by` | TEXT | — | NULL | Username Kepala pembatal. |
| `canceled_at` | TEXT | — | NULL | Waktu pembatalan dalam format timestamp. |
| `cancellation_reason` | TEXT | NOT NULL | `''` | Nama kanonik alasan pembatalan. |
| `alasan_batal` | TEXT | NOT NULL | `''` | Kolom kompatibilitas migrasi untuk alasan pembatalan. |

### Tabel `detail_peminjaman` — DETAIL_PENYEWAAN

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID baris detail. |
| `peminjaman_id` | INTEGER | FK `peminjaman(id)` ON DELETE CASCADE, NOT NULL | — | Nota induk. |
| `inventaris_id` | INTEGER | FK `inventaris(id)` ON DELETE SET NULL | NULL | Barang master asal; boleh kosong untuk riwayat. |
| `kode_barang` | TEXT | NOT NULL | `''` | Snapshot kode barang saat transaksi. |
| `nama_barang` | TEXT | NOT NULL | `''` | Snapshot nama barang saat transaksi. |
| `harga_satuan` | INTEGER | NOT NULL | `0` | Snapshot harga sewa per unit saat transaksi. |
| `jumlah` | INTEGER | NOT NULL | — | Jumlah unit barang pada baris detail. |
| `kondisi_barang` | TEXT | — | NULL | Kondisi barang yang dicatat saat pengembalian. |

### Tabel `pengembalian` — PENGEMBALIAN

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID catatan pengembalian. |
| `peminjaman_id` | INTEGER | FK `peminjaman(id)` ON DELETE CASCADE, UNIQUE, NOT NULL | — | Nota yang dikembalikan; satu catatan per nota. |
| `tanggal_pengembalian` | TEXT | NOT NULL | — | Tanggal aktual pengembalian. |
| `status_pengembalian` | TEXT | NOT NULL | `Tepat Waktu` | `Tepat Waktu` atau `Terlambat`. |
| `kondisi_barang` | TEXT | NOT NULL | `Baik` | Kondisi terburuk barang pada pengembalian. |
| `lama_terlambat` | INTEGER | NOT NULL | `0` | Jumlah hari terlambat. |
| `denda_per_hari` | INTEGER | NOT NULL | `0` | Tarif denda simulasi per hari. |
| `total_denda` | INTEGER | NOT NULL | `0` | Lama terlambat × denda per hari. |
| `catatan` | TEXT | — | `''` | Catatan tambahan pengembalian. |

### Tabel `audit_logs` — AUDIT_LOGS

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | — | ID aktivitas. |
| `waktu` | TEXT | NOT NULL | `CURRENT_TIMESTAMP` | Waktu kejadian. |
| `username` | TEXT | NOT NULL | — | Username pelaku saat aksi dicatat. |
| `role` | TEXT | NOT NULL | — | Role pelaku saat aksi dicatat. |
| `aksi` | TEXT | NOT NULL | — | Jenis aksi, misalnya login, stok, transaksi, akun, atau serah terima. |
| `detail` | TEXT | NOT NULL | `''` | Penjelasan konteks aksi. |

### Tabel `schema_migrations` — metadata migrasi

| Kolom | Tipe | Constraint | Default | Keterangan |
|---|---|---|---|---|
| `version` | TEXT | PK | — | Identitas unik migrasi atau seed yang telah diterapkan. |
| `applied_at` | TIMESTAMP | NOT NULL | `CURRENT_TIMESTAMP` | Waktu migrasi atau seed diterapkan. |

## Konsistensi transaksi

- Pembuatan nota berjalan dalam satu transaksi SQLite: nota, detail, stok tersedia, dan audit dibuat bersama.
- Pengembalian memulihkan stok, menulis satu baris pengembalian, mengubah status menjadi `Selesai`, menyimpan `returned_by`, dan menulis audit.
- Pembatalan oleh Kepala hanya boleh untuk status `Dipinjam`, menyimpan `canceled_by`, `canceled_at`, alasan, memulihkan stok, mengubah status menjadi `Dibatalkan`, dan menulis audit; baris nota tidak dihapus.
- Seluruh mutasi backend memeriksa role dan status `Aktif`, bukan hanya menyembunyikan menu.
