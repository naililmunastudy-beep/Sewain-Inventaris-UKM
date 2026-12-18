"""Capture SEWAIN pages with Playwright using configured demo accounts."""

from __future__ import annotations

import argparse
import ipaddress
import os
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, UnidentifiedImageError
from playwright.sync_api import Page, expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "screenshot" / "panduan"
VIEWPORT = {"width": 1600, "height": 2200}
ROLE_ENV = {
    "petugas": ("SEWAIN_PETUGAS_USERNAME", "SEWAIN_PETUGAS_PASSWORD"),
    "kepala": ("SEWAIN_KEPALA_USERNAME", "SEWAIN_KEPALA_PASSWORD"),
    "owner": ("SEWAIN_OWNER_USERNAME", "SEWAIN_OWNER_PASSWORD"),
}
CAPTURE_NAMES = {
    "login": "01_login.png",
    "dashboard": "02_dashboard_petugas.png",
    "inventory": "03_inventaris.png",
    "loan": "04_penyewaan_baru_nota.png",
    "return": "05_pengembalian.png",
    "history": "06_riwayat_penyewaan.png",
    "accounts": "07_manajemen_akun_serah_terima.png",
    "audit": "08_log_aktivitas.png",
    "owner": "09_dashboard_kpi_owner.png",
}


def valid_png(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            if image.format != "PNG" or image.width < 1000 or image.height < 600:
                return False
            image.verify()
        return True
    except (OSError, UnidentifiedImageError):
        return False


def capture(page: Page, name: str, overwrite: bool) -> bool:
    path = OUTPUT_DIR / CAPTURE_NAMES[name]
    if path.exists() and not overwrite and valid_png(path):
        print(f"[SKIP] {path.relative_to(ROOT)} sudah valid")
        return True

    wait_for_idle(page)
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path), full_page=True, animations="disabled")
    if not valid_png(path):
        path.unlink(missing_ok=True)
        raise RuntimeError(f"PNG hasil tangkapan tidak valid: {path}")
    print(f"[OK]   {path.relative_to(ROOT)}")
    return True


def wait_for_idle(page: Page) -> None:
    page.wait_for_timeout(350)
    page.wait_for_function(
        """() =>
            !document.querySelector('[data-testid="stStatusWidgetRunningIcon"]')
            && !document.querySelector('[data-testid="stSkeleton"]')
        """,
        timeout=60_000,
    )
    page.wait_for_timeout(250)


def open_app(page: Page, url: str) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=90_000)
    if page.get_by_role("heading", name="Zzzz").count():
        wake_button = page.get_by_role(
            "button",
            name="Yes, get this app back up!",
        )
        if wake_button.count():
            wake_button.click()
    page.get_by_role(
        "heading",
        name="Selamat Datang di SEWAIN",
    ).wait_for(timeout=90_000)
    wait_for_idle(page)


def login(page: Page, role: str, url: str) -> None:
    username_env, password_env = ROLE_ENV[role]
    username = os.environ.get(username_env, "").strip()
    password = os.environ.get(password_env, "")
    if not username or not password:
        raise RuntimeError(
            f"Atur {username_env} dan {password_env} secara lokal."
        )

    open_app(page, url)
    page.get_by_label("Username", exact=True).fill(username)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="MASUK", exact=True).click()
    first_menu = "Dasbor KPI Owner" if role == "owner" else "Dashboard"
    page.get_by_role("button", name=first_menu, exact=True).wait_for(
        timeout=60_000
    )
    wait_for_idle(page)


def go_to(page: Page, menu: str, heading: str) -> None:
    page.get_by_role("button", name=menu, exact=True).click()
    page.get_by_role("heading", name=heading, exact=False).first.wait_for(
        timeout=30_000
    )
    wait_for_idle(page)


def is_loopback_url(url: str) -> bool:
    host = urlparse(url).hostname
    if not host:
        return False
    if host.casefold() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def create_local_demo_loan(page: Page) -> None:
    nim = os.environ.get("SEWAIN_SAMPLE_STUDENT_NIM", "2609001")
    nim_field = page.get_by_label("NIM", exact=True)
    nim_field.fill(nim)
    nim_field.press("Enter")
    page.get_by_text("Informasi penyewa", exact=True).wait_for(timeout=30_000)
    page.get_by_role(
        "combobox",
        name="Kategori",
        exact=True,
    ).click()
    page.get_by_text("Audio", exact=True).click()
    wait_for_idle(page)
    save_button = page.get_by_role(
        "button",
        name="Simpan penyewaan",
        exact=True,
    )
    expect(save_button).to_be_enabled(timeout=30_000)
    save_button.click()
    page.get_by_text("Nota penyewaan", exact=True).wait_for(timeout=30_000)
    wait_for_idle(page)


