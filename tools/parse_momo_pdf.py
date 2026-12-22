#!/usr/bin/env python3
"""모모(Momo) PDF — 변액보험 모의고사 2회분 → tools/momo_q.json

원본: attachments/2026-12-22/변액보험_모의고사_2회-*.pdf (17쪽)
  · 모의고사 1회 문제 2~6쪽 / 정답·해설 12~14쪽
  · 모의고사 2회 문제 7~11쪽 / 정답·해설 15~17쪽
  · 질문에 붙은 장 태그(1장~4장), 정답표, 해설의 'N. 정답' 문구를 3중 대조한다.
사용: python3 tools/parse_momo_pdf.py [--show]
"""
import json
import pathlib
import re
import sys
import warnings

warnings.filterwarnings("ignore")
import fitz  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "momo_q.json"
PDF_CANDIDATES = [
    ROOT.parent / "attachments" / "2026-12-22" / "변액보험_모의고사_2회-73688b1860d54acf942a60953c797ae2.pdf",
]
ANSWERS = {"O", "X", "①", "②", "③", "④"}
SYMBOLS = {"①": 0, "②": 1, "③": 2, "④": 3}
AREA_TAG = re.compile(r"^(\d)장\s+")
EXAM = {"items": 40, "minutes": 60, "pass": 70, "perItem": 2.5, "passText": "100점 만점 70점 이상"}
ROUNDS = [{"id": "r1", "name": "1회차", "sub": "40문항"}, {"id": "r2", "name": "2회차", "sub": "40문항"}]

# PDF 줄바꿈이 단어 중간에서 일어난 곳 — 붙여 쓴다.
GLUE = [
    ("정지시 킨다", "정지시킨다"),
    ("추징되지 않 는다", "추징되지 않는다"),
    ("옳은 것 은?", "옳은 것은?"),
    ("계속 운용 하는", "계속 운용하는"),
    ("계약을 소멸 시킬", "계약을 소멸시킬"),
]


def page_blocks(doc, pno):
    out = []
    for b in doc[pno].get_text("blocks"):
        x0, y0, x1, y1, txt = b[0], b[1], b[2], b[3], b[4]
        t = (txt or "").strip()
        if t:
            out.append((y0, x0, t))
    out.sort(key=lambda x: (round(x[0] / 2), x[1]))
    return [t for _, _, t in out]


def is_noise(t):
    flat = t.replace("\n", " ").strip()
    if re.fullmatch(r"\d+\s*/\s*\d+", flat):
        return True
    if flat == "변액보험 모의고사 2회분":
        return True
    if re.fullmatch(r"모의고사 [12]회", flat):
        return True
    if flat.startswith("총 40문항 · 문항당 2.5점") or flat.startswith("으로 만든 예상문제"):
        return True
    if re.fullmatch(r"\(\s*O\s*\).*\(\s*X\s*\)", flat):
        return True
    return False


def smart_join(lines):
    s = " ".join(x.strip() for x in lines if x.strip())
    s = re.sub(r"\s+", " ", s).strip()
    for a, b in GLUE:
        s = s.replace(a, b)
    return s


def clean(s):
    s = s.replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(?<=\S)/\s+", "/", s)
    return s


