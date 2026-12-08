from pathlib import Path

import streamlit as st

from core import db


LOGO_PATH = Path(__file__).resolve().parents[1] / "assets" / "sewain_logo_transparent.png"


def _set_auth_page(page):
    st.session_state["auth_page"] = page


def _show_login():
    username = st.text_input("Username", key="login_username")
    password = st.text_input("Password", type="password", key="login_password")

    if st.button(
        "Lupa Password?",
        key="auth_forgot",
        type="tertiary",
        width="content",
    ):
        _set_auth_page("forgot")
        st.rerun()

    if st.button("MASUK", key="auth_login", type="primary", width="stretch"):
        if not username or not password:
            st.error("Username dan password wajib diisi.")
            return
        user = db.verify_user(username, password)
        if user is None:
            st.error("Username atau password yang Anda masukkan salah.")
            return
        st.session_state["logged_in"] = True
        st.session_state["current_user"] = user
        st.session_state.pop("auth_notice", None)
        st.session_state.pop("auth_recovery_code", None)
        st.rerun()

    st.markdown('<div class="auth-footer-label">Belum punya akun?</div>', unsafe_allow_html=True)
    if st.button(
        "Daftar sekarang",
        key="auth_register_link",
        type="tertiary",
        width="stretch",
    ):
        _set_auth_page("register")
        st.rerun()


def _show_register():
    nama_lengkap = st.text_input("Nama Lengkap", key="register_name")
    username = st.text_input("Username", key="register_username")
    password = st.text_input("Password", type="password", key="register_password")
    confirm_password = st.text_input(
        "Konfirmasi Password",
        type="password",
        key="register_confirm_password",
    )

    if st.button(
        "DAFTAR SEKARANG",
        key="auth_register",
        type="primary",
        width="stretch",
    ):
        if not nama_lengkap.strip():
            st.error("Nama lengkap tidak boleh kosong.")
            return
        if not username:
            st.error("Username wajib diisi.")
            return
        if any(character.isspace() for character in username):
            st.error("Username tidak boleh mengandung spasi.")
            return
        if len(password) < 6:
            st.error("Password harus terdiri dari minimal 6 karakter.")
            return
        if password != confirm_password:
            st.error("Password dan konfirmasi password harus sama persis.")
            return
        try:
            account = db.register_user(nama_lengkap, username, password)
        except ValueError as error:
            st.error(str(error))
            return
        st.session_state["auth_notice"] = "Akun berhasil didaftarkan. Silakan masuk."
        st.session_state["auth_recovery_code"] = account["recovery_code"]
        _set_auth_page("login")
        st.rerun()

    st.markdown('<div class="auth-footer-label">Sudah punya akun?</div>', unsafe_allow_html=True)
    if st.button(
        "Masuk di sini",
        key="auth_register_back",
        type="tertiary",
        width="stretch",
    ):
        _set_auth_page("login")
        st.rerun()


def _show_forgot_password():
    username = st.text_input("Username terdaftar", key="reset_username")
    recovery_code = st.text_input(
        "Kode pemulihan",
        key="reset_recovery_code",
    )
    password = st.text_input(
        "Password Baru",
        type="password",
        key="reset_password",
    )
    confirm_password = st.text_input(
        "Konfirmasi Password Baru",
        type="password",
        key="reset_confirm_password",
    )

    if st.button(
        "RESET PASSWORD",
        key="auth_reset",
        type="primary",
        width="stretch",
    ):
        if not username:
            st.error("Username wajib diisi.")
            return
        if any(character.isspace() for character in username):
            st.error("Username tidak boleh mengandung spasi.")
            return
        if not recovery_code.strip():
            st.error("Kode pemulihan wajib diisi.")
            return
        if len(password) < 6:
            st.error("Password baru harus terdiri dari minimal 6 karakter.")
            return
        if password != confirm_password:
            st.error("Password baru dan konfirmasi password harus sama persis.")
            return
        try:
            next_recovery_code = db.reset_password(
                username,
                recovery_code,
                password,
            )
        except ValueError as error:
            st.error(str(error))
            return
        st.session_state["auth_notice"] = "Password berhasil direset. Silakan masuk."
        st.session_state["auth_recovery_code"] = next_recovery_code
        _set_auth_page("login")
        st.rerun()

    if st.button(
        "Kembali ke halaman Masuk",
        key="auth_reset_back",
        type="tertiary",
        width="stretch",
    ):
        _set_auth_page("login")
        st.rerun()


