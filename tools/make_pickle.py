#!/usr/bin/env python3
"""변액보험 120문항(1·2·3회차) -> data/pickle.js 로 변환.

원본: cert_pwa/build/vb.json (1·2회차 80문항) + tools/pickle_r3.json (3회차 40문항, 직접 작성)
사용: python3 tools/make_pickle.py
요약본은 data/pickle_summary.js 에 직접 작성되어 있다(이 스크립트는 건드리지 않는다).
"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SRC_CANDIDATES = [
    ROOT.parent / "cert_pwa" / "build" / "vb.json",
    ROOT.parent / "downloads" / "study" / "cert_pwa" / "build" / "vb.json",
]
R3 = HERE / "pickle_r3.json"
OUT = ROOT / "data" / "pickle.js"


def main():
    src = next((p for p in SRC_CANDIDATES if p.exists()), None)
    if src is None:
        raise SystemExit("vb.json 을 찾지 못했습니다: " + ", ".join(str(p) for p in SRC_CANDIDATES))
    d = json.loads(src.read_text(encoding="utf-8"))
    qs = []
    for q in d["questions"]:
        opts = q["opts"]
        qs.append({
            "id": q["id"],
            "round": "r1" if q.get("set") == 1 else "r2",
            "area": q["area"],
            "type": "ox" if len(opts) == 2 else "choice",
            "stem": q["stem"],
            "opts": opts,
            "ans": q["ans"],
            "exp": q["exp"],
        })
    r3 = json.loads(R3.read_text(encoding="utf-8"))
    qs.extend(r3)
    payload = {
        "id": "pickle",
        "exam": d["exam"],
        "rounds": [{"id": "r1", "name": "1회차", "sub": "40문항"},
                   {"id": "r2", "name": "2회차", "sub": "40문항"},
                   {"id": "r3", "name": "3회차", "sub": "40문항"}],
        "questions": qs,
    }
    body = json.dumps(payload, ensure_ascii=False, indent=1)
    OUT.write_text(
        "/* 변액보험 120문항 — 1·2회차 cert_pwa/build/vb.json + 3회차 tools/pickle_r3.json (tools/make_pickle.py) */\n"
        "window.VAR_INS_DATA = window.VAR_INS_DATA || {};\n"
        "window.VAR_INS_DATA.pickle = " + body + ";\n",
        encoding="utf-8")
    areas = {}
    for q in qs:
        areas[q["area"]] = areas.get(q["area"], 0) + 1
    print("wrote", OUT, len(qs), "questions", areas)


if __name__ == "__main__":
    main()
