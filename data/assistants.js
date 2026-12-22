/* AI 비서 탭 정의 — 순서·이름·색. 자료는 data/{id}.js 에 있다. */
window.VAR_INS_ASSISTANTS = [
  { "id": "pickle", "name": "피클", "initial": "피", "a1": "#2E9E5B", "a2": "#6BCB8F", "role": "요약·문제·해설" },
  { "id": "momo",   "name": "모모", "initial": "모", "a1": "#EF7F2C", "a2": "#F7B267", "role": "요약·문제·해설" },
  { "id": "click",  "name": "클릭", "initial": "클", "a1": "#2F6FEB", "a2": "#6BA1F5", "role": "요약·문제·해설" },
  { "id": "bird",   "name": "버드", "initial": "버", "a1": "#7C5CF0", "a2": "#A88CF6", "role": "요약·문제·해설" },
  { "id": "hack",   "name": "하크", "initial": "하", "a1": "#0F766E", "a2": "#3FA79C", "role": "요약·문제·해설" },
  { "id": "cue",    "name": "Cue",  "initial": "C", "a1": "#D9579B", "a2": "#EE8CBE", "role": "요약·문제·해설" },
  { "id": "muse",   "name": "뮤즈", "initial": "뮤", "a1": "#C7374A", "a2": "#E58796", "role": "요약·문제·해설" }
];

/* 시험 정보 — 헤더 D-day 와 모의고사 기본값 */
window.VAR_INS_EXAM = {
  "name": "변액보험 판매자격시험",
  "short": "변액보험 판매관리사",
  "date": "2026-12-24",
  "items": 40,
  "minutes": 60,
  "pass": 70
};
