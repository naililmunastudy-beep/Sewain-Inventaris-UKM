# Rancangan Akses dan Dasbor Keputusan

Diagram data: [ERD SEWAIN](erd/erd-sewain.png).

![Matriks Multi-Role SEWAIN](screenshot/matriks-multi-role.png)

## Matriks hak akses

| Tindakan | Petugas | Kepala | Owner | Alasan bisnis |
|---|---:|---:|---:|---|
| Melihat Dashboard operasional | C/R | C/R | Tidak | Ringkasan operasional untuk pelaksana dan pengawas. |
| Melihat master inventaris dan detail penyewa | R | CRUD | Tidak | Petugas hanya melihat stok; Kepala mengelola master. |
| Menambah/mengubah penyewa | C/U terbatas | CRUD | Tidak | Penyewa dicatat layanan; koreksi master berada pada Kepala. |
| Membuat penyewa baru dan penyewaan | C/R | C/R | Tidak | Pencatatan dilakukan oleh pelaksana. |
| Memproses pengembalian | C/R | C/R | Tidak | Pengembalian dicatat operasional/pengawas; bukan keputusan Owner. |
| Melihat riwayat penyewaan | R | R | Tidak | Riwayat dipakai operasional dan koreksi. |
| Membatalkan nota dengan alasan | Tidak | Ya | Tidak | Koreksi membutuhkan kewenangan Kepala dan jejak pembatal. |
| Mengelola inventaris/barang | Tidak | CRUD | Tidak | Master stok dan kode barang dikelola Kepala. |
| Mengelola akun pengguna/status | Tidak | CRUD/Status | Tidak | Administrasi akun dipusatkan pada Kepala. |
| Serah terima Kepala atau Owner | Tidak | Ya | Tidak | Kepala aktif menjalankan transfer dan memproses audit. |
| Melihat Log Aktivitas | Tidak | R | Tidak | Pengawasan aktivitas internal. |
| Membuat laporan operasional/CSV Kepala | Tidak | R/Unduh | Tidak | Kepala meninjau laporan periode operasional. |
| Membaca Dasbor KPI Owner | Tidak | Tidak | R | Owner memantau performa secara baca-saja. |
| Mengunduh CSV rincian Owner | Tidak | Tidak | R | CSV dipakai pencocokan rincian keputusan. |
| Ganti sandi sendiri | Ya | Ya | Ya | Setiap akun menjaga kata sandinya sendiri. |

Keterangan matriks: C=Create, R=Read, U=Update, D=Delete. Semua keputusan
hak akses juga diperiksa ulang pada fungsi `core/db.py` melalui `role` dan
status akun `Aktif`; tombol yang disembunyikan bukan satu-satunya pengaman.

## Urutan menu sidebar aktual

### Petugas

1. Dashboard
2. Inventaris
3. Data Penyewa
4. Penyewaan Baru
5. Pengembalian
6. Riwayat Penyewaan

### Kepala

1. Dashboard
2. Inventaris
3. Data Penyewa
4. Penyewaan Baru
5. Pengembalian
6. Riwayat Penyewaan
7. Laporan
8. Log Aktivitas
9. Manajemen Akun Pengguna
10. Tentang

### Owner

1. Dasbor KPI Owner

Semua role dapat membuka pengaturan **Ganti sandi sendiri** pada sidebar,
kemudian logout melalui tombol **Keluar / Logout**.

## Single Active Role dan Serah Terima Jabatan

- Sistem memakai role tunggal pada satu akun: `petugas`, `kepala`, atau `owner`.
- Status akun hanya bernilai `Aktif` atau `Nonaktif`.
- Maksimal satu akun aktif dengan role `kepala`; maksimal satu akun aktif dengan role `owner`.
- Saat menjadikan/menambah pemegang Kepala atau Owner baru, pemegang lama aktif dinonaktifkan dan menjadi jejak serah terima.
- Serah terima dapat memakai akun Petugas aktif sebagai pengganti atau membuat akun pengganti baru.
- Saat Kepala menyerahkan jabatan, sesi Kepala lama langsung keluar agar transfer dapat dimulai dari akun baru.
- Status petugas dapat diaktifkan/dinonaktifkan oleh Kepala, kecuali status akun Kepala sendiri. Status Kepala/Owner tidak diubah lewat status tab, tetapi melalui serah terima jabatan.
- Akun `Nonaktif` ditolak saat login dan sesi aktif dicabut saat aplikasi membaca ulang data pengguna.
- Jejak pembuat, pengembalian, pembatalan, dan audit tetap tersimpan meskipun akun kemudian dinonaktifkan.

