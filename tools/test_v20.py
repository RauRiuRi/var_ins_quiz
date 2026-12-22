#!/usr/bin/env python3
"""v2.0~v2.1 PDF 자료 다운로드 통합 검증 — 로컬 HTTP 서버(또는 --url) + Playwright(390×844).

- 7개 탭(피클·모모·클릭·버드·하크·Cue·뮤즈) × 3개 모드(요약본·문제집·해설집) 하단(푸터 위)에
  'PDF 자료 다운로드' 카드가 있고, 탭별 PDF 개수가 맞는지(3·2·5·1·5·9·1 = 26개)
- 각 버튼: 아이콘·한글 제목·쪽수·용량·다운로드 버튼 + href(pdfs/{id}/…) + download="한글파일명.pdf"
- 모든 PDF URL HTTP 200 · Content-Type application/pdf · 크기 > 0
- 390×844 가로 넘침 없음, 콘솔·페이지 오류 0건
- 실제 다운로드 클릭(버드·피클·모모) → 한글 파일명·%PDF- 매직·쪽수 확인
- 서비스워커가 PDF를 precache하지 않음(cache에 '/pdfs/' 없음)
- --live 면 증빙 스크린샷을 downloads/study/var_ins_quiz_pdf_{pickle,bird,momo}_live.png 로 저장
사용: python3 tools/test_v20.py [--url https://…/index.html] [--live]
"""
import argparse
import re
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

EXPECT = {
    "pickle": {
        "name": "피클", "count": 3,
        "files": ["피클_변액보험_핵심요약.pdf",
                  "피클_변액보험_기출_1-3회차_문제지.pdf",
                  "피클_변액보험_기출_1-3회차_정답해설지.pdf"],
        "hrefs": ["pdfs/pickle/pickle_summary.pdf",
                  "pdfs/pickle/pickle_questions_r1-3.pdf",
                  "pdfs/pickle/pickle_answers_r1-3.pdf"],
    },
    "momo": {
        "name": "모모", "count": 2,
        "files": ["모모_변액보험판매관리사_요약집.pdf", "모모_변액보험_모의고사_2회.pdf"],
        "hrefs": ["pdfs/momo/momo_summary.pdf", "pdfs/momo/momo_mock_2rounds.pdf"],
    },
    "click": {
        "name": "클릭", "count": 5,
        "files": ["클릭_변액보험_14일_합격_학습자료.pdf",
                  "클릭_변액보험_실전모의고사_2회분_문제지.pdf",
                  "클릭_변액보험_실전모의고사_2회분_정답과해설.pdf",
                  "클릭_변액보험_장별_모의고사_8회분_문제지.pdf",
                  "클릭_변액보험_장별_모의고사_8회분_정답해설지.pdf"],
        "hrefs": ["pdfs/click/click_summary_14day.pdf",
                  "pdfs/click/click_mock_2_questions.pdf",
                  "pdfs/click/click_mock_2_answers.pdf",
                  "pdfs/click/click_chapter_8_questions.pdf",
                  "pdfs/click/click_chapter_8_answers.pdf"],
    },
    "bird": {
        "name": "버드", "count": 1,
        "files": ["버드_변액보험_시험핵심요약과_실전연습2회.pdf"],
        "hrefs": ["pdfs/bird/bird_summary_practice_2.pdf"],
    },
    "hack": {
        "name": "하크", "count": 5,
        "files": ["하크_변액보험_13일_합격플랜.pdf",
                  "하크_변액보험_모의고사_1-2회_문제지.pdf",
                  "하크_변액보험_모의고사_1-2회_해설.pdf",
                  "하크_변액보험_과목별문제_2회_문제지.pdf",
                  "하크_변액보험_과목별문제_2회_해설.pdf"],
        "hrefs": ["pdfs/hack/hark_13day_plan.pdf",
                  "pdfs/hack/hark_mock_1-2_questions.pdf",
                  "pdfs/hack/hark_mock_1-2_answers.pdf",
                  "pdfs/hack/hark_subject_2_questions.pdf",
                  "pdfs/hack/hark_subject_2_answers.pdf"],
    },
    "cue": {
        "name": "Cue", "count": 9,
        "files": ["Cue_변액보험_13일_합격_준비_계획.pdf",
                  "Cue_변액보험_모의고사_1회_문제지.pdf",
                  "Cue_변액보험_모의고사_2회_문제지.pdf",
                  "Cue_변액보험_모의고사_정답·해설.pdf",
                  "Cue_변액보험_제1장_금융시장·금융상품_문제_2회분.pdf",
                  "Cue_변액보험_제2장_생명보험_기초·상품·세금_문제_2회분.pdf",
                  "Cue_변액보험_제3장_변액보험_상품·자산운용·약관_문제_2회분.pdf",
                  "Cue_변액보험_제4장_공시·판매_준수사항·예금자보호_문제_2회분.pdf",
                  "Cue_변액보험_과목별_정답·해설_모음.pdf"],
        "hrefs": ["pdfs/cue/cue_13day_plan.pdf",
                  "pdfs/cue/cue_mock_1_questions.pdf",
                  "pdfs/cue/cue_mock_2_questions.pdf",
                  "pdfs/cue/cue_mock_answers.pdf",
                  "pdfs/cue/cue_ch1_questions_2.pdf",
                  "pdfs/cue/cue_ch2_questions_2.pdf",
                  "pdfs/cue/cue_ch3_questions_2.pdf",
                  "pdfs/cue/cue_ch4_questions_2.pdf",
                  "pdfs/cue/cue_chapter_answers.pdf"],
    },
    "muse": {
        "name": "뮤즈", "count": 1,
        "files": ["뮤즈_변액보험_요약집과_기출문제_2회차.pdf"],
        "hrefs": ["pdfs/muse/muse_summary_exam_2rounds.pdf"],
    },
}
TOTAL = sum(v["count"] for v in EXPECT.values())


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


