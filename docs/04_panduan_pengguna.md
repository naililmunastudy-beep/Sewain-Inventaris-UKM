# Panduan Pengguna SEWAIN

Gunakan akun demo yang tercantum di README. Seluruh akun dan data aplikasi
adalah simulasi. Pengguna dapat mengganti password sendiri melalui bagian
**Ganti sandi sendiri** di sidebar.

## Petugas

1. Masuk dengan akun Petugas.
2. Gunakan enam menu operasional: Dashboard, Inventaris, Data Penyewa,
   Penyewaan Baru, Pengembalian, dan Riwayat Penyewaan.
3. Tambahkan penyewa bila diperlukan, lalu buat nota dari barang yang stoknya
   tersedia. Nota merekam Petugas pembuat dan mengurangi stok.
4. Catat pengembalian, tanggal aktual, kondisi barang, dan catatan. Sistem
   menghitung denda Rp1.500 per hari terlambat.
5. Untuk koreksi nota, laporkan kepada Kepala. Petugas tidak dapat membatalkan
   nota atau mengelola master inventaris.

## Kepala

1. Masuk dengan akun Kepala dan gunakan menu operasional serta administrasi.
2. Kelola inventaris, master penyewa, dan akun melalui halaman yang sesuai.
3. Buka Riwayat Penyewaan untuk meninjau nota aktif; pembatalan membutuhkan
   alasan dan menyimpan nama pembuat/pembatal serta waktu.
4. Gunakan Laporan untuk memilih periode, meninjau status/pendapatan, dan
   mengunduh CSV. Log Aktivitas menampilkan audit.
5. Pada Manajemen Akun, lakukan serah terima Owner/Kepala; sesi Kepala yang
   menyerahkan jabatan akan keluar otomatis.

## Owner

1. Masuk dengan akun Owner. Menu bisnis hanya menyediakan Dasbor KPI Owner.
2. Pilih rentang tanggal untuk melihat KPI periode, tren pendapatan,
   distribusi status, barang populer, stok <= 2, serta rincian transaksi.
3. Bandingkan dengan periode setara sebelumnya. KPI kondisi saat ini (stok dan
   total inventaris) tidak berubah akibat filter tanggal.
4. Unduh CSV dari tombol di bawah dasbor untuk mencocokkan rincian angka.
   Owner tidak dapat membuat atau mengubah transaksi bisnis.
5. Pengaturan akun pribadi tetap tersedia di sidebar untuk mengganti password.

## Bukti tampilan simulasi

![Dasbor Owner dengan KPI, tindak lanjut, dan stok prioritas](../tests/evidence_owner_dashboard.png)

![Riwayat transaksi Petugas](../tests/evidence_petugas_history.png)

![Riwayat transaksi batal dan jejak pembatalan](../tests/evidence_cancelled_history_row.png)
