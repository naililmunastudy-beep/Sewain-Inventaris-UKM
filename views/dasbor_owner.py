from datetime import date
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from core import db
from views.common import header, require_roles


_ICON_PATHS = {
    "inventory": '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 8 9 5 9-5"/><path d="M12 13v8"/><path d="m3 8v8l9 5 9-5V8"/>',
    "rental": '<path d="M16 11h2a3 3 0 0 1 3 3v1h-5"/><path d="M8 11H6a3 3 0 0 0-3 3v1h5"/><path d="m8 15 2.2 2.2a2.5 2.5 0 0 0 3.6 0L16 15"/><path d="m8 11 2.2-2.2a2.5 2.5 0 0 1 3.6 0L16 11"/><path d="m3 14 2 2"/><path d="m21 14-2 2"/>',
    "money": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M7 6V4h10v2"/><circle cx="12" cy="12.5" r="2.5"/><path d="M5.5 10H6m12 5h.5"/>',
    "alert": '<path d="M10.3 3.9 2.6 17.2A2 2 0 0 0 4.3 20h15.4a2 2 0 0 0 1.7-2.8L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "trend": '<path d="m3 17 6-6 4 4 8-9"/><path d="M15 6h6v6"/>',
    "status": '<path d="M12 3v9h9"/><path d="M20.5 15A9 9 0 1 1 9 3.5"/>',
    "stock": '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z"/><path d="m4 7.5 8 4.5 8-4.5"/><path d="M12 12v9"/>',
    "popular": '<path d="M4 19V9"/><path d="M10 19V5"/><path d="M16 19v-7"/><path d="M22 19V3"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>',
}
_ICON_COLORS = {
    "inventory": "#3478f6",
    "rental": "#8b5cf6",
    "money": "#17a673",
    "alert": "#f28c38",
    "trend": "#3478f6",
    "status": "#3478f6",
    "stock": "#3478f6",
    "popular": "#3478f6",
    "info": "#3478f6",
    "download": "#ffffff",
}
_STATUS_COLORS = {
    "Dipinjam": "#438bf4",
    "Selesai": "#48bd85",
    "Dibatalkan": "#ff9b43",
}


def _icon(name, size=22):
    color = _ICON_COLORS[name]
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[name]}</svg>'
    )


def _rupiah(value):
    return f"Rp {int(value):,}".replace(",", ".")


def _section_title(icon, title):
    return (
        '<div class="owner-section-title">'
        f'<span class="owner-section-icon">{_icon(icon)}</span>'
        f"<span>{escape(title)}</span></div>"
    )


