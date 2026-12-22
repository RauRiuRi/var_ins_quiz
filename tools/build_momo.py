#!/usr/bin/env python3
"""tools/momo_q.json + tools/momo_summary.json → data/momo.js (모모 탭)

- momo_q.json       : 「변액보험 모의고사 2회분」 PDF에서 뽑은 모의고사 1·2회 80문항
- momo_summary.json : 「변액보험판매관리사 요약집」 PDF 7쪽을 손으로 구조화한 요약본 6장
사용: python3 tools/parse_momo_pdf.py && python3 tools/build_momo.py && python3 tools/check_momo.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
Q = HERE / "momo_q.json"
S = HERE / "momo_summary.json"
OUT = ROOT / "data" / "momo.js"

HEADER = (
    "/* 모모 — 변액보험 판매관리사 자료 (요약집 1종 + 모의고사 1회·2회 80문항)\n"
    "   출처: 수호님이 보내준 「변액보험판매관리사 요약집」·「변액보험 모의고사 2회」 PDF 2종. 표·문항·정답표·해설 전수 대조 완료.\n"
    "   과목별/장별 분리 없이 기출형 1회차·2회차 세트만 탑재(hideParts).\n"
    "   형식은 data/README.md 참고. (요약본은 summary, 문제집·해설집은 questions)\n"
    "   생성물 — 원본은 tools/momo_q.json · tools/momo_summary.json, tools/build_momo.py 로 재생성. */\n"
)


def main():
    q = json.loads(Q.read_text(encoding="utf-8"))
    summary = json.loads(S.read_text(encoding="utf-8"))
    data = {
        "id": "momo",
        "exam": q["exam"],
        "rounds": q["rounds"],
        "hideParts": True,
        "summary": summary,
        "questions": q["questions"],
    }
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.momo = " + body + ";\n", encoding="utf-8")
    print("data/momo.js — %d문항 · %d세트 · 요약 %d장 · %d bytes" % (
        len(data["questions"]), len(data["rounds"]), len(summary), OUT.stat().st_size))


if __name__ == "__main__":
    main()
