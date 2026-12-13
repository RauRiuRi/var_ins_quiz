#!/usr/bin/env python3
"""오답 AI 변형 재출제 화면 캡처 (docs/보고용) — downloads/study/ 에 저장."""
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


def start_server(port):
    p = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                         cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/index.html" % port, timeout=0.5)
            return p
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


def variant_route(delay_ms=0):
    def handle(route):
        if delay_ms:
            time.sleep(delay_ms / 1000.0)
        payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
            "type": "choice",
            "stem": "변액보험 특별계정의 자산 평가·결산 방식으로 옳은 것은?",
            "options": ["매일 평가하고 매일 결산한다", "매월 평가하고 매월 결산한다",
                        "만기 때 한 번만 평가한다", "평가 없이 원금을 보장한다"],
            "answer": 0,
            "explain": "특별계정은 매일 평가·매일 결산합니다. 운용실적이 매일 반영되어 기준가격이 매일 바뀝니다.",
        }, ensure_ascii=False)}]}}]}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))
    return handle


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    port = free_port()
    srv = start_server(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            page.route("**/generativelanguage.googleapis.com/**", variant_route(2500))
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")

            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(300)
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=area][data-val=제4장]").click()
            page.wait_for_timeout(200)
            page.screenshot(path=str(OUT / "var_ins_quiz_retry_1_setting.png"), full_page=True)

            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st = page.evaluate("() => { const s = JSON.parse(localStorage.getItem('var_ins_quiz_v1')).per.pickle.session; return s.questions[s.i]; }")
            page.locator(".opt").nth(0 if st["ans"] != 0 else 1).click()
            page.wait_for_timeout(250)
            page.screenshot(path=str(OUT / "var_ins_quiz_retry_2_feedback.png"))

            # 3문제 뒤 AI 변형 (2문제는 맞히고 넘어간다)
            for _ in range(2):
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(250)
                q = page.evaluate("() => { const s = JSON.parse(localStorage.getItem('var_ins_quiz_v1')).per.pickle.session; return s.questions[s.i]; }")
                page.locator(".opt").nth(q["ans"]).click()
                page.wait_for_timeout(200)
            page.locator("[data-act=next]").click()
            page.wait_for_timeout(900)
            page.screenshot(path=str(OUT / "var_ins_quiz_retry_3_loading.png"))
            page.wait_for_selector(".qstem", timeout=10000)
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / "var_ins_quiz_retry_4_ai_variant.png"))

            q = page.evaluate("() => { const s = JSON.parse(localStorage.getItem('var_ins_quiz_v1')).per.pickle.session; return s.questions[s.i]; }")
            page.locator(".opt").nth(0 if q["ans"] != 0 else 1).click()
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / "var_ins_quiz_retry_5_ai_wrong.png"))

            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(300)
            page.locator("[data-act=wrong]").click()
            page.wait_for_timeout(300)
            page.locator("[data-act=wrong-exp]").first.click()
            page.wait_for_timeout(250)
            page.screenshot(path=str(OUT / "var_ins_quiz_retry_6_wrongnote.png"), full_page=True)
            b.close()
    finally:
        srv.terminate()
    print("saved:", sorted(p.name for p in OUT.glob("var_ins_quiz_retry_*.png")))


if __name__ == "__main__":
    main()
