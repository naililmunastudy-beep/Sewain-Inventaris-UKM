import pandas as pd
import streamlit as st

from core import db
from views.common import date_period_filter, display_table, header, require_roles


def render():
    if not require_roles({"owner"}):
        return
    header(
        "DASHBOARD STRATEGIS",
        "Dasbor KPI Owner",
        "Ringkasan kinerja penyewaan dan kondisi inventaris pada periode terpilih.",
    )
    period = date_period_filter("owner_dashboard")
    if period is None:
        return
    try:
        data = db.owner_dashboard_data(
            period[0],
            period[1],
            st.session_state["current_user"],
        )
    except PermissionError as error:
        st.error(str(error))
        return
    except ValueError as error:
        st.error(str(error))
        return

    metrics = st.columns(4)
    metrics[0].metric("Total transaksi", data["total_transaksi"])
    metrics[1].metric(
        "Total pendapatan denda",
        f"Rp{int(data['total_denda']):,}".replace(",", "."),
    )
    metrics[2].metric("Jenis barang low stock (≤ 2)", data["stok_menipis"])
    metrics[3].metric("Jenis barang stok habis", data["stok_habis"])
    st.metric(
        "Unit inventaris yang sedang disewa",
        f"{data['persentase_disewa']}%",
        help="Persentase unit aktif disewa dari seluruh unit inventaris.",
    )

    st.markdown("### Tren penyewaan")
    interval = st.radio(
        "Kelompokkan tren",
        ["Harian", "Mingguan"],
        horizontal=True,
        key="owner_trend_interval",
    )
    trend = pd.DataFrame(data["tren"], columns=["tanggal", "transaksi"])
    if trend.empty:
        st.info("Tidak ada transaksi penyewaan pada periode ini.")
    else:
        trend["tanggal"] = pd.to_datetime(trend["tanggal"])
        trend = trend.set_index("tanggal")["transaksi"].sort_index()
        frequency = "D" if interval == "Harian" else "W-MON"
        trend = trend.resample(frequency).sum()
        trend.index.name = "Tanggal"
        st.bar_chart(trend, y_label="Jumlah transaksi", x_label=interval)

    st.markdown("### Barang paling sering disewa")
    if data["top_inventaris"]:
        top = pd.DataFrame(data["top_inventaris"])
        display_table(top.rename(columns={
            "kode": "Kode",
            "nama": "Nama barang",
            "frekuensi": "Frekuensi transaksi",
            "unit_disewa": "Total unit disewa",
        }))
        st.bar_chart(
            top.set_index("nama")["frekuensi"],
            y_label="Frekuensi transaksi",
            x_label="Barang",
        )
    else:
        st.info("Belum ada data barang yang disewa pada periode ini.")

    st.markdown("### Peringatan stok (read-only)")
    if data["low_stock"]:
        display_table(
            pd.DataFrame(data["low_stock"]).rename(columns={
                "kode": "Kode",
                "nama": "Nama barang",
                "kategori": "Kategori",
                "jumlah": "Total unit",
                "tersedia": "Stok tersedia",
            })
        )
    else:
        st.success("Tidak ada inventaris dengan stok 2 unit atau kurang.")

    summary = pd.DataFrame(
        [
            {"Indikator": "Total transaksi", "Nilai": data["total_transaksi"]},
            {"Indikator": "Total pendapatan denda", "Nilai": data["total_denda"]},
            {"Indikator": "Jenis low stock (<= 2)", "Nilai": data["stok_menipis"]},
            {"Indikator": "Jenis stok habis", "Nilai": data["stok_habis"]},
            {"Indikator": "Unit sedang disewa (%)", "Nilai": data["persentase_disewa"]},
        ]
    )
    st.download_button(
        "Unduh Laporan CSV",
        _owner_report_csv(data, summary).encode("utf-8-sig"),
        file_name=f"kpi_owner_{period[0]}_{period[1]}.csv",
        mime="text/csv",
    )


def _owner_report_csv(data, summary):
    rows = [
        {
            "Bagian": "KPI",
            "Indikator": row["Indikator"],
            "Nilai": row["Nilai"],
            "Detail": "",
        }
        for row in summary.to_dict("records")
    ]
    rows.extend(
        {
            "Bagian": "Tren penyewaan",
            "Indikator": row["tanggal"],
            "Nilai": row["transaksi"],
            "Detail": "",
        }
        for row in data["tren"]
    )
    rows.extend(
        {
            "Bagian": "Barang paling sering disewa",
            "Indikator": row["nama"],
            "Nilai": row["frekuensi"],
            "Detail": f'{row["kode"]}; total unit disewa: {row["unit_disewa"]}',
        }
        for row in data["top_inventaris"]
    )
    rows.extend(
        {
            "Bagian": "Peringatan stok",
            "Indikator": row["nama"],
            "Nilai": row["tersedia"],
            "Detail": (
                f'{row["kode"]}; stok tersedia: {row["tersedia"]}; '
                f'total unit: {row["jumlah"]}'
            ),
        }
        for row in data["low_stock"]
    )
    return pd.DataFrame(rows, columns=["Bagian", "Indikator", "Nilai", "Detail"]).to_csv(
        index=False
    )
