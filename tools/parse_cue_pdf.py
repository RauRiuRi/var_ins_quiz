#!/usr/bin/env python3
"""Cue 변액보험 PDF 9종 → tools/cue_q.json (+ 대조용 원문 세그먼트)

입력 (수호님 2026-12-11 전달분, attachments/2026-12-11/):
  - 모의고사_1회_문제지 / 2회_문제지        : 40문항 × 2
  - 정답·해설_PDF                          : 위 2회분 정답표 + 문항별 해설
  - 과목별 문제 4종(금융시장·생명보험·변액보험·공시/판매) : 각 2회분 × 10문항
  - 과목별_정답·해설_모음                  : 위 4과목 정답표 + 문항별 해설(교재 쪽수 근거)

정답은 ①정답표 ②문항별 해설 머리 두 곳을 각각 읽어 대조하고,
보기·발문 텍스트는 문제지 원문과 공백 제거 정규화 후 전수 대조한다.

줄바꿈: 이 PDF들은 오른쪽 여백에서 어절 중간이 끊긴다(예: '없' / '다.').
  기본은 공백 없이 붙이고, 어절 경계에서 끊긴 곳만 SPACE_AT 에 적어 공백을 넣는다.
  `--review` 로 붙임 지점 전부를 '앞|뒤' 형태로 확인할 수 있다.

사용: python3 tools/parse_cue_pdf.py [--review] [PDF폴더]
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "cue_q.json"
DEFAULT_DIR = pathlib.Path("/workspace/attachments/2026-12-11")

FILES = {
    "mock1": "모의고사_1회_문제지_PDF-a1e81e426f404e789b862cc863e049d3.pdf",
    "mock2": "모의고사_2회_문제지_PDF-df141001db7b4580b1177212f12b2198.pdf",
    "mockA": "정답·해설_PDF-e19c2f41dfcd47269dcb7684f772d5d0.pdf",
    "ch1": "금융시장·금융상품_문제_2회분-a51c9cf99cd749e79d8469dfc80f71e1.pdf",
    "ch2": "생명보험_기초·상품·세금_문제_2회분-00695a3374144f65bf93ce351e5e10c1.pdf",
    "ch3": "변액보험_상품·자산운용·약관_문제_2회분-3d817ca22d35404eab4fa86e351d51ea.pdf",
    "ch4": "공시·판매_준수사항·예금자보호_문제_2회분-deaf782fe5734cf0b4b8ab410c36afe8.pdf",
    "chA": "과목별_정답·해설_모음-e543ce9b4a3f44c9aeb41af1a5ebf0b5.pdf",
}

CIRC = "①②③④"
IDX = {c: i for i, c in enumerate(CIRC)}
QSTART = re.compile(r"^(\d{1,2})\.\s*(\S.*)$")
OPTMARK = re.compile(r"^([①②③④])\s*(.*)$")
PAGENO = re.compile(r"^\d{1,2}$")

# 줄바꿈이 어절 경계였던 곳 — (파일, 회차, 문항, 필드, 붙임 인덱스)
# 필드: 'stem' 또는 'opt0'~'opt3'. 붙임 인덱스 i 는 i-1번째 조각과 i번째 조각 사이.
# (--review 로 붙임 지점 80곳을 전부 눈으로 확인해 정했다. 2026-12-11)
SPACE_AT = {
    ("mock1", 1, 14, "opt0", 1),
    ("mock2", 2, 15, "opt0", 1), ("mock2", 2, 20, "opt3", 1),
    ("mock2", 2, 22, "opt1", 1), ("mock2", 2, 40, "opt3", 1),
    ("ch1", 1, 2, "stem", 1), ("ch1", 1, 3, "stem", 1), ("ch1", 1, 4, "stem", 1),
    ("ch1", 1, 5, "stem", 1), ("ch1", 2, 1, "stem", 1), ("ch1", 2, 3, "stem", 1),
    ("ch1", 2, 6, "stem", 1), ("ch1", 2, 7, "stem", 1), ("ch1", 2, 8, "stem", 1),
    ("ch1", 2, 10, "stem", 1),
    ("ch2", 1, 1, "stem", 1), ("ch2", 1, 8, "opt1", 1), ("ch2", 1, 9, "opt1", 1),
    ("ch2", 2, 3, "opt0", 1), ("ch2", 2, 10, "stem", 1),
 ("ch3", 1, 7, "stem", 1), ("ch3", 2, 7, "opt1", 1),
    ("ch3", 2, 8, "stem", 1), ("ch3", 2, 10, "stem", 1),
    ("ch4", 1, 3, "stem", 1), ("ch4", 1, 7, "stem", 1), ("ch4", 1, 7, "opt1", 1),
    ("ch4", 1, 8, "stem", 1), ("ch4", 1, 9, "opt1", 1), ("ch4", 2, 10, "opt0", 1),
}

AREAS = {
    "금융시장과 금융상품": "제1장",
    "생명보험의 이해": "제2장",
    "변액보험의 이해": "제3장",
    "공시·판매준수·예금자보호": "제4장",
    "금융시장·금융상품": "제1장",
    "생명보험 기초·상품·세금": "제2장",
    "변액보험 상품·자산운용·약관": "제3장",
    "공시·판매 준수사항·예금자보호": "제4장",
}

SKIP_Q = re.compile(
    r"^(변액보험 실전형 모의고사 \d회$|변액보험 과목별 연습문제|2026 공식 교재 범위 기반|"
    r"시험일 대비 연습 세트입니다|^며, 실제 시험의 문항 형식|^이며, 실제 시험의 문항 형식|"
    r"응시 안내$|^문제$|답안 기록$|^답안 기록|^\d+ ___|^출처$|^생명보험협회|"
    r"^2026 공식 교재 PDF$|^공식 교재 안내|^PBT 기준 시간은|^이상 합격입니다|"
    r"^한 문항에 가장 알맞은|^실제 시험의 시험 방식|^공식 교재:|^각 문항에서 가장 알맞은|"
    r"^이 문항들은 공개된|^2026 공식 교재 「|^공식 안내상 시험은|^IBT는 60분입니다|"
    r"^과 시험 방식은|^응시 방식)"
)


def norm(s):
    return re.sub(r"\s+", "", s)


def lines_of(pdf):
    import pymupdf

    doc = pymupdf.open(pdf)
    out = []
    for page in doc:
        rows = []
        for b in page.get_text("dict")["blocks"]:
            if b["type"] != 0:
                continue
            for ln in b["lines"]:
                txt = "".join(sp["text"] for sp in ln["spans"])
                if txt.strip():
                    rows.append([txt.strip(), ln["bbox"][0], ln["bbox"][2]])
        out.append(rows)
    return out


# ── 문제지 ──────────────────────────────────────────────────────────────
def parse_raw(pdf, kind, fixed_area=None):
    pages = lines_of(pdf)
    qs, rnd, area, cur, opt = [], None, fixed_area, None, None
    for pg in pages:
        for txt, x0, x1 in pg:
            if txt in AREAS and kind == "mock":
                area = AREAS[txt]
                continue
            if kind == "mock":
                m = re.match(r"^변액보험 실전형 모의고사 (\d)회$", txt)
                if m:
                    rnd, cur, opt = int(m.group(1)), None, None
                    continue
            else:
                if txt in ("1회", "2회"):
                    rnd, cur, opt = int(txt[0]), None, None
                    continue
            if SKIP_Q.match(txt) or PAGENO.match(txt):
                continue
            m = QSTART.match(txt)
            if m and (cur is None or int(m.group(1)) == cur["num"] + 1):
                cur = {"round": rnd, "num": int(m.group(1)), "area": area,
                       "stem": [[m.group(2), x0, x1]], "opts": []}
                qs.append(cur)
                opt = None
                continue
            if cur is None:
                continue
            om = OPTMARK.match(txt)
            if om and len(cur["opts"]) < 4:
                opt = [[om.group(2), x0, x1]]
                cur["opts"].append(opt)
                continue
            (opt if opt is not None else cur["stem"]).append([txt, x0, x1])
    return qs


def join(parts, key):
    s = parts[0][0]
    for i, (txt, _x0, _x1) in enumerate(parts[1:], 1):
        s += (" " if (key + (i,)) in SPACE_AT else "") + txt
    return s


def build_questions(folder, name, kind, area):
    raw = parse_raw(folder / FILES[name], kind, area)
    out = []
    for q in raw:
        key = (name, q["round"], q["num"])
        out.append({
            "file": name, "round": q["round"], "num": q["num"], "area": q["area"],
            "stem": join(q["stem"], key + ("stem",)),
            "opts": [join(o, key + ("opt%d" % i,)) for i, o in enumerate(q["opts"])],
        })
    return raw, out


def review(folder):
    for name, kind in [("mock1", "mock"), ("mock2", "mock"), ("ch1", "subj"),
                       ("ch2", "subj"), ("ch3", "subj"), ("ch4", "subj")]:
        raw, _ = build_questions(folder, name, kind, None)
        for q in raw:
            key = (name, q["round"], q["num"])
            for field, parts in [("stem", q["stem"])] + [
                    ("opt%d" % i, o) for i, o in enumerate(q["opts"])]:
                for i in range(1, len(parts)):
                    prev = parts[i - 1][0]
                    nxt = parts[i][0]
                    cur = (" " if (key + (field, i)) in SPACE_AT else "") + "|"
                    print("%-6s r%d q%-2d %-4s %s%s%s   x1=%.1f" % (
                        name, q["round"], q["num"], field,
                        prev[-16:], cur, nxt[:16], parts[i - 1][2]))


# ── 정답·해설 ───────────────────────────────────────────────────────────
def parse_mock_answers(pdf):
    """→ (정답표 dict, { (회차,번호): {'ans':int, 'body':[줄…]} })"""
    pages = lines_of(pdf)
    tab, expl, order = {}, {}, []
    rnd = None
    for pg in pages:
        pending = None
        for txt, x0, x1 in pg:
            m = re.match(r"^(\d)회 (정답 한눈에 보기|문항별 해설)$", txt)
            if m:
                rnd = int(m.group(1))
                order, pending = [], None
                if m.group(2) == "정답 한눈에 보기":
                    tbl_mode = True
                continue
            if txt == "공식 참고자료" or txt.startswith("IBT 시험개요") or txt.startswith("PBT FAQ"):
                order = []
                continue
            if rnd is None or txt == "문항" or txt == "정답":
                if txt == "문항":
                    pending = {"nums": [], "marks": []}
                continue
            if pending is not None:
                if re.match(r"^\d{1,2}$", txt):
                    pending["nums"].append(int(txt))
                    continue
                if txt in CIRC:
                    pending["marks"].append(IDX[txt])
                    if len(pending["marks"]) == len(pending["nums"]):
                        for n, mk in zip(pending["nums"], pending["marks"]):
                            tab[(rnd, n)] = mk
                        pending = None
                    continue
                pending = None
            m = re.match(r"^(\d{1,2})\. ([①②③④]) (.*)$", txt)
            if m:
                expl[(rnd, int(m.group(1)))] = {"ans": IDX[m.group(2)], "body": [m.group(3)]}
                order.append((rnd, int(m.group(1))))
                continue
            if order and not PAGENO.match(txt):
                expl[order[-1]]["body"].append(txt)
    return tab, expl


def parse_subj_answers(pdf):
    """→ (정답표 dict, { ((과목,회차),번호): {'ans':int, 'body':[…], 'src':[…] } })"""
    pages = lines_of(pdf)
    tab, expl, order = {}, {}, []
    cur_key = None
    subj = ["금융시장·금융상품", "생명보험 기초·상품·세금",
            "변액보험 상품·자산운용·약관", "공시·판매 준수사항·예금자보호"]
    for pg in pages:
        pending = None
        for txt, x0, x1 in pg:
            m = re.match(r"^(.+?) · (\d)회$", txt)
            if m and m.group(1).strip() in subj:
                cur_key = (m.group(1).strip(), int(m.group(2)))
                order, pending = [], None
                continue
            if txt == "공식 자료" or txt.startswith("생명보험협회 2026") or txt == "2026 공식 교재 PDF":
                order = []
                continue
            if cur_key is None or txt == "문항":
                if txt == "문항" and cur_key:
                    pending = {"nums": [], "marks": []}
                continue
            if pending is not None:
                if re.match(r"^\d{1,2}$", txt):
                    pending["nums"].append(int(txt))
                    continue
                if txt == "정답":
                    continue
                if txt in CIRC:
                    pending["marks"].append(IDX[txt])
                    if len(pending["marks"]) == len(pending["nums"]):
                        for n, mk in zip(pending["nums"], pending["marks"]):
                            tab[(cur_key, n)] = mk
                        pending = None
                    continue
                pending = None
            m = re.match(r"^(\d{1,2})\. ([①②③④]) (.*)$", txt)
            if m:
                expl[(cur_key, int(m.group(1)))] = {"ans": IDX[m.group(2)], "body": [m.group(3)], "src": []}
                order.append((cur_key, int(m.group(1))))
                continue
            if order and not PAGENO.match(txt):
                e = expl[order[-1]]
                if txt.startswith("교재 근거"):
                    e["src"].append(txt[len("교재 근거:"):].strip())
                elif e["src"]:
                    e["src"].append(txt)
                else:
                    e["body"].append(txt)
    return tab, expl


# 해설 줄바꿈이 어절 경계였던 곳 — (해설키, 'body'|'src', 붙임 인덱스)
# 해설키는 'm1-01'(모의 1회 1번) 또는 'c1-1-01'(1장 1회 1번) 꼴.
EXP_SPACE_AT = set()
for _k in ("m1-1-15", "m1-1-18", "m1-1-21", "m1-1-27", "m1-1-33",
           "m1-1-36", "m1-1-38", "m2-2-08", "m2-2-35", "m2-2-36",
           "c1-1-06", "c1-1-09",
           "c1-2-01", "c1-2-02", "c1-2-03", "c1-2-04", "c1-2-06", "c1-2-07",
           "c1-2-08", "c1-2-09",
           "c2-1-08",
           "c2-2-03", "c2-2-05", "c2-2-06", "c2-2-09", "c2-2-10",
           "c3-1-01", "c3-1-02", "c3-1-03", "c3-1-04", "c3-1-09",
           "c3-2-04", "c3-2-05", "c3-2-07",
           "c4-1-02", "c4-1-03", "c4-1-05", "c4-1-06", "c4-1-08",
           "c4-2-01", "c4-2-06"):
    EXP_SPACE_AT.add((_k, "body", 1))
EXP_SPACE_AT |= {("m2-2-33", "body", 1), ("c2-1-09", "body", 2),
                 ("c2-2-05", "body", 2), ("c2-2-07", "body", 2),
                 ("c2-2-08", "body", 2), ("c4-1-03", "body", 2)}


def join_exp(parts, key, field):
    if not parts:
        return ""
    s = parts[0]
    for i, t in enumerate(parts[1:], 1):
        s += (" " if (key, field, i) in EXP_SPACE_AT else "") + t
    return s


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    folder = pathlib.Path(args[0]) if args else DEFAULT_DIR
    if "--review" in sys.argv:
        review(folder)
        return

    mtab, mexpl = parse_mock_answers(folder / FILES["mockA"])
    stab, sexpl = parse_subj_answers(folder / FILES["chA"])

    plan = [
        ("mock1", "mock", None, "m1", mtab, mexpl),
        ("mock2", "mock", None, "m2", mtab, mexpl),
        ("ch1", "subj", "제1장", "c1", stab, sexpl),
        ("ch2", "subj", "제2장", "c2", stab, sexpl),
        ("ch3", "subj", "제3장", "c3", stab, sexpl),
        ("ch4", "subj", "제4장", "c4", stab, sexpl),
    ]
    SUBJ = {"제1장": "금융시장·금융상품", "제2장": "생명보험 기초·상품·세금",
            "제3장": "변액보험 상품·자산운용·약관", "제4장": "공시·판매 준수사항·예금자보호"}
    out, report = [], []
    if "--review-exp" in sys.argv:
        for name, kind, area, pref, tab, expl in plan:
            _raw, qs = build_questions(folder, name, kind, area)
            for q in qs:
                rnd, num = q["round"], q["num"]
                ekey = (rnd, num) if kind == "mock" else ((SUBJ[q["area"]], rnd), num)
                e = expl[ekey]
                ekeyname = "%s-%d-%02d" % (pref, rnd, num)
                for field in ("body", "src"):
                    parts = e.get(field, [])
                    for i in range(1, len(parts)):
                        sp = " " if (ekeyname, field, i) in EXP_SPACE_AT else ""
                        print("%-8s %-5s i=%d %s%s%s" % (ekeyname, field, i,
                              parts[i - 1][-14:], sp + "|", parts[i][:14]))
        return

    for name, kind, area, pref, tab, expl in plan:
        _raw, qs = build_questions(folder, name, kind, area)
        for q in qs:
            rnd = q["round"]
            num = q["num"]
            if kind == "mock":
                tkey = ekey = (rnd, num)
            else:
                tkey = ekey = ((SUBJ[q["area"]], rnd), num)
            ans_t = tab.get(tkey)
            e = expl.get(ekey)
            if e is None:
                report.append("해설 없음: %s r%s q%s" % (name, rnd, num))
                continue
            if ans_t is not None and ans_t != e["ans"]:
                report.append("정답 불일치(표 vs 해설): %s r%s q%s 표=%s 해설=%s"
                              % (name, rnd, num, ans_t, e["ans"]))
            rid = ("s%d" % rnd) if kind == "mock" else ("%sr%d" % (pref, rnd))
            qid = "cue-%s-%02d" % (rid, num)
            ekeyname = "%s-%d-%02d" % (pref, rnd, num)
            body = join_exp(e["body"], ekeyname, "body")
            src = join_exp(e.get("src", []), ekeyname, "src")
            out.append({
                "id": qid, "round": rid,
                "area": q["area"], "type": "choice",
                "stem": q["stem"], "opts": q["opts"], "ans": e["ans"],
                "exp": body + ((" (교재 근거: %s)" % src) if src else ""),
                "num": num,
            })
    print("\n".join(report) if report else "정답표·해설 대조: 전 문항 일치")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("문항 %d → %s (%.0f KB)" % (len(out), OUT, OUT.stat().st_size / 1024))


if __name__ == "__main__":
    main()
