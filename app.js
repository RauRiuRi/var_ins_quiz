/* 변액보험 학습 PWA — 앱 로직
   AI 비서 6탭 × (요약본 · 문제집 · 해설집) */
(function () {
  'use strict';

  /* ---------------------------------------------------------------- 기본 정보 */
  var AS = window.VAR_INS_ASSISTANTS || [];
  var EX = window.VAR_INS_EXAM || { name: '변액보험 판매관리사', date: '2026-12-24', items: 40, minutes: 60, pass: 70 };
  var DATA = window.VAR_INS_DATA || {};
  var SUM = window.VAR_INS_SUMMARY || {};
  var LS = 'var_ins_quiz_v1';
  var AI_KEY_LS = 'nh_risk_quiz_gemini_key_v1';
  var CIRC = ['1', '2', '3', '4', '5'];
  var AREA_FULL = {
    '제1장': '제1장 금융시장', '제2장': '제2장 생명보험', '제3장': '제3장 변액보험',
    '제4장': '제4장 공시·예금자보호', '직업윤리': '직업윤리'
  };
  var ORDER = ['제1장', '제2장', '제3장', '제4장', '직업윤리'];
  var VERSION_TAG = 'v2.1';   /* v2.1: 뮤즈 탭 추가(요약+기출 1·2회 80문항, hideParts) + 7탭 하단 PDF 다운로드 */
  var STATE_V = 2;   /* v2: 문제집·해설집 기본 세트를 '전체'에서 첫 세트로 변경 */

  /* AI 탭별 PDF 자료 — 저장소 pdfs/{id}/ 의 실제 파일. 서비스워커가 미리 받아 두지 않는다. */
  var PDFS = {
    pickle: [
      { href: 'pdfs/pickle/pickle_summary.pdf', file: '피클_변액보험_핵심요약.pdf', title: '핵심 요약본', sub: '숫자 총정리 · 제1~4장 · 직업윤리 (6개 장 27개 카드)', pages: 9, size: '113 KB' },
      { href: 'pdfs/pickle/pickle_questions_r1-3.pdf', file: '피클_변액보험_기출_1-3회차_문제지.pdf', title: '기출 1·2·3회차 문제지', sub: '120문항 (회차당 40문항 · O/X 24 + 4지선다 96) · 정답 미표시', pages: 17, size: '114 KB' },
      { href: 'pdfs/pickle/pickle_answers_r1-3.pdf', file: '피클_변액보험_기출_1-3회차_정답해설지.pdf', title: '기출 1·2·3회차 정답·해설지', sub: '빠른 정답표 3회차 + 120문항 해설', pages: 14, size: '149 KB' }
    ],
    momo: [
      { href: 'pdfs/momo/momo_summary.pdf', file: '모모_변액보험판매관리사_요약집.pdf', title: '변액보험판매관리사 요약집', sub: '요약집 1종 (7쪽) · 4개 장 핵심 정리', pages: 7, size: '147 KB' },
      { href: 'pdfs/momo/momo_mock_2rounds.pdf', file: '모모_변액보험_모의고사_2회.pdf', title: '변액보험 모의고사 2회', sub: '1·2회 각 40문항 = 80문항 + 정답·해설', pages: 17, size: '206 KB' }
    ],
    click: [
      { href: 'pdfs/click/click_summary_14day.pdf', file: '클릭_변액보험_14일_합격_학습자료.pdf', title: '14일 합격 학습자료 (요약집)', sub: '9쪽 · 14일 학습표 · 제1~4장 · 자체 연습 50문항', pages: 9, size: '319 KB' },
      { href: 'pdfs/click/click_mock_2_questions.pdf', file: '클릭_변액보험_실전모의고사_2회분_문제지.pdf', title: '실전 모의고사 2회분 문제지', sub: '1·2회 각 40문항 = 80문항', pages: 18, size: '492 KB' },
      { href: 'pdfs/click/click_mock_2_answers.pdf', file: '클릭_변액보험_실전모의고사_2회분_정답과해설.pdf', title: '실전 모의고사 2회분 정답과 해설', sub: '80문항 정답표 + 문항별 해설', pages: 8, size: '228 KB' },
      { href: 'pdfs/click/click_chapter_8_questions.pdf', file: '클릭_변액보험_장별_모의고사_8회분_문제지.pdf', title: '장별 모의고사 8회분 문제지', sub: '4개 장 × 2회 = 120문항 (회차당 15문항)', pages: 17, size: '440 KB' },
      { href: 'pdfs/click/click_chapter_8_answers.pdf', file: '클릭_변액보험_장별_모의고사_8회분_정답해설지.pdf', title: '장별 모의고사 8회분 정답·해설지', sub: '120문항 정답·해설', pages: 9, size: '272 KB' }
    ],
    bird: [
      { href: 'pdfs/bird/bird_summary_practice_2.pdf', file: '버드_변액보험_시험핵심요약과_실전연습2회.pdf', title: '시험 핵심 요약 + 실전연습 2회', sub: '21쪽 · 핵심 요약 + 1·2회 80문항 정답·해설', pages: 21, size: '138 KB' }
    ],
    hack: [
      { href: 'pdfs/hack/hark_13day_plan.pdf', file: '하크_변액보험_13일_합격플랜.pdf', title: '13일 합격 플랜', sub: '4쪽 · 일자별 학습 스케줄 + 4개 장 암기 요약', pages: 4, size: '146 KB' },
      { href: 'pdfs/hack/hark_mock_1-2_questions.pdf', file: '하크_변액보험_모의고사_1-2회_문제지.pdf', title: '모의고사 1·2회 문제지', sub: '각 40문항 = 80문항', pages: 8, size: '115 KB' },
      { href: 'pdfs/hack/hark_mock_1-2_answers.pdf', file: '하크_변액보험_모의고사_1-2회_해설.pdf', title: '모의고사 1·2회 정답·해설', sub: '80문항 정답·해설', pages: 6, size: '115 KB' },
      { href: 'pdfs/hack/hark_subject_2_questions.pdf', file: '하크_변액보험_과목별문제_2회_문제지.pdf', title: '과목별 문제 2회 문제지', sub: '1~4장 × 1·2회 = 80문항 (회차당 10문항)', pages: 8, size: '118 KB' },
      { href: 'pdfs/hack/hark_subject_2_answers.pdf', file: '하크_변액보험_과목별문제_2회_해설.pdf', title: '과목별 문제 2회 정답·해설', sub: '80문항 정답·해설', pages: 6, size: '123 KB' }
    ],
    cue: [
      { href: 'pdfs/cue/cue_13day_plan.pdf', file: 'Cue_변액보험_13일_합격_준비_계획.pdf', title: '13일 합격 준비 계획', sub: '5쪽 · Day 1~13 스케줄 + 핵심 요약 + 셀프 테스트', pages: 5, size: '350 KB' },
      { href: 'pdfs/cue/cue_mock_1_questions.pdf', file: 'Cue_변액보험_모의고사_1회_문제지.pdf', title: '모의고사 1회 문제지', sub: '40문항 · 4지선다', pages: 7, size: '579 KB' },
      { href: 'pdfs/cue/cue_mock_2_questions.pdf', file: 'Cue_변액보험_모의고사_2회_문제지.pdf', title: '모의고사 2회 문제지', sub: '40문항 · 4지선다', pages: 7, size: '594 KB' },
      { href: 'pdfs/cue/cue_mock_answers.pdf', file: 'Cue_변액보험_모의고사_정답·해설.pdf', title: '모의고사 정답·해설 (1·2회)', sub: '80문항 정답·해설', pages: 6, size: '208 KB' },
      { href: 'pdfs/cue/cue_ch1_questions_2.pdf', file: 'Cue_변액보험_제1장_금융시장·금융상품_문제_2회분.pdf', title: '제1장 금융시장·금융상품 문제 2회분', sub: '1·2회 각 10문항 = 20문항', pages: 4, size: '563 KB' },
      { href: 'pdfs/cue/cue_ch2_questions_2.pdf', file: 'Cue_변액보험_제2장_생명보험_기초·상품·세금_문제_2회분.pdf', title: '제2장 생명보험 기초·상품·세금 문제 2회분', sub: '1·2회 각 10문항 = 20문항', pages: 4, size: '563 KB' },
      { href: 'pdfs/cue/cue_ch3_questions_2.pdf', file: 'Cue_변액보험_제3장_변액보험_상품·자산운용·약관_문제_2회분.pdf', title: '제3장 변액보험 상품·자산운용·약관 문제 2회분', sub: '1·2회 각 10문항 = 20문항', pages: 4, size: '565 KB' },
      { href: 'pdfs/cue/cue_ch4_questions_2.pdf', file: 'Cue_변액보험_제4장_공시·판매_준수사항·예금자보호_문제_2회분.pdf', title: '제4장 공시·판매 준수사항·예금자보호 문제 2회분', sub: '1·2회 각 10문항 = 20문항', pages: 4, size: '549 KB' },
      { href: 'pdfs/cue/cue_chapter_answers.pdf', file: 'Cue_변액보험_과목별_정답·해설_모음.pdf', title: '과목별 정답·해설 모음 (제1~4장)', sub: '80문항 정답·해설', pages: 9, size: '255 KB' }
    ],
    muse: [
      { href: 'pdfs/muse/muse_summary_exam_2rounds.pdf', file: '뮤즈_변액보험_요약집과_기출문제_2회차.pdf', title: '요약집 + 기출문제 2회차', sub: '30쪽 · 핵심 요약(6개 장+함정·공식) + 모의고사 1·2회 80문항 정답·해설', pages: 30, size: '876 KB' }
    ]
  };

  /* ---------------------------------------------------------------- 도구 */
  function $(s, r) { return (r || document).querySelector(s); }
  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function rich(v) {
    var s = esc(v);
    s = s.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
    s = s.replace(/&lt;(\/?)(u|b)&gt;/gi, '<$1$2>');
    s = s.replace(/&lt;br\s*\/?&gt;/gi, '<br>');
    return s;
  }
  var ICONS = {
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H19v15H6.5A2.5 2.5 0 0 0 4 20.5V5.5Z"/><path d="M4 18.5A2.5 2.5 0 0 1 6.5 16H19"/>',
    list: '<path d="M8 6h12M8 12h12M8 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    note: '<path d="M5 4h9l5 5v11H5z"/><path d="M14 4v5h5"/><path d="M8 13h8M8 17h5"/>',
    sparkle: '<path d="M12 2.5l2 5.6 5.6 2-5.6 2-2 5.6-2-5.6-5.6-2 5.6-2z"/><path d="M18.6 15.4l.9 2.4 2.4.9-2.4.9-.9 2.4-.9-2.4-2.4-.9 2.4-.9z"/>',
    chevron: '<path d="M6 9l6 6 6-6"/>',
    check: '<path d="M20 6L9 17l-5-5"/>',
    x: '<path d="M18 6L6 18M6 6l12 12"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
    left: '<path d="M15 18l-6-6 6-6"/>',
    alert: '<path d="M12 9v4M12 16.5h.01"/><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
    target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1"/>',
    refresh: '<path d="M21 12a9 9 0 1 1-2.6-6.4"/><path d="M21 3v6h-6"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    play: '<path d="M8 5l11 7-11 7z"/>',
    key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/>',
    download: '<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M5 20h14"/>'
  };
  function icon(n, s) {
    s = s || 18;
    var fill = (n === 'sparkle' || n === 'play') ? 'currentColor' : 'none';
    var stroke = (n === 'sparkle' || n === 'play') ? 'none' : 'currentColor';
    return '<svg class="ic" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="' + fill + '" stroke="' + stroke +
      '" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONS[n] || '') + '</svg>';
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function mmss(sec) {
    sec = Math.max(0, Math.floor(sec));
    return pad(Math.floor(sec / 60)) + ':' + pad(sec % 60);
  }
  function dateText(ts) {
    var d = new Date(ts);
    return (d.getMonth() + 1) + '.' + d.getDate() + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function todayNum() {
    var d = new Date();
    return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  }
  function dday() {
    var p = String(EX.date || '').split('-');
    if (p.length !== 3) return '';
    var target = new Date(+p[0], +p[1] - 1, +p[2]).getTime();
    var diff = Math.round((target - todayNum()) / 86400000);
    if (diff === 0) return 'D-DAY';
    return diff > 0 ? 'D-' + diff : 'D+' + (-diff);
  }
  function toast(msg) {
    var t = $('#toast');
    if (!t) return;
    t.textContent = msg;
    t.className = 'toast show';
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { t.className = 'toast'; }, 2200);
  }

  /* ---------------------------------------------------------------- 데이터 */
  function ensureData() {
    AS.forEach(function (a) {
      if (!DATA[a.id]) DATA[a.id] = { id: a.id, questions: [], summary: [], rounds: [] };
      if (!DATA[a.id].questions) DATA[a.id].questions = [];
      if ((!DATA[a.id].summary || !DATA[a.id].summary.length) && SUM[a.id]) DATA[a.id].summary = SUM[a.id];
      if (!DATA[a.id].summary) DATA[a.id].summary = [];
      if (!DATA[a.id].rounds || !DATA[a.id].rounds.length) DATA[a.id].rounds = [{ id: 'r1', name: '1회차' }, { id: 'r2', name: '2회차' }];
    });
  }
  function A(aid) {
    for (var i = 0; i < AS.length; i++) if (AS[i].id === aid) return AS[i];
    return AS[0] || { id: 'pickle', name: '피클', a1: '#2E9E5B', a2: '#6BCB8F', initial: '피' };
  }
  function D(aid) { return DATA[aid] || { id: aid, questions: [], summary: [], rounds: [] }; }
  function hasData(aid) { var d = D(aid); return d.questions.length > 0 || d.summary.length > 0; }
  function areaList(aid) {
    var seen = {}, out = [];
    D(aid).questions.forEach(function (q) { if (!seen[q.area]) { seen[q.area] = 1; out.push(q.area); } });
    out.sort(function (a, b) {
      var ia = ORDER.indexOf(a), ib = ORDER.indexOf(b);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });
    return out;
  }
  function areaShort(a) { return a || '기타'; }
  function areaFull(a) { return AREA_FULL[a] || a || '기타'; }
  function typeLabel(q) { return q.type === 'ox' || q.opts.length === 2 ? 'O/X' : '4지선다'; }

  /* ---------------------------------------------------------------- 저장 */
  function blankState() { return { v: STATE_V, aid: 'pickle', sub: {}, per: {}, model: '', settings: { aiWrong: true } }; }
  function loadState() {
    try {
      var raw = localStorage.getItem(LS);
      if (!raw) return blankState();
      var s = JSON.parse(raw);
      if (!s || typeof s !== 'object') return blankState();
      var b = blankState();
      b.aid = s.aid || 'pickle';
      b.sub = (s.sub && typeof s.sub === 'object') ? s.sub : {};
      b.per = (s.per && typeof s.per === 'object') ? s.per : {};
      b.model = s.model || '';
      b.settings = Object.assign({ aiWrong: true }, (s.settings && typeof s.settings === 'object') ? s.settings : {});
      /* v1.9 탭 개편: 부이→모모 이관만 유지. v2.1에서 뮤즈는 실제 탭(muse)으로 부활했으므로 muse→bird 리다이렉트는 없다. */
      var OLD_AID = { buyi: 'momo' };
      if (OLD_AID[b.aid]) b.aid = OLD_AID[b.aid];
      Object.keys(OLD_AID).forEach(function (k) {
        if (b.sub && b.sub[k] != null) { if (b.sub[OLD_AID[k]] == null) b.sub[OLD_AID[k]] = b.sub[k]; delete b.sub[k]; }
        if (b.per && b.per[k]) delete b.per[k];
      });
      if ((Number(s.v) || 1) < STATE_V) {
        /* v1 → v2 1회 마이그레이션: 저장된 '전체' 선택을 지워 첫 세트가 기본이 되게 한다 */
        Object.keys(b.per).forEach(function (k) {
          var ui = b.per[k] && b.per[k].ui;
          if (ui) { delete ui.round; delete ui.exRound; }
        });
      }
      return b;
    } catch (e) { return blankState(); }
  }
  var S = loadState();
  function save() {
    try { localStorage.setItem(LS, JSON.stringify(S)); } catch (e) { }
  }
  function firstRound(aid) {
    var rs = D(aid).rounds || [];
    return rs.length ? rs[0].id : 'all';
  }
  function roundOk(aid, rid) {
    if (rid === 'all') return true;
    return (D(aid).rounds || []).some(function (r) { return r.id === rid; });
  }
  function P(aid) {
    if (!S.per[aid]) S.per[aid] = {};
    var p = S.per[aid];
    if (!p.prog) p.prog = {};
    if (!p.wrong) p.wrong = {};
    if (!p.history) p.history = [];
    if (!p.aiBank || typeof p.aiBank !== 'object') p.aiBank = {};
    if (!p.ui) p.ui = {};
    if (!p.ui.round || !roundOk(aid, p.ui.round)) p.ui.round = firstRound(aid);
    if (!p.ui.area) p.ui.area = 'all';
    if (!p.ui.mode) p.ui.mode = 'instant';
    if (!p.ui.exRound || !roundOk(aid, p.ui.exRound)) p.ui.exRound = firstRound(aid);
    if (!p.ui.exArea) p.ui.exArea = 'all';
    if (D(aid).hideParts) { p.ui.area = 'all'; p.ui.exArea = 'all'; }   /* 버드·모모·뮤즈: 파트별 분리 없이 회차 세트만 */
    if (!p.open) p.open = {};
    return p;
  }
  function subOf(aid) { return S.sub[aid] || 'summary'; }

  /* ---------------------------------------------------------------- 화면 상태 */
  var V = { screen: 'main', aid: S.aid || 'pickle', sub: subOf(S.aid || 'pickle'), sheet: null, result: null };
  var histIdx = 0;
  var SESS = null;
  var ticker = null;
  var EXPQ = {};        /* 해설집 검색어 (탭별) */
  var EXPOPEN = {};     /* 해설집 펼친 문항 */
  var WRONGMORE = {};   /* 오답노트에서 해설 펼친 문항 */
  var AI40 = { busy: false, aid: '', got: [], phase: '', err: '', needKey: false };

  function snap() {
    try { return JSON.parse(JSON.stringify(V)); } catch (e) { return { screen: 'main', aid: V.aid, sub: V.sub, sheet: null }; }
  }
  function pushView() {
    histIdx++;
    try { history.pushState({ vi: histIdx, v: snap() }, ''); } catch (e) { }
  }
  function replaceView() {
    try { history.replaceState({ vi: histIdx, v: snap() }, ''); } catch (e) { }
  }
  window.addEventListener('popstate', function (e) {
    var st = e.state;
    if (st && st.v) {
      V = st.v;
      histIdx = st.vi || 0;
      if (V.screen !== 'quiz') SESS = null;
      render();
    } else {
      V = { screen: 'main', aid: S.aid || 'pickle', sub: subOf(S.aid || 'pickle'), sheet: null, result: null };
      histIdx = 0;
      SESS = null;
      render();
    }
  });

  /* ---------------------------------------------------------------- 메인 렌더 */
  function revealActiveTab(smooth) {
    try {
      var act = document.querySelector('#tabs .tab.on');
      var wrap = $('#tabs');
      if (!act || !wrap) return;
      var target = Math.max(0, act.offsetLeft - 66);
      if (smooth && wrap.scrollTo) wrap.scrollTo({ left: target, behavior: 'smooth' });
      else wrap.scrollLeft = target;
    } catch (e) { }
  }
  function render(opts) {
    opts = opts || {};
    var html;
    if (V.screen === 'quiz' && SESS) html = viewQuiz();
    else if (V.screen === 'result' && V.result) html = viewResult();
    else if (V.screen === 'wrong') html = viewWrong();
    else html = viewMain();
    $('#app').innerHTML = html;
    if (V.screen === 'main') revealActiveTab(false);   /* 7탭 가로 스크롤 — 다시 그릴 때도 활성 탭이 보이게 */
    drawSheet();
    manageTicker();
    if (!opts.keepScroll) window.scrollTo(0, 0);
    if (V.screen === 'main' && V.sub === 'explain') applyExplainFilter();
  }
  function renderQuizOnly() {
    $('#app').innerHTML = viewQuiz();
    manageTicker();
  }

  function headerHtml(aid) {
    var a = A(aid);
    var sub = '12월 24일 시험 · 합격 70점';
    if (D(aid).questions.length) sub = D(aid).questions.length + '문항 · ' + sub;
    return '<div class="hdr-top">' +
      '<div class="brand">변</div>' +
      '<div class="hdr-t"><h1>변액보험 판매관리사</h1><p>' + esc(sub) + '</p></div>' +
      '<div class="dday"><b>' + esc(dday()) + '</b><span>12.24 시험</span></div>' +
      '</div>';
  }
  function tabsHtml(aid) {
    return '<div class="tabs" id="tabs">' + AS.map(function (a) {
      var on = a.id === aid;
      var empty = !hasData(a.id);
      return '<button class="tab' + (on ? ' on' : '') + (empty ? ' nodata' : '') + '" ' +
        'style="--a1:' + a.a1 + ';--a2:' + a.a2 + '" data-act="tab" data-aid="' + a.id + '" ' +
        'aria-pressed="' + on + '">' +
        '<span class="av">' + esc(a.initial || a.name.slice(0, 1)) + '</span>' + esc(a.name) +
        '<span class="dot"></span></button>';
    }).join('') + '</div>';
  }
  function subtabsHtml(aid, sub) {
    var d = D(aid), p = P(aid);
    var nSum = d.summary.length, nQ = d.questions.length, nWrong = Object.keys(p.wrong).filter(function (id) {
      return d.questions.some(function (q) { return q.id === id; });
    }).length + aiWrongCount(p);
    var items = [
      { id: 'summary', label: '요약본', n: nSum, ic: 'book' },
      { id: 'questions', label: '문제집', n: nQ, ic: 'list' },
      { id: 'explain', label: '해설집', n: nQ, ic: 'note' }
    ];
    return '<div class="subtabs" role="tablist">' + items.map(function (it) {
      return '<button role="tab" aria-selected="' + (sub === it.id) + '" class="' + (sub === it.id ? 'on' : '') + '" data-act="sub" data-sub="' + it.id + '">' +
        icon(it.ic, 15) + it.label + (it.n ? '<span class="n">' + it.n + '</span>' : '') + '</button>';
    }).join('') + '</div>';
  }
  function downloadsHtml(aid) {
    var list = PDFS[aid] || [];
    if (!list.length) return '';
    var a = A(aid);
    var items = list.map(function (f) {
      var meta = (f.pages ? f.pages + '쪽 · ' : '') + (f.size || '');
      return '<li class="dl-item">' +
        '<span class="dl-file" style="--ac:' + a.a1 + '">' + icon('note', 18) + '</span>' +
        '<div class="dl-meta">' +
        '<b>' + esc(f.title) + '</b>' +
        '<span>' + esc(f.sub || '') + '</span>' +
        '<em><span class="dl-fn">' + esc(f.file) + '</span>' +
        (meta ? ' <span class="dl-sz">· ' + esc(meta) + '</span>' : '') + '</em>' +
        '</div>' +
        '<a class="dl-btn" href="' + esc(f.href) + '" download="' + esc(f.file) + '" type="application/pdf" ' +
        'aria-label="' + esc(f.file) + ' 다운로드">' + icon('download', 15) + '<span>다운로드</span></a>' +
        '</li>';
    }).join('');
    return '<section class="dl" id="pdfDownloads" aria-labelledby="pdfDlTitle">' +
      '<div class="dl-hd"><span class="dl-hd-ic" style="--ac:' + a.a1 + '">' + icon('download', 19) + '</span>' +
      '<div class="grow"><h3 id="pdfDlTitle">PDF 자료 다운로드</h3>' +
      '<p>' + esc(a.name) + ' 탭 자료 ' + list.length + '개 · 파일을 내려받아 오프라인에서도 볼 수 있어요.</p></div></div>' +
      '<ul class="dl-list">' + items + '</ul></section>';
  }
  function footerHtml() {
    return '<p class="foot">기록·오답노트는 이 기기에만 저장돼요.<br>변액보험 판매관리사 대비 학습 앱 · ' + VERSION_TAG + '</p>';
  }

  function viewMain() {
    var aid = V.aid, sub = V.sub;
    var body;
    if (!hasData(aid)) body = emptyState(aid, sub);
    else if (sub === 'summary') body = viewSummary(aid);
    else if (sub === 'questions') body = viewQuestions(aid);
    else body = viewExplain(aid);
    return '<div class="hdr">' + headerHtml(aid) + tabsHtml(aid) + '</div>' +
      subtabsHtml(aid, sub) + body + downloadsHtml(aid) + footerHtml();
  }

  /* ---------------------------------------------------------------- 요약본 */
  function viewSummary(aid) {
    var d = D(aid), p = P(aid), a = A(aid);
    var openCount = d.summary.filter(function (c) { return p.open[c.id]; }).length;
    var allOpen = d.summary.length > 0 && openCount === d.summary.length;
    var hero = '<div class="card hero" style="--ac:' + a.a1 + ';--ac2:' + a.a2 + '">' +
      '<div class="hi">' + icon('book', 22) + '</div>' +
      '<div class="grow"><h2>' + esc(a.name) + ' 요약본</h2>' +
      '<p>' + d.summary.length + '개 장 · ' + countSections(d) + '개 핵심 카드</p></div></div>';

    var chapters = d.summary.map(function (c, i) {
      var open = !!p.open[c.id];
      var num = c.id === 'nums' ? '★' : (i);
      return '<section class="card chap' + (open ? ' open' : '') + '">' +
        '<button class="chh" data-act="chap" data-id="' + esc(c.id) + '" aria-expanded="' + open + '">' +
        '<span class="cn">' + esc(String(num)) + '</span>' +
        '<span class="ct"><b>' + esc(c.title) + '</b><span>' + esc(c.sub || '') + ' · ' + c.sections.length + '개</span></span>' +
        '<span class="cv">' + icon('chevron', 18) + '</span></button>' +
        '<div class="cbdy">' + c.sections.map(function (s) {
          return '<div class="sect"><h4>' + esc(s.t) + '</h4>' + s.blocks.map(blockHtml).join('') + '</div>';
        }).join('') + '</div></section>';
    }).join('');

    return hero +
      '<div class="sec-hd"><h3>장별 핵심 정리</h3>' +
      '<button class="chip" data-act="chap-all">' + (allOpen ? '모두 접기' : '모두 펼치기') + '</button></div>' +
      chapters;
  }
  function countSections(d) {
    var n = 0;
    d.summary.forEach(function (c) { n += (c.sections || []).length; });
    return n;
  }
  function blockHtml(b) {
    if (!b) return '';
    if (b.k === 'p') return '<p>' + rich(b.x) + '</p>';
    if (b.k === 'ul') return '<ul>' + (b.x || []).map(function (x) { return '<li>' + rich(x) + '</li>'; }).join('') + '</ul>';
    if (b.k === 'table') {
      return '<div class="tbl"><table><thead><tr>' + (b.head || []).map(function (h) { return '<th>' + esc(h) + '</th>'; }).join('') +
        '</tr></thead><tbody>' + (b.rows || []).map(function (r) {
          return '<tr>' + r.map(function (c) { return '<td>' + rich(c) + '</td>'; }).join('') + '</tr>';
        }).join('') + '</tbody></table></div>';
    }
    if (b.k === 'tip' || b.k === 'trap') {
      var isTrap = b.k === 'trap';
      var tipBody = Object.prototype.toString.call(b.x) === '[object Array]'
        ? '<ul>' + b.x.map(function (x) { return '<li>' + rich(x) + '</li>'; }).join('') + '</ul>'
        : rich(b.x);
      return '<div class="callout' + (isTrap ? ' trap' : '') + '"><span class="lb">' +
        icon(isTrap ? 'alert' : 'check', 11) + esc(b.label || (isTrap ? '함정' : 'TIP')) + '</span>' + tipBody + '</div>';
    }
    return '';
  }

  /* ---------------------------------------------------------------- 문제집 */
  function statsOf(aid) {
    var d = D(aid), p = P(aid), learned = 0, ok = 0, wrong = 0;
    d.questions.forEach(function (q) {
      var r = p.prog[q.id];
      if (r) { learned++; if (r.ok) ok++; }
    });
    Object.keys(p.wrong).forEach(function (id) {
      if (d.questions.some(function (q) { return q.id === id; })) wrong++;
    });
    wrong += aiWrongCount(p);        /* 🤖 AI 변형 오답도 오답노트 숫자에 더한다 */
    return { n: d.questions.length, learned: learned, ok: ok, acc: learned ? Math.round(ok / learned * 100) : 0, wrong: wrong };
  }
  function roundCount(aid, round) {
    if (round === 'all') return D(aid).questions.length;
    return D(aid).questions.filter(function (q) { return q.round === round; }).length;
  }
  function filteredQs(aid) {
    var p = P(aid), ui = p.ui;
    return D(aid).questions.filter(function (q) {
      if (ui.round !== 'all' && q.round !== ui.round) return false;
      if (ui.area !== 'all' && q.area !== ui.area) return false;
      return true;
    });
  }
  function viewQuestions(aid) {
    var d = D(aid), p = P(aid), a = A(aid), ui = p.ui;
    var st = statsOf(aid);
    var list = filteredQs(aid);
    var mockN = Math.min(EX.items || 40, list.length);
    var startN = ui.mode === 'mock' ? mockN : list.length;

    var stats = '<div class="stat3">' +
      statBox(st.learned + '<small> / ' + st.n + '</small>', '학습한 문항') +
      statBox((st.learned ? st.acc + '%' : '—'), '정답률') +
      statBox(st.wrong + '<small> 문항</small>', '오답노트') +
      '</div>';

    var resume = '';
    if (p.session && p.session.questions && p.session.questions.length && !p.session.submitted) {
      var ansN = Object.keys(p.session.answers || {}).length;
      resume = '<div class="card resume">' +
        '<div class="rt"><b>이어 풀기 · ' + esc(p.session.title) + '</b>' +
        '<span>' + (p.session.i + 1) + ' / ' + p.session.questions.length + ' 진행 · 답한 문항 ' + ansN + '</span></div>' +
        '<button data-act="resume">이어서</button>' +
        '<button class="x" data-act="drop-session" aria-label="이어 풀기 삭제">' + icon('x', 16) + '</button></div>';
    }

    /* 세트 칩: 1회차 → 2회차 … 먼저, '전체'는 맨 뒤 */
    var roundChips = '<div class="chips wrap">' +
      d.rounds.map(function (r) {
        return chip(r.name, roundCount(aid, r.id) + '문항', ui.round === r.id, 'round', r.id);
      }).join('') +
      chip('전체', roundCount(aid, 'all') + '문항', ui.round === 'all', 'round', 'all') + '</div>';

    var areaChips = d.hideParts ? '' : '<div class="chips wrap">' +
      chip('전체', list.length + '문항', ui.area === 'all', 'area', 'all') +
      areaList(aid).map(function (ar) {
        var c = d.questions.filter(function (q) {
          return q.area === ar && (ui.round === 'all' || q.round === ui.round);
        }).length;
        return c ? chip(ar, c + '문항', ui.area === ar, 'area', ar) : '';
      }).join('') + '</div>';
    var partField = d.hideParts ? '' : '<div class="field"><div class="lb"><b>파트별</b><span>선택한 회차에 연동</span></div>' + areaChips + '</div>';

    var modes = '<div class="modes">' +
      '<button class="mode' + (ui.mode === 'instant' ? ' on' : '') + '" data-act="mode" data-mode="instant">' +
      '<span class="mi">' + icon('target', 16) + '즉시 채점</span><p>보기를 고르면 바로 정답·해설</p></button>' +
      '<button class="mode' + (ui.mode === 'mock' ? ' on' : '') + '" data-act="mode" data-mode="mock">' +
      '<span class="mi">' + icon('clock', 16) + '실전 모의고사</span><p>' + (EX.minutes || 60) + '분 · 제출 후 채점</p></button>' +
      '</div>';

    var roundHint = (function () {
      if (ui.round === 'all') return '세트 ' + d.rounds.length + '개 · ' + d.questions.length + '문항';
      var r = d.rounds.filter(function (x) { return x.id === ui.round; })[0];
      return r ? (r.name + (r.sub ? ' · ' + r.sub : '')) : (roundCount(aid, ui.round) + '문항');
    })();
    var setup = '<div class="card setup" style="--ac:' + a.a1 + ';--ac2:' + a.a2 + '">' +
      '<h3>' + esc(a.name) + ' 문제집</h3>' +
      '<p class="lead">' + (d.hideParts ? '회차 세트와 풀이 모드를 선택하세요.' : '세트(회차)와 파트를 고르고 풀이 모드를 선택하세요.') + '</p>' +
      '<div class="field"><div class="lb"><b>세트</b><span>' + esc(roundHint) + '</span></div>' + roundChips + '</div>' +
      partField +
      '<div class="field"><div class="lb"><b>풀이 모드</b><span></span></div>' + modes + '</div>' +
      '<div class="startbar"><button class="btn accent block" data-act="start"' + (startN ? '' : ' disabled') + '>' +
      icon('play', 17) + (startN ? startN + '문항 풀기' : '풀 수 있는 문항이 없어요') + '</button>' +
      '<p class="cnt">' + (ui.mode === 'mock'
        ? '실전 모의고사는 ' + (EX.minutes || 60) + '분 타이머로 ' + mockN + '문항을 풀어요'
        : '답을 고르면 바로 채점되고 오답은 자동 저장돼요') + '</p></div>' +
      '</div>';

    var pct = st.n ? Math.round(st.learned / st.n * 100) : 0;
    var util = '<div class="util">' +
      '<button class="ai" data-act="ai" style="--ac:' + a.a1 + '">' +
      '<span class="ui">' + icon('sparkle', 16) + '</span><span class="grow"><b>AI 새 40문항</b>' +
      '<span>' + (p.ai40 ? '지난 AI 문제 ' + p.ai40.questions.length + '문항' : 'Gemini가 새로 출제') + '</span></span></button>' +
      '<button data-act="wrong" style="--ac:' + a.a1 + '">' +
      '<span class="ui">' + icon('note', 16) + '</span><span class="grow"><b>오답노트</b>' +
      '<span>' + (st.wrong ? st.wrong + '문항 다시 풀기' : '틀린 문항이 없어요') + '</span></span></button>' +
      '</div>';

    /* 🔁 오답 재출제 설정 줄 — 누르면 AI 새 40문항 화면(키·설정)으로 간다 */
    var retryRow = '<button class="retryrow" data-act="retry-cfg" style="--ac:' + a.a1 + ';--ac2:' + a.a2 + '" aria-label="오답 재출제 설정">' +
      '<span class="ri">' + icon('refresh', 16) + '</span>' +
      '<span class="grow"><b>틀린 문제 다시 내기</b><span>' +
      (aiKey()
        ? (aiWrongOn() ? '틀리면 3~4문제 뒤 AI 변형으로 다시 나와요' : '꺼져 있어요 — 눌러서 켜기')
        : '키를 넣으면 AI 변형, 없으면 같은 문제로 다시 나와요') +
      '</span></span>' +
      '<span class="state' + (aiKey() && aiWrongOn() ? ' on' : '') + '">' +
      (aiKey() ? (aiWrongOn() ? 'ON' : 'OFF') : '설정') + '</span></button>';

    var hist = '';
    if (p.history.length) {
      hist = '<div class="card hist" style="margin-top:10px"><div class="sec-hd" style="margin:2px 0 4px"><h3>최근 기록</h3>' +
        '<span class="tiny muted">학습 ' + pct + '%</span></div>' +
        p.history.slice(0, 3).map(function (h) {
          return '<div class="hrow"><div class="hs"><b>' + h.score + '</b><span>점</span></div>' +
            '<div class="ht"><b>' + esc(h.title) + '</b><span>' + esc(dateText(h.ts)) + ' · ' + h.correct + '/' + h.total + '문항</span></div>' +
            '<span class="badge ' + (h.score >= (EX.pass || 70) ? 'ok' : 'no') + '">' + (h.score >= (EX.pass || 70) ? '합격선' : '복습') + '</span></div>';
        }).join('') + '</div>';
    }

    return resume + stats + setup + util + retryRow + hist;
  }
  function statBox(v, label) { return '<div class="s"><b>' + v + '</b><span>' + esc(label) + '</span></div>'; }
  function chip(label, n, on, act, val) {
    return '<button class="chip' + (on ? ' on' : '') + '" data-act="' + act + '" data-val="' + esc(val) + '">' +
      esc(label) + '<span class="n">' + esc(n) + '</span></button>';
  }

  /* ---------------------------------------------------------------- 퀴즈 */
  function qMap(sess) {
    var m = {};
    sess.questions.forEach(function (q) { m[q.id] = q; });
    return m;
  }
  function pickSpread(arr, n) {
    if (arr.length <= n) return arr.slice();
    var out = [], step = arr.length / n;
    for (var i = 0; i < n; i++) out.push(arr[Math.floor(i * step)]);
    return out;
  }
  function pickMock(list, n) {
    if (list.length <= n) return list.slice();
    var groups = {}, order = [];
    list.forEach(function (q) {
      var a = q.area || '기타';
      if (!groups[a]) { groups[a] = []; order.push(a); }
      groups[a].push(q);
    });
    var total = list.length, alloc = {}, used = 0;
    order.forEach(function (a) {
      var c = Math.min(groups[a].length, Math.round(groups[a].length / total * n));
      alloc[a] = c; used += c;
    });
    var keys = order.slice().sort(function (a, b) { return groups[b].length - groups[a].length; });
    var guard = 0;
    while (used > n && guard++ < 300) {
      var k = keys[guard % keys.length];
      if (alloc[k] > 0) { alloc[k]--; used--; }
    }
    while (used < n && guard++ < 600) {
      var k2 = keys[guard % keys.length];
      if (alloc[k2] < groups[k2].length) { alloc[k2]++; used++; }
    }
    var picked = [];
    order.forEach(function (a) { picked = picked.concat(pickSpread(groups[a], alloc[a])); });
    var idx = {}; list.forEach(function (q, i) { idx[q.id] = i; });
    picked.sort(function (x, y) { return idx[x.id] - idx[y.id]; });
    return picked;
  }
  function startSession(aid, questions, mode, title, source, replace) {
    if (!questions.length) { toast('문항이 없어요'); return; }
    var p = P(aid);
    SESS = {
      aid: aid, title: title, mode: mode, source: source || 'round',
      questions: JSON.parse(JSON.stringify(questions)), i: 0, answers: {},
      startedAt: Date.now(), limitSec: mode === 'mock' ? (EX.minutes || 60) * 60 : 0, submitted: false,
      /* 🔁 오답 재출제: retry=[{q, after}] · planLen=계획 문항수 · maxI=가장 멀리 간 번호 · loading=AI 생성 중 */
      retry: [], planLen: questions.length, maxI: 0, loading: false, tok: 0
    };
    p.session = SESS;
    save();
    V.screen = 'quiz'; V.sheet = null; V.result = null;
    if (replace) replaceView(); else {
      if (V.sheet) replaceView(); else pushView();
    }
    render();
  }
  function sessionQ(i) {
    if (!SESS) return null;
    return SESS.questions[i] || null;
  }
  function answeredCount(sess) { return Object.keys(sess.answers || {}).length; }
  function correctCount(sess) {
    var n = 0;
    sess.questions.forEach(function (q) {
      if (sess.answers[q.id] === q.ans) n++;
    });
    return n;
  }
  function viewQuiz() {
    if (!SESS) return viewMain();
    var a = A(SESS.aid);
    if (SESS.loading) return viewQuizLoading(a);
    var q = sessionQ(SESS.i);
    if (!q) { return viewMain(); }
    var picked = SESS.answers[q.id];
    var isOx = (q.type === 'ox' || q.opts.length === 2);
    var lock = SESS.mode === 'instant' && picked != null;
    var remain = SESS.limitSec ? SESS.limitSec - Math.floor((Date.now() - SESS.startedAt) / 1000) : 0;

    var top = '<div class="qtop">' +
      '<button class="iconbtn" data-act="quiz-close" aria-label="닫기">' + icon('x', 20) + '</button>' +
      '<div class="qt"><b>' + esc(SESS.title) + '</b><span>' + (SESS.i + 1) + ' / ' + SESS.questions.length +
      (SESS.mode === 'instant' ? ' · 정답 ' + correctCount(SESS) : ' · 모의고사') + '</span></div>' +
      (SESS.mode === 'mock'
        ? '<span class="timer' + (remain <= 300 ? ' danger' : '') + '" id="timer">' + icon('clock', 14) + mmss(remain) + '</span>'
        : '<span class="badge ac" style="height:36px;border-radius:11px;--ac:' + a.a1 + '">즉시 채점</span>') +
      '</div>';

    var prog = '<div class="qprog"><i style="width:' + Math.round((SESS.i + 1) / SESS.questions.length * 100) + '%"></i></div>';

    var meta = '<div class="qmeta">' + '<span class="qnum">Q' + (SESS.i + 1) + '</span>' +
      '<span class="badge">' + esc(areaFull(q.area)) + '</span>' +
      '<span class="badge">' + typeLabel(q) + '</span>' +
      (SESS.source === 'ai' ? '<span class="badge ac" style="--ac:' + a.a1 + '">AI 생성</span>' : '') +
      (SESS.source === 'wrong' ? '<span class="badge warn">오답 복습</span>' : '') +
      (q.ai ? '<span class="badge ac" style="--ac:' + a.a1 + '">🤖 AI 변형</span>' : '') +
      (q.builtin ? '<span class="badge warn">🔀 오답 재출제</span>' : '') +
      '</div>';

    var opts = q.opts.map(function (o, k) {
      var cls = 'opt';
      if (lock) {
        if (k === q.ans) cls += ' ok locked';
        else if (k === picked) cls += ' no locked';
        else cls += ' dim locked';
      } else if (picked === k) cls += ' sel';
      return '<button class="' + cls + '" data-act="pick" data-k="' + k + '"' + (lock ? ' aria-disabled="true"' : '') + '>' +
        '<span class="ob">' + (isOx ? (k === 0 ? 'O' : 'X') : CIRC[k]) + '</span>' +
        '<span class="ot">' + rich(o) + '</span>' +
        ((lock && k === q.ans) ? '<span style="color:var(--ok)">' + icon('check', 18) + '</span>' : '') +
        ((lock && k === picked && picked !== q.ans) ? '<span style="color:var(--no)">' + icon('x', 18) + '</span>' : '') +
        '</button>';
    }).join('');

    var fb = '';
    if (lock) {
      var ok = picked === q.ans;
      var reNote = (!ok && SESS.mode === 'instant' && SESS.i < SESS.questions.length - 1)
        ? '<div class="rt">' + (q.ai || q.builtin ? '같은 개념으로 한 번 더 나와요' : '3~4문제 뒤 같은 개념의 변형 문제로 다시 나와요') + '</div>'
        : '';
      fb = '<div class="fback ' + (ok ? 'ok' : 'no') + '">' +
        '<div class="fh">' + icon(ok ? 'check' : 'x', 17) +
        (ok ? '정답이에요' : '정답은 ' + (isOx ? (q.ans === 0 ? 'O' : 'X') : (q.ans + 1) + '번')) + '</div>' +
        '<div class="fb">' + rich(q.exp) + reNote + '</div></div>';
    }

    var card = '<div class="card qcard" style="--ac:' + a.a1 + '">' +
      meta + '<div class="qstem">' + rich(q.stem) + '</div>' +
      '<div class="opts" style="--ac:' + a.a1 + ';--ac2:' + a.a2 + '">' + opts + '</div>' + fb + '</div>';

    var last = SESS.i >= SESS.questions.length - 1;
    var canVar = picked != null;      /* 채점·해설이 뜬 뒤에만 같은 문제 AI 변형 버튼 */
    var foot = '';
    if (SESS.mode === 'instant') {
      foot = '<div class="row">' +
        (SESS.i > 0 ? '<button class="btn ghost qprev" data-act="prev">' + icon('left', 17) + '이전</button>' : '') +
        (canVar ? '<button class="btn soft aivar" style="--ac:' + a.a1 + '" data-act="ai-same" aria-label="같은 문제를 AI 변형으로 한 번 더 풀기">' +
          icon('sparkle', 16) + '<span>AI 변형</span></button>' : '') +
        '<button class="btn primary grow" data-act="next"' + (picked == null ? ' disabled' : '') + '>' +
        (last ? '결과 보기' : '다음 문항') + icon('arrow', 17) + '</button></div>' +
        (picked == null ? '<p class="hint">보기를 고르면 바로 채점돼요</p>'
          : '<p class="hint">AI 변형을 누르면 같은 유형의 새 문제를 바로 뒤에 넣어요</p>');
    } else {
      foot = '<div class="row">' +
        (SESS.i > 0 ? '<button class="btn ghost" style="width:104px" data-act="prev">' + icon('left', 17) + '이전</button>' : '') +
        (last
          ? '<button class="btn primary grow" data-act="submit">답안 제출하기</button>'
          : '<button class="btn primary grow" data-act="next">다음 문항' + icon('arrow', 17) + '</button>') +
        '</div><p class="hint">답한 문항 ' + answeredCount(SESS) + ' / ' + SESS.questions.length + ' — 마지막에 한 번에 채점해요</p>';
    }
    return top + prog + card + '<div class="qfoot">' + foot + '</div>';
  }
  function viewQuizLoading(a) {
    var man = SESS.loadingKind === 'manual';
    var total = SESS.questions.length + (man ? 1 : 0);
    var top = '<div class="qtop">' +
      '<button class="iconbtn" data-act="quiz-close" aria-label="닫기">' + icon('x', 20) + '</button>' +
      '<div class="qt"><b>' + esc(SESS.title) + '</b><span>' + Math.min(SESS.i + 2, total) + ' / ' + total +
      ' · ' + (man ? 'AI 변형' : '오답 재출제') + '</span></div>' +
      '<span style="width:40px"></span></div>';
    return top + '<div class="card qcard qload">' +
      '<div class="spin"></div>' +
      '<b style="font-size:14px;display:block">' + esc(SESS.loadingMsg || 'AI가 새 변형 문제를 만들고 있어요') + '</b>' +
      '<p class="note" style="margin-top:8px">' + (man
        ? '지금 푼 문제를 같은 유형의 새 문제로 한 번 더 냅니다. 풀던 자리는 그대로 남아 있어요.'
        : '방금 틀린 문제와 같은 개념을 다른 사례·보기로 다시 냅니다. 실패하면 같은 문제를 보기 순서만 바꿔 이어가요.') + '</p>' +
      '</div>';
  }
  function manageTicker() {
    if (ticker) { clearInterval(ticker); ticker = null; }
    if (!(V.screen === 'quiz' && SESS && SESS.mode === 'mock' && !SESS.submitted)) return;
    ticker = setInterval(function () {
      if (!SESS) return;
      var remain = SESS.limitSec - Math.floor((Date.now() - SESS.startedAt) / 1000);
      var el = $('#timer');
      if (el) {
        el.innerHTML = icon('clock', 14) + mmss(remain);
        el.className = 'timer' + (remain <= 300 ? ' danger' : '');
      }
      if (remain <= 0) {
        clearInterval(ticker); ticker = null;
        finishSession(true);
      }
    }, 1000);
  }
  function recordAnswer(q, choice) {
    var p = P(SESS.aid);
    var ok = choice === q.ans;
    var base = q.baseId || q.id;      /* AI 변형·재출제 문항의 진도는 원본 문항 id에 기록한다 */
    if (SESS.source !== 'ai') {       /* AI 세트는 매번 새 문제라 기록을 남기지 않음 */
      var prev = p.prog[base] || {};
      p.prog[base] = { ok: ok, ts: Date.now(), n: (prev.n || 0) + 1 };
      if (!ok) {
        p.wrong[base] = { n: ((p.wrong[base] || {}).n || 0) + 1, ts: Date.now() };
        if (q.ai) saveAiWrong(q);     /* AI 변형 오답은 문항 자체를 보관해 오답노트에서 다시 푼다 */
      } else {
        if (p.wrong[base] && SESS.source === 'wrong') delete p.wrong[base];
        if (q.ai) dropAiWrong(q.id);
      }
    } else if (q.ai) {                /* AI 40문항 세트에서 만든 변형도 오답노트에는 남긴다 */
      if (!ok) saveAiWrong(q); else dropAiWrong(q.id);
    }
    if (!ok) insertRetry(q);          /* 3~4문제 뒤 같은 개념으로 다시 출제 */
    save();
  }
  /* ============ 🔁 오답 재출제 (3~4문제 뒤 다시) ============
     · 틀린 순간 retry 큐에 {q, after}를 넣고, 새 문제를 한 문제 낼 때마다 after를 1씩 줄인다.
     · after가 0이 되면 그 자리에 같은 개념의 변형 문제를 끼워 넣는다(계획 문항수는 그대로 — 맨 끝 문항과 바꿔치기).
     · Gemini 키가 있고 설정이 켜져 있으면 새 AI 변형을 만들고, 없거나 실패하면 같은 문제를 보기 순서만 바꿔 다시 낸다. */
  function insertRetry(q) {
    if (!SESS || SESS.mode !== 'instant' || SESS.loading) return;
    if (!SESS.retry) SESS.retry = [];
    if (SESS.retry.length >= 3) return;                     /* 한 세션에 대기 항목은 3개까지 */
    SESS.retry.push({ q: JSON.parse(JSON.stringify(q)), after: 3 + (Math.random() < 0.5 ? 0 : 1) });
  }
  function dueRetry() {
    if (!SESS || !SESS.retry || !SESS.retry.length) return null;
    SESS.retry.forEach(function (e) { e.after -= 1; });
    for (var i = 0; i < SESS.retry.length; i++) {
      if (SESS.retry[i].after <= 0) return SESS.retry.splice(i, 1)[0];
    }
    return null;
  }
  /* 만들어진 변형 문항을 지금 문항 바로 뒤(제자리)에 끼워 넣고 그 문항으로 이동 */
  function placeRetry(q, at) {
    if (!SESS || !q) return false;
    if (at >= SESS.questions.length) { SESS.loading = false; renderQuizOnly(); return false; }
    q.retry = true;
    SESS.questions.splice(at, 0, q);
    if (SESS.questions.length > (SESS.planLen || SESS.questions.length - 1)) {
      SESS.questions.splice(SESS.questions.length - 1, 1);  /* 계획 문항수 유지 — 아직 안 푼 맨 끝 문항과 교체 */
    }
    delete SESS.answers[q.id];
    SESS.loading = false;
    SESS.i = at;
    SESS.maxI = Math.max(SESS.maxI || 0, at);
    P(SESS.aid).session = SESS;
    save();
    renderQuizOnly();
    window.scrollTo(0, 0);
    return true;
  }
  function serveRetry(entry) {
    if (!SESS || !entry || !entry.q) return false;
    var at = SESS.i + 1;
    if (at >= SESS.questions.length) { toast('세션 맨 끝이라 다시 낼 자리가 없어요'); return true; }
    var seed = entry.q;
    var wantAi = aiWrongOn() && !!aiKey() && SESS.source !== 'ai';
    if (!wantAi) { placeRetry(builtinVariant(seed), at); return true; }
    var tok = (SESS.tok = (SESS.tok || 0) + 1);
    SESS.loading = true;
    SESS.loadingMsg = 'AI가 틀린 문제를 새 변형으로 만드는 중이에요';
    P(SESS.aid).session = SESS;
    save();
    renderQuizOnly();
    window.scrollTo(0, 0);
    aiVariant(seed).then(function (v) {
      if (!SESS || SESS.tok !== tok || !SESS.loading) return;
      if (placeRetry(v, at)) toast('🤖 틀린 문제를 AI 변형으로 다시 냈어요');
    }).catch(function (err) {
      if (!SESS || SESS.tok !== tok || !SESS.loading) return;
      SESS.loading = false;
      var msg = (err && err.message) || 'AI 변형을 만들지 못했어요';
      if (placeRetry(builtinVariant(seed), at)) toast(msg + ' — 보기 순서만 바꿔 다시 냈어요');
    });
    return true;
  }
  /* ============ 🤖 같은 문제 AI 변형 — 버튼으로 한 번 더 ============
     · 채점·해설이 뜬 문항에서 누르면 그 문항(이미 AI 변형이어도 그 개념)을 Gemini로 변형해
       바로 다음 자리에 넣고 이동한다. 계획 문항수도 1 늘려 진행 표시가 자연스럽게 이어진다.
     · 키가 없으면 조용한 폴백 없이 키 설정 시트로 안내하고, 실패·429는 토스트로 알리고 풀던 자리에 둔다. */
  function manualVariant() {
    if (!SESS || SESS.loading) return;
    var q = sessionQ(SESS.i);
    if (!q) return;
    if (SESS.mode !== 'instant') { toast('즉시 채점에서만 쓸 수 있어요'); return; }
    if (SESS.answers[q.id] == null) { toast('보기를 먼저 골라 주세요'); return; }
    if (!aiKey()) {
      toast('Gemini 키를 넣으면 같은 문제의 AI 변형을 만들 수 있어요');
      AI40 = { busy: false, aid: SESS.aid, got: [], phase: '', err: '', needKey: true, from: 'variant' };
      V.sheet = { type: 'ai' };
      pushView(); drawSheet();
      return;
    }
    var tok = (SESS.tok = (SESS.tok || 0) + 1);
    SESS.loading = true;
    SESS.loadingKind = 'manual';
    SESS.loadingMsg = 'AI가 같은 유형의 변형 문제를 만드는 중이에요';
    P(SESS.aid).session = SESS;
    save();
    renderQuizOnly();
    window.scrollTo(0, 0);
    aiVariant(q).then(function (v) {
      if (!SESS || SESS.tok !== tok || !SESS.loading) return;
      insertManualVariant(v);
    }).catch(function (err) {
      if (!SESS || SESS.tok !== tok || !SESS.loading) return;
      SESS.loading = false;
      SESS.loadingKind = '';
      P(SESS.aid).session = SESS;
      save();
      renderQuizOnly();
      window.scrollTo(0, 0);
      toast(((err && err.message) || 'AI 변형을 만들지 못했어요') + ' — 잠시 뒤 다시 눌러 주세요');
    });
  }
  function insertManualVariant(v) {
    if (!SESS || !v) return false;
    var at = SESS.i + 1;
    var oldMax = SESS.maxI || 0;
    SESS.questions.splice(at, 0, v);
    delete SESS.answers[v.id];
    SESS.planLen = (SESS.planLen || SESS.questions.length - 1) + 1;   /* 계획 문항수도 1 늘린다 */
    SESS.maxI = (at <= oldMax) ? oldMax + 1 : at;
    SESS.i = at;
    SESS.loading = false;
    SESS.loadingKind = '';
    P(SESS.aid).session = SESS;
    save();
    renderQuizOnly();
    window.scrollTo(0, 0);
    toast('🤖 같은 문제의 AI 변형을 바로 뒤에 넣었어요');
    return true;
  }
  function finishSession(auto) {
    if (!SESS) return;
    var sess = SESS;
    var total = sess.questions.length, correct = 0;
    var parts = {};
    sess.questions.forEach(function (q) {
      var ok = sess.answers[q.id] === q.ans;
      if (ok) correct++;
      if (!parts[q.area]) parts[q.area] = { area: q.area, total: 0, correct: 0 };
      parts[q.area].total++;
      if (ok) parts[q.area].correct++;
      if (sess.mode === 'mock' && sess.answers[q.id] != null) recordAnswer(q, sess.answers[q.id]);
    });
    var score = total ? Math.round(correct / total * 100) : 0;
    var wrong = sess.questions.filter(function (q) { return sess.answers[q.id] !== q.ans; }).map(function (q) {
      return { id: q.id, baseId: q.baseId || '', ai: !!q.ai, stem: q.stem, area: q.area, answer: q.ans, opts: q.opts, exp: q.exp, picked: sess.answers[q.id] };
    });
    var elapsed = Math.min(sess.limitSec || 0, Math.floor((Date.now() - sess.startedAt) / 1000)) || Math.floor((Date.now() - sess.startedAt) / 1000);
    var partArr = ORDER.filter(function (a) { return parts[a]; }).map(function (a) { return parts[a]; });
    Object.keys(parts).forEach(function (k) { if (ORDER.indexOf(k) < 0) partArr.push(parts[k]); });

    var p = P(sess.aid);
    p.history.unshift({
      ts: Date.now(), title: sess.title, total: total, correct: correct,
      score: score, mode: sess.mode
    });
    if (p.history.length > 30) p.history.length = 30;
    p.session = null;
    save();

    V.result = {
      aid: sess.aid, title: sess.title, total: total, correct: correct, score: score,
      pass: score >= (EX.pass || 70), parts: partArr, wrong: wrong, elapsed: elapsed,
      mode: sess.mode, auto: !!auto, source: sess.source
    };
    SESS = null;
    V.screen = 'result';
    replaceView();
    render();
  }

  /* ---------------------------------------------------------------- 결과 */
  function viewResult() {
    var r = V.result;
    var a = A(r.aid);
    var pass = r.pass;
    var wrongN = r.wrong.length;
    var head = '<div class="qtop"><button class="iconbtn" data-act="go-main" aria-label="닫기">' + icon('x', 20) + '</button>' +
      '<div class="qt"><b>채점 결과</b><span>' + esc(r.title) + '</span></div>' +
      '<span style="width:40px"></span></div>';

    var card = '<div class="card result" style="--ac:' + (pass ? '#178F58' : '#D93A40') + '">' +
      '<div class="score-ring" style="--p:' + r.score + '"><div class="sv"><b>' + r.score + '</b><span>100점 만점</span></div></div>' +
      '<h2>' + (pass ? '합격선이에요!' : '조금 더 다듬어요') + '</h2>' +
      '<p>' + r.correct + ' / ' + r.total + '문항 정답 · ' + mmss(r.elapsed) + ' 소요' +
      (r.auto ? ' · 시간 종료' : '') + '</p>' +
      '<div class="row" style="margin-top:14px;justify-content:center">' +
      '<span class="badge ' + (pass ? 'ok' : 'no') + '">합격 기준 ' + (EX.pass || 70) + '점</span>' +
      '<span class="badge">' + (r.mode === 'mock' ? '실전 모의고사' : '즉시 채점') + '</span></div></div>';

    var parts = '<div class="sec-hd"><h3>파트별 성적</h3></div><div class="card parts">' +
      r.parts.map(function (p) {
        var pct = p.total ? Math.round(p.correct / p.total * 100) : 0;
        return '<div class="prow"><div class="pl">' + esc(areaFull(p.area)) + '<span>' + p.correct + ' / ' + p.total + '</span></div>' +
          '<div class="bar"><i style="width:' + pct + '%"></i></div></div>';
      }).join('') + '</div>';

    var wrongList = '';
    if (wrongN) {
      wrongList = '<div class="sec-hd"><h3>틀린 문항 ' + wrongN + '개</h3>' +
        '<button class="chip" data-act="retry-wrong">오답만 다시 풀기</button></div>' +
        '<div class="card wronglist">' + r.wrong.slice(0, 20).map(function (w) {
          var answer = w.opts.length === 2 ? (w.answer === 0 ? 'O' : 'X') : (w.answer + 1) + '. ' + w.opts[w.answer];
          return '<div class="wq"><b>' + rich(w.stem) + '</b><span>정답 ' + esc(answer) + (w.picked == null ? ' · 답 없음' : '') + '</span></div>';
        }).join('') + (wrongN > 20 ? '<div class="wq"><b class="muted">외 ' + (wrongN - 20) + '문항은 오답노트에서 볼 수 있어요</b></div>' : '') + '</div>';
    }

    var foot = '<div class="qfoot"><div class="row">' +
      '<button class="btn ghost" style="flex:1" data-act="go-main">문제집으로</button>' +
      '<button class="btn primary" style="flex:1.4" data-act="again">' + icon('refresh', 17) + '한 번 더</button>' +
      '</div></div>';

    return head + card + parts + wrongList + foot + '<div style="height:10px"></div>';
  }

  /* ---------------------------------------------------------------- 오답노트 */
  /* 오답노트 한 줄 목록 — 일반 오답 + 🤖 AI 변형 오답(aiBank) */
  function wrongPool(aid) {
    var d = D(aid), p = P(aid), out = [];
    Object.keys(p.wrong).forEach(function (id) {
      var q = d.questions.filter(function (x) { return x.id === id; })[0];
      if (q) out.push({ q: q, w: p.wrong[id] || {}, ai: false });
    });
    Object.keys(p.aiBank || {}).forEach(function (id) {
      var r = p.aiBank[id];
      if (!r || !r.q) return;
      out.push({ q: r.q, w: { n: r.n || 1 }, ai: true });
    });
    return out;
  }
  function wrongAnswerText(q) {
    return q.opts.length === 2 ? (q.ans === 0 ? 'O' : 'X') : (q.ans + 1) + '. ' + q.opts[q.ans];
  }
  function viewWrong() {
    var aid = V.aid, a = A(aid);
    var items = wrongPool(aid);
    var head = '<div class="qtop"><button class="iconbtn" data-act="back" aria-label="뒤로">' + icon('left', 20) + '</button>' +
      '<div class="qt"><b>오답노트</b><span>' + esc(a.name) + ' · ' + items.length + '문항' + (aiWrongCount(P(aid)) ? ' (AI 변형 ' + aiWrongCount(P(aid)) + ')' : '') + '</span></div>' +
      '<span style="width:40px"></span></div>';

    if (!items.length) {
      return head + '<div class="card empty" style="--ac:' + a.a1 + ';--ac2:' + a.a2 + '">' +
        '<div class="ea">' + icon('check', 30) + '</div><h2>오답이 없어요</h2>' +
        '<p>틀린 문항이 생기면 여기에 자동으로 모여요.</p></div>';
    }
    var body = items.map(function (it) {
      var q = it.q, w = it.w || {};
      var open = !!WRONGMORE[q.id];
      var expHtml = open ? '<div class="wexp">' +
        q.opts.map(function (o, k) {
          return '<div class="opt' + (k === q.ans ? ' ok' : ' dim') + '"><span class="ob">' +
            (q.opts.length === 2 ? (k === 0 ? 'O' : 'X') : CIRC[k]) + '</span><span class="ot">' + rich(o) + '</span></div>';
        }).join('') +
        '<div class="ansline">정답 <b>' + esc(wrongAnswerText(q)) + '</b></div>' +
        '<div class="expbox">' + rich(q.exp) + '</div></div>' : '';
      return '<div class="card" style="padding:13px 14px;margin-bottom:8px" data-wid="' + esc(q.id) + '">' +
        '<div class="qmeta" style="margin:0 0 6px"><span class="badge">' + esc(areaFull(q.area)) + '</span>' +
        '<span class="badge">' + typeLabel(q) + '</span>' +
        (it.ai ? '<span class="badge ac" style="--ac:' + a.a1 + '">🤖 AI 변형</span>' : '') +
        (w.n ? '<span class="badge warn">' + w.n + '번 틀림</span>' : '') + '</div>' +
        '<b style="font-size:13.5px;line-height:1.55">' + rich(q.stem) + '</b>' + expHtml +
        '<div class="row" style="margin-top:9px;gap:6px">' +
        '<button class="chip" data-act="' + (it.ai ? 'wrong-exp' : 'wrong-open') + '" data-id="' + esc(q.id) + '">해설 보기</button>' +
        '<button class="chip" data-act="wrong-remove" data-id="' + esc(q.id) + '"' + (it.ai ? ' data-ai="1"' : '') + '>' + icon('trash', 13) + '빼기</button>' +
        '</div></div>';
    }).join('');
    var foot = '<div class="qfoot"><button class="btn primary block" data-act="wrong-start">' +
      icon('play', 17) + items.length + '문항 다시 풀기</button></div>';
    return head + '<div class="sec-hd" style="margin-top:0"><h3>틀린 문항</h3><span class="tiny muted">맞히면 자동으로 빠져요</span></div>' +
      body + foot;
  }

  /* ---------------------------------------------------------------- 해설집 */
  function viewExplain() {
    var aid = V.aid, d = D(aid), p = P(aid), a = A(aid);
    var exRound = p.ui.exRound, exArea = p.ui.exArea;
    var list = d.questions.filter(function (q) {
      if (exRound !== 'all' && q.round !== exRound) return false;
      if (exArea !== 'all' && q.area !== exArea) return false;
      return true;
    });
    var chips = '<div class="chips wrap" style="margin-bottom:10px">' +
      d.rounds.map(function (r) {
        var n = d.questions.filter(function (q) { return q.round === r.id; }).length;
        return n ? chip(r.name, n + '문항', exRound === r.id, 'ex-round', r.id) : '';
      }).join('') +
      chip('전체', d.questions.length + '문항', exRound === 'all', 'ex-round', 'all') +
      '</div>' + (d.hideParts ? '' : '<div class="chips wrap" style="margin-bottom:12px">' +
      chip('파트 전체', list.length, exArea === 'all', 'ex-area', 'all') +
      areaList(aid).map(function (ar) {
        var n = d.questions.filter(function (q) {
          return q.area === ar && (exRound === 'all' || q.round === exRound);
        }).length;
        return n ? chip(ar, n, exArea === ar, 'ex-area', ar) : '';
      }).join('') + '</div>');

    var items = list.map(function (q, i) {
      var open = !!EXPOPEN[q.id];
      return '<article class="card ex' + (open ? ' open' : '') + '" data-qid="' + esc(q.id) + '">' +
        '<button class="exh" data-act="ex-toggle" data-id="' + esc(q.id) + '" aria-expanded="' + open + '">' +
        '<span class="en">' + (i + 1) + '</span>' +
        '<span class="et"><b>' + rich(q.stem) + '</b><span class="tags">' +
        '<span class="badge">' + esc(areaFull(q.area)) + '</span>' +
        '<span class="badge">' + typeLabel(q) + '</span>' +
        '<span class="badge ' + (p.wrong[q.id] ? 'warn' : '') + '">' + (p.wrong[q.id] ? '오답 ' + p.wrong[q.id].n + '회' : (p.prog[q.id] && p.prog[q.id].ok ? '정답' : '미학습')) + '</span>' +
        '</span></span><span class="cv">' + icon('chevron', 18) + '</span></button>' +
        '<div class="ebdy">' +
        '<div class="opts" style="--ac:' + a.a1 + '">' + q.opts.map(function (o, k) {
          return '<div class="opt' + (k === q.ans ? ' ok' : ' dim') + '"><span class="ob">' +
            (q.opts.length === 2 ? (k === 0 ? 'O' : 'X') : CIRC[k]) + '</span><span class="ot">' + rich(o) + '</span>' +
            (k === q.ans ? '<span style="color:var(--ok)">' + icon('check', 18) + '</span>' : '') + '</div>';
        }).join('') + '</div>' +
        '<div class="ansline">정답 <b>' + (q.opts.length === 2 ? (q.ans === 0 ? 'O' : 'X') : (q.ans + 1) + '. ' + esc(q.opts[q.ans])) + '</b></div>' +
        '<div class="expbox">' + rich(q.exp) + '</div></div></article>';
    }).join('');

    return '<div class="searchbar"><div class="box">' + icon('search', 18) +
      '<input id="exSearch" type="search" inputmode="search" placeholder="문제·해설에서 검색 (예: 예금자보호, GMAB)" value="' + esc(EXPQ[aid] || '') + '" aria-label="해설집 검색">' +
      (EXPQ[aid] ? '<button class="clr" data-act="ex-clear" aria-label="지우기">' + icon('x', 13) + '</button>' : '') +
      '</div></div>' + chips +
      '<div class="sec-hd"><h3>문항 해설</h3><span class="tiny muted" id="excount">' + list.length + '문항</span></div>' +
      '<div class="exlist">' + items + '</div>' +
      '<p class="foot">해설집은 정답·보기·해설을 한 번에 펼쳐 볼 수 있어요.</p>';
  }
  function applyExplainFilter() {
    var aid = V.aid;
    var term = String(EXPQ[aid] || '').trim().toLowerCase();
    var shown = 0;
    document.querySelectorAll('.exlist .ex').forEach(function (el) {
      var hit = !term || el.textContent.toLowerCase().indexOf(term) >= 0;
      el.style.display = hit ? '' : 'none';
      if (hit) shown++;
    });
    var c = $('#excount');
    if (c) c.textContent = shown + '문항' + (term ? ' · "' + (EXPQ[aid] || '') + '"' : '');
  }

  /* ---------------------------------------------------------------- 빈 상태 */
  function emptyState(aid, sub) {
    var a = A(aid);
    var titles = { summary: '요약본', questions: '문제집', explain: '해설집' };
    return '<div class="card empty" style="--ac:' + a.a1 + ';--ac2:' + a.a2 + '">' +
      '<div class="ea">' + esc(a.initial || a.name.slice(0, 1)) + '</div>' +
      '<h2>' + esc(a.name) + ' ' + titles[sub] + '이 아직 없어요</h2>' +
      '<p>아직 등록된 자료가 없어요. 자료를 보내주시면 바로 채워져요!</p>' +
      '<div class="steps">' +
      '<div><i>1</i><span>수호님이 요약본 · 문제집 · 해설집 중 있는 자료를 보내주세요.</span></div>' +
      '<div><i>2</i><span>보내주신 내용을 이 탭에 맞춰 정리해 넣을게요.</span></div>' +
      '<div><i>3</i><span>' + esc(a.name) + ' 탭에서 바로 풀고 해설을 볼 수 있어요.</span></div>' +
      '</div></div>' +
      '<p class="foot">다른 AI 탭은 위쪽 이름을 눌러 언제든 옮겨 다닐 수 있어요.</p>';
  }

  /* ---------------------------------------------------------------- AI 새 40문항 */
  function aiKey() { try { return localStorage.getItem(AI_KEY_LS) || ''; } catch (e) { return ''; } }
  function setAiKey(k) { try { localStorage.setItem(AI_KEY_LS, String(k || '').trim()); return true; } catch (e) { return false; } }
  function maskKey(k) { var s = String(k || ''); return s.length >= 8 ? '••••' + s.slice(-4) : '••••'; }

  function aiWrongRow(a) {
    var on = aiWrongOn();
    return '<div class="tglrow">' +
      '<div class="grow"><b>틀린 문제를 3~4문제 뒤 다시 내기</b>' +
      '<span>키가 있으면 같은 개념의 <b>AI 변형</b>으로, 없거나 실패하면 같은 문제를 보기 순서만 바꿔 다시 내요.</span></div>' +
      '<button class="tgl' + (on ? ' on' : '') + '" role="switch" aria-checked="' + on + '" data-act="ai-wrong" aria-label="오답 AI 변형 재출제" style="--ac:' + a.a1 + '"><i></i></button></div>';
  }
  function aiSheetHtml() {
    var aid = AI40.aid || V.aid;
    var a = A(aid);
    var p = P(aid);
    var fromVar = AI40.from === 'variant';
    var head = '<h3>' + icon('sparkle', 17) + (fromVar && !aiKey() ? 'AI 변형 · Gemini 키 설정' : 'AI 새 40문항') + '</h3>';

    if (AI40.busy) {
      var pct = Math.min(100, Math.round(AI40.got.length / 40 * 100));
      return head + '<p class="sub">' + esc(a.name) + ' 요약본을 읽고 실제 시험과 같은 새 40문항을 만들고 있어요. 보통 30~60초 걸려요.</p>' +
        '<div class="ai-prog"><div class="pl"><b>' + AI40.got.length + ' / 40문항</b><span>' + esc(AI40.phase) + '</span></div>' +
        '<div class="bar"><i style="width:' + pct + '%"></i></div></div>' +
        '<p class="note">화면을 닫지 말고 잠시만 기다려 주세요. Gemini가 20문항씩 두 번에 나눠 출제해요.</p>';
    }
    if (AI40.err) {
      return head + '<p class="sub">문제를 만들지 못했어요.</p>' +
        '<div class="ai-err">' + esc(AI40.err) + '</div>' +
        '<div class="row" style="margin-top:14px">' +
        '<button class="btn ghost grow" data-act="sheet-close">닫기</button>' +
        '<button class="btn primary grow" data-act="ai-run">다시 시도</button></div>' +
        (AI40.got.length ? '<button class="btn soft block" style="margin-top:8px" data-act="ai-play">만든 ' + AI40.got.length + '문항으로 풀기</button>' : '') +
        '<p class="note">잠시 뒤 다시 시도하면 새로 만들어요. 계속 안 되면 API 키와 무료 사용량을 확인해 주세요.</p>';
    }
    if (!aiKey()) {
      return head + '<p class="sub">' + (fromVar
        ? 'Gemini API 키를 한 번만 넣으면 지금 푸는 문제를 <b>같은 유형의 변형 문제</b>로 한 번 더 만들어 줘요. 키를 저장하면 바로 이어서 만들어요.'
        : 'Gemini API 키를 한 번만 넣으면, ' + esc(a.name) + ' 요약본을 읽고 <b>실제 시험과 같은 새 40문항</b>을 만들어 줘요. 예전 학습앱에 넣어 둔 키가 있으면 자동으로 잡혀요.') + '</p>' +
        '<div class="keybox"><input class="key" id="aiKeyInput" type="password" autocomplete="off" spellcheck="false" placeholder="AIza... (Gemini API 키)" aria-label="Gemini API 키">' +
        '<button class="btn primary" style="min-height:46px" data-act="ai-save-key">저장</button></div>' +
        '<p class="note">키는 이 폰의 저장소에만 남고 서버로 보내지 않아요. 무료 한도는 Gemini 계정 기준이에요.</p>' +
        (fromVar ? '' : aiWrongRow(a)) +
        '<div class="row" style="margin-top:16px"><button class="btn ghost grow" data-act="sheet-close">닫기</button></div>';
    }
    if (AI40.got.length) {
      return head + '<p class="sub">' + esc(a.name) + ' 기준으로 새 문제 ' + AI40.got.length + '문항을 만들었어요.</p>' +
        '<div class="card parts" style="box-shadow:none;border:1px solid var(--line);padding:6px 14px 4px">' +
        summaryByArea(AI40.got, a.a1) + '</div>' +
        '<div class="row" style="margin-top:16px">' +
        '<button class="btn ghost grow" data-act="sheet-close">닫기</button>' +
        '<button class="btn accent grow" style="--ac:' + a.a1 + '" data-act="ai-play">' + AI40.got.length + '문항 풀기</button></div>' +
        '<p class="note">AI가 만든 문제예요. 실제 시험 문항과 다를 수 있으니 개념 확인용으로 활용해 주세요.</p>';
    }
    var old = p.ai40 && p.ai40.questions && p.ai40.questions.length ? p.ai40 : null;
    return head + '<p class="sub">' + esc(a.name) + ' 요약본을 근거로 <b>기존 문제를 베끼지 않은 새 40문항</b>을 Gemini가 출제해요. 보기 길이·정답 번호도 고르게 맞춰요.</p>' +
      (old ? '<button class="btn soft block" style="--ac:' + a.a1 + '" data-act="ai-play-old">' + icon('play', 16) + '지난 AI 문제 풀기 (' + old.questions.length + '문항)</button>' : '') +
      '<div style="height:' + (old ? 10 : 2) + 'px"></div>' +
      '<button class="btn accent block" style="--ac:' + a.a1 + '" data-act="ai-run">' + icon('sparkle', 17) + '새 40문항 만들기</button>' +
      '<p class="note">키 ' + esc(maskKey(aiKey())) + ' 사용 중 · 1회 만들면 무료 한도를 조금 써요. 같은 주제라도 매번 새 문제가 나와요.</p>' +
      aiWrongRow(a) +
      '<div style="height:6px"></div>' +
      '<button class="btn ghost block" data-act="sheet-close">닫기</button>';
  }
  function summaryByArea(qs, color) {
    var m = {};
    qs.forEach(function (q) { m[q.area] = (m[q.area] || 0) + 1; });
    return ORDER.filter(function (a) { return m[a]; }).map(function (a) {
      return '<div class="prow"><div class="pl">' + esc(areaFull(a)) + '<span>' + m[a] + '문항</span></div></div>';
    }).join('');
  }
  function drawSheet() {
    var root = $('#sheetRoot');
    if (!root) return;
    if (!V.sheet) { root.innerHTML = ''; return; }
    root.innerHTML = '<div class="overlay" data-act="sheet-close"></div>' +
      '<div class="sheet" role="dialog" aria-modal="true"><div class="grip"></div>' + aiSheetHtml() + '</div>';
  }
  function closeSheet() {
    if (!V.sheet) return;
    V.sheet = null;
    if (history.state && history.state.v && history.state.v.sheet) { history.back(); }
    else { drawSheet(); }
  }

  var MODELS = ['gemini-3.5-flash-lite', 'gemini-3.6-flash', 'gemini-3.8-flash'];
  function gemini(body, key) {
    var idx = 0;
    function attempt(lastErr) {
      if (idx >= MODELS.length) return Promise.reject(lastErr || new Error('사용할 수 있는 Gemini 모델이 없어요'));
      var model = MODELS[idx++];
      var url = 'https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(model) +
        ':generateContent?key=' + encodeURIComponent(key);
      var ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var timer = ctrl ? setTimeout(function () { try { ctrl.abort(); } catch (e) { } }, 90000) : null;
      return fetch(url, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body), signal: ctrl ? ctrl.signal : undefined
      }).catch(function (err) {
        if (timer) clearTimeout(timer);
        if (err && err.name === 'AbortError') throw new Error('응답이 너무 늦어요(시간 초과). 다시 시도해 주세요');
        throw new Error('네트워크 오류 — 인터넷 연결을 확인해 주세요');
      }).then(function (res) {
        if (timer) clearTimeout(timer);
        return res.json().catch(function () { return null; }).then(function (data) {
          if (!res.ok) {
            var msg = data && data.error ? (data.error.message || data.error.status || '') : '';
            var e = new Error(aiErrText(res.status, msg));
            e.status = res.status;
            if (res.status === 404 || (res.status === 400 && /model/i.test(msg))) return attempt(e);
            throw e;
          }
          var cand = data && data.candidates && data.candidates[0];
          var parts = cand && cand.content && cand.content.parts;
          var text = parts ? parts.map(function (p) { return p.text || ''; }).join('') : '';
          if (!text) throw new Error('Gemini가 빈 답변을 보냈어요. 다시 시도해 주세요');
          return text;
        });
      });
    }
    return attempt(null);
  }
  function aiErrText(status, detail) {
    var d = String(detail || '');
    if (/API key not valid|API_KEY_INVALID|invalid api key/i.test(d)) return 'API 키가 올바르지 않아요. Google AI Studio에서 키를 확인해 주세요';
    if (status === 400) return '요청이 거부됐어요(400). 키와 모델을 확인해 주세요';
    if (status === 401 || status === 403) return '키 권한이 막혔어요(' + status + '). 새 키로 다시 시도해 주세요';
    if (status === 429) return '무료 한도를 다 썼어요. 잠시 뒤(분 단위) 다시 시도해 주세요';
    if (status === 404) return '모델을 찾을 수 없어요(404). 잠시 뒤 다시 시도해 주세요';
    if (status >= 500) return 'Gemini 서버가 잠시 불안정해요(' + status + '). 다시 시도해 주세요';
    return 'Gemini 응답 오류(' + status + ')';
  }
  function plain(v) {
    return String(v == null ? '' : v).replace(/\*\*/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  }
  function summaryText(d) {
    var chunks = [];
    (d.summary || []).forEach(function (ch) {
      var parts = ['## ' + plain(ch.title)];
      (ch.sections || []).forEach(function (s) {
        var b = ['### ' + plain(s.t)];
        (s.blocks || []).forEach(function (x) {
          if (x.k === 'ul') (x.x || []).forEach(function (t) { b.push('- ' + plain(t)); });
          else if (x.k === 'table') {
            b.push((x.head || []).map(plain).join(' | '));
            (x.rows || []).forEach(function (r) { b.push(r.map(plain).join(' | ')); });
          } else b.push(plain((x.label ? '[' + x.label + '] ' : '') + x.x));
        });
        parts.push(b.join('\n'));
      });
      chunks.push(parts.join('\n'));
    });
    if (!chunks.length) return '';
    var per = Math.floor(9000 / chunks.length);      /* 장마다 고르게 */
    return chunks.map(function (c) { return c.slice(0, Math.max(1000, per)); }).join('\n\n').slice(0, 11000);
  }
  function aiPrompt(d, from, count) {
    var areas = areaList(d.id || '');
    var dist = (function () {
      var m = {}, ord = [];
      d.questions.forEach(function (q) { if (!m[q.area]) { m[q.area] = 0; ord.push(q.area); } m[q.area]++; });
      return ord.map(function (a) { return a + ' ' + m[a]; }).join(' / ');
    })();
    var step = Math.max(1, Math.floor(d.questions.length / 8));
    var samples = [];
    for (var i = 0; i < d.questions.length && samples.length < 8; i += step) {
      var q = d.questions[i];
      samples.push('- [' + q.area + '] ' + plain(q.stem).slice(0, 100) + ' / 정답: ' + plain(q.opts[q.ans]).slice(0, 50));
    }
    return [
      '너는 생명보험협회 「변액보험 판매자격시험(IBT)」 출제위원이다.',
      '아래 [핵심 요약]과 [기출 스타일]을 근거로, 기존 문항을 베끼지 않은 **완전히 새로운 40문항 세트** 중 ' + from + '번째부터 ' + (from + count - 1) + '번째까지 ' + count + '문항을 만들어라.',
      '',
      '[시험 정보] 40문항 / 60분 · 문항당 2.5점 · 100점 만점 70점 이상 합격 · O/X 진위형 + 4지선다 혼합',
      '[출제 비중(' + d.questions.length + '문항 기준)] ' + (dist || '제1장 31 / 제2장 20 / 제3장 48 / 제4장 18 / 직업윤리 3'),
      '[기출 스타일 샘플]',
      samples.join('\n'),
      '',
      '[핵심 요약]',
      summaryText(d),
      '',
      '규칙:',
      '1) 문항 유형은 4지선다 8 : O/X 2 비율로 섞어라.',
      '2) 4지선다는 보기 4개·정답 1개. O/X는 opts를 ["O (그렇다)","X (아니다)"]로 하고 ans는 0(O) 또는 1(X).',
      '3) 보기 길이 편향을 없애라 — 4개 보기의 글자 수 편차를 5자 이내로 맞추고, 정답 보기가 가장 길지 않게 하라. 오답 보기도 정답과 같은 어조로 그럴듯하게 써라.',
      '4) 정답 번호(ans)는 0~3을 고르게 섞어라.',
      '5) 사실관계는 위 요약과 2026년 기준 법령·교재에 맞춰 정확하게. 예금자보호 한도는 2025.9.1 시행 1인당 1억원이고 변액보험은 약관상 최저보증 보험금·특약만 보호된다.',
      '6) 해설(exp)은 정답 근거를 2~3문장으로 쓴다.',
      '7) area는 반드시 다음 중 하나만: ' + (areas.length ? areas.join(', ') : '제1장, 제2장, 제3장, 제4장, 직업윤리'),
      '8) 같은 세트 안에서 발문·보기가 중복되지 않게 하라.',
      '9) 출력은 JSON 하나만: {"items":[{"area":"제3장","stem":"...","opts":["...","...","...","..."],"ans":0,"exp":"..."}]}'
    ].join('\n');
  }
  function aiBody(d, from, count) {
    return {
      systemInstruction: { parts: [{ text: '당신은 한국 자격시험 출제위원입니다. 요청한 수만큼 새 문항을 JSON으로만 출력합니다.' }] },
      contents: [{ role: 'user', parts: [{ text: aiPrompt(d, from, count) }] }],
      generationConfig: {
        temperature: 0.95, topP: 0.95, maxOutputTokens: 8192,
        responseMimeType: 'application/json',
        responseSchema: {
          type: 'OBJECT',
          properties: {
            items: {
              type: 'ARRAY', items: {
                type: 'OBJECT',
                properties: {
                  area: { type: 'STRING' }, stem: { type: 'STRING' },
                  opts: { type: 'ARRAY', items: { type: 'STRING' } },
                  ans: { type: 'INTEGER' }, exp: { type: 'STRING' }
                },
                required: ['area', 'stem', 'opts', 'ans', 'exp']
              }
            }
          },
          required: ['items']
        }
      }
    };
  }
  /* ------------------------------------------------ 🤖 오답 → AI 변형 (한 문제씩) */
  function aiWrongOn() { return !(S.settings && S.settings.aiWrong === false); }

  function aiVariantPrompt(seed) {
    var optText = (seed.opts || []).map(function (o, i) { return (i + 1) + ') ' + plain(o); }).join('\n');
    return [
      '아래 기존 문항과 같은 개념을, 다른 사례·수치·보기 함정으로 묻는 새 문제 1개를 만드세요.',
      '',
      '[과목] ' + areaFull(seed.area),
      '[기존 문제] ' + plain(seed.stem),
      '[기존 보기]',
      optText,
      '[기존 정답] ' + (seed.ans + 1) + '번) ' + plain(seed.opts[seed.ans]),
      '[기존 해설] ' + plain(seed.exp),
      '',
      '규칙:',
      '- 생명보험협회 「변액보험 판매자격시험(IBT)」 스타일의 한국어 문제.',
      '- type은 "choice"(4지선다) 또는 "ox". 기존과 다른 유형이어도 좋다.',
      '- choice면 options는 정확히 4개, answer는 정답 보기의 0부터 시작하는 번호(0~3).',
      '- ox면 options는 ["O (그렇다)","X (아니다)"], answer는 0(O) 또는 1(X).',
      '- 기존 문제를 그대로 베끼지 말고 새 사례·금액·상황으로 바꿔 묻는다.',
      '- 오답 보기는 그럴듯한 함정(숫자 바꿔치기, 용어 뒤집기, 예외 조건)으로.',
      '- 보기 4개의 글자 수 차이를 5자 이내로 맞추고, 정답 보기가 가장 길지 않게.',
      '- explain은 정답 근거 2~3문장. 사실관계는 2026년 기준 법령·교재에 맞춘다.',
      '- JSON 객체 하나만 출력: {"type":"choice","stem":"...","options":["...","...","...","..."],"answer":0,"explain":"..."}'
    ].join('\n');
  }
  function aiVariantBody(seed) {
    return {
      systemInstruction: { parts: [{ text: '당신은 변액보험 판매자격시험 출제위원입니다. 요청에 맞는 새 문제 1개만 JSON으로 만듭니다.' }] },
      contents: [{ role: 'user', parts: [{ text: aiVariantPrompt(seed) }] }],
      generationConfig: {
        temperature: 0.95, topP: 0.95, maxOutputTokens: 2048,
        responseMimeType: 'application/json',
        responseSchema: {
          type: 'OBJECT',
          properties: {
            type: { type: 'STRING', enum: ['choice', 'ox'] },
            stem: { type: 'STRING' },
            options: { type: 'ARRAY', items: { type: 'STRING' } },
            answer: { type: 'INTEGER' },
            explain: { type: 'STRING' }
          },
          required: ['type', 'stem', 'options', 'answer', 'explain']
        }
      }
    };
  }
  var AI_VAR_SEQ = 0;
  function aiVariantFrom(obj, seed) {
    if (!obj || typeof obj !== 'object') return null;
    var isOx = String(obj.type || '').toLowerCase() === 'ox';
    var stem = plain(obj.stem || obj.question || '');
    if (stem.length < 6) return null;
    var exp = plain(obj.explain || obj.exp || '') || plain(seed.exp || '');
    var opts, ans;
    if (isOx) {
      opts = ['O (그렇다)', 'X (아니다)'];
      var raw = obj.answer;
      if (typeof raw === 'string') ans = /^(o|true|맞|맞다|0)$/i.test(raw.trim()) ? 0 : 1;
      else ans = Number(raw) === 0 ? 0 : 1;
    } else {
      var list = (obj.options || []).map(plain).filter(Boolean);
      if (list.length !== 4) return null;
      opts = list;
      var uniq = {};
      for (var i = 0; i < opts.length; i++) {
        var k = opts[i].replace(/\s+/g, '');
        if (!k || uniq[k]) return null;
        uniq[k] = 1;
      }
      var a = obj.answer;
      if (typeof a === 'string') { var hit = opts.indexOf(plain(a)); if (hit >= 0) a = hit; }
      ans = Number(a);
      if (!isFinite(ans) || Math.floor(ans) !== ans || ans < 0 || ans > 3) return null;
    }
    return {
      id: 'ai-' + Date.now().toString(36) + '-' + (++AI_VAR_SEQ),
      baseId: seed.baseId || seed.id,
      round: 'ai', area: seed.area, type: isOx ? 'ox' : 'choice',
      stem: stem, opts: opts, ans: ans, exp: exp,
      ai: true, createdAt: Date.now()
    };
  }
  function aiVariant(seed) {
    return gemini(aiVariantBody(seed), aiKey()).then(function (text) {
      var t = String(text || '').replace(/```json/gi, '').replace(/```/g, '').trim();
      var a = t.indexOf('{'), b = t.lastIndexOf('}');
      if (a < 0 || b <= a) throw new Error('AI 응답을 읽지 못했어요');
      var obj = JSON.parse(t.slice(a, b + 1));
      var q = aiVariantFrom(obj, seed);
      if (!q) throw new Error('AI가 만든 문항 형식이 올바르지 않아요');
      return q;
    });
  }
  /* 키가 없거나 AI가 실패할 때 — 같은 문제를 보기 순서만 바꿔 다시 낸다(오답 재출제 표시) */
  function builtinVariant(seed) {
    var q = JSON.parse(JSON.stringify(seed));
    q.id = 'rt-' + Date.now().toString(36) + '-' + (++AI_VAR_SEQ);
    q.baseId = seed.baseId || seed.id;
    q.builtin = true;
    q.retry = true;
    delete q.ai;
    if (q.opts && q.opts.length === 4) {
      var idx = [0, 1, 2, 3];
      for (var i = idx.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = idx[i]; idx[i] = idx[j]; idx[j] = tmp;
      }
      q.opts = idx.map(function (i2) { return seed.opts[i2]; });
      q.ans = idx.indexOf(seed.ans);
    }
    return q;
  }
  /* AI 변형 오답 보관함(p.aiBank) — 새로고침해도 오답노트에서 다시 풀 수 있게 */
  function aiWrongCount(p) { return Object.keys((p && p.aiBank) || {}).length; }
  function saveAiWrong(q) {
    var p = P(SESS.aid);
    if (!p.aiBank) p.aiBank = {};
    var prev = p.aiBank[q.id] || {};
    p.aiBank[q.id] = {
      q: { id: q.id, baseId: q.baseId || '', area: q.area, type: q.type, ai: true, stem: q.stem, opts: (q.opts || []).slice(), ans: q.ans, exp: q.exp },
      n: (prev.n || 0) + 1, ts: Date.now()
    };
  }
  function dropAiWrong(id) {
    var p = P(SESS ? SESS.aid : V.aid);
    if (p.aiBank && p.aiBank[id]) { delete p.aiBank[id]; return true; }
    return false;
  }

  function normArea(v, areas) {
    var s = plain(v);
    if (/윤리/.test(s)) return '직업윤리';
    if (/1장|금융시장|금융상품/.test(s)) return '제1장';
    if (/2장|생명보험/.test(s)) return '제2장';
    if (/3장|변액/.test(s)) return '제3장';
    if (/4장|공시|예금자/.test(s)) return '제4장';
    if (areas.indexOf(s) >= 0) return s;
    return areas[0] || '제3장';
  }
  function parseAi(text, areas, seen) {
    var t = String(text || '').replace(/```json/gi, '').replace(/```/g, '').trim();
    var s = t.indexOf('{'), e = t.lastIndexOf('}');
    if (s < 0 || e <= s) throw new Error('AI 응답을 읽지 못했어요');
    var obj = JSON.parse(t.slice(s, e + 1));
    var list = obj.items || obj.questions || [];
    if (!Array.isArray(list)) throw new Error('AI가 문항 목록을 만들지 못했어요');
    var out = [];
    list.forEach(function (it) {
      if (!it) return;
      var stem = plain(it.stem || it.question);
      var opts = (it.opts || it.options || []).map(plain).filter(Boolean);
      var ans = Number(it.ans != null ? it.ans : it.answer);
      var exp = plain(it.exp || it.explanation);
      if (!stem || stem.length < 6 || !exp || exp.length < 8) return;
      if (opts.length === 2) {
        var o0 = opts[0].charAt(0), o1 = opts[1].charAt(0);
        if (!/[O○X]/.test(o0 + o1)) return;
        opts = ['O (그렇다)', 'X (아니다)'];
        if (!(ans === 0 || ans === 1)) return;
      } else if (opts.length !== 4) return;
      if (!(ans >= 0 && ans < opts.length)) return;
      var uniq = {};
      for (var i = 0; i < opts.length; i++) {
        var k = opts[i].replace(/\s+/g, '');
        if (uniq[k]) return;
        uniq[k] = 1;
      }
      var key = stem.replace(/\s+/g, '').slice(0, 60);
      if (seen[key]) return;
      seen[key] = 1;
      out.push({
        id: 'ai-' + Date.now().toString(36) + '-' + out.length + '-' + Math.floor(Math.random() * 999),
        round: 'ai', area: normArea(it.area, areas), type: opts.length === 2 ? 'ox' : 'choice',
        stem: stem, opts: opts, ans: ans, exp: exp
      });
    });
    return out;
  }
  function aiLoop(aid, attempt) {
    if (AI40.got.length >= 40) return Promise.resolve();
    if (attempt > 3) return Promise.resolve();
    var d = D(aid);
    var need = Math.min(20, 40 - AI40.got.length);
    var from = AI40.got.length + 1;
    AI40.phase = from + '~' + (from + need - 1) + '번 문항 만드는 중';
    drawSheet();
    var seen = {};
    D(aid).questions.forEach(function (q) { seen[q.stem.replace(/\s+/g, '').slice(0, 60)] = 1; });
    AI40.got.forEach(function (q) { seen[q.stem.replace(/\s+/g, '').slice(0, 60)] = 1; });
    var areas = areaList(aid);
    return gemini(aiBody(d, from, need), aiKey()).then(function (text) {
      var items = parseAi(text, areas, seen);
      if (!items.length) {
        if (attempt >= 3) throw new Error('AI가 쓸 만한 문항을 만들지 못했어요');
        return aiLoop(aid, attempt + 1);   /* 검증에서 모두 걸러지면 한 번 더 요청 */
      }
      AI40.got = AI40.got.concat(items);
      drawSheet();
      return aiLoop(aid, attempt + 1);
    });
  }
  function runAi(aid) {
    if (!aiKey()) { AI40 = { busy: false, aid: aid, got: [], phase: '', err: '', needKey: true }; drawSheet(); return; }
    AI40 = { busy: true, aid: aid, got: [], phase: '요약을 읽는 중', err: '' };
    drawSheet();
    aiLoop(aid, 0).then(function () {
      AI40.busy = false;
      if (!AI40.got.length) { AI40.err = '문항을 만들지 못했어요. 잠시 뒤 다시 시도해 주세요'; drawSheet(); return; }
      var p = P(aid);
      p.ai40 = { ts: Date.now(), questions: AI40.got };
      save();
      drawSheet();
    }).catch(function (err) {
      AI40.busy = false;
      AI40.err = (err && err.message) || '문항을 만들지 못했어요';
      drawSheet();
    });
  }
  function playAi(aid) {
    var p = P(aid);
    var set = AI40.got.length ? AI40.got : (p.ai40 ? p.ai40.questions : []);
    if (!set.length) { toast('만든 문항이 없어요'); return; }
    if (AI40.got.length) { p.ai40 = { ts: Date.now(), questions: AI40.got }; save(); }
    AI40 = { busy: false, aid: aid, got: [], phase: '', err: '' };
    V.sheet = null;
    startSession(aid, set, 'instant', 'AI 새 40문항', 'ai', true);
  }

  /* ---------------------------------------------------------------- 이벤트 */
  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('[data-act]') : null;
    if (!el) return;
    var act = el.getAttribute('data-act');
    var aid = V.aid;

    switch (act) {
      case 'tab': {
        var id = el.getAttribute('data-aid');
        V.aid = id; S.aid = id;
        V.sub = subOf(id); V.sheet = null; V.result = null;
        save(); replaceView(); render();
        var t = $('#tabs');
        if (t && el.offsetLeft != null) t.scrollTo({ left: Math.max(0, el.offsetLeft - 70), behavior: 'smooth' });
        break;
      }
      case 'sub':
        V.sub = el.getAttribute('data-sub');
        S.sub[V.aid] = V.sub; save(); replaceView(); render();
        break;
      case 'chap': {
        var cid = el.getAttribute('data-id');
        var p = P(aid);
        p.open[cid] = !p.open[cid]; save(); render({ keepScroll: true });
        break;
      }
      case 'chap-all': {
        var pp = P(aid), d = D(aid);
        var all = d.summary.every(function (c) { return pp.open[c.id]; });
        d.summary.forEach(function (c) { pp.open[c.id] = !all; });
        save(); render({ keepScroll: true });
        break;
      }
      case 'round':
        P(aid).ui.round = el.getAttribute('data-val');
        if (P(aid).ui.area !== 'all') {
          var has = D(aid).questions.some(function (q) { return q.area === P(aid).ui.area && (P(aid).ui.round === 'all' || q.round === P(aid).ui.round); });
          if (!has) P(aid).ui.area = 'all';
        }
        save(); render({ keepScroll: true });
        break;
      case 'area':
        P(aid).ui.area = el.getAttribute('data-val');
        save(); render({ keepScroll: true });
        break;
      case 'mode':
        P(aid).ui.mode = el.getAttribute('data-mode');
        save(); render({ keepScroll: true });
        break;
      case 'start': {
        var pf = P(aid), ui = pf.ui;
        var list = filteredQs(aid);
        if (!list.length) { toast('문항이 없어요'); break; }
        var qs = ui.mode === 'mock' ? pickMock(list, Math.min(EX.items || 40, list.length)) : list.slice();
        var title = (ui.round === 'all' ? '전체' : roundName(aid, ui.round)) + ' · ' +
          (D(aid).hideParts ? '' : (ui.area === 'all' ? '전 파트' : ui.area) + ' · ') +
          (ui.mode === 'mock' ? '모의고사' : '즉시 채점');
        startSession(aid, qs, ui.mode, title, 'round', false);
        break;
      }
      case 'resume': {
        var p2 = P(aid);
        if (!p2.session || !p2.session.questions) { toast('이어 풀 문제가 없어요'); break; }
        SESS = p2.session;
        if (!SESS.answers) SESS.answers = {};
        if (!SESS.retry) SESS.retry = [];
        if (!SESS.planLen) SESS.planLen = SESS.questions.length;
        if (SESS.maxI == null) SESS.maxI = SESS.i;
        SESS.loading = false;
        V.screen = 'quiz'; V.result = null;
        pushView(); render();
        break;
      }
      case 'drop-session':
        P(aid).session = null; save(); render({ keepScroll: true });
        break;
      case 'pick': {
        if (!SESS || SESS.loading) break;
        var q = sessionQ(SESS.i);
        if (!q) break;
        var k = parseInt(el.getAttribute('data-k'), 10);
        if (SESS.mode === 'instant' && SESS.answers[q.id] != null) break;
        SESS.answers[q.id] = k;
        if (SESS.mode === 'instant') recordAnswer(q, k);
        P(SESS.aid).session = SESS; save();
        renderQuizOnly();
        break;
      }
      case 'next': {
        if (!SESS || SESS.loading) break;
        var cur = sessionQ(SESS.i);
        if (SESS.mode === 'instant' && cur && SESS.answers[cur.id] == null) { toast('보기를 먼저 골라 주세요'); break; }
        if (SESS.i < SESS.questions.length - 1) {
          var nextIdx = SESS.i + 1;
          /* 아직 안 본 자리로 넘어갈 때만 대기 중인 오답 재출제를 1문제씩 당긴다 */
          var fresh = nextIdx > (SESS.maxI || 0);
          if (fresh && SESS.mode === 'instant') {
            var due = dueRetry();
            if (due && serveRetry(due)) break;       /* AI 생성 중이거나 그 자리에 끼워 넣고 그렸다 */
          }
          SESS.i = nextIdx;
          SESS.maxI = Math.max(SESS.maxI || 0, nextIdx);
          P(SESS.aid).session = SESS; save(); renderQuizOnly(); window.scrollTo(0, 0);
        } else finishSession(false);
        break;
      }
      case 'prev':
        if (!SESS || SESS.loading) break;
        if (SESS.i > 0) { SESS.i--; P(SESS.aid).session = SESS; save(); renderQuizOnly(); window.scrollTo(0, 0); }
        break;
      case 'submit':
        if (!SESS) break;
        var un = SESS.questions.length - answeredCount(SESS);
        if (un > 0 && !confirm(un + '문항이 아직 비어 있어요. 그대로 제출할까요?')) break;
        finishSession(false);
        break;
      case 'quiz-close':
        if (SESS) { P(SESS.aid).session = SESS; save(); }
        SESS = null;
        V.screen = 'main';
        if (history.state && history.state.v && history.state.v.screen === 'quiz') history.back();
        else { replaceView(); render(); }
        break;
      case 'go-main':
        SESS = null; V.screen = 'main'; V.result = null;
        if (history.state && history.state.v && history.state.v.screen !== 'main') history.back();
        else { replaceView(); render(); }
        break;
      case 'back':
        history.back();
        break;
      case 'again': {
        var r = V.result;
        if (!r) break;
        var aid2 = r.aid, d2 = D(aid2), pool;
        if (r.source === 'ai') {
          pool = (P(aid2).ai40 && P(aid2).ai40.questions) || [];
          if (!pool.length) pool = d2.questions.slice();
        } else if (r.source === 'wrong') {
          pool = wrongPool(aid2).map(function (it) { return it.q; });
          if (!pool.length) pool = d2.questions.slice();
        } else {
          pool = d2.questions.slice();
        }
        var sel = (r.mode === 'mock' && r.source !== 'ai' && r.source !== 'wrong')
          ? pickMock(pool, Math.min(EX.items || 40, pool.length)) : pool;
        startSession(aid2, sel, r.mode, r.title, r.source || 'round', true);
        break;
      }
      case 'retry-wrong': {
        var rr = V.result;
        if (!rr) break;
        var dq = D(rr.aid);
        if (!rr.wrong || !rr.wrong.length) { toast('다시 풀 문항이 없어요'); break; }
        var wq = rr.wrong.map(function (w) {
          var hit = dq.questions.filter(function (q) { return q.id === w.id; })[0];
          if (hit) return hit;
          /* AI 변형·재출제 문항은 결과 기록에 문항 내용이 들어 있으니 그것으로 되살린다 */
          return { id: w.id, baseId: w.baseId || '', area: w.area, type: (w.opts && w.opts.length === 2) ? 'ox' : 'choice',
            stem: w.stem, opts: (w.opts || []).slice(), ans: w.answer, exp: w.exp, ai: true };
        }).filter(Boolean);
        if (wq.length) startSession(rr.aid, wq, 'instant', '오답 복습 · ' + wq.length + '문항', 'wrong', true);
        else toast('다시 풀 문항이 없어요');
        break;
      }
      case 'wrong':
        V.screen = 'wrong'; pushView(); render();
        break;
      case 'wrong-remove': {
        var wid = el.getAttribute('data-id');
        if (el.getAttribute('data-ai') === '1') {
          var pA = P(aid);
          if (pA.aiBank) delete pA.aiBank[wid];
        } else {
          delete P(aid).wrong[wid];
        }
        delete WRONGMORE[wid];
        save(); render({ keepScroll: true });
        break;
      }
      case 'wrong-exp': {
        var wexpId = el.getAttribute('data-id');
        WRONGMORE[wexpId] = !WRONGMORE[wexpId];
        render({ keepScroll: true });
        break;
      }
      case 'wrong-open': {
        var qid = el.getAttribute('data-id');
        V.sub = 'explain'; S.sub[aid] = 'explain'; EXPOPEN[qid] = true;
        V.screen = 'main'; replaceView(); render(); applyExplainFilter();
        var target = document.querySelector('.ex[data-qid="' + qid + '"]');
        if (target) target.scrollIntoView({ block: 'center' });
        break;
      }
      case 'wrong-start': {
        var wqs = wrongPool(aid).map(function (it) { return it.q; });
        if (wqs.length) startSession(aid, wqs, 'instant', '오답 복습 · ' + wqs.length + '문항', 'wrong', false);
        break;
      }
      case 'ex-round':
        P(aid).ui.exRound = el.getAttribute('data-val');
        if (P(aid).ui.exArea !== 'all') {
          var ok2 = D(aid).questions.some(function (q) { return q.area === P(aid).ui.exArea && (P(aid).ui.exRound === 'all' || q.round === P(aid).ui.exRound); });
          if (!ok2) P(aid).ui.exArea = 'all';
        }
        save(); render({ keepScroll: true });
        break;
      case 'ex-area':
        P(aid).ui.exArea = el.getAttribute('data-val');
        save(); render({ keepScroll: true });
        break;
      case 'ex-toggle': {
        var eid = el.getAttribute('data-id');
        EXPOPEN[eid] = !EXPOPEN[eid];
        var node = el.closest('.ex');
        if (node) {
          node.classList.toggle('open', !!EXPOPEN[eid]);
          el.setAttribute('aria-expanded', String(!!EXPOPEN[eid]));
        }
        break;
      }
      case 'ex-clear':
        EXPQ[aid] = '';
        render({ keepScroll: true });
        break;
      case 'retry-cfg':
      case 'ai':
        AI40 = { busy: false, aid: aid, got: [], phase: '', err: '' };
        V.sheet = { type: 'ai' };
        pushView(); drawSheet();
        break;
      case 'ai-wrong': {
        S.settings = S.settings || {};
        S.settings.aiWrong = !aiWrongOn();
        save();
        toast(S.settings.aiWrong ? '틀린 문제를 3~4문제 뒤 AI 변형으로 다시 냅니다' : '오답 재출제를 보기 순서만 바꾸는 방식으로 바꿨어요');
        drawSheet();
        render({ keepScroll: true });
        break;
      }
      case 'ai-same':
        manualVariant();
        break;
      case 'ai-save-key': {
        var inp = $('#aiKeyInput');
        var val = inp ? inp.value.trim() : '';
        if (val.length < 20) { toast('API 키를 확인해 주세요'); break; }
        if (!setAiKey(val)) { toast('키를 저장하지 못했어요'); break; }
        toast('키를 저장했어요');
        var wasVar = AI40.from === 'variant';
        AI40 = { busy: false, aid: aid, got: [], phase: '', err: '', from: wasVar ? 'variant' : '' };
        if (wasVar && SESS && V.screen === 'quiz') {
          closeSheet();
          setTimeout(function () { manualVariant(); }, 140);   /* 키를 넣으면 누르던 변형을 바로 만든다 */
        } else drawSheet();
        break;
      }
      case 'ai-run':
        runAi(aid);
        break;
      case 'ai-play':
        playAi(aid);
        break;
      case 'ai-play-old': {
        var po = P(aid);
        if (!po.ai40 || !po.ai40.questions.length) { toast('지난 AI 문제가 없어요'); break; }
        V.sheet = null;
        startSession(aid, po.ai40.questions, 'instant', 'AI 새 40문항', 'ai', true);
        break;
      }
      case 'sheet-close':
        closeSheet();
        break;
      default:
        break;
    }
  });

  document.addEventListener('input', function (e) {
    if (e.target && e.target.id === 'exSearch') {
      EXPQ[V.aid] = e.target.value;
      applyExplainFilter();
      var clr = $('.searchbar .clr');
      if (!clr && e.target.value) {
        var box = e.target.parentNode;
        var b = document.createElement('button');
        b.className = 'clr';
        b.setAttribute('data-act', 'ex-clear');
        b.setAttribute('aria-label', '지우기');
        b.innerHTML = icon('x', 13);
        box.appendChild(b);
      } else if (clr && !e.target.value) {
        clr.parentNode.removeChild(clr);
      }
    }
  });

  /* ---------------------------------------------------------------- 시작 */
  function init() {
    ensureData();
    if (!AS.some(function (a) { return a.id === V.aid; })) { V.aid = AS[0] ? AS[0].id : 'pickle'; S.aid = V.aid; }
    V.sub = subOf(V.aid);
    save();   /* v1.9 탭 개편 이관 결과(옛 buyi·muse 키 정리·aid 변경)를 바로 저장 */
    try { history.replaceState({ vi: 0, v: snap() }, ''); } catch (e) { }
    render();
    try {
      var act = document.querySelector('.tab.on');
      var wrap = $('#tabs');
      if (act && wrap) wrap.scrollLeft = Math.max(0, act.offsetLeft - 60);
    } catch (e) { }
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('sw.js').catch(function () { });
    }
  }
  function roundName(aid, rid) {
    var r = D(aid).rounds.filter(function (x) { return x.id === rid; })[0];
    return r ? r.name : rid;
  }
  init();
})();
