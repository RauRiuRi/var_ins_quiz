# 변액보험 학습 — AI별 요약·문제·해설

변액보험 판매관리사(2026-12-24 응시) 대비 PWA.
`https://rauriuri.github.io/var_ins_quiz/`

## 구성

- **AI 비서 7탭**: 피클 · 모모 · 클릭 · 버드 · 하크 · Cue · 뮤즈 (상단 가로 스크롤 탭)
- **탭 안 3단**: 요약본(장별 아코디언 카드) · 문제집(회차/파트/즉시채점/모의고사/AI 새 40문항/오답노트) · 해설집(전 문항 정답·해설 펼침 + 검색)
- **피클 탭(v2.2)**: 변액보험 80문항(3회차 40·4회차 40, O/X 16 + 4지선다 64, 회차별 제1장 10·제2장 7·제3장 16·제4장 6·직업윤리 1), 요약본 5장(제1~4장+직업윤리, 숫자표 포함) 탑재. 1·2회차 80문항은 삭제하고 4회차 40문항(vb-121~vb-160)을 새로 출제했다. 회차 칩은 `3회차`·`4회차`·`전체`(80문항) 3개이며, 예전에 저장된 `r1`·`r2` 선택값은 첫 세트인 `3회차`로 자동 폴백한다(라벨은 `3회차`·`4회차`).
- **모모 탭**: 요약집 1종(6장: 시험 한눈에 보기·4개 장·숫자 암기표·헷갈리는 포인트) + 모의고사 1·2회 80문항(회차당 40문항, O/X 11·4지선다 29, 장별 10·6·16·8) + 전 문항 해설 탑재 (모모 PDF 2종)
- **버드 탭**: 핵심 요약 1종(7장: 시험 안내·학습 순서·4개 장·혼동 비교표·직전 점검·FAQ) + 모의고사 1·2회 80문항(회차당 40문항, O/X 20·4지선다 20, 장별 5·7·17·10+응시 안내 1) + 전 문항 해설 탑재 (버드 PDF 1종)
- **클릭 탭**: 요약집 1종(6장·31절: 시험개요·14일 학습표·4개 장·자체 연습 50문항) + 문제 200문항(실전 1·2회 각 40 / 장별 8회 각 15) + 전 문항 해설 탑재 (클릭 PDF 5종)
- **하크 탭**: 13일 합격 플랜 1종(8장: 시험정보·일자별 스케줄·4개 장·윤리·공략법·체크리스트) + 문제 160문항(모의 1·2회 각 40 / 과목별 8회 각 10, O/X 68·4지선다 92) + 전 문항 해설 탑재 (하크 PDF 5종)
- **Cue 탭**: 13일 합격 준비 계획 요약 1종(6장: 시험·PBT/IBT 안내, 핵심 요약 6절, Day 1~13 스케줄, 우선순위, 체크리스트·실전 전략, 셀프 테스트 5문항) + 문제 160문항(모의 1·2회 각 40 / 과목별 8회 각 10, 전부 4지선다) + 전 문항 해설·교재 쪽수 근거 탑재 (Cue PDF 9종)
- **뮤즈 탭(v2.1)**: 「변액보험 요약집과 기출문제 2회차」 PDF 1종(30쪽)을 요약 9장(시험 정보·사용법, 제1~6장, 함정과 공식 총정리, 시험 전날 체크 · 36섹션 · 표 12 · TIP 5 · 함정 4)으로 구조화하고, 기출형 모의고사 1·2회 80문항(회차당 40문항, O/X 10 + 4지선다 30) + 전 문항 해설 탑재. 버드·모모처럼 `hideParts: true`라 `1회차`·`2회차`·`전체` 칩만 나온다. v1.9에서 버드로 튕기게 만들었던 `muse→bird` localStorage 이관은 제거해 `뮤즈` 탭을 누르면 그대로 뮤즈에 머문다.
- **세트가 여러 개인 탭**: `rounds`에 세트를 늘리면 문제집·해설집에 세트 칩이 자동으로 생긴다(피클=3·4회차 2세트, 클릭=실전 2 + 장별 8 = 10세트, 하크=모의 2 + 과목별 8 = 10세트, Cue=모의 2 + 과목별 8 = 10세트). 버드·모모는 `hideParts: true`라 과목별/장별 칩 없이 `1회차`·`2회차`·`전체` 세트만 나온다.
- **버드·모모(v1.9)**: 부이·뮤즈 탭을 대신해 들어갔다. 정답표·해설·문항 수를 100% 대조했고, 탭 개편에 맞춰 localStorage의 옛 부이·뮤즈 키는 새 키(`momo`·`bird`)와 섞이지 않게 정리한다.
- **PDF 자료 다운로드(v2.0~v2.2)**: 일곱 AI 탭 모두 요약본·문제집·해설집 어느 화면에서든 스크롤 하단(푸터 위)에 `PDF 자료 다운로드` 카드가 붙는다. 각 AI 탭의 원본 PDF 26개(피클 3 · 모모 2 · 클릭 5 · 버드 1 · 하크 5 · Cue 9 · 뮤즈 1)를 `pdfs/{assistant_id}/`에 ASCII 파일명으로 두고, `<a download="한글파일명.pdf">` 버튼으로 모바일에서도 탭 한 번에 내려받는다.
  - 피클 3종은 `data/pickle.js`·`data/pickle_summary.js`(요약 6장 27절 + 3·4회차 80문항)를 `tools/make_pickle_pdfs.py`로 새로 조판한 것이다 — 핵심 요약(9쪽, 내용 변동 없어 유지), `피클_변액보험_기출_3-4회차_문제지.pdf`(12쪽·97 KB), `피클_변액보험_기출_3-4회차_정답해설지.pdf`(10쪽·134 KB). 구 `r1-3` PDF 2종은 삭제했고, 나머지 23종은 수호님이 보내준 PDF 원본을 내용 대조 후 그대로 복사한 것이다(뮤즈 1종 포함).
  - 파일 목록·제목·쪽수·용량은 `app.js`의 `PDFS` 표에 있다. `sw.js`는 PDF를 precache하지 않고 `pdfs/` 요청은 네트워크 우선으로 바로 받는다. 서비스워커 캐시는 `var-ins-quiz-v13`.
  - 12-11 첨부 중 중복 2건(`변액보험_14일_합격_학습자료-1-…` 2파일, `변액보험_장별_모의고사_8회분_문제지-…` 2파일 — md5 동일)과 삭제된 부이 PDF 5종은 넣지 않았다.
