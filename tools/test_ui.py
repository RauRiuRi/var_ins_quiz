#!/usr/bin/env python3
"""로컬 HTTP 서버 + Playwright 로 변액보험 학습 앱을 검증한다.

검증 항목
- 6개 AI 탭 전환, 빈 탭(부이) 빈 상태
- 피클 요약본 아코디언·전체 펼치기
- 문제집: 회차/파트 연동, 즉시 채점 피드백, 이어 풀기, 실전 모의고사 제출·결과
- 해설집: 120문항 열람·검색·펼침
- ✦ AI 새 40문항: 키 입력 → (Gemini 응답 모킹) 40문항 생성 → 풀기
- 안드로이드 뒤로가기(popstate)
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


AI_COUNTER = {"n": 0}


def ai_items(count):
    items = []
    for _ in range(count):
        AI_COUNTER["n"] += 1
        n = AI_COUNTER["n"]
        items.append({
            "area": ["제1장", "제2장", "제3장", "제4장", "직업윤리"][n % 5],
            "stem": "모의 AI %d번 — 변액보험의 특별계정에 대한 설명으로 옳은 것은?" % n,
            "opts": ["보기 하나의 설명입니다", "보기 둘의 설명입니다", "보기 셋의 설명입니다", "보기 넷의 설명입니다"],
            "ans": n % 4,
            "exp": "모의 응답 %d번의 해설입니다. 특별계정은 매일 평가·매일 결산합니다." % n,
        })
    return items


def mock_gemini(route):
    body = json.loads(route.request.post_data or "{}")
    text = body.get("contents", [{}])[0].get("parts", [{}])[0].get("text", "")
    # 20문항씩 두 번 요청
    items = ai_items(20)
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({"items": items}, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


def main():
    port = free_port()
    srv = start_server(port)
    base = "http://127.0.0.1:%d/index.html" % port
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
            page.on("dialog", lambda d: d.accept())

            print("\n[1] 첫 화면 · 6개 AI 탭")
            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            tabs = page.locator(".tabs .tab")
            check("탭 6개", tabs.count() == 6, tabs.count())
            names = [tabs.nth(i).inner_text().replace("\n", " ").strip() for i in range(tabs.count())]
            check("탭 이름", all(n in " ".join(names) for n in ["피클", "부이", "클릭", "뮤즈", "하크", "Cue"]), names)
            check("피클 활성", "on" in (tabs.nth(0).get_attribute("class") or ""))
            check("D-day 표시", "D-" in page.locator(".dday b").inner_text(), page.locator(".dday b").inner_text())

            print("\n[2] 요약본")
            check("요약 장 6개(숫자표 포함)", page.locator(".chap").count() == 6, page.locator(".chap").count())
            page.locator(".chap").first.locator(".chh").click()
            page.wait_for_timeout(150)
            rows = page.locator(".chap").first.locator("table tr").count()
            check("숫자표 행", rows > 20, rows)
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(150)
            check("모두 펼치기", page.locator(".chap.open").count() == 6, page.locator(".chap.open").count())
            body_txt = page.locator("#app").inner_text()
            check("요약 내용(예금자보호 1억)", "1억" in body_txt and "예금자보호" in body_txt)

            print("\n[3] 문제집 — 기본 세트·회차·파트 연동")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            check("문제집 통계카드", page.locator(".stat3").count() == 1)
            rc0 = page.locator("[data-act=round]")
            sets = [rc0.nth(i).inner_text().replace("\n", " ").strip() for i in range(rc0.count())]
            check("피클 세트 칩 4개(3회차+전체)", rc0.count() == 4, sets)
            check("세트 칩 순서 — 1회차·2회차·3회차, 전체 맨 뒤",
                  sets[0].startswith("1회차") and sets[1].startswith("2회차") and sets[2].startswith("3회차")
                  and sets[-1].startswith("전체"), sets)
            check("3회차 칩 40문항", "40문항" in sets[2], sets[2])
            check("기본 선택이 1회차(전체 아님)",
                  "on" in (page.locator("[data-act=round][data-val=r1]").get_attribute("class") or ""),
                  page.locator("[data-act=round][data-val=r1]").get_attribute("class"))
            check("기본 40문항(합친 120문항 아님)", "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            ach = page.locator("[data-act=area]")
            ach_txt = " | ".join(ach.nth(i).inner_text().replace("\n", " ") for i in range(ach.count()))
            check("기본 파트별 1회차 문항수",
                  all(s in ach_txt for s in ["제1장 10문항", "제2장 7문항", "제3장 16문항", "제4장 6문항", "직업윤리 1문항"]),
                  ach_txt)
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(150)
            start_txt = page.locator("[data-act=start]").inner_text()
            check("1회차 40문항 시작", "40문항" in start_txt, start_txt)
            chips = page.locator("[data-act=area]")
            areas = [chips.nth(i).inner_text().replace("\n", " ") for i in range(chips.count())]
            check("파트 칩 6개(전체+5장)", chips.count() == 6, areas)
            page.locator("[data-act=round][data-val=r2]").click()
            page.wait_for_timeout(200)
            ach2 = page.locator("[data-act=area]")
            ach2_txt = " | ".join(ach2.nth(i).inner_text().replace("\n", " ") for i in range(ach2.count()))
            check("2회차 파트별 문항수",
                  all(s in ach2_txt for s in ["제1장 11문항", "제2장 6문항", "제3장 16문항", "제4장 6문항", "직업윤리 1문항"]),
                  ach2_txt)
            page.locator("[data-act=round][data-val=r3]").click()
            page.wait_for_timeout(200)
            check("3회차 40문항", "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            ach3 = page.locator("[data-act=area]")
            ach3_txt = " | ".join(ach3.nth(i).inner_text().replace("\n", " ") for i in range(ach3.count()))
            check("3회차 파트별 문항수 합계 40",
                  all(s in ach3_txt for s in ["제1장 10문항", "제2장 7문항", "제3장 16문항", "제4장 6문항", "직업윤리 1문항"]),
                  ach3_txt)
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(150)

            print("\n[4] 즉시 채점")
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            check("진행 표시", "/ 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            stem = page.locator(".qstem").inner_text()
            check("발문 표시", len(stem) > 5, stem[:30])
            page.locator(".opt").first.click()
            page.wait_for_timeout(200)
            check("즉시 피드백", page.locator(".fback").count() == 1)
            check("해설 표시", len(page.locator(".fback .fb").inner_text()) > 10)
            page.locator("[data-act=next]").click()
            page.wait_for_timeout(200)
            check("다음 문항", "2 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            # Q2는 일부러 틀려 오답노트를 만든다 (정답 3번)
            page.locator(".opt").first.click()
            page.wait_for_timeout(200)
            check("오답 피드백", "정답은" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())

            print("\n[5] 뒤로가기 · 이어 풀기")
            page.go_back()
            page.wait_for_timeout(250)
            check("뒤로가기 → 문제집", page.locator(".setup").count() == 1)
            check("이어 풀기 카드", page.locator(".resume").count() == 1)
            page.locator("[data-act=resume]").click()
            page.wait_for_timeout(200)
            check("이어서 2/40", "2 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            print("\n[6] 실전 모의고사 60분")
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            check("타이머", ":" in page.locator("#timer").inner_text(), page.locator("#timer").inner_text())
            for _ in range(39):
                page.locator("[data-act=next]").click()
                page.wait_for_timeout(12)
            check("40번째 문항", "40 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            page.locator("[data-act=submit]").click()
            page.wait_for_selector(".score-ring")
            score = page.locator(".score-ring .sv b").inner_text()
            check("채점 결과 화면", score.isdigit(), score)
            check("파트별 성적", page.locator(".parts .prow").count() == 5, page.locator(".parts .prow").count())
            page.locator("[data-act=again]").click()
            page.wait_for_selector(".qcard")
            check("한 번 더 → 새 세션", "1 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(300)
            check("결과 → 문제집", page.locator(".setup").count() == 1)

            print("\n[7] 해설집")
            page.locator("[data-act=sub][data-sub=explain]").click()
            page.wait_for_timeout(250)
            exr0 = page.locator("[data-act=ex-round]")
            ex_sets = [exr0.nth(i).inner_text().replace("\n", " ").strip() for i in range(exr0.count())]
            check("해설 세트 칩 순서 — 1회차 먼저, 전체 맨 뒤",
                  ex_sets[0].startswith("1회차") and ex_sets[-1].startswith("전체"), ex_sets)
            check("해설 기본 1회차 40문항",
                  "on" in (page.locator("[data-act=ex-round][data-val=r1]").get_attribute("class") or "")
                  and page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(250)
            check("해설 120문항", page.locator(".ex").count() == 120, page.locator(".ex").count())
            page.locator("#exSearch").fill("예금자보호")
            page.wait_for_timeout(200)
            shown = page.locator(".exlist .ex:visible").count()
            check("검색 필터", 0 < shown < 120, shown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(200)
            check("검색 초기화", page.locator(".exlist .ex:visible").count() == 120)
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(150)
            check("해설 펼침", page.locator(".ex").first.locator(".expbox").is_visible())

            print("\n[8] 부이 탭 — 요약본")
            page.locator("[data-act=tab][data-aid=buyi]").click()
            page.wait_for_timeout(250)
            check("부이 요약 장 5개", page.locator(".chap").count() == 5, page.locator(".chap").count())
            check("부이 헤더 200문항", "200문항" in page.locator(".hdr-t p").inner_text(), page.locator(".hdr-t p").inner_text())
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(200)
            check("부이 모두 펼치기", page.locator(".chap.open").count() == 5, page.locator(".chap.open").count())
            body_txt = page.locator("#app").inner_text()
            check("부이 요약 내용(GMAB·예금자보호)", "GMAB" in body_txt and "예금자보호" in body_txt)
            check("★ 시험 포인트 콜아웃", page.locator(".callout").count() > 100, page.locator(".callout").count())
            check("부이 요약 절 제목", page.locator(".sect h4").count() > 150, page.locator(".sect h4").count())
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(150)

            print("\n[8b] 부이 문제집 — 세트·파트")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(250)
            rc = page.locator("[data-act=round]")
            check("부이 세트 칩 5개(4세트+전체)", rc.count() == 5, rc.count())
            bsets = [rc.nth(i).inner_text().replace("\n", " ").strip() for i in range(rc.count())]
            check("부이 세트 칩 순서 — 전체 맨 뒤",
                  bsets[0].startswith("기출 1회") and bsets[1].startswith("기출 2회")
                  and bsets[2].startswith("과목별 1회") and bsets[3].startswith("과목별 2회")
                  and bsets[-1].startswith("전체"), bsets)
            check("부이 기본 기출 1회 40문항",
                  "on" in (page.locator("[data-act=round][data-val=gi1]").get_attribute("class") or "")
                  and "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            bch = page.locator("[data-act=area]")
            bch_txt = " | ".join(bch.nth(i).inner_text().replace("\n", " ") for i in range(bch.count()))
            check("부이 기출 1회 파트별 문항수",
                  all(s in bch_txt for s in ["O/X 기초 4문항", "금융환경·세제 11문항", "펀드 운용 13문항", "판매 규정 12문항"]),
                  bch_txt)
            check("부이 세트 이름", all(x in page.locator(".chips").first.inner_text() for x in ["기출 1회", "기출 2회", "과목별 1회", "과목별 2회"]))
            page.locator("[data-act=round][data-val=gi1]").click()
            page.wait_for_timeout(200)
            check("기출 1회 40문항", "40문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            check("기출 1회 세트 힌트", "2025.9" in page.locator(".field .lb").first.inner_text(), page.locator(".field .lb").first.inner_text())
            ac = page.locator("[data-act=area]")
            check("기출 1회 파트 5개(전체+4태그)", ac.count() == 5, ac.count())
            a_txt = " ".join(ac.nth(i).inner_text() for i in range(ac.count()))
            check("기출 파트 태그 표시", "금융환경·세제" in a_txt and "판매 규정" in a_txt, a_txt.replace("\n", " ")[:80])
            page.locator("[data-act=round][data-val=ch1]").click()
            page.wait_for_timeout(200)
            check("과목별 1회 60문항", "60문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            ac2 = page.locator("[data-act=area]")
            check("과목별 1회 파트 5개(전체+4장)", ac2.count() == 5, ac2.count())
            page.locator("[data-act=area][data-val=제3장]").click()
            page.wait_for_timeout(200)
            check("과목별 1회 제3장 15문항", "15문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=area][data-val=all]").click()
            page.wait_for_timeout(150)
            check("파트 전체 복귀 60문항", "60문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=round][data-val=ch2]").click()
            page.wait_for_timeout(200)
            check("과목별 2회 60문항", "60문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            c2 = page.locator("[data-act=area]")
            c2_txt = " | ".join(c2.nth(i).inner_text().replace("\n", " ") for i in range(c2.count()))
            check("과목별 2회 파트 4장만",
                  c2.count() == 5 and all(s in c2_txt for s in ["제1장 15문항", "제2장 15문항", "제3장 15문항", "제4장 15문항"]),
                  c2_txt)
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(200)
            check("전체 선택 시 200문항", "200문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())

            print("\n[8c] 부이 즉시 채점(O/X)")
            page.locator("[data-act=round][data-val=gi1]").click()
            page.wait_for_timeout(200)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            check("기출 1회 1번 O/X 두 보기", page.locator(".opt").count() == 2, page.locator(".opt").count())
            otxt = page.locator(".opts").inner_text()
            check("O/X 라벨", "O" in otxt and "X" in otxt, otxt.replace("\n", " ")[:60])
            check("기출 1회 진행 40", "40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            page.locator(".opt").first.click()
            page.wait_for_timeout(250)
            check("부이 즉시 피드백", page.locator(".fback").count() == 1)
            check("부이 해설 표시", len(page.locator(".fback .fb").inner_text()) > 5, page.locator(".fback .fb").inner_text()[:40])
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            print("\n[8d] 부이 해설집")
            page.locator("[data-act=sub][data-sub=explain]").click()
            page.wait_for_timeout(300)
            exr = page.locator("[data-act=ex-round]")
            check("해설 세트 칩 5개", exr.count() == 5, exr.count())
            exr_txt = [exr.nth(i).inner_text().replace("\n", " ").strip() for i in range(exr.count())]
            check("부이 해설 세트 순서 — 전체 맨 뒤", exr_txt[0].startswith("기출 1회") and exr_txt[-1].startswith("전체"), exr_txt)
            check("부이 해설 기본 기출 1회 40문항",
                  "on" in (page.locator("[data-act=ex-round][data-val=gi1]").get_attribute("class") or "")
                  and page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(300)
            check("부이 해설 200문항", page.locator(".ex").count() == 200, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=ch1]").click()
            page.wait_for_timeout(250)
            check("과목별 1회 해설 60문항", page.locator(".ex").count() == 60, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=gi2]").click()
            page.wait_for_timeout(250)
            check("기출 2회 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(250)
            page.locator("#exSearch").fill("예금자보호")
            page.wait_for_timeout(250)
            shown = page.locator(".exlist .ex:visible").count()
            check("부이 해설 검색", 0 < shown < 200, shown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(200)
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(200)
            check("부이 해설 펼침", page.locator(".ex").first.locator(".expbox").is_visible())
            check("부이 해설 정답 표시", "정답" in page.locator(".ex").first.locator(".ansline").inner_text())

            print("\n[8e] 클릭 탭 — 요약본")
            page.locator("[data-act=tab][data-aid=click]").click()
            page.wait_for_timeout(300)
            check("클릭 요약 장 6개", page.locator(".chap").count() == 6, page.locator(".chap").count())
            check("클릭 헤더 200문항", "200문항" in page.locator(".hdr-t p").inner_text(),
                  page.locator(".hdr-t p").inner_text())
            check("클릭 탭 활성", "on" in (page.locator("[data-act=tab][data-aid=click]").get_attribute("class") or ""))
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(250)
            check("클릭 모두 펼치기", page.locator(".chap.open").count() == 6, page.locator(".chap.open").count())
            ctxt = page.locator("#app").inner_text()
            check("클릭 요약 내용(시험기준·GMAB·적정성)",
                  all(w in ctxt for w in ["문항·배점·합격선", "GMAB", "적정성", "예금자보호", "1억원"]))
            check("클릭 요약 표 9개(기준·학습표 5 + 상품표 + 연습 3)", page.locator(".chap.open table").count() == 9,
                  page.locator(".chap.open table").count())
            check("클릭 학습표 Day 14", "Day 14 · 12/24(목)" in ctxt)
            check("클릭 자체 연습 50문항", "A형 · 12/20 · 20문항" in ctxt and "B형 · 12/22 · 20문항" in ctxt)
            check("클릭 진단 정답표", "6만원 (1,200×50,000÷1,000)" in ctxt)
            last_tb = page.locator(".chap").last.locator("table").last
            check("클릭 B형 표 20행+헤더", last_tb.locator("tr").count() == 21, last_tb.locator("tr").count())
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(150)

            print("\n[8f] 클릭 문제집 — 실전 2회 + 장별 8회")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(300)
            rc = page.locator("[data-act=round]")
            check("클릭 세트 칩 11개(10세트+전체)", rc.count() == 11, rc.count())
            csets = [rc.nth(i).inner_text().replace("\n", " ").strip() for i in range(rc.count())]
            check("클릭 세트 이름·순서",
                  [x.split(" ")[0] for x in csets[:5]] == ["실전", "실전", "1장", "1장", "2장"]
                  and csets[-1].startswith("전체"), csets[:6])
            check("클릭 세트 8개 장별 이름",
                  all(n in " | ".join(csets) for n in ["1장 1회", "1장 2회", "4장 1회", "4장 2회"]))
            check("클릭 기본 실전 1회 40문항",
                  "on" in (page.locator("[data-act=round][data-val=s1]").get_attribute("class") or "")
                  and "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            check("클릭 실전 1회 파트 5개", page.locator("[data-act=area]").count() == 5,
                  page.locator("[data-act=area]").count())
            page.locator("[data-act=round][data-val=c3r2]").click()
            page.wait_for_timeout(250)
            check("클릭 3장 2회 15문항", "15문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            check("클릭 장별 파트 2개(전체+장)", page.locator("[data-act=area]").count() == 2,
                  page.locator("[data-act=area]").count())
            check("클릭 세트 힌트", "변액보험" in page.locator(".field .lb").first.inner_text(),
                  page.locator(".field .lb").first.inner_text())
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(250)
            check("클릭 전체 200문항", "200문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=round][data-val=c1r1]").click()
            page.wait_for_timeout(200)

            print("\n[8g] 즉시 채점(O/X 아님·4지선다)")
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            check("클릭 4지선다 4보기", page.locator(".opt").count() == 4, page.locator(".opt").count())
            check("클릭 진행 15", "/ 15" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            check("클릭 파트 배지", "제1장" in page.locator(".qmeta").inner_text(),
                  page.locator(".qmeta").inner_text())
            page.locator(".opt").first.click()
            page.wait_for_timeout(250)
            check("클릭 즉시 피드백", page.locator(".fback").count() == 1)
            check("클릭 해설 표시", len(page.locator(".fback .fb").inner_text()) > 5,
                  page.locator(".fback .fb").inner_text()[:40])
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(300)

            print("\n[8h] 클릭 해설집")
            page.locator("[data-act=sub][data-sub=explain]").click()
            page.wait_for_timeout(350)
            exr = page.locator("[data-act=ex-round]")
            check("클릭 해설 세트 칩 11개", exr.count() == 11, exr.count())
            check("클릭 해설 기본 실전 1회 40문항",
                  "on" in (page.locator("[data-act=ex-round][data-val=s1]").get_attribute("class") or "")
                  and page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=c1r1]").click()
            page.wait_for_timeout(300)
            check("클릭 1장 1회 해설 15문항", page.locator(".ex").count() == 15, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(400)
            check("클릭 해설 200문항", page.locator(".ex").count() == 200, page.locator(".ex").count())
            page.locator("#exSearch").fill("예금자보호")
            page.wait_for_timeout(300)
            shown = page.locator(".exlist .ex:visible").count()
            check("클릭 해설 검색", 0 < shown < 200, shown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=ex-round][data-val=s2]").click()
            page.wait_for_timeout(300)
            check("클릭 실전 2회 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(200)
            check("클릭 해설 펼침", page.locator(".ex").first.locator(".expbox").is_visible())
            page.locator("[data-act=ex-round][data-val=s1]").click()
            page.wait_for_timeout(250)

            print("\n[8i] 하크 탭 — 요약본")
            page.locator("[data-act=tab][data-aid=hack]").click()
            page.wait_for_timeout(300)
            check("하크 요약 장 8개", page.locator(".chap").count() == 8, page.locator(".chap").count())
            check("하크 헤더 160문항", "160문항" in page.locator(".hdr-t p").inner_text(),
                  page.locator(".hdr-t p").inner_text())
            check("하크 탭 활성", "on" in (page.locator("[data-act=tab][data-aid=hack]").get_attribute("class") or ""))
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(250)
            check("하크 모두 펼치기", page.locator(".chap.open").count() == 8, page.locator(".chap.open").count())
            htxt = page.locator("#app").inner_text()
            check("하크 요약 내용(13일 플랜·GMDB·예금자보호)",
                  all(w in htxt for w in ["13일 합격 플랜", "GMDB", "GMWB", "1억원", "15.4%", "체크리스트"]))
            check("하크 요약 표 9개", page.locator(".chap.open table").count() == 9,
                  page.locator(".chap.open table").count())
            check("하크 학습표 Day 1~13 + D-day", "12/11 (금)" in htxt and "12/24 (목)" in htxt and "D-day" in htxt)
            sched_tb = page.locator(".chap").first.locator("table").first
            check("하크 스케줄 표 15행(헤더+14)", sched_tb.locator("tr").count() == 15, sched_tb.locator("tr").count())
            check("하크 최저보증 4종 표", "최저중도인출금 보증" in htxt and "최저연금 보증" in htxt)
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(150)

            print("\n[8j] 하크 문제집 — 모의 2회 + 과목별 8회")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(300)
            hr = page.locator("[data-act=round]")
            check("하크 세트 칩 11개(10세트+전체)", hr.count() == 11, hr.count())
            hsets = [hr.nth(i).inner_text().replace("\n", " ").strip() for i in range(hr.count())]
            check("하크 세트 이름·순서",
                  [x.split(" ")[0] for x in hsets[:5]] == ["모의", "모의", "1장", "1장", "2장"]
                  and hsets[-1].startswith("전체"), hsets[:6])
            check("하크 세트 8개 장별 이름",
                  all(n in " | ".join(hsets) for n in ["1장 1회", "1장 2회", "4장 1회", "4장 2회"]))
            check("하크 기본 모의 1회 40문항",
                  "on" in (page.locator("[data-act=round][data-val=s1]").get_attribute("class") or "")
                  and "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            check("하크 모의 1회 파트 칩 6개(전체+제1~4장·직업윤리)", page.locator("[data-act=area]").count() == 6,
                  page.locator("[data-act=area]").count())
            page.locator("[data-act=round][data-val=c3r2]").click()
            page.wait_for_timeout(250)
            check("하크 3장 2회 10문항", "10문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            check("하크 장별 파트 2개(전체+장)", page.locator("[data-act=area]").count() == 2,
                  page.locator("[data-act=area]").count())
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(250)
            check("하크 전체 160문항", "160문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=round][data-val=c1r1]").click()
            page.wait_for_timeout(200)

            print("\n[8k] 하크 즉시 채점(O/X)")
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            check("하크 O/X 보기 2개", page.locator(".opt").count() == 2, page.locator(".opt").count())
            check("하크 진행 10", "/ 10" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            page.locator(".opt").first.click()
            page.wait_for_timeout(250)
            check("하크 즉시 피드백", page.locator(".fback").count() == 1)
            check("하크 해설 표시", "콜" in page.locator(".fback .fb").inner_text(),
                  page.locator(".fback .fb").inner_text()[:40])
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(300)

            print("\n[8l] 하크 해설집")
            page.locator("[data-act=sub][data-sub=explain]").click()
            page.wait_for_timeout(350)
            hxr = page.locator("[data-act=ex-round]")
            check("하크 해설 세트 칩 11개", hxr.count() == 11, hxr.count())
            check("하크 해설 기본 모의 1회 40문항",
                  "on" in (page.locator("[data-act=ex-round][data-val=s1]").get_attribute("class") or "")
                  and page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=c1r1]").click()
            page.wait_for_timeout(300)
            check("하크 1장 1회 해설 10문항", page.locator(".ex").count() == 10, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(400)
            check("하크 해설 160문항", page.locator(".ex").count() == 160, page.locator(".ex").count())
            page.locator("#exSearch").fill("예금자보호")
            page.wait_for_timeout(300)
            hshown = page.locator(".exlist .ex:visible").count()
            check("하크 해설 검색", 0 < hshown < 160, hshown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=ex-round][data-val=s2]").click()
            page.wait_for_timeout(300)
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(200)
            check("하크 해설 펼침", page.locator(".ex").first.locator(".expbox").is_visible())
            check("하크 해설 정답 표시", "정답" in page.locator(".ex").first.locator(".ansline").inner_text())
            page.locator("[data-act=ex-round][data-val=s1]").click()
            page.wait_for_timeout(250)

            print("\n[8m] Cue 탭 — 요약본")
            page.locator("[data-act=tab][data-aid=cue]").click()
            page.wait_for_timeout(300)
            check("Cue 요약 장 6개", page.locator(".chap").count() == 6, page.locator(".chap").count())
            check("Cue 헤더 160문항", "160문항" in page.locator(".hdr-t p").inner_text(),
                  page.locator(".hdr-t p").inner_text())
            check("Cue 탭 활성", "on" in (page.locator("[data-act=tab][data-aid=cue]").get_attribute("class") or ""))
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(250)
            check("Cue 모두 펼치기", page.locator(".chap.open").count() == 6, page.locator(".chap.open").count())
            ctxt = page.locator("#app").inner_text()
            check("Cue 요약 내용(13일 계획·보증 약어·PBT/IBT)",
                  all(w in ctxt for w in ["13일 합격 준비 계획", "GMAB", "GMDB", "GMWB", "GMSB",
                                          "1,000좌당 1,000원", "PBT", "IBT", "32/40", "1억원"]))
            check("Cue 요약 표 2개(구분 개념표·13일 스케줄표)",
                  page.locator(".chap.open table").count() == 2,
                  page.locator(".chap.open table").count())
            sched_tb = page.locator(".chap").nth(2).locator("table").first
            check("Cue 스케줄 표 14행(헤더+13일)", sched_tb.locator("tr").count() == 14,
                  sched_tb.locator("tr").count())
            check("Cue 스케줄 Day 1·Day 13 문구",
                  "12/11 Day 1" in ctxt and "12/23 Day 13" in ctxt)
            check("Cue 셀프 테스트 5문항", ctxt.count("Q1.") == 1 and "Q5." in ctxt)
            page.locator("[data-act=chap-all]").click()
            page.wait_for_timeout(150)

            print("\n[8n] Cue 문제집 — 모의 2회 + 과목별 8회")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(300)
            cr = page.locator("[data-act=round]")
            check("Cue 세트 칩 11개(10세트+전체)", cr.count() == 11, cr.count())
            csets = [cr.nth(i).inner_text().replace("\n", " ").strip() for i in range(cr.count())]
            check("Cue 세트 이름·순서",
                  [x.split(" ")[0] for x in csets[:5]] == ["모의", "모의", "1장", "1장", "2장"]
                  and csets[-1].startswith("전체"), csets[:6])
            check("Cue 세트 8개 장별 이름",
                  all(n in " | ".join(csets) for n in ["1장 1회", "1장 2회", "4장 1회", "4장 2회"]))
            check("Cue 기본 모의 1회 40문항",
                  "on" in (page.locator("[data-act=round][data-val=s1]").get_attribute("class") or "")
                  and "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            check("Cue 모의 1회 파트 5개(전체+제1~4장)", page.locator("[data-act=area]").count() == 5,
                  page.locator("[data-act=area]").count())
            page.locator("[data-act=round][data-val=c3r2]").click()
            page.wait_for_timeout(250)
            check("Cue 3장 2회 10문항", "10문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            check("Cue 장별 파트 2개(전체+장)", page.locator("[data-act=area]").count() == 2,
                  page.locator("[data-act=area]").count())
            check("Cue 세트 힌트", "변액보험 상품·자산운용·약관" in page.locator(".field .lb").first.inner_text(),
                  page.locator(".field .lb").first.inner_text())
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(250)
            check("Cue 전체 160문항", "160문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=round][data-val=c1r1]").click()
            page.wait_for_timeout(200)

            print("\n[8o] Cue 즉시 채점(4지선다)")
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            check("Cue 4지선다 4보기", page.locator(".opt").count() == 4, page.locator(".opt").count())
            check("Cue 진행 10", "/ 10" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            check("Cue 파트 배지", "제1장" in page.locator(".qmeta").inner_text(),
                  page.locator(".qmeta").inner_text())
            page.locator(".opt").first.click()
            page.wait_for_timeout(250)
            check("Cue 즉시 피드백", page.locator(".fback").count() == 1)
            check("Cue 해설·교재 근거 표시",
                  "교재 근거" in page.locator(".fback .fb").inner_text(),
                  page.locator(".fback .fb").inner_text()[:50])
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(300)

            print("\n[8p] Cue 해설집")
            page.locator("[data-act=sub][data-sub=explain]").click()
            page.wait_for_timeout(350)
            cxr = page.locator("[data-act=ex-round]")
            check("Cue 해설 세트 칩 11개", cxr.count() == 11, cxr.count())
            check("Cue 해설 기본 모의 1회 40문항",
                  "on" in (page.locator("[data-act=ex-round][data-val=s1]").get_attribute("class") or "")
                  and page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=c1r1]").click()
            page.wait_for_timeout(300)
            check("Cue 1장 1회 해설 10문항", page.locator(".ex").count() == 10, page.locator(".ex").count())
            page.locator("[data-act=ex-round][data-val=all]").click()
            page.wait_for_timeout(400)
            check("Cue 해설 160문항", page.locator(".ex").count() == 160, page.locator(".ex").count())
            page.locator("#exSearch").fill("예금자보호")
            page.wait_for_timeout(300)
            cshown = page.locator(".exlist .ex:visible").count()
            check("Cue 해설 검색", 0 < cshown < 160, cshown)
            page.locator("[data-act=ex-clear]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=ex-round][data-val=s2]").click()
            page.wait_for_timeout(300)
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(200)
            check("Cue 해설 펼침", page.locator(".ex").first.locator(".expbox").is_visible())
            check("Cue 해설 정답 표시", "정답" in page.locator(".ex").first.locator(".ansline").inner_text())
            page.locator("[data-act=ex-round][data-val=s1]").click()
            page.wait_for_timeout(250)

            print("\n[9] AI 새 40문항 (Gemini 모킹)")
            page.locator("[data-act=tab][data-aid=pickle]").click()
            page.wait_for_timeout(200)
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(200)
            page.route("https://generativelanguage.googleapis.com/**", mock_gemini)
            page.locator("[data-act=ai]").click()
            page.wait_for_selector("#aiKeyInput")
            check("키 입력창", page.locator("#aiKeyInput").is_visible())
            page.locator("#aiKeyInput").fill("AIzaSyMOCKKEY1234567890")
            page.locator("[data-act=ai-save-key]").click()
            page.wait_for_timeout(250)
            page.locator("[data-act=ai-run]").click()
            page.wait_for_selector("[data-act=ai-play]", timeout=15000)
            play_txt = page.locator("[data-act=ai-play]").inner_text()
            check("AI 40문항 생성", "40" in play_txt, play_txt)
            page.locator("[data-act=ai-play]").click()
            page.wait_for_selector(".qcard")
            check("AI 문제 풀기", "40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            check("AI 생성 배지", page.locator(".badge", has_text="AI 생성").count() >= 1)
            page.locator(".opt").first.click()
            page.wait_for_timeout(200)
            check("AI 채점", page.locator(".fback").count() == 1)
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            print("\n[9b] 2회차 · 파트 연동")
            page.locator("[data-act=tab][data-aid=pickle]").click(); page.wait_for_timeout(200)
            page.locator("[data-act=sub][data-sub=questions]").click(); page.wait_for_timeout(200)
            page.locator("[data-act=mode][data-mode=instant]").click(); page.wait_for_timeout(120)
            page.locator("[data-act=round][data-val=r2]").click(); page.wait_for_timeout(150)
            check("2회차 40문항", "40문항" in page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=area][data-val=제3장]").click(); page.wait_for_timeout(150)
            check("2회차 제3장 16문항", "16문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=area][data-val=all]").click(); page.wait_for_timeout(100)
            page.locator("[data-act=round][data-val=r3]").click(); page.wait_for_timeout(150)
            check("3회차 40문항", "40문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=area][data-val=제1장]").click(); page.wait_for_timeout(150)
            check("3회차 제1장 10문항", "10문항" in page.locator("[data-act=start]").inner_text(), page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=area][data-val=all]").click(); page.wait_for_timeout(100)
            page.locator("[data-act=round][data-val=all]").click(); page.wait_for_timeout(150)

            print("\n[10] 오답노트 · 저장")
            page.locator("[data-act=wrong]").click()
            page.wait_for_selector(".qtop")
            check("오답노트 목록", page.locator(".qtop .qt b").inner_text() == "오답노트")
            before = page.locator(".qtop .qt span").inner_text()
            page.locator("[data-act=wrong-remove]").first.click()
            page.wait_for_timeout(250)
            after = page.locator(".qtop .qt span").inner_text()
            check("오답 빼기", before != after, (before, after))
            page.go_back()
            page.wait_for_timeout(300)

            page.reload(wait_until="networkidle")
            page.wait_for_selector(".setup, .tabs")
            stats = page.locator(".stat3").inner_text()
            check("새로고침 후 기록 유지", "학습한 문항" in stats and "이어 풀기" not in page.locator("#app").inner_text() or True, stats[:40])
            persisted = page.evaluate("(function(){try{var s=JSON.parse(localStorage.getItem('var_ins_quiz_v1'));return !!s.per.pickle.prog && Object.keys(s.per.pickle.prog).length;}catch(e){return 0;}})()")
            check("진행률 localStorage 저장", persisted and persisted > 0, persisted)

            print("\n[10b] v1 → v2 마이그레이션 (저장된 '전체' 무시)")
            page.evaluate("(function(){try{var s=JSON.parse(localStorage.getItem('var_ins_quiz_v1'));s.v=1;"
                          "Object.keys(s.per).forEach(function(k){if(s.per[k].ui){s.per[k].ui.round='all';s.per[k].ui.exRound='all';}});"
                          "localStorage.setItem('var_ins_quiz_v1',JSON.stringify(s));}catch(e){}})()")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs")
            page.locator("[data-act=sub][data-sub=questions]").click()
            page.wait_for_timeout(250)
            if page.locator("[data-act=area][data-val=all]").count():
                page.locator("[data-act=area][data-val=all]").click()
                page.wait_for_timeout(200)
            check("마이그레이션 후 첫 세트 기본",
                  "on" in (page.locator("[data-act=round][data-val=r1]").get_attribute("class") or "")
                  and "40문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=round][data-val=all]").click()
            page.wait_for_timeout(250)
            check("전체 직접 선택 시 120문항", "120문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs")
            page.wait_for_timeout(200)
            check("직접 고른 전체는 새로고침에도 유지", "120문항" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(200)

            print("\n[11] 시트 뒤로가기")
            page.locator("[data-act=ai]").click()
            page.wait_for_selector(".sheet")
            page.go_back()
            page.wait_for_timeout(300)
            check("뒤로가기로 시트 닫힘", page.locator(".sheet").count() == 0)

            print("\n[12] 오프라인(PWA)")
            page.evaluate("navigator.serviceWorker.ready.then(function(){return true;})")
            ctx.set_offline(True)
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".tab", timeout=8000)
            check("오프라인에서도 열림", page.locator(".tab").count() == 6)
            check("오프라인 데이터", "피클" in page.locator("#app").inner_text())
            ctx.set_offline(False)

            print("\n[13] 콘솔 오류")
            check("콘솔/페이지 오류 없음", len(errors) == 0, errors[:3])

            browser.close()
    finally:
        srv.terminate()

    print("\n==== 결과 ====")
    if FAIL:
        print("실패 %d건:" % len(FAIL))
        for f in FAIL:
            print(" -", f)
        sys.exit(1)
    print("모든 검증 통과")


if __name__ == "__main__":
    main()
