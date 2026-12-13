# Sewain — Sistem Penyewaan Inventaris UKM

Aplikasi berbasis Streamlit untuk mencatat inventaris, kategori, mahasiswa/penyewa, penyewaan, pengembalian, dan laporan.

## Menjalankan di VS Code

1. Buka folder proyek di VS Code, yaitu folder yang langsung berisi
   `app.py`, `core/`, dan `views/`.
2. Pastikan Python 3.10+ terpasang.
3. Buka Terminal di VS Code, lalu buat virtual environment:

   ```bash
   python -m venv .venv
   ```

4. Aktifkan environment:
   - Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
   - Windows CMD: `.venv\Scripts\activate.bat`
   - macOS/Linux: `source .venv/bin/activate`

5. Instal dependensi:

   ```bash
   python -m pip install -r requirements.txt
   ```

6. Jalankan aplikasi:

   ```bash
   python -m streamlit run app.py
   ```

   `python -m streamlit` menjalankan Streamlit melalui Python dari environment
   aktif, tanpa bergantung pada launcher yang mungkin menyimpan lokasi lama.

Jika proyek atau `.venv` dipindahkan dari lokasi lain dan aktivasi environment
gagal, buat ulang `.venv` di folder proyek ini lalu instal kembali dependensi.
Aplikasi akan terbuka di browser.

Aplikasi meminta pengguna masuk sebelum menampilkan menu utama. Database SQLite
berada di `core/sewain.db` dan dibuat otomatis dari data contoh jika belum tersedia.
Database baru juga mendapat dua transaksi simulasi lintas periode (transaksi selesai
dan transaksi batal) dengan identitas fiktif. Database yang sudah ada tidak
ditambahi transaksi contoh.

Untuk uji coba awal, gunakan akun personel resmi:

- Alvina Anggi (Petugas): `alvina` / `alvina123`
- Mei Saroh (Petugas): `meisaroh` / `meisaroh123`
- Nailil Muna (Kepala): `nailil` / `nailil123`
- Ayu Wulandari (Owner): `ayu` / `ayu123`

Password disimpan sebagai hash SHA-256. Pengguna dapat mendaftar sebagai
petugas dan mengganti sandi sendiri dari sidebar setelah memasukkan sandi saat
ini. Database lama dimigrasikan tanpa menghapus transaksi atau stok; akun
bawaan lama diganti dengan empat akun personel resmi.

`Petugas` mencatat penyewa, menjalankan penyewaan dan pengembalian, serta hanya
dapat melihat inventaris. `Kepala` mengelola master inventaris dan akun,
mengoreksi transaksi dengan pembatalan beralasan, dan melihat jejak aktivitas.
`Owner` hanya mendapat dasbor KPI read-only dan laporan strategis. Aksi login,
transaksi, stok, akun, dan sandi dicatat pada audit log yang hanya dapat dibuka
oleh Kepala.

Dashboard Owner menampilkan pemantau dan rentang tanggal, KPI, perbandingan
dengan rentang sebelumnya yang berdurasi sama, tren pendapatan, rincian transaksi,
dan rekomendasi tindak lanjut. Persentase pemanfaatan dihitung dari unit-hari
penyewaan dibanding total unit-hari inventaris pada periode tersebut. Nilai
transaksi batal tidak dihitung sebagai pendapatan. Pembatalan baru menyimpan
pengguna, waktu, alasan, dan status pada transaksi tanpa menghapus riwayat.

Lihat [TESTING.md](./TESTING.md) untuk skenario uji demo dan perintah menjalankan
pengujian otomatis.

Halaman Pengembalian mencatat tanggal kembali aktual dan kondisi setiap barang. Keterlambatan dikenai denda Rp1.500 per hari; lama keterlambatan, tarif, dan total denda disimpan bersama riwayat pengembalian.

Menu Tentang menampilkan deskripsi aplikasi, tim penyusun Kelompok 5, dan kontak.

## Data Penyewa

Menu Data Penyewa menyimpan dan mengelola data master penyewa, termasuk NIM,
nama, jurusan, program studi, nomor telepon, dan email. Jurusan dan program
studi wajib diisi; perubahan data dilakukan melalui ikon edit pada kolom EDIT
di tabel. Form Penyewaan Baru hanya meminta NIM dan menggunakan data penyewa
dari master.

## Deploy ke Streamlit Community Cloud

1. Buat repositori GitHub baru, lalu unggah folder proyek ini. Jangan unggah
   `.venv`; folder tersebut sudah dicantumkan di `.gitignore`.
2. Buka <https://share.streamlit.io>, masuk dengan GitHub, lalu pilih
   **Create app**.
3. Pilih repositori dan cabang GitHub proyek, isi:
   - **Main file path:** `app.py`
   - **App URL:** pilih nama aplikasi yang tersedia
4. Pilih **Deploy**. Streamlit akan memasang dependency dari `requirements.txt`.

Database SQLite tidak dipakai sebagai penyimpanan produksi permanen pada
Streamlit Community Cloud. Perubahan data dapat hilang ketika aplikasi direstart
atau container dibuat ulang. Untuk demo, aplikasi membuat database baru secara
otomatis dari data contoh. Untuk penggunaan produksi, gunakan hosting dengan
volume disk persisten atau pindahkan penyimpanan ke database eksternal seperti
PostgreSQL.

URL Live belum dikonfigurasi di repository ini. Setelah deploy, tambahkan URL
yang dihasilkan Streamlit Community Cloud ke bagian ini dan verifikasi akun demo
sebelum mengirimkan tautan UAS.
