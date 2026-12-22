#!/usr/bin/env python3
"""피클 탭 제3회차 40문항 데이터 전수 점검.
- data/pickle.js 구조(회차 3개·r3 40문항·파트/유형 분포)와 1·2회차 무결성
- 정답 번호 분포, 정답 길이 편향(가장 긴 보기가 정답인 비율)
- 문항·보기 중복, 계산 문제 값 검산, 개정 버전 태그 확인
사용: python3 tools/check_r3.py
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


def load_pickle():
    s = (ROOT / "data" / "pickle.js").read_text(encoding="utf-8")
    m = re.search(r"window\.VAR_INS_DATA\.pickle\s*=\s*(\{.*\});?\s*$", s, re.S)
    return json.loads(m.group(1))


def main():
    p = load_pickle()
    qs = p["questions"]
    print("[1] 구조")
    check("회차 3개(r1·r2·r3)", [r["id"] for r in p["rounds"]] == ["r1", "r2", "r3"], p["rounds"])
    check("전체 120문항", len(qs) == 120, len(qs))
    check("회차별 40문항", Counter(q["round"] for q in qs) == {"r1": 40, "r2": 40, "r3": 40},
          Counter(q["round"] for q in qs))
    r3 = [q for q in qs if q["round"] == "r3"]
    check("3회차 id vb-81~vb-120", [q["id"] for q in r3] == ["vb-%d" % i for i in range(81, 121)])
    check("전체 id 고유", len({q["id"] for q in qs}) == 120)
    check("3회차 파트 분포(10·7·16·6·1)",
          Counter(q["area"] for q in r3) == {"제1장": 10, "제2장": 7, "제3장": 16, "제4장": 6, "직업윤리": 1},
          Counter(q["area"] for q in r3))
    check("3회차 유형 분포(O/X 8·4지선다 32)",
          Counter(q["type"] for q in r3) == {"ox": 8, "choice": 32},
          Counter(q["type"] for q in r3))
    check("3회차 O/X 정답 O 4·X 4",
          Counter(q["ans"] for q in r3 if q["type"] == "ox") == {0: 4, 1: 4},
          Counter(q["ans"] for q in r3 if q["type"] == "ox"))

    print("\n[2] 문항 형식")
    ok_struct = True
    for q in r3:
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
    check("3회차 전 문항 보기·정답·해설 형식", ok_struct)
    check("3회차 발문 중복 없음", len({q["stem"] for q in r3}) == 40)
    check("3회차 해설 중복 없음", len({q["exp"] for q in r3}) == 40)
    r12 = [q for q in qs if q["round"] in ("r1", "r2")]
    check("1·2회차 발문과 동일한 발문 0건",
          not ({q["stem"] for q in r3} & {q["stem"] for q in r12}))
    old_opts = {o for q in r12 if q["type"] == "choice" for o in q["opts"]}
    new_opts = {o for q in r3 if q["type"] == "choice" for o in q["opts"]}
    check("1·2회차 4지선다 보기와 동일한 보기 0건", not (old_opts & new_opts), old_opts & new_opts)
    check("1·2회차 80문항 유지(변경 없음)", len(r12) == 80)

    print("\n[3] 정답 번호·길이 편향")
    all_ans = Counter(q["ans"] for q in r3)
    check("3회차 정답 번호 ①~④ 각 10문항", all_ans == {0: 10, 1: 10, 2: 10, 3: 10}, all_ans)
    ch = [q for q in r3 if q["type"] == "choice"]
    ch_ans = Counter(q["ans"] for q in ch)
    check("4지선다 정답 번호 분포(6·6·10·10)", ch_ans == {0: 6, 1: 6, 2: 10, 3: 10}, ch_ans)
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
    check("가장 긴 보기가 정답인 비율 30% 이하(목표 ~25%)", ratio <= 30.0, "%.1f%% (%s)" % (ratio, strict_ids))
    check("가장 긴 보기 정답 비율 ~25%(20~30%)", 20.0 <= ratio <= 30.0, "%.1f%%" % ratio)

    print("\n[4] 계산 문제 검산")
    # vb-81 정기적금: 월 100만원, 연 6%(월 0.5%), 12개월
    c, n, r = 1_000_000, 12, 0.06
    q81 = next(q for q in r3 if q["id"] == "vb-81")
    check("vb-81 정기적금 만기 1,239만원",
          round(c * n + c * (n * (n + 1) / 2) * (r / 12)) == 12_390_000
          and q81["opts"][q81["ans"]] == "1,239만원")
    # vb-82 단리: 2,500만원, 4%, 3년
    q82 = next(q for q in r3 if q["id"] == "vb-82")
    check("vb-82 단리 원리금 2,800만원",
          round(25_000_000 * (1 + 0.04 * 3)) == 28_000_000
          and round(25_000_000 * 1.04 ** 3) == 28_121_600
          and q82["opts"][q82["ans"]] == "2,800만원")
    # vb-83 연복리: 1,000만원, 10%, 2년
    q83 = next(q for q in r3 if q["id"] == "vb-83")
    check("vb-83 연복리 1,210만원",
          round(10_000_000 * 1.1 ** 2) == 12_100_000 and q83["opts"][q83["ans"]] == "1,210만원")
    # vb-84 기간수익률: 200만원 매수, 190만원 매도, 배당 14만원
    q84 = next(q for q in r3 if q["id"] == "vb-84")
    check("vb-84 기간수익률 2%",
          abs(((190 - 200 + 14) / 200 * 100) - 2.0) < 1e-9 and q84["opts"][q84["ans"]] == "2%")
    # vb-86 72의 법칙: 연 8%
    q86 = next(q for q in r3 if q["id"] == "vb-86")
    check("vb-86 72의 법칙 9년", 72 / 8 == 9 and "9년" in q86["opts"][q86["ans"]])
    # vb-94 금융재산 상속공제 최저공제: 순금융재산 9,000만원
    q94 = next(q for q in r3 if q["id"] == "vb-94")
    check("vb-94 금융재산 상속공제 2,000만원",
          max(9000 * 0.20, 2000) == 2000 and q94["opts"][q94["ans"]] == "2,000만원")
    # vb-108 기준가격 상승률: 1,000 → 1,250
    q108 = next(q for q in r3 if q["id"] == "vb-108")
    check("vb-108 기준가격 상승률 25%",
          abs((1250 - 1000) / 1000 * 100 - 25) < 1e-9 and q108["opts"][q108["ans"]] == "25%")
    calc_ids = ["vb-81", "vb-82", "vb-83", "vb-84", "vb-85", "vb-86", "vb-108"]
    check("계산·방향 문항 7개 포함", all(any(q["id"] == i for q in r3) for i in calc_ids), calc_ids)
    check("계산 문항 해설에 암산 팁 포함",
          all("암산 팁" in next(q for q in r3 if q["id"] == i)["exp"]
              for i in ["vb-81", "vb-82", "vb-83", "vb-84", "vb-86", "vb-108"]))

    print("\n[5] 버전 태그")
    app = (ROOT / "app.js").read_text(encoding="utf-8")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    check("app.js VERSION_TAG v1.8", "var VERSION_TAG = 'v1.8'" in app)
    check("sw.js CACHE var-ins-quiz-v9", "const CACHE = 'var-ins-quiz-v9'" in sw)
    check("README 120문항 안내", "120문항" in (ROOT / "README.md").read_text(encoding="utf-8"))
    r3json = json.loads((ROOT / "tools" / "pickle_r3.json").read_text(encoding="utf-8"))
    check("tools/pickle_r3.json 원본 일치", r3json == r3)

    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
