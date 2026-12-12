import pandas as pd
import streamlit as st

from core import db
from views.common import display_table, header, require_roles


def render():
    if not require_roles({"kepala"}):
        return
    header(
        "ADMINISTRASI",
        "Jejak Aktivitas",
        "Riwayat login, transaksi, perubahan inventaris, dan administrasi akun.",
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
