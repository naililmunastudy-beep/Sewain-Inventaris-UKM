# ERD dan Kamus Data SEWAIN

Seluruh contoh data dalam dokumen ini adalah simulasi. Implementasi schema dan
migrasi berada di `core/db.py` serta `core/migrations.py`.

## Relasi utama

```text
users
  ├── peminjaman.created_by / returned_by / canceled_by (username)
  └── audit_logs (username, role, aksi)

mahasiswa (penyewa) 1 ─── * peminjaman 1 ─── * detail_peminjaman
                                      └── 0..1 pengembalian
kategori 1 ─── * inventaris 1 ─── * detail_peminjaman
```

`detail_peminjaman.inventaris_id` dapat kosong agar riwayat barang tetap ada
walaupun master barang dihapus. Data nota juga menyimpan kode/nama/harga
snapshot untuk menjaga riwayat. `pengembalian.peminjaman_id` unik sehingga
satu nota hanya memiliki satu pengembalian.

## Kamus data ringkas

| Tabel | Kolom penting | Keterangan |
|---|---|---|
| `users` | `nama_lengkap`, `username`, `password_hash`, `role`, `status`, `created_at` | Akun pribadi. Role `petugas`, `kepala`, `owner`; status `Aktif`/`Nonaktif`. |
| `kategori` | `kode`, `nama`, `keterangan` | Kelompok inventaris. |
| `inventaris` | `kode`, `nama`, `kategori_id`, `jumlah`, `tersedia`, `harga`, `kondisi`, `lokasi` | Stok dan data barang. |
| `mahasiswa` | `nim`, `nama`, `jurusan`, `prodi`, `no_hp`, `email` | Master penyewa fiktif; nama tabel lama tetap dipakai. |
| `peminjaman` | `kode`, `mahasiswa_id`, tanggal, `status`, `created_by`, `returned_by`, `canceled_by`, `canceled_at`, `cancellation_reason` | Nota penyewaan dan jejak pembuat/pengembalian/pembatalan. Status: `Dipinjam`, `Selesai`, `Dibatalkan`. |
| `detail_peminjaman` | `peminjaman_id`, `inventaris_id`, kode/nama snapshot, `harga_satuan`, `jumlah`, `kondisi_barang` | Barang dan jumlah pada tiap nota. |
| `pengembalian` | `peminjaman_id`, `tanggal_pengembalian`, `lama_terlambat`, `denda_per_hari`, `total_denda`, `catatan` | Catatan pengembalian dan denda simulasi. |
| `audit_logs` | `waktu`, `username`, `role`, `aksi`, `detail` | Jejak login, transaksi, stok, akun, dan serah terima. |

## Konsistensi transaksi

Pembuatan sewa mengurangi stok dalam transaksi SQLite. Pengembalian atau
pembatalan nota aktif memulihkan stok dalam transaksi yang sama. Pembatalan
menyimpan pembuat, pembatal, waktu, dan alasan; baris nota tidak dihapus.
