#!/usr/bin/env python3
"""data/hack.js(하크 탭) 전수 점검 — 규모·세트·보기·정답·해설·요약 구조·원본 일치를 검사한다.
사용: python3 tools/check_hark.py [JSON경로]
"""
import json
import pathlib
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'tools' / 'hark_data.json'
JS = ROOT / 'data' / 'hack.js'
FAIL = []


def check(name, cond, extra=''):
    print(('  OK  ' if cond else ' FAIL ') + name + ((' — ' + str(extra)) if extra else ''))
    if not cond:
        FAIL.append(name)


def load():
    if SRC.exists():
        return json.loads(SRC.read_text(encoding='utf-8'))
    txt = JS.read_text(encoding='utf-8')
    m = re.search(r'window\.VAR_INS_DATA\.hack\s*=\s*(\{.*\});\s*$', txt, re.S)
    return json.loads(m.group(1))


d = load()
qs = d['questions']
ROUNDS = ['s1', 's2'] + ['c%dr%d' % (c, r) for c in (1, 2, 3, 4) for r in (1, 2)]
AREAS = {'제1장', '제2장', '제3장', '제4장', '직업윤리'}

print('\n[1] 규모')
check('탭 id hack', d['id'] == 'hack', d['id'])
check('문항 160개', len(qs) == 160, len(qs))
check('세트 10개', [r['id'] for r in d['rounds']] == ROUNDS, [r['id'] for r in d['rounds']])
for rid, want in [('s1', 40), ('s2', 40)] + [('c%dr%d' % (c, r), 10) for c in (1, 2, 3, 4) for r in (1, 2)]:
    got = len([q for q in qs if q['round'] == rid])
    check('%s %d문항' % (rid, want), got == want, got)
names = [r['name'] for r in d['rounds']]
check('모의 회차 이름', names[:2] == ['모의 1회', '모의 2회'], names[:2])
check('과목별 회차 이름 8개', names[2:] == ['1장 1회', '1장 2회', '2장 1회', '2장 2회',
                                            '3장 1회', '3장 2회', '4장 1회', '4장 2회'], names[2:])
check('첫 세트가 기본 선택(v1.2 규칙: 모의 1회)', d['rounds'][0]['id'] == 's1', d['rounds'][0])
check('세트마다 sub 표기', all(r.get('sub') for r in d['rounds']))

print('\n[2] 파트 구성')
for rid in ('s1', 's2'):
    areas = {q['area'] for q in qs if q['round'] == rid}
    check(rid + ' 장 표기가 제1~4장·직업윤리 안', areas <= AREAS, sorted(areas))
for c in (1, 2, 3, 4):
    for r in (1, 2):
        rid = 'c%dr%d' % (c, r)
        areas = {q['area'] for q in qs if q['round'] == rid}
        check(rid + ' 제%d장 단일' % c, areas == {'제%d장' % c}, sorted(areas))

print('\n[3] 문항 필드')
ids = [q['id'] for q in qs]
check('id 중복 없음', len(ids) == len(set(ids)), len(ids) - len(set(ids)))
bad, n_ox, n_ch = [], 0, 0
for q in qs:
    opts, ans = q['opts'], q['ans']
    if q['type'] == 'ox':
        n_ox += 1
        if opts != ['O', 'X'] or ans not in (0, 1):
            bad.append((q['id'], 'ox', opts, ans))
    elif q['type'] == 'choice':
        n_ch += 1
        if len(opts) != 4 or any(not o.strip() for o in opts) or not (0 <= ans < 4):
            bad.append((q['id'], 'choice', len(opts), ans))
    else:
        bad.append((q['id'], 'type', q['type']))
    if len(q['stem'].strip()) < 8:
        bad.append((q['id'], 'stem', q['stem']))
    if len(q['exp'].strip()) < 5:
        bad.append((q['id'], 'exp', q['exp']))
    blob = q['stem'] + q['exp'] + ''.join(opts)
    if re.search(r'None|=====|\ufffd|⑤|①|②|③|④|정답·해설|정답 및 해설|\[OX\]|\( O / X \)', blob):
        bad.append((q['id'], 'garbage', q['exp'][-40:]))
    if q['type'] == 'choice' and len(set(opts)) != len(opts):
        bad.append((q['id'], 'dup opt'))