def _render_styles():
    st.markdown(
        """
        <style>
        .owner-kpi {
            display:flex;align-items:center;gap:14px;min-height:84px;
            padding:16px;border:1px solid #d5e2f2;border-radius:12px;
            background:#f7faff;box-shadow:0 3px 12px rgba(24,51,94,.04);
        }
        .owner-kpi.inventory {background:#f1f6ff;border-color:#d6e5ff}
        .owner-kpi.rental {background:#f7f3ff;border-color:#e6dcff}
        .owner-kpi.money {background:#f0faf7;border-color:#d4eee5}
        .owner-kpi.fine {background:#fff7f0;border-color:#f8e4d3}
        .owner-kpi-icon {
            width:46px;height:46px;flex:0 0 46px;display:grid;place-items:center;
            border-radius:50%;background:#e2edff;
        }
        .owner-kpi.rental .owner-kpi-icon {background:#eee7ff}
        .owner-kpi.money .owner-kpi-icon {background:#def4eb}
        .owner-kpi.fine .owner-kpi-icon {background:#ffead9}
        .owner-kpi-label {color:#58708f;font-size:13px;font-weight:600}
        .owner-kpi-value {color:#102a56;font-size:22px;font-weight:800;line-height:1.35}
        .owner-section-title {
            display:flex;align-items:center;gap:9px;color:#102a56;
            font-family:Manrope,sans-serif;font-size:17px;font-weight:800;
            margin:0 0 10px;
        }
        .owner-section-icon {display:flex;align-items:center}
        .owner-table {width:100%;border-collapse:collapse;font-size:13px;color:#18335e}
        .owner-table th {
            padding:9px 10px;text-align:left;background:#f0f5fc;
            border-bottom:1px solid #d7e3f1;font-weight:700;
        }
        .owner-table td {padding:9px 10px;border-bottom:1px solid #e6edf6}
        .owner-table tr:last-child td {border-bottom:0}
        .owner-table .center {text-align:center}
        .owner-stock-badge {
            display:inline-block;padding:3px 9px;border-radius:99px;
            font-size:11px;font-weight:700;white-space:nowrap;
        }
        .owner-stock-badge.low {background:#fde8e8;color:#bd3b3b}
        .owner-stock-badge.good {background:#def4e8;color:#218653}
        .owner-status-legend {display:flex;flex-direction:column;gap:13px;padding:20px 2px}
        .owner-status-row {display:flex;align-items:center;gap:9px;color:#253d60;font-size:13px}
        .owner-status-dot {width:10px;height:10px;border-radius:50%;flex:none}
        .owner-status-name {flex:1}
        .owner-status-value {font-weight:700}
        .owner-notice {
            display:flex;align-items:center;gap:13px;padding:14px 16px;
            background:#e9f2ff;border:1px solid #c9defa;border-radius:11px;
            color:#183d75;min-height:62px;
        }
        .owner-notice-title {font-weight:800;font-size:14px}
        .owner-notice-copy {font-size:12px;margin-top:3px}
        @media (max-width: 760px) {
            .owner-kpi {min-height:72px;padding:11px;gap:9px}
            .owner-kpi-icon {width:38px;height:38px;flex-basis:38px}
            .owner-kpi-value {font-size:17px}
            .owner-status-legend {padding:4px 2px}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi(label, value, icon, variant):
    st.markdown(
        f'<div class="owner-kpi {variant}"><div class="owner-kpi-icon">'
        f"{_icon(icon, 24)}</div><div><div class=\"owner-kpi-label\">"
        f"{escape(label)}</div><div class=\"owner-kpi-value\">"
        f"{escape(str(value))}</div></div></div>",
        unsafe_allow_html=True,
    )


def _render_table(headers, rows, alignments=None):
    alignments = alignments or ["" for _ in headers]
    header_html = "".join(
        f'<th class="{alignment}">{escape(str(label))}</th>'
        for label, alignment in zip(headers, alignments)
    )
    body_html = "".join(
        "<tr>"
        + "".join(
            f'<td class="{alignment}">{value}</td>'
            for value, alignment in zip(row, alignments)
        )
        + "</tr>"
        for row in rows
    )
    if not body_html:
        body_html = (
            f'<tr><td colspan="{len(headers)}" class="center">'
            "Belum ada data untuk ditampilkan.</td></tr>"
        )
    st.markdown(
        f'<table class="owner-table"><thead><tr>{header_html}</tr></thead>'
        f"<tbody>{body_html}</tbody></table>",
        unsafe_allow_html=True,
    )


def _stock_table_rows(items):
    return [
        [
            escape(str(item["nama"])),
            str(int(item["stok"])),
            (
                '<span class="owner-stock-badge low">Stok Rendah</span>'
                if int(item["stok"]) <= 2
                else '<span class="owner-stock-badge good">Baik</span>'
            ),
        ]
        for item in items
    ]


def _trend_chart(trend_rows, start_date, end_date):
    trend = pd.DataFrame(
        trend_rows,
        columns=["tanggal", "pendapatan_sewa", "pendapatan_denda"],
    )
    trend["tanggal"] = pd.to_datetime(trend["tanggal"])
    if (end_date - start_date).days > 62:
        trend["tanggal"] = trend["tanggal"].dt.to_period("M").dt.to_timestamp()
        date_index = pd.date_range(
            start=pd.Timestamp(start_date).to_period("M").to_timestamp(),
            end=pd.Timestamp(end_date).to_period("M").to_timestamp(),
            freq="MS",
        )
        axis_format = "%b %Y"
    else:
        date_index = pd.date_range(start=start_date, end=end_date, freq="D")
        axis_format = "%d %b"

    trend = (
        trend.groupby("tanggal")[["pendapatan_sewa", "pendapatan_denda"]]
        .sum()
        .reindex(date_index, fill_value=0)
        .rename_axis("tanggal")
        .reset_index()
    )
    chart_data = trend.melt(
        id_vars="tanggal",
        value_vars=["pendapatan_sewa", "pendapatan_denda"],
        var_name="jenis",
        value_name="pendapatan",
    )
    chart_data["jenis"] = chart_data["jenis"].map(
        {
            "pendapatan_sewa": "Pendapatan Sewa",
            "pendapatan_denda": "Pendapatan Denda",
        }
    )
    chart = (
        alt.Chart(chart_data)
        .mark_line(point=alt.OverlayMarkDef(size=48, filled=True), strokeWidth=2.5)
        .encode(
            x=alt.X(
                "tanggal:T",
                axis=alt.Axis(format=axis_format, title=None, labelColor="#526b8a"),
            ),
            y=alt.Y(
                "pendapatan:Q",
                axis=alt.Axis(
                    title=None,
                    tickCount=5,
                    labelExpr=(
                        "datum.value >= 1000000 ? 'Rp ' + "
                        "replace(format(datum.value/1000000, '.1f'), '.', ',') + ' jt' : "
                        "datum.value >= 1000 ? 'Rp ' + format(datum.value/1000, '.0f') + ' rb' : "
                        "'Rp ' + format(datum.value, ',.0f')"
                    ),
                    labelColor="#526b8a",
                    gridColor="#e7eef7",
                ),
                scale=alt.Scale(zero=True),
            ),
            color=alt.Color(
                "jenis:N",
                scale=alt.Scale(
                    domain=["Pendapatan Sewa", "Pendapatan Denda"],
                    range=["#438bf4", "#ff963d"],
                ),
                legend=alt.Legend(
                    orient="top",
                    title=None,
                    labelColor="#526b8a",
                    symbolStrokeWidth=3,
                ),
            ),
            tooltip=[
                alt.Tooltip("tanggal:T", title="Tanggal", format="%d %b %Y"),
                alt.Tooltip("jenis:N", title="Pendapatan"),
                alt.Tooltip("pendapatan:Q", title="Nilai", format=",.0f"),
            ],
        )
        .properties(height=235)
    )
    st.altair_chart(
        chart,
        width="stretch",
        theme=None,
        alt=f"Tren pendapatan sewa dan denda dari {start_date} sampai {end_date}",
    )


def _render_status_chart(status_values):
    total = sum(status_values.values())
    status_data = pd.DataFrame(
        [
            {"status": status, "jumlah": int(status_values.get(status, 0))}
            for status in _STATUS_COLORS
        ]
    )
    donut = (
        alt.Chart(status_data)
        .mark_arc(innerRadius=68, outerRadius=101, stroke="#f8fbff", strokeWidth=3)
        .encode(
            theta=alt.Theta("jumlah:Q"),
            color=alt.Color(
                "status:N",
                scale=alt.Scale(
                    domain=list(_STATUS_COLORS),
                    range=list(_STATUS_COLORS.values()),
                ),
                legend=None,
            ),
            order=alt.Order("jumlah:Q", sort="descending"),
            tooltip=[
                alt.Tooltip("status:N", title="Status"),
                alt.Tooltip("jumlah:Q", title="Transaksi", format=","),
            ],
        )
        .properties(width=210, height=230)
    )
    center_total = (
        alt.Chart(pd.DataFrame({"label": [f"{total:,}".replace(",", ".")]}))
        .mark_text(fontSize=23, fontWeight=800, color="#102a56", dy=-8)
        .encode(text="label:N")
    )
    center_caption = (
        alt.Chart(pd.DataFrame({"label": ["Transaksi"]}))
        .mark_text(fontSize=12, fontWeight=600, color="#526b8a", dy=15)
        .encode(text="label:N")
    )
    st.altair_chart(
        donut + center_total + center_caption,
        width="stretch",
        alt="Komposisi transaksi berdasarkan status pada periode yang dipilih",
    )


def _render_status_legend(status_values):
    total = sum(status_values.values())
    rows = []
    for status, color in _STATUS_COLORS.items():
        count = int(status_values.get(status, 0))
        percentage = count * 100 / total if total else 0
        rows.append(
            '<div class="owner-status-row">'
            f'<span class="owner-status-dot" style="background:{color}"></span>'
            f'<span class="owner-status-name">{escape(status)}</span>'
            f'<span class="owner-status-value">{percentage:.0f}%</span></div>'
        )
    st.markdown(
        f'<div class="owner-status-legend">{"".join(rows)}</div>',
        unsafe_allow_html=True,
    )


def _owner_report_csv(transactions):
    columns = [
        "Kode Transaksi",
        "Tanggal Transaksi",
        "Penyewa",
        "Barang",
        "Status",
        "Dibuat oleh",
        "Dibatalkan oleh",
        "Waktu pembatalan",
        "Alasan pembatalan",
        "Pendapatan Sewa",
        "Pendapatan Denda",
        "Total Pendapatan",
    ]
    rows = [
        {
            "Kode Transaksi": row["kode"],
            "Tanggal Transaksi": row["tanggal_pinjam"],
            "Penyewa": row["penyewa"],
            "Barang": row["barang"] or "-",
            "Status": row["status"],
            "Dibuat oleh": row["created_by"] or "-",
            "Dibatalkan oleh": row["canceled_by"] or "-",
            "Waktu pembatalan": row["canceled_at"] or "-",
            "Alasan pembatalan": row["cancellation_reason"] or "-",
            "Pendapatan Sewa": int(row["pendapatan_sewa"]),
            "Pendapatan Denda": int(row["pendapatan_denda"]),
            "Total Pendapatan": int(row["total_pendapatan"]),
        }
        for row in transactions
    ]
    return pd.DataFrame(rows, columns=columns).to_csv(index=False)


def _render_period_comparison(current, previous, current_period, previous_period):
    comparison = pd.DataFrame(
        [
            {
                "Periode": "Periode dipilih",
                "Rentang": f"{current_period[0]} - {current_period[1]}",
                "Jenis pendapatan": "Sewa",
                "Pendapatan": current["total_pendapatan_sewa"],
            },
            {
                "Periode": "Periode sebelumnya",
                "Rentang": f"{previous_period[0]} - {previous_period[1]}",
                "Jenis pendapatan": "Sewa",
                "Pendapatan": previous["total_pendapatan_sewa"],
            },
            {
                "Periode": "Periode dipilih",
                "Rentang": f"{current_period[0]} - {current_period[1]}",
                "Jenis pendapatan": "Denda",
                "Pendapatan": current["total_denda"],
            },
            {
                "Periode": "Periode sebelumnya",
                "Rentang": f"{previous_period[0]} - {previous_period[1]}",
                "Jenis pendapatan": "Denda",
                "Pendapatan": previous["total_denda"],
            },
        ]
    )
    chart = (
        alt.Chart(comparison)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Periode:N", title=None),
            y=alt.Y("Pendapatan:Q", title="Pendapatan (Rp)", axis=alt.Axis(format=",.0f")),
            xOffset="Jenis pendapatan:N",
            color=alt.Color(
                "Jenis pendapatan:N",
                scale=alt.Scale(
                    domain=["Sewa", "Denda"],
                    range=["#438bf4", "#ff963d"],
                ),
                legend=alt.Legend(title=None, orient="top"),
            ),
            tooltip=[
                alt.Tooltip("Periode:N"),
                alt.Tooltip("Rentang:N"),
                alt.Tooltip("Jenis pendapatan:N"),
                alt.Tooltip("Pendapatan:Q", format=",.0f"),
            ],
        )
        .properties(height=220)
    )
    st.altair_chart(
        chart,
        width="stretch",
        theme=None,
        alt="Perbandingan pendapatan sewa dan denda antara periode terpilih dan sebelumnya",
        key="owner_period_comparison_chart",
    )


def render():
    if not require_roles({"owner"}):
        return
    _render_styles()

    header_col, filter_col = st.columns([2.25, 1.35], vertical_alignment="center")
    with header_col:
        header(
            "DASHBOARD STRATEGIS",
            "Dashboard KPI Owner",
            "Ringkasan kinerja penyewaan dan kondisi inventaris pada periode terpilih.",
        )
    with filter_col:
        st.caption("Filter Rentang Tanggal / Periode")
        start_col, end_col = st.columns(2)
        today = date.today()
        start_date = start_col.date_input(
            "Tanggal mulai",
            value=today.replace(day=1),
            key="owner_dashboard_start_date",
            format="DD/MM/YYYY",
        )
        end_date = end_col.date_input(
            "Tanggal akhir",
            value=today,
            key="owner_dashboard_end_date",
            format="DD/MM/YYYY",
        )
    if start_date > end_date:
        st.error("Tanggal mulai tidak boleh melewati tanggal akhir.")
        return
    period = (start_date.isoformat(), end_date.isoformat())
    try:
        data = db.owner_dashboard_data(
            period[0],
            period[1],
            st.session_state["current_user"],
        )
    except (PermissionError, ValueError) as error:
        st.error(str(error))
        return

    previous = data["perbandingan_periode"]
    previous_period = data["periode_sebelumnya"]
    st.caption(
        f"Pemantau: {st.session_state['current_user']['nama_lengkap']} "
        f"(@{st.session_state['current_user']['username']}) · "
        f"Periode dipilih: {period[0]} s.d. {period[1]} · "
        f"Dibandingkan dengan: {previous_period[0]} s.d. {previous_period[1]}"
    )
    metric_cols = st.columns(5, gap="small")
    metrics = (
        ("Total Inventaris", f'{int(data["total_inventaris"]):,}'.replace(",", "."), "inventory", "inventory"),
        ("Total Penyewaan", f'{int(data["total_transaksi"]):,}'.replace(",", "."), "rental", "rental"),
        ("Pendapatan Sewa", _rupiah(data["total_pendapatan_sewa"]), "money", "money"),
        ("Pendapatan Denda", _rupiah(data["total_denda"]), "alert", "fine"),
        (
            "Pemanfaatan Inventaris",
            f'{data["persentase_pemanfaatan"]:.1f}%',
            "stock",
            "inventory",
        ),
    )
    for column, (label, value, icon, variant) in zip(metric_cols, metrics):
        with column:
            _render_kpi(label, value, icon, variant)

    comparison_col, action_col = st.columns([1.5, 1], gap="small")
    with comparison_col:
        with st.container(border=True):
            st.markdown(
                _section_title("trend", "Perbandingan dengan Periode Sebelumnya"),
                unsafe_allow_html=True,
            )
            st.caption(
                f"Periode sebelumnya: {previous_period[0]} s.d. "
                f"{previous_period[1]}."
            )
            delta_cols = st.columns(3)
            delta_values = (
                (
                    "Total penyewaan",
                    int(data["total_transaksi"]),
                    int(previous["total_transaksi"]),
                ),
                (
                    "Total pendapatan",
                    int(data["total_pendapatan"]),
                    int(previous["total_pendapatan"]),
                ),
                (
                    "Pemanfaatan",
                    float(data["persentase_pemanfaatan"]),
                    float(previous["persentase_pemanfaatan"]),
                ),
            )
            for column, (label, current_value, previous_value) in zip(
                delta_cols,
                delta_values,
            ):
                if label == "Total pendapatan":
                    value = _rupiah(current_value)
                    delta = current_value - previous_value
                    delta_text = _rupiah(abs(delta))
                elif label == "Pemanfaatan":
                    value = f"{current_value:.1f}%"
                    delta = current_value - previous_value
                    delta_text = f"{abs(delta):.1f} poin"
                else:
                    value = current_value
                    delta = current_value - previous_value
                    delta_text = abs(delta)
                column.metric(
                    label,
                    value,
                    delta=f"{'+' if delta > 0 else '-' if delta < 0 else ''}{delta_text}",
                    delta_color="normal",
                )
            _render_period_comparison(
                data,
                previous,
                period,
                previous_period,
            )
    low_stock_count = int(data["stok_menipis"])
    canceled_count = int(data["status_transaksi"].get("Dibatalkan", 0))
    actions = []
    if low_stock_count:
        actions.append(
            f"Periksa dan rencanakan penambahan {low_stock_count} barang "
            "dengan stok rendah."
        )
    if data["persentase_pemanfaatan"] >= 80:
        actions.append(
            "Evaluasi penambahan unit karena pemanfaatan inventaris tinggi."
        )
    elif data["persentase_pemanfaatan"] < 10:
        actions.append(
            "Tinjau promosi atau kebutuhan barang dengan pemanfaatan rendah."
        )
    if canceled_count:
        actions.append(
            f"Tinjau {canceled_count} transaksi batal dan alasan pembatalannya."
        )
    if not actions:
        actions.append(
            "Pertahankan pemantauan stok dan tinjau tren transaksi pada periode berikutnya."
        )
    with action_col:
        with st.container(border=True):
            st.markdown(
                _section_title("info", "Lalu apa? Tindak Lanjut"),
                unsafe_allow_html=True,
            )
            for action in actions:
                st.markdown(f"- {action}")
            st.caption(
                "Rekomendasi ini berdasarkan stok, pemanfaatan, dan transaksi "
                "pada periode yang dipilih."
            )

    trend_col, status_col = st.columns([1.6, 1], gap="small")
    with trend_col:
        with st.container(border=True):
            st.markdown(_section_title("trend", "Tren Pendapatan"), unsafe_allow_html=True)
            _trend_chart(data["tren"], start_date, end_date)
    with status_col:
        with st.container(border=True):
            st.markdown(
                _section_title("status", "Status Penyewaan"),
                unsafe_allow_html=True,
            )
            donut_col, legend_col = st.columns([1.2, 1])
            with donut_col:
                _render_status_chart(data["status_transaksi"])
            with legend_col:
                _render_status_legend(data["status_transaksi"])

    stock_col, popular_col = st.columns(2, gap="small")
    with stock_col:
        with st.container(border=True):
            st.markdown(
                _section_title("stock", "Stok Inventaris"),
                unsafe_allow_html=True,
            )
            _render_table(
                ["Barang", "Stok", "Kondisi"],
                _stock_table_rows(data["stok_inventaris"][:5]),
                ["", "center", "center"],
            )
            if len(data["stok_inventaris"]) > 5:
                with st.expander("Lihat semua stok inventaris"):
                    _render_table(
                        ["Barang", "Stok", "Kondisi"],
                        _stock_table_rows(data["stok_inventaris"]),
                        ["", "center", "center"],
                    )
    with popular_col:
        with st.container(border=True):
            st.markdown(
                _section_title("popular", "Barang Paling Sering Disewa"),
                unsafe_allow_html=True,
            )
            _render_table(
                ["No", "Nama Barang", "Jumlah Penyewaan"],
                [
                    [
                        str(number),
                        escape(str(item["nama"])),
                        f'{int(item["frekuensi"])}x',
                    ]
                    for number, item in enumerate(data["top_inventaris"][:5], start=1)
                ],
                ["center", "", "center"],
            )

    with st.container(border=True):
        st.markdown(
            _section_title("rental", "Rincian Transaksi Periode"),
            unsafe_allow_html=True,
        )
        if data["transaksi"]:
            transaction_table = pd.DataFrame(data["transaksi"])[
                [
                    "kode",
                    "tanggal_pinjam",
                    "penyewa",
                    "status",
                    "created_by",
                    "canceled_by",
                    "canceled_at",
                    "cancellation_reason",
                    "pendapatan_sewa",
                    "pendapatan_denda",
                    "total_pendapatan",
                ]
            ].copy()
            transaction_table.columns = [
                "Kode",
                "Tanggal",
                "Penyewa",
                "Status",
                "Dibuat oleh",
                "Dibatalkan oleh",
                "Waktu pembatalan",
                "Alasan pembatalan",
                "Pendapatan sewa",
                "Pendapatan denda",
                "Total pendapatan",
            ]
            for column in (
                "Dibuat oleh",
                "Dibatalkan oleh",
                "Waktu pembatalan",
                "Alasan pembatalan",
            ):
                transaction_table[column] = (
                    transaction_table[column].fillna("").replace("", "-")
                )
            for column in (
                "Pendapatan sewa",
                "Pendapatan denda",
                "Total pendapatan",
            ):
                transaction_table[column] = transaction_table[column].map(_rupiah)
            st.dataframe(
                transaction_table,
                width="stretch",
                hide_index=True,
                alt="Rincian transaksi penyewaan dan jejak pembatalan pada periode",
            )
        else:
            st.info("Tidak ada transaksi pada periode yang dipilih.")

    notice_copy = (
        f"Terdapat {low_stock_count} barang dengan stok menipis (≤ 2). "
        "Segera lakukan pengecekan stok!"
        if low_stock_count
        else "Seluruh stok inventaris dalam kondisi aman (> 2 unit)."
    )
    with st.container(border=True):
        notice_col, download_col = st.columns([3, 1.45], vertical_alignment="center")
        with notice_col:
            st.markdown(
                '<div class="owner-notice">'
                f'{_icon("info")}<div><div class="owner-notice-title">'
                "Informasi Penting</div>"
                f'<div class="owner-notice-copy">{escape(notice_copy)}</div></div></div>',
                unsafe_allow_html=True,
            )
        with download_col:
            st.download_button(
                "Unduh Laporan CSV",
                _owner_report_csv(data["transaksi"]).encode("utf-8-sig"),
                file_name=f"laporan_kpi_owner_{period[0]}_{period[1]}.csv",
                mime="text/csv",
                type="primary",
                width="stretch",
                icon=":material/download:",
                key="owner_dashboard_csv",
            )
