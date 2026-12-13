#!/usr/bin/env python3
"""🤖 'AI 변형' 버튼 화면 캡처 → downloads/study/var_ins_quiz_variant_*.png

390(접은 폴드6)·344·720(펼친 폴드6) 뷰포트에서 버튼·스피너·삽입된 변형 문항·키 없음 시트를 담는다.
"""
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "downloads" / "study"
KEY = "AIzaSyTESTKEY_for_local_test_1234567890"


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def start(port):
    p = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                         cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/index.html" % port, timeout=0.4)
            return p
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("no server")


def mock_variant(route):
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
        "type": "choice",
        "stem": "변액보험 특별계정 자산의 평가·결산 방식으로 옳은 것은?",
        "options": ["매일 평가하고 매일 결산한다", "매월 평가하고 매월 결산한다",
                    "만기 때 한 번만 평가한다", "평가 없이 원금을 보장한다"],
        "answer": 0,
        "explain": "특별계정 자산은 **매일 평가·매일 결산**합니다. 운용실적이 매일 반영돼 기준가격이 매일 바뀝니다.",
    }, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def shot(page, name):
    path = OUT / ("var_ins_quiz_variant_%s.png" % name)
    page.screenshot(path=str(path))
    print("  saved", path.name)
    return path


def quiz(page):
    page.locator("[data-act=sub][data-sub=questions]").click()
    page.wait_for_timeout(250)
    page.locator("[data-act=round][data-val=r1]").click()
    page.wait_for_timeout(150)
    page.locator("[data-act=start]").click()
    page.wait_for_selector(".qcard")


def answer_first(page, correct=True):
    ans = page.evaluate("""() => {
        const raw = localStorage.getItem('var_ins_quiz_v1');
        const st = JSON.parse(raw).per.pickle.session;
        const q = st.questions[st.i];
        return {ans: q.ans, n: q.opts.length};
    }""")
    k = ans["ans"] if correct else (0 if ans["ans"] != 0 else 1)
    page.locator(".opt").nth(k).click()
    page.wait_for_timeout(250)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    port = free_port()
    srv = start(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()

            # --- 390: 버튼 → 스피너 → 삽입된 변형 ---
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            pg = ctx.new_page()
            pg.route("**/generativelanguage.googleapis.com/**", mock_variant)
            pg.goto(base, wait_until="networkidle")
            pg.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            pg.reload(wait_until="networkidle")
            pg.wait_for_selector(".tab")
            quiz(pg)
            answer_first(pg, correct=True)
            shot(pg, "btn")                       # 필수: 다음 문항 옆 AI 변형 버튼

            # 스피너 (응답을 붙잡아 두고)
            pg.evaluate("() => { window.fetch = function () { return new Promise(function () {}); }; }")
            pg.locator("[data-act=ai-same]").click()
            pg.wait_for_selector(".qload")
            pg.wait_for_timeout(150)
            shot(pg, "loading")
            pg.reload(wait_until="networkidle")
            pg.wait_for_selector(".tab")

            # 다시: 실제 생성 → 삽입된 변형 문항
            pg.route("**/generativelanguage.googleapis.com/**", mock_variant)
            quiz(pg)
            answer_first(pg, correct=True)
            pg.locator("[data-act=ai-same]").click()
            pg.wait_for_selector(".qstem", timeout=15000)
            pg.wait_for_timeout(400)
            shot(pg, "inserted")
            pg.locator(".qmeta").scroll_into_view_if_needed()
            pg.wait_for_timeout(150)
            shot(pg, "inserted_top")

            # 변형 문항을 틀렸을 때 — 해설 + 오답노트 연결
            answer_first(pg, correct=False)
            shot(pg, "wrong")
            ctx.close()

            # --- 344 (폴드6 접은 화면 실측 폭) ---
            ctx = b.new_context(viewport={"width": 344, "height": 800}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            pg2 = ctx.new_page()
            pg2.route("**/generativelanguage.googleapis.com/**", mock_variant)
            pg2.goto(base, wait_until="networkidle")
            pg2.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            pg2.reload(wait_until="networkidle")
            pg2.wait_for_selector(".tab")
            quiz(pg2)
            answer_first(pg2, correct=True)
            pg2.locator("[data-act=next]").click()
            pg2.wait_for_timeout(250)
            answer_first(pg2, correct=True)
            shot(pg2, "fold344")
            ctx.close()

            # --- 720 (폴드6 펼친 화면) ---
            ctx = b.new_context(viewport={"width": 720, "height": 900}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            pg3 = ctx.new_page()
            pg3.route("**/generativelanguage.googleapis.com/**", mock_variant)
            pg3.goto(base, wait_until="networkidle")
            pg3.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            pg3.reload(wait_until="networkidle")
            pg3.wait_for_selector(".tab")
            quiz(pg3)
            answer_first(pg3, correct=True)
            pg3.locator("[data-act=next]").click()
            pg3.wait_for_timeout(250)
            answer_first(pg3, correct=True)
            shot(pg3, "tablet720")
            ctx.close()

            # --- 키 없음 → 키 설정 시트 ---
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            pg4 = ctx.new_page()
            pg4.goto(base, wait_until="networkidle")
            pg4.evaluate("() => localStorage.removeItem('nh_risk_quiz_gemini_key_v1')")
            pg4.reload(wait_until="networkidle")
            pg4.wait_for_selector(".tab")
            quiz(pg4)
            answer_first(pg4, correct=True)
            pg4.locator("[data-act=ai-same]").click()
            pg4.wait_for_selector(".sheet")
            pg4.wait_for_timeout(300)
            shot(pg4, "keysheet")
            ctx.close()

            b.close()
    finally:
        srv.terminate()


if __name__ == "__main__":
    main()
