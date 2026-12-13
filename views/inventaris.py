import sqlite3
import streamlit as st
import pandas as pd
from core import db
from views.common import format_rupiah_column, header, require_roles


def _render_table(frame, column_config):
    st.markdown(
        """
        <style>
        [data-testid="stDataObjectViz"] th,
        div[data-testid="stTable"] th,
        [data-testid="stDataFrame"] th,
        [data-testid="stDataFrame"] [role="columnheader"],
        [data-testid="stDataFrame"] [role="columnheader"] *,
        [data-testid="stDataEditor"] th,
        [data-testid="stDataEditor"] [role="columnheader"],
        [data-testid="stDataEditor"] [role="columnheader"] * {
            text-align: center !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.dataframe(
        frame,
        column_config=column_config,
        width="stretch",
        hide_index=True,
    )


@st.dialog("Edit data inventaris", width="medium")
def _edit_inventory_dialog(inventory_id):
    if not require_roles({"kepala"}):
        return
    item = db.query(
        """SELECT id,nama,kategori_id,jumlah,tersedia,harga,kondisi,lokasi
        FROM inventaris WHERE id=?""",
        (inventory_id,),
    )
    if not item:
        st.error("Barang inventaris tidak ditemukan.")
        return
    item = item[0]
    categories = db.query("SELECT id,nama FROM kategori ORDER BY nama")
    category_ids = [category["id"] for category in categories]
    with st.form(f"edit_inventory_{inventory_id}"):
        nama = st.text_input("Nama barang", value=item["nama"])
        kategori_id = st.selectbox(
            "Kategori",
            category_ids,
            index=category_ids.index(item["kategori_id"]),
            format_func=lambda category_id: next(
                category["nama"] for category in categories
                if category["id"] == category_id
            ),
        )
        jumlah = st.number_input(
            "Jumlah",
            min_value=1,
            value=item["jumlah"],
            step=1,
        )
        harga = st.number_input(
            "Harga (Rp)",
            min_value=0,
            value=item["harga"],
            step=10000,
        )
        kondisi_options = ["Baik", "Rusak Ringan", "Rusak Berat"]
        default_kondisi = db.normalisasi_kondisi_barang(item["kondisi"])
        kondisi = st.selectbox(
            "Kondisi",
            kondisi_options,
            index=kondisi_options.index(default_kondisi),
        )
        lokasi = st.text_input("Lokasi", value=item["lokasi"])
        simpan = st.form_submit_button("Simpan Perubahan", type="primary")
    if simpan:
        try:
            if not nama.strip() or not lokasi.strip():
                raise ValueError("Nama barang dan lokasi wajib diisi.")
            kode = db.update_inventory(
                inventory_id,
                nama.strip(),
                kategori_id,
                jumlah,
                harga,
                kondisi,
                lokasi.strip(),
                st.session_state["current_user"],
            )
            st.success(f"Perubahan disimpan. Kode barang: {kode}.")
            st.rerun()
        except PermissionError as error:
            st.error(str(error))
        except ValueError as error:
            st.error(str(error))
        except sqlite3.IntegrityError as error:
            st.error(f"Gagal menyimpan perubahan: {error}")


def _render_inventory_table(rows, can_manage):
    frame = pd.DataFrame(rows)
    frame["HARGA"] = format_rupiah_column(frame["HARGA"])
    item_ids = frame["ID"].tolist()
    frame = frame.drop(columns=["ID"])
    if can_manage:
        frame["EDIT"] = ":material/edit:"
    column_config = {
        "KODE": st.column_config.TextColumn("KODE", width=90, alignment="center"),
        "NAMA BARANG": st.column_config.TextColumn("NAMA BARANG", width=220, alignment="left"),
        "KATEGORI": st.column_config.TextColumn("KATEGORI", width=120, alignment="left"),
        "JUMLAH": st.column_config.NumberColumn("JUMLAH", width=70, format="%d", alignment="center"),
        "TERSEDIA": st.column_config.NumberColumn("TERSEDIA", width=70, format="%d", alignment="center"),
        "DISEWA": st.column_config.NumberColumn("DISEWA", width=70, format="%d", alignment="center"),
        "HARGA": st.column_config.TextColumn("HARGA", width=130, alignment="left"),
        "KONDISI": st.column_config.TextColumn("KONDISI", width=80, alignment="center"),
        "LOKASI": st.column_config.TextColumn("LOKASI", width=120, alignment="left"),
    }
    if can_manage:
        column_config["EDIT"] = st.column_config.ButtonColumn(
            "EDIT",
            width="small",
            type="tertiary",
            key="inventory_edit_action",
        )
    _render_table(frame, column_config)
    click = st.session_state.get("inventory_edit_action") if can_manage else None
    if click is not None:
        row_index = click["row"]
        if 0 <= row_index < len(item_ids):
            _edit_inventory_dialog(item_ids[row_index])


def render():
    if not require_roles({"petugas", "kepala"}):
        return
    can_manage = st.session_state["current_user"]["role"] == "kepala"
    header("INVENTARIS","Inventaris","Kelola data barang, jumlah unit, kondisi, dan lokasi penyimpanan.")
    tab_barang, tab_kategori = st.tabs(["Daftar Barang", "Kelola Kategori"])

    with tab_barang:
        categories = db.query("SELECT id,nama FROM kategori ORDER BY nama")
        if can_manage:
            with st.expander("＋ Tambah inventaris", expanded=False):
                if categories:
                    category = st.selectbox(
                        "Kategori",
                        categories,
                        format_func=lambda item: item["nama"],
                        key="inventory_category",
                    )
                    next_code = db.next_inventory_code(category["id"])
                    with st.form("add_inv", clear_on_submit=True):
                        left, right = st.columns(2)
                        left.text_input(
                            "Kode barang",
                            value=next_code or "Nomor kode kategori sudah penuh",
                            disabled=True,
                        )
                        nama = right.text_input("Nama barang")
                        qty = right.number_input("Jumlah unit", min_value=1, step=1)
                        harga = left.number_input(
                            "Harga barang (Rp)", min_value=1, step=10000
                        )
                        kondisi = left.selectbox(
                            "Kondisi", ["Baik", "Rusak Ringan", "Rusak Berat"]
                        )
                        lokasi = right.text_input("Lokasi penyimpanan")
                        submitted = st.form_submit_button(
                            "Simpan inventaris",
                            type="primary",
                            disabled=next_code is None,
                        )
                    if submitted:
                        try:
                            if not nama.strip() or not lokasi.strip():
                                raise ValueError("Data belum terisi semua")
                            code = db.create_inventory(
                                nama.strip(),
                                category["id"],
                                qty,
                                harga,
                                kondisi,
                                lokasi.strip(),
                                st.session_state["current_user"],
                            )
                            st.success(
                                f"Inventaris berhasil ditambahkan dengan kode {code}."
                            )
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Kode barang sudah digunakan.")
                        except PermissionError as error:
                            st.error(str(error))
                        except ValueError as error:
                            st.error(f"Gagal menyimpan: {error}")
                else:
                    st.info(
                        "Tambahkan kategori terlebih dahulu sebelum membuat inventaris."
                    )

        rows = db.query(
            """SELECT i.id AS 'ID',i.kode AS 'KODE',i.nama AS 'NAMA BARANG',
            COALESCE(k.nama,'Tanpa kategori') AS 'KATEGORI',
            i.jumlah AS 'JUMLAH',i.tersedia AS 'TERSEDIA',
            (i.jumlah-i.tersedia) AS 'DISEWA',i.harga AS 'HARGA',
            i.kondisi AS 'KONDISI',i.lokasi AS 'LOKASI'
            FROM inventaris i LEFT JOIN kategori k ON k.id=i.kategori_id
            ORDER BY i.kode"""
        )
        if rows:
            _render_inventory_table(rows, can_manage)
        else:
            st.info("Belum ada inventaris.")

        if can_manage:
            with st.expander("Hapus inventaris"):
                options = db.query(
                    "SELECT id,kode,nama FROM inventaris ORDER BY nama"
                )
                if options:
                    chosen = st.selectbox(
                        "Pilih barang",
                        options,
                        format_func=lambda item: f'{item["kode"]} — {item["nama"]}',
                    )
                    if st.button("Hapus barang terpilih"):
                        try:
                            db.delete_inventory(
                                chosen["id"],
                                st.session_state["current_user"],
                            )
                            st.success("Barang dihapus.")
                            st.rerun()
                        except PermissionError as error:
                            st.error(str(error))
                        except ValueError as error:
                            st.error(f"Barang tidak dapat dihapus: {error}")

    with tab_kategori:
        if can_manage:
            with st.form("add_cat", clear_on_submit=True):
                left, right = st.columns([1, 2])
                nama = left.text_input("Nama kategori")
                keterangan = right.text_input("Keterangan")
                submitted = st.form_submit_button(
                    "Tambah kategori",
                    type="primary",
                )
            if submitted:
                try:
                    if not nama.strip():
                        raise ValueError("Nama kategori wajib diisi.")
                    code, _ = db.create_category(
                        nama.strip(),
                        keterangan.strip(),
                        st.session_state["current_user"],
                    )
                    st.success(f"Kategori {code} ditambahkan.")
                    st.rerun()
                except PermissionError as error:
                    st.error(str(error))
                except (ValueError, sqlite3.IntegrityError) as error:
                    st.error(f"Gagal: {error}")

        rows = db.query(
            """SELECT k.kode AS 'ID KATEGORI',
            k.nama AS 'NAMA KATEGORI',k.keterangan AS 'KETERANGAN',
            COUNT(i.id) AS 'JUMLAH BARANG'
            FROM kategori k LEFT JOIN inventaris i ON i.kategori_id=k.id
            GROUP BY k.id ORDER BY k.nama"""
        )
        if rows:
            _render_table(
                pd.DataFrame(rows),
                {
                    "ID KATEGORI": st.column_config.TextColumn(
                        "ID KATEGORI", width="small", alignment="center"
                    ),
                    "NAMA KATEGORI": st.column_config.TextColumn(
                        "NAMA KATEGORI", width="medium", alignment="left"
                    ),
                    "KETERANGAN": st.column_config.TextColumn(
                        "KETERANGAN", width="large", alignment="left"
                    ),
                    "JUMLAH BARANG": st.column_config.NumberColumn(
                        "JUMLAH BARANG",
                        width="small",
                        format="%d",
                        alignment="center",
                    ),
                },
            )

        if can_manage:
            with st.expander("Hapus kategori"):
                options = db.query(
                    """SELECT k.id,k.nama,COUNT(i.id) jumlah_barang
                    FROM kategori k LEFT JOIN inventaris i ON i.kategori_id=k.id
                    GROUP BY k.id ORDER BY k.nama"""
                )
                if options:
                    chosen = st.selectbox(
                        "Kategori",
                        options,
                        format_func=lambda item: (
                            f'{item["nama"]} ({item["jumlah_barang"]} barang)'
                        ),
                    )
                    if chosen["jumlah_barang"]:
                        st.info(
                            "Kategori tidak dapat dihapus selama masih memiliki barang."
                        )
                    if st.button(
                        "Hapus kategori terpilih",
                        disabled=chosen["jumlah_barang"] > 0,
                    ):
                        try:
                            db.delete_category(
                                chosen["id"],
                                st.session_state["current_user"],
                            )
                            st.success("Kategori dihapus.")
                            st.rerun()
                        except PermissionError as error:
                            st.error(str(error))
                        except (ValueError, sqlite3.IntegrityError) as error:
                            st.error(f"Gagal menghapus kategori: {error}")