check('필드 전수 이상 없음', not bad, bad[:5])
check('O/X·4지선다는 정확히 2·4개', n_ox + n_ch == len(qs), (n_ox, n_ch))
print('   O/X %d문항 · 4지선다 %d문항' % (n_ox, n_ch))
print('   정답 분포(4지선다)', dict(sorted(Counter(q['ans'] for q in qs if q['type'] == 'choice').items())))
print('   정답 분포(O/X)', dict(sorted(Counter(q['ans'] for q in qs if q['type'] == 'ox').items())))
print('   파트별 문항', dict(Counter(q['area'] for q in qs)))
check('직업윤리 문항 존재', any(q['area'] == '직업윤리' for q in qs))


def norm(s):
    return re.sub(r'[^가-힣A-Za-z0-9]', '', s)


seen, dup, dup_same_round = {}, [], []
for q in qs:
    k = norm(q['stem'])[:40]
    if k in seen:
        dup.append((seen[k][1], q['id']))
        if seen[k][0] == q['round']:
            dup_same_round.append(q['id'])
    seen.setdefault(k, (q['round'], q['id']))
check('같은 세트 안에서 발문 중복 없음', not dup_same_round, dup_same_round[:5])
# 모의 2회와 과목별 4장 1회에 같은 발문이 원문에도 2쌍 있다(보기 순서만 다름) — 원문 그대로 둔다.
check('세트 간 발문 중복은 원문 그대로 2쌍', len(dup) == 2, dup)

print('\n[4] 요약본')
sm = d['summary']
check('요약 장 8개', len(sm) == 8, [c['title'] for c in sm])
kinds, sbad = set(), []
nsec = nblk = 0
for c in sm:
    if not c.get('title') or not c.get('sub'):
        sbad.append(('장 제목/부제', c.get('id')))
    for s in c['sections']:
        nsec += 1
        if not s['t'].strip():
            sbad.append(('절 제목 없음', c['id']))
        for b in s['blocks']:
            nblk += 1
            kinds.add(b['k'])
            if b['k'] in ('ul', 'tip'):
                xs = b['x'] if isinstance(b['x'], list) else [b['x']]
                if not xs or any(not str(v).strip() for v in xs):
                    sbad.append((c['id'], s['t'], b['k']))
            if b['k'] == 'table':
                if not (b.get('head') and b.get('rows')):
                    sbad.append((c['id'], 'table'))
                for r in b['rows']:
                    if len(r) != len(b['head']):
                        sbad.append((c['id'], s['t'], 'row len', r[:1]))
check('블록 종류 정상', kinds <= {'p', 'ul', 'tip', 'table', 'trap'}, kinds)
check('요약 블록 이상 없음', not sbad, sbad[:5])
check('요약 분량 충분', nsec >= 30 and nblk >= 55, (nsec, nblk))
for c in sm:
    print('   %-20s %2d개 절 / %2d개 블록' % (c['title'][:20], len(c['sections']),
                                             sum(len(s['blocks']) for s in c['sections'])))

