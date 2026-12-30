"""Kiểm tra tên trên bản mô phỏng đã nhập, không lưu tên hay ảnh chụp."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as c
from services.directory import fold
from playwright.sync_api import sync_playwright


def check():
    errors = []
    with sync_playwright() as pl:
        browser = pl.chromium.launch(channel="chrome")
        p = browser.new_page(
            http_credentials={"username": "admin", "password": c.PASSWORD}, locale="vi-VN"
        )
        p.set_default_timeout(18000)
        p.on("pageerror", lambda _: errors.append("js"))
        p.on(
            "response",
            lambda r: errors.append(r.status) if r.status >= 400 and r.status != 401 else None,
        )
        home = f"http://127.0.0.1:{c.PORT}/"
        p.goto(home + "#students")
        assert p.is_checked("#dry")
        for kind in ("students", "lecturers"):
            p.goto(home + "#" + kind)
            p.wait_for_selector(".person-name")
            link = p.locator(".person-id").first
            name = link.locator(".person-name").inner_text()
            code = link.locator("small").inner_text()
            assert name.strip() and code
            for query in [fold(name), name, code.lower()]:
                with p.expect_response(lambda r: "/api/directory/" + kind + "?" in r.url) as resp:
                    p.fill("#dir-filter input", query)
                data = resp.value.json()["data"]["rows"]
                assert any(row["fullName"] == name for row in data)
                assert name not in p.url
            p.locator(".person-id").filter(has_text=code).first.click()
            p.wait_for_selector(".dir-name")
            assert name in p.inner_text("#title")
            p.locator(".dir-name").first.click()
            p.wait_for_selector(".dir-tabs")
            p.click(f'[data-role="{kind}"]')
            p.wait_for_selector(f'[data-role="{kind}"][aria-current]')
            p.wait_for_selector(".person-name")
            print(kind, "search, profile, class OK")
        for tab in ("enrollments", "submissions", "quiz", "grades"):
            p.goto(home + "#" + tab)
            p.wait_for_selector("select[name=uid] option:not([value=''])", state="attached")
            entry = p.locator("select[name=uid] option:checked")
            code, name = entry.inner_text().split(" · ", 1)
            assert name
            for q in [fold(name), code.lower()]:
                p.fill("input[name=query]", q)
                assert name in entry.inner_text()
            if tab == "enrollments":
                with p.expect_response("**/api/enrollments") as resp:
                    p.click("#preview")
                data = resp.value.json()["data"]
                assert data["dry"] and data["fullName"] == name
                p.wait_for_selector("#output pre")
                assert name in p.inner_text("#output")
            print(tab, "OK")
        assert not errors
        browser.close()


if __name__ == "__main__":
    try:
        check()
    except Exception as err:
        print("Failed:", type(err).__name__, "at", err.__traceback__.tb_next.tb_lineno)
        raise SystemExit(1)
