import pandas as pd
import streamlit as st

from core import db
from views.common import display_table, header, require_roles


def render():
    if not require_roles({"kepala"}):
        return
    header(
        "ADMINISTRASI",
        "Manajemen Akun Pengguna",
        "Daftarkan akun internal dan atur peran pengguna.",
    )
    actor = st.session_state["current_user"]
    users = db.query(
        "SELECT id,nama_lengkap,username,role,created_at FROM users ORDER BY username"
    )
    if users:
        accounts = pd.DataFrame(users)
        accounts.columns = ["ID", "Nama lengkap", "Username", "Role", "Dibuat"]
        display_table(accounts)

    create_tab, role_tab = st.tabs(["Tambah pengguna", "Ubah role"])
    with create_tab:
        with st.form("managed_user_create", clear_on_submit=True):
            name = st.text_input("Nama Lengkap")
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            role = st.selectbox("Role", ["petugas", "kepala", "owner"])
            submitted = st.form_submit_button("Tambah pengguna", type="primary")
        if submitted:
            try:
                db.create_managed_user(name, username, password, role, actor)
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            else:
                st.success(f"Akun {username.strip()} berhasil dibuat.")
                st.rerun()

    with role_tab:
        usernames = [user["username"] for user in users]
        if not usernames:
            st.info("Belum ada akun pengguna.")
            return
        target = st.selectbox("Pilih akun", usernames, key="managed_role_username")
        next_role = st.selectbox(
            "Role baru",
            ["petugas", "kepala", "owner"],
            key="managed_role_value",
        )
        if st.button("Simpan role", type="primary", key="managed_role_save"):
            try:
                db.update_user_role(target, next_role, actor)
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            else:
                st.success(f"Role akun {target} berhasil diperbarui.")
                st.rerun()