print('\n[5] 요약본이 원문(4쪽)을 빠짐없이 담았는지')
txt = json.dumps(sm, ensure_ascii=False)
for kw in ('13일 합격 플랜', '2026년 12월 24일', '과락 없음', '10분 전 입실', 'IBT 60분',
           '변액보험의 이해 최다', '시간 35%', '시간 30%', '시간 20%', '시간 15%',
           '단기금융시장', '전자단기사채', '듀레이션', '표면금리', '체계적 위험', '기준가격',
           '15.4%', '2,000만원', '대수의 법칙', '수지상등', '예정위험률', '예정사업비율',
           '신계약비', '승낙 간주', '청약철회', '15일', '30일', '품질보증', '3개월',
           '위법계약해지', '고지의무', '납입최고', '14일', '부활', '소멸시효', '3영업일',
           '10영업일', '세액공제', '100만원', '장애인전용', '일시납', '150만원', '증여세', '상속세',
           '특별계정', '실적배당형', 'GMDB', 'GMAB', 'GMWB', 'GMIB', 'GMLB', '최저보증비용',
           '변액유니버설', '연 12회', '수탁보수', '판매자격', '6대 판매원칙', '적합성',
           '적정성', '설명의무', '불공정영업행위', '부당권유', '허위', '자산운용보고서',
           '예금보험공사', '1억원', '2025.9.1', 'K-ICS', '고객 이익 우선', '비밀 유지',
           '반드시', '숫자 바꿔치기', '1회독 40분', '2회독 15분', '마지막 5분', '무조건 찍기',
           '신분증', '17:30', '주차 불가', '2026년판 교재'):
    check('요약에 "%s" 포함' % kw, kw in txt)

guide = [c for c in sm if c['id'] == 'guide'][0]
sched = [b for s in guide['sections'] for b in s['blocks'] if b['k'] == 'table']
check('학습 스케줄 표 1개', len(sched) == 1, len(sched))
check('스케줄 표 머리글', sched and sched[0]['head'] == ['Day', '날짜', '내용', '시간 배분'],
      sched[0]['head'] if sched else None)
check('스케줄 14행(Day 1~13 + D-day)', sched and len(sched[0]['rows']) == 14,
      len(sched[0]['rows']) if sched else None)
if sched:
    days = [r[0] for r in sched[0]['rows']]
    check('스케줄 Day 순서', days == [str(i) for i in range(1, 14)] + ['D-day'], days)
    check('스케줄 날짜 12/11~12/24', sched[0]['rows'][0][1].startswith('12/11')
          and sched[0]['rows'][-1][1].startswith('12/24'))
ch3 = [c for c in sm if c['id'] == 'ch3'][0]
gm = [b for s in ch3['sections'] for b in s['blocks'] if b['k'] == 'table']
check('최저보증 표 4종', gm and len(gm[0]['rows']) == 4, gm[0]['rows'] if gm else None)
ch4 = [c for c in sm if c['id'] == 'ch4'][0]
tabs = [b for s in ch4['sections'] for b in s['blocks'] if b['k'] == 'table']
check('예금자보호 보호/비보호 표', any(len(r) == 2 for t in tabs for r in t['rows']))

print('\n[6] 원본 JSON ↔ data/hack.js 일치')
js_txt = JS.read_text(encoding='utf-8')
mm = re.search(r'window\.VAR_INS_DATA\.hack\s*=\s*(\{.*\});\s*$', js_txt, re.S)
js_data = json.loads(mm.group(1)) if mm else {}
if SRC.exists():
    check('JS가 JSON과 동일', js_data == json.loads(SRC.read_text(encoding='utf-8')),
          '재생성 필요: python3 tools/build_hark.py')
else:
    print('   (JSON 원본 없음 — JS만 점검)')
check('JS에 탭 id 등록', getattr(js_data, 'get', lambda *a: None)('id') == 'hack')

print('\n[7] 앱 탭 정의와 일치')
as_txt = (ROOT / 'data' / 'assistants.js').read_text(encoding='utf-8')
check("assistants.js 에 id 'hack'", '"hack"' in as_txt)
check('index.html 이 data/hack.js 로드', 'data/hack.js' in (ROOT / 'index.html').read_text(encoding='utf-8'))

print('\n==== 결과 ====')
if FAIL:
    print('실패 %d건:' % len(FAIL))
    for f in FAIL:
        print(' -', f)
    sys.exit(1)
print('모든 점검 통과')
