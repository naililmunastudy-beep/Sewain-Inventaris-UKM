# Panduan Pengguna SEWAIN

Seluruh akun, penyewa, barang, dan transaksi pada aplikasi adalah data simulasi.
Sebelum menjalankan panduan, pastikan aplikasi sudah dibuka dari URL lokal atau
URL live dan akun statusnya `Aktif`.

Daftar dan status gambar dapat dilihat pada [README folder screenshot](screenshot/README.md).
Diagram data: [ERD SEWAIN](erd/erd-sewain.png).

## Masuk dan keluar

1. Buka halaman aplikasi. Aplikasi menampilkan form login jika belum ada sesi aktif.
2. Masukkan username dan password simulasi dari README.
3. Tekan tombol masuk/login. Akun dengan password salah atau status `Nonaktif` tidak dapat masuk.
4. Untuk keluar, buka sidebar bawah lalu tekan **Keluar / Logout**.

![Login dan autentikasi](screenshot/panduan/01_login.png)

## Ganti sandi sendiri

1. Setelah login, buka bagian **Ganti sandi sendiri** pada sidebar.
2. Masukkan password saat ini.
3. Masukkan password baru dan konfirmasi password baru.
4. Tekan **Simpan password**.
5. Gunakan password baru pada login berikutnya. Password lama disimpan sebagai hash dan tidak ditampilkan kembali.

## Panduan Petugas

### 1. Membuka dashboard dan inventaris

1. Login sebagai Petugas, misalnya `alvina` atau `mei`.
2. Halaman awal adalah **Dashboard**.
3. Pilih **Inventaris** untuk melihat barang, stok total, stok tersedia, harga, kondisi, dan lokasi.
4. Petugas dapat membaca inventaris tetapi tidak dapat mengubah atau menghapus barang.

![Dashboard Petugas](screenshot/panduan/02_dashboard_petugas.png)

![Halaman Inventaris](screenshot/panduan/03_inventaris.png)

### 2. Melengkapi data penyewa

1. Pilih menu **Data Penyewa**.
2. Isi NIM, nama, jurusan, program studi, nomor telepon, dan email.
3. Simpan penyewa agar tersedia pada form penyewaan.
4. Petugas hanya menambahkan penyewa pada alur operasional sesuai implementasi; koreksi master penyewa yang memerlukan penghapusan atau pengubahan diperoleh melalui fungsi Kepala.

### 3. Membuat penyewaan baru dan unduh nota

1. Pilih **Penyewaan Baru**.
2. Pilih penyewa yang sudah terdaftar.
3. Isi tanggal sewa dan rencana kembali.
4. Pilih satu atau beberapa barang beserta jumlah. Jumlah tidak boleh melebihi stok tersedia.
5. Isi catatan bila diperlukan lalu buat penyewaan.
6. Sistem membuat kode nota, menyimpan nama pembuat (`created_by`), mengurangi stok tersedia, dan menulis audit.
7. Unduh **nota penyewaan PNG** dan/atau TXT bila tombol tersedia.

![Penyewaan baru dan nota PNG](screenshot/panduan/04_penyewaan_baru_nota.png)

### 4. Memproses pengembalian

1. Pilih **Pengembalian**.
2. Buka nota berstatus `Dipinjam`.
3. Pilih tanggal kembali aktual.
4. Pilih kondisi tiap barang: `Baik`, `Rusak Ringan`, atau `Rusak Berat`.
5. Isi catatan bila ada.
6. Konfirmasi pengembalian.
7. Sistem menghitung denda simulasi sebesar Rp1.500 per hari terlambat, memulihkan stok, menyimpan `returned_by`, mengubah status menjadi `Selesai`, dan menampilkan bukti pengembalian PNG.

![Pengembalian](screenshot/panduan/05_pengembalian.png)

### 5. Melihat riwayat dan batas koreksi

1. Pilih **Riwayat Penyewaan**.
2. Gunakan filter periode, status, dan pencarian nama/kode.
3. Buka nota untuk melihat detail, jejak dibuat/dikembalikan/dibatalkan, dan alasan pembatalan.
4. Petugas tidak dapat membatalkan atau mengoreksi nota aktif; laporkan kesalahan kepada Kepala.

![Riwayat penyewaan](screenshot/panduan/06_riwayat_penyewaan.png)

## Panduan Kepala

Kepala memiliki seluruh menu operasional, ditambah **Laporan**, **Log
Aktivitas**, **Manajemen Akun Pengguna**, dan **Tentang**.

### 1. Mengelola inventaris

1. Login sebagai Kepala.
2. Pilih **Inventaris**.
3. Tambah kategori atau barang, ubah nama/kode/kategori/jumlah/harga/kondisi/lokasi, atau hapus barang yang tidak digunakan.
4. Periksa stok tersedia dan total unit. Penghapusan master inventaris yang masih memiliki dependensi dibatasi sesuai aturan data.

