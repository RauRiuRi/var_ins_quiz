#!/usr/bin/env python3
"""버드(Bird) PDF — 변액보험 시험 핵심 요약과 실전연습 2회 → tools/bird_q.json

원본: attachments/2026-12-22/변액보험 시험 핵심 요약과 실전연습 2회-*.pdf (21쪽)
  · 모의고사 1회 문제 7~9쪽 / 정답표 10쪽 / 문항별 해설 11~12쪽
  · 모의고사 2회 문제 14~16쪽 / 정답표 17쪽 / 문항별 해설 18~19쪽
  · 정답표·해설·문항 수를 서로 대조해 80문항(1회 40 + 2회 40)을 만든다.
사용: python3 tools/parse_bird_pdf.py [--show]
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
OUT = HERE / "bird_q.json"
PDF_CANDIDATES = [
    ROOT.parent / "attachments" / "2026-12-22" / "변액보험 시험 핵심 요약과 실전연습 2회-3ce9159b4dec406e8f755ec7004a19f1.pdf",
]
ANSWERS = {"O", "X", "①", "②", "③", "④"}
SYMBOLS = {"①": 0, "②": 1, "③": 2, "④": 3}
EXAM = {"items": 40, "minutes": 60, "pass": 70, "perItem": 2.5, "passText": "100점 만점 70점 이상"}
ROUNDS = [{"id": "r1", "name": "1회차", "sub": "40문항"}, {"id": "r2", "name": "2회차", "sub": "40문항"}]


def page_blocks(doc, pno):
    """0-based page → blocks sorted top-to-bottom (reading order)."""
    out = []
    for b in doc[pno].get_text("blocks"):
        x0, y0, x1, y1, txt = b[0], b[1], b[2], b[3], b[4]
        t = (txt or "").strip()
        if t:
            out.append((y0, x0, t))
    out.sort(key=lambda x: (round(x[0] / 2), x[1]))
    return [t for _, _, t in out]


def is_noise(t):
    if re.fullmatch(r"\d+\s*/\s*\d+", t.replace("\n", " ").strip()):
        return True
    if t.replace("\n", " ").strip() == "번호 문제":
        return True
    if t.replace("\n", " ").strip() == "번호 이유와 복습 영역":
        return True
    return False


def clean(s):
    s = s.replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("O/ X", "O/X").replace("O /X", "O/X").replace("O / X", "O/X")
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
            m = re.match(r"^(\d{1,2})\n(.*)$", t, re.S)
            expected = len(items) + 1
            if m and int(m.group(1)) == expected and cur_no != expected:
                cur_no = expected
                cur = {"num": expected, "raw": m.group(2)}
                items[expected] = cur
            elif cur is not None:
                cur["raw"] += "\n" + t
    if len(items) != 40:
        raise SystemExit("문제 40개를 찾지 못했습니다: %d" % len(items))
    parsed = {}
    for n in range(1, 41):
        text = clean(items[n]["raw"])
        if n <= 20:
            if not text.endswith("O/X"):
                raise SystemExit("Q%d: O/X 표시가 없습니다 — %r" % (n, text[-40:]))
            stem = text[:-3].strip()
            parsed[n] = {"type": "ox", "stem": stem}
        else:
            if "①" not in text:
                raise SystemExit("Q%d: 보기 표시가 없습니다 — %r" % (n, text[-60:]))
            head = text.split("①", 1)[0].strip()
            rest = "①" + text.split("①", 1)[1]
            parts = re.split(r"(?=[①②③④])", rest)
            parts = [p.strip() for p in parts if p.strip()]
            opts = []
            for k, p in enumerate(parts):
                sym = "①②③④"[k]
                if not p.startswith(sym):
                    raise SystemExit("Q%d: 보기 순서가 어긋났습니다 — %r" % (n, p[:30]))
                opts.append(p[1:].strip())
            if len(opts) != 4 or any(not o for o in opts):
                raise SystemExit("Q%d: 보기가 4개가 아닙니다 — %r" % (n, opts))
            parsed[n] = {"type": "choice", "stem": head, "opts": opts}
    return parsed


def parse_answer_table(doc, pno):
    tokens = []
    for t in page_blocks(doc, pno):
        tokens.extend(t.split())
    ans = {}
    for i, tok in enumerate(tokens):
        if re.fullmatch(r"\d{1,2}", tok) and i + 1 < len(tokens):
            n = int(tok)
            if 1 <= n <= 40 and tokens[i + 1] in ANSWERS and n not in ans:
                ans[n] = tokens[i + 1]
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
            m = re.match(r"^(\d{1,2})\n(.*)$", t, re.S)
            expected = len(items) + 1
            if m and int(m.group(1)) == expected and cur_no != expected:
                cur_no = expected
                cur = {"num": expected, "raw": m.group(2)}
                items[expected] = cur
            elif cur is not None:
                cur["raw"] += " " + t.replace("\n", " ")
    if len(items) != 40:
        raise SystemExit("해설 40개를 찾지 못했습니다: %d" % len(items))
    out = {}
    for n in range(1, 41):
        text = clean(items[n]["raw"])
        if "복습:" not in text:
            raise SystemExit("Q%d: 복습 영역이 없습니다 — %r" % (n, text))
        exp, review = text.split("복습:", 1)
        review = review.strip().rstrip(".")
        if "해당 문항의 영역" in review or "응시 안내" in review:
            area = "응시 안내"
        elif "3장과 4장" in review:
            area = "제4장"          # 판매 설명 문항 — PDF 해설은 복습: 3장과 4장
        else:
            mm = re.search(r"([1-4])장", review)
            if not mm:
                raise SystemExit("Q%d: 복습 영역 해석 실패 — %r" % (n, review))
            area = "제%s장" % mm.group(1)
        out[n] = {"exp": exp.strip(), "review": review, "area": area}
    return out


def main():
    show = "--show" in sys.argv
    pdf = next((p for p in PDF_CANDIDATES if p.exists()), None)
    if pdf is None:
        raise SystemExit("PDF를 찾지 못했습니다")
    doc = fitz.open(str(pdf))
    if len(doc) != 21:
        raise SystemExit("예상한 21쪽이 아닙니다: %d" % len(doc))
    specs = {1: {"q": [6, 7, 8], "ans": 9, "exp": [10, 11]},
             2: {"q": [13, 14, 15], "ans": 16, "exp": [17, 18]}}
    qs = []
    report = {}
    for r, sp in specs.items():
        questions = parse_questions(doc, sp["q"])
        answers = parse_answer_table(doc, sp["ans"])
        expl = parse_explanations(doc, sp["exp"])
        for n in range(1, 41):
            q = questions[n]
            a = answers[n]
            if q["type"] == "ox":
                if a not in ("O", "X"):
                    raise SystemExit("r%d Q%d: O/X 문항인데 정답표가 %s" % (r, n, a))
                ans_idx = 0 if a == "O" else 1
                opts = ["O (그렇다)", "X (아니다)"]
                qtype = "ox"
            else:
                if a not in SYMBOLS:
                    raise SystemExit("r%d Q%d: 4지선다 문항인데 정답표가 %s" % (r, n, a))
                ans_idx = SYMBOLS[a]
                opts = q["opts"]
                qtype = "choice"
            exp = expl[n]["exp"]
            if len(exp) < 8:
                raise SystemExit("r%d Q%d: 해설이 너무 짧습니다 — %r" % (r, n, exp))
            qs.append({
                "id": "bird-r%d-%02d" % (r, n),
                "round": "r%d" % r,
                "area": expl[n]["area"],
                "type": qtype,
                "stem": q["stem"],
                "opts": opts,
                "ans": ans_idx,
                "exp": exp,
            })
        report[r] = {"answers": answers, "areas": [expl[n]["area"] for n in range(1, 41)]}
        if show:
            print("\n" + "=" * 30, "모의고사 %d회" % r, "=" * 30)
            for n in range(1, 41):
                q = questions[n]
                ex = expl[n]
                print("%2d [%s|%s] 정답=%s(%d) %s" % (n, "O/X" if q["type"] == "ox" else "4지선다", ex["area"],
                                                    answers[n], (0 if answers[n] == "O" else 1) if q["type"] == "ox" else SYMBOLS[answers[n]],
                                                    q["stem"]))
                if q["type"] == "choice":
                    for k, o in enumerate(q["opts"]):
                        print("      %d) %s" % (k + 1, o))
                print("      exp:", ex["exp"])
    data = {"id": "bird", "exam": EXAM, "rounds": ROUNDS, "hideParts": True, "questions": qs}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    for r in (1, 2):
        sub = [q for q in qs if q["round"] == "r%d" % r]
        print("r%d: %d문항 · 유형 %s · 영역 %s · 정답 %s" % (
            r, len(sub), dict(Counter(q["type"] for q in sub)),
            dict(Counter(q["area"] for q in sub)), dict(Counter(q["ans"] for q in sub))))
    print("wrote", OUT, len(qs), "questions")


if __name__ == "__main__":
    main()
