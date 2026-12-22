#!/usr/bin/env python3
"""피클 탭 3회차 40문항(v1.8) 통합 검증 — 로컬 HTTP 서버 + Playwright(390×844).
1) 기존 1·2회차 localStorage 기록을 심어 두고 열어도 그대로 유지 + 3회차 칩 등장
2) 3회차 선택 시 40문항, 파트별 10·7·16·6·1(합계 40), 파트별 풀기 시작 문항수 일치
3) 3회차 즉시 채점: 정답 피드백·해설(암산 팁)·'AI 변형' 버튼 → 모의 Gemini로 변형 삽입
4) 3회차 해설집 40문항·검색, 실전 모의고사 40문항·채점 결과 파트 5개
5) 390×844 레이아웃 가로 넘침 없음, 콘솔/페이지 오류 0건
증빙 스크린샷: downloads/study/var_ins_quiz_r3_verify.png 등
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
FAIL = []
KEY = "AIzaSyTESTKEY_for_local_test_1234567890"
CALLS = {"n": 0}


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name + ((" — " + str(extra)) if extra else ""))


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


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


def variant_json(route):
    CALLS["n"] += 1
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
        "type": "choice",
        "stem": "모의 AI 변형 %d — 정기적금 이자 계산으로 옳은 것은?" % CALLS["n"],
        "options": ["매월 불입액에 불입 기간만큼 단리 이자를 준다", "모든 불입액에 12개월 이자를 준다",
                    "이자를 전혀 주지 않는다", "원금의 두 배를 만기에 준다"],
        "answer": 0,
        "explain": "모의 해설 %d — 정기적금은 회차별 불입 기간만큼 단리 이자를 계산합니다." % CALLS["n"],
    }, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def sess(page, aid="pickle"):
    return page.evaluate("""(aid) => {
        const raw = localStorage.getItem('var_ins_quiz_v1');
        if (!raw) return null;
        const s = JSON.parse(raw);
        const p = s.per && s.per[aid];
        if (!p || !p.session) return null;
        const st = p.session;
        return { i: st.i, n: st.questions.length, plan: st.planLen,
                 q: st.questions[st.i], next: st.questions[st.i + 1] || null,
                 ids: st.questions.map(q => q.id), title: st.title,
                 answers: Object.keys(st.answers || {}).length };
    }""", aid)


def shot(page, name, full=False):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / ("var_ins_quiz_r3_%s.png" % name)
    page.screenshot(path=str(path), full_page=full)
    print("  saved", path)


def no_overflow(page):
    return page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


def main():
    port = free_port(); srv = start_server(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.on("dialog", lambda d: d.accept())
            page.route("**/generativelanguage.googleapis.com/**", variant_json)

            # --- 기존 사용자 기록(1·2회차 진행도) 심기 ---
            page.goto(base, wait_until="networkidle")
            legacy = {
                "v": 2, "aid": "pickle", "sub": {"pickle": "questions"}, "model": "m",
                "settings": {"aiWrong": True},
                "per": {"pickle": {
                    "prog": {"vb-1": {"ok": True, "ts": 1, "n": 1},
                             "vb-41": {"ok": False, "ts": 2, "n": 1},
                             "vb-42": {"ok": True, "ts": 3, "n": 2}},
                    "wrong": {"vb-41": {"n": 1, "ts": 2}},
                    "history": [{"title": "2회차 · 40문항", "score": 62, "correct": 25, "total": 40, "ts": 1000}],
                    "aiBank": {},
                    "ui": {"round": "r2", "area": "all", "mode": "instant", "exRound": "r1", "exArea": "all"},
                }},
            }
            page.evaluate("(s) => localStorage.setItem('var_ins_quiz_v1', JSON.stringify(s))", legacy)
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")

            print("\n[1] 기존 1·2회차 기록 보존 + 3회차 칩")
            check("화면 오류 0건(초기)", not errors, errors[:3])
            check("기본 문제집 · 기존 선택(r2) 유지",
                  page.locator(".setup").count() == 1
                  and "on" in (page.locator("[data-act=round][data-val=r2]").get_attribute("class") or ""),
                  page.locator("[data-act=start]").inner_text())
            check("기존 진행도(3문항) 유지",
                  page.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('var_ins_quiz_v1')).per.pickle.prog).length") == 3)
            check("기존 오답노트(1문항) 유지",
                  page.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('var_ins_quiz_v1')).per.pickle.wrong).length") == 1)
            chips = [page.locator("[data-act=round]").nth(i).inner_text().replace("\n", " ").strip()
                     for i in range(page.locator("[data-act=round]").count())]
            check("세트 칩 4개 — 1회차·2회차·3회차·전체", len(chips) == 4, chips)
            check("3회차 칩 40문항", chips[2].startswith("3회차") and "40문항" in chips[2], chips[2])
            check("전체 칩 120문항", chips[3].startswith("전체") and "120문항" in chips[3], chips[3])

            print("\n[2] 3회차 선택 · 파트별 문항 수")
            page.locator("[data-act=round][data-val=r3]").click()
            page.wait_for_timeout(200)
            start_txt = page.locator("[data-act=start]").inner_text()
            check("3회차 시작 버튼 40문항", "40문항" in start_txt, start_txt)
            ach = page.locator("[data-act=area]")
            ach_txt = [ach.nth(i).inner_text().replace("\n", " ").strip() for i in range(ach.count())]
            want = {"제1장": 10, "제2장": 7, "제3장": 16, "제4장": 6, "직업윤리": 1}
            got = {}
            for t in ach_txt[1:]:
                k, v = t.split(" ")
                if k == "직업윤리":
                    got[k] = int(v.replace("문항", ""))
                else:
                    got[k] = int(v.replace("문항", ""))
            check("3회차 파트별 10·7·16·6·1", got == want, got)
            check("파트별 합계 40", sum(got.values()) == 40, sum(got.values()))
            check("390×844 설정 화면 가로 넘침 없음", no_overflow(page),
                  page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]"))
            shot(page, "verify")

            part_ok = True
            for area, n in want.items():
                page.locator("[data-act=area][data-val=%s]" % area).click()
                page.wait_for_timeout(120)
                t = page.locator("[data-act=start]").inner_text()
                if not t.startswith("%d문항" % n):
                    part_ok = False
                    print("    파트 문항수 불일치", area, n, t)
            check("파트별 풀기 시작 버튼이 10·7·16·6·1과 일치", part_ok)
            page.locator("[data-act=area][data-val=all]").click()
            page.wait_for_timeout(120)

            print("\n[3] 3회차 즉시 채점 · 해설 · AI 변형")
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st0 = sess(page)
            check("첫 문항은 vb-81", st0["q"]["id"] == "vb-81", st0["q"]["id"])
            check("진행 표시 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            check("3회차 문항 집합 vb-81~vb-120", st0["ids"] == ["vb-%d" % i for i in range(81, 121)])
            check("정기적금 발문 표시", "정기적금" in page.locator(".qstem").inner_text())
            check("보기 고르기 전 AI 변형 버튼 없음", page.locator("[data-act=ai-same]").count() == 0)
            ans = st0["q"]["ans"]
            page.locator(".opt").nth(ans).click()
            page.wait_for_timeout(200)
            check("정답 피드백", "정답이에요" in page.locator(".fback .fh").inner_text(),
                  page.locator(".fback .fh").inner_text())
            fb = page.locator(".fback .fb").inner_text()
            check("해설에 1,239만원·암산 팁", "1,239만원" in fb and "암산 팁" in fb, fb[:80].replace("\n", " "))
            vbtn = page.locator("[data-act=ai-same]")
            check("채점 뒤 AI 변형 버튼 표시", vbtn.count() == 1 and "AI 변형" in vbtn.inner_text(),
                  vbtn.inner_text().replace("\n", " ") if vbtn.count() else "")
            check("390×844 즉시 채점 화면 가로 넘침 없음", no_overflow(page),
                  page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]"))
            shot(page, "quiz")
            before = CALLS["n"]
            next_stem = st0["next"]["stem"]
            vbtn.click()
            page.wait_for_selector(".qcard .qmeta .badge.ac", timeout=10000)
            page.wait_for_timeout(250)
            st1 = sess(page)
            check("AI 변형 Gemini 호출 1회", CALLS["n"] == before + 1, CALLS["n"] - before)
            check("AI 변형이 바로 다음 자리에 삽입", st1["i"] == 1 and st1["q"].get("ai") is True,
                  (st1["i"], st1["q"].get("ai")))
            check("진행 표시 2 / 41", "2 / 41" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            check("원래 2번째 문항은 뒤로 밀림", st1["next"] and st1["next"]["stem"] == next_stem)
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            print("\n[4] 3회차 해설집 · 실전 모의고사")
            page.locator("[data-act=sub][data-sub=explain]").click()
            page.wait_for_timeout(250)
            exr = page.locator("[data-act=ex-round]")
            ex_txt = [exr.nth(i).inner_text().replace("\n", " ").strip() for i in range(exr.count())]
            check("해설집 세트 칩 4개(1·2·3회차·전체)", len(ex_txt) == 4 and ex_txt[-1].startswith("전체"), ex_txt)
            page.locator("[data-act=ex-round][data-val=r3]").click()
            page.wait_for_timeout(250)
            check("3회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(200)
            check("3회차 첫 해설 펼침·암산 팁", "암산 팁" in page.locator(".ex").first.inner_text())
            page.locator("#exSearch").fill("정기적금")
            page.wait_for_timeout(250)
            shown = page.locator(".exlist .ex:visible").count()
            check("3회차 해설 검색(정기적금)", 0 < shown < 40, shown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(150)
            shot(page, "explain")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            page.locator("[data-act=round][data-val=r3]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            check("3회차 모의고사 시작 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            # 40문항 모두 정답으로 빠르게 풀기
            for i in range(40):
                a = page.evaluate("""() => {
                    const raw = localStorage.getItem('var_ins_quiz_v1');
                    const st = JSON.parse(raw).per.pickle.session;
                    return st.questions[st.i].ans;
                }""")
                page.locator(".opt").nth(a).click()
                page.wait_for_timeout(12)
                if i < 39:
                    page.locator("[data-act=next]").click()
                    page.wait_for_timeout(12)
                else:
                    page.locator("[data-act=submit]").click()
            page.wait_for_selector(".score-ring", timeout=10000)
            page.wait_for_timeout(300)
            score = page.locator(".score-ring .sv b").inner_text()
            check("3회차 모의고사 100점 채점", score == "100", score)
            check("파트별 성적 5개", page.locator(".parts .prow").count() == 5,
                  page.locator(".parts .prow").count())
            check("390×844 결과 화면 가로 넘침 없음", no_overflow(page),
                  page.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]"))
            shot(page, "result")
            check("전체 화면 콘솔·페이지 오류 0건", not errors, errors[:5])
            ctx.close()
            b.close()
    finally:
        srv.terminate()
    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
