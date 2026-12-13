"""Sewain: sistem penyewaan inventaris UKM."""
import hashlib
import hmac

import streamlit as st

st.set_page_config(
    page_title="Sewain",
    page_icon=":material/inventory_2:",
    layout="wide",
    initial_sidebar_state="expanded",
)

from core import db, styles
from core.utils import HALAMAN
from views.common import PESAN_AKSES_PIMPINAN
from views import (
    audit_log,
    auth,
    dashboard,
    data_penyewa,
    dasbor_owner,
    inventaris,
    laporan,
    manajemen_akun,
    penyewaan_baru,
    pengembalian,
    riwayat,
    tentang,
)

styles.inject()
db.init_db()
st.session_state.setdefault("logged_in", False)
st.markdown(
    """
    <style>
    [data-testid="stDataObjectViz"] th,
    div[data-testid="stTable"] th,
    [data-testid="stDataFrame"] [role="columnheader"],
    [data-testid="stDataFrame"] [role="columnheader"] *,
    [data-testid="stDataEditor"] [role="columnheader"],
    [data-testid="stDataEditor"] [role="columnheader"] * {
        text-align: center !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if not st.session_state["logged_in"]:
    auth.render()
    st.stop()

current_user = st.session_state.get("current_user")
if not isinstance(current_user, dict):
    current_user = None
else:
    current_user = db.get_user_by_id(current_user.get("id"))
if not current_user or current_user.get("status") != "Aktif" or current_user.get("role") not in {
    "petugas",
    "kepala",
    "owner",
}:
    st.session_state.clear()
    st.session_state["session_warning"] = (
        "Akun Anda sudah dinonaktifkan (demisioner). "
        "Hubungi Kepala Divisi Logistik aktif jika terjadi kesalahan."
    )
    auth.render()
    st.rerun()
st.session_state["current_user"] = current_user

RUTE = {
    "Dashboard": dashboard.render,
    "Dasbor KPI Owner": dasbor_owner.render,
    "Penyewaan Baru": penyewaan_baru.render,
    "Pengembalian": pengembalian.render,
    "Riwayat Penyewaan": riwayat.render,
    "Laporan": laporan.render,
    "Inventaris": inventaris.render,
    "Data Penyewa": data_penyewa.render,
    "Tentang": tentang.render,
    "Log Aktivitas": audit_log.render,
    "Manajemen Akun Pengguna": manajemen_akun.render,
}

operational_pages = {
    "Dashboard",
    "Penyewaan Baru",
    "Pengembalian",
    "Riwayat Penyewaan",
    "Inventaris",
    "Data Penyewa",
}
petugas_menu = [
    "Dashboard",
    "Inventaris",
    "Data Penyewa",
    "Penyewaan Baru",
    "Pengembalian",
    "Riwayat Penyewaan",
]
kepala_pages = operational_pages | {
    "Laporan",
    "Tentang",
    "Log Aktivitas",
    "Manajemen Akun Pengguna",
}
allowed_pages = {
    "petugas": operational_pages,
    "kepala": kepala_pages,
    "owner": {"Dasbor KPI Owner"},
}[current_user["role"]]
default_page = (
    "Dasbor KPI Owner"
    if current_user["role"] == "owner"
    else "Dashboard"
)


def _navigasi(halaman):
    if st.session_state.get("nav") != halaman:
        st.session_state.pop("last_return_code", None)
    st.session_state["nav"] = halaman


st.session_state.setdefault("nav", default_page)
if st.session_state["nav"] not in allowed_pages:
    if current_user["role"] == "petugas":
        st.error(PESAN_AKSES_PIMPINAN)
        st.stop()
    st.session_state["nav"] = default_page

ikon_navigasi = {
    "Dashboard": ":material/dashboard:",
    "Dasbor KPI Owner": ":material/monitoring:",
    "Penyewaan Baru": ":material/post_add:",
    "Pengembalian": ":material/assignment_return:",
    "Riwayat Penyewaan": ":material/history:",
    "Laporan": ":material/analytics:",
    "Inventaris": ":material/inventory_2:",
    "Data Penyewa": ":material/groups:",
    "Tentang": ":material/info:",
    "Log Aktivitas": ":material/manage_search:",
    "Manajemen Akun Pengguna": ":material/manage_accounts:",
}
role_labels = {
    "petugas": "Petugas",
    "kepala": "Kepala",
    "owner": "Owner",
}

with st.sidebar:
    st.markdown(
        """
        <div class="brand">
            <div class="brand-logo"><span class="material-symbols-rounded">inventory_2</span></div>
            <div><div class="brand-name">Sewain</div><div class="brand-sub">INVENTARIS • UKM</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("### Menu Utama")
    menu_pages = petugas_menu if current_user["role"] == "petugas" else HALAMAN
    for halaman in menu_pages:
        if halaman not in allowed_pages:
            continue
        st.button(
            halaman,
            key=f"nav_{halaman}",
            icon=ikon_navigasi[halaman],
            type="primary" if st.session_state["nav"] == halaman else "secondary",
            width="stretch",
            on_click=_navigasi,
            args=(halaman,),
        )
    st.divider()
    st.markdown(
        '<div class="sidebar-info"><span class="online-dot"></span> '
        '<b>Sistem Penyewaan UKM</b></div>',
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("Pengguna aktif")
    st.markdown(f"**{current_user['nama_lengkap']}**")
    st.caption(f"@{current_user['username']}")
    st.markdown(
        f'<span style="display:inline-block;padding:3px 9px;border-radius:999px;'
        f'background:#ffffff24;font-size:12px;font-weight:700">'
        f'{role_labels[current_user["role"]]}</span>',
        unsafe_allow_html=True,
    )
    with st.expander("Ganti sandi sendiri"):
        with st.form("change_password_form"):
            current_password = st.text_input(
                "Password saat ini",
                type="password",
                key="change_current_password",
            )
            new_password = st.text_input(
                "Password baru",
                type="password",
                key="change_new_password",
            )
            confirm_password = st.text_input(
                "Konfirmasi password baru",
                type="password",
                key="change_confirm_password",
            )
            change_password = st.form_submit_button("Simpan password")
        if change_password:
            if not current_password or not new_password or not confirm_password:
                st.error("Semua kolom kata sandi wajib diisi.")
            else:
                stored_user = db.query(
                    "SELECT password_hash FROM users WHERE id=?",
                    (current_user["id"],),
                )
                current_hash = hashlib.sha256(
                    current_password.encode("utf-8")
                ).hexdigest()
                if (
                    not stored_user
                    or not hmac.compare_digest(
                        stored_user[0]["password_hash"],
                        current_hash,
                    )
                ):
                    st.error("Password saat ini tidak sesuai.")
                elif len(new_password) < 6:
                    st.error("Password baru harus terdiri dari minimal 6 karakter.")
                elif new_password != confirm_password:
                    st.error("Konfirmasi password baru tidak cocok.")
                else:
                    try:
                        db.change_password(
                            current_user,
                            current_password,
                            new_password,
                        )
                    except ValueError as error:
                        st.error(str(error))
                    else:
                        st.success("Password berhasil diperbarui.")
    if st.button("Keluar / Logout", key="auth_logout", width="stretch"):
        st.session_state["logged_in"] = False
        st.session_state.pop("current_user", None)
        st.session_state["auth_page"] = "login"
        st.session_state["nav"] = default_page
        st.rerun()

RUTE[st.session_state["nav"]]()
