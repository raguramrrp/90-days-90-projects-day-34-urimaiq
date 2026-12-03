import os
import subprocess
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
SCREENSHOT_DIR = ROOT / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
VENV_PYTHON = str(ROOT / ".venv" / "Scripts" / "python.exe")


def wait_for_url(url: str, timeout: float = 35.0) -> None:
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        try:
            resp = httpx.get(url, timeout=2.0, trust_env=False)
            if resp.status_code == 200:
                return
        except Exception as exc:
            last_err = exc
            time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url} (last error: {last_err})")


def main() -> None:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    backend_proc = subprocess.Popen(
        [VENV_PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    frontend_proc = subprocess.Popen(
        ["cmd", "/c", "npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"],
        cwd=str(FRONTEND_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    console_errors: list[str] = []
    page_errors: list[str] = []

    try:
        wait_for_url("http://127.0.0.1:8000/health", timeout=35)
        wait_for_url("http://127.0.0.1:5173/", timeout=35)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            # 1. Verify all 6 responsive viewports on Home page
            viewports = [
                (1920, 1080),
                (1440, 900),
                (1366, 768),
                (1024, 768),
                (768, 1024),
                (390, 844),
            ]
            for w, h in viewports:
                page.set_viewport_size({"width": w, "height": h})
                page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
                page.get_by_text("Find the Government Support You May Be Eligible For").wait_for()
                overflow = page.evaluate(
                    "document.documentElement.scrollWidth - document.documentElement.clientWidth"
                )
                assert overflow <= 2, f"Horizontal overflow {overflow}px at {w}x{h}"
                if (w, h) == (1440, 900):
                    page.screenshot(path=str(SCREENSHOT_DIR / "home-desktop.png"), full_page=True)
                if (w, h) == (390, 844):
                    page.screenshot(path=str(SCREENSHOT_DIR / "mobile-home.png"), full_page=True)

            # Reset to desktop 1440x900 for workflow tests
            page.set_viewport_size({"width": 1440, "height": 900})
            page.goto("http://127.0.0.1:5173/", wait_until="networkidle")

            # Verify State selector updates scheme count (Tamil Nadu=22 -> All India=9)
            page.get_by_text("22", exact=True).wait_for()
            page.get_by_label("Select state applicability").select_option("All India")
            page.get_by_text("9", exact=True).wait_for()
            page.get_by_label("Select state applicability").select_option("Tamil Nadu")
            page.get_by_text("22", exact=True).wait_for()

            # 2. Toggle Tamil language and run Tamil search
            page.get_by_role("button", name="Toggle language between Tamil and English").click()
            page.get_by_text("உங்களுக்குத் தகுதியான அரசு நலத்திட்டங்களைக் கண்டறியுங்கள்").wait_for()
            page.get_by_role("searchbox", name="Search government schemes").fill("விவசாயி")
            page.get_by_role("button", name="தேடுக").click()
            page.wait_for_url("**/discover**")
            page.get_by_text("தேசிய விவசாயிகள் நேரடி வருமான உதவித் திட்டம்").wait_for()
            page.screenshot(path=str(SCREENSHOT_DIR / "discover-tamil.png"), full_page=True)

            # Switch back to English
            page.get_by_role("button", name="Toggle language between Tamil and English").click()

            # 3. Scheme detail page
            page.goto(
                "http://127.0.0.1:5173/schemes/tn-women-household-assistance",
                wait_until="networkidle",
            )
            page.get_by_text("TN Women Household Assistance").first.wait_for()
            page.get_by_text("1. Overview").wait_for()

            # 4. Eligibility workflow (expanded multi-step questions)
            page.goto("http://127.0.0.1:5173/eligibility", wait_until="networkidle")
            page.get_by_text("adaptive questions").wait_for()
            page.get_by_label("Area of Residence").select_option("rural")
            page.get_by_role("button", name="Next").click()
            page.get_by_label("Age (in years)").fill("30")
            page.get_by_label("Gender (for targeted student/women welfare schemes)").select_option("female")
            page.get_by_role("button", name="Next").click()
            page.get_by_label("Current Employment / Tax Status").select_option("not_taxpayer")
            page.get_by_label("Approximate Annual Household Income (₹)").fill("150000")
            page.get_by_role("button", name="Next").click()
            page.get_by_role("button", name="Evaluate Now").click()
            page.get_by_text("Appears eligible based on provided information").first.wait_for()
            page.screenshot(path=str(SCREENSHOT_DIR / "eligibility-results.png"), full_page=False)

            # 5. Compare workflow
            page.goto("http://127.0.0.1:5173/compare", wait_until="networkidle")
            sel = page.get_by_label("Add a scheme to compare")
            opts = sel.locator("option").all()
            if len(opts) >= 3:
                v1 = opts[1].get_attribute("value")
                v2 = opts[2].get_attribute("value")
                if v1 and v2:
                    sel.select_option(v1)
                    page.get_by_role("button", name="Add", exact=True).click()
                    sel.select_option(v2)
                    page.get_by_role("button", name="Add", exact=True).click()
                    page.get_by_text("Scheme Name").wait_for()
                    page.screenshot(path=str(SCREENSHOT_DIR / "compare-schemes.png"), full_page=False)

            # 6. Updates & Support routes
            page.goto("http://127.0.0.1:5173/updates", wait_until="networkidle")
            page.get_by_text("Verified Scheme Updates").wait_for()
            page.goto("http://127.0.0.1:5173/support", wait_until="networkidle")
            page.get_by_text("Guidance & Frequently Asked Questions").wait_for()

            # 7. Admin login & analytics verification
            page.goto("http://127.0.0.1:5173/auth", wait_until="networkidle")
            page.locator("input[type='email']").fill("admin@urimaiq.org")
            page.locator("input[type='password']").fill("ChangeMe!Urimaiq2026")
            page.locator("form button[type='submit']").click()
            page.wait_for_url("http://127.0.0.1:5173/")
            page.goto("http://127.0.0.1:5173/admin", wait_until="networkidle")
            page.get_by_text("URIMAIQ Governance & Admin Console").wait_for()
            page.get_by_role("button", name="Platform Analytics").click()
            page.get_by_text("Verified Schemes").wait_for()
            page.wait_for_timeout(800)
            page.screenshot(path=str(SCREENSHOT_DIR / "admin-analytics.png"), full_page=True)

            browser.close()

        assert not console_errors, f"Browser console errors detected: {console_errors}"
        assert not page_errors, f"Uncaught page errors detected: {page_errors}"
        print("PLAYWRIGHT_E2E_ALL_PASSED")
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()
        try:
            backend_proc.wait(timeout=5)
        except Exception:
            backend_proc.kill()
        try:
            frontend_proc.wait(timeout=5)
        except Exception:
            frontend_proc.kill()


if __name__ == "__main__":
    main()
