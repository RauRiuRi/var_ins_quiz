#!/usr/bin/env python3
"""v2.1 뮤즈 탭 통합 검증 — 로컬 HTTP 서버(또는 --url) + Playwright(390×844).

- 7탭: 피클 · 모모 · 클릭 · 버드 · 하크 · Cue · 뮤즈 (초성 배지 뮤)
- 뮤즈 탭을 눌러도 버드로 튕기지 않고 새로고침·재방문에도 뮤즈 유지 (muse→bird 리다이렉트 제거 확인)
- 뮤즈 요약본 9장 · 36카드 / 문제집 1·2회차 80문항(hideParts, 파트 필터 없음) · 즉시 채점 · AI 변형 ·
  모의고사 100점 · 해설집 80문항 검색
- 뮤즈 하단 PDF 자료 다운로드 1개 (변액보험 요약집과 기출문제 2회차.pdf, 30쪽) 실제 다운로드
- 나머지 6탭 요약 히어로·하단 PDF 개수·피클 120문항 회귀, 콘솔 오류 0건, 가로 넘침 없음
- --live 면 증빙 스크린샷을 downloads/study/var_ins_quiz_pdf_muse_live.png 로 저장
사용: python3 tools/test_v21.py [--url https://…/index.html] [--live]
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
MUSE_TITLES = [
    "먼저 읽어주세요 — 시험 정보와 사용법",
    "제1장 금융시장의 이해",
    "제2장 생명보험의 이해",
    "제3장 변액보험의 이해 (핵심)",
    "제4장 변액보험 상품별 구조",
    "제5장 펀드 운용과 기준가격 계산",
    "제6장 공시·예금자보호·세제·모집윤리",
    "자주 나오는 함정과 공식 총정리",
    "마무리 — 시험 전날 체크",
]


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
        "stem": "뮤즈 AI 변형 %d — 변액보험 특별계정에 대한 설명으로 옳은 것은?" % CALLS["n"],
        "options": ["운용실적이 계약자적립금에 반영된다", "원금이 항상 보장된다",
                    "운용손실은 발생하지 않는다", "보험료 전액이 투입된다"],
        "answer": 0,
        "explain": "뮤즈 모의 해설 %d — 특별계정의 운용실적은 계약자적립금에 반영됩니다." % CALLS["n"],
    }, ensure_ascii=False)}]}}]}
    route.fulfill(status=200, content_type="application/json", body=json.dumps(payload, ensure_ascii=False))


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

            print("[0] 초기 로드 · 7탭 구성")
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
            check("버전 태그 v2.1", "v2.1" in page.locator(".foot").last.inner_text(),
                  page.locator(".foot").last.inner_text()[-30:])
            counts = page.evaluate("""() => {
                const D = window.VAR_INS_DATA;
                return [D.pickle.questions.length, D.momo.questions.length, D.click.questions.length,
                        D.bird.questions.length, D.hack.questions.length, D.cue.questions.length,
                        D.muse.questions.length];
            }""")
            check("문항 수 120·80·200·80·160·160·80", counts == [120, 80, 200, 80, 160, 160, 80], counts)
            check("뮤즈 hideParts · 버드·모모만 추가 hideParts",
                  page.evaluate("""() => {
                      const D = window.VAR_INS_DATA;
                      return [!!D.muse.hideParts, !!D.bird.hideParts, !!D.momo.hideParts,
                              !!D.pickle.hideParts, !!D.click.hideParts, !!D.hack.hideParts, !!D.cue.hideParts];
                  }""") == [True, True, True, False, False, False, False])
            check("초기 콘솔·페이지 오류 0건", not errors, errors[:3])

            print("\n[1] 서비스워커 — data/muse.js precache · PDF 미포함")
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
            check("캐시 var-ins-quiz-v12", sw is not None and any("var-ins-quiz-v12" in n for n in sw["names"]),
                  sw and sw["names"])
            check("data/muse.js precache 포함", sw is not None and any(u.endswith("/data/muse.js") for u in sw["urls"]))
            check("캐시에 /pdfs/ 없음", sw is not None and not any("/pdfs/" in u for u in sw["urls"]))

            print("\n[2] 뮤즈 탭 전환 — 버드로 튕기지 않음")
            select_tab(page, "muse")
            check("뮤즈 탭 활성", "tab on" in (page.locator("#tabs .tab[data-aid=muse]").get_attribute("class") or ""),
                  page.locator("#tabs .tab.on").inner_text().replace("\n", " "))
            check("활성 탭 id muse (bird 아님)", page.locator("#tabs .tab.on").get_attribute("data-aid") == "muse")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            check("새로고침 후에도 뮤즈 탭 유지 (버드로 안 튕김)",
                  page.locator("#tabs .tab.on").get_attribute("data-aid") == "muse",
                  page.locator("#tabs .tab.on").get_attribute("data-aid"))
            # 옛 저장값(aid=muse)도 뮤즈로 유지되는지
            page.evaluate("""() => {
                const s = { v: 2, aid: 'muse', sub: {}, model: '', settings: { aiWrong: true }, per: {} };
                localStorage.setItem('var_ins_quiz_v1', JSON.stringify(s));
            }""")
            page.reload(wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")
            check("옛 저장값 aid=muse → 뮤즈 그대로 (buyi→momo 이관은 유지)",
                  page.locator("#tabs .tab.on").get_attribute("data-aid") == "muse",
                  page.locator("#tabs .tab.on").get_attribute("data-aid"))
            for aid in ("pickle", "bird", "cue"):
                select_tab(page, aid)
            select_tab(page, "muse")
            check("다른 탭 다녀와도 뮤즈 활성", page.locator("#tabs .tab.on").get_attribute("data-aid") == "muse")

            print("\n[3] 뮤즈 요약본 — 9장 · 36카드")
            select_sub(page, "summary")
            check("히어로 '뮤즈 요약본'", "뮤즈 요약본" in page.locator(".hero h2").inner_text())
            check("히어로 '9개 장 · 36개 핵심 카드'",
                  "9개 장" in page.locator(".hero p").inner_text() and "36개 핵심 카드" in page.locator(".hero p").inner_text(),
                  page.locator(".hero p").inner_text())
            check("요약 장 9개", page.locator(".chap").count() == 9, page.locator(".chap").count())
            titles = [page.locator(".chap .ct b").nth(i).inner_text() for i in range(9)]
            check("요약 9장 제목 PDF 차례와 일치", titles == MUSE_TITLES, titles)
            page.locator(".chap .chh").first.click()
            page.wait_for_timeout(160)
            check("첫 장 펼침 (시험 정보 표 포함)",
                  "open" in (page.locator(".chap").first.get_attribute("class") or "")
                  and page.locator(".chap").first.locator(".tbl table").count() >= 1)
            check("390×844 요약 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "var_ins_quiz_v21_muse_summary%s.png" % ("_live" if args.live else ""))
            page.locator(".chap .chh").first.click()
            page.wait_for_timeout(100)

            print("\n[4] 뮤즈 문제집 — 1·2회차 80문항 (파트 필터 없음)")
            select_sub(page, "questions")
            check("제목 '뮤즈 문제집'", "뮤즈 문제집" in page.locator(".setup h3").inner_text())
            chips = [page.locator("[data-act=round]").nth(i).inner_text().replace("\n", " ").strip()
                     for i in range(page.locator("[data-act=round]").count())]
            check("세트 칩 3개 — 1회차·2회차·전체", len(chips) == 3, chips)
            check("1회차 40문항", chips[0].startswith("1회차") and "40문항" in chips[0], chips[0])
            check("2회차 40문항", chips[1].startswith("2회차") and "40문항" in chips[1], chips[1])
            check("전체 80문항", chips[2].startswith("전체") and "80문항" in chips[2], chips[2])
            check("파트별 칩·라벨 없음",
                  page.locator("[data-act=area]").count() == 0 and "파트별" not in page.locator(".setup").inner_text())
            check("390×844 문제집 화면 가로 넘침 없음", no_overflow(page))

            page.locator("[data-act=round][data-val=r1]").click()
            page.wait_for_timeout(150)
            check("1회차 시작 버튼 40문항", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())
            page.locator("[data-act=mode][data-mode=instant]").click()
            page.wait_for_timeout(100)
            page.locator("[data-act=start]").click()
            page.wait_for_selector(".qcard")
            st0 = sess(page, "muse")
            check("첫 문항 muse-r1-01", st0["q"]["id"] == "muse-r1-01", st0["q"]["id"])
            check("진행 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            check("1회차 문항 집합 40개", st0["ids"] == ["muse-r1-%02d" % i for i in range(1, 41)])
            page.locator(".opt").nth(st0["q"]["ans"]).click()
            page.wait_for_timeout(220)
            check("정답 피드백", "정답이에요" in page.locator(".fback .fh").inner_text(), page.locator(".fback .fh").inner_text())
            check("해설 표시", len(page.locator(".fback .fb").inner_text()) > 8)
            check("채점 뒤 AI 변형 버튼 표시", page.locator("[data-act=ai-same]").count() == 1)
            check("390×844 즉시 채점 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "var_ins_quiz_v21_muse_quiz%s.png" % ("_live" if args.live else ""))
            before = CALLS["n"]
            page.locator("[data-act=ai-same]").click()
            page.wait_for_selector(".qcard .qmeta .badge.ac", timeout=10000)
            page.wait_for_timeout(250)
            st1 = sess(page, "muse")
            check("AI 변형 Gemini 호출 1회", CALLS["n"] == before + 1, CALLS["n"] - before)
            check("AI 변형이 2번째 자리에 삽입 (41문항)",
                  st1["i"] == 1 and st1["q"].get("ai") is True and st1["n"] == 41,
                  (st1["i"], st1["q"].get("ai"), st1["n"]))
            check("진행 2 / 41", "2 / 41" in page.locator(".qt span").inner_text(), page.locator(".qt span").inner_text())
            page.locator("[data-act=quiz-close]").click()
            page.wait_for_timeout(250)

            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r2]").click()
            page.wait_for_timeout(150)
            check("2회차 시작 버튼 40문항", "40문항 풀기" in page.locator("[data-act=start]").inner_text(),
                  page.locator("[data-act=start]").inner_text())

            print("\n[5] 뮤즈 해설집 — 80문항 검색")
            select_sub(page, "explain")
            exr = page.locator("[data-act=ex-round]")
            ex_txt = [exr.nth(i).inner_text().replace("\n", " ").strip() for i in range(exr.count())]
            check("해설집 세트 칩 3개 — 1회차·2회차·전체",
                  len(ex_txt) == 3 and ex_txt[-1].startswith("전체"), ex_txt)
            check("해설집 파트 칩 없음", page.locator("[data-act=ex-area]").count() == 0)
            check("기본 1회차 해설 40문항", page.locator(".ex").count() == 40, page.locator(".ex").count())
            page.locator(".ex").first.locator(".exh").click()
            page.wait_for_timeout(150)
            check("해설 펼침·정답 표시", page.locator(".ex").first.locator(".ansline").count() == 1)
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
            shot(page, "var_ins_quiz_v21_muse_explain%s.png" % ("_live" if args.live else ""))

            print("\n[6] 뮤즈 모의고사 2회차 — 100점 채점")
            select_sub(page, "questions")
            page.locator("[data-act=round][data-val=r2]").click()
            page.wait_for_timeout(150)
            page.locator("[data-act=mode][data-mode=mock]").click()
            page.wait_for_timeout(120)
            page.locator("[data-act=start]").click()
            page.wait_for_selector("#timer")
            check("모의고사 2회차 시작 1 / 40", "1 / 40" in page.locator(".qt span").inner_text(),
                  page.locator(".qt span").inner_text())
            for i in range(40):
                a = page.evaluate("""() => {
                    const raw = localStorage.getItem('var_ins_quiz_v1');
                    const st = JSON.parse(raw).per.muse.session;
                    return st.questions[st.i].ans;
                }""")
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
            check("파트별 성적 5개", page.locator(".parts .prow").count() == 5, page.locator(".parts .prow").count())
            check("390×844 결과 화면 가로 넘침 없음", no_overflow(page))
            shot(page, "var_ins_quiz_v21_muse_result%s.png" % ("_live" if args.live else ""))
            page.locator("[data-act=go-main]").last.click()
            page.wait_for_timeout(250)

            print("\n[7] 뮤즈 하단 PDF 자료 다운로드")
            select_sub(page, "summary")
            check("PDF 영역 1개", page.locator("#pdfDownloads").count() == 1)
            check("제목 'PDF 자료 다운로드'", page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드")
            its = page.evaluate("""() => Array.from(document.querySelectorAll('#pdfDownloads .dl-item')).map(li => {
                const a = li.querySelector('a.dl-btn');
                return { text: li.innerText.replace(/\\s+/g, ' ').trim(), file: a.getAttribute('download'),
                         href: a.getAttribute('href'), type: a.getAttribute('type'), label: a.innerText.replace(/\\s+/g, ' ').trim() };
            })""")
            check("항목 1개", len(its) == 1, its)
            if its:
                x = its[0]
                check("한글 파일명 · href · type",
                      x["file"] == "뮤즈_변액보험_요약집과_기출문제_2회차.pdf"
                      and x["href"] == "pdfs/muse/muse_summary_exam_2rounds.pdf"
                      and x["type"] == "application/pdf" and "다운로드" in x["label"], x)
                check("쪽수·용량 표시", "30쪽 · 876 KB" in x["text"], x["text"][-40:])
                url = urllib.parse.urljoin(base, x["href"])
                resp = page.request.head(url)
                check("PDF URL 200 · application/pdf",
                      resp.status == 200 and (resp.headers.get("content-type") or "").startswith("application/pdf"),
                      (resp.status, resp.headers.get("content-type")))
            show_downloads(page)
            check("PDF 영역 화면에 보임 · 가로 넘침 없음",
                  page.locator("#pdfDownloads").is_visible() and no_overflow(page))
            if args.live:
                shot(page, "var_ins_quiz_pdf_muse_live.png")
            else:
                shot(page, "var_ins_quiz_v21_muse_downloads.png")
            with page.expect_download() as di:
                page.locator("#pdfDownloads .dl-btn").first.click()
            dl = di.value
            saved = Path(tempfile.mkdtemp(prefix="var_ins_muse_pdf_")) / "muse.pdf"
            dl.save_as(str(saved))
            data = saved.read_bytes()
            pages = None
            try:
                import fitz
                doc = fitz.open(str(saved))
                pages = len(doc)
                doc.close()
            except Exception:
                pass
            check("다운로드 — 한글 파일명", dl.suggested_filename == "뮤즈_변액보험_요약집과_기출문제_2회차.pdf",
                  dl.suggested_filename)
            check("다운로드 — %PDF- · 쪽수 30", data[:5] == b"%PDF-" and pages == 30, (len(data), pages))
            for sub, label in (("questions", "문제집"), ("explain", "해설집")):
                select_sub(page, sub)
                check("%s 모드에서도 하단 PDF 영역 유지" % label,
                      page.locator("#pdfDownloads .dl-item").count() == 1
                      and page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드" and no_overflow(page))

            print("\n[8] 나머지 6탭 회귀")
            for aid, name in [("pickle", "피클"), ("momo", "모모"), ("click", "클릭"),
                              ("bird", "버드"), ("hack", "하크"), ("cue", "Cue")]:
                select_tab(page, aid)
                select_sub(page, "summary")
                hero_ok = ("%s 요약본" % name) in page.locator(".hero h2").inner_text()
                pdf_ok = page.locator("#pdfDownloads .dl-item").count() == PDF_COUNTS[aid]
                check("%s 요약 히어로 · PDF %d개 · 넘침 없음" % (name, PDF_COUNTS[aid]),
                      hero_ok and pdf_ok and no_overflow(page))
            select_tab(page, "pickle")
            select_sub(page, "questions")
            pchips = [page.locator("[data-act=round]").nth(i).inner_text().replace("\n", " ").strip()
                      for i in range(page.locator("[data-act=round]").count())]
            check("피클 회귀 — 세트 칩 4개(1·2·3회차·전체 120문항)와 파트 필터 유지",
                  len(pchips) == 4 and pchips[0].startswith("1회차") and pchips[2].startswith("3회차")
                  and pchips[3].startswith("전체") and "120문항" in pchips[3]
                  and page.locator("[data-act=area]").count() > 1, pchips)

            print("\n[9] 마무리")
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
