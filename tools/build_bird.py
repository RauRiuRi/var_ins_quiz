#!/usr/bin/env python3
"""tools/bird_q.json + tools/bird_summary.json → data/bird.js (버드 탭)

- bird_q.json       : 「변액보험 시험 핵심 요약과 실전연습 2회」 PDF에서 뽑은 모의고사 1·2회 80문항
- bird_summary.json : 같은 PDF 1~6·20~21쪽 핵심 요약을 손으로 구조화한 요약본 7장
사용: python3 tools/parse_bird_pdf.py && python3 tools/build_bird.py && python3 tools/check_bird.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
Q = HERE / "bird_q.json"
S = HERE / "bird_summary.json"
OUT = ROOT / "data" / "bird.js"

HEADER = (
    "/* 버드 — 변액보험 판매자격시험 자료 (핵심 요약 1종 + 모의고사 1회·2회 80문항)\n"
    "   출처: 수호님이 보내준 「변액보험 시험 핵심 요약과 실전연습 2회」 PDF(21쪽). 표·문항·정답표·해설 전수 대조 완료.\n"
    "   과목별/장별 분리 없이 기출형 1회차·2회차 세트만 탑재(hideParts).\n"
    "   형식은 data/README.md 참고. (요약본은 summary, 문제집·해설집은 questions)\n"
    "   생성물 — 원본은 tools/bird_q.json · tools/bird_summary.json, tools/build_bird.py 로 재생성. */\n"
)


def main():
    q = json.loads(Q.read_text(encoding="utf-8"))
    summary = json.loads(S.read_text(encoding="utf-8"))
    data = {
        "id": "bird",
        "exam": q["exam"],
        "rounds": q["rounds"],
        "hideParts": True,
        "summary": summary,
        "questions": q["questions"],
    }
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.bird = " + body + ";\n", encoding="utf-8")
    print("data/bird.js — %d문항 · %d세트 · 요약 %d장 · %d bytes" % (
        len(data["questions"]), len(data["rounds"]), len(summary), OUT.stat().st_size))


if __name__ == "__main__":
    main()
