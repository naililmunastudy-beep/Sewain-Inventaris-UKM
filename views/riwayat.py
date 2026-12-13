from io import BytesIO

import streamlit as st
import pandas as pd
from core import db
from core.utils import PROGRAM_STUDI_PER_JURUSAN
from views.common import (
    date_period_filter,
    format_rupiah_column,
    header,
    loan_rows,
    require_roles,
)
from views.penyewaan_baru import _receipt_png


def _format_rupiah_opsional(nilai):
    return (
        "-"
        if nilai is None or pd.isna(nilai)
        else format_rupiah_column([nilai])[0]
    )


def _render_history_table(frame, is_petugas=False):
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
    if is_petugas:
        st.table(frame)
        return
    st.dataframe(
        frame,
        column_config={
            "Kode": st.column_config.TextColumn("KODE", alignment="center"),
            "NIM": st.column_config.TextColumn("NIM", alignment="center"),
            "Nama penyewa": st.column_config.TextColumn("NAMA PENYEWA", alignment="left"),
            "Barang": st.column_config.TextColumn("BARANG", alignment="left"),
            "Tanggal sewa": st.column_config.TextColumn("TANGGAL SEWA", alignment="center"),
            "Rencana kembali": st.column_config.TextColumn("RENCANA KEMBALI", alignment="center"),
            "Tanggal kembali": st.column_config.TextColumn("TANGGAL KEMBALI", alignment="center"),
            "Denda": st.column_config.TextColumn("DENDA", alignment="left"),
            "Status": st.column_config.TextColumn("STATUS", alignment="center"),
            "Catatan": st.column_config.TextColumn("CATATAN", alignment="left"),
            "Waktu pembatalan": st.column_config.TextColumn(
                "WAKTU PEMBATALAN",
                alignment="center",
            ),
        },
        width="stretch",
        hide_index=True,
    )

