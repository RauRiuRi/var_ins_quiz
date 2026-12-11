# 자료 넣는 방법 (다른 AI 탭 채우기)

이 앱은 **AI 비서 6탭 × (요약본 · 문제집 · 해설집)** 구조입니다.
피클 탭은 `data/pickle.js`(80문항) + `data/pickle_summary.js`(요약본)로 채워져 있고,
나머지 5탭(부이·클릭·뮤즈·하크·Cue)은 빈 템플릿(`data/{id}.js`)입니다.

수호님이 보내준 자료(텍스트·PDF·사진)를 정리해 **해당 id 파일 하나만** 채우면 앱을 고치지 않아도 바로 렌더링됩니다.
파일은 이미 `index.html`에 로드되어 있으므로 새 파일을 추가할 필요가 없습니다.

## 파일

| 탭 | 파일 |
|---|---|
| 피클 | `data/pickle.js` (문제) + `data/pickle_summary.js` (요약) |
| 부이 | `data/buyi.js` |
| 클릭 | `data/click.js` |
| 뮤즈 | `data/muse.js` |
| 하크 | `data/hack.js` |
| Cue | `data/cue.js` |

## 문제집·해설집 (questions)

```js
window.VAR_INS_DATA.buyi = {
  id: "buyi",
  exam: { items: 40, minutes: 60, pass: 70, perItem: 2.5, passText: "100점 만점 70점 이상" },
  rounds: [ { id: "r1", name: "1회차", sub: "40문항" }, { id: "r2", name: "2회차", sub: "40문항" } ],
  summary: [ /* 아래 참고 */ ],
  questions: [
    {
      id: "buyi-1",          // 앱 전체에서 고유해야 함(진행률·오답노트 키)
      round: "r1",           // rounds의 id
      area: "제3장",          // 파트 필터에 그대로 노출 (제1장~제4장, 직업윤리 권장)
      type: "choice",        // "choice" | "ox"
      stem: "발문 (옵션: <u>않은</u> 강조 가능)",
      opts: ["보기1", "보기2", "보기3", "보기4"],
      ans: 0,                // 정답 인덱스(0부터). O/X는 0=O, 1=X
      exp: "해설 2~3문장"
    }
  ]
};
```

- `type`이 `ox`이거나 `opts`가 2개면 O/X 문제로 표시됩니다.
- 해설집은 `questions`를 그대로 읽어 문제·보기·정답·해설을 펼쳐 보여줍니다(별도 데이터 불필요).
- 회차가 하나뿐이면 `rounds`에서 2회차를 빼면 됩니다.

## 요약본 (summary)

```js
summary: [
  {
    id: "ch1",
    title: "제1장 금융시장의 이해",
    sub: "경제·금융시장·세제",
    sections: [
      { t: "1-1. 금융시장의 기능", blocks: [
        { "k": "p",   "x": "문단 (**굵게** 지원)" },
        { "k": "ul",  "x": ["항목1", "항목2"] },
        { "k": "table", "head": ["구분", "내용"], "rows": [["A", "B"]] },
        { "k": "tip",  "label": "한 줄 암기", "x": "..." },
        { "k": "trap", "label": "함정", "x": "..." }
      ]}
    ]
  }
]
```

## 배포 후

`sw.js`의 `CACHE` 이름(`var-ins-quiz-v1`)을 올려야 폰 홈 화면 앱이 새 데이터를 받습니다.
