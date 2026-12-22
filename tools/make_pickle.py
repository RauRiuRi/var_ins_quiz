#!/usr/bin/env python3
"""변액보험 80문항(3회차·4회차) -> data/pickle.js 로 변환.

원본: tools/pickle_r3.json (3회차 40문항, vb-81~vb-120)
      + tools/pickle_r4.json (4회차 40문항, vb-121~vb-160, 직접 작성)
사용: python3 tools/make_pickle.py
요약본은 data/pickle_summary.js 에 직접 작성되어 있다(이 스크립트는 건드리지 않는다).
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
R3 = HERE / "pickle_r3.json"
R4 = HERE / "pickle_r4.json"
OUT = ROOT / "data" / "pickle.js"

EXAM = {
    "items": 40,
    "minutes": 60,
    "pass": 70,
    "passText": "100점 만점 70점 이상",
    "perItem": 2.5,
}


def main():
    r3 = json.loads(R3.read_text(encoding="utf-8"))
    r4 = json.loads(R4.read_text(encoding="utf-8"))
    r3_ids = ["vb-%d" % i for i in range(81, 121)]
    r4_ids = ["vb-%d" % i for i in range(121, 161)]
    if [q["id"] for q in r3] != r3_ids:
        raise SystemExit("pickle_r3.json id 순서가 vb-81~vb-120 이 아닙니다.")
    if [q["id"] for q in r4] != r4_ids:
        raise SystemExit("pickle_r4.json id 순서가 vb-121~vb-160 이 아닙니다.")
    for q in r3:
        q["round"] = "r3"
    for q in r4:
        q["round"] = "r4"
    qs = r3 + r4
    payload = {
        "id": "pickle",
        "exam": EXAM,
        "rounds": [
            {"id": "r3", "name": "3회차", "sub": "40문항"},
            {"id": "r4", "name": "4회차", "sub": "40문항"},
        ],
        "questions": qs,
    }
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    OUT.write_text(
        "/* 변액보험 80문항 — 3회차 tools/pickle_r3.json + 4회차 tools/pickle_r4.json (tools/make_pickle.py) */\n"
        "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
        "window.VAR_INS_DATA.pickle = " + body + ";\n",
        encoding="utf-8")
    areas = {}
    for q in qs:
        areas[q["area"]] = areas.get(q["area"], 0) + 1
    print("wrote", OUT, len(qs), "questions", areas)


if __name__ == "__main__":
    main()
