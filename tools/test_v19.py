#!/usr/bin/env python3
"""v1.9 통합 검증 — 로컬 HTTP 서버 + Playwright(390×844).

- 탭 바: 피클 · 모모 · 클릭 · 버드 · 하크 · Cue (뮤즈/부이 0건, 부이→모모/뮤즈→버드 localStorage 이관)
- 모모·버드: 요약본(6장/7장) · 문제집(1회차·2회차·전체, 과목별/장별 UI 없음) · 해설집 · 채점 · AI 변형 · 모의고사 100점
- 피클 3회차(120문항) 회귀: 3세트·파트별 UI 유지
- 콘솔·페이지 오류 0건, 390×844 가로 넘침 없음
증빙: downloads/study/var_ins_quiz_v19_*.png
"""
import json
import re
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


def variant_json(route):
    CALLS["n"] += 1
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
        "type": "choice",
        "stem": "모의 AI 변형 %d — 변액보험 특별계정에 대한 설명으로 옳은 것은?" % CALLS["n"],
        "options": ["운용실적이 계약자적립금에 반영된다", "원금이 항상 보장된다",
                    "운용손실은 발생하지 않는다", "보험료 전액이 투입된다"],
        "answer": 0,
        "explain": "모의 해설 %d — 특별계정의 운용실적은 계약자적립금 등에 반영됩니다." % CALLS["n"],
    }, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def no_overflow(page):
    return page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


def shot(page, name, full=False):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / ("var_ins_quiz_v19_%s.png" % name)
    page.screenshot(path=str(path), full_page=full)
    print("  saved", path)


def sess(page, aid):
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


def tab_names(page):
    return page.evaluate("""() => Array.from(document.querySelectorAll('#tabs .tab')).map(b => {
        const av = b.querySelector('.av');
        const avt = av ? av.textContent.trim() : '';
        const all = b.innerText.replace(/\\s+/g, ' ').trim();
        return { aid: b.getAttribute('data-aid'), name: all.replace(avt, '').trim(), av: avt, cls: b.className };
    })""")


def body_text(page):
    return page.evaluate("() => document.body.innerText")


def select_tab(page, aid):
    page.locator("#tabs .tab[data-aid=%s]" % aid).click()
    page.wait_for_timeout(250)


def select_sub(page, sub):
    page.locator("[data-act=sub][data-sub=%s]" % sub).click()
    page.wait_for_timeout(250)