- 기록·오답노트·AI 문제는 `localStorage`(`var_ins_quiz_v1`)에만 저장. Gemini 키는 기존 학습앱과 같은 `nh_risk_quiz_gemini_key_v1` 공유.
- **피클 4회차·3·4회차 개편(v2.2)**: `data/pickle.js`에서 1·2회차(vb-1~vb-80)를 삭제하고, `tools/pickle_r4.json`(vb-121~vb-160)을 새로 작성해 `tools/make_pickle.py`로 `data/pickle.js`(vb-81~vb-160, 80문항)를 재생성했다. 3회차 40문항은 그대로 유지한다. 4회차는 제1장 10·제2장 7·제3장 16·제4장 6·직업윤리 1, O/X 8(O 4·X 4) + 4지선다 32이고, 4지선다 정답은 ①~④ 각 8문항, 가장 긴 보기가 정답인 비율은 8/32(25.0%)이다. 정기적금(24개월)·단리/복리·기간수익률·72의 법칙 역산·듀레이션·할인 방향·보유좌수·계약자적립금 등 계산·방향 8문항에 IBT 암산 팁을 넣었고, 기존 1·2·3회차와 다른 6탭 문항·보기와 겹치지 않게 새로 출제했다. 요약본(`data/pickle_summary.js`)과 다른 6탭은 건드리지 않았고, 서비스워커 캐시는 `var-ins-quiz-v13`, `VERSION_TAG`는 `v2.2`다.
- **피클 3회차(v1.8)**: `tools/pickle_r3.json`에 직접 작성한 기출 3회차 40문항(제1장 10·제2장 7·제3장 16·제4장 6·직업윤리 1, O/X 8·4지선다 32)을 추가했다. 단리·복리·정기적금·기간수익률·듀레이션 등 계산 문제와 IBT 암산 팁을 담았고, 정답 번호는 ①~④ 각 10문항, 가장 긴 보기가 정답인 4지선다는 8/32(25%)이다. `tools/pickle_r3.json` → `tools/make_pickle.py`로 `data/pickle.js`를 재생성하며, 서비스워커 캐시는 `var-ins-quiz-v9`다.
- **AI 변형 더 풀기(v1.7)**: 즉시 채점에서 채점·해설이 뜨 뒤 하단에 `✨ AI 변형` 버튼이 생긴다(`[이전] [AI 변형] [다음 문항]`). 누르면 지금 본문(이미 AI 변형이면 그 개념)을 Gemini로 변형해 **바로 다음 자리에 끼워 넣고 이동** — 진행 표시는 `N / M+1`로 이어지고, 원래 다음 문항은 그 뒤로 밀린다. 마지막 문항에서 누르면 끝에 덧붙는다. 생성 중에는 스피너(`AI가 같은 유형의 변형 문제를 만드는 중이에요`), 키가 없으면 키 설정 시트로 안내해 저장하면 누르던 변형을 이어서 만들고, 429·실패는 토스트로 알리고 풀던 자리에 둔다(보기 섞기 폴백 없음). 변형 오답은 `p.aiBank`에 들어가 오답노트·오답 복습으로 이어진다.
- **오답 재출제(v1.6)**: 즉시 채점에서 문제를 틀리면 **3~4문제 뒤** 같은 개념의 변형 문제가 다시 나온다. Gemini 키가 있고 설정(문제집 → 「틀린 문제 다시 내기」)이 켜져 있으면 AI가 새 변형을 만들고(생성 중 화면 표시), 키가 없거나 실패하면 같은 문제를 보기 순서만 바꿔 다시 낸다(🔀 표시). 세션 계획 문항수는 그대로 — 아직 안 본 맨 끝 문항과 자리를 바꾼다. 틀린 AI 변형은 `p.aiBank`에 보관돼 오답노트·오답 복습에서 다시 풀 수 있고, 맞히면 자동으로 빠진다.
- 안드로이드 뒤로가기(`popstate`), 오프라인(SW), 홈 화면 설치(manifest), 360~720px 반응형.

