# 자료 넣는 방법 (다른 AI 탭 채우기)

이 앱은 **AI 비서 7탭 × (요약본 · 문제집 · 해설집)** 구조입니다.
피클 탭은 `data/pickle.js`(120문항, 1·2·3회차) + `data/pickle_summary.js`(요약본),
모모 탭은 `data/momo.js`(요약본 6장 + 기출형 모의고사 1·2회 80문항),
클릭 탭은 `data/click.js`(요약본 6장 + 200문항, 세트 10개),
버드 탭은 `data/bird.js`(요약본 7장 + 기출형 모의고사 1·2회 80문항),
하크 탭은 `data/hack.js`(요약본 8장 + 160문항, 세트 10개),
Cue 탭은 `data/cue.js`(요약본 6장 + 160문항, 세트 10개),
뮤즈 탭은 `data/muse.js`(요약본 9장 + 기출형 모의고사 1·2회 80문항, `hideParts: true`)로 채워져 있습니다.

수호님이 보내준 자료(텍스트·PDF·사진)를 정리해 **해당 id 파일 하나만** 채우면 앱을 고치지 않아도 바로 렌더링됩니다.
파일은 이미 `index.html`에 로드되어 있으므로 새 파일을 추가할 필요가 없습니다.

## 파일

| 탭 | 파일 |
|---|---|
| 피클 | `data/pickle.js` (문제) + `data/pickle_summary.js` (요약) |
| 모모 | `data/momo.js` (요약+문제 한 파일, 1·2회차) |
| 클릭 | `data/click.js` (요약+문제 한 파일, 세트 10개) |
| 버드 | `data/bird.js` (요약+문제 한 파일, 1·2회차) |
| 하크 | `data/hack.js` (요약+문제 한 파일, 세트 10개) |
| Cue | `data/cue.js` (요약+문제 한 파일, 세트 10개) |
| 뮤즈 | `data/muse.js` (요약+문제 한 파일, 1·2회차) |

## 문제집·해설집 (questions)

```js
window.VAR_INS_DATA.momo = {
  id: "momo",
  exam: { items: 40, minutes: 60, pass: 70, perItem: 2.5, passText: "100점 만점 70점 이상" },
  rounds: [ { id: "r1", name: "1회차", sub: "40문항" }, { id: "r2", name: "2회차", sub: "40문항" } ],
  hideParts: true,   /* true면 문제집·해설집에서 과목별/장별 분리·선택 UI를 숨긴다(버드·모모) */
  summary: [ /* 아래 참고 */ ],
  questions: [
    {
      id: "momo-r1-01",      // 앱 전체에서 고유해야 함(진행률·오답노트 키)
      round: "r1",           // rounds의 id
      area: "제1장",          // 문항에 붙는 장 태그(hideParts면 필터에 노출되지 않음)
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
- 세트(회차)는 몇 개든 됩니다. `rounds`에 넣은 만큼 문제집·해설집에 칩이 생기고, `sub`가 세트 힌트로 표시됩니다.
  (모모·버드 예: `r1 1회차`, `r2 2회차` — PDF에 과목별 세트가 없으면 `hideParts: true`로 파트별 칩을 숨긴다)
- `area`는 세트마다 달라도 됩니다(모모: `제1장`~`제4장`, 버드: `제1장`~`제4장` + 응시 안내). `hideParts: true`면 필터 칩은 사라지고 문항 배지·성적 집계에만 쓰입니다.
- 여러 줄 발문은 `?` 뒤에 `<br>`로 줄을 나누고, 표는 `값 | 값 | 값` 형태로 한 줄씩 적으면 됩니다.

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
        { "k": "tip",  "label": "★ 시험 포인트", "x": ["여러 줄이면 배열", "배열도 됨"] },
        { "k": "trap", "label": "함정", "x": "..." }
      ]}
    ]
  }
]
```

## 배포 후

`sw.js`의 `CACHE` 이름(`var-ins-quiz-v12`)을 올려야 폰 홈 화면 앱이 새 데이터를 받습니다.

## PDF 자료 다운로드

각 탭 하단의 `PDF 자료 다운로드` 카드는 `app.js`의 `PDFS` 표(탭 id 별 `href`·`file`·`title`·`sub`·`pages`·`size`)를 읽어 그립니다.
PDF 파일은 `pdfs/{탭 id}/`에 ASCII 파일명으로 두고, 새 PDF를 추가할 때는 `PDFS`에 항목을 늘린 뒤 `sw.js` `CACHE`를 올립니다.
PDF는 서비스워커 precache(`ASSETS`)에 넣지 않습니다(용량이 커 첫 로딩을 느리게 함).
