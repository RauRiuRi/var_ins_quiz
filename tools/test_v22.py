#!/usr/bin/env python3
"""v2.2 피클 탭 3·4회차 80문항 개편 통합 검증 — 로컬 HTTP 서버(또는 --url) + Playwright(390×844).

- 7탭 유지, 피클 탭만 3·4회차 80문항 (1·2회차 삭제)
- 회차 칩 3개(3회차·4회차·전체), 1회차·2회차 칩 없음, 기본 선택 3회차
- localStorage에 r1/r2가 저장돼 있던 기존 선택값 → r3 폴백
- 3회차·4회차 즉시 채점, AI 변형(모킹), 모의고사 100점, 해설집 80문항 검색
- 하단 PDF 3개(요약·3·4회차 문제지·정답해설지) · 새 PDF HTTP 200·application/pdf·실제 다운로드(12쪽·10쪽)
- 나머지 6탭 회귀, 콘솔 오류 0건, 가로 넘침 없음
- --live 면 증빙 스크린샷을 downloads/study/var_ins_quiz_v22_pickle_live.png,
  var_ins_quiz_v22_pickle_pdf_live.png 로 저장
사용: python3 tools/test_v22.py [--url https://…/var_ins_quiz/] [--live]
"""
import argparse
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "downloads" / "study"
FAIL = []
KEY = "AIzaSyTESTKEY_for_local_test_1234567890"
CALLS = {"n": 0}

TAB_IDS = ["pickle", "momo", "click", "bird", "hack", "cue", "muse"]
TAB_NAMES = ["피클", "모모", "클릭", "버드", "하크", "Cue", "뮤즈"]
TAB_AV = ["피", "모", "클", "버", "하", "C", "뮤"]
PDF_COUNTS = {"pickle": 3, "momo": 2, "click": 5, "bird": 1, "hack": 5, "cue": 9, "muse": 1}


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


def no_overflow(page):
    return page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")