def render():
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        [data-testid="stMainBlockContainer"] {
            max-width: 100%;
            min-height: 100vh;
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
            justify-content: center;
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        [data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"] {
            flex: 1;
            justify-content: center;
        }
        .stApp {
            background: linear-gradient(135deg, #edf4fc 0%, #f8fbff 52%, #e8f0fb 100%);
        }
        div.st-key-auth-card {
            background: #fff;
            border: 1px solid #dce5f0;
            border-radius: 20px;
            padding: 1.75rem 2rem 1.25rem;
            box-shadow: 0 18px 48px rgba(15, 41, 74, .12);
        }
        .st-key-auth-card h1 {
            color: #0f294a;
            font-size: 1.65rem;
            text-align: center;
            margin: .25rem 0 .35rem;
        }
        .auth-subtitle {
            color: #64748b;
            text-align: center;
            margin: 0 0 1.2rem;
        }
        .auth-footer-label {
            color: #64748b;
            text-align: center;
            margin: .6rem 0 .15rem;
        }
        .st-key-auth-card div[data-testid="stImage"] {
            display: flex;
            justify-content: center;
        }
        .st-key-auth_forgot button,
        .st-key-auth_register_link button,
        .st-key-auth_register_back button,
        .st-key-auth_reset_back button {
            color: #1e3a8a !important;
            font-weight: 700;
        }
        .st-key-auth_forgot button {
            padding: 0;
            min-height: 1.5rem;
        }
        .st-key-auth_login button,
        .st-key-auth_register button,
        .st-key-auth_reset button {
            background: #1e3a8a !important;
            border-color: #1e3a8a !important;
        }
        @media (max-width: 640px), (max-height: 740px) {
            [data-testid="stMainBlockContainer"] {
                padding-top: 1rem;
            }
            [data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"] {
                justify-content: flex-start;
            }
            div.st-key-auth-card {
                padding: 1.25rem 1rem .9rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    center = st.columns([1, 1.25, 1])[1]
    with center:
        with st.container(border=True, key="auth-card"):
            with st.container(horizontal=True, horizontal_alignment="center"):
                st.image(str(LOGO_PATH), width=130, alt="Logo Sewain")

            page = st.session_state.setdefault("auth_page", "login")
            titles = {
                "login": "Selamat Datang di SEWAIN",
                "register": "Daftar Akun Sewain",
                "forgot": "Lupa Password",
            }
            if page not in titles:
                page = "login"
                st.session_state["auth_page"] = page
            st.markdown(f"<h1>{titles[page]}</h1>", unsafe_allow_html=True)
            st.markdown(
                '<p class="auth-subtitle">Sistem Penyewaan Inventaris UKM</p>',
                unsafe_allow_html=True,
            )

            notice = st.session_state.pop("auth_notice", None)
            if notice:
                st.success(notice)
            recovery_code = st.session_state.get("auth_recovery_code")
            if recovery_code:
                st.warning(
                    "Simpan kode pemulihan berikut. Kode ini hanya ditampilkan "
                    "setelah akun dibuat atau password direset."
                )
                st.code(recovery_code)
                if st.button(
                    "Saya sudah menyimpan kode pemulihan",
                    key="dismiss_recovery_code",
                ):
                    st.session_state.pop("auth_recovery_code", None)
                    st.rerun()

            if page == "login":
                _show_login()
            elif page == "register":
                _show_register()
            else:
                _show_forgot_password()