def test_tab_data(page, aid, label, n_sum, n_sections, n_total, exp_parts, first_id, q_area_parts):
    """모모/버드 공통: 요약·문제집·해설집·즉시채점·AI 변형·모의고사."""
    print("\n[%s] 탭 '%s' 검증" % (aid, label))
    # 요약본
    select_sub(page, "summary")
    check("요약본 히어로 '%s 요약본'" % label, ("%s 요약본" % label) in page.locator(".hero h2").inner_text())
    check("요약 장 %d개" % n_sum, page.locator(".chap").count() == n_sum, page.locator(".chap").count())
    check("요약 카드 %d개 표시" % n_sections, ("%d개 핵심 카드" % n_sections) in page.locator(".hero p").inner_text(),
          page.locator(".hero p").inner_text())
    page.locator(".chap .chh").first.click()
    page.wait_for_timeout(150)
    check("첫 장 펼침", "open" in (page.locator(".chap").first.get_attribute("class") or ""))
    check("390×844 요약 화면 가로 넘침 없음", no_overflow(page))
    shot(page, "%s_summary" % aid)
    page.locator(".chap .chh").first.click()
    page.wait_for_timeout(100)

    # 문제집
    select_sub(page, "questions")
    check("문제집 제목 '%s 문제집'" % label, ("%s 문제집" % label) in page.locator(".setup h3").inner_text())
    chips = [page.locator("[data-act=round]").nth(i).inner_text().replace("\n", " ").strip()
             for i in range(page.locator("[data-act=round]").count())]
    check("세트 칩 3개 — 1회차·2회차·전체", len(chips) == 3, chips)
    check("1회차 40문항", chips[0].startswith("1회차") and "40문항" in chips[0], chips[0])
    check("2회차 40문항", chips[1].startswith("2회차") and "40문항" in chips[1], chips[1])
    check("전체 %d문항" % n_total, chips[2].startswith("전체") and ("%d문항" % n_total) in chips[2], chips[2])
    check("과목별/장별 파트 칩·파트별 라벨 없음", page.locator("[data-act=area]").count() == 0 and "파트별" not in page.locator(".setup").inner_text())
    check("390×844 문제집 화면 가로 넘침 없음", no_overflow(page))

    # 1회차 즉시 채점 + AI 변형
    page.locator("[data-act=round][data-val=r1]").click()
    page.wait_for_timeout(150)
    check("1회차 시작 버튼 40문항", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
          page.locator("[data-act=start]").inner_text())
    page.locator("[data-act=mode][data-mode=instant]").click()
    page.wait_for_timeout(100)
    page.locator("[data-act=start]").click()
    page.wait_for_selector(".qcard")
    st0 = sess(page, aid)
    check("첫 문항 %s" % first_id, st0["q"]["id"] == first_id, st0["q"]["id"])
    check("진행 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
    check("1회차 문항 집합 40개", st0["ids"] == ["%s-r1-%02d" % (aid, i) for i in range(1, 41)])
    check("보기 전 AI 변형 버튼 없음", page.locator("[data-act=ai-same]").count() == 0)
    page.locator(".opt").nth(st0["q"]["ans"]).click()
    page.wait_for_timeout(200)
    check("정답 피드백", "정답이에요" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())
    check("해설 표시", len(page.locator(".fback .fb").inner_text()) > 8)
    check("채점 뒤 AI 변형 버튼 표시", page.locator("[data-act=ai-same]").count() == 1)
    check("390×844 즉시 채점 화면 가로 넘침 없음", no_overflow(page))
    shot(page, "%s_quiz" % aid)
    before = CALLS["n"]
    next_stem = st0["next"]["stem"]
    page.locator("[data-act=ai-same]").click()
    page.wait_for_selector(".qcard .qmeta .badge.ac", timeout=10000)
    page.wait_for_timeout(250)
    st1 = sess(page, aid)
    check("AI 변형 Gemini 호출 1회", CALLS["n"] == before + 1, CALLS["n"] - before)
    check("AI 변형이 2번째 자리에 삽입", st1["i"] == 1 and st1["q"].get("ai") is True and st1["n"] == 41,
          (st1["i"], st1["q"].get("ai"), st1["n"]))
    check("진행 2 / 41", "2 / 41" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
    check("원래 2번째 문항은 뒤로 밀림", st1["next"] and st1["next"]["stem"] == next_stem)
    page.locator("[data-act=quiz-close]").click()
    page.wait_for_timeout(250)

    # 2회차 선택 확인
    select_sub(page, "questions")
    page.locator("[data-act=round][data-val=r2]").click()
    page.wait_for_timeout(150)
    check("2회차 시작 버튼 40문항", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
          page.locator("[data-act=start]").inner_text())

    # 해설집
    select_sub(page, "explain")
    exr = page.locator("[data-act=ex-round]")
    ex_txt = [exr.nth(i).inner_text().replace("\n", " ").strip() for i in range(exr.count())]
    check("해설집 세트 칩 3개 — 1회차·2회차·전체", len(ex_txt) == 3 and ex_txt[-1].startswith("전체"), ex_txt)
    check("해설집 파트 칩 없음", page.locator("[data-act=ex-area]").count() == 0)
    check("기본 1회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
    page.locator("[data-act=ex-round][data-val=r2]").click()
    page.wait_for_timeout(200)
    check("2회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
    page.locator(".ex").first.locator(".exh").click()
    page.wait_for_timeout(150)
    check("해설 펼침·정답 표시", page.locator(".ex").first.locator(".ansline").count() == 1)
    page.locator("[data-act=ex-round][data-val=all]").click()
    page.wait_for_timeout(200)
    check("전체 해설 %d문항" % n_total, page.locator(".ex").count() == n_total, page.locator(".ex").count())
    page.locator("#exSearch").fill("예금자보호")
    page.wait_for_timeout(200)
    shown = page.locator(".exlist .ex:visible").count()
    check("해설 검색(예금자보호) 0 < 결과 < %d" % n_total, 0 < shown < n_total, shown)
    page.locator("[data-act=ex-clear]").click()
    page.wait_for_timeout(150)
    check("390×844 해설집 화면 가로 넘침 없음", no_overflow(page))
    shot(page, "%s_explain" % aid)

    # 실전 모의고사 2회차 → 100점
    select_sub(page, "questions")
    page.locator("[data-act=round][data-val=r2]").click()
    page.wait_for_timeout(150)
    page.locator("[data-act=mode][data-mode=mock]").click()
    page.wait_for_timeout(120)
    page.locator("[data-act=start]").click()
    page.wait_for_selector("#timer")
    check("모의고사 2회차 시작 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
    for i in range(40):
        a = page.evaluate("""(aid) => {
            const raw = localStorage.getItem('var_ins_quiz_v1');
            const st = JSON.parse(raw).per[aid].session;
            return st.questions[st.i].ans;
        }""", aid)
        page.locator(".opt").nth(a).click()
        page.wait_for_timeout(10)
        if i < 39:
            page.locator("[data-act=next]").click()
            page.wait_for_timeout(10)
        else:
            page.locator("[data-act=submit]").click()
    page.wait_for_selector(".score-ring", timeout=10000)
    page.wait_for_timeout(250)
    score = page.locator(".score-ring .sv b").inner_text()
    check("모의고사 100점 채점", score == "100", score)
    check("파트별 성적 %d개" % q_area_parts, page.locator(".parts .prow").count() == q_area_parts,
          page.locator(".parts .prow").count())
    check("390×844 결과 화면 가로 넘침 없음", no_overflow(page))
    shot(page, "%s_result" % aid)
    page.locator("[data-act=go-main]").last.click()
    page.wait_for_timeout(250)


def main():
    port = free_port()
    srv = start_server(port)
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

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")

            print("[0] 초기 로드·탭 구성")
            check("초기 콘솔·페이지 오류 0건", not errors, errors[:3])
            tabs = tab_names(page)
            check("탭 id 순서 피클·모모·클릭·버드·하크·Cue",
                  [t["aid"] for t in tabs] == ["pickle", "momo", "click", "bird", "hack", "cue"], tabs)
            check("탭 이름 피클·모모·클릭·버드·하크·Cue",
                  [t["name"] for t in tabs] == ["피클", "모모", "클릭", "버드", "하크", "Cue"], [t["name"] for t in tabs])
            check("초성 배지 피·모·클·버·하·C",
                  [t["av"] for t in tabs] == ["피", "모", "클", "버", "하", "C"], [t["av"] for t in tabs])
            check("탭 바에 뮤즈·부이 없음", all(("뮤즈" not in t["name"] and "부이" not in t["name"]) for t in tabs))
            txt = body_text(page)
            check("화면에 '뮤즈' 0건", "뮤즈" not in txt)
            check("화면에 단독 '부이' 0건", re.search(r"(^|[^가-힣])부이([^가-힣]|$)", txt) is None)
            check("데이터 로드: pickle 120 · momo 80 · click 200 · bird 80 · hack 160 · cue 160",
                  page.evaluate("""() => {
                      const D = window.VAR_INS_DATA;
                      return [D.pickle.questions.length, D.momo.questions.length, D.click.questions.length,
                              D.bird.questions.length, D.hack.questions.length, D.cue.questions.length];
                  }""") == [120, 80, 200, 80, 160, 160])
            check("버드·모모 hideParts · 기존 탭은 미적용",
                  page.evaluate("""() => {
                      const D = window.VAR_INS_DATA;
                      return [!!D.bird.hideParts, !!D.momo.hideParts, !!D.pickle.hideParts,
                              !!D.click.hideParts, !!D.hack.hideParts, !!D.cue.hideParts];
                  }""") == [True, True, False, False, False, False])
            check("버전 태그 v1.9", "v1.9" in page.locator("footer, .foot").first.inner_text(),
                  page.locator(".foot").first.inner_text()[:60])
            check("초기 390×844 가로 넘침 없음", no_overflow(page))

            # --- 기존 사용자 기록(부이 탭 + 피클 진행도) 심고 새로고침 ---
            print("\n[1] localStorage 이관 — 부이→모모, 뮤즈→버드, 피클 유지")
            legacy = {
                "v": 2, "aid": "buyi", "sub": {"buyi": "questions", "pickle": "questions"},
                "model": "m", "settings": {"aiWrong": True},
                "per": {
                    "buyi": {"prog": {"buyi-g1-01": {"ok": True, "ts": 1, "n": 1}}, "wrong": {}, "history": []},
                    "muse": {"prog": {}, "wrong": {}, "history": []},
                    "pickle": {"prog": {"vb-1": {"ok": True, "ts": 1, "n": 1},
                                        "vb-41": {"ok": False, "ts": 2, "n": 1},
                                        "vb-42": {"ok": True, "ts": 3, "n": 2},
                                        "vb-81": {"ok": True, "ts": 4, "n": 1}},
                               "wrong": {"vb-41": {"n": 1, "ts": 2}}, "history": [],
                               "ui": {"round": "r3", "area": "all", "mode": "instant", "exRound": "r3", "exArea": "all"}},
                },
            }
            page.evaluate("(s) => localStorage.setItem('var_ins_quiz_v1', JSON.stringify(s))", legacy)
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            check("부이 탭 활성이던 사용자는 모모 탭으로 이동",
                  "tab on" in (page.locator("#tabs .tab[data-aid=momo]").get_attribute("class") or ""),
                  page.locator("#tabs .tab.on").inner_text().replace("\n", " "))
            check("모모 문제집 서브탭 유지", page.locator(".setup h3").count() == 1 and "모모 문제집" in page.locator(".setup h3").inner_text())
            st = page.evaluate("() => JSON.parse(localStorage.getItem('var_ins_quiz_v1'))")
            check("옛 per.buyi·per.muse 정리", "buyi" not in st["per"] and "muse" not in st["per"], list(st["per"]))
            check("피클 진행도·오답·3회차 선택 유지",
                  len(st["per"]["pickle"]["prog"]) == 4 and st["per"]["pickle"]["wrong"].get("vb-41")
                  and st["per"]["pickle"]["ui"]["round"] == "r3")
            check("옛 sub.buyi → sub.momo 이관", "buyi" not in st["sub"] and st["sub"].get("momo") == "questions", st["sub"])

            # --- 모모 ---
            test_tab_data(page, "momo", "모모", 6, 22, 80, 4, "momo-r1-01", 4)

            # --- 버드 ---
            select_tab(page, "bird")
            check("버드 탭 전환", "tab on" in (page.locator("#tabs .tab[data-aid=bird]").get_attribute("class") or ""))
            test_tab_data(page, "bird", "버드", 7, 21, 80, 5, "bird-r1-01", 5)

            # --- 피클 회귀 ---
            print("\n[pickle] 피클 3회차(120문항) 회귀")
            select_tab(page, "pickle")
            select_sub(page, "summary")
            check("피클 요약 히어로", "피클 요약본" in page.locator(".hero h2").inner_text())
            select_sub(page, "questions")
            check("피클 문제집 제목", "피클 문제집" in page.locator(".setup h3").inner_text())
            pchips = [page.locator("[data-act=round]").nth(i).inner_text().replace("\n", " ").strip()
                      for i in range(page.locator("[data-act=round]").count())]
            check("피클 세트 칩 4개(1·2·3회차·전체 120문항)", len(pchips) == 4 and "120문항" in pchips[3], pchips)
            check("피클 파트별 UI 유지", page.locator("[data-act=area]").count() > 1 and "파트별" in page.locator(".setup").inner_text())
            page.locator("[data-act=round][data-val=r3]").click()
            page.wait_for_timeout(150)
            check("피클 3회차 40문항", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            qids = page.evaluate("() => window.VAR_INS_DATA.pickle.questions.map(q => q.id)")
            check("피클 문항 vb-1~vb-120", qids == ["vb-%d" % i for i in range(1, 121)], (len(qids), qids[:2], qids[-2:]))
            select_sub(page, "explain")
            check("피클 해설집 파트 칩 유지", page.locator("[data-act=ex-area]").count() > 1)
            check("피클 해설집 세트 칩 4개", page.locator("[data-act=ex-round]").count() == 4)
            page.locator("[data-act=ex-round][data-val=r3]").click()
            page.wait_for_timeout(200)
            check("피클 3회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            shot(page, "pickle_explain")

            # --- 다른 탭 회귀 ---
            print("\n[others] 클릭·하크·Cue 회귀")
            for aid, label, chip_n, total in [("click", "클릭", 11, 200), ("hack", "하크", 11, 160), ("cue", "Cue", 11, 160)]:
                select_tab(page, aid)
                select_sub(page, "questions")
                check("%s 문제집 제목" % label, ("%s 문제집" % label) in page.locator(".setup h3").inner_text())
                n_chip = page.locator("[data-act=round]").count()
                check("%s 세트 칩 %d개·파트별 UI 유지" % (label, chip_n),
                      n_chip == chip_n and page.locator("[data-act=area]").count() > 1, n_chip)
                check("%s 전체 %d문항" % (label, total),
                      ("%d문항" % total) in page.locator("[data-act=round][data-val=all]").inner_text(),
                      page.locator("[data-act=round][data-val=all]").inner_text().replace("\n", " "))

            print("\n[final] 전체 오류·잔여 텍스트")
            select_tab(page, "momo")
            check("모모 화면 최종 가로 넘침 없음", no_overflow(page))
            check("모모 화면 '뮤즈' 0건", "뮤즈" not in body_text(page))
            check("모모 화면 단독 '부이' 0건", re.search(r"(^|[^가-힣])부이([^가-힣]|$)", body_text(page)) is None)
            select_tab(page, "bird")
            check("버드 화면 '뮤즈' 0건", "뮤즈" not in body_text(page))
            check("버드 화면 단독 '부이' 0건", re.search(r"(^|[^가-힣])부이([^가-힣]|$)", body_text(page)) is None)
            check("전체 consoles·pageerror 0건", not errors, errors[:5])
            ctx.close()
            b.close()
    finally:
        srv.terminate()
    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
