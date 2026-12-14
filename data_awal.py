"""Inisialisasi master simulasi SEWAIN tanpa menghapus data yang sudah ada."""

import hashlib

from core import db


AKUN_PENGURUS = (
    ("Alvina Anggi", "alvina", "alvina123", "petugas"),
    ("Mei Saroh", "meisaroh", "meisaroh123", "petugas"),
    ("Nailil Muna", "nailil", "nailil123", "kepala"),
    ("Ayu Wulandari", "ayu", "ayu123", "owner"),
)

# kode, kategori, nama, stok awal, tarif sewa harian (rupiah), kondisi, lokasi
DATA_INVENTARIS = (
    ("AUD-901", "Audio", "Speaker Aktif 12 Inci", 6, 125000, "Baik", "Gudang UKM"),
    ("AUD-902", "Audio", "Mikrofon Nirkabel", 8, 45000, "Baik", "Gudang UKM"),
    ("FTG-901", "Fotografi", "Kamera Dokumentasi", 4, 175000, "Baik", "Sekretariat"),
    ("VIS-901", "Visual", "Proyektor Presentasi", 3, 150000, "Baik", "Sekretariat"),
    ("LOG-901", "Logistik", "Tenda Lipat UKM", 5, 100000, "Baik", "Gudang UKM"),
    ("LOG-902", "Logistik", "Kursi Lipat", 20, 10000, "Baik", "Gudang UKM"),
    ("LGT-901", "Pencahayaan", "Lampu Sorot LED", 5, 65000, "Baik", "Gudang UKM"),
    ("MSK-901", "Musik", "Gitar Akustik", 4, 50000, "Baik", "Sekretariat"),
    ("KOM-901", "Komunikasi", "Handy Talky", 8, 30000, "Baik", "Sekretariat"),
    ("KLS-901", "Kelistrikan", "Kabel Roll 25 Meter", 2, 25000, "Baik", "Gudang UKM"),
    ("SKR-901", "Sekretariat", "Laptop Administrasi", 3, 120000, "Baik", "Sekretariat"),
    ("ATB-901", "Atribut", "Rompi Panitia", 2, 15000, "Baik", "Gudang UKM"),
)

DATA_PENYEWA = (
    ("2609001", "Nadia Putri", "Administrasi Bisnis", "D3-Administrasi Bisnis"),
    ("2609002", "Rizky Pratama", "Teknik Elektro", "D3-Teknik Informatika"),
    ("2609003", "Salsa Maharani", "Akuntansi", "D3-Akuntansi"),
    ("2609004", "Dimas Saputra", "Teknik Mesin", "D3-Teknik Mesin"),
    ("2609005", "Citra Lestari", "Teknik Sipil", "D3-Konstruksi Gedung"),
    ("2609006", "Bagas Wicaksono", "Administrasi Bisnis", "D3-Manajemen Pemasaran"),
)


def isi():
    """Pastikan skema, akun resmi, 12 barang demo, dan penyewa simulasi tersedia."""
    db.init_db(seed_demo_data=False)
    with db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for nama, username, password, role in AKUN_PENGURUS:
            conn.execute(
                """INSERT INTO users
                (nama_lengkap,username,password_hash,role,status)
                VALUES(?,?,?,?, 'Aktif')
                ON CONFLICT(username) DO NOTHING""",
                (
                    nama,
                    username,
                    hashlib.sha256(password.encode("utf-8")).hexdigest(),
                    role,
                ),
            )

        kategori = {
            row["nama"]: row["id"]
            for row in conn.execute("SELECT id,nama FROM kategori")
        }
        for code, category, name, stock, rate, condition, location in DATA_INVENTARIS:
            conn.execute(
                """INSERT INTO inventaris
                (kode,nama,kategori_id,jumlah,tersedia,harga,kondisi,lokasi)
                VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(kode) DO NOTHING""",
                (
                    code,
                    name,
                    kategori[category],
                    stock,
                    stock,
                    rate,
                    condition,
                    location,
                ),
            )

        for nim, name, department, program in DATA_PENYEWA:
            conn.execute(
                """INSERT INTO mahasiswa
                (nim,nama,jurusan,prodi,no_hp,email)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(nim) DO NOTHING""",
                (
                    nim,
                    name,
                    department,
                    program,
                    "081200000000",
                    f"{nim}@mahasiswa.example",
                ),
            )
        conn.commit()
    return {
        "akun": len(AKUN_PENGURUS),
        "barang": len(DATA_INVENTARIS),
        "penyewa": len(DATA_PENYEWA),
    }


if __name__ == "__main__":
    print(isi())
