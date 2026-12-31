"""Additional private demo checks for filtering, CSV export and administrator review."""

import shutil
from dotenv import dotenv_values
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=shutil.which("chromium"))
    p = b.new_page(viewport={"width": 1366, "height": 900})
    p.goto("http://127.0.0.1:3000/")
    p.locator("tbody tr").first.wait_for()
    key = p.locator("td.id").first.inner_text()
    field = p.get_by_label("Search transactions")
    field.fill(key)
    field.press("Enter")
    p.wait_for_url("**/#search/*")
    expect(p.locator("tbody tr")).to_have_count(1)
    p.get_by_text(key, exact=True).click()
    expect(p.locator(".facts")).to_be_visible()
    p.locator('nav a[href="#reports"]').click()
    with p.expect_download() as download:
        p.get_by_text("Export CSV").click()
    csv = download.value.path().read_text()
    assert len(csv.splitlines()) == 25 and "Mean probability" in csv
    p.locator("aside").get_by_text("Sign out").click()
    p.locator("[name=username]").fill("admin")
    p.locator("[name=password]").fill(dotenv_values(".env")["ADMIN_PASSWORD"])
    p.get_by_role("button", name="Sign in", exact=True).click()
    p.locator('nav a[href="#settings"]').click()
    p.get_by_label("Low risk maximum").wait_for()
    p.get_by_text("Save thresholds").click()
    expect(p.get_by_role("status")).to_contain_text("Saved")
    p.get_by_label("Fraud alerts").click()
    p.locator("tbody tr").first.click()
    expect(p.get_by_role("button", name="Legitimate")).to_be_visible()
    print("PASS search, detail, CSV report, login, admin policy and review controls")
    b.close()
