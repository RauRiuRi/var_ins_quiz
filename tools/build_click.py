#!/usr/bin/env python3
"""tools/click_q.json + tools/click_summary.json → data/click.js (클릭 탭)

- click_q.json     : 문제 4종 PDF(실전 2회·장별 8회)에서 추출·대조한 200문항 (parse_click_pdf.py)
- click_summary.json: 요약집 PDF(14일 합격 학습자료)를 손으로 구조화한 요약본 6장
- 이 스크립트는 둘을 합쳐 tools/click_data.json 으로 만들고, 앱이 읽는 JS로 감싼다.
사용: python3 tools/parse_click_pdf.py && python3 tools/build_click.py && python3 tools/check_click.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
Q = HERE / "click_q.json"
S = HERE / "click_summary.json"
DATA = HERE / "click_data.json"
OUT = ROOT / "data" / "click.js"

HEADER = (
    "/* 클릭 — 변액보험 판매자격시험 자료 (요약집 1종 + 실전 모의고사 2회 + 장별 모의고사 8회)\n"
    "   출처: 수호님이 보내준 클릭(Click) PDF 5종. 표·문항·보기·정답·해설 전수 대조 완료.\n"
    "   형식은 data/README.md 참고. (요약본은 summary, 문제집·해설집은 questions)\n"
    "   생성물 — 원본은 tools/click_q.json · tools/click_summary.json, tools/build_click.py 로 재생성. */\n"
)


def main():
    q = json.loads(Q.read_text(encoding="utf-8"))
    summary = json.loads(S.read_text(encoding="utf-8"))
    data = {
        "id": "click",
        "exam": q["exam"],
        "rounds": q["rounds"],
        "summary": summary,
        "questions": q["questions"],
    }
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.click = " + body + ";\n", encoding="utf-8")
    print("data/click.js — %d문항 · %d세트 · 요약 %d장 · %d bytes" % (
        len(data["questions"]), len(data["rounds"]), len(summary), OUT.stat().st_size))


if __name__ == "__main__":
    main()
