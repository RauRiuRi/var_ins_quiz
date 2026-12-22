#!/usr/bin/env python3
"""피클 탭 3·4회차 80문항(v2.2) 데이터 전수 점검.

- data/pickle.js 구조(회차 2개 r3·r4 · 각 40문항)와 r3 원본 무결성
- 4회차 파트/유형/정답 배분, 길이 편향(가장 긴 보기가 정답인 비율)
- 계산·방향 문항 검산 및 IBT 암산 팁 포함 여부
- 기존 1·2·3회차 및 다른 6탭과 문항·보기 중복 검사, 버전 태그·PDF 메타 확인
사용: python3 tools/check_r4.py
"""
import json
import pathlib
import re
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAIL = []


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name + ((" — " + str(extra)) if extra else ""))


def load_js_obj(path, marker):
    s = path.read_text(encoding="utf-8")
    i = s.index(marker)
    j = s.index("=", i)
    while s[j] not in "{[":
        j += 1
    value, _ = json.JSONDecoder().raw_decode(s[j:])
    return value


def load_pickle():
    return load_js_obj(ROOT / "data" / "pickle.js", "window.VAR_INS_DATA.pickle")


def main():
    p = load_pickle()
    qs = p["questions"]
    r3 = [q for q in qs if q["round"] == "r3"]
    r4 = [q for q in qs if q["round"] == "r4"]
    r3_src = json.loads((ROOT / "tools" / "pickle_r3.json").read_text(encoding="utf-8"))
    r4_src = json.loads((ROOT / "tools" / "pickle_r4.json").read_text(encoding="utf-8"))
    for q in r3_src:
        q["round"] = "r3"

    print("[1] 구조")
    check("회차 2개(r3·r4), 이름 3회차·4회차",
          [(r["id"], r["name"]) for r in p["rounds"]] == [("r3", "3회차"), ("r4", "4회차")], p["rounds"])
    check("전체 80문항", len(qs) == 80, len(qs))
    check("회차별 40문항", Counter(q["round"] for q in qs) == {"r3": 40, "r4": 40},
          Counter(q["round"] for q in qs))
    check("3회차 id vb-81~vb-120 그대로", [q["id"] for q in r3] == ["vb-%d" % i for i in range(81, 121)])
    check("4회차 id vb-121~vb-160", [q["id"] for q in r4] == ["vb-%d" % i for i in range(121, 161)])
    check("3회차 원본(pickle_r3.json)과 100% 일치", r3 == r3_src)
    check("4회차 원본(pickle_r4.json)과 100% 일치", r4 == r4_src)
    check("1·2회차(vb-1~vb-80) 완전 삭제",
          not any(q["id"] in {"vb-%d" % i for i in range(1, 81)} for q in qs))
    check("전체 id 고유", len({q["id"] for q in qs}) == 80)

    print("\n[2] 4회차 구성")
    check("4회차 파트 분포(10·7·16·6·1)",
          Counter(q["area"] for q in r4) == {"제1장": 10, "제2장": 7, "제3장": 16, "제4장": 6, "직업윤리": 1},
          Counter(q["area"] for q in r4))
    check("4회차 유형 분포(O/X 8·4지선다 32)",
          Counter(q["type"] for q in r4) == {"ox": 8, "choice": 32},
          Counter(q["type"] for q in r4))
    check("4회차 O/X 정답 O 4·X 4",
          Counter(q["ans"] for q in r4 if q["type"] == "ox") == {0: 4, 1: 4},
          Counter(q["ans"] for q in r4 if q["type"] == "ox"))
    ok_struct = True
    for q in r4:
        if q["type"] == "ox":
            if q["opts"] != ["O (그렇다)", "X (아니다)"] or q["ans"] not in (0, 1):
                ok_struct = False
                print("    OX 형식 오류", q["id"])
        else:
            if len(q["opts"]) != 4 or len(set(q["opts"])) != 4 or not (0 <= q["ans"] < 4):
                ok_struct = False
                print("    4지선다 형식 오류", q["id"])
        if not str(q["stem"]).strip() or not str(q["exp"]).strip():
            ok_struct = False
            print("    빈 발문/해설", q["id"])
    check("4회차 전 문항 보기·정답·해설 형식", ok_struct)
    check("4회차 발문 중복 없음", len({q["stem"] for q in r4}) == 40)
    check("4회차 해설 중복 없음", len({q["exp"] for q in r4}) == 40)
    check("3회차 발문과 동일한 발문 0건", not ({q["stem"] for q in r4} & {q["stem"] for q in r3}))
    old_opts = {o for q in r3 if q["type"] == "choice" for o in q["opts"]}
    new_opts = {o for q in r4 if q["type"] == "choice" for o in q["opts"]}
    check("3회차 4지선다 보기와 동일한 보기 0건", not (old_opts & new_opts), old_opts & new_opts)

    # 다른 6탭(880문항 전체)과 문항·보기 중복 검사
    other_stems, other_opts = set(), set()
    for aid in ["momo", "click", "bird", "hack", "cue", "muse"]:
        d = load_js_obj(ROOT / "data" / f"{aid}.js", f"window.VAR_INS_DATA.{aid}")
        for q in d["questions"]:
            other_stems.add(q["stem"])
            if len(q["opts"]) == 4:
                other_opts.update(q["opts"])
    check("다른 6탭 760문항과 동일한 발문 0건", not ({q["stem"] for q in r4} & other_stems))
    long_new = {o for o in new_opts if len(o) > 8}
    check("다른 6탭 보기와 동일한 긴 보기(9자 이상) 0건", not (long_new & other_opts), long_new & other_opts)

    print("\n[3] 정답 번호·길이 편향")
    ch = [q for q in r4 if q["type"] == "choice"]
    ch_ans = Counter(q["ans"] for q in ch)
    check("4지선다 정답 번호 ①~④ 각 8문항", ch_ans == {0: 8, 1: 8, 2: 8, 3: 8}, ch_ans)
    strict = ties = non = 0
    strict_ids = []
    for q in ch:
        L = [len(o) for o in q["opts"]]
        m = max(L)
        if L[q["ans"]] == m:
            if L.count(m) == 1:
                strict += 1
                strict_ids.append(q["id"])
            else:
                ties += 1
        else:
            non += 1
    ratio = strict / len(ch) * 100
    print("    엄격 최장(유일하게 가장 김) 정답 %d/%d = %.1f%% · 동률 최장 %d · 최장 아님 %d" %
          (strict, len(ch), ratio, ties, non))
    check("가장 긴 보기가 정답인 비율 ~25%(20~30%)", 20.0 <= ratio <= 30.0, "%.1f%% (%s)" % (ratio, strict_ids))

    print("\n[4] 계산·방향 문항 검산")
    by = {q["id"]: q for q in r4}
    # vb-123 정기적금 24개월: 월 100만, 연 6%(월 0.5%)
    c, n, r = 1_000_000, 24, 0.06
    v123 = round(c * n + c * (n * (n + 1) / 2) * (r / 12))
    check("vb-123 정기적금 24개월 2,550만원",
          v123 == 25_500_000 and by["vb-123"]["opts"][by["vb-123"]["ans"]] == "2,550만원", v123)
    # vb-124 단리·연복리 3년 차이: 1,000만, 연 4%
    simple = 10_000_000 * (1 + 0.04 * 3)
    comp = 10_000_000 * 1.04 ** 3
    diff = round(comp - simple)
    check("vb-124 단리·복리 차이 4만 8,640원",
          diff == 48_640 and by["vb-124"]["opts"][by["vb-124"]["ans"]] == "4만 8,640원", (simple, comp, diff))
    # vb-125 기간수익률
    check("vb-125 기간수익률 8%",
          abs((48 - 50 + 6) / 50 * 100 - 8.0) < 1e-9 and by["vb-125"]["opts"][by["vb-125"]["ans"]] == "8%")
    # vb-126 72의 법칙 역산
    check("vb-126 72의 법칙 역산 6%",
          round(72 / 12) == 6 and by["vb-126"]["opts"][by["vb-126"]["ans"]] == "6%")
    # vb-127 듀레이션 최단: 만기 3년·표면 7%
    check("vb-127 듀레이션 최단 = 만기 3년·표면금리 7%",
          by["vb-127"]["opts"][by["vb-127"]["ans"]] == "만기 3년, 표면금리 7%")
    # vb-128 표면 2% < 시장 4% → 액면가보다 낮게
    check("vb-128 표면금리<시장금리 → 할인 거래",
          0.02 < 0.04 and by["vb-128"]["opts"][by["vb-128"]["ans"]] == "액면가보다 낮게 거래된다")
    # vb-138 보유좌수: 450만 / 900 × 1000 = 500만좌
    check("vb-138 보유좌수 500만좌",
          round(4_500_000 / 900 * 1000) == 5_000_000 and by["vb-138"]["opts"][by["vb-138"]["ans"]] == "500만좌")
    # vb-139 적립금: 250만좌 × 840 / 1000 = 210만원
    check("vb-139 계약자적립금 210만원",
          round(2_500_000 * 840 / 1000) == 2_100_000 and by["vb-139"]["opts"][by["vb-139"]["ans"]] == "210만원")
    # vb-135 법정상속분: 배우자 1.5 / (1+1+1.5) = 3/7
    check("vb-135 배우자 법정상속분 3/7",
          abs(1.5 / 3.5 - 3 / 7) < 1e-9 and by["vb-135"]["opts"][by["vb-135"]["ans"]] == "3/7")
    calc_ids = ["vb-123", "vb-124", "vb-125", "vb-126", "vb-127", "vb-128", "vb-138", "vb-139"]
    check("계산·방향 문항 8개 포함", all(i in by for i in calc_ids), calc_ids)
    check("계산·방향 문항 해설에 IBT 암산 팁 포함",
          all("암산 팁" in by[i]["exp"] for i in calc_ids))

    print("\n[5] 버전 태그 · PDF 메타")
    app = (ROOT / "app.js").read_text(encoding="utf-8")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    check("app.js VERSION_TAG v2.2", "var VERSION_TAG = 'v2.2'" in app)
    check("sw.js CACHE var-ins-quiz-v13", "const CACHE = 'var-ins-quiz-v13'" in sw)
    check("sw.js precache에 pdfs 없음", "'./pdfs/" not in sw and "pdfs/" not in sw.split("ASSETS")[1].split("];")[0])
    check("app.js PDFS — 새 3·4회차 문제지 메타",
          "pdfs/pickle/pickle_questions_r3-4.pdf" in app and "피클_변액보험_기출_3-4회차_문제지.pdf" in app
          and "pages: 12, size: '97 KB'" in app)
    check("app.js PDFS — 새 3·4회차 해설지 메타",
          "pdfs/pickle/pickle_answers_r3-4.pdf" in app and "피클_변액보험_기출_3-4회차_정답해설지.pdf" in app
          and "pages: 10, size: '134 KB'" in app)
    check("구 r1-3 PDF 삭제 확인",
          not (ROOT / "pdfs" / "pickle" / "pickle_questions_r1-3.pdf").exists()
          and not (ROOT / "pdfs" / "pickle" / "pickle_answers_r1-3.pdf").exists())
    qpdf = ROOT / "pdfs" / "pickle" / "pickle_questions_r3-4.pdf"
    apdf = ROOT / "pdfs" / "pickle" / "pickle_answers_r3-4.pdf"
    spdf = ROOT / "pdfs" / "pickle" / "pickle_summary.pdf"
    check("새 PDF 2종 + 요약 유지 존재", qpdf.exists() and apdf.exists() and spdf.exists())
    try:
        import fitz
        dq, da, ds = fitz.open(str(qpdf)), fitz.open(str(apdf)), fitz.open(str(spdf))
        check("문제지 12쪽 · 해설지 10쪽 · 요약 9쪽",
              len(dq) == 12 and len(da) == 10 and len(ds) == 9, (len(dq), len(da), len(ds)))
        tq = "\n".join(pg.get_text() for pg in dq)
        ta = "\n".join(pg.get_text() for pg in da)
        check("문제지에 3회차·4회차 문제/답안란 포함",
              "3회차 문제" in tq and "4회차 문제" in tq and "3회차 답안란" in tq and "4회차 답안란" in tq)
        check("해설지에 3회차·4회차 정답표/해설 포함",
              "3회차 정답표" in ta and "4회차 정답표" in ta and "3회차 해설" in ta and "4회차 해설" in ta)
        check("새 PDF 용량 표시 일치(97 KB·134 KB)",
              round(qpdf.stat().st_size / 1024) == 97 and round(apdf.stat().st_size / 1024) == 134,
              (round(qpdf.stat().st_size / 1024), round(apdf.stat().st_size / 1024)))
    except Exception as e:
        check("PDF 쪽수·내용 확인", False, e)

    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
