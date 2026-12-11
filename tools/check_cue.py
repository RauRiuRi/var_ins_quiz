#!/usr/bin/env python3
"""data/cue.js(Cue 탭) 전수 점검

1) 규모·구조 : 160문항 / 10세트 / 세트별 문항 수
2) 문항 필드 : id 고유·보기 4개·정답 범위·발문/해설 길이·빈 보기·깨진 문자
3) 정답 대조 : 정답·해설 PDF를 **다시 읽어** 정답표(표)와 해설 머리('N. ② …') 두 곳에서
               뽑은 정답과 앱 데이터의 ans 를 문항마다 비교 (독립 추출)
4) 원문 대조 : 발문·보기·해설 본문이 문제지/해설 PDF 원문에 그대로 있는지,
               문제지의 보기 표시(①) 수가 문항 수와 맞는지 확인
5) 요약본    : 「13일 합격 준비 계획」 PDF의 모든 문장 조각이 요약본 블록에 있는지
               (제목 같은 구조 표기는 빼고, 공백·문장부호는 무시하고 비교)
6) JS 일치   : data/cue.js 가 원본 JSON과 같은지

사용: python3 tools/check_cue.py
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
JS = ROOT / "data" / "cue.js"
PDFDIR = pathlib.Path("/workspace/attachments/2026-12-11")
CIRC = "①②③④"

FILES = {
    "mock1": "모의고사_1회_문제지_PDF-a1e81e426f404e789b862cc863e049d3.pdf",
    "mock2": "모의고사_2회_문제지_PDF-df141001db7b4580b1177212f12b2198.pdf",
    "mockA": "정답·해설_PDF-e19c2f41dfcd47269dcb7684f772d5d0.pdf",
    "ch1": "금융시장·금융상품_문제_2회분-a51c9cf99cd749e79d8469dfc80f71e1.pdf",
    "ch2": "생명보험_기초·상품·세금_문제_2회분-00695a3374144f65bf93ce351e5e10c1.pdf",
    "ch3": "변액보험_상품·자산운용·약관_문제_2회분-3d817ca22d35404eab4fa86e351d51ea.pdf",
    "ch4": "공시·판매_준수사항·예금자보호_문제_2회분-deaf782fe5734cf0b4b8ab410c36afe8.pdf",
    "chA": "과목별_정답·해설_모음-e543ce9b4a3f44c9aeb41af1a5ebf0b5.pdf",
    "plan": "변액보험_13일_합격_준비_계획_PDF-38d6daa747e345478c4b581c7801b63d.pdf",
}
SUBJ = ["금융시장·금융상품", "생명보험 기초·상품·세금",
        "변액보험 상품·자산운용·약관", "공시·판매 준수사항·예금자보호"]
FAIL = []


def check(name, cond, extra=""):
    print(("  OK  " if cond else " FAIL ") + name + ((" — " + str(extra)) if extra else ""))
    if not cond:
        FAIL.append(name)


def key(s):
    """비교용 — 공백·문장부호를 모두 빼고 글자/숫자/수식기호만 남긴다."""
    return re.sub(r"[^가-힣A-Za-z0-9=÷×%]", "", s)


def pdf_doc(name):
    import pymupdf
    return pymupdf.open(PDFDIR / FILES[name])


def pdf_text(name):
    return "\n".join(p.get_text() for p in pdf_doc(name))


def load_data():
    txt = JS.read_text(encoding="utf-8")
    m = re.search(r"window\.VAR_INS_DATA\.cue\s*=\s*(\{.*\});\s*$", txt, re.S)
    if not m:
        raise SystemExit("data/cue.js 에서 Cue 데이터를 찾지 못했습니다")
    return json.loads(m.group(1))


d = load_data()
qs = d["questions"]
rounds = d["rounds"]

print("\n[1] 규모·구조")
check("문항 160개", len(qs) == 160, len(qs))
check("세트 10개", len(rounds) == 10, [r["id"] for r in rounds])
check("첫 세트가 '모의 1회'(기본 선택)", rounds[0]["id"] == "s1" and rounds[0]["name"] == "모의 1회", rounds[0])
want = {"s1": 40, "s2": 40}
for i in range(1, 5):
    for r in (1, 2):
        want["c%dr%d" % (i, r)] = 10
bad = []
for rid, n in want.items():
    got = len([q for q in qs if q["round"] == rid])
    if got != n:
        bad.append((rid, n, got))
check("세트별 문항 수 일치(모의 40×2·과목별 10×8)", not bad, bad)
check("라운드 id 중복 없음", len({r["id"] for r in rounds}) == len(rounds))
check("모든 문항의 round 가 rounds 에 존재",
      all(q["round"] in {r["id"] for r in rounds} for q in qs))
per_area = {}
for q in qs:
    per_area[(q["round"], q["area"])] = per_area.get((q["round"], q["area"]), 0) + 1
check("과목별 세트는 해당 장만 담음",
      all(r == "제%s장" % rid[1] for (rid, r) in per_area if not rid.startswith("s")),
      [k for k in per_area if not k[0].startswith("s") and k[1] != "제%s장" % k[0][1]])
check("모의 세트는 4개 장 모두 포함",
      all({a for (rid, a) in per_area if rid == s} == {"제1장", "제2장", "제3장", "제4장"}
          for s in ("s1", "s2")))

print("\n[2] 문항 필드")
ids = [q["id"] for q in qs]
check("id 고유", len(ids) == len(set(ids)), len(ids) - len(set(ids)))
bad = []
for q in qs:
    if len(q["opts"]) != 4:
        bad.append((q["id"], "opts", len(q["opts"])))
    if not (0 <= q["ans"] < len(q["opts"])):
        bad.append((q["id"], "ans", q["ans"]))
    if q["type"] != "choice":
        bad.append((q["id"], "type", q["type"]))
    if len(q["stem"].strip()) < 10:
        bad.append((q["id"], "stem", q["stem"]))
    if len(q["exp"].strip()) < 10:
        bad.append((q["id"], "exp", q["exp"]))
    txt = q["stem"] + q["exp"] + "".join(q["opts"])
    if re.search(r"None|=====|\ufffd|\?\?\?", txt):
        bad.append((q["id"], "garbage"))
    if any(not o.strip() for o in q["opts"]):
        bad.append((q["id"], "empty opt"))
check("필드 전수 이상 없음", not bad, bad[:5])
dup = [q["id"] for q in qs if len(set(q["opts"])) != 4]
check("보기 4개가 서로 다름", not dup, dup[:5])
n_src = sum("교재 근거:" in q["exp"] for q in qs)
check("과목별 80문항에 교재 근거 표기", n_src == 80, n_src)
dist = {}
for q in qs:
    dist[q["ans"]] = dist.get(q["ans"], 0) + 1
print("   정답 분포:", {CIRC[k]: v for k, v in sorted(dist.items())})
print("   문항 유형: 4지선다 %d / O·X 0 (Cue PDF는 전부 4지선다)" % len(qs))

print("\n[3] 정답 — PDF 재추출 대조")
mock_txt = pdf_text("mockA")
subj_txt = pdf_text("chA")


def expl_answers_mock(txt):
    out, rnd = {}, None
    for line in txt.split("\n"):
        m = re.match(r"^(\d)회 (정답 한눈에 보기|문항별 해설)$", line.strip())
        if m:
            rnd = int(m.group(1))
            continue
        m = re.match(r"^(\d{1,2})\. ([①②③④]) ", line.strip())
        if m and rnd:
            out[(rnd, int(m.group(1)))] = CIRC.index(m.group(2))
    return out


def expl_answers_subj(txt):
    out, cur = {}, None
    for line in txt.split("\n"):
        m = re.match(r"^(.+?) · (\d)회$", line.strip())
        if m and m.group(1).strip() in SUBJ:
            cur = (m.group(1).strip(), int(m.group(2)))
            continue
        m = re.match(r"^(\d{1,2})\. ([①②③④]) ", line.strip())
        if m and cur:
            out[(cur, int(m.group(1)))] = CIRC.index(m.group(2))
    return out


def table_answers(name, mock=True):
    """정답표를 표 위치(y)로 머리글과 짝지어 읽는다(페이지마다 머리글 위치가 다름)."""
    doc = pdf_doc(name)
    out, cur = {}, None
    for page in doc:
        heads = []
        for b in page.get_text("dict")["blocks"]:
            if b["type"] != 0:
                continue
            for ln in b["lines"]:
                t = "".join(sp["text"] for sp in ln["spans"]).strip()
                if mock:
                    m = re.match(r"^(\d)회 정답 한눈에 보기$", t)
                    if m:
                        heads.append((ln["bbox"][1], int(m.group(1))))
                else:
                    m = re.match(r"^(.+?) · (\d)회$", t)
                    if m and m.group(1).strip() in SUBJ:
                        heads.append((ln["bbox"][1], (m.group(1).strip(), int(m.group(2)))))
        for t in page.find_tables().tables:
            rows = t.extract()
            if not rows or rows[0][:2] != ["문항", "정답"]:
                continue
            above = [h for h in heads if h[0] < t.bbox[1]]
            k = max(above)[1] if above else cur
            if k is None:
                continue
            cur = k
            for row in rows[1:]:
                cells = [c.strip() if c else "" for c in row]
                for i in range(0, len(cells) - 1, 2):
                    if re.fullmatch(r"\d{1,2}", cells[i]) and cells[i + 1] in CIRC:
                        out[(k, int(cells[i]))] = CIRC.index(cells[i + 1])
    return out


me = expl_answers_mock(mock_txt)
se = expl_answers_subj(subj_txt)
mt = table_answers("mockA", mock=True)
st = table_answers("chA", mock=False)
check("모의 해설 정답 80개 추출", len(me) == 80, len(me))
check("과목별 해설 정답 80개 추출", len(se) == 80, len(se))
print("   정답표에 실린 개수 — 모의 %d / 과목별 %d (과목별 원문 표는 1~5번 행만 있음)"
      % (len(mt), len(st)))

mis_e, mis_t = [], []
for q in qs:
    rid, num = q["round"], int(q["id"].rsplit("-", 1)[1])
    if rid.startswith("s"):
        k = int(rid[1])
        ekey = tkey = (k, num)
        src_e, src_t = me, mt
    else:
        i, r = int(rid[1]), int(rid[3])
        ekey = tkey = ((SUBJ[i - 1], r), num)
        src_e, src_t = se, st
    if src_e.get(ekey) != q["ans"]:
        mis_e.append((q["id"], q["ans"], src_e.get(ekey)))
    if tkey in src_t and src_t[tkey] != q["ans"]:
        mis_t.append((q["id"], q["ans"], src_t[tkey]))
check("해설 머리 정답과 160문항 전부 일치", not mis_e, mis_e[:5])
check("정답표와 일치(표에 실린 120문항)", not mis_t, mis_t[:5])

print("\n[4] 원문 대조 — 발문·보기·해설")
qraw = {k: pdf_text(k) for k in ("mock1", "mock2", "ch1", "ch2", "ch3", "ch4")}
qtext = {k: key(v) for k, v in qraw.items()}
atext = {"mock": key(mock_txt), "subj": key(subj_txt)}
byfile = {"s1": "mock1", "s2": "mock2", "c1r1": "ch1", "c1r2": "ch1", "c2r1": "ch2",
          "c2r2": "ch2", "c3r1": "ch3", "c3r2": "ch3", "c4r1": "ch4", "c4r2": "ch4"}
miss_stem, miss_opt, miss_exp = [], [], []
for q in qs:
    src = qtext[byfile[q["round"]]]
    if key(q["stem"]) not in src:
        miss_stem.append(q["id"])
    for o in q["opts"]:
        if key(o) not in src:
            miss_opt.append((q["id"], o[:30]))
    body = q["exp"].split(" (교재 근거:")[0]
    pool = atext["mock"] if q["round"].startswith("s") else atext["subj"]
    if key(body) not in pool:
        miss_exp.append(q["id"])
check("발문 160개 모두 문제지 원문에 존재", not miss_stem, miss_stem[:5])
check("보기 640개 모두 문제지 원문에 존재", not miss_opt, miss_opt[:3])
check("해설 본문 160개 모두 해설 PDF 원문에 존재", not miss_exp, miss_exp[:5])

count_bad = []
for f, n in (("mock1", 40), ("mock2", 40), ("ch1", 20), ("ch2", 20), ("ch3", 20), ("ch4", 20)):
    per = len(re.findall("①", qraw[f]))
    if per != n:
        count_bad.append((f, per, n))
check("문제지의 보기 표시 수가 문항 수와 일치", not count_bad, count_bad)

print("\n[5] 요약본 — 「13일 합격 준비 계획」 전 문장 커버")
plan_n = key(pdf_text("plan"))
HEAD = set()
for ch in d["summary"]:
    for h in [ch["title"], ch.get("sub", "")] + [s["t"] for s in ch["sections"]]:
        for part in re.split(r"[·:()\[\]]", h):
            p = key(part)
            if len(p) >= 4:
                HEAD.add(p)
for extra in ("2주안에외울핵심요약", "day1~13일자별상세스케줄", "과목별단기고득점우선순위",
              "시험직전필수암기체크리스트와실전전략", "5문제셀프테스트", "반드시구분할개념",
              "계산식투자흐름", "상품위험보증", "보험원리보험료계약", "세제예금자보호숫자로외우기"):
    HEAD.add(extra)


def blocks_text(summary):
    out = []
    for ch in summary:
        for s in ch["sections"]:
            for b in s["blocks"]:
                if b["k"] in ("p", "tip", "trap"):
                    out.append(b["x"] if isinstance(b["x"], str) else " ".join(b["x"]))
                elif b["k"] == "ul":
                    out.append(" ".join(b["x"]))
                elif b["k"] == "table":
                    out.append(" ".join(b.get("head") or []))
                    for row in b["rows"]:
                        out.append(" ".join(row))
    return key(" ".join(out))


body = blocks_text(d["summary"])
# PDF 페이지 번호(한 줄에 숫자만 있는 줄)는 장식이므로 먼저 걷어낸다
plan_lines = [l for l in pdf_text("plan").split("\n")
              if not re.fullmatch(r"\s*\d{1,2}\s*", l)]
plan_raw = "\n".join(plan_lines).replace("•", "")
pieces = [key(p) for p in re.split(r"[.?!:]", plan_raw)]
pieces = [p for p in pieces if p]
missing = []
for p in pieces:
    p = p.strip("[]()“”‘’ ")
    p = re.sub(r"(?<=\D)\d{1,2}$", "", p)
    p = re.sub(r"\d{1,2}$", "", p) if len(p) > 12 else p
    if len(p) < 8:
        continue
    if p in body or any(p in h for h in HEAD):
        continue
    chopped = p
    while True:
        hit = next((h for h in sorted(HEAD, key=len, reverse=True) if chopped.startswith(h)), None)
        if not hit:
            break
        chopped = chopped[len(hit):]
    if chopped and len(chopped) >= 8 and chopped not in body:
        missing.append(p[:50])
check("요약본이 계획 PDF의 모든 문장 조각을 담음", not missing,
      "%d개 누락: %s" % (len(missing), missing[:6]))

print("\n[6] 요약본 구조")
sm = d["summary"]
check("요약 6장", len(sm) == 6, [c["title"] for c in sm])
kinds = set()
nsec = nblk = 0
sbad = []
for c in sm:
    if not c["title"].strip() or not c.get("sub", "").strip():
        sbad.append(("장 제목/부제", c.get("id")))
    nsec += len(c["sections"])
    for s in c["sections"]:
        if not s["t"].strip():
            sbad.append(("절 제목", c["id"]))
        for b in s["blocks"]:
            nblk += 1
            kinds.add(b["k"])
            if b["k"] in ("p", "tip", "trap"):
                xs = b["x"] if isinstance(b["x"], list) else [b["x"]]
                if not xs or any(not str(v).strip() for v in xs):
                    sbad.append((c["id"], s["t"], b["k"]))
            if b["k"] == "ul":
                if not b["x"] or any(not str(v).strip() for v in b["x"]):
                    sbad.append((c["id"], s["t"], "ul"))
            if b["k"] == "table":
                if not b.get("head") or not b.get("rows"):
                    sbad.append((c["id"], "table"))
                for row in b.get("rows", []):
                    if len(row) != len(b["head"]):
                        sbad.append((c["id"], s["t"], "row len"))
check("블록 종류 정상", kinds <= {"p", "ul", "tip", "table", "trap"}, kinds)
check("요약 블록 이상 없음", not sbad, sbad[:5])
check("요약 분량(절 14·블록 40 이상)", nsec >= 14 and nblk >= 40, (nsec, nblk))
for c in sm:
    print("   %-26s %2d절 / %2d블록" % (c["title"][:26], len(c["sections"]),
                                        sum(len(s["blocks"]) for s in c["sections"])))
stxt = json.dumps(sm, ensure_ascii=False)
for kw in ("GMAB", "GMDB", "GMWB", "GMSB", "1,000좌당 1,000원", "800만 좌", "1,120만원",
           "예금자보호", "적합성", "적정성", "10년", "150만원", "1억원", "32/40",
           "45일", "3개월", "2.5점", "70분", "60분", "PBT", "IBT", "12회", "0.1%"):
    check('요약에 "%s" 포함' % kw, kw in stxt)

print("\n[7] 원본 JSON ↔ data/cue.js")
if (TOOLS / "cue_q.json").exists() and (TOOLS / "cue_summary.json").exists():
    q_json = json.loads((TOOLS / "cue_q.json").read_text(encoding="utf-8"))
    s_json = json.loads((TOOLS / "cue_summary.json").read_text(encoding="utf-8"))
    check("문항이 원본 JSON과 동일", q_json == qs, "재생성: python3 tools/build_cue.py")
    check("요약이 원본 JSON과 동일", s_json == sm, "재생성: python3 tools/build_cue.py")
else:
    print("   (원본 JSON 없음 — JS만 점검)")

print("\n==== 결과 ====")
if FAIL:
    print("실패 %d건:" % len(FAIL))
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print("모든 점검 통과")
