#!/usr/bin/env python3
"""tools/buyi_data.json → data/buyi.js (부이 탭: 요약본 5장 + 문제 200문항)

- buyi_data.json 이 원본(부이 PDF 5종에서 추출·대조한 결과)이다.
- 이 스크립트는 JSON을 앱이 읽는 JS 한 줄 형태로 감싸기만 한다.
- 사용: python3 tools/build_buyi.py && python3 tools/check_buyi.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / "buyi_data.json"
OUT = ROOT / "data" / "buyi.js"

HEADER = (
    "/* 부이 — 변액보험 판매관리사 자료 (요점정리 1종 + 기출 2회분 + 과목별 8회분)\n"
    "   출처: 수호님이 보내준 부이(Booy) PDF 5종. 표·문항·정답·해설 전수 대조 완료.\n"
    "   형식은 data/README.md 참고. (요약본은 summary, 문제집·해설집은 questions)\n"
    "   생성물 — 원본은 tools/buyi_data.json, tools/build_buyi.py 로 재생성. */\n"
)


def main():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    qs = d["questions"]
    body = json.dumps(d, ensure_ascii=False, indent=1)
    OUT.write_text(HEADER + "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
                   "window.VAR_INS_DATA.buyi = " + body + ";\n", encoding="utf-8")
    print("data/buyi.js — %d문항 · 요약 %d장 · %d bytes" % (
        len(qs), len(d["summary"]), OUT.stat().st_size))


if __name__ == "__main__":
    main()
