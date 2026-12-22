#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""피클 탭 데이터(data/pickle.js + data/pickle_summary.js)를 PDF로 내보낸다.

  pdfs/pickle/pickle_summary.pdf          ← 피클_변액보험_핵심요약.pdf (내용 변동 없어 유지, --with-summary 일 때만 재조판)
  pdfs/pickle/pickle_questions_r3-4.pdf   ← 피클_변액보험_기출_3-4회차_문제지.pdf
  pdfs/pickle/pickle_answers_r3-4.pdf     ← 피클_변액보험_기출_3-4회차_정답해설지.pdf

앱 탭 내용과 100% 같은 원본(3·4회차 80문항 · 해설)을 그대로 조판한다.
사용: python3 tools/make_pickle_pdfs.py [--with-summary]
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = ROOT / "pdfs" / "pickle"

sys.path.insert(0, "/workspace/work/vb/build")
import mkpdf  # noqa: E402
from mkpdf import (make_doc, cover_flowables, band, box, HRule,  # noqa: E402
                   NAVY, BLUE, GRID, GREY, LIGHT, LIGHT2, esc)
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.platypus import (Paragraph, Spacer, PageBreak, KeepTogether,  # noqa: E402
                                Table, TableStyle, CondPageBreak)

CIRC = ["①", "②", "③", "④"]
AREAS = ["제1장", "제2장", "제3장", "제4장", "직업윤리"]
AREA_NAMES = ["제1장 금융시장", "제2장 생명보험", "제3장 변액보험", "제4장 공시·보호", "직업윤리"]

TIP_BG = colors.HexColor("#EAF5EE")
TIP_BD = colors.HexColor("#2E7D55")
TRAP_BG = colors.HexColor("#FDEEEC")
TRAP_BD = colors.HexColor("#B03A2E")
RED = colors.HexColor("#B03A2E")

ST = {}
ST["body"] = ParagraphStyle("body", fontName="KR", fontSize=9.1, leading=13.4, wordWrap="CJK",
                            textColor=colors.HexColor("#1B1B1B"), spaceBefore=1.2, spaceAfter=1.2)
ST["li"] = ParagraphStyle("li", parent=ST["body"], leftIndent=11, bulletIndent=2,
                          spaceBefore=0.6, spaceAfter=0.6)
ST["note"] = ParagraphStyle("note", fontName="KR", fontSize=8.5, leading=12.6, wordWrap="CJK",
                            textColor=colors.HexColor("#33404D"))
ST["h2"] = ParagraphStyle("h2", fontName="KR-B", fontSize=11.4, leading=15.2, wordWrap="CJK",
                          textColor=NAVY, spaceBefore=9, spaceAfter=3.5, keepWithNext=1)
ST["sub"] = ParagraphStyle("sub", fontName="KR", fontSize=8.4, leading=12, wordWrap="CJK",
                           textColor=GREY, spaceAfter=4)
ST["cell"] = ParagraphStyle("cell", fontName="KR", fontSize=8.05, leading=11.2, wordWrap="CJK",
                            textColor=colors.HexColor("#1B1B1B"))
ST["th"] = ParagraphStyle("th", fontName="KR-B", fontSize=8.2, leading=11.3, wordWrap="CJK",
                          textColor=colors.white, alignment=TA_CENTER)
ST["qnum_stem"] = ParagraphStyle("qs", fontName="KR", fontSize=9.2, leading=13.2, wordWrap="CJK",
                                 textColor=colors.HexColor("#111111"))
ST["qopt"] = ParagraphStyle("qo", fontName="KR", fontSize=8.9, leading=12.4, wordWrap="CJK",
                            leftIndent=13, firstLineIndent=-13,
                            textColor=colors.HexColor("#222222"))
ST["e_head"] = ParagraphStyle("eh", fontName="KR-B", fontSize=9.0, leading=13.2, wordWrap="CJK",
                              textColor=colors.HexColor("#12355B"), spaceBefore=2)