def select_tab(page, aid):
    page.locator("#tabs .tab[data-aid=%s]" % aid).click()
    page.wait_for_timeout(200)


def select_sub(page, sub):
    page.locator("[data-act=sub][data-sub=%s]" % sub).click()
    page.wait_for_timeout(200)


def dl_items(page):
    return page.evaluate("""() => Array.from(document.querySelectorAll('#pdfDownloads .dl-item')).map(li => {
        const a = li.querySelector('a.dl-btn');
        return {
            text: li.innerText.replace(/\\s+/g, ' ').trim(),
            file: a ? a.getAttribute('download') : null,
            href: a ? a.getAttribute('href') : null,
            type: a ? a.getAttribute('type') : null,
            label: a ? a.innerText.replace(/\\s+/g, ' ').trim() : '',
            svg: li.querySelectorAll('svg').length,
            visible: !!(li.offsetWidth || li.offsetHeight),
        };
    })""", )


def dom_order_ok(page):
    """PDF 섹션이 서브탭(본문) 뒤·푸터 앞에 있는지."""
    return page.evaluate("""() => {
        const dl = document.querySelector('#pdfDownloads');
        const foots = document.querySelectorAll('.foot');
        const foot = foots[foots.length - 1];
        const sub = document.querySelector('.subtabs');
        if (!dl || !foot || !sub) return false;
        const after = !!(sub.compareDocumentPosition(dl) & Node.DOCUMENT_POSITION_FOLLOWING);
        const before = !!(dl.compareDocumentPosition(foot) & Node.DOCUMENT_POSITION_FOLLOWING);
        return after && before;
    }""")


def show_downloads(page):
    page.evaluate("""() => {
        const el = document.querySelector('#pdfDownloads');
        if (!el) return;
        const top = el.getBoundingClientRect().top + window.scrollY;
        window.scrollTo(0, Math.max(0, top - 190));
    }""")
    page.wait_for_timeout(180)


