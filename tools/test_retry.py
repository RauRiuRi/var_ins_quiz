#!/usr/bin/env python3
"""오답 AI 변형 재출제 검증 — 로컬 HTTP 서버 + Playwright(모의 Gemini).

검증 항목
1) 키 없음: 틀린 문제가 3~4문제 뒤 '🔀 오답 재출제'(보기 순서만 바꾼 같은 문제)로 다시 나온다.
2) 키 있음: 3~4문제 뒤 '🤖 AI 변형' 문제로 다시 나오고, 생성 요청이 Gemini로 나간다.
3) AI 변형을 틀리면 오답 보관함(p.aiBank)에 남고 오답노트에서 다시 볼 수 있다.
4) 설정을 끄면 다시 내장 방식(🔀)으로 돌아간다.
5) 세션 문항 수(계획 문항수)는 재출제가 끼어도 그대로다.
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
FAIL = []
KEY = "AIzaSyTESTKEY_for_local_test_1234567890"


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name + ((" — " + str(extra)) if extra else ""))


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


CALLS = {"n": 0}


def variant_json():
    CALLS["n"] += 1
    n = CALLS["n"]
    return json.dumps({
        "type": "choice",
        "stem": "모의 AI 변형 %d — 변액보험 특별계정의 자산 평가·결산 방식으로 옳은 것은?" % n,
        "options": ["매일 평가하고 매일 결산한다", "매월 평가하고 매월 결산한다",
                    "만기 때 한 번만 평가한다", "평가하지 않고 원금을 보장한다"],
        "answer": 0,
        "explain": "모의 해설 %d — 특별계정은 매일 평가·매일 결산합니다." % n,
    }, ensure_ascii=False)


def mock_gemini(route):
    payload = {"candidates": [{"content": {"parts": [{"text": variant_json()}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def sess(page):
    return page.evaluate("""() => {
        const raw = localStorage.getItem('var_ins_quiz_v1');
        if (!raw) return null;
        const s = JSON.parse(raw);
        const p = s.per && s.per.pickle;
        if (!p || !p.session) return null;
        const st = p.session;
        return { i: st.i, n: st.questions.length, plan: st.planLen,
                 q: st.questions[st.i], retry: (st.retry || []).map(e => e.after),
                 bank: Object.keys(p.aiBank || {}).length };
    }""")


def answer(page, correct=True):
    st = sess(page)
    if not st:
        return None
    q = st["q"]
    k = q["ans"] if correct else (0 if q["ans"] != 0 else 1)
    page.locator(".opt").nth(k).click()
    page.wait_for_timeout(120)
    return q


def meta(page):
    return page.locator(".qmeta").inner_text().replace("\n", " ")


def open_set(page):
    page.locator("[data-act=sub][data-sub=questions]").click()
    page.wait_for_timeout(200)
    page.locator("[data-act=round][data-val=r1]").click()
    page.wait_for_timeout(150)
    page.locator("[data-act=area][data-val=제4장]").click()
    page.wait_for_timeout(150)
    page.locator("[data-act=start]").click()
    page.wait_for_selector(".qcard")


def run_case(page, label, want_badge, expect_ai):
    """Q1을 일부러 틀리고, 다음 문제들을 맞히며 3~4문제 뒤 재출제를 찾는다."""
    open_set(page)
    st0 = sess(page)
    plan0 = st0["plan"]
    answer(page, correct=False)
    check(label + " · 오답 피드백 안내", "다시 나와요" in page.locator(".fback .fb").inner_text(),
          page.locator(".fback .fb").inner_text()[-40:])
    found_at = None
    for step in range(1, 6):
        if step > 1:
            answer(page, correct=True)
        page.locator("[data-act=next]").click()
        try:
            page.wait_for_selector(".qmeta", timeout=8000)
        except Exception:
            pass
        page.wait_for_timeout(120)
        txt = meta(page)
        if want_badge in txt:
            found_at = step
            break
    check(label + " · 3~4문제 뒤 재출제(%s)" % want_badge, found_at in (3, 4), found_at)
    st = sess(page)
    check(label + " · 계획 문항수 유지", st and st["n"] == plan0, (st or {}).get("n"))
    if expect_ai and found_at:
        check(label + " · AI 변형 발문", "모의 AI 변형" in page.locator(".qstem").inner_text(),
              page.locator(".qstem").inner_text()[:40])
    return found_at


def main():
    port = free_port()
    srv = start_server(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            # ---------- 1) 키 없음 ----------
            print("\n[1] 키 없이 — 내장 재출제")
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            page.evaluate("() => localStorage.removeItem('nh_risk_quiz_gemini_key_v1')")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            check("오답 재출제 설정 줄", page.locator(".retryrow").count() == 1)
            check("키 없음 표시", "설정" in page.locator(".retryrow .state").inner_text(),
                  page.locator(".retryrow .state").inner_text())
            found = run_case(page, "[키없음]", "오답 재출제", False)
            check("[키없음] Gemini 호출 없음", CALLS["n"] == 0, CALLS["n"])
            check("[키없음] 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 2) 키 있음 ----------
            print("\n[2] 키 등록 — AI 변형 재출제")
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**", mock_gemini)
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            check("키 등록 후 ON 표시", "ON" in page.locator(".retryrow .state").inner_text(),
                  page.locator(".retryrow .state").inner_text())
            before = CALLS["n"]
            found = run_case(page, "[키있음]", "AI 변형", True)
            check("[키있음] Gemini 변형 요청 발생", CALLS["n"] > before, CALLS["n"] - before)

            # AI 변형을 일부러 틀려 오답노트 보관 확인
            if found:
                answer(page, correct=False)
                st = sess(page)
                check("[키있음] AI 변형 오답 보관(p.aiBank)", st and st["bank"] == 1, (st or {}).get("bank"))
                page.locator("[data-act=quiz-close]").click()
                page.wait_for_timeout(300)
                page.locator("[data-act=wrong]").click()
                page.wait_for_timeout(250)
                wtext = page.locator("#app").inner_text()
                check("[키있음] 오답노트에 AI 변형 표시", "AI 변형" in wtext, wtext[:80].replace("\n", " "))
                expbtn = page.locator("[data-act=wrong-exp]")
                check("[키있음] 오답노트 AI 변형 해설 버튼", expbtn.count() >= 1, expbtn.count())
                if expbtn.count():
                    expbtn.first.click()
                    page.wait_for_timeout(200)
                    check("[키있음] 오답노트 해설 펼침", page.locator(".wexp").count() >= 1)
                    check("[키있음] 해설 내용", "모의 해설" in page.locator(".wexp").first.inner_text())
                wstart = page.locator("[data-act=wrong-start]")
                check("[키있음] 오답 복습에 AI 변형 포함", wstart.count() == 1 and "2문항" in wstart.inner_text(),
                      wstart.inner_text() if wstart.count() else "")
                page.locator("[data-act=back]").click()
                page.wait_for_timeout(250)

            # ---------- 3) 설정 끄기 ----------
            print("\n[3] 설정을 끄면 내장 재출제")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            page.locator("[data-act=retry-cfg]").click()
            page.wait_for_timeout(300)
            check("시트에 설정 스위치", page.locator(".tgl").count() == 1)
            check("스위치 켜짐", "on" in (page.locator(".tgl").get_attribute("class") or ""))
            page.locator(".tgl").click()
            page.wait_for_timeout(250)
            check("스위치 꺼짐", "on" not in (page.locator(".tgl").get_attribute("class") or ""),
                  page.locator(".tgl").get_attribute("class"))
            page.locator("[data-act=sheet-close]").last.click()
            page.wait_for_timeout(300)
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            check("설정 줄 OFF 표시", "OFF" in page.locator(".retryrow .state").inner_text(),
                  page.locator(".retryrow .state").inner_text())
            before = CALLS["n"]
            run_case(page, "[설정끔]", "오답 재출제", False)
            check("[설정끔] Gemini 호출 없음", CALLS["n"] == before, CALLS["n"] - before)
            check("[키있음] 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 4) Gemini 오류 — 내장 재출제 폴백 ----------
            print("\n[4] Gemini 오류 — 보기만 바꿔 다시")
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**",
                       lambda r: r.fulfill(status=429, content_type="application/json",
                                           body=json.dumps({"error": {"message": "quota"}})))
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            run_case(page, "[AI오류]", "오답 재출제", False)
            check("[AI오류] 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            browser.close()
    finally:
        srv.terminate()

    print("\n" + ("실패 %d건" % len(FAIL) if FAIL else "전체 통과"))
    for f in FAIL:
        print(" - " + f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