def parse_questions(doc, pages):
    items = {}
    cur = None
    cur_no = None
    for pno in pages:
        for t in page_blocks(doc, pno):
            if is_noise(t):
                continue
            m = re.match(r"^(\d{1,2})\.\s+(.*)$", t, re.S)
            expected = len(items) + 1
            if m and int(m.group(1)) == expected and cur_no != expected:
                cur_no = expected
                cur = {"num": expected, "blocks": [t]}
                items[expected] = cur
            elif cur is not None:
                cur["blocks"].append(t)
    if len(items) != 40:
        raise SystemExit("문제 40개를 찾지 못했습니다: %d" % len(items))
    parsed = {}
    for n in range(1, 41):
        lines = []
        for b in items[n]["blocks"]:
            for ln in b.split("\n"):
                ln = ln.strip()
                if ln and not is_noise(ln):
                    lines.append(ln)
        ti = next((i for i, ln in enumerate(lines) if ln in ("O/X", "4지선다")), None)
        if ti is None:
            raise SystemExit("Q%d: 유형 표시가 없습니다 — %r" % (n, lines[:4]))
        qtype = "ox" if lines[ti] == "O/X" else "choice"
        if ti + 1 >= len(lines):
            raise SystemExit("Q%d: 장 태그가 없습니다" % n)
        mm = AREA_TAG.match(lines[ti + 1])
        if not mm:
            raise SystemExit("Q%d: 장 태그 해석 실패 — %r" % (n, lines[ti + 1]))
        area = "제%s장" % mm.group(1)
        stem_lines = lines[:ti]
        first = re.sub(r"^\d{1,2}\.\s*", "", stem_lines[0])
        stem = clean(smart_join([first] + stem_lines[1:]))
        out = {"type": qtype, "stem": stem, "area": area}
        if qtype == "choice":
            opts = []
            for ln in lines[ti + 2:]:
                if re.match(r"^[①②③④]", ln):
                    opts.append(ln[1:].strip())
                elif opts:
                    opts[-1] = smart_join([opts[-1], ln])
            opts = [clean(o) for o in opts]
            if len(opts) != 4 or any(not o for o in opts):
                raise SystemExit("Q%d: 보기가 4개가 아닙니다 — %r" % (n, opts))
            out["opts"] = opts
        else:
            extra = lines[ti + 2:]
            if extra:
                raise SystemExit("Q%d: O/X 문항 뒤에 불필요한 줄 — %r" % (n, extra))
        parsed[n] = out
    return parsed


def parse_answer_table(doc, pno):
    nums = None
    ans = {}
    for t in page_blocks(doc, pno):
        if t.strip() == "해설":
            break
        toks = t.split()
        if not toks:
            continue
        if all(re.fullmatch(r"\d{1,2}", x) for x in toks) and len(toks) == 10:
            nums = [int(x) for x in toks]
        elif nums and all(x in ANSWERS for x in toks) and len(toks) == len(nums):
            for n, a in zip(nums, toks):
                ans[n] = a
            nums = None
    if len(ans) != 40:
        raise SystemExit("정답표 40개를 찾지 못했습니다: %d (%s)" % (len(ans), sorted(set(range(1, 41)) - set(ans))))
    return ans


def parse_explanations(doc, pages):
    items = {}
    cur = None
    cur_no = None
    for pno in pages:
        for t in page_blocks(doc, pno):
            if is_noise(t):
                continue
            first = t.split("\n", 1)[0].strip()
            m = re.match(r"^(\d{1,2})\.\s*정답\s*([OX①-④])\s*(.*)$", first)
            expected = len(items) + 1
            if m and int(m.group(1)) == expected:
                cur_no = expected
                rest = t.split("\n", 1)[1] if "\n" in t else ""
                lines = [x.strip() for x in rest.split("\n") if x.strip()]
                cur = {"num": expected, "sym": m.group(2), "ans_text": m.group(3).strip(), "lines": lines}
                items[expected] = cur
            elif cur is not None:
                for ln in t.split("\n"):
                    ln = ln.strip()
                    if ln and not is_noise(ln):
                        cur["lines"].append(ln)
    if len(items) != 40:
        raise SystemExit("해설 40개를 찾지 못했습니다: %d" % len(items))
    out = {}
    for n in range(1, 41):
        lines = items[n]["lines"]
        if not lines or not AREA_TAG.match(lines[0]):
            raise SystemExit("Q%d: 해설 장 태그가 없습니다 — %r" % (n, lines[:2]))
        area = "제%s장" % AREA_TAG.match(lines[0]).group(1)
        body = clean(smart_join(lines[1:]))
        out[n] = {"sym": items[n]["sym"], "ans_text": items[n]["ans_text"], "area": area, "exp": body}
    return out


def norm(s):
    return re.sub(r"[\s,·]", "", s)


