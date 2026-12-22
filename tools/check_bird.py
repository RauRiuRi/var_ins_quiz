#!/usr/bin/env python3
"""버드(v1.9) 데이터 전수 점검 — data/bird.js ↔ PDF 원문·정답표·해설 100% 대조."""
import importlib.util
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data" / "bird.js"

spec = importlib.util.spec_from_file_location("parse_bird_pdf", HERE / "parse_bird_pdf.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

FAIL = []


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name)


def load_js(path):
    s = path.read_text(encoding="utf-8")
    m = re.search(r"window\.VAR_INS_DATA\.bird\s*=\s*", s)
    body = s[m.end():].strip()
    if body.endswith(";"):
        body = body[:-1]
    return json.loads(body)


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    d = load_js(DATA)
    qs = d["questions"]
    print("[1] 기본 구조")
    check("id bird", d["id"] == "bird")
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
    check("PDF 21쪽", len(doc) == 21, len(doc))
    specs = {1: {"q": [6, 7, 8], "ans": 9, "exp": [10, 11]},
             2: {"q": [13, 14, 15], "ans": 16, "exp": [17, 18]}}
    for r in (1, 2):
        sp = specs[r]
        orig_q = P.parse_questions(doc, sp["q"])
        orig_a = P.parse_answer_table(doc, sp["ans"])
        orig_e = P.parse_explanations(doc, sp["exp"])
        sub = [q for q in qs if q["round"] == "r%d" % r]
        check("r%d 문항 1~20 O/X · 21~40 4지선다" % r,
              all(q["type"] == ("ox" if i < 20 else "choice") for i, q in enumerate(sub)))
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
            if q["area"] != orig_e[i]["area"]:
                area_ok = False
                print("    area 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["area"], orig_e[i]["area"]))
        check("r%d 발문 40개 PDF와 완전 일치" % r, stem_ok)
        check("r%d 보기 20세트(80개) PDF와 완전 일치" % r, opt_ok)
        check("r%d 정답 40개 PDF 정답표와 완전 일치" % r, ans_ok)
        check("r%d 해설 40개 PDF 해설과 완전 일치" % r, exp_ok)
        check("r%d 영역 40개 해설 '복습'과 일치" % r, area_ok)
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
    check("요약 7장", len(sm) == 7, len(sm))
    check("장 id 고유", len(set(c["id"] for c in sm)) == len(sm))
    blocks_ok = True
    nsec = 0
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
                elif k == "table" and not (b.get("head") and b.get("rows")):
                    blocks_ok = False
                elif k in ("p", "tip", "trap") and not b.get("x"):
                    blocks_ok = False
                elif k == "ul" and not b.get("x"):
                    blocks_ok = False
    check("모든 섹션·블록 형식 정상", blocks_ok)
    print("    요약 %d장 · %d섹션 · %s" % (len(sm), nsec, [c["title"] for c in sm]))
    check("요약 핵심 키워드 포함",
          any("특별계정 투자위험" in json.dumps(c, ensure_ascii=False) for c in sm)
          and any("예금자보호 대상과 한도" in json.dumps(c, ensure_ascii=False) for c in sm)
          and any("혼동하기 쉬운 개념 비교" in json.dumps(c, ensure_ascii=False) for c in sm)
          and any("자주 묻는 질문" in json.dumps(c, ensure_ascii=False) for c in sm))

    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