def render():
    if not require_roles({"petugas", "kepala"}):
        return
    header("RIWAYAT PENYEWAAN","Riwayat Penyewaan","Telusuri transaksi penyewaan dan status pengembalian.")
    period = date_period_filter("history")
    if period is None:
        return
    is_petugas = st.session_state["current_user"]["role"] == "petugas"
    if is_petugas:
        st.info(
            "Jika terjadi kesalahan input nota, silakan laporkan kepada Kepala "
            "Divisi Logistik untuk pembatalan resmi."
        )
    status = st.selectbox(
        "Filter status",
        ["Semua", "Dipinjam", "Selesai", "Dibatalkan"],
    )
    keyword = st.text_input(
        "Pencarian nama atau kode",
        placeholder="Cari nama penyewa atau kode transaksi",
    ).strip()
    filters = []
    params = []
    filters.append("p.tanggal_pinjam BETWEEN ? AND ?")
    params.extend(period)
    if status != "Semua":
        filters.append("p.status=?")
        params.append(status)
    if keyword:
        filters.append("(m.nama LIKE ? OR p.kode LIKE ?)")
        params.extend((f"%{keyword}%", f"%{keyword}%"))
    rows = loan_rows(" AND ".join(filters), tuple(params))
    if rows:
        df=pd.DataFrame(rows)
        df=df[[
            "kode","nim","nama","barang","tanggal_pinjam",
            "tanggal_rencana_kembali","tanggal_pengembalian",
            "total_denda","status","created_by","returned_by","canceled_by",
            "canceled_at","cancellation_reason","catatan",
        ]]
        df["tanggal_pengembalian"] = df["tanggal_pengembalian"].fillna("-")
        df["total_denda"] = df["total_denda"].map(_format_rupiah_opsional)
        df["canceled_at"] = df["canceled_at"].fillna("-")
        df["cancellation_reason"] = (
            df["cancellation_reason"].fillna("").replace("", "-")
        )
        df["created_by"] = df["created_by"].fillna("-")
        df["returned_by"] = df["returned_by"].fillna("-")
        df["canceled_by"] = df["canceled_by"].fillna("-")
        df["jejak"] = df.apply(
            lambda row: (
                f"Dibuat oleh: {row['created_by']} | Dibatalkan oleh: "
                f"{row['canceled_by']} — Alasan: {row['cancellation_reason']}"
                if row["status"] == "Dibatalkan"
                else f"Dibuat oleh: {row['created_by']}"
            ),
            axis=1,
        )
        df.columns=[
            "Kode","NIM","Nama penyewa","Barang","Tanggal sewa",
            "Rencana kembali","Tanggal kembali","Denda","Status",
            "Dibuat oleh","Dikembalikan oleh","Dibatalkan oleh",
            "Waktu pembatalan","Alasan pembatalan","Catatan","Jejak transaksi",
        ]
        _render_history_table(df, is_petugas)
        if not is_petugas:
            st.download_button(
                "Unduh Laporan CSV",
                df.to_csv(index=False).encode("utf-8-sig"),
                "riwayat_penyewaan.csv",
                "text/csv",
            )
        pilihan=st.selectbox(
            "Pilih transaksi",
            rows,
            format_func=lambda row:f'{row["kode"]} - {row["nama"]} ({row["status"]})',
        )
        detail=db.query("SELECT kode_barang,nama_barang,harga_satuan,jumlah FROM detail_peminjaman WHERE peminjaman_id=? ORDER BY id",(pilihan["id"],))
        formatted_prices = format_rupiah_column(
            item["harga_satuan"] for item in detail
        )
        lines=[
            "SEWAIN | NOTA PENYEWAAN",
            f'Kode transaksi: {pilihan["kode"]}',
            f'Penyewa: {pilihan["nama"]} ({pilihan["nim"]})',
            f'Tanggal sewa: {pilihan["tanggal_pinjam"]}',
            f'Rencana kembali: {pilihan["tanggal_rencana_kembali"]}',
            f'Status: {pilihan["status"]}',
            f'Dibuat oleh: {pilihan["created_by"] or "-"}',
        ]
        if pilihan["tanggal_pengembalian"]:
            lines.extend(
                [
                    f'Tanggal kembali: {pilihan["tanggal_pengembalian"]}',
                    f'Lama terlambat: {pilihan["lama_terlambat"]} hari',
                    f'Denda: {_format_rupiah_opsional(pilihan["total_denda"])}',
                ]
            )
        lines.extend(["", "Barang:"])
        lines.extend(
            f'{item["kode_barang"]} | {item["nama_barang"]} | '
            f'{item["jumlah"]} unit | {price}'
            for item, price in zip(detail, formatted_prices)
        )
        st.download_button("Unduh nota penyewaan (TXT)", "\n".join(lines), file_name=f'nota_{pilihan["kode"]}.txt', mime="text/plain")
        student = db.get_penyewa(pilihan["mahasiswa_id"])
        jurusan = next(
            (
                department
                for department, programs in PROGRAM_STUDI_PER_JURUSAN.items()
                if student and student.get("prodi") in programs
            ),
            "Tidak tercatat",
        )
        receipt_buffer = BytesIO()
        _receipt_png(pilihan | (student or {}), detail, jurusan).save(
            receipt_buffer,
            format="PNG",
        )
        st.download_button(
            "Unduh nota penyewaan (PNG)",
            receipt_buffer.getvalue(),
            file_name=f'nota_{pilihan["kode"]}.png',
            mime="image/png",
        )
        if (
            pilihan["status"] == "Dipinjam"
            and st.session_state["current_user"]["role"] == "kepala"
        ):
            with st.expander("Batalkan transaksi"):
                alasan = st.text_input(
                    "Alasan pembatalan",
                    key=f"cancel_reason_{pilihan['id']}",
                )
                yakin=st.checkbox(
                    "Saya yakin ingin membatalkan nota ini",
                    key=f'confirm_cancel_{pilihan["id"]}',
                )
                if st.button(
                    "Batalkan transaksi",
                    disabled=not yakin or not alasan.strip(),
                    key=f'cancel_loan_{pilihan["id"]}',
                ):
                    try:
                        db.cancel_loan(
                            pilihan["id"],
                            alasan,
                            st.session_state["current_user"],
                        )
                        st.success("Transaksi dibatalkan dan stok dipulihkan.")
                        st.rerun()
                    except PermissionError as error:
                        st.error(str(error))
                    except ValueError as error:
                        st.error(str(error))
    else:
        st.info("Tidak ada data untuk filter ini.")
        empty_columns = [
            "Kode",
            "NIM",
            "Nama penyewa",
            "Barang",
            "Tanggal sewa",
            "Rencana kembali",
            "Tanggal kembali",
            "Denda",
            "Status",
            "Dibuat oleh",
            "Dikembalikan oleh",
            "Dibatalkan oleh",
            "Waktu pembatalan",
            "Alasan pembatalan",
            "Catatan",
            "Jejak transaksi",
        ]
        if not is_petugas:
            st.download_button(
                "Unduh Laporan CSV",
                pd.DataFrame(columns=empty_columns).to_csv(index=False).encode(
                    "utf-8-sig"
                ),
                "riwayat_penyewaan.csv",
                "text/csv",
            )
