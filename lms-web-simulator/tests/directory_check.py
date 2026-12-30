"""Kiểm tra các trang danh bạ trên Chrome bằng dữ liệu hiện có, chỉ đọc."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright, expect
import config as c


def check():
    errors = []
    with sync_playwright() as pl:
        browser = pl.chromium.launch(channel="chrome")
        page = browser.new_page(
            http_credentials={"username": "admin", "password": c.PASSWORD}, locale="vi-VN"
        )
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda m: errors.append(m.text[:120]) if m.type == "error" else None)
        page.on("request", lambda r: errors.append("Unexpected POST") if r.method == "POST" else None)
        page.set_default_timeout(10000)
        page.set_viewport_size({"width": 1366, "height": 768})
        page.goto(f"http://127.0.0.1:{c.PORT}/#students")
        page.wait_for_selector(".person-id")

        def capture(name):
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=f"runtime/{name}.png", mask=[page.locator(".person-name, #title")])

        capture("students")
        assert page.locator("nav a").count() == 12
        first = page.locator(".person-id").first.inner_text().splitlines()[-1].strip()
        page.click("#next")
        expect(page.locator("#pager")).to_contain_text("Trang 2")
        page.fill("#dir-filter input", "không tồn tại")
        page.wait_for_selector("#dir-rows .empty")
        page.fill("#dir-filter input", first.lower())
        expect(page.locator(".person-id")).to_have_count(1)
        page.click(".person-id")
        page.wait_for_selector(".dir-name")
        capture("student-detail")
        page.click(".dir-name")
        page.wait_for_selector(".dir-tabs")
        page.wait_for_selector("#dir-rows td")
        capture("class-detail")
        page.click('[data-role="lecturers"]')
        page.wait_for_selector('[data-role="lecturers"][aria-current]')
        page.click('nav a[href="#lecturers"]')
        page.wait_for_selector(".person-id")
        capture("lecturers")
        teacher = page.locator(".person-id").first.inner_text().splitlines()[-1].strip()
        page.fill("#dir-filter input", teacher.lower().replace(" ", ""))
        expect(page.locator(".person-id")).to_have_count(1)
        page.click(".person-id")
        page.wait_for_selector(".dir-name")
        capture("lecturer-detail")
        page.go_back()
        expect(page.locator("#dir-filter input")).to_have_value(teacher.lower().replace(" ", ""))
        page.click('nav a[href="#classes"]')
        page.wait_for_selector(".dir-name")
        capture("classes")
        page.select_option("#dir-filter select", index=1)
        page.wait_for_url("**/*category=*")
        page.click("#dir-reset")
        expect(page.locator("#dir-filter select")).to_have_value("")
        for kind in ["classes", "lecturers", "students"]:
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(f"http://127.0.0.1:{c.PORT}/#{kind}")
            page.wait_for_selector("#dir-rows td")
            capture("mobile-" + kind)
        page.goto(f"http://127.0.0.1:{c.PORT}/#erd")
        expect(page.locator(".erd-node")).to_have_count(10)
        expect(page.locator(".erd-edge")).to_have_count(15)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.select_option("#erd-select", "ThongTinDuLieu")
        expect(page.locator(".erd-relations")).to_contain_text("độc lập")
        page.click("#close")
        page.set_viewport_size({"width": 1366, "height": 768})
        page.click("#erd-fit")
        page.click("#erd-plus")
        expect(page.locator("#erd-scale")).to_have_text("125%")
        page.click("#erd-minus")
        expect(page.locator("#erd-scale")).to_have_text("100%")
        page.locator('[data-name="Diem"]').press("Enter")
        expect(page.locator(".erd-fields")).to_contain_text("MucDiem.MaMucDiem")
        page.click('.erd-relations [data-table="MucDiem"]')
        expect(page.locator("#dialogtitle")).to_contain_text("MucDiem")
        page.click("#close")
        with page.expect_download() as event:
            page.click("#erd-save")
        svg = event.value.path().read_text(encoding="utf-8")
        assert svg.count('class="erd-node"') == 10 and svg.count('class="erd-edge"') == 15
        assert not errors, errors
        print("Chrome OK: lists, detail pages, links, paging, search, filters, back, mobile, no POST")
        browser.close()


if __name__ == "__main__":
    check()
