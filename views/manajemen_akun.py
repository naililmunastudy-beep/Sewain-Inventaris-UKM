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
        "Serah Terima Jabatan (Dari A -> Ke B)",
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
        transfer_role = st.selectbox(
            "Jabatan yang diserahterimakan",
            ["Kepala", "Owner"],
            key="transfer_role",
        )
        role_key = "kepala" if transfer_role == "Kepala" else "owner"

        st.markdown("#### Dari (Pejabat Aktif Saat Ini)")
        current_holders = [
            user for user in users
            if user["status"] == "Aktif" and user["role"] == role_key
        ]
        if not current_holders:
            st.info(f"Belum ada {transfer_role} aktif.")
        else:
            holder_label = st.selectbox(
                "Pejabat Lama (A)",
                [
                    f'{user["nama_lengkap"]} (@{user["username"]})'
                    for user in current_holders
                ],
                key="transfer_from_holder",
            )

            st.markdown("#### Ke (Pengganti Baru)")
            source = st.radio(
                "Sumber Pengganti",
                [
                    "Daftarkan Pengurus Baru Langsung",
                    "Pilih dari Petugas Aktif yang Sudah Ada",
                ],
                horizontal=False,
                key="transfer_source",
            )

            if role_key == "kepala":
                st.warning(
                    "Setelah proses berhasil, akun Kepala saat ini akan otomatis "
                    "dinonaktifkan dan sesi login saat ini akan langsung keluar "
                    "(auto-logout) agar Kepala baru dapat login."
                )

            replacement_name = ""
            replacement_username = ""
            replacement_password = ""
            staff_username = ""
            if source == "Daftarkan Pengurus Baru Langsung":
                replacement_name = st.text_input(
                    "Nama Lengkap Pengganti",
                    key="transfer_new_name",
                )
                replacement_username = st.text_input(
                    "Username Baru",
                    key="transfer_new_username",
                )
                replacement_password = st.text_input(
                    "Password Baru",
                    type="password",
                    key="transfer_new_password",
                )
            else:
                active_staff = [
                    user for user in users
                    if user["role"] == "petugas" and user["status"] == "Aktif"
                ]
                if not active_staff:
                    st.info("Belum ada akun petugas aktif.")
                else:
                    staff_label = st.selectbox(
                        "Pilih Petugas Aktif",
                        [
                            f'{user["nama_lengkap"]} (@{user["username"]})'
                            for user in active_staff
                        ],
                        key="transfer_staff",
                    )
                    staff_username = next(
                        user["username"]
                        for user in active_staff
                        if f'{user["nama_lengkap"]} (@{user["username"]})' == staff_label
                    )

            if st.button(
                "Proses Serah Terima Jabatan",
                type="primary",
                key="transfer_process",
            ):
                if not holder_label:
                    st.error("Pejabat lama wajib dipilih.")
                elif source == "Daftarkan Pengurus Baru Langsung" and (
                    not replacement_name
                    or not replacement_username
                    or not replacement_password
                ):
                    st.error("Semua kolom pengganti wajib diisi.")
                else:
                    try:
                        db.transfer_jabatan(
                            role_key,
                            nama_pengganti=replacement_name,
                            username_pengganti=replacement_username,
                            password_pengganti=replacement_password,
                            petugas_username=staff_username,
                            actor=actor,
                        )
                    except (PermissionError, ValueError) as error:
                        st.error(str(error))
                    else:
                        if role_key == "kepala":
                            st.success("Serah terima jabatan Kepala berhasil.")
                            st.session_state.clear()
                            st.rerun()
                        else:
                            st.success(
                                "Serah terima jabatan Owner berhasil. "
                                "Akun Owner sebelumnya otomatis dinonaktifkan."
                            )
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