## 파일

```
index.html          앱 셸 (데이터 스크립트 로드)
style.css           디자인 토큰·모바일 레이아웃
app.js              라우팅·요약 렌더·퀴즈 세션·채점·해설·Gemini
data/assistants.js  탭 정의(이름·색) + 시험 정보
data/pickle.js      80문항 (생성물 — tools/make_pickle.py, 3회차 원본 tools/pickle_r3.json + 4회차 원본 tools/pickle_r4.json)
data/pickle_summary.js  요약본 (직접 작성)
data/momo.js       요약본 6장 + 80문항 (생성물 — tools/build_momo.py, 원본 tools/momo_q.json + momo_summary.json)
data/click.js      요약본 6장 + 200문항 (생성물 — tools/build_click.py, 원본 tools/click_q.json + click_summary.json)
data/bird.js       요약본 7장 + 80문항 (생성물 — tools/build_bird.py, 원본 tools/bird_q.json + bird_summary.json)
data/hack.js       요약본 8장 + 160문항 (생성물 — tools/build_hark.py, 원본 tools/hark_q.json + hark_summary.json)
data/cue.js        요약본 6장 + 160문항 (생성물 — tools/build_cue.py, 원본 tools/cue_q.json + cue_summary.json)
data/muse.js       요약본 9장 + 80문항 (생성물 — tools/build_muse.py, 원본 tools/muse_q.json + muse_summary.json)
data/README.md      자료 넣는 형식
pdfs/{id}/*.pdf     탭별 PDF 자료 26개 (피클 3은 생성물, 나머지 23개는 수호님 원본 그대로)
sw.js, manifest.json, icon-192/512.png
tools/make_pickle.py   tools/pickle_r3.json + tools/pickle_r4.json → data/pickle.js (80문항)
tools/pickle_r3.json   피클 3회차 40문항 원본(직접 작성)
tools/pickle_r4.json   피클 4회차 40문항 원본(직접 작성)
tools/check_r4.py      피클 3·4회차 80문항 구조·정답 분포·길이 편향·계산 검산·중복·PDF 메타 점검
tools/check_r3.py      (구) 피클 1·2·3회차 120문항 시절 3회차 점검 — 레거시
tools/test_ui.py       (구) Playwright 동작 테스트(피클+부이) — v1.9 부이 제거로 레거시
tools/parse_bird_pdf.py  버드 PDF → tools/bird_q.json (정답표·해설 대조)
tools/build_bird.py    버드 원본 JSON → data/bird.js
tools/check_bird.py    버드 데이터 전수 점검(문항·정답·해설·요약 구조)
tools/parse_momo_pdf.py  모모 모의고사 PDF → tools/momo_q.json (장 태그·정답표·해설 3중 대조)
tools/build_momo.py    모모 원본 JSON → data/momo.js
tools/check_momo.py    모모 데이터 전수 점검(문항·정답·해설·요약 구조)
tools/test_v19.py      v1.9 버드·모모·피클 회귀 통합 검증(Playwright)
tools/make_pickle_pdfs.py  피클 요약·문제·해설 → pdfs/pickle/*.pdf 3종 (ReportLab, Noto Sans KR)
tools/test_v20.py      v2.0~v2.1 PDF 다운로드 영역·실제 다운로드·7탭 회귀 통합 검증(Playwright)
tools/parse_muse_pdf.py  뮤즈 PDF → tools/muse_q.json (정답표·해설 머리·문항 구조 3중 대조, 영역 분류)
tools/build_muse.py    뮤즈 원본 JSON → data/muse.js
tools/check_muse.py    뮤즈 데이터 전수 점검(문항·정답·해설·요약 구조·원문 핵심 문장)
tools/test_v21.py      v2.1 뮤즈 탭(요약 9장·기출 1·2회 80문항·hideParts·PDF 다운로드) 통합 검증(Playwright)
tools/test_v22.py      v2.2 피클 탭 3·4회차 80문항·r1/r2 폴백·AI 변형·모의고사·새 PDF 다운로드·6탭 회귀 통합 검증(Playwright)
tools/build_buyi.py    (구) 부이 — v1.9에서 부이 자료 제거, 참고용 레거시
tools/check_buyi.py    부이 데이터 전수 점검(문항·보기·정답·해설·요약 구조)
tools/parse_click_pdf.py  클릭 문제 PDF 4종 → tools/click_q.json (정답표·해설·보기 3중 대조)
tools/build_click.py   클릭 원본(click_q + click_summary) → data/click.js
tools/check_click.py   클릭 데이터 전수 점검
tools/shots.py         모바일/폴드 뷰포트 스크린샷
tools/test_retry.py    오답 AI 변형 재출제 검증(키 없음·키 있음 모킹·AI 오류 폴백·설정 끄기)
tools/shots_retry.py   오답 재출제 화면 캡처 → downloads/study/var_ins_quiz_retry_*.png
tools/test_variant.py  '✨ AI 변형' 버튼 검증(표시·생성·삽입·오답노트·키 없음·429·반응형 레이아웃)
tools/shots_variant.py 'AI 변형' 화면 캡처 → downloads/study/var_ins_quiz_variant_*.png
```

