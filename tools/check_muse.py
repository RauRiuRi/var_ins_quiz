#!/usr/bin/env python3
"""뮤즈(v2.1) 데이터 전수 점검 — data/muse.js ↔ PDF 원문·정답표·해설 100% 대조."""
import importlib.util
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data" / "muse.js"

spec = importlib.util.spec_from_file_location("parse_muse_pdf", HERE / "parse_muse_pdf.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

FAIL = []


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name)


def load_js(path):
    s = path.read_text(encoding="utf-8")
    m = re.search(r"window\.VAR_INS_DATA\.muse\s*=\s*", s)
    body = s[m.end():].strip()
    if body.endswith(";"):
        body = body[:-1]
    return json.loads(body)


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def nospace(s):
    return re.sub(r"\s+", "", s or "")


def main():
    d = load_js(DATA)
    qs = d["questions"]
    print("[1] 기본 구조")
    check("id muse", d["id"] == "muse")
    check("hideParts true", d.get("hideParts") is True)
    check("라운드 2개 — 1회차·2회차", [r["name"] for r in d["rounds"]] == ["1회차", "2회차"],
          [r["name"] for r in d["rounds"]])
    check("문항 80개", len(qs) == 80, len(qs))
    ids = [q["id"] for q in qs]
    check("문항 id 고유", len(ids) == len(set(ids)))
    check("회차별 40문항", Counter(q["round"] for q in qs) == {"r1": 40, "r2": 40},
          dict(Counter(q["round"] for q in qs)))

    print("\n[2] PDF 원문과 문항·유형·영역 대조")
    import warnings
    warnings.filterwarnings("ignore")
    import fitz
    pdf = next(p for p in P.PDF_CANDIDATES if p.exists())
    doc = fitz.open(str(pdf))
    check("PDF 30쪽", len(doc) == 30, len(doc))
    for r in (1, 2):
        sp = P.SPECS[r]
        orig_q = P.parse_questions(doc, sp["q"])
        orig_a = P.parse_answer_table(doc, sp["ans"])
        orig_e = P.parse_explanations(doc, sp["exp"])
        sub = [q for q in qs if q["round"] == "r%d" % r]
        check("r%d 문항 1~10 O/X · 11~40 4지선다" % r,
              all(q["type"] == ("ox" if i < 10 else "choice") for i, q in enumerate(sub)))
        stem_ok = opt_ok = ans_ok = exp_ok = area_ok = True
        for i, q in enumerate(sub, 1):
            oq = orig_q[i]
            if norm(q["stem"]) != norm(oq["stem"]):
                stem_ok = False
                print("    stem 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["stem"], oq["stem"]))
            if q["type"] == "choice":
                if [norm(x) for x in q["opts"]] != [norm(x) for x in oq["opts"]]:
                    opt_ok = False
                    print("    opts 불일치 r%d Q%d" % (r, i))
            want = 0 if orig_a[i] == "O" else (1 if orig_a[i] == "X" else P.SYMBOLS[orig_a[i]])
            if q["ans"] != want:
                ans_ok = False
                print("    ans 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["ans"], want))
            if norm(q["exp"]) != norm(orig_e[i]["exp"]):
                exp_ok = False
                print("    exp 불일치 r%d Q%d" % (r, i))
            if q["area"] != P.AREAS[r][i - 1]:
                area_ok = False
                print("    area 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["area"], P.AREAS[r][i - 1]))
        check("r%d 발문 40개 PDF와 완전 일치" % r, stem_ok)
        check("r%d 보기 30세트(120개) PDF와 완전 일치" % r, opt_ok)
        check("r%d 정답 40개 정답표와 완전 일치" % r, ans_ok)
        check("r%d 해설 40개 PDF 해설과 완전 일치" % r, exp_ok)
        check("r%d 정답표·해설 머리 기호 서로 일치 (3중 대조)" % r,
              all(orig_a[i] == orig_e[i]["sym"] for i in range(1, 41)))
        check("r%d 영역 40개 분류표와 일치" % r, area_ok)
        check("r%d 정답표 40개·해설 40개 수집" % r, len(orig_a) == 40 and len(orig_e) == 40)
        print("    r%d 영역 분포: %s" % (r, dict(Counter(q["area"] for q in sub))))
        ch = [q for q in sub if q["type"] == "choice"]
        print("    r%d 4지선다 정답 분포: %s" % (r, dict(Counter("①②③④"[q["ans"]] for q in ch))))
        print("    r%d O/X 정답: O %d · X %d" % (r, sum(1 for q in sub if q["type"] == "ox" and q["ans"] == 0),
                                               sum(1 for q in sub if q["type"] == "ox" and q["ans"] == 1)))

    print("\n[3] 문항 품질")
    for r in ("r1", "r2"):
        sub = [q for q in qs if q["round"] == r]
        check("%s 보기 구조(4지선다 4개·O/X 2개)" % r,
              all((len(q["opts"]) == 4 if q["type"] == "choice" else q["opts"] == ["O (그렇다)", "X (아니다)"])
                  and all(o.strip() for o in q["opts"]) for q in sub))
        check("%s 정답 인덱스 범위" % r, all(0 <= q["ans"] < len(q["opts"]) for q in sub))
        check("%s 해설 비어 있지 않음" % r, all(len(q["exp"].strip()) >= 8 for q in sub))
        stems = [re.sub(r"\s+", "", q["stem"]) for q in sub]
        check("%s 발문 중복 없음" % r, len(stems) == len(set(stems)))
        check("%s 4지선다 보기 4개 서로 다름" % r,
              all(len(set(re.sub(r"\s+", "", o) for o in q["opts"])) == 4 for q in sub if q["type"] == "choice"))

    print("\n[4] 요약본 구조")
    sm = d["summary"]
    check("요약 9장", len(sm) == 9, len(sm))
    check("장 id 고유", len(set(c["id"] for c in sm)) == len(sm))
    blocks_ok = True
    nsec = 0
    ntip = ntrap = ntable = 0
    for c in sm:
        check("'%s' 제목·섹션 존재" % c["title"], bool(c["title"]) and len(c["sections"]) > 0)
        for s in c["sections"]:
            nsec += 1
            if not s.get("t") or not s.get("blocks"):
                blocks_ok = False
            for b in s.get("blocks", []):
                k = b.get("k")
                if k not in ("p", "ul", "table", "tip", "trap"):
                    blocks_ok = False
                elif k == "table":
                    ntable += 1
                    if not (b.get("head") and b.get("rows")):
                        blocks_ok = False
                elif k == "tip":
                    ntip += 1
                    if not b.get("x"):
                        blocks_ok = False
                elif k == "trap":
                    ntrap += 1
                    if not b.get("x"):
                        blocks_ok = False
                elif k in ("p",) and not b.get("x"):
                    blocks_ok = False
                elif k == "ul" and not b.get("x"):
                    blocks_ok = False
    check("모든 섹션·블록 형식 정상", blocks_ok)
    print("    요약 %d장 · %d섹션 · 표 %d · TIP %d · 함정 %d" % (len(sm), nsec, ntable, ntip, ntrap))
    check("요약 핵심 키워드 포함",
          any("금융시장의 이해" in c["title"] for c in sm)
          and any("생명보험의 이해" in c["title"] for c in sm)
          and any("변액보험의 이해 (핵심)" in c["title"] for c in sm)
          and any("변액보험 상품별 구조" in c["title"] for c in sm)
          and any("펀드 운용과 기준가격 계산" in c["title"] for c in sm)
          and any("공시·예금자보호·세제·모집윤리" in c["title"] for c in sm)
          and any("함정과 공식 총정리" in c["title"] for c in sm)
          and any("시험 전날 체크" in c["title"] for c in sm))

    print("\n[5] 요약 원문 대조 — PDF 2~11·30쪽 핵심 문장")
    pages = list(range(1, 11)) + [29]   # 0-based: 2~11쪽, 30쪽
    raw = nospace("".join(doc[i].get_text() or "" for i in pages))
    key_sentences = [
        "생명보험협회 (변액보험 판매자격시험)",
        "실제 시험문제와 정답은 협회가 비공개로 관리합니다",
        "예금보호한도는 2025년 9월 1일부터 1억원으로 상향된 기준을 반영",
        "직접금융: 자금 수요자가 주식·채권을 발행해 투자자에게 직접 조달",
        "주가수익비율(PER)",
        "만기가 길수록, 표면금리가 낮을수록 금리 변화에 대한 가격 민감도(듀레이션)가 큼",
        "베타: 시장 대비 변동성",
        "대수의 법칙: 관찰 대상이 많을수록 실제 발생률이 예상 확률에 가까워짐",
        "청약철회: 보험증권을 받은 날부터 15일 이내(청약일부터 30일 이내) 철회 가능",
        "품질보증해지: 약관·청약서 부본 미교부, 중요내용 미설명, 자필서명 미이행 시 청약일부터 3개월 이내 해지 가능",
        "변액보험은 납입보험료의 일부를 특별계정에 투입해 주식·채권 등에 투자",
        "특별계정 자산은 회사의 일반계정 및 다른 특별계정과 분리해 운용·관리합니다",
        "기본보험계약: 특별계정 실적과 관계없이 보장하는 부분으로, 최저보증금액 산정의 기초",
        "납입보험료 − 사업비(계약체결·계약관리비용) − 위험보험료 − 특약보험료 = 특별계정 투입액",
        "최저사망보험금 보증 (GMDB)",
        "최저연금적립금 보증 (GMAB)",
        "최저종신연금액 보증 (GMIB)",
        "최저인출금 보증 (GMWB)",
        "적립금에서 매월 차감되는 금액 = 위험보험료 + 계약체결비용 + 계약관리비용(유지비용) + 특약보험료 + 보증비용",
        "펀드변경",
        "보험료 평균분할투자",
        "기준가격 = 특별계정 순자산액 ÷ 총좌수 × 1,000",
        "누적수익률 = (현재 기준가격 − 1,000) ÷ 1,000 × 100",
        "보험료 투입·펀드변경·인출·해지 시에는 신청 시점이 아니라 약관에서 정한 적용 기준가격(통상 요구일+제2영업일 등)으로 처리",
        "금융회사별 1인당 원금과 소정이자 합쳐 1억원 (2025.9.1 상향)",
        "저축성보험 보험차익은 원칙적으로 이자소득 과세",
        "적합성 원칙: 고객의 투자성향·재무상황에 맞는 상품 권유",
        "특별계정 자산평가는 매월, 결산은 매년 실시한다. (→ 매일·매일)",
        "누적수익률 = (기준가격 − 1,000) ÷ 1,000 × 100",
        "투자위험은 계약자 부담, 해약환급금 원금 미달 가능",
        "시험장 팁",
    ]
    summary_ns = nospace(json.dumps(sm, ensure_ascii=False).replace("**", ""))
    miss_raw = [s for s in key_sentences if nospace(s) not in raw]
    miss_sum = [s for s in key_sentences if nospace(s) not in summary_ns]
    check("PDF 원문에 핵심 문장 존재 (%d개)" % len(key_sentences), not miss_raw, miss_raw[:5])
    check("요약본에 PDF 핵심 문장 모두 반영 (%d개)" % len(key_sentences), not miss_sum, miss_sum[:5])
    doc.close()

    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
