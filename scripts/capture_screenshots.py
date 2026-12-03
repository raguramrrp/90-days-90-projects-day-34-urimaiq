"""
URIMAIQ Automated High-Resolution Feature Screenshot Capture
Captures all 17 core citizen & governance features using Playwright Chromium
at 1440x900 with device_scale_factor=2 (2880x1800 HiDPI) and 390x844 mobile HiDPI.
Screenshots are saved to screenshots/ (excluded from git via .gitignore).
"""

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
    # Clean older screenshot files so numbering stays consistent
    for old_png in SCREENSHOT_DIR.glob("*.png"):
        old_png.unlink(missing_ok=True)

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

    try:
        wait_for_url("http://127.0.0.1:8000/health", timeout=35)
        wait_for_url("http://127.0.0.1:5173/", timeout=35)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1440, "height": 900},
                device_scale_factor=2,
            )
            page = context.new_page()

            def snap(name: str, full_page: bool = False) -> None:
                out = SCREENSHOT_DIR / name
                page.wait_for_timeout(450)
                page.screenshot(path=str(out), full_page=full_page)
                size_kb = out.stat().st_size // 1024
                print(f"[OK] {name} ({size_kb} KB)")

            # 1. Home (Tamil Nadu - 22 schemes)
            page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
            page.get_by_text("22", exact=True).wait_for()
            snap("01_home_desktop_tamil_nadu.png", full_page=True)

            # 2. Home (All India - 9 national schemes)
            page.get_by_label("Select state applicability").select_option("All India")
            page.get_by_text("9", exact=True).wait_for()
            snap("02_home_desktop_all_india.png", full_page=False)
            page.get_by_label("Select state applicability").select_option("Tamil Nadu")
            page.get_by_text("22", exact=True).wait_for()

            # 3. Home (Tamil language)
            page.get_by_role("button", name="Toggle language between Tamil and English").click()
            page.get_by_text("உங்களுக்குத் தகுதியான அரசு நலத்திட்டங்களைக் கண்டறியுங்கள்").wait_for()
            snap("03_home_tamil_language.png", full_page=True)

            # 5. Discover (Tamil query)
            page.get_by_role("searchbox", name="Search government schemes").fill("விவசாயி")
            page.get_by_role("button", name="தேடுக").click()
            page.wait_for_url("**/discover**")
            page.get_by_text("தேசிய விவசாயிகள் நேரடி வருமான உதவித் திட்டம்").wait_for()
            snap("05_discover_tamil_search.png", full_page=True)

            # 4. Discover (English natural language query)
            page.get_by_role("button", name="Toggle language between Tamil and English").click()
            page.goto(
                "http://127.0.0.1:5173/discover?q=I+am+a+college+student+looking+for+scholarships",
                wait_until="networkidle",
            )
            page.get_by_text("TN Girls Higher Education Support").first.wait_for()
            snap("04_discover_semantic_search.png", full_page=True)

            # 6 & 7. Scheme Detail + Benefit Calculator + Checklist
            page.goto(
                "http://127.0.0.1:5173/schemes/tn-women-household-assistance",
                wait_until="networkidle",
            )
            page.get_by_text("TN Women Household Assistance").first.wait_for()
            page.locator("input[type='number']").first.fill("6")
            page.get_by_role("button", name="Calculate Estimate").click()
            page.get_by_text("Estimated Benefit:").wait_for()
            snap("06_scheme_detail_overview_calculator.png", full_page=False)

            page.get_by_text("5. Required Documents Checklist").scroll_into_view_if_needed()
            snap("07_scheme_detail_documents_checklist.png", full_page=False)

            # 8 & 9. Eligibility Questionnaire & Results
            page.goto("http://127.0.0.1:5173/eligibility", wait_until="networkidle")
            page.get_by_text("adaptive questions").wait_for()
            page.get_by_label("Area of Residence").select_option("rural")
            snap("08_eligibility_questionnaire_steps.png", full_page=False)

            page.get_by_role("button", name="Next").click()
            page.get_by_label("Age (in years)").fill("30")
            page.get_by_label("Gender (for targeted student/women welfare schemes)").select_option("female")
            page.get_by_role("button", name="Next").click()
            page.get_by_label("Current Employment / Tax Status").select_option("not_taxpayer")
            page.get_by_label("Approximate Annual Household Income (₹)").fill("150000")
            page.get_by_role("button", name="Evaluate Now").click()
            page.get_by_text("Appears eligible based on provided information").first.wait_for()
            snap("09_eligibility_results_breakdown.png", full_page=False)

            # 10. Scheme Comparison (3 schemes)
            page.goto("http://127.0.0.1:5173/compare", wait_until="networkidle")
            sel = page.get_by_label("Add a scheme to compare")
            opts = sel.locator("option").all()
            if len(opts) >= 4:
                for i in [1, 2, 3]:
                    val = opts[i].get_attribute("value")
                    if val:
                        sel.select_option(val)
                        page.get_by_role("button", name="Add", exact=True).click()
            page.get_by_text("Scheme Name").wait_for()
            snap("10_scheme_comparison_matrix.png", full_page=False)

            # 11. Updates & Grounded Assistant
            page.goto("http://127.0.0.1:5173/updates", wait_until="networkidle")
            page.get_by_text("Verified Scheme Updates").wait_for()
            page.locator("textarea").fill("What documents are required for TN Women Household Assistance?")
            page.get_by_role("button", name="Ask").click()
            page.get_by_text("From Verified Scheme Records").wait_for()
            snap("11_updates_and_citizen_assistant.png", full_page=False)

            # 12. Support & Reporting
            page.goto("http://127.0.0.1:5173/support", wait_until="networkidle")
            page.get_by_text("Guidance & Frequently Asked Questions").wait_for()
            snap("12_support_and_reporting.png", full_page=True)

            # 13. Auth Sign In
            page.goto("http://127.0.0.1:5173/auth", wait_until="networkidle")
            snap("13_auth_sign_in.png", full_page=False)

            # Sign in as Administrator to inspect My Benefits & Admin Console
            page.locator("input[type='email']").fill("admin@urimaiq.org")
            page.locator("input[type='password']").fill("ChangeMe!Urimaiq2026")
            page.locator("form button[type='submit']").click()
            page.wait_for_url("http://127.0.0.1:5173/")

            # 14. My Benefits Workspace
            page.goto("http://127.0.0.1:5173/my-benefits", wait_until="networkidle")
            page.get_by_text("My Benefits Workspace").wait_for()
            snap("14_my_benefits_saved_and_tracker.png", full_page=False)

            # 15 & 16. Admin Console (Schemes & Plotly Analytics)
            page.goto("http://127.0.0.1:5173/admin", wait_until="networkidle")
            page.get_by_text("URIMAIQ Governance & Admin Console").wait_for()
            snap("15_admin_schemes_verification.png", full_page=False)

            page.get_by_role("button", name="Platform Analytics").click()
            page.get_by_text("Verified Schemes").wait_for()
            page.wait_for_timeout(800)
            snap("16_admin_analytics_plotly.png", full_page=True)

            # 17. Mobile Responsive View (390x844 @2x)
            mobile_ctx = browser.new_context(
                viewport={"width": 390, "height": 844},
                device_scale_factor=2,
            )
            m_page = mobile_ctx.new_page()
            m_page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
            m_page.get_by_text("Find the Government Support You May Be Eligible For").wait_for()
            m_page.wait_for_timeout(450)
            m_page.screenshot(path=str(SCREENSHOT_DIR / "17_mobile_responsive_home.png"), full_page=True)
            print(f"[OK] 17_mobile_responsive_home.png ({(SCREENSHOT_DIR / '17_mobile_responsive_home.png').stat().st_size // 1024} KB)")
            mobile_ctx.close()

            browser.close()
        print("ALL_17_HIGHRES_SCREENSHOTS_CAPTURED")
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
