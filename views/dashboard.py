import streamlit as st
import pandas as pd
from core import db
from views.common import date_period_filter, header, loan_rows, require_roles


def _render_recent_rentals_table(frame):
    st.markdown(
        """
        <style>
        [data-testid="stDataObjectViz"] th,
        div[data-testid="stTable"] th,
        [data-testid="stDataFrame"] [role="columnheader"],
        [data-testid="stDataFrame"] [role="columnheader"] * {
            text-align: center !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.dataframe(
        frame,
        column_config={
            "Kode transaksi": st.column_config.TextColumn("KODE TRANSAKSI", alignment="center"),
            "Penyewa": st.column_config.TextColumn("NAMA PENYEWA", alignment="left"),
            "Barang": st.column_config.TextColumn("BARANG", alignment="left"),
            "Tanggal sewa": st.column_config.TextColumn("TANGGAL SEWA", alignment="center"),
            "Rencana kembali": st.column_config.TextColumn("RENCANA KEMBALI", alignment="center"),
            "Status": st.column_config.TextColumn("STATUS", alignment="center"),
        },
        width="stretch",
        hide_index=True,
    )


def _dashboard_metrics(stats, role):
    if role == "petugas":
        return (
            ("Stok tersedia / total unit", f'{stats["tersedia"]} / {stats["unit"]}'),
            ("Unit sedang dipinjam", stats["unit"] - stats["tersedia"]),
            ("Transaksi periode ini", stats["total_transaksi"]),
            ("Transaksi terlambat", stats["terlambat"]),
        )
    return (
        ("Total transaksi", stats["total_transaksi"]),
        ("Barang sedang disewa", stats["barang_disewa"]),
        ("Transaksi selesai", stats["transaksi_selesai"]),
        ("Transaksi dibatalkan", stats["transaksi_dibatalkan"]),
        (
            "Total Pendapatan (Sewa & Denda)",
            f"Rp{int(stats['total_pendapatan']):,}".replace(",", "."),
        ),
    )


def _display_actor(value):
    return "-" if pd.isna(value) or str(value).strip() == "" else value


def render():
    if not require_roles({"petugas", "kepala"}):
        return
    role = st.session_state["current_user"]["role"]
    header("RINGKASAN","Dashboard","Ringkasan inventaris dan aktivitas penyewaan UKM.")
    period = date_period_filter("dashboard")
    if period is None:
        return
    stats = db.dashboard_stats(*period)
    with st.container(horizontal=True):
        for label, value in _dashboard_metrics(stats, role):
            st.metric(label, value)
    if role == "kepala":
        st.caption(
            f"Jenis inventaris: {stats['inventaris']} · Total unit: {stats['unit']} · "
            f"Transaksi terlambat saat ini: {stats['terlambat']}"
        )
    st.markdown("### Transaksi pada periode")
    rows = loan_rows(
        "p.tanggal_pinjam BETWEEN ? AND ?",
        period,
    )
    if rows:
        df = pd.DataFrame(rows)[[
            "kode",
            "nama",
            "barang",
            "tanggal_pinjam",
            "tanggal_rencana_kembali",
            "status",
            "created_by",
            "returned_by",
            "canceled_by",
        ]]
        df.columns = [
            "Kode transaksi",
            "Penyewa",
            "Barang",
            "Tanggal sewa",
            "Rencana kembali",
            "Status",
            "Dibuat oleh",
            "Dikembalikan oleh",
            "Dibatalkan oleh",
        ]
        for column in ("Dikembalikan oleh", "Dibatalkan oleh"):
            df[column] = df[column].map(_display_actor)
        _render_recent_rentals_table(df)
    else:
        st.info("Belum ada transaksi penyewaan.")
    st.markdown('<div class="notice"><span class="material-symbols-rounded">info</span> <b>Tips Sewain:</b> Periksa daftar terlambat secara berkala dan pastikan stok tersedia diperbarui setelah barang kembali.</div>',unsafe_allow_html=True)
