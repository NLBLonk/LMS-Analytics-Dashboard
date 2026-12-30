"""Kiểm tra Chrome trên máy cục bộ, chỉ chạy thử."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as c
from playwright.sync_api import sync_playwright


def check_student_search(page):
    page.wait_for_selector("select[name=uid] option:not([value=''])", state="attached")
    uid = page.locator("select[name=uid]")
    query = page.locator("input[name=query]")
    code = uid.input_value()
    for value in (code, f"sv {code}", f"SV {code}", f"Sv{code}", f"  SV  {code}  "):
        query.fill(value)
        assert uid.input_value() == code, f"Không tìm thấy sinh viên khi nhập {value!r}"
    query.fill("SV 999999999999999999")
    assert not uid.input_value()
    assert page.is_disabled("#preview") and page.is_disabled("#submit")
    query.fill(f"sv {code}")
    assert page.is_enabled("#preview") and page.is_enabled("#submit")


def check():
    errors = []
    with sync_playwright() as pl:
        browser = pl.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(
            http_credentials={"username": "admin", "password": c.PASSWORD}, locale="vi-VN"
        )
        page = context.new_page()
        page.on(
            "response",
            lambda r: (
                print("HTTP", r.status, r.url.split("?")[0][:80]) if r.status >= 400 and r.status != 401 else None
            ),
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console",
            lambda e: errors.append(e.text[:200] + " " + str(e.location)) if e.type == "error" else None,
        )
        page.set_default_timeout(45000)
        page.goto(f"http://127.0.0.1:{c.PORT}/")
        page.wait_for_selector("#line", timeout=15000)
        assert page.locator(".metric").count() == 8 and page.is_checked("#dry")
        removed_links = page.locator('a[href="#logs"], a[href="#sessions"]')
        assert not removed_links.count()
        for route in ("logs", "sessions"):
            page.goto(f"http://127.0.0.1:{c.PORT}/#{route}")
            page.wait_for_url("**/#dashboard", timeout=5000)
            page.wait_for_selector("#line")
        for w, h in [(1366, 768), (1536, 864), (1920, 1080), (390, 844)]:
            page.set_viewport_size(dict(width=w, height=h))
            page.wait_for_timeout(400)
            page.screenshot(path=f"runtime/dashboard-{w}.png")
            if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
                print(
                    page.evaluate(
                        "Array.from(document.querySelectorAll('*')).filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>[e.nodeName,e.className,e.getBoundingClientRect().right]).slice(0,12)"
                    )
                )
                errors.append("overflow " + str(w))
        page.set_viewport_size(dict(width=1366, height=768))
        page.select_option("#period", "7")
        page.select_option("#source", "events")
        page.select_option("#source", "history")
        for dest, selector in zip(
            (
                "enrollments",
                "submissions",
                "quiz",
                "grades",
                "quality",
                "settings",
                "create",
                "simulation",
            ),
            (
                "#manual",
                "#manual",
                "#manual",
                "#manual",
                "#scanResult table",
                "#config",
                "#buildFields",
                "#progress",
            ),
        ):
            page.click(f'nav a[href="#{dest}"]')
            page.wait_for_selector(selector, timeout=15000)
            assert not removed_links.count(), dest
            assert not page.locator('input[type="datetime-local"], input[type="date"], [name=time], [name=speed]').count(), dest
            print(dest, flush=True)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), dest
            page.set_viewport_size(dict(width=390, height=844))
            page.wait_for_timeout(250)
            if page.evaluate("document.documentElement.scrollWidth>innerWidth"):
                errors.append("mobile " + dest)
            page.set_viewport_size(dict(width=1366, height=768))
            if dest == "create":
                assert not page.locator("#ratios, select[name=mode]").count()
                assert page.locator("[data-kind]:checked").count() == 1
                assert page.is_checked("[data-kind=TaoSinhVien]")
                assert "30 sinh viên" in page.inner_text("#buildSummary")
                assert not page.is_visible("[name=deadlineDays]")
                page.check("[data-kind=TaoLop]")
                assert not page.is_checked("[data-kind=TaoSinhVien]")
                for role, code in [("existingLecturers", "GV"), ("existingStudents", "SV")]:
                    picker = page.locator("#" + role + "Picker")
                    picker.locator("summary").click()
                    first = picker.locator(".candidates input").first
                    uid = first.input_value()
                    picker.locator("input[type=search]").fill(code + uid)
                    assert picker.locator(".candidates input").count() == 1
                    first.check()
                    assert picker.locator("input[type=hidden]").input_value() == uid
                assert "1 giảng viên và 1 sinh viên có sẵn" in page.inner_text("#buildSummary")
                page.click("#existingStudentsPicker .picked button")
                assert not page.locator("input[name=existingStudents]").input_value()
                page.uncheck("[data-kind=TaoLop]")
                assert not page.is_visible("#roster")
                assert page.is_disabled("#start")
                assert not page.is_visible("[name=questionCount]")
                page.check("[data-kind=TaoQuiz]")
                assert page.input_value("[name=questionCount]") == "10"
                assert page.is_disabled("#start")
                page.wait_for_selector("select[name=targetClass] option:nth-child(2)", state="attached")
                page.select_option("select[name=targetClass]", index=1)
                assert page.is_enabled("#start")
                page.fill("[name=questionCount]", "0")
                assert page.is_disabled("#start")
                page.fill("[name=questionCount]", "37")
                assert "37 câu/Quiz" in page.inner_text("#buildSummary")
                assert page.is_enabled("#start")
                page.click("#selectKinds")
                assert page.locator("[data-kind]:checked").count() == 5
                assert page.is_visible("[name=deadlineDays]")
                assert not page.is_visible("[name=targetClass]")
            if dest in ("settings", "simulation"):
                assert page.locator("#ratios input").count() == 4
                assert not page.locator('#buildFields, option[value="BUILD"]').count()
                assert not page.locator("[name=seed]").count()
                for i in range(4):
                    page.fill(f"[name=w{i}]", "0")
                assert page.is_disabled("#start" if dest == "simulation" else "#save")
                for i, weight in enumerate([0, 40, 30, 20]):
                    page.fill(f"[name=w{i}]", str(weight))
                assert page.inner_text("#pct") == "90%"
                assert page.is_enabled("#start" if dest == "simulation" else "#save")
                page.fill("[name=w0]", "14")
                assert page.inner_text("#pct") == "100%"
                assert [page.input_value(f"[name=w{i}]") for i in range(4)] == ["10","40","30","20"]
            if dest == "grades":
                page.click("#random")
                page.wait_for_selector("#output pre", timeout=15000)
            if dest == "enrollments":
                check_student_search(page)
                page.click("#preview")
                page.wait_for_selector("#output pre", timeout=60000)
            if dest == "quality":
                page.click("#plan")
                page.wait_for_selector("#apply", timeout=15000)
            if dest == "settings":
                page.click("#inspect")
                page.wait_for_selector("dialog[open] details")
                page.click("#close")
        page.select_option("select[name=mode]", "DEMO")
        old = page.locator("#status").get_attribute("data-session")
        with page.expect_response("**/api/simulation/start") as started:
            page.click("#start")
        assert started.value.status == 200
        page.wait_for_function(
            """old=>{const e=document.querySelector('#status');return e.dataset.session!==old && e.dataset.state==='finished' && document.querySelectorAll('#live tbody tr').length===4}""",
            arg=old,
            timeout=90000,
        )
        assert page.locator("#live tbody tr").count() == 4
        page.click('nav a[href="#dashboard"]')
        page.wait_for_selector("#recent tbody tr")
        page.select_option("#source", "events")
        page.wait_for_timeout(300)
        page.screenshot(path="runtime/trinh-dien.png")
        print("browser errors", errors)
        assert not errors
        browser.close()


if __name__ == "__main__":
    check()
