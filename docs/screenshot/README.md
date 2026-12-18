# Screenshot Dokumentasi SEWAIN

Screenshot panduan disimpan pada `panduan/`. Gambar bukti pengujian tersimpan
pada `uji/`; berkas aslinya di `tests/` tetap dipertahankan. Seluruh akun dan
transaksi screenshot menggunakan data simulasi, bukan data produksi.

## Panduan pengguna

| File | Halaman |
|---|---|
| `panduan/01_login.png` | Login SEWAIN |
| `panduan/02_dashboard_petugas.png` | Dashboard Petugas |
| `panduan/03_inventaris.png` | Inventaris dan stok |
| `panduan/04_penyewaan_baru_nota.png` | Form penyewaan dan nota |
| `panduan/05_pengembalian.png` | Pengembalian dan informasi denda |
| `panduan/06_riwayat_penyewaan.png` | Riwayat penyewaan |
| `panduan/07_manajemen_akun_serah_terima.png` | Manajemen akun dan serah terima |
| `panduan/08_log_aktivitas.png` | Log aktivitas |
| `panduan/09_dashboard_kpi_owner.png` | Dashboard KPI Owner |

![Login SEWAIN](panduan/01_login.png)

![Dashboard Petugas](panduan/02_dashboard_petugas.png)

![Inventaris](panduan/03_inventaris.png)

![Form penyewaan baru dan nota](panduan/04_penyewaan_baru_nota.png)

![Pengembalian dan informasi denda](panduan/05_pengembalian.png)

![Riwayat penyewaan](panduan/06_riwayat_penyewaan.png)

![Manajemen akun dan serah terima](panduan/07_manajemen_akun_serah_terima.png)

![Log aktivitas](panduan/08_log_aktivitas.png)

![Dashboard KPI Owner](panduan/09_dashboard_kpi_owner.png)

## Bukti pengujian yang sudah tersedia

Gambar di bawah merupakan bukti yang sebelumnya sudah berada di `tests/`.
Berkas tersebut diperiksa dan disalin tanpa mengubah isi; tidak ada transaksi
produksi atau pengujian baru yang diklaim oleh daftar ini.

![Riwayat transaksi dibatalkan](uji/evidence_cancelled_history_row.png)

![Login gagal](uji/evidence_login_failed.png)

![Perbandingan KPI Owner](uji/evidence_owner_comparison.png)

![Dashboard Owner](uji/evidence_owner_dashboard.png)

![Transaksi Owner](uji/evidence_owner_transactions.png)

![Riwayat Petugas](uji/evidence_petugas_history.png)

## Menjalankan ulang pengambilan screenshot

1. Pasang dependensi screenshot dan Chromium:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements-screenshot.txt
   .\.venv\Scripts\python.exe -m playwright install chromium
   ```

2. Siapkan database simulasi terpisah dari `core/sewain.db`, lalu jalankan
   seed idempoten:

   ```powershell
   $env:SEWAIN_DB_PATH = "$env:TEMP\sewain-screenshot.db"
   .\.venv\Scripts\python.exe isi_contoh.py
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

3. Pada terminal lain, atur kredensial demo secara lokal. Jangan menaruhnya di
   script atau repository:

   ```powershell
   $env:SEWAIN_URL = "http://127.0.0.1:8501"
   $env:SEWAIN_PETUGAS_USERNAME = "..."
   $env:SEWAIN_PETUGAS_PASSWORD = "..."
   $env:SEWAIN_KEPALA_USERNAME = "..."
   $env:SEWAIN_KEPALA_PASSWORD = "..."
   $env:SEWAIN_OWNER_USERNAME = "..."
   $env:SEWAIN_OWNER_PASSWORD = "..."
   $env:SEWAIN_RETURN_LOAN_CODE = "..."
   .\.venv\Scripts\python.exe scripts\capture_screenshots.py --create-local-demo-loan
   ```

`--create-local-demo-loan` hanya membuat nota ketika URL adalah localhost atau
loopback, agar tangkapan form dan nota berasal dari UI tanpa menyentuh data
produksi. Tanpa opsi itu, nota harus sudah tersedia di sesi atau screenshot
tersebut akan dilaporkan gagal. `SEWAIN_RETURN_LOAN_CODE` bersifat opsional;
atur ke kode pinjaman aktif yang ingin dibuka pada halaman pengembalian.
Screenshot PNG yang valid tidak ditimpa secara default; gunakan `--overwrite`
hanya jika memang ingin memperbaruinya.

## Diagram ERD

Untuk ekspor ERD, buka `../erd/erd-sewain.drawio` di Draw.io/app.diagrams.net
dan ekspor melalui **File > Export as > PNG**. Simpan hasil bila diperlukan
sebagai `../erd/erd-sewain.png`.