def shot(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    page.screenshot(path=str(path))
    print("  saved", path)


def show_downloads(page):
    page.evaluate("""() => {
        const el = document.querySelector('#pdfDownloads');
        if (!el) return;
        const top = el.getBoundingClientRect().top + window.scrollY;
        window.scrollTo(0, Math.max(0, top - 190));
    }""")
    page.wait_for_timeout(180)


def select_tab(page, aid):
    page.locator("#tabs .tab[data-aid=%s]" % aid).scroll_into_view_if_needed()
    page.locator("#tabs .tab[data-aid=%s]" % aid).click()
    page.wait_for_timeout(220)


def select_sub(page, sub):
    page.locator("[data-act=sub][data-sub=%s]" % sub).click()
    page.wait_for_timeout(220)


def sess(page, aid):
    return page.evaluate("""(aid) => {
        const raw = localStorage.getItem('var_ins_quiz_v1');
        if (!raw) return null;
        const s = JSON.parse(raw);
        const p = s.per && s.per[aid];
        if (!p || !p.session) return null;
        const st = p.session;
        return { i: st.i, n: st.questions.length, q: st.questions[st.i],
                 ids: st.questions.map(q => q.id), title: st.title,
                 answers: Object.keys(st.answers || {}).length };
    }""", aid)


def variant_json(route):
    CALLS["n"] += 1
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({
        "type": "choice",
        "stem": "피클 AI 변형 %d — 변액보험 특별계정에 대한 설명으로 옳은 것은?" % CALLS["n"],
        "options": ["운용실적이 계약자적립금에 반영된다", "원금이 항상 보장된다",
                    "운용손실은 발생하지 않는다", "보험료 전액이 투입된다"],
        "answer": 0,
        "explain": "피클 모의 해설 %d — 특별계정의 운용실적은 계약자적립금에 반영됩니다." % CALLS["n"],
    }, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def round_chips(page, act="round"):
    loc = page.locator("[data-act=%s]" % act)
    return [loc.nth(i).inner_text().replace("\n", " ").strip() for i in range(loc.count())]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()

    srv = None
    if args.url:
        base = args.url
    else:
        port = free_port()
        srv = start_server(port)
        base = "http://127.0.0.1:%d/index.html" % port
    sfx = "_live" if args.live else "_local"

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, locale="ko-KR",
                                      accept_downloads=True)
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.on("dialog", lambda d: d.accept())
            page.route("**/generativelanguage.googleapis.com/**", variant_json)

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            page.evaluate("(k) => localStorage.setItem('nh_risk_quiz_gemini_key_v1', k)", KEY)

            print("[0] 초기 로드 · 7탭 구성 · 버전")
            tabs = page.evaluate("""() => Array.from(document.querySelectorAll('#tabs .tab')).map(b => {
                const av = b.querySelector('.av');
                const avt = av ? av.textContent.trim() : '';
                const all = b.innerText.replace(/\\s+/g, ' ').trim();
                return { aid: b.getAttribute('data-aid'), name: all.replace(avt, '').trim(), av: avt };
            })""")
            check("탭 id 순서 피클·모모·클릭·버드·하크·Cue·뮤즈",
                  [t["aid"] for t in tabs] == TAB_IDS, tabs)
            check("탭 이름 피클·모모·클릭·버드·하크·Cue·뮤즈",
                  [t["name"] for t in tabs] == TAB_NAMES, [t["name"] for t in tabs])
            check("초성 배지 피·모·클·버·하·C·뮤",
                  [t["av"] for t in tabs] == TAB_AV, [t["av"] for t in tabs])
            check("버전 태그 v2.2", "v2.2" in page.locator(".foot").last.inner_text(),
                  page.locator(".foot").last.inner_text()[-30:])
            counts = page.evaluate("""() => {
                const D = window.VAR_INS_DATA;
                return [D.pickle.questions.length, D.momo.questions.length, D.click.questions.length,
                        D.bird.questions.length, D.hack.questions.length, D.cue.questions.length,
                        D.muse.questions.length];
            }""")
            check("문항 수 피클 80 · 나머지 80·200·80·160·160·80",
                  counts == [80, 80, 200, 80, 160, 160, 80], counts)
            pr = page.evaluate("""() => {
                const p = window.VAR_INS_DATA.pickle;
                return { rounds: p.rounds.map(r => [r.id, r.name, r.sub]),
                         ids: [p.questions[0].id, p.questions[39].id, p.questions[40].id, p.questions[79].id],
                         r: [p.questions[0].round, p.questions[40].round] };
            }""")
            check("피클 rounds r3 3회차 · r4 4회차",
                  pr["rounds"] == [["r3", "3회차", "40문항"], ["r4", "4회차", "40문항"]], pr["rounds"])
            check("피클 문항 vb-81~vb-120(r3) + vb-121~vb-160(r4)",
                  pr["ids"] == ["vb-81", "vb-120", "vb-121", "vb-160"] and pr["r"] == ["r3", "r4"], pr)
            check("피클 hideParts 아님(파트 필터 유지)",
                  page.evaluate("() => !!window.VAR_INS_DATA.pickle.hideParts") is False)
            check("초기 콘솔·페이지 오류 0건", not errors, errors[:3])

            print("\n[1] 서비스워커 — data/pickle.js precache · PDF 미포함")
            sw = page.evaluate("""async () => {
                if (!('serviceWorker' in navigator)) return null;
                try { await navigator.serviceWorker.ready; } catch (e) {}
                const names = await caches.keys();
                let urls = [];
                for (const n of names) {
                    const c = await caches.open(n);
                    urls = urls.concat((await c.keys()).map(r => r.url));
                }
                return { names, urls };
            }""")
            check("캐시 var-ins-quiz-v13", sw is not None and any("var-ins-quiz-v13" in n for n in sw["names"]),
                  sw and sw["names"])
            check("data/pickle.js precache 포함", sw is not None and any(u.endswith("/data/pickle.js") for u in sw["urls"]))
            check("캐시에 /pdfs/ 없음", sw is not None and not any("/pdfs/" in u for u in sw["urls"]))

            print("\n[2] 피클 탭 문제집 — 3회차·4회차·전체 (1·2회차 없음)")
            select_tab(page, "pickle")
            select_sub(page, "questions")
            check("제목 '피클 문제집'", "피클 문제집" in page.locator(".setup h3").inner_text(),
                  page.locator(".setup h3").inner_text())
            chips = round_chips(page)
            check("세트 칩 3개", len(chips) == 3, chips)
            check("3회차 40문항 · 4회차 40문항 · 전체 80문항",
                  chips[0].startswith("3회차") and "40문항" in chips[0]
                  and chips[1].startswith("4회차") and "40문항" in chips[1]
                  and chips[2].startswith("전체") and "80문항" in chips[2], chips)
            check("1회차·2회차 칩 없음",
                  all("1회차" not in c and "2회차" not in c for c in chips)
                  and page.locator("[data-act=round][data-val=r1]").count() == 0
                  and page.locator("[data-act=round][data-val=r2]").count() == 0)
            check("기본 선택 3회차 (r3 on)", "on" in (page.locator("[data-act=round][data-val=r3]").get_attribute("class") or ""))
            check("기본 시작 버튼 40문항 풀기", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            areas = round_chips(page, "area")
            check("파트 필터 5개 장 + 전체 · 3회차 분포(10·7·16·6·1)",
                  len(areas) == 6 and areas[0].startswith("전체") and "40문항" in areas[0]
                  and "제1장" in areas[1] and "10문항" in areas[1]
                  and "제2장" in areas[2] and "7문항" in areas[2]
                  and "제3장" in areas[3] and "16문항" in areas[3]
                  and "제4장" in areas[4] and "6문항" in areas[4]
                  and "직업윤리" in areas[5] and "1문항" in areas[5], areas)
            check("390×844 문제집 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "var_ins_quiz_v22_pickle%s.png" % sfx)

            page.locator("[data-act=round][data-val=r4]").click()
            page.wait_for_timeout(150)
            check("4회차 칩 선택 → 시작 40문항", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            areas4 = round_chips(page, "area")
            check("4회차 파트 분포(10·7·16·6·1)",
                  "제1장" in areas4[1] and "10문항" in areas4[1]
                  and "제2장" in areas4[2] and "7문항" in areas4[2]
                  and "제3장" in areas4[3] and "16문항" in areas4[3]
                  and "제4장" in areas4[4] and "6문항" in areas4[4]
                  and "직업윤리" in areas4[5] and "1문항" in areas4[5], areas4)
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(150)
            check("전체 칩 선택 → 시작 80문항", "80문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())

            print("\n[3] 3회차 즉시 채점 + AI 변형")
            page.locator("[data-act=round][data-val=r3]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st0 = sess(page, "pickle")
            check("첫 문항 vb-81(3회차)", st0["q"]["id"] == "vb-81", st0["q"]["id"])
            check("진행 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            check("3회차 문항 집합 40개", st0["ids"] == ["vb-%d" % i for i in range(81, 121)])
            page.locator(".opt").nth(st0["q"]["ans"]).click()
            page.wait_for_timeout(220)
            check("정답 피드백", "정답이에요" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())
            check("해설 표시", len(page.locator(".fback .fb").inner_text()) > 8)
            check("채점 뒤 AI 변형 버튼 표시", page.locator("[data-act=ai-same]").count() == 1)
            check("390×844 즉시 채점 화면 가로 넘침 없음", no_overflow(page))
            before = CALLS["n"]
            page.locator("[data-act=ai-same]").click()
            page.wait_for_selector(".qcard .qmeta .badge.ac", timeout=10000)
            page.wait_for_timeout(250)
            st1 = sess(page, "pickle")
            check("AI 변형 Gemini 호출 1회", CALLS["n"] == before + 1, CALLS["n"] - before)
            check("AI 변형이 2번째 자리에 삽입 (41문항)",
                  st1["i"] == 1 and st1["q"].get("ai") is True and st1["n"] == 41,
                  (st1["i"], st1["q"].get("ai"), st1["n"]))
            check("진행 2 / 41", "2 / 41" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            print("\n[4] 4회차 즉시 채점")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r4]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st4 = sess(page, "pickle")
            check("첫 문항 vb-121(4회차)", st4["q"]["id"] == "vb-121", st4["q"]["id"])
            check("4회차 문항 집합 40개", st4["ids"] == ["vb-%d" % i for i in range(121, 161)])
            page.locator(".opt").nth(st4["q"]["ans"]).click()
            page.wait_for_timeout(220)
            check("4회차 정답 피드백 · 해설 · AI 변형 버튼",
                  "정답이에요" in page.locator(".fback .fh").inner_text()
                  and len(page.locator(".fback .fb").inner_text()) > 8
                  and page.locator("[data-act=ai-same]").count() == 1)
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            print("\n[5] localStorage 폴백 — 저장된 r1/r2 → r3")
            for old in ("r1", "r2"):
                page.evaluate("""(old) => {
                    const raw = localStorage.getItem('var_ins_quiz_v1');
                    const s = raw ? JSON.parse(raw) : { v: 2, aid: 'pickle', sub: {}, per: {}, model: '', settings: { aiWrong: true } };
                    s.aid = 'pickle';
                    s.sub = s.sub || {}; s.sub.pickle = 'questions';
                    s.per = s.per || {};
                    const p = s.per.pickle = s.per.pickle || {};
                    p.ui = Object.assign({}, p.ui || {}, { round: old, exRound: old, area: 'all', exArea: 'all', mode: 'instant' });
                    localStorage.setItem('var_ins_quiz_v1', JSON.stringify(s));
                }""", old)
                page.reload(wait_until="networkidle")
                page.wait_for_selector(".tabs .tab")
                select_tab(page, "pickle")
                select_sub(page, "questions")
                check("저장값 %s → 3회차(r3)로 폴백 · 40문항 풀기" % old,
                      "on" in (page.locator("[data-act=round][data-val=r3]").get_attribute("class") or "")
                      and page.locator("[data-act=round][data-val=r1]").count() == 0
                      and "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
                      page.locator("[data-act=round].on").inner_text().replace("\n", " "))
            # 저장값이 all 이면 그대로 유지
            page.evaluate("""() => {
                const s = JSON.parse(localStorage.getItem('var_ins_quiz_v1'));
                s.per.pickle.ui.round = 'all'; s.per.pickle.ui.exRound = 'all';
                localStorage.setItem('var_ins_quiz_v1', JSON.stringify(s));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            select_tab(page, "pickle")
            select_sub(page, "questions")
            check("저장값 all → 전체 유지 · 80문항 풀기",
                  "on" in (page.locator("[data-act=round][data-val=all]").get_attribute("class") or "")
                  and "80문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=round].on").inner_text().replace("\n", " "))

            print("\n[6] 해설집 — 3회차·4회차·전체 80문항")
            select_sub(page, "explain")
            exr = round_chips(page, "ex-round")
            check("해설집 세트 칩 3개 — 3회차·4회차·전체",
                  len(exr) == 3 and exr[0].startswith("3회차") and exr[1].startswith("4회차") and exr[2].startswith("전체"),
                  exr)
            check("해설집에 1회차·2회차 칩 없음", all("1회차" not in e and "2회차" not in e for e in exr))
            page.locator("[data-act=ex-round][data-val=r3]").click()
            page.wait_for_timeout(180)
            check("3회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=r4]").click()
            page.wait_for_timeout(180)
            check("4회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(150)
            check("4회차 첫 해설 펼침 · 정답 표시", page.locator(".ex").first.locator(".ansline").count() == 1)
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(220)
            check("전체 해설 80문항", page.locator(".ex").count() == 80, page.locator(".ex").count())
            page.locator("#exSearch").fill("기준가격")
            page.wait_for_timeout(220)
            shown = page.locator(".exlist .ex:visible").count()
            check("해설 검색(기준가격) 0 < 결과 < 80", 0 < shown < 80, shown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(150)
            check("390×844 해설집 화면 가로 넘침 없음", no_overflow(page))

            print("\n[7] 4회차 모의고사 40문항 — 100점 채점")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r4]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            check("모의고사 4회차 시작 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            for i in range(40):
                a = page.evaluate("""() => {
                    const raw = localStorage.getItem('var_ins_quiz_v1');
                    const st = JSON.parse(raw).per.pickle.session;
                    return st.questions[st.i].ans;
                }""")
                page.locator(".opt").nth(a).click()
                page.wait_for_timeout(8)
                if i < 39:
                    page.locator("[data-act=next]").click()
                    page.wait_for_timeout(8)
                else:
                    page.locator("[data-act=submit]").click()
            page.wait_for_selector(".score-ring", timeout=10000)
            page.wait_for_timeout(250)
            score = page.locator(".score-ring .sv b").inner_text()
            check("모의고사 100점 채점", score == "100", score)
            check("파트별 성적 5개", page.locator(".parts .prow").count() == 5, page.locator(".parts .prow").count())
            check("390×844 결과 화면 가로 넘침 없음", no_overflow(page))
            page.locator("[data-act=go-main]").last.click()
            page.wait_for_timeout(250)

            print("\n[8] 피클 하단 PDF 자료 다운로드 (3개)")
            select_sub(page, "summary")
            check("PDF 영역 1개", page.locator("#pdfDownloads").count() == 1)
            check("제목 'PDF 자료 다운로드'", page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드")
            its = page.evaluate("""() => Array.from(document.querySelectorAll('#pdfDownloads .dl-item')).map(li => {
                const a = li.querySelector('a.dl-btn');
                return { text: li.innerText.replace(/\\s+/g, ' ').trim(), file: a.getAttribute('download'),
                         href: a.getAttribute('href'), type: a.getAttribute('type'), label: a.innerText.replace(/\\s+/g, ' ').trim() };
            })""")
            check("항목 3개 (요약 · 3·4회차 문제지 · 정답해설지)", len(its) == 3, [x["file"] for x in its])
            if len(its) == 3:
                x0, x1, x2 = its
                check("요약 카드 유지", x0["file"] == "피클_변액보험_핵심요약.pdf"
                      and x0["href"] == "pdfs/pickle/pickle_summary.pdf" and "9쪽 · 113 KB" in x0["text"], x0)
                check("새 3·4회차 문제지 메타",
                      x1["file"] == "피클_변액보험_기출_3-4회차_문제지.pdf"
                      and x1["href"] == "pdfs/pickle/pickle_questions_r3-4.pdf"
                      and x1["type"] == "application/pdf" and "다운로드" in x1["label"]
                      and "12쪽 · 97 KB" in x1["text"], x1)
                check("새 3·4회차 정답·해설지 메타",
                      x2["file"] == "피클_변액보험_기출_3-4회차_정답해설지.pdf"
                      and x2["href"] == "pdfs/pickle/pickle_answers_r3-4.pdf"
                      and x2["type"] == "application/pdf" and "다운로드" in x2["label"]
                      and "10쪽 · 134 KB" in x2["text"], x2)
                check("구 1-3회차 PDF 링크 없음", all("r1-3" not in (x["href"] or "") for x in its))
                for x in its:
                    url = urllib.parse.urljoin(base, x["href"])
                    resp = page.request.head(url)
                    check("PDF HEAD 200 · application/pdf — %s" % x["href"],
                          resp.status == 200 and (resp.headers.get("content-type") or "").startswith("application/pdf"),
                          (resp.status, resp.headers.get("content-type")))
                old_url = urllib.parse.urljoin(base, "pdfs/pickle/pickle_questions_r1-3.pdf")
                r_old = page.request.get(old_url)
                check("삭제된 구 r1-3 PDF는 404", r_old.status == 404, r_old.status)
            show_downloads(page)
            check("PDF 영역 화면에 보임 · 가로 넘침 없음",
                  page.locator("#pdfDownloads").is_visible() and no_overflow(page))
            shot(page, "var_ins_quiz_v22_pickle_pdf%s.png" % sfx)
            if args.live:
                shot(page, "var_ins_quiz_v22_pickle_pdf_live.png")

            # 실제 다운로드 — 문제지(2번째), 해설지(3번째)
            dl_checks = [(1, "피클_변액보험_기출_3-4회차_문제지.pdf", 12, "3·4회차 문제지"),
                         (2, "피클_변액보험_기출_3-4회차_정답해설지.pdf", 10, "3·4회차 정답·해설")]
            for idx, fname, pages_exp, label in dl_checks:
                with page.expect_download() as di:
                    page.locator("#pdfDownloads .dl-btn").nth(idx).click()
                dl = di.value
                saved = Path(tempfile.mkdtemp(prefix="var_ins_pickle_pdf_")) / "pickle.pdf"
                dl.save_as(str(saved))
                data = saved.read_bytes()
                pages = None
                head_txt = ""
                try:
                    import fitz
                    doc = fitz.open(str(saved))
                    pages = len(doc)
                    head_txt = doc[0].get_text()
                    doc.close()
                except Exception:
                    pass
                check("다운로드 — 한글 파일명(%s)" % label, dl.suggested_filename == fname, dl.suggested_filename)
                check("다운로드 — %%PDF- · %d쪽 · 표지 '%s'" % (pages_exp, label),
                      data[:5] == b"%PDF-" and pages == pages_exp and label in head_txt, (len(data), pages))
            for sub, label in (("questions", "문제집"), ("explain", "해설집")):
                select_sub(page, sub)
                check("%s 모드에서도 하단 PDF 영역 3개 유지" % label,
                      page.locator("#pdfDownloads .dl-item").count() == 3
                      and page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드" and no_overflow(page))

            print("\n[9] 나머지 6탭 회귀")
            for aid, name in [("momo", "모모"), ("click", "클릭"), ("bird", "버드"),
                              ("hack", "하크"), ("cue", "Cue"), ("muse", "뮤즈")]:
                select_tab(page, aid)
                select_sub(page, "summary")
                hero_ok = ("%s 요약본" % name) in page.locator(".hero h2").inner_text()
                pdf_ok = page.locator("#pdfDownloads .dl-item").count() == PDF_COUNTS[aid]
                check("%s 요약 히어로 · PDF %d개 · 넘침 없음" % (name, PDF_COUNTS[aid]),
                      hero_ok and pdf_ok and no_overflow(page))

            print("\n[10] 마무리")
            check("전체 콘솔·페이지 오류 0건", not errors, errors[:3])
            ctx.close()
            browser.close()
    finally:
        if srv is not None:
            srv.terminate()

    print("\n" + ("ALL PASS" if not FAIL else "FAILED %d" % len(FAIL)))
    for f in FAIL:
        print(" -", f)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