ST["e_body"] = ParagraphStyle("eb", fontName="KR", fontSize=8.85, leading=13.0, wordWrap="CJK",
                              textColor=colors.HexColor("#1B1B1B"), leftIndent=12, spaceAfter=2)
ST["e_ans"] = ParagraphStyle("ea", fontName="KR", fontSize=8.4, leading=12.0, wordWrap="CJK",
                             textColor=colors.HexColor("#33404D"), leftIndent=12)
ST["sec"] = ParagraphStyle("sec", fontName="KR-B", fontSize=10.8, leading=14.6, wordWrap="CJK",
                           textColor=NAVY, spaceBefore=6, spaceAfter=3)
ST["small"] = ParagraphStyle("small", fontName="KR", fontSize=8.1, leading=11.6, wordWrap="CJK",
                             textColor=GREY)


def load_js_object(path, marker):
    s = path.read_text(encoding="utf-8")
    i = s.index(marker)
    j = s.index("=", i)
    while s[j] not in "{[":
        j += 1
    value, _ = json.JSONDecoder().raw_decode(s[j:])
    return value


def rich(t):
    """앱의 **굵게** · <u>밑줄</u> · <br> 표기를 ReportLab 문단 마크업으로 옮긴다."""
    s = esc(str(t))
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = s.replace("&lt;u&gt;", "<u>").replace("&lt;/u&gt;", "</u>")
    s = s.replace("&lt;br&gt;", "<br/>").replace("&lt;br/&gt;", "<br/>")
    return s


def make_table(head, rows, avail):
    ncol = len(head)
    if ncol == 2:
        ratios = [0.27, 0.73]
    elif ncol == 3:
        lens = [max([len(str(head[c]))] + [len(str(r[c])) for r in rows]) for c in range(3)]
        tot = sum(lens) or 1
        ratios = [max(0.16, min(0.42, x / tot)) for x in lens]
        sm = sum(ratios)
        ratios = [x / sm for x in ratios]
    else:
        ratios = [1.0 / ncol] * ncol
    widths = [avail * r for r in ratios]
    data = [[Paragraph(rich(h), ST["th"]) for h in head]]
    for r in rows:
        data.append([Paragraph(rich(c), ST["cell"]) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    cmds = [
        ("GRID", (0, 0), (-1, -1), 0.45, GRID),
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5), ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT2))
    t.setStyle(TableStyle(cmds))
    return t


def callout(block, avail):
    is_trap = block.get("k") == "trap"
    bg = TRAP_BG if is_trap else TIP_BG
    bd = TRAP_BD if is_trap else TIP_BD
    label = block.get("label") or ("함정" if is_trap else "TIP")
    x = block.get("x")
    if isinstance(x, list):
        body = "<br/>".join("• " + rich(v) for v in x)
    else:
        body = rich(x)
    head = ('<font color="%s"><b>%s · %s</b></font><br/>' %
            ("#B03A2E" if is_trap else "#1F6B4A", "주의" if is_trap else "TIP", esc(label)))
    p = Paragraph(head + body, ParagraphStyle("co", fontName="KR", fontSize=8.6, leading=13.2,
                                              wordWrap="CJK", textColor=colors.HexColor("#1F2937")))
    return box(p, bg=bg, border=bd, pad=6, width=avail)


def get_data():
    d = load_js_object(ROOT / "data" / "pickle.js", "window.VAR_INS_DATA.pickle")
    summ = load_js_object(ROOT / "data" / "pickle_summary.js", "window.VAR_INS_SUMMARY.pickle")
    return d, summ


