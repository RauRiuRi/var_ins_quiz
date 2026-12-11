#!/usr/bin/env python3
"""tools/cue_summary.json + tools/cue_q.json → data/cue.js (Cue 탭)

- cue_summary.json : 「13일 합격 준비 계획」 PDF 한 장을 표·체크리스트까지 옮긴 요약본(수작업 원본)
- cue_q.json       : 모의 1·2회(40×2) + 과목별 1·2회(10×8) = 160문항 (parse_cue_pdf.py 생성)
- 이 스크립트는 둘을 합쳐 세트(rounds)·시험정보와 함께 JS 한 파일로 감싼다.
- 사용: python3 tools/parse_cue_pdf.py && python3 tools/build_cue.py && python3 tools/check_cue.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SUM = HERE / "cue_summary.json"
QS = HERE / "cue_q.json"
OUT = ROOT / "data" / "cue.js"

HEADER = (
    "/* Cue — 변액보험 판매관리사 자료 (13일 합격 준비 계획 요약 + 모의 2회·과목별 8회 160문항)\n"
    "   출처: 수호님이 보내준 Cue PDF 9종(2026-12-11). 요약본은 표·체크리스트까지,\n"
    "   문항은 발문·보기·정답·해설을 원문과 전수 대조했다.\n"
    "   형식은 data/README.md 참고. 생성물 — 원본은 tools/cue_summary.json·tools/cue_q.json,\n"
    "   tools/parse_cue_pdf.py·tools/build_cue.py 로 재생성. */\n"
)

EXAM = {"items": 40, "minutes": 60, "pass": 70, "perItem": 2.5,
        "passText": "100점 만점 70점 이상"}

ROUNDS = [
    {"id": "s1", "name": "모의 1회", "sub": "40문항 · 60분"},
    {"id": "s2", "name": "모의 2회", "sub": "40문항 · 60분"},
    {"id": "c1r1", "name": "1장 1회", "sub": "금융시장·금융상품 · 10문항"},
    {"id": "c1r2", "name": "1장 2회", "sub": "금융시장·금융상품 · 10문항"},
    {"id": "c2r1", "name": "2장 1회", "sub": "생명보험 기초·상품·세금 · 10문항"},
    {"id": "c2r2", "name": "2장 2회", "sub": "생명보험 기초·상품·세금 · 10문항"},
    {"id": "c3r1", "name": "3장 1회", "sub": "변액보험 상품·자산운용·약관 · 10문항"},
    {"id": "c3r2", "name": "3장 2회", "sub": "변액보험 상품·자산운용·약관 · 10문항"},
    {"id": "c4r1", "name": "4장 1회", "sub": "공시·판매 준수사항·예금자보호 · 10문항"},
    {"id": "c4r2", "name": "4장 2회", "sub": "공시·판매 준수사항·예금자보호 · 10문항"},
]


def main():
    summary = json.loads(SUM.read_text(encoding="utf-8"))
    qs = json.loads(QS.read_text(encoding="utf-8"))
    data = {"id": "cue", "exam": EXAM, "rounds": ROUNDS,
            "summary": summary, "questions": qs}
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.cue = " + body + ";\n", encoding="utf-8")
    print("data/cue.js — %d문항 · 요약 %d장 · 세트 %d개 · %.0f KB" % (
        len(qs), len(summary), len(ROUNDS), OUT.stat().st_size / 1024))


if __name__ == "__main__":
    main()