## Empat pertanyaan uji Dasbor

### 1. Siapa dan keputusan apa?

Owner adalah satu-satunya pengguna yang memakai halaman Dasbor KPI. Owner
membaca performa dan keputusan pengadaan/prioritas; Owner tidak mencatat
transaksi, mengubah inventaris, atau mengelola akun.

### 2. Apa KPI, rumus, dan sumbernya?

| KPI | Jenis | Rumus/sumber aktual |
|---|---|---|
| Total inventaris | Kondisi saat ini | `SUM(inventaris.jumlah)`. |
| Total penyewaan | Periode | Jumlah baris `peminjaman` pada rentang tanggal, termasuk status batal. |
| Pendapatan sewa | Periode | `SUM(detail_peminjaman.harga_satuan × jumlah)` pada nota bukan `Dibatalkan`. |
| Pendapatan denda | Periode | `SUM(pengembalian.total_denda)` pada nota bukan `Dibatalkan`. |
| Stok menipis | Kondisi saat ini | Jumlah jenis barang dengan `inventaris.tersedia <= 2`. |
| Pemanfaatan inventaris | Periode | Unit-hari disewa dibagi `total unit saat ini × jumlah hari periode`, dengan bobot jumlah barang pada detail. |

Angka transaksi batal tetap dihitung pada distribusi status/total nota periode,
tetapi pendapatan sewa dan denda dikunci nol.

### 3. Kapan dan apa pembandingnya?

Filter Owner menerima tanggal mulai dan akhir. Perbandingan otomatis:

- Bulan penuh: membandingkan bulan kalender penuh sebelumnya.
- Bulan berjalan: membandingkan sampai tanggal kalender yang sama pada bulan sebelumnya, dibatasi akhir bulan.
- Rentang kustom: menggunakan rentang tepat sebelumnya dengan jumlah hari sama.
- Bulan/kategori yang kosong menghasilkan nol dan tabel/grafik kosong, tanpa persentase terhadap pembagi nol.

KPI kondisi saat ini—total unit dan stok menipis—tidak berubah saat filter
periode dipilih karena bersumber dari kondisi stok saat ini.

### 4. Lalu apa tindak lanjutnya?

- Periksa stok barang tersedia `<= 2` sebelum memutuskan pengadaan.
- Tinjau barang populer dan frekuensi pemakaian untuk menetapkan prioritas stok.
- Tinjau tren pendapatan sewa/denda untuk menilai pemanfaatan periode.
- Tinjau transaksi batal pada grafik status untuk koreksi proses, tanpa menganggapnya sebagai pendapatan.
- Cocokkan rincian transaksi dengan CSV; nilai kartu, grafik, tabel, dan CSV menggunakan agregasi rekap Owner yang sama.

## Komponen Dashboard

### Dashboard Operasional

- Ringkasan jumlah jenis barang, total unit, unit tersedia, nota aktif, keterlambatan, dan penyewa.
- Kartu perubahan stok/nota operasional sesuai periode dashboard.
- Tabel singkat inventaris, penyewa aktif, dan daftar nota relevan.
- Navigasi menuju penyewaan, pengembalian, riwayat, dan master data.

### Dashboard KPI Owner

- Kartu KPI periode dan kondisi saat ini.
- Perbandingan dengan periode setara sebelumnya.
- Grafik tren pendapatan sewa dan denda.
- Grafik/legenda distribusi status `Dipinjam`, `Selesai`, `Dibatalkan`.
- Peringkat barang populer berdasarkan frekuensi/unit terdisewa.
- Daftar stok menipis dan indikator tindak lanjut.
- Tabel rincian transaksi beserta pembuat/pembatal/alasan.
- Tombol unduh CSV dengan kolom yang berasal dari sumber rincian yang sama.

Screenshot panduan: [Login](screenshot/panduan/01_login.png) ·
[Dashboard Petugas](screenshot/panduan/02_dashboard_petugas.png) ·
[Inventaris](screenshot/panduan/03_inventaris.png) ·
[Penyewaan](screenshot/panduan/04_penyewaan_baru_nota.png) ·
[Pengembalian](screenshot/panduan/05_pengembalian.png) ·
[Riwayat](screenshot/panduan/06_riwayat_penyewaan.png) ·
[Manajemen akun](screenshot/panduan/07_manajemen_akun_serah_terima.png) ·
[Log aktivitas](screenshot/panduan/08_log_aktivitas.png) ·
[Dasbor Owner](screenshot/panduan/09_dashboard_kpi_owner.png).
