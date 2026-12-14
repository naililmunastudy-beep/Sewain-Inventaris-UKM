# Rancangan Akses dan Dasbor Keputusan

Semua akun dan transaksi demo merupakan data simulasi. Mutasi diperiksa ulang
di backend/database berdasarkan akun aktif, bukan hanya dengan menyembunyikan
tombol di Streamlit.

## Matriks hak akses

| Tindakan | Petugas | Kepala | Owner | Alasan bisnis |
|---|---:|---:|---:|---|
| Lihat master inventaris dan riwayat operasional | Ya | Ya | KPI/rincian saja | Petugas menjalankan proses; Kepala mengawasi; Owner hanya membaca ringkasan. |
| Catat penyewa dan transaksi / pengembalian | Ya | Ya | Tidak | Pencatatan dilakukan pelaksana operasional. |
| Ubah master inventaris dan penyewa | Tidak | Ya | Tidak | Perubahan master dipusatkan pada pengawas. |
| Batalkan transaksi aktif dengan alasan | Tidak | Ya | Tidak | Koreksi perlu alasan dan jejak audit. |
| Kelola akun dan status pengguna | Tidak | Ya | Tidak | Administrasi akun berada pada Kepala. |
| Baca Dasbor KPI dan unduh CSV Owner | Tidak | Tidak | Ya | Owner memakai data baca-saja untuk keputusan. |
| Ganti sandi sendiri | Ya | Ya | Ya | Setiap pengguna menjaga akun pribadinya. |
| Serah terima jabatan Owner/Kepala | Tidak | Ya | Tidak | Kepala aktif melakukan transfer; sistem menonaktifkan pejabat lama. |

Backend memeriksa `role` dan status `Aktif` terhadap baris pengguna saat
melakukan mutasi. Sistem mempertahankan satu akun aktif untuk masing-masing
jabatan Owner dan Kepala melalui operasi administrasi/serah terima.

## Empat pertanyaan uji Dasbor

1. **Siapa dan keputusan apa?** Owner membaca Dasbor Keputusan untuk
   memprioritaskan pemeriksaan stok, pengadaan, dan evaluasi pemanfaatan barang.
2. **Apa rumus dan sumber KPI?** Pendapatan sewa adalah jumlah
   `harga_satuan × jumlah` dari detail nota yang tidak batal; pendapatan denda
   berasal dari `pengembalian.total_denda` untuk nota tidak batal. Total
   penyewaan menghitung nota pada periode termasuk batal; total inventaris
   adalah jumlah unit master saat ini. Sumbernya tabel `peminjaman`,
   `detail_peminjaman`, `pengembalian`, dan `inventaris`.
3. **Kapan dan apa pembandingnya?** Filter tanggal berlaku pada KPI periode,
   tren, status, peringkat barang, rincian dan CSV. Pembanding adalah rentang
   berurutan tepat sebelumnya. Bulan penuh dibandingkan dengan bulan kalender
   penuh sebelumnya; bulan berjalan dibandingkan sampai tanggal kalender yang
   sama pada bulan sebelumnya (dibatasi akhir bulan). Rentang kustom memakai
   jumlah hari yang sama. KPI stok rendah (tersedia `<= 2`) dan total unit
   inventaris adalah kondisi saat ini, tidak berubah saat filter periode
   berubah. Periode kosong menghasilkan nol dan grafik/tabel kosong; persentase
   perubahan tidak dihitung dengan pembagi nol.
4. **Lalu apa?** Periksa stok <= 2 sebelum memutuskan pengadaan; tinjau
   pemanfaatan inventaris dan transaksi batal. Setelah tindakan, bandingkan
   periode setara berikutnya dan cocokkan rincian KPI dengan CSV.

## KPI dan tindak lanjut

| KPI | Sifat | Rumus/sumber |
|---|---|---|
| Total inventaris | Kondisi saat ini | Jumlah unit pada `inventaris.jumlah`. |
| Total penyewaan | Periode | Jumlah nota berdasarkan `tanggal_pinjam`, semua status; transaksi batal tidak menghasilkan pendapatan. |
| Pendapatan sewa dan denda | Periode | Detail nota aktif/selesai ditambah denda pengembalian nota non-batal. |
| Pemanfaatan inventaris | Periode | Unit-hari disewa dibagi unit inventaris × hari periode. |
| Stok rendah | Kondisi saat ini | Jumlah barang dengan stok tersedia <= 2. |

Angka transaksi dan pendapatan pada KPI, grafik, rincian, dan CSV Owner
bersumber dari agregasi `owner_dashboard_data`; transaksi batal tetap tampak
pada distribusi status tetapi pendapatannya nol.