def run_capture(url: str, overwrite: bool, create_sample: bool) -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        login_context = browser.new_context(
            viewport={"width": 1600, "height": 1100}
        )
        login_page = login_context.new_page()
        try:
            open_app(login_page, url)
            capture(login_page, "login", overwrite)
        except Exception as error:
            failures.append(f"login: {error}")
            print(f"[GAGAL] login: {error}")
        finally:
            login_context.close()

        petugas_context = browser.new_context(viewport=VIEWPORT)
        petugas_page = petugas_context.new_page()
        try:
            login(petugas_page, "petugas", url)
            capture(petugas_page, "dashboard", overwrite)

            go_to(petugas_page, "Inventaris", "Inventaris")
            capture(petugas_page, "inventory", overwrite)

            go_to(petugas_page, "Penyewaan Baru", "Penyewaan Baru")
            petugas_page.set_viewport_size({"width": 1600, "height": 3200})
            loan_path = OUTPUT_DIR / CAPTURE_NAMES["loan"]
            capture_loan = overwrite or not valid_png(loan_path)
            if create_sample and capture_loan:
                create_local_demo_loan(petugas_page)
            if (
                capture_loan
                and not petugas_page.get_by_text(
                    "Nota penyewaan",
                    exact=True,
                ).count()
            ):
                raise RuntimeError(
                    "Nota belum tersedia. Untuk database simulasi lokal, "
                    "jalankan ulang dengan --create-local-demo-loan."
                )
            capture(petugas_page, "loan", overwrite)

            go_to(petugas_page, "Pengembalian", "Pengembalian")
            return_code = os.environ.get(
                "SEWAIN_RETURN_LOAN_CODE",
                "",
            ).strip()
            return_expander = (
                petugas_page.locator("summary").filter(
                    has_text=return_code
                )
                if return_code
                else petugas_page.locator("summary").filter(
                    has_text="Proses pengembalian"
                ).first
            )
            capture_return = (
                overwrite
                or not valid_png(OUTPUT_DIR / CAPTURE_NAMES["return"])
            )
            if capture_return and return_code and not return_expander.count():
                raise RuntimeError(
                    "Expander pengembalian tidak ditemukan; periksa "
                    "SEWAIN_RETURN_LOAN_CODE."
                )
            if capture_return and return_expander.count():
                return_expander.click()
                wait_for_idle(petugas_page)
            capture(petugas_page, "return", overwrite)

            go_to(petugas_page, "Riwayat Penyewaan", "Riwayat Penyewaan")
            capture(petugas_page, "history", overwrite)
        except Exception as error:
            failures.append(f"Petugas: {error}")
            print(f"[GAGAL] Petugas: {error}")
        finally:
            petugas_context.close()

        kepala_context = browser.new_context(viewport=VIEWPORT)
        kepala_page = kepala_context.new_page()
        try:
            login(kepala_page, "kepala", url)
            go_to(
                kepala_page,
                "Manajemen Akun Pengguna",
                "Manajemen Akun Pengguna",
            )
            transfer_tab = kepala_page.get_by_role(
                "tab",
                name="Serah Terima Jabatan",
                exact=False,
            )
            transfer_tab.click()
            wait_for_idle(kepala_page)
            capture(kepala_page, "accounts", overwrite)

            go_to(kepala_page, "Log Aktivitas", "Jejak Aktivitas")
            capture(kepala_page, "audit", overwrite)
        except Exception as error:
            failures.append(f"Kepala: {error}")
            print(f"[GAGAL] Kepala: {error}")
        finally:
            kepala_context.close()

        owner_context = browser.new_context(viewport=VIEWPORT)
        owner_page = owner_context.new_page()
        try:
            login(owner_page, "owner", url)
            capture(owner_page, "owner", overwrite)
        except Exception as error:
            failures.append(f"Owner: {error}")
            print(f"[GAGAL] Owner: {error}")
        finally:
            owner_context.close()

        browser.close()

    if failures:
        print(f"\nSelesai dengan {len(failures)} kegagalan:")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("\nSemua screenshot panduan tersedia.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ambil screenshot dokumentasi SEWAIN dengan Chromium."
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("SEWAIN_URL", "http://127.0.0.1:8501"),
        help="URL aplikasi; default lokal pada port 8501.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Ganti screenshot yang sudah valid.",
    )
    parser.add_argument(
        "--create-local-demo-loan",
        action="store_true",
        help="Buat satu nota demo melalui UI; hanya di URL loopback.",
    )
    args = parser.parse_args()

    if args.create_local_demo_loan and not is_loopback_url(args.url):
        parser.error(
            "--create-local-demo-loan hanya diizinkan untuk localhost/loopback."
        )
    return run_capture(args.url, args.overwrite, args.create_local_demo_loan)


if __name__ == "__main__":
    raise SystemExit(main())
