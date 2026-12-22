#!/usr/bin/env python3
"""뮤즈(Muse) PDF — 변액보험 요약집과 기출문제 2회차 → tools/muse_q.json

원본: attachments/2026-12-22/변액보험 요약집과 기출문제 2회차-*.pdf (30쪽)
  · 요약 2~11쪽 + 시험 전날 체크 30쪽 (tools/muse_summary.json 으로 손 구조화)
  · 모의고사 1회: 답안지 12쪽 / 문제 13~17쪽 / 정답표 18쪽 / 해설 19~20쪽
  · 모의고사 2회: 답안지 21쪽 / 문제 22~26쪽 / 정답표 27쪽 / 해설 28~29쪽
  · 정답표·해설 머리('N. 정답 X —')·문항 구조를 3중 대조해 80문항(1회 40 + 2회 40)을 만든다.
  · 이 PDF에는 장 태그가 없어 시험 5개 영역(제1~4장·직업윤리)을 문항 주제로 분류했다(아래 AREAS).
사용: python3 tools/parse_muse_pdf.py [--show]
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
OUT = HERE / "muse_q.json"
PDF_CANDIDATES = [
    ROOT.parent / "attachments" / "2026-12-22" / "변액보험 요약집과 기출문제 2회차-9fdc3e235a334246a8983b2c54bb98cf.pdf",
]
SYMBOLS = {"①": 0, "②": 1, "③": 2, "④": 3}
EXAM = {"items": 40, "minutes": 60, "pass": 70, "perItem": 2.5, "passText": "100점 만점 70점 이상"}
ROUNDS = [{"id": "r1", "name": "1회차", "sub": "40문항"}, {"id": "r2", "name": "2회차", "sub": "40문항"}]

NOISE = [
    re.compile(r"^변액보험 요약집과 기출형 모의고사 2회차$"),
    re.compile(r"^\d+ / 30$"),
    re.compile(r"^모의고사 \d회차 — 문제 \d+~\d+$"),
    re.compile(r"^모의고사 \d회차 — 해설 \d+~\d+$"),
    re.compile(r"^모의고사 \d회차 — 정답표$"),
]

# 문항별 영역 — PDF에 장 태그가 없어 주제로 분류(앱의 5개 영역: 제1~4장 + 직업윤리).
AREAS = {
    1: [  # 1회차
        "제3장", "제3장", "제1장", "제3장", "제3장", "제3장", "제3장", "제4장", "제3장", "제2장",
        "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제1장",
        "제3장", "제3장", "제3장", "제2장", "제2장", "제1장", "제1장", "제4장", "제2장", "직업윤리",
        "제2장", "제2장", "제3장", "제3장", "제3장", "제3장", "제4장", "제2장", "제3장", "직업윤리",
    ],
    2: [  # 2회차
        "제3장", "제3장", "제1장", "제3장", "제3장", "제3장", "제2장", "제3장", "제3장", "제3장",
        "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제3장", "제1장",
        "제1장", "제1장", "제3장", "제3장", "제2장", "제2장", "제4장", "직업윤리", "제2장", "제3장",
        "제2장", "제1장", "제1장", "제2장", "제2장", "제4장", "제3장", "제3장", "제3장", "직업윤리",
    ],
}

# 0-based page indexes
SPECS = {
    1: {"q": [12, 13, 14, 15, 16], "ans": 17, "exp": [18, 19]},
    2: {"q": [21, 22, 23, 24, 25], "ans": 26, "exp": [27, 28]},
}


def page_lines(doc, pno):
    out = []
    for line in (doc[pno].get_text() or "").split("\n"):
        t = line.strip()
        if not t or any(p.match(t) for p in NOISE):
            continue
        out.append(t)
    return out


def clean(s):
    s = s.replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("O/ X", "O/X").replace("O /X", "O/X").replace("O / X", "O/X")
    return s


def parse_questions(doc, pages):
    lines = []
    for pno in pages:
        lines.extend(page_lines(doc, pno))
    items = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^(\d{1,2})\.\s+(.*)$", lines[i])
        if not m:
            raise SystemExit("문항 시작을 해석하지 못했습니다: %r" % lines[i])
        n = int(m.group(1))
        if n != len(items) + 1:
            raise SystemExit("문항 번호 순서가 어긋났습니다: %d (기대 %d)" % (n, len(items) + 1))
        stem = clean(m.group(2))
        i += 1
        body = []
        while i < len(lines) and not re.match(r"^\d{1,2}\.\s+", lines[i]):
            body.append(lines[i])
            i += 1
        if n <= 10:
            if body != ["O / X"]:
                raise SystemExit("Q%d: O/X 표시가 아닙니다 — %r" % (n, body))
            items[n] = {"type": "ox", "stem": stem}
        else:
            if len(body) != 4:
                raise SystemExit("Q%d: 보기가 4개가 아닙니다 — %r" % (n, body))
            opts = []
            for k, line in enumerate(body):
                sym = "①②③④"[k]
                if not line.startswith(sym):
                    raise SystemExit("Q%d: 보기 순서 어긋남 — %r" % (n, line))
                o = clean(line[1:]).strip()
                if not o:
                    raise SystemExit("Q%d: 빈 보기" % n)
                opts.append(o)
            items[n] = {"type": "choice", "stem": stem, "opts": opts}
    if len(items) != 40:
        raise SystemExit("문제 40개를 찾지 못했습니다: %d" % len(items))
    return items


def parse_answer_table(doc, pno):
    text = " ".join(page_lines(doc, pno))
    ans = {}
    for m in re.finditer(r"(?<!\d)(\d{1,2})\.\s*(O|X|[①②③④])(?!\w)", text):
        n = int(m.group(1))
        if 1 <= n <= 40 and n not in ans:
            ans[n] = m.group(2)
    if len(ans) != 40:
        raise SystemExit("정답표 40개를 찾지 못했습니다: %d (%s)" % (
            len(ans), sorted(set(range(1, 41)) - set(ans))))
    return ans


def parse_explanations(doc, pages):
    out = {}
    for pno in pages:
        for line in page_lines(doc, pno):
            m = re.match(r"^(\d{1,2})\.\s*정답\s*(O|X|[①②③④])\s*[—–-]\s*(.*)$", line)
            if not m:
                raise SystemExit("해설 줄을 해석하지 못했습니다: %r" % line)
            n = int(m.group(1))
            if n in out:
                raise SystemExit("해설 번호 중복: %d" % n)
            out[n] = {"sym": m.group(2), "exp": clean(m.group(3))}
    if sorted(out) != list(range(1, 41)):
        raise SystemExit("해설 40개가 1~40번으로 완비되지 않았습니다: %d" % len(out))
    return out


def main():
    show = "--show" in sys.argv
    pdf = next((p for p in PDF_CANDIDATES if p.exists()), None)
    if pdf is None:
        raise SystemExit("PDF를 찾지 못했습니다")
    doc = fitz.open(str(pdf))
    if len(doc) != 30:
        raise SystemExit("예상한 30쪽이 아닙니다: %d" % len(doc))
    qs = []
    for r in (1, 2):
        sp = SPECS[r]
        questions = parse_questions(doc, sp["q"])
        answers = parse_answer_table(doc, sp["ans"])
        expl = parse_explanations(doc, sp["exp"])
        areas = AREAS[r]
        for n in range(1, 41):
            q = questions[n]
            a = answers[n]
            e = expl[n]
            if a != e["sym"]:
                raise SystemExit("r%d Q%d: 정답표(%s)와 해설 머리(%s)가 다릅니다" % (r, n, a, e["sym"]))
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
            if len(e["exp"]) < 8:
                raise SystemExit("r%d Q%d: 해설이 너무 짧습니다 — %r" % (r, n, e["exp"]))
            qs.append({
                "id": "muse-r%d-%02d" % (r, n),
                "round": "r%d" % r,
                "area": areas[n - 1],
                "type": qtype,
                "stem": q["stem"],
                "opts": opts,
                "ans": ans_idx,
                "exp": e["exp"],
            })
        if show:
            print("\n" + "=" * 30, "모의고사 %d회" % r, "=" * 30)
            for n in range(1, 41):
                q = questions[n]
                print("%2d [%s|%s] 정답=%s(%d) %s" % (
                    n, "O/X" if q["type"] == "ox" else "4지선다", areas[n - 1],
                    answers[n], (0 if answers[n] == "O" else 1) if q["type"] == "ox" else SYMBOLS[answers[n]],
                    q["stem"]))
                if q["type"] == "choice":
                    for k, o in enumerate(q["opts"]):
                        print("      %d) %s" % (k + 1, o))
                print("      exp:", expl[n]["exp"])
    data = {"id": "muse", "exam": EXAM, "rounds": ROUNDS, "hideParts": True, "questions": qs}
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
