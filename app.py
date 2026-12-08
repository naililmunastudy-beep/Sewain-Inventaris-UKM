"""Sewain: sistem penyewaan inventaris UKM."""
import streamlit as st

st.set_page_config(
    page_title="Sewain",
    page_icon=":material/inventory_2:",
    layout="wide",
    initial_sidebar_state="expanded",
)

from core import db, styles
from core.utils import HALAMAN
from views import (
    audit_log,
    auth,
    dashboard,
    data_penyewa,
    inventaris,
    laporan,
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

RUTE = {
    HALAMAN[0]: dashboard.render,
    HALAMAN[1]: penyewaan_baru.render,
    HALAMAN[2]: pengembalian.render,
    HALAMAN[3]: riwayat.render,
    HALAMAN[4]: laporan.render,
    HALAMAN[5]: inventaris.render,
    HALAMAN[6]: data_penyewa.render,
    HALAMAN[7]: tentang.render,
    HALAMAN[8]: audit_log.render,
}

if not st.session_state["logged_in"]:
    auth.render()
    st.stop()

current_user = st.session_state.get("current_user")
if not isinstance(current_user, dict) or current_user.get("role") not in {
    "admin",
    "petugas",
}:
    st.session_state["logged_in"] = False
    st.session_state.pop("current_user", None)
    auth.render()
    st.stop()


def _navigasi(halaman):
    if st.session_state.get("nav") != halaman:
        st.session_state.pop("last_return_code", None)
    st.session_state["nav"] = halaman


st.session_state.setdefault("nav", HALAMAN[0])
allowed_for_petugas = {
    HALAMAN[0],
    HALAMAN[1],
    HALAMAN[2],
    HALAMAN[3],
    HALAMAN[4],
    HALAMAN[5],
    HALAMAN[7],
}
allowed_pages = (
    set(RUTE)
    if current_user.get("role") == "admin"
    else allowed_for_petugas
)
if st.session_state["nav"] not in allowed_pages:
    st.session_state["nav"] = HALAMAN[0]
with st.sidebar:
    st.markdown("""
        <div class="brand">
            <div class="brand-logo"><span class="material-symbols-rounded">inventory_2</span></div>
            <div><div class="brand-name">Sewain</div><div class="brand-sub">INVENTARIS • UKM</div></div>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("### Menu Utama")
    ikon_navigasi = [
        ":material/dashboard:",
        ":material/post_add:",
        ":material/assignment_return:",
        ":material/history:",
        ":material/analytics:",
        ":material/inventory_2:",
        ":material/groups:",
        ":material/info:",
        ":material/manage_search:",
    ]
    for halaman, ikon in zip(HALAMAN, ikon_navigasi):
        if halaman not in allowed_pages:
            continue
        st.button(
            halaman,
            key=f"nav_{halaman}",
            icon=ikon,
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
    st.text(current_user["nama_lengkap"])
    role_label = "Admin" if current_user["role"] == "admin" else "Petugas"
    st.caption(f"@{current_user['username']} · {role_label}")
    with st.expander("Ganti password"):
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
            if new_password != confirm_password:
                st.error("Password baru dan konfirmasi password harus sama persis.")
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
                    st.success("Password berhasil diubah.")
    if st.button("Keluar / Logout", key="auth_logout", width="stretch"):
        st.session_state["logged_in"] = False
        st.session_state.pop("current_user", None)
        st.session_state["auth_page"] = "login"
        st.session_state["nav"] = HALAMAN[0]
        st.rerun()

RUTE[st.session_state["nav"]]()
