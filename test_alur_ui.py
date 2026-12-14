from datetime import date, timedelta
from pathlib import Path

from streamlit.testing.v1 import AppTest

from core import db


APP = Path(__file__).with_name("app.py")


def test_alur_petugas_login_inventaris_penyewa_sewa_pengembalian_dashboard(sewain_db):
    app = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not app.exception

    app.text_input(key="login_username").set_value("alvina")
    app.text_input(key="login_password").set_value("alvina123")
    app.button(key="auth_login").click().run()
    assert not app.exception
    assert app.session_state["current_user"]["role"] == "petugas"
    assert app.session_state["nav"] == "Dashboard"

    app.button(key="nav_Inventaris").click().run()
    assert not app.exception
    assert app.session_state["nav"] == "Inventaris"
    assert not any(button.label == "Simpan inventaris" for button in app.button)

    app.button(key="nav_Data Penyewa").click().run()
    assert not app.exception
    renter_nim = "2700201"
    app.text_input(key="penyewa_tambah_nim_0").set_value(renter_nim)
    app.text_input(key="penyewa_tambah_nama_0").set_value("Penyewa Alur UI")
    app.selectbox(key="penyewa_tambah_jurusan_0").select("Teknik Elektro").run()
    app.selectbox(key="penyewa_tambah_prodi_0_Teknik Elektro").select(
        "D3-Teknik Informatika"
    )
    app.text_input(key="penyewa_tambah_no_hp_0").set_value("081234567891")
    app.text_input(key="penyewa_tambah_email_0").set_value("alur@example.test")
    app.button(key="penyewa_tambah_simpan_0").click().run()
    assert not app.exception
    renter = db.get_student_by_nim(renter_nim)
    assert renter["nama"] == "Penyewa Alur UI"

    item = db.query(
        "SELECT id,tersedia FROM inventaris WHERE kode='AUD-901'"
    )[0]
    rental_date = date.today()
    due_date = rental_date + timedelta(days=2)
    code = db.create_loan(
        renter["id"],
        rental_date.isoformat(),
        due_date.isoformat(),
        [(item["id"], 1)],
        "Alur pengguna end-to-end",
        actor=app.session_state["current_user"],
    )
    loan_id = db.query("SELECT id FROM peminjaman WHERE kode=?", (code,))[0]["id"]
    result = db.return_loan(
        loan_id,
        (due_date + timedelta(days=2)).isoformat(),
        actor=app.session_state["current_user"],
    )
    assert result["total_denda"] == 2 * db.DENDA_PER_HARI

    app.button(key="nav_Riwayat Penyewaan").click().run()
    assert not app.exception
    history = db.query(
        """SELECT p.kode,p.status,p.created_by,p.returned_by,r.total_denda
        FROM peminjaman p JOIN pengembalian r ON r.peminjaman_id=p.id
        WHERE p.kode=?""",
        (code,),
    )[0]
    assert (
        history["status"],
        history["created_by"],
        history["returned_by"],
        history["total_denda"],
    ) == ("Selesai", "alvina", "alvina", 2 * db.DENDA_PER_HARI)

    app.button(key="nav_Dashboard").click().run()
    assert not app.exception
    assert app.session_state["nav"] == "Dashboard"
    metrics = {metric.label: str(metric.value) for metric in app.metric}
    assert set(metrics) == {
        "Stok tersedia / total unit",
        "Unit sedang dipinjam",
        "Transaksi periode ini",
        "Transaksi terlambat",
    }
    borrowed_units = db.query(
        "SELECT COALESCE(SUM(jumlah-tersedia),0) AS n FROM inventaris"
    )[0]["n"]
    assert metrics["Unit sedang dipinjam"] == str(borrowed_units)
    period = (date.today().replace(day=1).isoformat(), date.today().isoformat())
    period_transactions = db.query(
        "SELECT COUNT(*) AS n FROM peminjaman WHERE tanggal_pinjam BETWEEN ? AND ?",
        period,
    )[0]["n"]
    assert metrics["Transaksi periode ini"] == str(period_transactions)
    assert db.query(
        "SELECT tersedia FROM inventaris WHERE id=?", (item["id"],)
    )[0]["tersedia"] == item["tersedia"]
