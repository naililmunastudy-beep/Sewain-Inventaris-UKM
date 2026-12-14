import calendar
import os
import sqlite3
import re
from pathlib import Path
from datetime import date, datetime, timedelta
from core.migrations import migrate_schema
from core.utils import DENDA_PER_HARI, validasi_penyewa
from keamanan import hash_password, verify_password

DB_PATH = Path(
    os.environ.get(
        "SEWAIN_DB_PATH",
        Path(__file__).resolve().parent / "sewain.db",
    )
)
PREFIX_KATEGORI = {
    "Audio": "AUD",
    "Fotografi": "FTG",
    "Visual": "VIS",
    "Musik": "MSK",
    "Logistik": "LOG",
    "Kelistrikan": "KLS",
    "Pencahayaan": "LGT",
    "Komunikasi": "KOM",
    "Dekorasi": "DKR",
    "Sekretariat": "SKR",
    "Kesehatan": "KSH",
    "Kebersihan": "KBR",
    "Perkakas": "PRK",
    "Atribut": "ATB",
    "Konsumsi": "KNS",
}
KONDISI_BARANG = ("Baik", "Rusak Ringan", "Rusak Berat")
PESAN_AKSES_DITOLAK = (
    "Akses ditolak: Anda tidak memiliki izin untuk tindakan ini."
)
KATEGORI_SEED = (
    ("KAT-001", "Atribut", "Pakaian khusus, identitas panitia, dan kostum pementasan."),
    ("KAT-002", "Audio", "Peralatan pengeras dan pengolah suara untuk kegiatan indoor maupun outdoor."),
    ("KAT-003", "Dekorasi", "Properti dan perlengkapan untuk menghias area panggung atau ruangan."),
    ("KAT-004", "Fotografi", "Perangkat untuk keperluan dokumentasi visual, pengambilan foto, dan video."),
    ("KAT-005", "Kebersihan", "Peralatan sanitasi untuk menjaga kebersihan lokasi kegiatan dan sekretariat."),
    ("KAT-006", "Kelistrikan", "Perangkat penyalur dan pendistribusi daya listrik lokasi kegiatan."),
    ("KAT-007", "Kesehatan", "Perlengkapan medis dasar untuk penanganan darurat dan keselamatan."),
    ("KAT-008", "Komunikasi", "Alat koordinasi dan komunikasi jarak jauh antarpanitia di lapangan."),
    ("KAT-009", "Konsumsi", "Perlengkapan penunjang penyediaan makanan dan minuman kegiatan."),
    ("KAT-010", "Logistik", "Perlengkapan operasional acara, pemetaan area, dan kebutuhan lapangan."),
    ("KAT-011", "Musik", "Instrumen dan alat musik pendukung untuk latihan maupun pertunjukan."),
    ("KAT-012", "Pencahayaan", "Perlengkapan tata cahaya dan tata panggung untuk mempercantik suasana event."),
    ("KAT-013", "Perkakas", "Alat-alat teknik manual untuk perbaikan dan persiapan teknis acara."),
    ("KAT-014", "Sekretariat", "Peralatan penunjang administrasi, operasional ruang UKM, dan rapat."),
    ("KAT-015", "Visual", "Media presentasi dan penayangan konten visual dalam acara."),
)
KATEGORI_LAMA = {
    "Alat Musik": "Musik",
    "Alat Tulis Kantor": "Sekretariat",
    "Dokumentasi": "Fotografi",
    "Elektronik": "Visual",
    "Furniture": "Sekretariat",
    "Keamanan": "Logistik",
    "Kesehatan dan P3K": "Kesehatan",
    "Komputer dan IT": "Sekretariat",
    "Jaringan": "Komunikasi",
    "Laboratorium": "Perkakas",
    "Olahraga": "Logistik",
    "Penyimpanan": "Logistik",
    "Perlengkapan Acara": "Logistik",
    "Perlengkapan Rapat": "Sekretariat",
    "Publikasi": "Visual",
    "Seni dan Dekorasi": "Dekorasi",
    "Seragam dan Atribut": "Atribut",
    "Tenda dan Lapangan": "Logistik",
}
INVENTARIS_SEED = (
    ("ATB-001", "Atribut", "Rompi Panitia", 1, 1, 15000, "Gudang UKM", ()),
    ("ATB-002", "Atribut", "Jas Almamater/Organisasi", 1, 1, 25000, "Gudang UKM", ()),
    ("AUD-001", "Audio", "Speaker Portable", 6, 4, 1250000, "Gudang UKM", ()),
    ("AUD-002", "Audio", "Mikrofon Wireless", 6, 0, 675000, "Gudang UKM", ()),
    ("AUD-003", "Audio", "Mixer Audio 8 Channel", 2, 0, 2200000, "Gudang UKM", ()),
    ("AUD-004", "Audio", "Cable Jack Sound", 1, 1, 35000, "Gudang UKM", ()),
    ("DKR-001", "Dekorasi", "Stand Banner", 1, 1, 45000, "Gudang UKM", ()),
    ("DKR-002", "Dekorasi", "Backdrop", 1, 1, 150000, "Gudang UKM", ()),
    ("DKR-003", "Dekorasi", "Karpet Merah", 1, 0, 75000, "Gudang UKM", ()),
    ("DKR-004", "Dekorasi", "Bendera UKM", 1, 1, 20000, "Gudang UKM", ()),
    ("FTG-001", "Fotografi", "Tripod Kamera", 5, 4, 450000, "Sekretariat", ()),
    ("FTG-002", "Fotografi", "Kamera DSLR Canon", 2, 2, 7200000, "Sekretariat", ("Kamera DSLR/Mirrorless", "Kamera Mirrorless")),
    ("FTG-003", "Fotografi", "Webcam Logitech", 1, 0, 825000, "Gudang UKM", ("Webcam Logitach",)),
    ("FTG-004", "Fotografi", "Lensa Kamera", 1, 1, 1500000, "Gudang UKM", ("Lensa",)),
    ("FTG-005", "Fotografi", "Memory Card", 1, 1, 120000, "Gudang UKM", ()),
    ("KBR-001", "Kebersihan", "Sapu & Alat Pel", 1, 1, 30000, "Gudang UKM", ()),
    ("KBR-002", "Kebersihan", "Tempat Sampah Portabel", 1, 1, 25000, "Gudang UKM", ()),
    ("KLS-001", "Kelistrikan", "Kabel Roll", 10, 10, 185000, "Gudang UKM", ()),
    ("KLS-002", "Kelistrikan", "Stopkontak Extension", 1, 1, 65000, "Gudang UKM", ()),
    ("KNS-001", "Konsumsi", "Dispenser Air", 1, 1, 85000, "Gudang UKM", ()),
    ("KNS-002", "Konsumsi", "Kompor Portable", 1, 1, 110000, "Gudang UKM", ()),
    ("KNS-003", "Konsumsi", "Termos Es", 1, 1, 70000, "Gudang UKM", ()),
    ("KOM-001", "Komunikasi", "Router Wi-Fi", 2, 0, 575000, "Sekretariat", ()),
    ("KOM-002", "Komunikasi", "Handy Talky", 6, 6, 780000, "Sekretariat", ()),
    ("KOM-003", "Komunikasi", "Megafon", 1, 1, 250000, "Gudang UKM", ()),
    ("KSH-001", "Kesehatan", "Kotak P3K", 3, 3, 225000, "Sekretariat", ()),
    ("KSH-002", "Kesehatan", "Tandu Lipat", 1, 1, 450000, "Gudang UKM", ()),
    ("LGT-001", "Pencahayaan", "Lampu LED Panggung", 8, 8, 340000, "Gudang UKM", ()),
    ("LGT-002", "Pencahayaan", "LED Bar", 1, 1, 420000, "Gudang UKM", ()),
    ("LGT-003", "Pencahayaan", "Stand Lampu", 1, 1, 125000, "Gudang UKM", ()),
    ("LOG-001", "Logistik", "Kursi Lipat", 40, 27, 275000, "Gudang UKM", ()),
    ("LOG-002", "Logistik", "Meja Lipat", 12, 12, 525000, "Gudang UKM", ()),
    ("LOG-003", "Logistik", "Tenda Lipat", 2, 2, 1850000, "Gudang UKM", ("Tenda Lipat/Pleton", "Tenda Pleton")),
    ("LOG-004", "Logistik", "Terpal", 1, 1, 95000, "Gudang UKM", ()),
    ("LOG-005", "Logistik", "Container Box", 1, 1, 135000, "Gudang UKM", ()),
    ("MSK-001", "Musik", "Gitar Akustik", 2, 0, 1125000, "Gudang UKM", ("Gitar Akustik/Listrik",)),
    ("MSK-002", "Musik", "Gitar Elektrik", 1, 0, 1800000, "Gudang UKM", ("Gitar", "Gitar Listrik")),
    ("MSK-003", "Musik", "Bass", 1, 1, 165000, "Gudang UKM", ()),
    ("MSK-004", "Musik", "Keyboard", 1, 1, 3500000, "Gudang UKM", ()),
    ("MSK-005", "Musik", "Drum Set", 1, 1, 4500000, "Gudang UKM", ()),
    ("MSK-006", "Musik", "Amplifier", 1, 1, 1350000, "Gudang UKM", ()),
    ("PRK-001", "Perkakas", "Palu Sidang", 1, 1, 250000, "Sekretariat", ()),
    ("PRK-002", "Perkakas", "Obeng Set", 1, 1, 75000, "Gudang UKM", ()),
    ("PRK-003", "Perkakas", "Tang & Palu", 1, 1, 85000, "Gudang UKM", ()),
    ("PRK-004", "Perkakas", "Isolasi Listrik", 1, 1, 15000, "Gudang UKM", ()),
    ("SKR-001", "Sekretariat", "Laptop ASUS", 3, 3, 8500000, "Sekretariat", ("Laptop",)),
    ("SKR-002", "Sekretariat", "Printer Epson", 1, 1, 2350000, "Sekretariat", ("Printer",)),
    ("SKR-003", "Sekretariat", "Papan Tulis Whiteboard", 2, 2, 650000, "Sekretariat", ("Papan Tulis", "Papan Tulis (Whiteboard)")),
    ("SKR-004", "Sekretariat", "Stapler Besar", 1, 1, 45000, "Gudang UKM", ()),
    ("VIS-001", "Visual", "Proyektor Epson", 4, 0, 4500000, "Sekretariat", ()),
    ("VIS-002", "Visual", "Layar Proyektor Portable", 2, 2, 950000, "Gudang UKM", ("Layar Proyektor (Screen)",)),
    ("VIS-003", "Visual", "Kabel HDMI/VGA", 1, 1, 60000, "Gudang UKM", ()),
)


