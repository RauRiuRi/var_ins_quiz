#!/usr/bin/env python3
"""tools/hark_q.json + tools/hark_summary.json → tools/hark_data.json → data/hack.js (하크 탭)

- hark_q.json      : 문제 4종 PDF(모의 1·2회, 과목별 1·2회)에서 추출·대조한 160문항 (parse_hark_pdf.py)
- hark_summary.json: 요약집 PDF(13일 합격 플랜)를 구조화한 요약본 7장
- 앱의 탭 id 는 data/assistants.js 기준 'hack' 이므로 결과 파일은 data/hack.js 다.
사용: python3 tools/parse_hark_pdf.py && python3 tools/build_hark.py && python3 tools/check_hark.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
Q = HERE / "hark_q.json"
S = HERE / "hark_summary.json"
DATA = HERE / "hark_data.json"
OUT = ROOT / "data" / "hack.js"

HEADER = (
    "/* 하크 — 변액보험 판매자격시험 자료 (13일 합격 플랜 1종 + 모의고사 2회 + 과목별 문제 8회)\n"
    "   출처: 수호님이 보내준 하크(Hark) PDF 5종. 표·문항·보기·정답·해설 전수 대조 완료.\n"
    "   형식은 data/README.md 참고. (요약본은 summary, 문제집·해설집은 questions)\n"
    "   생성물 — 원본은 tools/hark_q.json · tools/hark_summary.json, tools/build_hark.py 로 재생성. */\n"
)


def main():
    q = json.loads(Q.read_text(encoding="utf-8"))
    summary = json.loads(S.read_text(encoding="utf-8"))
    data = {
        "id": "hack",
        "exam": q["exam"],
        "rounds": q["rounds"],
        "summary": summary,
        "questions": q["questions"],
    }
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.hack = " + body + ";\n", encoding="utf-8")
    print("data/hack.js — %d문항 · %d세트 · 요약 %d장 · %d bytes" % (
        len(data["questions"]), len(data["rounds"]), len(summary), OUT.stat().st_size))


if __name__ == "__main__":
    main()
