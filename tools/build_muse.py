#!/usr/bin/env python3
"""tools/muse_q.json + tools/muse_summary.json → data/muse.js (뮤즈 탭)

- muse_q.json       : 「변액보험 요약집과 기출문제 2회차」 PDF(30쪽)에서 뽑은 모의고사 1·2회 80문항
- muse_summary.json : 같은 PDF 2~11·30쪽 요약을 손으로 구조화한 요약본 9장
사용: python3 tools/parse_muse_pdf.py && python3 tools/build_muse.py && python3 tools/check_muse.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
Q = HERE / "muse_q.json"
S = HERE / "muse_summary.json"
OUT = ROOT / "data" / "muse.js"

HEADER = (
    "/* 뮤즈 — 변액보험 판매자격시험 자료 (요약집 1종 + 기출형 모의고사 1·2회 80문항)\n"
    "   출처: 수호님이 보내준 「변액보험 요약집과 기출문제 2회차」 PDF(30쪽). 정답표·해설·발문·보기 전수 대조 완료.\n"
    "   과목별/장별 분리 없이 기출형 1회차·2회차 세트만 탑재(hideParts).\n"
    "   형식은 data/README.md 참고. (요약본은 summary, 문제집·해설집은 questions)\n"
    "   생성물 — 원본은 tools/muse_q.json · tools/muse_summary.json, tools/build_muse.py 로 재생성. */\n"
)


def main():
    q = json.loads(Q.read_text(encoding="utf-8"))
    summary = json.loads(S.read_text(encoding="utf-8"))
    data = {
        "id": "muse",
        "exam": q["exam"],
        "rounds": q["rounds"],
        "hideParts": True,
        "summary": summary,
        "questions": q["questions"],
    }
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.muse = " + body + ";\n", encoding="utf-8")
    print("data/muse.js — %d문항 · %d세트 · 요약 %d장 · %d bytes" % (
        len(data["questions"]), len(data["rounds"]), len(summary), OUT.stat().st_size))


if __name__ == "__main__":
    main()
