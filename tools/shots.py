#!/usr/bin/env python3
"""모바일(390·360)과 폴드6 펼친 화면(720) 스크린샷."""
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent          # downloads/study
PREFIX = "var_ins_quiz"


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def start(port):
    p = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                         cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/index.html" % port, timeout=0.4); return p
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("no server")


def shot(page, name, full=False):
    path = OUT / ("%s_%s.png" % (PREFIX, name))
    page.screenshot(path=str(path), full_page=full)
    print("  saved", path.name)


def main():
    port = free_port(); srv = start(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()

            # --- 390 (Z 폴드6 접은 화면) ---
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            pg = ctx.new_page()
            pg.goto(base, wait_until="networkidle")
            pg.wait_for_selector(".tab")
            shot(pg, "01_home")

            pg.locator(".chap").nth(1).locator(".chh").click()
            pg.wait_for_timeout(300)
            pg.locator(".chap").nth(1).scroll_into_view_if_needed()
            shot(pg, "02_summary_ch1")

            pg.locator(".chap").nth(4).locator(".chh").click()
            pg.wait_for_timeout(250)
            pg.locator(".chap").nth(4).scroll_into_view_if_needed()
            shot(pg, "03_summary_ch3")

            pg.locator("[data-act=sub][data-sub=questions]").click()
            pg.wait_for_timeout(250)
            shot(pg, "04_quiz_setup")

            # 즉시 채점 — 정답 보기
            pg.locator("[data-act=start]").click()
            pg.wait_for_selector(".qcard")
            ans = pg.evaluate("window.VAR_INS_DATA.pickle.questions[0].ans")
            pg.locator(".opt").nth(ans).click()
            pg.wait_for_timeout(250)
            shot(pg, "05_instant_feedback")

            # 틀린 보기 화면
            wrong = (ans + 1) % len(pg.evaluate("window.VAR_INS_DATA.pickle.questions[0].opts"))
            pg.locator("[data-act=next]").click()
            pg.wait_for_timeout(200)
            ans2 = pg.evaluate("window.VAR_INS_DATA.pickle.questions[1].ans")
            bad = (ans2 + 1) % len(pg.evaluate("window.VAR_INS_DATA.pickle.questions[1].opts"))
            pg.locator(".opt").nth(bad).click()
            pg.wait_for_timeout(250)
            shot(pg, "06_instant_wrong")
            pg.locator("[data-act=quiz-close]").click()
            pg.wait_for_timeout(300)

            # 모의고사 전부 정답 → 결과
            pg.locator("[data-act=mode][data-mode=mock]").click()
            pg.wait_for_timeout(150)
            pg.locator("[data-act=start]").click()
            pg.wait_for_selector(".qcard")
            for i in range(40):
                a = pg.evaluate("(function(){var q=window.VAR_INS_DATA.pickle.questions;var t=(document.querySelector('.qstem')||{}).innerText||'';t=t.replace(/\\s+/g,'');for(var k=0;k<q.length;k++){var s=q[k].stem.replace(/<[^>]+>/g,'').replace(/\\s+/g,'');if(s===t)return q[k].ans;}return 0;})()")
                pg.locator(".opt").nth(a).click()
                pg.wait_for_timeout(20)
                if i < 39:
                    pg.locator("[data-act=next]").click()
                else:
                    pg.locator("[data-act=submit]").click()
                pg.wait_for_timeout(20)
            pg.wait_for_selector(".score-ring")
            pg.wait_for_timeout(300)
            shot(pg, "07_result")

            pg.locator("[data-act=go-main]").last.click()
            pg.wait_for_timeout(300)
            pg.locator("[data-act=sub][data-sub=explain]").click()
            pg.wait_for_timeout(300)
            shot(pg, "08_explain")
            pg.locator(".ex").first.locator(".exh").click()
            pg.wait_for_timeout(250)
            pg.locator(".ex").first.scroll_into_view_if_needed()
            shot(pg, "09_explain_open")

            # AI 시트
            pg.locator("[data-act=sub][data-sub=questions]").click()
            pg.wait_for_timeout(250)
            pg.locator("[data-act=ai]").click()
            pg.wait_for_selector(".sheet")
            pg.wait_for_timeout(250)
            shot(pg, "10_ai_sheet")
            pg.locator("[data-act=sheet-close]").first.click()
            pg.wait_for_timeout(300)

            # 빈 탭
            pg.locator("[data-act=tab][data-aid=buyi]").click()
            pg.wait_for_timeout(300)
            shot(pg, "11_empty_tab")
            ctx.close()

            # --- 360 (좁은 화면) ---
            ctx2 = b.new_context(viewport={"width": 360, "height": 780}, device_scale_factor=2,
                                 is_mobile=True, has_touch=True, locale="ko-KR")
            p2 = ctx2.new_page(); p2.goto(base, wait_until="networkidle"); p2.wait_for_selector(".tab")
            shot(p2, "12_360_home")
            p2.locator("[data-act=sub][data-sub=questions]").click(); p2.wait_for_timeout(250)
            shot(p2, "13_360_setup")
            ctx2.close()

            # --- 720 (폴드6 펼친 화면) ---
            ctx3 = b.new_context(viewport={"width": 720, "height": 900}, device_scale_factor=2,
                                 is_mobile=True, has_touch=True, locale="ko-KR")
            p3 = ctx3.new_page(); p3.goto(base, wait_until="networkidle"); p3.wait_for_selector(".tab")
            shot(p3, "14_fold_home")
            p3.locator(".chap").nth(1).locator(".chh").click(); p3.wait_for_timeout(250)
            p3.locator(".chap").nth(1).scroll_into_view_if_needed()
            shot(p3, "15_fold_summary")
            p3.locator("[data-act=sub][data-sub=questions]").click(); p3.wait_for_timeout(250)
            shot(p3, "16_fold_setup")
            ctx3.close()
            b.close()
    finally:
        srv.terminate()


if __name__ == "__main__":
    main()