def _normalized_name(value):
    return "".join(character.casefold() for character in value if character.isalnum())


def normalisasi_kondisi_barang(value):
    if value is None:
        return "Baik"
    normalized = str(value).strip()
    aliases = {
        "Baik": "Baik",
        "baik": "Baik",
        "Perlu perbaikan": "Rusak Ringan",
        "perlu perbaikan": "Rusak Ringan",
        "Rusak": "Rusak Berat",
        "rusak": "Rusak Berat",
        "Rusak ringan": "Rusak Ringan",
        "rusak ringan": "Rusak Ringan",
        "Rusak berat": "Rusak Berat",
        "rusak berat": "Rusak Berat",
    }
    if normalized in aliases:
        return aliases[normalized]
    if normalized in KONDISI_BARANG:
        return normalized
    raise ValueError("Pilihan kondisi barang tidak valid.")


def hitung_denda(tanggal_rencana, tanggal_kembali):
    def as_date(value):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            try:
                return date.fromisoformat(value)
            except ValueError as error:
                raise ValueError("Format tanggal harus berupa ISO yang valid.") from error
        raise ValueError("Tanggal harus berupa objek date atau teks ISO.")

    tanggal_rencana = as_date(tanggal_rencana)
    tanggal_kembali = as_date(tanggal_kembali)
    lama_terlambat = max(0, (tanggal_kembali - tanggal_rencana).days)
    return lama_terlambat, lama_terlambat * DENDA_PER_HARI


def _category_prefix(conn, kategori_id):
    row = conn.execute("SELECT nama FROM kategori WHERE id=?", (kategori_id,)).fetchone()
    if row is None:
        raise ValueError("Kategori inventaris tidak ditemukan.")
    nama = row["nama"]
    if nama in PREFIX_KATEGORI:
        return PREFIX_KATEGORI[nama]
    letters = re.sub(r"[^A-Za-z]", "", nama).upper()
    return (letters + "XXX")[:3]


def _next_inventory_code(conn, kategori_id):
    prefix = _category_prefix(conn, kategori_id)
    codes = conn.execute(
        "SELECT kode FROM inventaris WHERE kode LIKE ?",
        (f"{prefix}-%",),
    ).fetchall()
    numbers = [
        int(match.group(1))
        for row in codes
        if (match := re.fullmatch(rf"{prefix}-(\d{{3}})", row["kode"]))
    ]
    next_number = max(numbers, default=0) + 1
    return f"{prefix}-{next_number:03d}" if next_number <= 999 else None


def next_inventory_code(kategori_id):
    with connect() as conn:
        return _next_inventory_code(conn, kategori_id)


def _next_category_code(conn):
    codes = conn.execute("SELECT kode FROM kategori WHERE kode LIKE 'KAT-%'").fetchall()
    numbers = [
        int(match.group(1))
        for row in codes
        if (match := re.fullmatch(r"KAT-(\d+)", row["kode"]))
    ]
    return f"KAT-{max(numbers, default=0) + 1:03d}"


def create_category(nama, keterangan, actor=None):
    _require_role(actor, {"kepala"})
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        kode = _next_category_code(conn)
        cursor = conn.execute(
            "INSERT INTO kategori(kode,nama,keterangan) VALUES(?,?,?)",
            (kode, nama, keterangan),
        )
        _write_audit(
            conn, actor, "barang_diubah",
            f"Kategori {kode} - {nama} ditambahkan.",
        )
        conn.commit()
        return kode, cursor.lastrowid


def delete_category(kategori_id, actor=None):
    _require_role(actor, {"kepala"})
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        count = conn.execute(
            "SELECT COUNT(*) FROM inventaris WHERE kategori_id=?",
            (kategori_id,),
        ).fetchone()[0]
        if count:
            raise ValueError(
                f"Kategori tidak dapat dihapus karena masih digunakan oleh {count} barang."
            )
        category = conn.execute(
            "SELECT kode,nama FROM kategori WHERE id=?", (kategori_id,)
        ).fetchone()
        if category is None:
            raise ValueError("Kategori inventaris tidak ditemukan.")
        conn.execute("DELETE FROM kategori WHERE id=?", (kategori_id,))
        _write_audit(
            conn, actor, "barang_diubah",
            f"Kategori {category['kode']} - {category['nama']} dihapus.",
        )
        conn.commit()


def create_inventory(
    nama, kategori_id, jumlah, harga, kondisi, lokasi, actor=None
):
    _require_role(actor, {"kepala"})
    kondisi = normalisasi_kondisi_barang(kondisi)
    if int(jumlah) < 1 or int(harga) < 0:
        raise ValueError("Jumlah barang harus minimal 1 dan harga tidak boleh negatif.")
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        kode = _next_inventory_code(conn, kategori_id)
        if kode is None:
            raise ValueError("Nomor kode untuk prefix kategori ini sudah mencapai 999.")
        conn.execute(
            """INSERT INTO inventaris
            (kode,nama,kategori_id,jumlah,tersedia,harga,kondisi,lokasi)
            VALUES(?,?,?,?,?,?,?,?)""",
            (kode, nama, kategori_id, jumlah, jumlah, harga, kondisi, lokasi),
        )
        _write_audit(
            conn,
            actor,
            "stok_diubah",
            f"Inventaris {kode} dibuat dengan stok awal {int(jumlah)} unit.",
        )
        conn.commit()
        return kode


def update_inventory(
    inventory_id, nama, kategori_id, jumlah, harga, kondisi, lokasi, actor=None
):
    _require_role(actor, {"kepala"})
    kondisi = normalisasi_kondisi_barang(kondisi)
    if int(jumlah) < 1 or int(harga) < 0:
        raise ValueError("Jumlah barang harus minimal 1 dan harga tidak boleh negatif.")
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute(
            "SELECT kode,kategori_id,jumlah,tersedia FROM inventaris WHERE id=?",
            (inventory_id,),
        ).fetchone()
        if current is None:
            raise ValueError("Barang inventaris tidak ditemukan.")
        borrowed = current["jumlah"] - current["tersedia"]
        if jumlah < borrowed:
            raise ValueError(
                f"Jumlah barang tidak boleh kurang dari {borrowed} unit yang sedang disewa."
            )
        if conn.execute("SELECT 1 FROM kategori WHERE id=?", (kategori_id,)).fetchone() is None:
            raise ValueError("Kategori inventaris tidak ditemukan.")

        kode = current["kode"]
        if kategori_id != current["kategori_id"]:
            kode = _next_inventory_code(conn, kategori_id)
            if kode is None:
                raise ValueError("Nomor kode untuk prefix kategori ini sudah mencapai 999.")
        conn.execute(
            """UPDATE inventaris SET kode=?,nama=?,kategori_id=?,jumlah=?,
            tersedia=?,harga=?,kondisi=?,lokasi=? WHERE id=?""",
            (
                kode,
                nama,
                kategori_id,
                jumlah,
                jumlah - borrowed,
                harga,
                kondisi,
                lokasi,
                inventory_id,
            ),
        )
        if int(jumlah) != int(current["jumlah"]):
            _write_audit(
                conn,
                actor,
                "stok_diubah",
                f"Inventaris {kode}: stok {current['jumlah']} menjadi "
                f"{int(jumlah)} unit; tersedia {current['tersedia']} menjadi "
                f"{int(jumlah) - borrowed} unit.",
            )
        _write_audit(
            conn,
            actor,
            "barang_diubah",
            f"Data barang {kode} diperbarui.",
        )
        conn.commit()
        return kode


def delete_inventory(inventory_id, actor=None):
    _require_role(actor, {"kepala"})
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        item = conn.execute(
            "SELECT id,kode,nama,jumlah,tersedia FROM inventaris WHERE id=?",
            (inventory_id,),
        ).fetchone()
        if item is None:
            raise ValueError("Barang inventaris tidak ditemukan.")
        borrowed = int(item["jumlah"]) - int(item["tersedia"])
        if borrowed:
            raise ValueError(
                "Barang tidak dapat dihapus selama masih tercatat sedang disewa."
            )
        conn.execute("DELETE FROM inventaris WHERE id=?", (inventory_id,))
        _write_audit(
            conn,
            actor,
            "stok_diubah",
            f"Stok barang {item['kode']} dihapus dari inventaris "
            f"({item['jumlah']} unit).",
        )
        _write_audit(
            conn,
            actor,
            "inventaris_dihapus",
            f"Barang {item['kode']} - {item['nama']} dihapus dari inventaris.",
        )
        _write_audit(
            conn,
            actor,
            "barang_diubah",
            f"Data barang {item['kode']} dihapus dari inventaris.",
        )
        conn.commit()


