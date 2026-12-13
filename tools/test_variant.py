#!/usr/bin/env python3
"""🤖 'AI 변형' 버튼 검증 — 로컬 HTTP 서버 + Playwright(모의 Gemini).

검증 항목
1) 버튼 표시 조건: 즉시 채점에서 보기를 고르기 전에는 없고, 채점·해설이 뜨면 '다음 문항' 옆에 나온다.
2) 누르면 스피너('AI가 같은 유형의 변형 문제를 만드는 중이에요') → 생성된 변형이 바로 다음 자리에
   삽입되고 그 문항으로 이동한다. 진행 표시는 N / M(계획+1)로 이어지고 원래 다음 문항은 뒤로 밀린다.
3) AI 변형을 풀어 틀리면 해설·오답노트(p.aiBank)에 남고, 복습 목록에도 들어간다.
4) Gemini 오류(429)면 안내 토스트 후 같은 문항에 그대로 머문다.
5) 키가 없으면 조용한 폴백 대신 키 설정 시트로 안내하고, 키를 저장하면 누르던 변형을 이어서 만든다.
6) 레이아웃: 390·360·344·320 모바일과 720 태블릿에서 3버튼이 한 줄에, 화면 밖으로 넘치지 않는다.
7) 기존 오답 재출제(SESS.retry)와 함께 써도 문항 수·순서가 깨지지 않는다.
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
CALLS = {"n": 0}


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


def variant_json(delay_ms=0):
    def handle(route):
        if delay_ms:
            time.sleep(delay_ms / 1000.0)
        CALLS["n"] += 1
        n = CALLS["n"]
        payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
            "type": "choice",
            "stem": "모의 AI 변형 %d — 변액보험 특별계정 자산의 평가·결산 방식으로 옳은 것은?" % n,
            "options": ["매일 평가하고 매일 결산한다", "매월 평가하고 매월 결산한다",
                        "만기 때 한 번만 평가한다", "평가 없이 원금을 보장한다"],
            "answer": 0,
            "explain": "모의 해설 %d — 특별계정 자산은 매일 평가·매일 결산합니다." % n,
        }, ensure_ascii=False)}]}}]}
        route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))
    return handle


def sess(page, aid="pickle"):
    return page.evaluate("""(aid) => {
        const raw = localStorage.getItem('var_ins_quiz_v1');
        if (!raw) return null;
        const s = JSON.parse(raw);
        const p = s.per && s.per[aid];
        if (!p || !p.session) return null;
        const st = p.session;
        return { i: st.i, n: st.questions.length, plan: st.planLen, maxI: st.maxI,
                 q: st.questions[st.i], next: st.questions[st.i + 1] || null,
                 ids: st.questions.map(q => q.id), ai: st.questions.filter(q => q.ai).length,
                 retry: (st.retry || []).length, bank: Object.keys(p.aiBank || {}).length,
                 answers: Object.keys(st.answers || {}).length };
    }""", aid)


def wait_quiz_text(page, sel, timeout=8000):
    """스피너처럼 곧 사라지는 요소의 글자를 바로 잡는다(폴링)."""
    end = time.time() + timeout
    while time.time() < end:
        txt = page.evaluate("(sel) => { const e = document.querySelector(sel); return e ? e.innerText : ''; }", sel)
        if txt:
            return txt
        page.wait_for_timeout(80)
    return ""


def wait_sess(page, pred, timeout=20000):
    end = time.time() + timeout
    st = None
    while time.time() < end:
        st = sess(page)
        if st and pred(st):
            return st
        page.wait_for_timeout(150)
    return st


def progress(page):
    return page.locator(".qt span").inner_text()


def answer(page, correct=None):
    st = sess(page)
    q = st["q"]
    if correct is None:
        k = q["ans"]
    elif correct:
        k = q["ans"]
    else:
        k = 0 if q["ans"] != 0 else 1
    page.locator(".opt").nth(k).click()
    page.wait_for_timeout(150)


def open_set(page, area=None):
    page.locator("[data-act=sub][data-sub=questions]").click()
    page.wait_for_timeout(220)
    page.locator("[data-act=round][data-val=r1]").click()
    page.wait_for_timeout(150)
    if area:
        page.locator("[data-act=area][data-val=%s]" % area).click()
        page.wait_for_timeout(150)
    page.locator("[data-act=start]").click()
    page.wait_for_selector(".qcard")


def foot_boxes(page):
    return page.evaluate("""() => {
        const out = [];
        document.querySelectorAll('.qfoot .row > button').forEach(b => {
            const r = b.getBoundingClientRect();
            out.push({act: b.getAttribute('data-act'), x: Math.round(r.x), y: Math.round(r.y),
                      w: Math.round(r.width), right: Math.round(r.right), h: Math.round(r.height),
                      label: b.innerText.replace(/\\s+/g, ' ').trim()});
        });
        return {btns: out, vw: window.innerWidth, sw: document.documentElement.scrollWidth};
    }""")


def main():
    port = free_port()
    srv = start_server(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()

            # ---------- 1) 표시 조건 · 생성 · 삽입 ----------
            print("\n[1] 버튼 표시 → 생성 → 다음 자리 삽입")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**", variant_json(0))
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            open_set(page)

            st0 = sess(page)
            check("보기 고르기 전 AI 변형 버튼 없음", page.locator("[data-act=ai-same]").count() == 0)
            answer(page, correct=True)
            btn = page.locator("[data-act=ai-same]")
            check("채점 뒤 AI 변형 버튼 표시", btn.count() == 1, btn.count())
            check("버튼 라벨", "AI 변형" in btn.inner_text(), btn.inner_text().replace("\n", " "))
            check("AI 변형 버튼이 다음 문항 왼쪽", page.evaluate("""() => {
                const v = document.querySelector('[data-act=ai-same]').getBoundingClientRect();
                const n = document.querySelector('[data-act=next]').getBoundingClientRect();
                return v.right <= n.left + 1;
            }"""))
            before_calls = CALLS["n"]
            next_stem = st0["next"]["stem"]
            page.locator("[data-act=ai-same]").click()
            st1 = wait_sess(page, lambda s: s["i"] == st0["i"] + 1 and s["q"].get("ai") is True)
            page.wait_for_timeout(200)
            check("Gemini 호출 1회", CALLS["n"] == before_calls + 1, CALLS["n"] - before_calls)
            check("바로 다음 자리로 이동", st1["i"] == st0["i"] + 1, (st0["i"], st1["i"]))
            check("삽입 문항이 AI 변형", st1["q"]["ai"] is True and "모의 AI 변형" in st1["q"]["stem"],
                  st1["q"]["stem"][:30])
            check("진행 표시 M+1", progress(page).startswith("%d / %d" % (st1["i"] + 1, st0["n"] + 1)), progress(page))
            check("계획 문항수 +1", st1["plan"] == st0["plan"] + 1, (st0["plan"], st1["plan"]))
            check("원래 다음 문항은 뒤로 밀림", st1["next"] and st1["next"]["stem"] == next_stem)
            check("AI 변형 배지", "AI 변형" in page.locator(".qmeta").inner_text())
            check("삽입 문항은 아직 안 푼 상태", st1["answers"] == 1, st1["answers"])

            # ---------- 2) 변형 문항 풀이 · 오답노트 ----------
            print("\n[2] 변형 문항 풀이 → 해설·오답노트")
            answer(page, correct=False)
            check("채점·해설 표시", page.locator(".fback").count() == 1)
            fb = page.locator(".fback .fb").inner_text()
            check("해설 본문", "모의 해설" in fb, fb[:40].replace("\n", " "))
            check("오답 안내", "한 번 더" in fb, fb[-30:].replace("\n", " "))
            st2 = sess(page)
            check("AI 변형 오답 보관", st2["bank"] == 1, st2["bank"])
            check("오답 재출제 대기", st2["retry"] == 1, st2["retry"])
            check("변형 푼 뒤 다음 문항 버튼", page.locator("[data-act=next]").inner_text().startswith("다음 문항"))
            page.locator("[data-act=next]").click()
            page.wait_for_timeout(300)
            st3 = sess(page)
            check("다음은 원래 2번째 문항", st3["i"] == 2 and st3["q"]["stem"] == next_stem, st3["q"]["stem"][:25])
            check("AI 변형 버튼은 새 문항에서 숨김", page.locator("[data-act=ai-same]").count() == 0)

            # ---------- 1b) 스피너 화면 (응답을 붙잡아 두고 확인) ----------
            print("\n[1b] 생성 중 스피너 화면")
            ctx2 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            p2 = ctx2.new_page()
            p2.goto(base, wait_until="networkidle")
            p2.evaluate("() => localStorage.setItem('nh_risk_quiz_gemini_key_v1', 'AIzaSyTESTKEY_for_local_test_1234567890')")
            p2.reload(wait_until="networkidle")
            p2.wait_for_selector(".tabs .tab")
            open_set(p2)
            answer(p2, correct=True)
            st0b = sess(p2)
            p2.evaluate("() => { window.fetch = function () { return new Promise(function () {}); }; }")
            p2.locator("[data-act=ai-same]").click()
            p2.wait_for_selector(".qload", timeout=5000)
            load_text = p2.locator(".qload").inner_text()
            check("스피너 문구", "같은 유형의 변형 문제를 만드는 중" in load_text, load_text[:50].replace("\n", " "))
            check("스피너 안내", "같은 유형의 새 문제" in load_text, load_text[-40:].replace("\n", " "))
            check("진행 표시 N/M+1", p2.locator(".qt span").inner_text().startswith("2 / %d" % (st0b["n"] + 1)),
                  p2.locator(".qt span").inner_text())
            check("헤더에 AI 변형 표시", "AI 변형" in p2.locator(".qt span").inner_text(),
                  p2.locator(".qt span").inner_text())
            check("스피너 동안 세션은 생성 중", sess(p2)["n"] == st0b["n"])
            ctx2.close()

            # ---------- 3) 모의고사에는 없음 ----------
            print("\n[3] 모의고사 모드")
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            page.locator(".opt").first.click()
            page.wait_for_timeout(150)
            check("모의고사에는 AI 변형 버튼 없음", page.locator("[data-act=ai-same]").count() == 0)
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(300)
            check("1~3 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 4) 마지막 문항에서 눌러도 이어짐 ----------
            print("\n[4] 마지막 문항에서 AI 변형")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**", variant_json(0))
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            open_set(page, area="직업윤리")     # 1문항짜리 파트
            st0 = sess(page)
            check("직업윤리 1문항 세트", st0["n"] == 1, st0["n"])
            answer(page, correct=True)
            check("마지막 문항 버튼은 결과 보기", "결과 보기" in page.locator("[data-act=next]").inner_text(),
                  page.locator("[data-act=next]").inner_text())
            page.locator("[data-act=ai-same]").click()
            page.wait_for_selector(".qstem", timeout=15000)
            page.wait_for_timeout(200)
            st1 = sess(page)
            check("끝에 덧붙여 2문항", st1["n"] == 2 and st1["i"] == 1, (st1["n"], st1["i"]))
            check("덧붙인 문항이 마지막 → 결과 보기", "결과 보기" in page.locator("[data-act=next]").inner_text(),
                  page.locator("[data-act=next]").inner_text())
            check("4 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 5) 키 없음 → 키 설정 시트 → 이어서 생성 ----------
            print("\n[5] 키 없음 → 키 설정 시트")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**", variant_json(400))
            page.goto(base, wait_until="networkidle")
            page.evaluate("() => localStorage.removeItem('nh_risk_quiz_gemini_key_v1')")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            open_set(page)
            answer(page, correct=True)
            before = CALLS["n"]
            page.locator("[data-act=ai-same]").click()
            page.wait_for_selector(".sheet", timeout=5000)
            sheet = page.locator(".sheet").inner_text()
            check("키 설정 시트가 열림", "Gemini 키 설정" in sheet, sheet[:40].replace("\n", " "))
            check("AI 새 40문항 화면으로 새지 않음", "새 40문항" not in sheet.split("\n")[1], sheet.split("\n")[0:2])
            check("키 없음 안내 토스트", "Gemini 키" in page.locator("#toast").inner_text(),
                  page.locator("#toast").inner_text())
            page.locator("#aiKeyInput").fill(KEY)
            page.locator("[data-act=ai-save-key]").click()
            st = wait_sess(page, lambda s: s["i"] == 1 and s["q"].get("ai") is True)
            page.wait_for_timeout(200)
            check("키 저장 후 이어서 생성", bool(st) and st["q"].get("ai") is True and CALLS["n"] == before + 1,
                  (CALLS["n"] - before, st and st["i"]))
            check("시트 닫힘", page.locator(".sheet").count() == 0)
            check("생성 후 이동", st and st["i"] == 1, st and st["i"])
            check("5 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 6) 429 오류 ----------
            print("\n[6] Gemini 429 — 안내 후 제자리")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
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
            open_set(page)
            answer(page, correct=True)
            st0 = sess(page)
            page.locator("[data-act=ai-same]").click()
            page.wait_for_selector(".fback", timeout=15000)
            page.wait_for_timeout(300)
            toast = page.locator("#toast").inner_text()
            check("한도 안내 토스트", "한도" in toast, toast)
            st1 = sess(page)
            check("문항 그대로", st1["i"] == st0["i"] and st1["n"] == st0["n"], (st1["i"], st1["n"]))
            check("보기 순서 섞기 폴백 없음", st1["ai"] == 0 and st1["q"]["stem"] == st0["q"]["stem"])
            check("버튼 다시 누를 수 있음", page.locator("[data-act=ai-same]").count() == 1)
            check("6 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 7) 레이아웃 ----------
            print("\n[7] 레이아웃 — 모바일·태블릿")
            for w, h, label in [(390, 844, "390"), (360, 780, "360"), (344, 800, "344(폴드 접힘)"),
                                (320, 720, "320"), (720, 900, "720(폴드 펼침)")]:
                ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, locale="ko-KR")
                page = ctx.new_page()
                page.route("**/generativelanguage.googleapis.com/**", variant_json(0))
                page.goto(base, wait_until="networkidle")
                page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
                page.reload(wait_until="networkidle")
                page.wait_for_selector(".tabs .tab")
                open_set(page)
                answer(page, correct=True)
                check(label + " · 첫 문항에는 이전 버튼 없음",
                      page.evaluate("() => document.querySelectorAll('.qfoot .row > button').length") == 2)
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(250)
                answer(page, correct=True)
                box = foot_boxes(page)
                acts = [x["act"] for x in box["btns"]]
                check(label + " · 3버튼(이전·AI 변형·다음)", acts == ["prev", "ai-same", "next"], acts)
                ys = [x["y"] for x in box["btns"]]
                check(label + " · 한 줄 배치", max(ys) - min(ys) <= 1, ys)
                check(label + " · 화면 밖 넘침 없음", box["sw"] <= box["vw"],
                      (box["sw"], box["vw"]))
                check(label + " · 버튼 오른쪽 여백 확보",
                      box["btns"][-1]["right"] <= box["vw"] - 10, (box["btns"][-1]["right"], box["vw"]))
                heights = [x["h"] for x in box["btns"]]
                check(label + " · 높이 균일(48px)", min(heights) >= 46 and max(heights) - min(heights) <= 1, heights)
                clipped = page.evaluate("""() => {
                    const bad = [];
                    document.querySelectorAll('.qfoot .row > button').forEach(b => {
                        if (b.scrollWidth > b.clientWidth + 1) bad.push(b.innerText.trim());
                    });
                    return bad;
                }""")
                check(label + " · 글자 잘림 없음", not clipped, clipped)
                vai = [x for x in box["btns"] if x["act"] == "ai-same"]
                check(label + " · AI 변형 버튼 폭 확보", bool(vai) and vai[0]["w"] >= 60 and "AI 변형" in vai[0]["label"],
                      vai[0] if vai else None)
                ctx.close()

            # ---------- 8) 기존 오답 재출제와 함께 ----------
            print("\n[8] AI 변형 + 오답 재출제 동시 사용")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**", variant_json(0))
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            open_set(page, area="제4장")
            st0 = sess(page)
            answer(page, correct=False)                 # Q1 오답 → 재출제 대기
            page.locator("[data-act=ai-same]").click()  # 바로 AI 변형 삽입
            page.wait_for_selector(".qstem", timeout=15000)
            page.wait_for_timeout(200)
            st1 = sess(page)
            check("재출제 대기 + AI 변형 삽입 공존", st1["retry"] == 1 and st1["ai"] == 1 and st1["n"] == st0["n"] + 1,
                  (st1["retry"], st1["ai"], st1["n"]))
            answer(page, correct=True)                  # 변형 정답
            found_retry = False
            for _ in range(6):
                cur = sess(page)
                if cur and cur["retry"] == 0 and cur["ai"] >= 2:
                    found_retry = True
                    break
                if "결과" in page.locator("[data-act=next]").inner_text():
                    break
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(600)
                answer(page, correct=True)
            st2 = sess(page)
            check("이후 오답 재출제도 정상 등장", found_retry or (st2 and st2["retry"] == 0 and st2["ai"] >= 2),
                  st2 and (st2["retry"], st2["ai"], st2["i"]))
            check("재출제 뒤에도 문항 수 유지(계획+1)", st2 and st2["n"] == st0["n"] + 1, (st2 or {}).get("n"))
            check("8 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            # ---------- 9) AI 40문항 세트에서도 버튼·오답 보관 ----------
            print("\n[9] AI 세트에서 AI 변형")
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.route("**/generativelanguage.googleapis.com/**", variant_json(0))
            page.goto(base, wait_until="networkidle")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            page.evaluate("""() => {
                const raw = localStorage.getItem('var_ins_quiz_v1');
                const s = raw ? JSON.parse(raw) : { ver: 2, per: {}, settings: {} };
                s.per = s.per || {};
                s.per.pickle = s.per.pickle || {};
                s.per.pickle.session = {
                    aid: 'pickle', title: 'AI 새 40문항', mode: 'instant', source: 'ai',
                    questions: [1, 2, 3].map(i => ({ id: 'ai40-' + i, area: '제3장', type: 'choice', round: 'ai',
                        stem: 'AI 세트 문항 ' + i + ' — 변액보험 운용 방식으로 옳은 것은?',
                        opts: ['매일 평가한다', '매월 평가한다', '만기 평가한다', '평가 안 한다'],
                        ans: 0, exp: 'AI 세트 해설 ' + i + ' — 매일 평가합니다.' })),
                    i: 0, answers: {}, startedAt: Date.now(), limitSec: 0, submitted: false,
                    retry: [], planLen: 3, maxI: 0, loading: false, tok: 0
                };
                localStorage.setItem('var_ins_quiz_v1', JSON.stringify(s));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tab")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=resume]").click()
            page.wait_for_selector(".qcard")
            check("AI 세트 진입", "AI 생성" in page.locator(".qmeta").inner_text())
            answer(page, correct=True)
            check("AI 세트에도 AI 변형 버튼", page.locator("[data-act=ai-same]").count() == 1)
            page.locator("[data-act=ai-same]").click()
            st = wait_sess(page, lambda s: s["i"] == 1 and s["q"].get("ai") is True)
            check("AI 세트에도 삽입·이동", bool(st), st and st["i"])
            answer(page, correct=False)
            st2 = sess(page)
            check("AI 세트 변형 오답도 오답노트에 보관", st2["bank"] == 1, st2["bank"])
            check("9 화면 오류 없음", not errors, errors[:3])
            ctx.close()

            b.close()
    finally:
        srv.terminate()

    print("\n" + ("실패 %d건" % len(FAIL) if FAIL else "전체 통과"))
    for f in FAIL:
        print(" - " + f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