def main():
    show = "--show" in sys.argv
    pdf = next((p for p in PDF_CANDIDATES if p.exists()), None)
    if pdf is None:
        raise SystemExit("PDF를 찾지 못했습니다")
    doc = fitz.open(str(pdf))
    if len(doc) != 17:
        raise SystemExit("예상한 17쪽이 아닙니다: %d" % len(doc))
    specs = {1: {"q": [1, 2, 3, 4, 5], "ans": 11, "exp": [11, 12, 13]},
             2: {"q": [6, 7, 8, 9, 10], "ans": 14, "exp": [14, 15, 16]}}
    qs = []
    warn = []
    for r, sp in specs.items():
        questions = parse_questions(doc, sp["q"])
        answers = parse_answer_table(doc, sp["ans"])
        expl = parse_explanations(doc, sp["exp"])
        for n in range(1, 41):
            q = questions[n]
            a = answers[n]
            e = expl[n]
            if e["sym"] != a:
                raise SystemExit("r%d Q%d: 정답표(%s)와 해설 머리(%s)가 다릅니다" % (r, n, a, e["sym"]))
            if e["area"] != q["area"]:
                raise SystemExit("r%d Q%d: 문제 장 태그(%s)와 해설 장 태그(%s)가 다릅니다" % (r, n, q["area"], e["area"]))
            if q["type"] == "ox":
                if a not in ("O", "X"):
                    raise SystemExit("r%d Q%d: O/X 문항인데 정답표가 %s" % (r, n, a))
                ans_idx = 0 if a == "O" else 1
                opts = ["O (그렇다)", "X (아니다)"]
                if e["ans_text"]:
                    raise SystemExit("r%d Q%d: O/X 해설 머리에 보기 문구가 붙음 — %r" % (r, n, e["ans_text"]))
            else:
                if a not in SYMBOLS:
                    raise SystemExit("r%d Q%d: 4지선다 문항인데 정답표가 %s" % (r, n, a))
                ans_idx = SYMBOLS[a]
                opts = q["opts"]
                if e["ans_text"] and norm(e["ans_text"]) != norm(opts[ans_idx]):
                    warn.append("r%d Q%d: 해설 정답 문구(%r) ≠ 보기 %d(%r)" % (
                        r, n, e["ans_text"], ans_idx + 1, opts[ans_idx]))
            if len(e["exp"]) < 8:
                raise SystemExit("r%d Q%d: 해설이 너무 짧습니다 — %r" % (r, n, e["exp"]))
            qs.append({
                "id": "momo-r%d-%02d" % (r, n),
                "round": "r%d" % r,
                "area": q["area"],
                "type": q["type"],
                "stem": q["stem"],
                "opts": opts,
                "ans": ans_idx,
                "exp": e["exp"],
            })
        if show:
            print("\n" + "=" * 30, "모의고사 %d회" % r, "=" * 30)
            for n in range(1, 41):
                q = questions[n]
                print("%2d [%s|%s] 정답=%s(%d) %s" % (n, "O/X" if q["type"] == "ox" else "4지선다", q["area"],
                                                    answers[n], (0 if answers[n] == "O" else 1) if q["type"] == "ox" else SYMBOLS[answers[n]],
                                                    q["stem"]))
                if q["type"] == "choice":
                    for k, o in enumerate(q["opts"]):
                        print("      %d) %s" % (k + 1, o))
                print("      exp:", expl[n]["exp"])
    for w in warn:
        print("WARN", w)
    data = {"id": "momo", "exam": EXAM, "rounds": ROUNDS, "hideParts": True, "questions": qs}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    for r in (1, 2):
        sub = [q for q in qs if q["round"] == "r%d" % r]
        ch = [q for q in sub if q["type"] == "choice"]
        print("r%d: %d문항 · 유형 %s · 영역 %s · 정답 %s" % (
            r, len(sub), dict(Counter(q["type"] for q in sub)),
            dict(Counter(q["area"] for q in sub)), dict(Counter(q["ans"] for q in sub))))
        print("    4지선다 정답 분포:", dict(Counter(q["ans"] for q in ch)))
    print("wrote", OUT, len(qs), "questions")


if __name__ == "__main__":
    main()