def _normalize_inventory_codes(conn):
    items = conn.execute(
        "SELECT id,kode,kategori_id FROM inventaris ORDER BY id"
    ).fetchall()
    reassign = []
    for item in items:
        if item["kategori_id"] is None:
            continue
        prefix = _category_prefix(conn, item["kategori_id"])
        if not re.fullmatch(rf"{prefix}-\d{{3}}", item["kode"]):
            reassign.append(item)

    for item in reassign:
        temporary_code = f"__MIGRATING__{item['id']}"
        while conn.execute(
            "SELECT 1 FROM inventaris WHERE kode=?", (temporary_code,)
        ).fetchone():
            temporary_code += "_"
        conn.execute(
            "UPDATE inventaris SET kode=? WHERE id=?",
            (temporary_code, item["id"]),
        )

    for item in reassign:
        kode = _next_inventory_code(conn, item["kategori_id"])
        if kode is None:
            raise ValueError(
                f"Nomor kode untuk inventaris ID {item['id']} sudah mencapai 999."
            )
        conn.execute("UPDATE inventaris SET kode=? WHERE id=?", (kode, item["id"]))

class _ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        DB_PATH,
        check_same_thread=False,
        factory=_ClosingConnection,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        migrate_schema(conn)
        conn.commit()
    except Exception:
        conn.close()
        raise
    return conn


def _require_role(actor, allowed_roles):
    if not actor or actor.get("role") not in allowed_roles:
        raise PermissionError(PESAN_AKSES_DITOLAK)
    if not actor.get("id"):
        raise PermissionError(PESAN_AKSES_DITOLAK)
    with connect() as conn:
        user = conn.execute(
            "SELECT username,role,status FROM users WHERE id=?",
            (actor["id"],),
        ).fetchone()
    if (
        user is None
        or user["username"] != actor.get("username")
        or user["role"] != actor.get("role")
        or user["status"] != "Aktif"
    ):
        raise PermissionError(PESAN_AKSES_DITOLAK)


def assert_role(actor, allowed_roles):
    """Periksa role dan status akun di sisi database."""
    _require_role(actor, allowed_roles)


def _write_audit(conn, actor, action, detail):
    conn.execute(
        """INSERT INTO audit_logs(waktu,username,role,aksi,detail)
        VALUES(?,?,?,?,?)""",
        (
            datetime.now().isoformat(sep=" ", timespec="seconds"),
            actor["username"],
            actor["role"],
            action,
            detail,
        ),
    )


def record_activity(actor, action, detail=""):
    _require_role(actor, {"petugas", "kepala", "owner"})
    action_value = str(action or "").strip()
    if not action_value:
        raise ValueError("Jenis aktivitas wajib diisi.")
    with connect() as conn:
        _write_audit(conn, actor, action_value, str(detail or "").strip())
        conn.commit()