### 2. Membatalkan nota penyewaan

1. Buka **Riwayat Penyewaan**.
2. Pilih nota berstatus `Dipinjam`.
3. Buka bagian **Batalkan transaksi**.
4. Isi alasan pembatalan dan centang konfirmasi.
5. Tekan **Batalkan transaksi**.
6. Sistem mengubah status menjadi `Dibatalkan`, menyimpan `canceled_by`, `canceled_at`, dan alasan; memulihkan stok; dan menulis audit.
7. Nota tidak dihapus secara fisik.

### 3. Membaca laporan dan aktivitas

1. Pilih **Laporan** untuk memilih periode serta melihat status dan pendapatan.
2. Unduh laporan CSV melalui tombol pada halaman.
3. Pilih **Log Aktivitas** untuk melihat maksimum 1000 catatan terbaru login, transaksi, stok, perubahan akun, dan serah terima.
4. Unduh log aktivitas CSV bila diperlukan.

![Log Aktivitas](screenshot/panduan/08_log_aktivitas.png)

### 4. Mengelola akun dan status

1. Pilih **Manajemen Akun Pengguna**.
2. Pada tab Tambah Pengguna, buat akun Petugas, Kepala, atau Owner.
3. Pada tab Status Akun, aktifkan atau nonaktifkan akun Petugas.
4. Akun Kepala/Owner tidak boleh dinonaktifkan lewat tab status; gunakan serah terima jabatan.

### 5. Melakukan serah terima jabatan

1. Pada Manajemen Akun, buka tab **Serah Terima Jabatan**.
2. Pilih jabatan Kepala atau Owner.
3. Pilih pejabat lama aktif.
4. Pilih pengganti dari Petugas aktif atau daftarkan pengguna baru.
5. Lengkapi data pengganti bila membuat langsung.
6. Proses serah terima. Pemegang lama menjadi `Nonaktif`, pengganti menjadi `Aktif`, dan audit mencatat detailnya.
7. Jika Kepala menyerahkan jabatan, Kepala lama akan otomatis logout.

![Manajemen Akun dan Serah Terima Jabatan](screenshot/panduan/07_manajemen_akun_serah_terima.png)

## Panduan Owner

### 1. Membuka Dasbor KPI

1. Login sebagai akun Owner.
2. Menu hanya menampilkan **Dasbor KPI Owner**.
3. Pilih rentang tanggal mulai dan akhir.
4. Bacalah kartu KPI periode dan KPI kondisi saat ini.

![Dashboard KPI Owner](screenshot/panduan/09_dashboard_kpi_owner.png)

### 2. Membaca indikator dan grafik

- **Total inventaris** dan **stok menipis** menunjukkan kondisi saat ini.
- **Total penyewaan** dan pendapatan menunjukkan periode yang dipilih.
- Grafik tren membandingkan pendapatan sewa dan denda.
- Grafik status menampilkan `Dipinjam`, `Selesai`, dan `Dibatalkan`.
- Tabel barang populer membantu memilih item yang perlu diprioritaskan.
- Daftar stok tersedia `<= 2` menjadi daftar tindak lanjut pengadaan/pemeriksaan.
- Perbandingan ditampilkan terhadap periode setara: bulan penuh vs bulan penuh atau rentang tanggal setara.

### 3. Memilih periode dan period pembanding

1. Gunakan rentang satu bulan penuh untuk membandingkan dengan bulan kalender sebelumnya.
2. Gunakan rentang bulan berjalan untuk membandingkan sampai tanggal yang setara pada bulan sebelumnya.
3. Gunakan rentang kustom untuk membandingkan jumlah hari yang setara.
4. Periode kosong menampilkan nol, grafik kosong, dan keterangan tanpa persentase aritmatika palsu.

### 4. Mengunduh dan mencocokkan CSV

1. Gulir ke tabel rincian transaksi dan tombol ekspor CSV.
2. Tekan unduh.
3. Cocokkan kode, tanggal, penyewa, status, dibuat oleh, dibatalkan oleh, waktu/alasan, pendapatan sewa, pendapatan denda, dan total pendapatan.
4. Transaksi batal menunjukkan pendapatan nol meskipun tetap muncul pada rincian/distribusi status.
5. Owner tidak dapat membuat transaksi, mengubah stok, membatalkan nota, atau mengelola akun.
## Bukti tampilan simulasi yang tersedia

![Dasbor Owner dengan KPI, tindak lanjut, dan stok prioritas](screenshot/uji/evidence_owner_dashboard.png)

![Riwayat transaksi Petugas](screenshot/uji/evidence_petugas_history.png)

![Riwayat transaksi batal dan jejak pembatalan](screenshot/uji/evidence_cancelled_history_row.png)