def check_pdf_url(page, base, href):
    """HEAD로 200·Content-Type·크기 확인. HEAD가 막히면 GET으로 대체."""
    url = urllib.parse.urljoin(base, href)
    resp = page.request.head(url)
    if resp.status in (405, 501):
        resp = page.request.get(url)
    ctype = (resp.headers.get("content-type") or "").lower()
    clen = resp.headers.get("content-length")
    size = int(clen) if clen and clen.isdigit() else None
    return resp.status, ctype, size, url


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

    OUT.mkdir(parents=True, exist_ok=True)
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

            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".tabs .tab")

            print("[0] 초기 로드·버전·탭")
            tabs = page.evaluate("""() => Array.from(document.querySelectorAll('#tabs .tab')).map(b => b.getAttribute('data-aid'))""")
            check("탭 순서 피클·모모·클릭·버드·하크·Cue·뮤즈 유지",
                  tabs == ["pickle", "momo", "click", "bird", "hack", "cue", "muse"], tabs)
            check("버전 태그 v2.1", "v2.1" in page.locator(".foot").last.inner_text(),
                  page.locator(".foot").last.inner_text()[-30:])
            counts = page.evaluate("""() => {
                const D = window.VAR_INS_DATA;
                return [D.pickle.questions.length, D.momo.questions.length, D.click.questions.length,
                        D.bird.questions.length, D.hack.questions.length, D.cue.questions.length,
                        D.muse.questions.length];
            }""")
            check("데이터 문항 수 유지 120·80·200·80·160·160·80", counts == [120, 80, 200, 80, 160, 160, 80], counts)
            check("초기 콘솔·페이지 오류 0건", not errors, errors[:3])

            print("\n[1] 서비스워커 — PDF를 precache하지 않음")
            sw = page.evaluate("""async () => {
                if (!('serviceWorker' in navigator)) return null;
                try { await navigator.serviceWorker.ready; } catch (e) {}
                const names = await caches.keys();
                let urls = [];
                for (const n of names) {
                    const c = await caches.open(n);
                    const ks = await c.keys();
                    urls = urls.concat(ks.map(r => r.url));
                }
                return {names, count: urls.length, pdf: urls.filter(u => u.includes('/pdfs/'))};
            }""")
            check("서비스워커 캐시에 /pdfs/ 없음 (precache 제외)",
                  sw is not None and sw["pdf"] == [], sw and sw.get("pdf", [])[:3])
            check("캐시 이름 var-ins-quiz-v12",
                  sw is not None and any("var-ins-quiz-v12" in n for n in sw["names"]), sw and sw["names"])

            print("\n[2] 7개 탭 × 3개 모드 — 'PDF 자료 다운로드' 영역")
            for aid, exp in EXPECT.items():
                select_tab(page, aid)
                select_sub(page, "summary")
                print("\n[%s] %s 탭" % (aid, exp["name"]))
                check("요약본에서 PDF 영역 1개", page.locator("#pdfDownloads").count() == 1)
                check("제목 'PDF 자료 다운로드'", page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드")
                check("본문 뒤·푸터 앞 DOM 순서", dom_order_ok(page))
                its = dl_items(page)
                check("PDF 항목 %d개" % exp["count"], len(its) == exp["count"], len(its))
                check("파일명 순서 일치", [x["file"] for x in its] == exp["files"], [x["file"] for x in its])
                check("href 순서 일치", [x["href"] for x in its] == exp["hrefs"], [x["href"] for x in its])
                ok_meta = all(
                    x["file"].endswith(".pdf") and x["type"] == "application/pdf"
                    and x["svg"] >= 2 and "다운로드" in x["label"] and x["visible"]
                    and re.search(r"\d+쪽 · \d+ (KB|MB)", x["text"]) for x in its)
                check("항목마다 아이콘·제목·쪽수·용량·다운로드 버튼", ok_meta)
                show_downloads(page)
                check("하단 스크롤 화면 가로 넘침 없음", no_overflow(page))
                check("PDF 영역 화면에 보임", page.locator("#pdfDownloads").is_visible())

                # HTTP 응답 (25개 전부)
                for x in its:
                    status, ctype, size, url = check_pdf_url(page, base, x["href"])
                    check("%s → 200 · application/pdf · 크기>0" % x["href"],
                          status == 200 and ctype.startswith("application/pdf") and (size is None or size > 0),
                          (status, ctype, size))

                if args.live:
                    if aid in ("pickle", "bird", "momo", "muse"):
                        path = OUT / ("var_ins_quiz_pdf_%s_live.png" % aid)
                        page.screenshot(path=str(path))
                        print("  saved", path)
                else:
                    path = OUT / ("var_ins_quiz_v20_%s_downloads.png" % aid)
                    page.screenshot(path=str(path))
                    print("  saved", path)

                # 문제집·해설집에서도 같은 영역이 하단에
                for sub in ("questions", "explain"):
                    select_sub(page, sub)
                    same = (page.locator("#pdfDownloads").count() == 1
                            and page.locator("#pdfDlTitle").inner_text() == "PDF 자료 다운로드"
                            and dom_order_ok(page)
                            and page.locator("#pdfDownloads .dl-item").count() == exp["count"]
                            and no_overflow(page))
                    check("%s 모드에서도 하단 PDF 영역 유지" % ("문제집" if sub == "questions" else "해설집"), same)

            print("\n[3] 실제 다운로드 클릭")
            dl_dir = Path(tempfile.mkdtemp(prefix="var_ins_q_pdf_"))
            for aid, idx, want_file, want_pages in [
                ("bird", 0, "버드_변액보험_시험핵심요약과_실전연습2회.pdf", 21),
                ("pickle", 0, "피클_변액보험_핵심요약.pdf", 9),
                ("momo", 1, "모모_변액보험_모의고사_2회.pdf", 17),
            ]:
                select_tab(page, aid)
                select_sub(page, "summary")
                show_downloads(page)
                with page.expect_download() as di:
                    page.locator("#pdfDownloads .dl-btn").nth(idx).click()
                dl = di.value
                saved = dl_dir / want_file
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
                check("%s 다운로드 — 한글 파일명" % aid, dl.suggested_filename == want_file, dl.suggested_filename)
                check("%s 다운로드 — %%PDF- 매직·크기>0" % aid,
                      data[:5] == b"%PDF-" and len(data) > 50000, len(data))
                check("%s 다운로드 — 쪽수 %d" % (aid, want_pages), pages == want_pages, pages)

            print("\n[4] 마무리")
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