def _seed(conn, seed_example_students=False):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS kategori (
      id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT UNIQUE NOT NULL,
      nama TEXT UNIQUE NOT NULL, keterangan TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS mahasiswa (
      id INTEGER PRIMARY KEY AUTOINCREMENT, nim TEXT UNIQUE NOT NULL,
      nama TEXT NOT NULL, jurusan TEXT DEFAULT '', prodi TEXT DEFAULT '',
      no_hp TEXT DEFAULT '', email TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS inventaris (
      id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT UNIQUE NOT NULL,
      nama TEXT NOT NULL, kategori_id INTEGER, jumlah INTEGER NOT NULL DEFAULT 0,
        tersedia INTEGER NOT NULL DEFAULT 0, harga INTEGER NOT NULL DEFAULT 0,
        kondisi TEXT DEFAULT 'Baik', lokasi TEXT DEFAULT '',
      FOREIGN KEY(kategori_id) REFERENCES kategori(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS peminjaman (
      id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT UNIQUE NOT NULL,
      mahasiswa_id INTEGER NOT NULL, tanggal_pinjam TEXT NOT NULL,
      tanggal_rencana_kembali TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Dipinjam',
      catatan TEXT DEFAULT '', created_by TEXT, returned_by TEXT, canceled_by TEXT,
      cancellation_reason TEXT NOT NULL DEFAULT '',
      alasan_batal TEXT NOT NULL DEFAULT '',
      FOREIGN KEY(mahasiswa_id) REFERENCES mahasiswa(id)
    );
    CREATE TABLE IF NOT EXISTS detail_peminjaman (
      id INTEGER PRIMARY KEY AUTOINCREMENT, peminjaman_id INTEGER NOT NULL,
        inventaris_id INTEGER, kode_barang TEXT NOT NULL DEFAULT '',
        nama_barang TEXT NOT NULL DEFAULT '', harga_satuan INTEGER NOT NULL DEFAULT 0,
        jumlah INTEGER NOT NULL, kondisi_barang TEXT,
      FOREIGN KEY(peminjaman_id) REFERENCES peminjaman(id) ON DELETE CASCADE,
        FOREIGN KEY(inventaris_id) REFERENCES inventaris(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS pengembalian (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      peminjaman_id INTEGER NOT NULL UNIQUE,
      tanggal_pengembalian TEXT NOT NULL,
      status_pengembalian TEXT NOT NULL,
      kondisi_barang TEXT NOT NULL DEFAULT 'Baik',
      lama_terlambat INTEGER NOT NULL DEFAULT 0,
      denda_per_hari INTEGER NOT NULL DEFAULT 0,
      total_denda INTEGER NOT NULL DEFAULT 0,
      catatan TEXT DEFAULT '',
      FOREIGN KEY(peminjaman_id) REFERENCES peminjaman(id) ON DELETE CASCADE
    );
    CREATE TRIGGER IF NOT EXISTS prevent_category_delete_with_inventory
    BEFORE DELETE ON kategori
    WHEN EXISTS (SELECT 1 FROM inventaris WHERE kategori_id=OLD.id)
    BEGIN
      SELECT RAISE(ABORT, 'Kategori masih digunakan oleh barang inventaris.');
    END;
    """)
    conn.executemany(
        """INSERT INTO kategori(kode,nama,keterangan) VALUES(?,?,?)
        ON CONFLICT(nama) DO UPDATE SET
          kode=excluded.kode,keterangan=excluded.keterangan""",
        KATEGORI_SEED,
    )
    kategori_ids = {
        row["nama"]: row["id"]
        for row in conn.execute("SELECT id,nama FROM kategori").fetchall()
    }
    for nama_lama, nama_baru in KATEGORI_LAMA.items():
        id_lama = kategori_ids.get(nama_lama)
        if id_lama is not None:
            conn.execute(
                "UPDATE inventaris SET kategori_id=? WHERE kategori_id=?",
                (kategori_ids[nama_baru], id_lama),
            )
            conn.execute("DELETE FROM kategori WHERE id=?", (id_lama,))
    if seed_example_students and conn.execute(
        "SELECT COUNT(*) FROM mahasiswa"
    ).fetchone()[0] == 0:
        conn.executemany("INSERT INTO mahasiswa(nim,nama,jurusan,prodi,no_hp,email) VALUES(?,?,?,?,?,?)", [
            ("2401001","Nadia Putri","Administrasi Bisnis","D3-Administrasi Bisnis","081234567801","nadia@example.com"),
            ("2401002","Rizky Pratama","Teknik Elektro","D3-Teknik Informatika","081234567802","rizky@example.com"),
            ("2401003","Salsa Maharani","Akuntansi","D3-Akuntansi","081234567803","salsa@example.com"),
        ])
    if conn.execute("SELECT COUNT(*) FROM inventaris").fetchone()[0] > 0:
        _normalize_inventory_codes(conn)
        conn.commit()
        return
    kategori_ids = {
        row["nama"]: row["id"]
        for row in conn.execute("SELECT id,nama FROM kategori").fetchall()
    }
    alias_to_seed = {
        _normalized_name(alias): seed
        for seed in INVENTARIS_SEED
        for alias in (seed[2], *seed[7])
    }
    matched_ids = {}
    for item in conn.execute("SELECT id,nama FROM inventaris ORDER BY id").fetchall():
        seed = alias_to_seed.get(_normalized_name(item["nama"]))
        if seed and seed[0] not in matched_ids:
            matched_ids[seed[0]] = item["id"]

    for item in conn.execute("SELECT id FROM inventaris").fetchall():
        temporary_code = f"__SEEDING__{item['id']}"
        while conn.execute(
            "SELECT 1 FROM inventaris WHERE kode=?", (temporary_code,)
        ).fetchone():
            temporary_code += "_"
        conn.execute(
            "UPDATE inventaris SET kode=? WHERE id=?",
            (temporary_code, item["id"]),
        )

    next_id = conn.execute("SELECT COALESCE(MAX(id),0) FROM inventaris").fetchone()[0]
    for kode, kategori, nama, jumlah, tersedia, harga, lokasi, _aliases in INVENTARIS_SEED:
        item_id = matched_ids.get(kode)
        if item_id is None:
            next_id += 1
            cursor = conn.execute(
                """INSERT INTO inventaris
                (kode,nama,kategori_id,jumlah,tersedia,harga,kondisi,lokasi)
                VALUES(?,?,?,?,?,?,?,?)""",
                (
                    f"__SEEDING__{next_id}",
                    nama,
                    kategori_ids[kategori],
                    jumlah,
                    tersedia,
                    harga,
                    "Baik",
                    lokasi,
                ),
            )
            item_id = cursor.lastrowid
        conn.execute(
            """UPDATE inventaris SET kode=?,nama=?,kategori_id=?,jumlah=?,
            tersedia=?,harga=?,lokasi=? WHERE id=?""",
            (kode,nama,kategori_ids[kategori],jumlah,tersedia,harga,lokasi,item_id),
        )

    _normalize_inventory_codes(conn)
    conn.commit()

def _seed_demo_transactions():
    with connect() as conn:
        if conn.execute(
            "SELECT 1 FROM schema_migrations WHERE version='demo_transactions_v1'"
        ).fetchone():
            return
        if conn.execute("SELECT COUNT(*) FROM peminjaman").fetchone()[0]:
            return

        students = conn.execute(
            "SELECT id FROM mahasiswa ORDER BY nim LIMIT 2"
        ).fetchall()
        inventory = conn.execute(
            "SELECT id,kode,harga FROM inventaris WHERE kode IN ('AUD-001','ATB-001')"
        ).fetchall()
        students_by_order = [row["id"] for row in students]
        inventory_by_code = {row["kode"]: row for row in inventory}
        if len(students_by_order) < 2 or not {"AUD-001", "ATB-001"}.issubset(
            inventory_by_code
        ):
            raise RuntimeError("Data contoh untuk transaksi simulasi belum tersedia.")

        today = date.today()
        previous_month_start = today.replace(day=1) - timedelta(days=1)
        previous_month_start = previous_month_start.replace(day=1)
        two_months_prior_end = previous_month_start - timedelta(days=1)
        completed_date = two_months_prior_end.replace(day=1) + timedelta(days=5)
        canceled_date = previous_month_start + timedelta(days=5)
        planned_return = completed_date + timedelta(days=1)
        returned_date = planned_return + timedelta(days=2)
        created_at = datetime.now().isoformat(sep=" ", timespec="seconds")

        completed_code = _next_loan_code(conn)
        completed = conn.execute(
            """INSERT INTO peminjaman
            (kode,mahasiswa_id,tanggal_pinjam,tanggal_rencana_kembali,status,
             catatan,created_by,returned_by)
            VALUES(?,?,?,?, 'Selesai',?,?,?)""",
            (
                completed_code,
                students_by_order[0],
                completed_date.isoformat(),
                planned_return.isoformat(),
                "DATA SIMULASI UAS",
                "alvina",
                "meisaroh",
            ),
        )
        conn.execute(
            """INSERT INTO detail_peminjaman
            (peminjaman_id,inventaris_id,kode_barang,nama_barang,harga_satuan,
             jumlah,kondisi_barang)
            SELECT ?,i.id,i.kode,i.nama,i.harga,1,'Baik'
            FROM inventaris i WHERE i.id=?""",
            (completed.lastrowid, inventory_by_code["AUD-001"]["id"]),
        )
        late_days, fine = hitung_denda(planned_return, returned_date)
        conn.execute(
            """INSERT INTO pengembalian
            (peminjaman_id,tanggal_pengembalian,status_pengembalian,
             kondisi_barang,lama_terlambat,denda_per_hari,total_denda,catatan)
            VALUES(?,?, 'Terlambat','Baik',?,?,?,'DATA SIMULASI UAS')""",
            (
                completed.lastrowid,
                returned_date.isoformat(),
                late_days,
                DENDA_PER_HARI,
                fine,
            ),
        )
        _write_audit(
            conn,
            {"username": "alvina", "role": "petugas"},
            "transaksi_dibuat",
            f"Nota simulasi {completed_code} dibuat.",
        )
        _write_audit(
            conn,
            {"username": "meisaroh", "role": "petugas"},
            "transaksi_dikembalikan",
            f"Nota simulasi {completed_code} dikembalikan.",
        )

        canceled_code = _next_loan_code(conn)
        canceled = conn.execute(
            """INSERT INTO peminjaman
            (kode,mahasiswa_id,tanggal_pinjam,tanggal_rencana_kembali,status,
             catatan,created_by,canceled_by,canceled_at,cancellation_reason,
             alasan_batal)
            VALUES(?,?,?,?,'Dibatalkan',?,'alvina','nailil',?,?,?)""",
            (
                canceled_code,
                students_by_order[1],
                canceled_date.isoformat(),
                (canceled_date + timedelta(days=2)).isoformat(),
                "DATA SIMULASI UAS",
                created_at,
                "Data simulasi pembatalan untuk pengujian.",
                "Data simulasi pembatalan untuk pengujian.",
            ),
        )
        conn.execute(
            """INSERT INTO detail_peminjaman
            (peminjaman_id,inventaris_id,kode_barang,nama_barang,harga_satuan,
             jumlah)
            SELECT ?,i.id,i.kode,i.nama,i.harga,1
            FROM inventaris i WHERE i.id=?""",
            (canceled.lastrowid, inventory_by_code["ATB-001"]["id"]),
        )
        _write_audit(
            conn,
            {"username": "alvina", "role": "petugas"},
            "transaksi_dibuat",
            f"Nota simulasi {canceled_code} dibuat.",
        )
        _write_audit(
            conn,
            {"username": "nailil", "role": "kepala"},
            "transaksi_dibatalkan",
            f"Nota {canceled_code} dibatalkan. Alasan: Data simulasi pembatalan untuk pengujian.",
        )

        active_code = _next_loan_code(conn)
        active = conn.execute(
            """INSERT INTO peminjaman
            (kode,mahasiswa_id,tanggal_pinjam,tanggal_rencana_kembali,status,
             catatan,created_by)
            VALUES(?,?,?,?, 'Dipinjam',?,'alvina')""",
            (
                active_code,
                students_by_order[0],
                today.isoformat(),
                (today + timedelta(days=3)).isoformat(),
                "DATA SIMULASI UAS",
            ),
        )
        conn.execute(
            """INSERT INTO detail_peminjaman
            (peminjaman_id,inventaris_id,kode_barang,nama_barang,harga_satuan,
             jumlah,kondisi_barang)
            SELECT ?,i.id,i.kode,i.nama,i.harga,1,'Baik'
            FROM inventaris i WHERE i.kode='AUD-004'""",
            (active.lastrowid,),
        )
        conn.execute(
            "UPDATE inventaris SET tersedia=tersedia-1 WHERE kode='AUD-004'"
        )
        _write_audit(
            conn,
            {"username": "alvina", "role": "petugas"},
            "transaksi_dibuat",
            f"Nota simulasi {active_code} dibuat.",
        )
        _write_audit(
            conn,
            {"username": "alvina", "role": "petugas"},
            "stok_diubah",
            f"Barang AUD-004 berkurang 1 unit karena transaksi {active_code}.",
        )
        conn.execute(
            "INSERT INTO schema_migrations(version) VALUES('demo_transactions_v1')"
        )
        conn.commit()


def init_db(reset=False, seed_demo_data=True):
    database_is_new = reset or not DB_PATH.exists()
    seed_example_students = database_is_new
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    with connect() as conn:
        if not seed_example_students:
            has_student_table = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='mahasiswa'"
            ).fetchone()
            seed_example_students = (
                has_student_table is None
                or conn.execute("SELECT COUNT(*) FROM mahasiswa").fetchone()[0] == 0
            )
        _seed(conn, seed_example_students=seed_example_students)
        migrate_schema(conn)
    if seed_demo_data:
        _seed_demo_transactions()


def verify_user(username, password):
    username_value = str(username or "").strip()
    with connect() as conn:
        user = conn.execute(
            """SELECT id,nama_lengkap,username,password_hash,role,status,created_at
            FROM users WHERE username=?""",
            (username_value,),
        ).fetchone()
        if user is None:
            _write_audit(
                conn,
                {"username": username_value or "unknown", "role": "unknown"},
                "login_gagal",
                "Percobaan login dengan username yang tidak terdaftar.",
            )
            conn.commit()
            return None
        if user["status"] != "Aktif":
            conn.commit()
            return None
        if not verify_password(password, user["password_hash"]):
            _write_audit(
                conn,
                {"username": user["username"], "role": user["role"]},
                "login_gagal",
                "Password yang dimasukkan tidak sesuai.",
            )
            conn.commit()
            return None
        _write_audit(
            conn,
            {"username": user["username"], "role": user["role"]},
            "login_berhasil",
            "Pengguna berhasil masuk.",
        )
        conn.commit()
        return {
            "id": user["id"],
            "nama_lengkap": user["nama_lengkap"],
            "username": user["username"],
            "role": user["role"],
            "status": user["status"],
            "created_at": user["created_at"],
        }


def get_user_by_id(user_id):
    with connect() as conn:
        user = conn.execute(
            """SELECT id,nama_lengkap,username,role,status,created_at
            FROM users WHERE id=?""",
            (user_id,),
        ).fetchone()
    return dict(user) if user else None


def register_user(nama_lengkap, username, password):
    nama_value = str(nama_lengkap or "").strip()
    username_value = str(username or "").strip()
    password_value = str(password or "")
    if not nama_value:
        raise ValueError("Nama lengkap wajib diisi.")
    if not username_value or any(character.isspace() for character in username_value):
        raise ValueError("Username wajib diisi dan tidak boleh mengandung spasi.")
    if len(password_value) < 6:
        raise ValueError("Password harus terdiri dari minimal 6 karakter.")

    password_hash = hash_password(password_value)
    with connect() as conn:
        if conn.execute(
            "SELECT 1 FROM users WHERE username=?", (username_value,)
        ).fetchone():
            raise ValueError("Username sudah terdaftar. Silakan gunakan username lain.")
        try:
            cursor = conn.execute(
                """INSERT INTO users
                (nama_lengkap,username,password_hash,role,status)
                VALUES(?,?,?,'petugas','Aktif')""",
                (nama_value, username_value, password_hash),
            )
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "Username sudah terdaftar. Silakan gunakan username lain."
            ) from error
        _write_audit(
            conn,
            {"username": username_value, "role": "petugas"},
            "akun_dibuat",
            "Akun petugas baru didaftarkan.",
        )
        conn.commit()
        return {"id": cursor.lastrowid}


def create_managed_user(nama_lengkap, username, password, role, actor=None):
    _require_role(actor, {"kepala"})
    nama_value = str(nama_lengkap or "").strip()
    username_value = str(username or "").strip()
    password_value = str(password or "")
    if not nama_value:
        raise ValueError("Nama lengkap wajib diisi.")
    if not username_value or any(character.isspace() for character in username_value):
        raise ValueError("Username wajib diisi dan tidak boleh mengandung spasi.")
    if len(password_value) < 6:
        raise ValueError("Password harus terdiri dari minimal 6 karakter.")
    if role not in {"petugas", "kepala", "owner"}:
        raise ValueError("Role pengguna tidak valid.")
    with connect() as conn:
        old_holder = None
        if role in {"kepala", "owner"}:
            old_holder = conn.execute(
                """SELECT id,nama_lengkap,username FROM users
                WHERE role=? AND status='Aktif'
                ORDER BY id LIMIT 1""",
                (role,),
            ).fetchone()
        try:
            cursor = conn.execute(
                """INSERT INTO users(nama_lengkap,username,password_hash,role,status)
                VALUES(?,?,?,?, 'Aktif')""",
                (
                    nama_value,
                    username_value,
                    hash_password(password_value),
                    role,
                ),
            )
        except sqlite3.IntegrityError as error:
            raise ValueError("Username sudah terdaftar.") from error
        _write_audit(
            conn,
            actor,
            "akun_dibuat",
            f"Akun {username_value} dibuat dengan role {role}.",
        )
        if old_holder:
            conn.execute(
                "UPDATE users SET status='Nonaktif' WHERE id=?",
                (old_holder["id"],),
            )
            holder_name = old_holder["nama_lengkap"]
            _write_audit(
                conn,
                actor,
                "serah_terima_jabatan",
                f"Serah terima {role}: {holder_name} "
                f"(akun {old_holder['username']}) dinonaktifkan; "
                f"{nama_value} (akun {username_value}) ditetapkan sebagai {role}.",
            )
        conn.commit()
        return {
            "id": cursor.lastrowid,
            "old_holder": dict(old_holder) if old_holder else None,
        }


def update_user_role(username, role, actor=None):
    _require_role(actor, {"kepala"})
    username_value = str(username or "").strip()
    if role not in {"petugas", "kepala", "owner"}:
        raise ValueError("Role pengguna tidak valid.")
    if username_value == actor.get("username"):
        raise ValueError("Anda tidak dapat mengubah role akun sendiri.")
    with connect() as conn:
        user = conn.execute(
            "SELECT id,nama_lengkap,username,role,status FROM users WHERE username=?",
            (username_value,),
        ).fetchone()
        if user is None:
            raise ValueError("Username tidak ditemukan.")
        if user["status"] != "Aktif":
            raise ValueError("Hanya akun aktif yang dapat diubah perannya.")
        previous_role = user["role"]
        if role in {"kepala", "owner"}:
            old_holder = conn.execute(
                """SELECT id,nama_lengkap,username FROM users
                WHERE role=? AND status='Aktif' AND id!=?
                ORDER BY id LIMIT 1""",
                (role, user["id"]),
            ).fetchone()
            conn.execute(
                "UPDATE users SET status='Nonaktif' WHERE role=? AND status='Aktif' AND id!=?",
                (role, user["id"]),
            )
            conn.execute(
                "UPDATE users SET role=?,status='Aktif' WHERE id=?",
                (role, user["id"]),
            )
            if old_holder:
                _write_audit(
                    conn,
                    actor,
                    "serah_terima_jabatan",
                    f"Serah terima {role}: {old_holder['nama_lengkap']} "
                    f"(akun {old_holder['username']}) dinonaktifkan; "
                    f"{user['nama_lengkap']} (akun {username_value}) ditetapkan sebagai {role}.",
                )
            else:
                _write_audit(
                    conn,
                    actor,
                    "serah_terima_jabatan",
                    f"Serah terima {role}: {user['nama_lengkap']} "
                    f"(akun {username_value}) ditetapkan sebagai {role}.",
                )
        else:
            conn.execute(
                "UPDATE users SET role='petugas',status='Aktif' WHERE id=?",
                (user["id"],),
            )
        _write_audit(
            conn,
            actor,
            "role_diubah",
            f"Role akun {username_value} diubah dari {previous_role} menjadi {role}.",
        )
        conn.commit()
        return dict(old_holder) if role in {"kepala", "owner"} and old_holder else None


def transfer_jabatan(role, nama_pengganti="", username_pengganti="", password_pengganti="", petugas_username="", actor=None):
    _require_role(actor, {"kepala"})
    role_label = {"kepala": "Kepala", "owner": "Owner"}.get(role)
    if role_label is None:
        raise ValueError("Jabatan yang diserahterimakan tidak valid.")

    new_name = str(nama_pengganti or "").strip()
    new_username = str(username_pengganti or "").strip()
    new_password = str(password_pengganti or "")
    staff_username = str(petugas_username or "").strip()
    direct_mode = bool(new_name or new_username or new_password)

    if direct_mode:
        if not new_name or not new_username or not new_password:
            raise ValueError("Semua kolom pengganti wajib diisi.")
        if any(character.isspace() for character in new_username):
            raise ValueError("Username baru tidak boleh mengandung spasi.")
        if len(new_password) < 6:
            raise ValueError("Password baru harus terdiri dari minimal 6 karakter.")
    elif not staff_username:
        raise ValueError("Pilih petugas aktif sebagai pengganti.")

    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        old_holder = conn.execute(
            """SELECT id,nama_lengkap,username FROM users
            WHERE role=? AND status='Aktif'
            ORDER BY id LIMIT 1""",
            (role,),
        ).fetchone()
        if old_holder is None:
            raise ValueError(f"Tidak ada {role_label} aktif yang dapat diserahterimakan.")

        if direct_mode:
            if conn.execute(
                "SELECT 1 FROM users WHERE username=?",
                (new_username,),
            ).fetchone():
                raise ValueError("Username sudah digunakan.")
            try:
                cursor = conn.execute(
                    """INSERT INTO users
                    (nama_lengkap,username,password_hash,role,status)
                    VALUES(?,?,?,?, 'Aktif')""",
                    (
                        new_name,
                        new_username,
                        hash_password(new_password),
                        role,
                    ),
                )
            except sqlite3.IntegrityError as error:
                raise ValueError("Username sudah digunakan.") from error
            new_holder = {
                "id": cursor.lastrowid,
                "nama_lengkap": new_name,
                "username": new_username,
            }
            audit_detail = (
                f"Serah terima jabatan {role_label} dari "
                f"{old_holder['nama_lengkap']} ke pengurus baru "
                f"{new_name}"
            )
        else:
            new_holder = conn.execute(
                """SELECT id,nama_lengkap,username FROM users
                WHERE username=? AND role='petugas' AND status='Aktif'""",
                (staff_username,),
            ).fetchone()
            if new_holder is None:
                raise ValueError("Petugas aktif yang dipilih tidak ditemukan.")
            conn.execute(
                "UPDATE users SET role=?,status='Aktif' WHERE id=?",
                (role, new_holder["id"]),
            )
            audit_detail = (
                f"Serah terima jabatan {role_label} dari "
                f"{old_holder['nama_lengkap']} ke "
                f"{new_holder['nama_lengkap']}"
            )

        conn.execute(
            "UPDATE users SET status='Nonaktif' WHERE id=?",
            (old_holder["id"],),
        )
        _write_audit(
            conn,
            actor,
            "serah_terima_jabatan",
            audit_detail,
        )
        conn.commit()
        return {
            "old_holder": dict(old_holder),
            "new_holder": dict(new_holder),
        }


def set_user_status(username, status, actor=None):
    _require_role(actor, {"kepala"})
    username_value = str(username or "").strip()
    if status not in {"Aktif", "Nonaktif"}:
        raise ValueError("Status akun tidak valid.")
    if username_value == actor.get("username"):
        raise ValueError("Anda tidak dapat mengubah status akun Kepala yang sedang aktif sendiri.")
    with connect() as conn:
        user = conn.execute(
            "SELECT id,nama_lengkap,username,role,status FROM users WHERE username=?",
            (username_value,),
        ).fetchone()
        if user is None:
            raise ValueError("Username tidak ditemukan.")
        if user["role"] != "petugas":
            raise ValueError("Status akun Kepala atau Owner hanya diubah melalui serah terima jabatan.")
        conn.execute(
            "UPDATE users SET status=? WHERE id=?",
            (status, user["id"]),
        )
        _write_audit(
            conn,
            actor,
            "status_akun_diubah",
            f"Status akun {username_value} ({user['nama_lengkap']}) "
            f"diubah dari {user['status']} menjadi {status}.",
        )
        conn.commit()


def change_password(actor, current_password, new_password, confirm_password=None):
    if not isinstance(actor, dict):
        raise ValueError("Akun pengguna tidak valid.")
    _require_role(actor, {"petugas", "kepala", "owner"})
    current_value = str(current_password or "")
    new_value = str(new_password or "")
    confirm_value = None if confirm_password is None else str(confirm_password)
    if not current_value or not new_value or confirm_value == "":
        raise ValueError("Semua kolom kata sandi wajib diisi.")
    if len(new_value) < 6:
        raise ValueError("Password baru harus terdiri dari minimal 6 karakter.")
    if confirm_value is not None and new_value != confirm_value:
        raise ValueError("Konfirmasi password baru tidak cocok.")
    with connect() as conn:
        user = conn.execute(
            "SELECT password_hash FROM users WHERE id=?",
            (actor.get("id"),),
        ).fetchone()
        if user is None:
            raise ValueError("Akun pengguna tidak ditemukan.")
        if not verify_password(current_value, user["password_hash"]):
            raise ValueError("Password saat ini salah.")
        new_hash = hash_password(new_value)
        if verify_password(new_value, user["password_hash"]):
            raise ValueError("Password baru tidak boleh sama dengan password saat ini.")
        conn.execute(
            "UPDATE users SET password_hash=? WHERE id=?",
            (new_hash, actor["id"]),
        )
        _write_audit(
            conn,
            actor,
            "password_diubah",
            "Pengguna mengubah password akunnya.",
        )
        conn.commit()


def query(sql, params=()):
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def list_penyewa(keyword=""):
    keyword_value = str(keyword or "").strip()
    sql = """
        SELECT m.id, m.nim, m.nama, m.jurusan, m.prodi, m.no_hp, m.email,
               COUNT(p.id) AS jumlah_transaksi
        FROM mahasiswa m
        LEFT JOIN peminjaman p ON p.mahasiswa_id = m.id
    """
    params = ()
    if keyword_value:
        sql += " WHERE m.nama LIKE ? OR m.nim LIKE ?"
        like_keyword = f"%{keyword_value}%"
        params = (like_keyword, like_keyword)
    sql += """
        GROUP BY m.id
        ORDER BY m.nama COLLATE NOCASE, m.nim
    """
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def get_penyewa(penyewa_id):
    with connect() as conn:
        row = conn.execute(
            "SELECT id,nim,nama,jurusan,prodi,no_hp,email FROM mahasiswa WHERE id=?",
            (penyewa_id,),
        ).fetchone()
        return dict(row) if row else None


def get_student_by_nim(nim):
    with connect() as conn:
        row = conn.execute(
            "SELECT id,nim,nama,jurusan,prodi,no_hp,email FROM mahasiswa WHERE nim=?",
            (str(nim or "").strip(),),
        ).fetchone()
        return dict(row) if row else None


def tambah_penyewa(nim, nama, no_hp, email, jurusan, prodi, actor=None):
    _require_role(actor, {"kepala", "petugas"})
    nim_value = str(nim or "").strip()
    nama_value = str(nama or "").strip()
    hp_value = str(no_hp or "").strip()
    email_value = str(email or "").strip()
    jurusan_value = str(jurusan or "").strip()
    prodi_value = str(prodi or "").strip()
    errors = validasi_penyewa(nim, nama, no_hp, email, jurusan, prodi)
    if errors:
        raise ValueError(" ".join(errors))

    with connect() as conn:
        existing = conn.execute("SELECT id,nama FROM mahasiswa WHERE nim=?", (nim_value,)).fetchone()
        if existing:
            raise ValueError(f"NIM {nim_value} sudah terdaftar atas nama {existing['nama']}.")
        conn.execute(
            "INSERT INTO mahasiswa(nim,nama,jurusan,prodi,no_hp,email) VALUES(?,?,?,?,?,?)",
            (nim_value, nama_value, jurusan_value, prodi_value, hp_value, email_value),
        )
        _write_audit(
            conn, actor, "penyewa_diubah",
            f"Data penyewa NIM {nim_value} ditambahkan.",
        )
        conn.commit()
        return conn.execute("SELECT id FROM mahasiswa WHERE nim=?", (nim_value,)).fetchone()["id"]


def ubah_penyewa(penyewa_id, nama, no_hp, email, jurusan, prodi, actor=None):
    _require_role(actor, {"kepala"})
    nama_value = str(nama or "").strip()
    hp_value = str(no_hp or "").strip()
    email_value = str(email or "").strip()
    jurusan_value = str(jurusan or "").strip()
    prodi_value = str(prodi or "").strip()

    with connect() as conn:
        row = conn.execute(
            "SELECT id,nim FROM mahasiswa WHERE id=?", (penyewa_id,)
        ).fetchone()
        if row is None:
            raise ValueError("Data penyewa tidak ditemukan.")
        errors = validasi_penyewa(
            row["nim"], nama_value, hp_value, email_value, jurusan_value, prodi_value
        )
        if errors:
            raise ValueError(" ".join(errors))
        conn.execute(
            "UPDATE mahasiswa SET nama=?,jurusan=?,prodi=?,no_hp=?,email=? WHERE id=?",
            (nama_value, jurusan_value, prodi_value, hp_value, email_value, penyewa_id),
        )
        _write_audit(
            conn, actor, "penyewa_diubah",
            f"Data penyewa NIM {row['nim']} diperbarui.",
        )
        conn.commit()


def hapus_penyewa(penyewa_id, actor=None):
    _require_role(actor, {"kepala"})
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        penyewa = conn.execute(
            "SELECT id,nim FROM mahasiswa WHERE id=?",
            (penyewa_id,),
        ).fetchone()
        if penyewa is None:
            raise ValueError("Data penyewa tidak ditemukan.")
        has_transactions = conn.execute(
            "SELECT 1 FROM peminjaman WHERE mahasiswa_id=? LIMIT 1",
            (penyewa_id,),
        ).fetchone()
        if has_transactions is not None:
            raise ValueError("Penyewa tidak dapat dihapus karena masih memiliki transaksi penyewaan.")
        conn.execute("DELETE FROM mahasiswa WHERE id=?", (penyewa_id,))
        _write_audit(
            conn, actor, "penyewa_diubah",
            f"Data penyewa NIM {penyewa['nim']} dihapus.",
        )
        conn.commit()


def execute(sql, params=()):
    with connect() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid


def _period_business_summary(conn, start_date, end_date):
    period = (start_date, end_date)
    row = conn.execute(
        """SELECT
        (SELECT COUNT(*) FROM peminjaman
         WHERE tanggal_pinjam BETWEEN ? AND ?) AS total_transaksi,
        (SELECT COALESCE(SUM(d.harga_satuan*d.jumlah),0)
         FROM detail_peminjaman d JOIN peminjaman p ON p.id=d.peminjaman_id
         WHERE p.status!='Dibatalkan'
           AND p.tanggal_pinjam BETWEEN ? AND ?) AS total_pendapatan_sewa,
        (SELECT COALESCE(SUM(r.total_denda),0)
         FROM pengembalian r JOIN peminjaman p ON p.id=r.peminjaman_id
         WHERE p.status!='Dibatalkan'
           AND p.tanggal_pinjam BETWEEN ? AND ?) AS total_denda""",
        (*period, *period, *period),
    ).fetchone()
    total_units = conn.execute(
        "SELECT COALESCE(SUM(jumlah),0) FROM inventaris"
    ).fetchone()[0]
    period_days = (
        date.fromisoformat(end_date) - date.fromisoformat(start_date)
    ).days + 1
    rented_unit_days = 0
    if total_units and period_days > 0:
        rows = conn.execute(
            """SELECT p.tanggal_pinjam,p.status,d.jumlah,
            r.tanggal_pengembalian
            FROM peminjaman p
            JOIN detail_peminjaman d ON d.peminjaman_id=p.id
            LEFT JOIN pengembalian r ON r.peminjaman_id=p.id
            WHERE p.status!='Dibatalkan'
              AND p.tanggal_pinjam<=?
              AND (r.tanggal_pengembalian IS NULL OR r.tanggal_pengembalian>=?)""",
            (end_date, start_date),
        ).fetchall()
        period_start = date.fromisoformat(start_date)
        period_end = date.fromisoformat(end_date) + timedelta(days=1)
        today_end = date.today() + timedelta(days=1)
        for rental in rows:
            rental_start = max(
                date.fromisoformat(rental["tanggal_pinjam"]),
                period_start,
            )
            rental_end = (
                date.fromisoformat(rental["tanggal_pengembalian"])
                if rental["tanggal_pengembalian"]
                else today_end
            )
            overlap_end = min(rental_end, period_end, today_end)
            rented_unit_days += max(
                0,
                (overlap_end - rental_start).days,
            ) * int(rental["jumlah"])
    return {
        "total_transaksi": int(row["total_transaksi"]),
        "total_pendapatan_sewa": int(row["total_pendapatan_sewa"]),
        "total_denda": int(row["total_denda"]),
        "total_pendapatan": int(row["total_pendapatan_sewa"])
        + int(row["total_denda"]),
        "persentase_pemanfaatan": (
            rented_unit_days * 100 / (total_units * period_days)
            if total_units and period_days > 0
            else 0.0
        ),
    }


def dashboard_stats(start_date=None, end_date=None):
    with connect() as c:
        stats = {
          "inventaris": c.execute("SELECT COUNT(*) FROM inventaris").fetchone()[0],
          "unit": c.execute("SELECT COALESCE(SUM(jumlah),0) FROM inventaris").fetchone()[0],
          "tersedia": c.execute("SELECT COALESCE(SUM(tersedia),0) FROM inventaris").fetchone()[0],
          "dipinjam": c.execute("SELECT COUNT(*) FROM peminjaman WHERE status='Dipinjam'").fetchone()[0],
          "terlambat": c.execute("SELECT COUNT(*) FROM peminjaman WHERE status='Dipinjam' AND tanggal_rencana_kembali < ?",(date.today().isoformat(),)).fetchone()[0],
          "mahasiswa": c.execute("SELECT COUNT(*) FROM mahasiswa").fetchone()[0],
        }
        if start_date is None or end_date is None:
            return stats
        summary = _period_business_summary(c, start_date, end_date)
        stats.update(
            {
                "total_transaksi": summary["total_transaksi"],
                "barang_disewa": c.execute(
                    """SELECT COALESCE(SUM(d.jumlah),0)
                    FROM peminjaman p
                    JOIN detail_peminjaman d ON d.peminjaman_id=p.id
                    WHERE p.status='Dipinjam'
                      AND p.tanggal_pinjam BETWEEN ? AND ?""",
                    (start_date, end_date),
                ).fetchone()[0],
                "transaksi_selesai": c.execute(
                    """SELECT COUNT(*) FROM peminjaman
                    WHERE status='Selesai' AND tanggal_pinjam BETWEEN ? AND ?""",
                    (start_date, end_date),
                ).fetchone()[0],
                "transaksi_dibatalkan": c.execute(
                    """SELECT COUNT(*) FROM peminjaman
                    WHERE status='Dibatalkan' AND tanggal_pinjam BETWEEN ? AND ?""",
                    (start_date, end_date),
                ).fetchone()[0],
                "total_denda": summary["total_denda"],
                "total_sewa": summary["total_pendapatan_sewa"],
            }
        )
        stats["total_pendapatan"] = summary["total_pendapatan"]
        return stats


def _comparison_period(start, end):
    previous_month_end = start.replace(day=1) - timedelta(days=1)
    is_full_calendar_month = (
        start.day == 1
        and (start.year, start.month) == (end.year, end.month)
        and end.day == calendar.monthrange(end.year, end.month)[1]
    )
    if is_full_calendar_month:
        return (
            previous_month_end.replace(day=1),
            previous_month_end,
        )
    if start.day == 1 and end == date.today():
        return (
            previous_month_end.replace(day=1),
            previous_month_end.replace(day=min(end.day, previous_month_end.day)),
        )

    period_days = (end - start).days + 1
    previous_end = start - timedelta(days=1)
    return previous_end - timedelta(days=period_days - 1), previous_end


def owner_dashboard_data(start_date, end_date, actor=None):
    _require_role(actor, {"owner"})
    try:
        start = date.fromisoformat(str(start_date))
        end = date.fromisoformat(str(end_date))
    except (TypeError, ValueError) as error:
        raise ValueError("Periode tanggal tidak valid.") from error
    if start > end:
        raise ValueError("Tanggal mulai tidak boleh melewati tanggal akhir.")
    period = (start.isoformat(), end.isoformat())
    previous_start, previous_end = _comparison_period(start, end)
    previous_period = (previous_start.isoformat(), previous_end.isoformat())
    with connect() as conn:
        summary = _period_business_summary(conn, *period)
        data = {
            "total_inventaris": conn.execute(
                "SELECT COALESCE(SUM(jumlah),0) FROM inventaris"
            ).fetchone()[0],
            **summary,
            "perbandingan_periode": _period_business_summary(
                conn,
                *previous_period,
            ),
            "periode_sebelumnya": previous_period,
            "stok_inventaris": [
                dict(row)
                for row in conn.execute(
                    """SELECT nama,tersedia AS stok
                    FROM inventaris ORDER BY tersedia,nama COLLATE NOCASE"""
                ).fetchall()
            ],
        }
        data["tren"] = [
            dict(row)
            for row in conn.execute(
                """SELECT p.tanggal_pinjam AS tanggal,
                COALESCE(SUM(CASE WHEN p.status!='Dibatalkan' THEN
                    (SELECT COALESCE(SUM(d.harga_satuan*d.jumlah),0)
                     FROM detail_peminjaman d WHERE d.peminjaman_id=p.id)
                    ELSE 0 END),0) AS pendapatan_sewa,
                COALESCE(SUM(CASE WHEN p.status!='Dibatalkan' THEN
                    (SELECT COALESCE(r.total_denda,0) FROM pengembalian r
                     WHERE r.peminjaman_id=p.id)
                    ELSE 0 END),0) AS pendapatan_denda
                FROM peminjaman p
                WHERE p.tanggal_pinjam BETWEEN ? AND ?
                GROUP BY p.tanggal_pinjam ORDER BY p.tanggal_pinjam""",
                period,
            ).fetchall()
        ]
        data["status_transaksi"] = {
            "Dipinjam": 0,
            "Selesai": 0,
            "Dibatalkan": 0,
        }
        data["status_transaksi"].update(
            {
                row["status"]: row["jumlah"]
                for row in conn.execute(
                    """SELECT status,COUNT(*) AS jumlah FROM peminjaman
                    WHERE tanggal_pinjam BETWEEN ? AND ?
                    GROUP BY status""",
                    period,
                ).fetchall()
            }
        )
        data["top_inventaris"] = [
            dict(row)
            for row in conn.execute(
                """SELECT d.kode_barang AS kode,d.nama_barang AS nama,
                COUNT(DISTINCT p.id) AS frekuensi,SUM(d.jumlah) AS unit_disewa
                FROM detail_peminjaman d
                JOIN peminjaman p ON p.id=d.peminjaman_id
                WHERE p.tanggal_pinjam BETWEEN ? AND ?
                  AND p.status!='Dibatalkan'
                GROUP BY d.kode_barang,d.nama_barang
                ORDER BY frekuensi DESC,unit_disewa DESC,d.nama_barang
                LIMIT 10""",
                period,
            ).fetchall()
        ]
        data["stok_menipis"] = sum(
            1 for row in data["stok_inventaris"] if row["stok"] <= 2
        )
        data["transaksi"] = [
            dict(row)
            for row in conn.execute(
                """SELECT p.kode,p.tanggal_pinjam,m.nama AS penyewa,p.status,
                COALESCE(GROUP_CONCAT(d.nama_barang || ' x ' || d.jumlah, ', '),'')
                    AS barang,
                p.created_by,p.canceled_by,p.canceled_at,
                COALESCE(NULLIF(p.alasan_batal,''),p.cancellation_reason)
                    AS cancellation_reason,
                CASE WHEN p.status='Dibatalkan' THEN 0 ELSE
                    COALESCE(SUM(d.harga_satuan*d.jumlah),0)
                END AS pendapatan_sewa,
                COALESCE(r.total_denda,0) AS pendapatan_denda
                FROM peminjaman p
                JOIN mahasiswa m ON m.id=p.mahasiswa_id
                LEFT JOIN detail_peminjaman d ON d.peminjaman_id=p.id
                LEFT JOIN pengembalian r ON r.peminjaman_id=p.id
                WHERE p.tanggal_pinjam BETWEEN ? AND ?
                GROUP BY p.id ORDER BY p.tanggal_pinjam,p.id""",
                period,
            ).fetchall()
        ]
        for row in data["transaksi"]:
            row["total_pendapatan"] = (
                int(row["pendapatan_sewa"])
                + (
                    0
                    if row["status"] == "Dibatalkan"
                    else int(row["pendapatan_denda"])
                )
            )
            if row["status"] == "Dibatalkan":
                row["pendapatan_denda"] = 0
        return data

def _next_loan_code(conn):
    codes = conn.execute(
        "SELECT kode FROM peminjaman WHERE kode LIKE 'PJM-%'"
    ).fetchall()
    sequence_numbers = [
        int(match.group(1))
        for row in codes
        if (match := re.fullmatch(r"PJM-(\d+)", row["kode"]))
    ]
    return f"PJM-{max(sequence_numbers, default=0) + 1:04d}"


def create_loan(
    mahasiswa_id, tanggal_pinjam, tanggal_kembali, items, catatan="", actor=None
):
    _require_role(actor, {"kepala", "petugas"})
    try:
        tanggal_pinjam = date.fromisoformat(str(tanggal_pinjam))
        tanggal_kembali = date.fromisoformat(str(tanggal_kembali))
    except (TypeError, ValueError) as error:
        raise ValueError("Tanggal sewa dan rencana kembali harus valid.") from error
    if tanggal_kembali < tanggal_pinjam:
        raise ValueError(
            "Tanggal rencana kembali tidak boleh lebih awal dari tanggal sewa."
        )
    catatan = str(catatan or "").strip()
    with connect() as c:
        c.execute("BEGIN IMMEDIATE")
        mahasiswa_id = int(mahasiswa_id)
        mahasiswa = c.execute(
            "SELECT id FROM mahasiswa WHERE id=?",
            (mahasiswa_id,),
        ).fetchone()
        if mahasiswa is None:
            raise ValueError("Penyewa tidak ditemukan dalam data master penyewa.")

        if not items:
            raise ValueError("Data belum terisi semua")
        jumlah_item = {}
        for inv_id, qty in items:
            jumlah_item[inv_id] = jumlah_item.get(inv_id, 0) + int(qty)
        items = list(jumlah_item.items())
        for inv_id, qty in items:
            row = c.execute(
                "SELECT kode,nama,harga,tersedia FROM inventaris WHERE id=?",
                (inv_id,),
            ).fetchone()
            if not row or qty < 1 or qty > row["tersedia"]:
                raise ValueError(
                    f"Stok tersedia tidak cukup untuk {row['nama'] if row else 'inventaris'}."
                )

        kode = _next_loan_code(c)
        cur = c.execute(
            """INSERT INTO peminjaman
            (kode,mahasiswa_id,tanggal_pinjam,tanggal_rencana_kembali,status,
             catatan,created_by) VALUES(?,?,?,?,?,?,?)""",
            (
                kode,
                mahasiswa_id,
                tanggal_pinjam.isoformat(),
                tanggal_kembali.isoformat(),
                "Dipinjam",
                catatan,
                actor["username"],
            ),
        )
        loan_id = cur.lastrowid
        for inv_id, qty in items:
            item = c.execute(
                "SELECT kode,nama,harga FROM inventaris WHERE id=?",
                (inv_id,),
            ).fetchone()
            c.execute(
                """INSERT INTO detail_peminjaman
                  (peminjaman_id,inventaris_id,kode_barang,nama_barang,harga_satuan,jumlah)
                  VALUES(?,?,?,?,?,?)""",
                (loan_id, inv_id, item["kode"], item["nama"], item["harga"], qty),
            )
            c.execute(
                "UPDATE inventaris SET tersedia=tersedia-? WHERE id=?",
                (qty, inv_id),
            )
            _write_audit(
                c,
                actor,
                "stok_diubah",
                f"Barang {item['kode']} berkurang {qty} unit karena transaksi {kode}.",
            )
        _write_audit(
            c,
            actor,
            "transaksi_dibuat",
            f"Nota {kode} dibuat untuk penyewaan {len(items)} jenis barang.",
        )
        c.commit()
    return kode


def cancel_loan(loan_id, reason, actor=None):
    _require_role(actor, {"kepala"})
    reason_value = str(reason or "").strip()
    if not reason_value:
        raise ValueError("Alasan pembatalan wajib diisi.")
    with connect() as c:
        c.execute("BEGIN IMMEDIATE")
        transaction = c.execute(
            "SELECT kode,status FROM peminjaman WHERE id=?",
            (loan_id,),
        ).fetchone()
        if transaction is None:
            raise ValueError("Transaksi tidak ditemukan.")
        if transaction["status"] != "Dipinjam":
            raise ValueError("Hanya transaksi aktif yang dapat dibatalkan.")
        details = c.execute(
            """SELECT d.inventaris_id,d.jumlah,d.kode_barang,i.tersedia,i.jumlah total
            FROM detail_peminjaman d
            LEFT JOIN inventaris i ON i.id=d.inventaris_id
            WHERE d.peminjaman_id=?""",
            (loan_id,),
        ).fetchall()
        for detail in details:
            if detail["inventaris_id"] is not None:
                c.execute(
                    "UPDATE inventaris SET tersedia=MIN(jumlah,tersedia+?) WHERE id=?",
                    (detail["jumlah"], detail["inventaris_id"]),
                )
                _write_audit(
                    c,
                    actor,
                    "stok_diubah",
                    f"Barang {detail['kode_barang']} bertambah {detail['jumlah']} "
                    f"unit karena pembatalan nota {transaction['kode']}.",
                )
        c.execute(
            """UPDATE peminjaman SET status='Dibatalkan',canceled_by=?,
            canceled_at=?,cancellation_reason=?,alasan_batal=? WHERE id=?""",
            (
                actor["username"],
                datetime.now().isoformat(sep=" ", timespec="seconds"),
                reason_value,
                reason_value,
                loan_id,
            ),
        )
        _write_audit(
            c,
            actor,
            "transaksi_dibatalkan",
            f"Nota {transaction['kode']} dibatalkan. Alasan: {reason_value}",
        )
        c.commit()


def return_loan(
    loan_id, tanggal_kembali=None, kondisi=None, catatan="", actor=None
):
    _require_role(actor, {"kepala", "petugas"})
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        transaction = conn.execute(
            """SELECT kode,tanggal_pinjam,tanggal_rencana_kembali,status
            FROM peminjaman WHERE id=?""",
            (loan_id,),
        ).fetchone()
        if not transaction or transaction["status"] != "Dipinjam":
            raise ValueError(
                "Transaksi penyewaan sudah dikembalikan atau tidak ditemukan."
            )

        if tanggal_kembali is None:
            tanggal_kembali = date.today()
        if not isinstance(tanggal_kembali, (date, str)):
            raise ValueError("Tanggal kembali harus berupa tanggal yang valid.")
        if isinstance(tanggal_kembali, datetime):
            tanggal_kembali = tanggal_kembali.date()
        elif isinstance(tanggal_kembali, str):
            try:
                tanggal_kembali = date.fromisoformat(tanggal_kembali)
            except ValueError as error:
                raise ValueError("Format tanggal kembali tidak valid.") from error
        try:
            tanggal_sewa = date.fromisoformat(transaction["tanggal_pinjam"])
            tanggal_rencana = date.fromisoformat(
                transaction["tanggal_rencana_kembali"]
            )
        except (TypeError, ValueError) as error:
            raise ValueError("Tanggal penyewaan pada transaksi tidak valid.") from error
        if tanggal_kembali < tanggal_sewa:
            raise ValueError(
                "Tanggal kembali tidak boleh lebih awal dari tanggal sewa."
            )

        lama_terlambat, total_denda = hitung_denda(
            tanggal_rencana, tanggal_kembali
        )
        details = conn.execute(
            """SELECT id,inventaris_id,jumlah,kode_barang,nama_barang
            FROM detail_peminjaman WHERE peminjaman_id=? ORDER BY id""",
            (loan_id,),
        ).fetchall()
        if kondisi is not None and not isinstance(kondisi, dict):
            raise ValueError("Kondisi barang harus berupa pasangan detail dan kondisi.")
        kondisi = kondisi or {}
        kondisi_by_detail = {}
        for detail_id, value in kondisi.items():
            try:
                detail_id = int(detail_id)
            except (TypeError, ValueError) as error:
                raise ValueError("Detail barang pada kondisi tidak valid.") from error
            kondisi_by_detail[detail_id] = normalisasi_kondisi_barang(value)
        detail_ids = {detail["id"] for detail in details}
        if not set(kondisi_by_detail).issubset(detail_ids):
            raise ValueError(
                "Kondisi memuat barang yang tidak termasuk dalam transaksi."
            )

        kondisi_terburuk = max(
            (
                kondisi_by_detail.get(detail["id"], "Baik")
                for detail in details
            ),
            key=KONDISI_BARANG.index,
            default="Baik",
        )
        conn.execute(
            """INSERT INTO pengembalian
            (peminjaman_id,tanggal_pengembalian,status_pengembalian,
             kondisi_barang,lama_terlambat,denda_per_hari,total_denda,catatan)
            VALUES(?,?,?,?,?,?,?,?)""",
            (
                loan_id,
                tanggal_kembali.isoformat(),
                "Terlambat" if lama_terlambat else "Tepat Waktu",
                kondisi_terburuk,
                lama_terlambat,
                DENDA_PER_HARI,
                total_denda,
                "" if catatan is None else str(catatan).strip(),
            ),
        )
        for detail in details:
            kondisi_detail = kondisi_by_detail.get(detail["id"], "Baik")
            conn.execute(
                "UPDATE detail_peminjaman SET kondisi_barang=? WHERE id=?",
                (kondisi_detail, detail["id"]),
            )
            if detail["inventaris_id"] is not None:
                conn.execute(
                    """UPDATE inventaris
                    SET tersedia=MIN(jumlah,tersedia+?) WHERE id=?""",
                    (detail["jumlah"], detail["inventaris_id"]),
                )
                _write_audit(
                    conn,
                    actor,
                    "stok_diubah",
                    f"Barang {detail['kode_barang']} bertambah "
                    f"{detail['jumlah']} unit karena pengembalian nota "
                    f"{transaction['kode']}.",
                )
        conn.execute(
            """UPDATE peminjaman SET status='Selesai',returned_by=?
            WHERE id=?""",
            (actor["username"], loan_id),
        )
        _write_audit(
            conn,
            actor,
            "transaksi_dikembalikan",
            f"Nota {transaction['kode']} dikembalikan dengan denda "
            f"Rp{total_denda:,}.",
        )
        conn.commit()
        return {
            "kode": transaction["kode"],
            "tanggal_kembali": tanggal_kembali.isoformat(),
            "lama_terlambat": lama_terlambat,
            "total_denda": total_denda,
            "kondisi_barang": kondisi_terburuk,
        }
    finally:
        conn.close()
