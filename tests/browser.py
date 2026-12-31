"""Exercise the built console through Chromium against a running demo."""

import shutil
import sys

from playwright.sync_api import expect, sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000"


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=shutil.which("chromium"), headless=True
        )
        page = browser.new_page(viewport=dict(width=1440, height=1000))
        page.set_default_timeout(25000)
        expect.set_options(timeout=20000)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)
        expect(page.locator(".kpi")).to_have_count(4)
        page.locator("tbody tr").first.wait_for()
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(750)
        page.screenshot(path="docs/dashboard.png")
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_timeout(400)
        page.screenshot(path=".local/mobile.png")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.set_viewport_size(dict(width=1440, height=1000))

        def click(name):
            page.get_by_text(name, exact=True).first.click()

        click("Fraud detection")
        click("High sample")
        click("Predict")
        expect(page.locator(".facts .High")).to_be_visible()
        click("Score & save")
        page.wait_for_url("**/#detail/*")
        expect(page.locator(".facts .High")).to_be_visible()
        key = page.url.split("/")[-1]
        expect(page.locator(".bars>div")).to_have_count(10)
        page.screenshot(path="docs/transaction.png")
        click("Dashboard")
        expect(page.locator("tbody")).to_contain_text(key)
        click("Simulate")
        expect(page.locator(".toast")).to_contain_text("sent")
        page.wait_for_function(
            "key=>!document.querySelector('tbody tr')?.textContent.includes(key) && document.querySelector('tbody tr')",
            arg=key,
        )
        for link, selector in [
            ("Live transactions", "tbody tr"),
            ("High risk", "tbody tr"),
            ("Customer analytics", "tbody tr"),
            ("Model performance", ".selected"),
            ("Fraud reports", ".bars"),
            ("Settings", ".pair"),
        ]:
            page.locator("nav a", has_text=link).click()
            page.locator(selector).first.wait_for()
        page.get_by_label("Toggle theme").click()
        expect(page.locator(".dark")).to_be_visible()
        page.locator("aside").get_by_text("Sign out").click()
        click("Continue in demo mode")
        expect(page.locator(".kpi")).to_have_count(4)
        assert not errors, errors
        print(
            "PASS desktop, mobile, SHAP, persistence, simulation, navigation and session"
        )
        browser.close()


if __name__ == "__main__":
    check()
