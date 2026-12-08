import pandas as pd
import streamlit as st

from core import db
from views.common import display_table, header


def render():
    if st.session_state.get("current_user", {}).get("role") != "admin":
        st.error(db.PESAN_AKSES_DITOLAK)
        return

    header(
        "ADMINISTRASI",
        "Log Aktivitas",
        "Jejak pengguna, transaksi, perubahan stok, dan perubahan password.",
    )
    rows = db.query(
        """SELECT waktu,username,role,aksi,detail
        FROM audit_logs ORDER BY id DESC LIMIT 1000"""
    )
    if not rows:
        st.info("Belum ada aktivitas yang tercatat.")
    else:
        frame = pd.DataFrame(rows)
        frame.columns = ["Waktu", "Username", "Role", "Aksi", "Detail"]
        display_table(frame)
        st.download_button(
            "Unduh log aktivitas (CSV)",
            frame.to_csv(index=False).encode("utf-8-sig"),
            "log_aktivitas.csv",
            "text/csv",
        )
    with st.expander("Reset password akun pengguna"):
        with st.form("admin_reset_user_password"):
            username = st.text_input("Username akun")
            new_password = st.text_input(
                "Password baru",
                type="password",
            )
            confirm_password = st.text_input(
                "Konfirmasi password baru",
                type="password",
            )
            submitted = st.form_submit_button("Reset password")
        if submitted:
            if new_password != confirm_password:
                st.error("Password baru dan konfirmasi password harus sama persis.")
            else:
                try:
                    recovery_code = db.admin_reset_password(
                        username,
                        new_password,
                        st.session_state["current_user"],
                    )
                except PermissionError as error:
                    st.error(str(error))
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.success(
                        f"Password akun {username.strip()} direset. Berikan kode "
                        "pemulihan berikut kepada pemilik akun."
                    )
                    st.code(recovery_code)
