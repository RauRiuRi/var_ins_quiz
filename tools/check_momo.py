#!/usr/bin/env python3
"""모모(v1.9) 데이터 전수 점검 — data/momo.js ↔ PDF 원문·정답표·해설 100% 대조."""
import importlib.util
import json
import pathlib
import re
import warnings
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data" / "momo.js"

spec = importlib.util.spec_from_file_location("parse_momo_pdf", HERE / "parse_momo_pdf.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

FAIL = []


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name)


def load_js(path):
    s = path.read_text(encoding="utf-8")
    m = re.search(r"window\.VAR_INS_DATA\.momo\s*=\s*", s)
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
    check("id momo", d["id"] == "momo")
    check("hideParts true", d.get("hideParts") is True)
    check("라운드 2개 — 1회차·2회차", [r["name"] for r in d["rounds"]] == ["1회차", "2회차"],
          [r["name"] for r in d["rounds"]])
    check("문항 80개", len(qs) == 80, len(qs))
    ids = [q["id"] for q in qs]
    check("문항 id 고유", len(ids) == len(set(ids)))
    check("회차별 40문항", Counter(q["round"] for q in qs) == {"r1": 40, "r2": 40},
          dict(Counter(q["round"] for q in qs)))

    print("\n[2] PDF 원문과 문항·보기·정답·해설·영역 3중 대조")
    warnings.filterwarnings("ignore")
    import fitz
    pdf = next(p for p in P.PDF_CANDIDATES if p.exists())
    doc = fitz.open(str(pdf))
    check("PDF 17쪽", len(doc) == 17, len(doc))
    specs = {1: {"q": [1, 2, 3, 4, 5], "ans": 11, "exp": [11, 12, 13]},
             2: {"q": [6, 7, 8, 9, 10], "ans": 14, "exp": [14, 15, 16]}}
    for r in (1, 2):
        sp = specs[r]
        orig_q = P.parse_questions(doc, sp["q"])
        orig_a = P.parse_answer_table(doc, sp["ans"])
        orig_e = P.parse_explanations(doc, sp["exp"])
        sub = [q for q in qs if q["round"] == "r%d" % r]
        stem_ok = opt_ok = ans_ok = exp_ok = area_ok = head_ok = True
        for i, q in enumerate(sub, 1):
            oq = orig_q[i]
            if norm(q["stem"]) != norm(oq["stem"]):
                stem_ok = False
                print("    stem 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["stem"], oq["stem"]))
            if q["type"] != oq["type"]:
                opt_ok = False
                print("    type 불일치 r%d Q%d" % (r, i))
            if q["type"] == "choice":
                if [norm(x) for x in q["opts"]] != [norm(x) for x in oq["opts"]]:
                    opt_ok = False
                    print("    opts 불일치 r%d Q%d" % (r, i))
            want = 0 if orig_a[i] == "O" else (1 if orig_a[i] == "X" else P.SYMBOLS[orig_a[i]])
            if q["ans"] != want:
                ans_ok = False
                print("    ans 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["ans"], want))
            e = orig_e[i]
            if e["sym"] != orig_a[i]:
                head_ok = False
                print("    정답표≠해설머리 r%d Q%d: %s ≠ %s" % (r, i, orig_a[i], e["sym"]))
            if q["type"] == "choice" and e["ans_text"] and P.norm(e["ans_text"]) != P.norm(q["opts"][q["ans"]]):
                head_ok = False
                print("    해설 정답 문구≠보기 r%d Q%d" % (r, i))
            if norm(q["exp"]) != norm(e["exp"]):
                exp_ok = False
                print("    exp 불일치 r%d Q%d: %r ≠ %r" % (r, i, q["exp"], e["exp"]))
            if q["area"] != oq["area"] or q["area"] != e["area"]:
                area_ok = False
                print("    area 불일치 r%d Q%d" % (r, i))
        check("r%d 발문 40개 PDF와 완전 일치" % r, stem_ok)
        check("r%d 유형·보기 40세트 PDF와 완전 일치" % r, opt_ok)
        check("r%d 정답 40개 PDF 정답표와 완전 일치" % r, ans_ok)
        check("r%d 해설 머리 '정답'·정답 문구가 정답표·보기와 일치" % r, head_ok)
        check("r%d 해설 40개 PDF 해설과 완전 일치" % r, exp_ok)
        check("r%d 영역: 문제 장 태그=해설 장 태그=데이터" % r, area_ok)
        want_type = {"ox": 11, "choice": 29}
        check("r%d 유형 O/X 11 · 4지선다 29 (PDF 머리말)" % r,
              dict(Counter(q["type"] for q in sub)) == want_type,
              dict(Counter(q["type"] for q in sub)))
        want_area = {"제1장": 10, "제2장": 6, "제3장": 16, "제4장": 8}
        check("r%d 영역 제1장 10·제2장 6·제3장 16·제4장 8 (PDF 머리말)" % r,
              dict(Counter(q["area"] for q in sub)) == want_area,
              dict(Counter(q["area"] for q in sub)))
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
    check("요약 6장", len(sm) == 6, len(sm))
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
          any("시험 한눈에 보기" in json.dumps(c, ensure_ascii=False) for c in sm)
          and any("한눈에 보는 숫자 암기표" in json.dumps(c, ensure_ascii=False) for c in sm)
          and any("헷갈리는 포인트 TOP 7" in json.dumps(c, ensure_ascii=False) for c in sm)
          and any("예금자보호제도" in json.dumps(c, ensure_ascii=False) for c in sm))

    print("\n" + ("ALL PASS" if not FAIL else "FAIL %d: %s" % (len(FAIL), FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