# ---------------------------------------------------------------- 1. 핵심요약 PDF
def build_summary(d, summ, out):
    out = str(out)
    doc, avail = make_doc(out, "피클 변액보험 핵심요약",
                          "변액보험 판매자격시험 대비 피클 요약본",
                          "피클 변액보험 핵심요약 · 변액보험 판매관리사 학습 앱")
    n_sec = sum(len(c["sections"]) for c in summ)
    story = cover_flowables(
        avail,
        "변액보험 판매자격시험 대비 · 피클 요약본",
        ["피클 변액보험", "핵심요약"],
        "숫자 총정리 · 제1~4장 핵심 정리 · 직업윤리<br/>학습 앱 피클 탭의 요약본을 그대로 옮긴 PDF",
        [
            ("구성", "6개 장 · %d개 핵심 카드 (숫자 총정리 + 제1~4장 + 직업윤리)" % n_sec),
            ("시험", "변액보험 판매자격시험 · 40문항 / 60분 · 문항당 2.5점"),
            ("합격기준", "100점 만점 70점 이상 (28문항 이상 · 과락 없음)"),
            ("응시", "2026. 12. 24.(목) · 부산 상설시험장"),
        ],
        "자료: 수호님 학습앱 「변액보험 학습」 피클 탭 요약본 (data/pickle_summary.js)을 그대로 조판했습니다."
    )
    for i, ch in enumerate(summ):
        if i > 0:
            story.append(CondPageBreak(55 * mm))
        num = "★" if ch.get("id") == "nums" else "%02d" % i
        story.append(band("%s  %s" % (num, ch["title"]), avail))
        if ch.get("sub"):
            story.append(Spacer(1, 3))
            story.append(Paragraph(rich(ch["sub"]), ST["sub"]))
        else:
            story.append(Spacer(1, 4))
        for sec in ch["sections"]:
            head = Paragraph(rich(sec["t"]), ST["h2"])
            flows = []
            for b in sec["blocks"]:
                k = b.get("k")
                if k == "p":
                    flows.append(Paragraph(rich(b.get("x", "")), ST["body"]))
                elif k == "ul":
                    for item in b.get("x", []):
                        flows.append(Paragraph(rich(item), ST["li"], bulletText="•"))
                elif k == "table":
                    flows.append(make_table(b.get("head", []), b.get("rows", []), avail))
                    flows.append(Spacer(1, 4))
                elif k in ("tip", "trap"):
                    flows.append(callout(b, avail))
                    flows.append(Spacer(1, 5))
            if flows:
                story.append(KeepTogether([head, flows[0]]))
                story.extend(flows[1:])
            else:
                story.append(head)
    doc.build(story)
    return out


# ---------------------------------------------------------------- 공통: 답안지·배분표
def answer_sheet(avail, count=40, per_row=10):
    rows = []
    for start in range(0, count, per_row):
        cells = []
        for n in range(start + 1, min(start + per_row, count) + 1):
            cells.append(Paragraph("%d<br/>○" % n,
                                   ParagraphStyle("as", fontName="KR", fontSize=8.2, leading=11,
                                                  alignment=TA_CENTER)))
        rows.append(cells)
    t = Table(rows, colWidths=[avail / per_row] * per_row, rowHeights=[15 * mm] * len(rows), hAlign="LEFT")
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT2),
    ]))
    return t


def quick_grid(rnd, avail, per_row=10):
    rows = []
    for start in range(0, len(rnd), per_row):
        cells = []
        for idx, q in enumerate(rnd[start:start + per_row], start=start + 1):
            is_ox = q["type"] == "ox" or len(q["opts"]) == 2
            sym = ("O" if q["ans"] == 0 else "X") if is_ox else CIRC[q["ans"]]
            cells.append(Paragraph(
                '%d<br/><font color="#12355B" size="12"><b>%s</b></font>' % (idx, sym),
                ParagraphStyle("qc", fontName="KR", fontSize=7.6, leading=10, alignment=TA_CENTER)))
        rows.append(cells)
    t = Table(rows, colWidths=[avail / per_row] * per_row, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT2),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def concept_table(avail):
    data = []
    for r in range(4):
        data.append([Paragraph(STRICT_LABEL[r], ST["body"]),
                     Paragraph(CONCEPT_TEXT[r], ParagraphStyle("cb", fontName="KR", fontSize=8.4,
                                                               leading=12.4, wordWrap="CJK", textColor=colors.HexColor("#1F2937")))])
    t = Table(data, colWidths=[avail * 0.18, avail * 0.82], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.45, GRID),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