## 데이터 갱신

```bash
python3 tools/make_pickle.py     # 문제 데이터 재생성(3회차: tools/pickle_r3.json, 4회차: tools/pickle_r4.json → 80문항)
python3 tools/check_r4.py        # 피클 3·4회차 80문항 데이터 전수 점검
python3 tools/test_v22.py        # 피클 3·4회차 80문항 UI·PDF 통합 검증(Playwright)
python3 tools/test_ui.py         # 로컬 서버 + Playwright 테스트
python3 tools/parse_bird_pdf.py  # 버드 PDF → tools/bird_q.json
python3 tools/build_bird.py      # 버드 원본 JSON → data/bird.js
python3 tools/check_bird.py      # 버드 데이터 전수 점검
python3 tools/parse_momo_pdf.py  # 모모 모의고사 PDF → tools/momo_q.json
python3 tools/build_momo.py      # 모모 원본 JSON → data/momo.js
python3 tools/check_momo.py      # 모모 데이터 전수 점검
python3 tools/test_v19.py        # 버드·모모·피클 회귀 통합 검증(Playwright)
python3 tools/make_pickle_pdfs.py # 피클 3·4회차 문제·정답해설 → pdfs/pickle/pickle_*_r3-4.pdf (요약은 --with-summary)
python3 tools/test_v20.py        # PDF 다운로드 7탭·실제 다운로드 검증(Playwright)
python3 tools/parse_muse_pdf.py  # 뮤즈 PDF → tools/muse_q.json
python3 tools/build_muse.py      # 뮤즈 원본 JSON → data/muse.js
python3 tools/check_muse.py      # 뮤즈 데이터 전수 점검
python3 tools/test_v21.py        # 뮤즈 탭 통합 검증(Playwright)
python3 tools/parse_click_pdf.py # 클릭 문제 PDF → tools/click_q.json
python3 tools/build_click.py     # 클릭 원본 JSON → data/click.js
python3 tools/check_click.py     # 클릭 데이터 전수 점검
python3 tools/shots.py           # 스크린샷 → downloads/study/var_ins_quiz_*.png
python3 tools/test_retry.py      # 오답 AI 변형 재출제 검증(모의 Gemini)
python3 tools/shots_retry.py     # 오답 재출제 화면 캡처 → downloads/study/var_ins_quiz_retry_*.png
python3 tools/test_variant.py    # '✨ AI 변형' 버튼 검증(모의 Gemini)
python3 tools/shots_variant.py   # 'AI 변형' 화면 캡처 → downloads/study/var_ins_quiz_variant_*.png
```

데이터를 바꾼 뒤에는 `sw.js`의 `CACHE` 버전을 올린다.
