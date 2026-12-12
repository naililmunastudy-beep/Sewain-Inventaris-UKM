import pandas as pd
import streamlit as st

from core import db
from views.common import display_table, header, require_roles


def _status_label(status):
    return "🟢 Aktif" if status == "Aktif" else "🔴 Nonaktif"


def render():
    if not require_roles({"kepala"}):
        return
    header(
        "ADMINISTRASI",
        "Manajemen Akun Pengguna",
        "Kelola status, role, dan serah terima kepengurusan UKM.",
    )
    actor = st.session_state["current_user"]
    users = db.query(
        "SELECT id,nama_lengkap,username,role,status,created_at "
        "FROM users ORDER BY username"
    )
    if users:
        accounts = pd.DataFrame(users)
        accounts["status"] = accounts["status"].map(_status_label)
        accounts = accounts[
            ["id", "nama_lengkap", "username", "role", "status"]
        ]
        accounts.columns = ["ID", "Nama Lengkap", "Username", "Role", "Status"]
        display_table(accounts)
    else:
        st.info("Belum ada akun pengguna.")

    create_tab, role_tab, status_tab = st.tabs([
        "Tambah Pengguna",
        "Ubah Role & Serah Terima Jabatan",
        "Status Akun (Aktif / Nonaktif)",
    ])

    with create_tab:
        with st.form("managed_user_create", clear_on_submit=True):
            name = st.text_input("Nama Lengkap")
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            role = st.selectbox("Role", ["petugas", "kepala", "owner"])
            if role in {"kepala", "owner"}:
                active_holder = db.query(
                    "SELECT nama_lengkap,username FROM users "
                    "WHERE role=? AND status='Aktif'",
                    (role,),
                )
                if active_holder:
                    holder = active_holder[0]
                    st.warning(
                        f"Menambah akun {role} akan otomatis menonaktifkan "
                        f"pemegang jabatan aktif {holder['nama_lengkap']} "
                        f"(@{holder['username']}) dan menjalankan serah terima jabatan."
                    )
            submitted = st.form_submit_button("Tambah pengguna", type="primary")
        if submitted:
            try:
                result = db.create_managed_user(
                    name,
                    username,
                    password,
                    role,
                    actor,
                )
            except (PermissionError, ValueError) as error:
                st.error(str(error))
            else:
                st.success(f"Akun {username.strip()} berhasil dibuat.")
                old_holder = result.get("old_holder")
                if role == "kepala" and old_holder and old_holder["username"] == actor["username"]:
                    st.session_state.clear()
                    st.rerun()
                st.rerun()

    with role_tab:
        active_users = [user for user in users if user["status"] == "Aktif"]
        usernames = [user["username"] for user in active_users]
        if not usernames:
            st.info("Belum ada akun aktif.")
        else:
            target = st.selectbox(
                "Pilih akun",
                usernames,
                key="managed_role_username",
            )
            next_role = st.selectbox(
                "Role Baru",
                ["petugas", "kepala", "owner"],
                key="managed_role_value",
            )
            if next_role == "kepala":
                st.warning(
                    "Menyimpan sebagai Kepala akan menonaktifkan Kepala saat ini "
                    "dan mengeluarkan sesi pengguna saat ini (auto-logout). "
                    "Pastikan akun pengganti sudah benar."
                )
            if next_role == "owner":
                st.info(
                    "Menyimpan sebagai Owner akan menonaktifkan akun Owner lama "
                    "dan menjadikan akun target sebagai satu-satunya Owner aktif."
                )
            if st.button("Simpan Role", type="primary", key="managed_role_save"):
                if target == actor["username"]:
                    st.error("Anda tidak dapat mengubah role akun sendiri.")
                else:
                    try:
                        db.update_user_role(target, next_role, actor)
                    except (PermissionError, ValueError) as error:
                        st.error(str(error))
                    else:
                        if next_role == "owner":
                            st.success(
                                "Serah terima jabatan Owner berhasil. "
                                "Akun Owner sebelumnya otomatis dinonaktifkan."
                            )
                            st.rerun()
                        elif next_role == "kepala":
                            st.success("Serah terima jabatan Kepala berhasil.")
                            st.session_state.clear()
                            st.rerun()
                        else:
                            st.success(f"Role akun {target} berhasil diperbarui.")
                            st.rerun()

    with status_tab:
        staff_users = [
            user for user in users
            if user["role"] == "petugas"
            and user["username"] != actor["username"]
        ]
        if not staff_users:
            st.info("Tidak ada akun petugas yang dapat diubah statusnya.")
        else:
            staff_options = {
                f'{user["nama_lengkap"]} (@{user["username"]}) — {_status_label(user["status"])}':
                user["username"]
                for user in staff_users
            }
            selected_label = st.selectbox(
                "Pilih Akun Petugas",
                list(staff_options),
                key="managed_status_username",
            )
            selected_user = next(
                user for user in staff_users
                if user["username"] == staff_options[selected_label]
            )
            next_status = st.selectbox(
                "Status Baru",
                ["Aktif", "Nonaktif"],
                index=0 if selected_user["status"] == "Aktif" else 1,
                key="managed_status_value",
            )
            if st.button("Simpan Status", type="primary", key="managed_status_save"):
                try:
                    db.set_user_status(
                        selected_user["username"],
                        next_status,
                        actor,
                    )
                except (PermissionError, ValueError) as error:
                    st.error(str(error))
                else:
                    st.success(
                        f'Status akun {selected_user["username"]} berhasil '
                        f'diubah menjadi {next_status}.'
                    )
                    st.rerun()