STRICT_LABEL = ["시험 방식", "문제지 구성", "권장 풀이", "활용 순서"]
CONCEPT_TEXT = [
    "변액보험 판매자격시험 · 40문항 / 60분 · 문항당 2.5점 · 100점 만점 70점(28문항) 이상 합격, 과락 없음.",
    "3·4회차 각 40문항 = 총 80문항. 회차마다 O/X 8문항 + 4지선다 32문항, 제1~4장 + 직업윤리 혼합.",
    "회차당 60분을 재고 한 번에 끝까지 푼다. 모르는 문항은 표시해 두고 넘어간 뒤, 남는 시간에 다시 본다.",
    "① 문제지로 60분 실전처럼 풀기 → ② 정답·해설지의 빠른 정답표로 채점 → ③ 틀린 문항 해설 읽고 요약본의 해당 장 표 다시 보기 → ④ 3일 뒤 같은 회차 다시 풀기.",
]


def area_dist_table(rounds, avail):
    head = ["회차"] + AREA_NAMES + ["합계"]
    rows = []
    for name, rnd in rounds:
        line = [name] + [str(sum(1 for q in rnd if q["area"] == k)) for k in AREAS] + [str(len(rnd))]
        rows.append(line)
    tot = ["계"] + [str(sum(1 for _, rnd in rounds for q in rnd if q["area"] == k)) for k in AREAS] + \
          [str(sum(len(rnd) for _, rnd in rounds))]
    rows.append(tot)
    data = [[Paragraph(h, ST["th"]) for h in head]]
    for i, r in enumerate(rows):
        st = ParagraphStyle("dc", fontName="KR-B" if i == len(rows) - 1 else "KR", fontSize=8.1,
                            leading=11, alignment=TA_CENTER)
        data.append([Paragraph(c, st) for c in r])
    widths = [avail * 0.11] + [avail * 0.155] * 5 + [avail * 0.115]
    t = Table(data, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.45, GRID),
        ("BACKGROUND", (0, -1), (-1, -1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    return t


def round_list(d):
    out = []
    for r in d["rounds"]:
        qs = [q for q in d["questions"] if q["round"] == r["id"]]
        out.append((r["name"], qs))
    return out


def round_kind_counts(qs):
    ox = sum(1 for q in qs if q["type"] == "ox" or len(q["opts"]) == 2)
    return ox, len(qs) - ox


# ---------------------------------------------------------------- 2. 문제지 PDF
def q_block(i, q, avail):
    is_ox = q["type"] == "ox" or len(q["opts"]) == 2
    num = "%02d." % (i + 1)
    stem = Paragraph('<font color="#12355B"><b>%s</b></font>  %s' % (num, rich(q["stem"])), ST["qnum_stem"])
    flow = [stem]
    if is_ox:
        flow.append(Paragraph('<b>O</b> (그렇다)&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <b>X</b> (아니다)', ST["qopt"]))
    else:
        for k, o in enumerate(q["opts"]):
            flow.append(Paragraph("%s %s" % (CIRC[k], rich(o)), ST["qopt"]))
    flow.append(Spacer(1, 4))
    return KeepTogether(flow)


def build_questions(d, out):
    out = str(out)
    rounds = round_list(d)
    total = len(d["questions"])
    ox, ch = round_kind_counts(d["questions"])
    doc, avail = make_doc(out, "피클 변액보험 기출 3·4회차 문제지",
                          "변액보험 판매자격시험 대비 피클 문제집",
                          "피클 변액보험 기출 3·4회차 문제지 · 80문항")
    story = cover_flowables(
        avail,
        "변액보험 판매자격시험 대비 · 피클 문제집",
        ["피클 변액보험 기출", "3·4회차 문제지"],
        "3회차·4회차 각 40문항 = 총 80문항<br/>정답은 표시하지 않았습니다. 해설은 별도 정답·해설지에 있습니다.",
        [
            ("구성", "3·4회차 각 40문항 (총 %d문항 · O/X %d + 4지선다 %d)" % (total, ox, ch)),
            ("권장 풀이", "회차당 60분 (실제 시험 시간과 동일) · 28문항 이상 정답이면 합격권(70점)"),
            ("문항 배분", "제1장 금융시장 · 제2장 생명보험 · 제3장 변액보험 · 제4장 공시·보호 · 직업윤리"),
            ("정답·해설", "별도 파일 「피클_변액보험_기출_3-4회차_정답해설지.pdf」"),
        ],
        "자료: 수호님 학습앱 「변액보험 학습」 피클 탭 문제집(data/pickle.js)을 그대로 조판했습니다."
    )
    # 시험 안내
    story.append(band("시험 안내 · 풀이 요령", avail))
    story.append(Spacer(1, 7))
    story.append(concept_table(avail))
    story.append(Spacer(1, 10))
    story.append(Paragraph("회차별 · 영역별 문항 배분", ST["sec"]))
    story.append(area_dist_table(rounds, avail))
    story.append(Spacer(1, 4))
    story.append(Paragraph("회차마다 제3장 변액보험이 가장 많고 제1장·제2장·제4장·직업윤리가 뒤를 잇습니다. "
                           "빠른 정답표로 채점한 뒤 틀린 문항이 몰린 장을 요약본에서 다시 보세요.", ST["small"]))
    story.append(Spacer(1, 8))

    for rname, qs in rounds:
        ox_n, ch_n = round_kind_counts(qs)
        story.append(PageBreak())
        story.append(band("%s 문제  (1번 ~ %d번)" % (rname, len(qs)), avail))
        story.append(Spacer(1, 4))
        story.append(Paragraph("문항 %d개 (O/X %d · 4지선다 %d) · 권장 시간 60분 · 정답은 뒤 답안란에 표시" %
                               (len(qs), ox_n, ch_n),
                               ParagraphStyle("rs", fontName="KR", fontSize=8.4, leading=12, textColor=GREY)))
        story.append(HRule(avail, thickness=0.8, color=NAVY, space=3))
        story.append(Spacer(1, 4))
        for i, q in enumerate(qs):
            story.append(q_block(i, q, avail))
        story.append(PageBreak())
        story.append(Paragraph("%s 답안란" % rname, ST["sec"]))
        story.append(Spacer(1, 3))
        story.append(Paragraph("각 번호 칸에 답을 표시하세요 — 4지선다는 ①~④, O/X 문항은 O 또는 X.", ST["small"]))
        story.append(Spacer(1, 6))
        story.append(answer_sheet(avail, len(qs)))
        story.append(Spacer(1, 8))
        story.append(Paragraph("채점 결과: ______ / %d문항 (______점)      틀린 문항 번호: ______________________________" % len(qs),
                               ParagraphStyle("sc", fontName="KR", fontSize=9, leading=13)))
    doc.build(story)
    return out


# ---------------------------------------------------------------- 3. 정답·해설지 PDF
def explain_block(i, q):
    is_ox = q["type"] == "ox" or len(q["opts"]) == 2
    sym = ("O" if q["ans"] == 0 else "X") if is_ox else CIRC[q["ans"]]
    num = "%02d." % (i + 1)
    kind = "O/X" if is_ox else "4지선다"
    head = ('<font color="#12355B"><b>%s</b></font> <font color="#B03A2E"><b>[정답 %s]</b></font> '
            '<font color="#7A8794" size="7.6">(%s · %s)</font>  %s' %
            (num, sym, q["area"], kind, rich(q["stem"])))
    flow = [Paragraph(head, ST["e_head"])]
    if not is_ox:
        flow.append(Paragraph('<font color="#B03A2E"><b>정답 보기</b></font> %s %s' %
                              (sym, rich(q["opts"][q["ans"]])), ST["e_ans"]))
    flow.append(Paragraph(rich(q["exp"]), ST["e_body"]))
    flow.append(Spacer(1, 5))
    return KeepTogether(flow)


def build_answers(d, out):
    out = str(out)
    rounds = round_list(d)
    total = len(d["questions"])
    doc, avail = make_doc(out, "피클 변액보험 기출 3·4회차 정답·해설",
                          "변액보험 판매자격시험 대비 피클 해설집",
                          "피클 변액보험 기출 3·4회차 정답·해설 · 80문항")
    story = cover_flowables(
        avail,
        "변액보험 판매자격시험 대비 · 피클 해설집",
        ["피클 변액보험 기출", "3·4회차 정답·해설"],
        "빠른 정답표(40문항 × 2회차) + 80문항 전 문항 해설<br/>틀린 문항은 해설의 근거를 확인하고 요약본의 해당 표를 다시 보세요.",
        [
            ("구성", "3·4회차 빠른 정답표 · 80문항 문항별 정답과 해설"),
            ("합격선", "40문항 중 28문항 이상 정답(70점) · 문항당 2.5점"),
            ("활용법", "채점 → 틀린 문항 해설 정독 → 요약본 해당 장 재확인 → 3일 뒤 다시 풀기"),
            ("원본", "수호님 학습앱 「변액보험 학습」 피클 탭(data/pickle.js)"),
        ],
        "자료: 수호님 학습앱 「변액보험 학습」 피클 탭 문제집·해설집을 그대로 조판했습니다."
    )
    # 빠른 정답표
    story.append(band("빠른 정답표", avail))
    story.append(Spacer(1, 7))
    for rname, qs in rounds:
        story.append(Paragraph("%s 정답표" % rname, ST["sec"]))
        story.append(Spacer(1, 2))
        story.append(quick_grid(qs, avail))
        story.append(Spacer(1, 7))
    story.append(Paragraph("채점 기준: 문항당 2.5점 · 28문항 이상 정답이면 70점 합격권입니다. "
                           "틀린 문항이 몰린 영역을 아래 배분표에서 확인해 그 장부터 다시 보세요.", ST["small"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("회차별·영역별 문항 배분", ST["sec"]))
    story.append(area_dist_table(rounds, avail))
    story.append(Spacer(1, 4))
    story.append(Paragraph("O/X 문항은 O=0, X=1 인덱스 기준으로 채점됩니다(앱과 동일).", ST["small"]))
    story.append(Spacer(1, 10))
    story.append(box(Paragraph(
        "<b>해설을 읽는 방법</b><br/>"
        "① 빠른 정답표로 채점하고 틀린 번호에 표시한다.   "
        "② 해설 머리의 [정답] 옆 괄호에 적힌 장을 보고, 그 장에서 틀렸는지부터 확인한다.   "
        "③ 해설에 나온 숫자·비교(예: 15일/30일, 0.1%, 1억 원)는 요약본의 같은 장 표에서 한 번 더 확인한다.   "
        "④ 3일 뒤 같은 회차를 다시 풀어 틀린 문항이 줄었는지 본다.",
        ParagraphStyle("ab", fontName="KR", fontSize=8.6, leading=13, wordWrap="CJK")), width=avail))

    for rname, qs in rounds:
        story.append(PageBreak())
        story.append(band("%s 해설  (1번 ~ %d번)" % (rname, len(qs)), avail))
        story.append(Spacer(1, 6))
        for i, q in enumerate(qs):
            story.append(explain_block(i, q))
    doc.build(story)
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    d, summ = get_data()
    outs = []
    if "--with-summary" in sys.argv[1:]:
        outs.append(build_summary(d, summ, OUT_DIR / "pickle_summary.pdf"))
    outs += [
        build_questions(d, OUT_DIR / "pickle_questions_r3-4.pdf"),
        build_answers(d, OUT_DIR / "pickle_answers_r3-4.pdf"),
    ]
    for p in outs:
        pp = pathlib.Path(p)
        print("built %s (%.1f KB)" % (pp, pp.stat().st_size / 1024))


if __name__ == "__main__":
    main()
