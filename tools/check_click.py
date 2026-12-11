#!/usr/bin/env python3
"""data/click.js 전수 점검 — 규모·세트·보기·정답·해설·요약 구조·원본 일치를 검사한다.
사용: python3 tools/check_click.py [JSON경로]
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'tools' / 'click_data.json'
FAIL = []


def check(name, cond, extra=''):
    print(('  OK  ' if cond else ' FAIL ') + name + ((' — ' + str(extra)) if extra else ''))
    if not cond:
        FAIL.append(name)


def load():
    if SRC.exists():
        return json.loads(SRC.read_text(encoding='utf-8'))
    txt = (ROOT / 'data' / 'click.js').read_text(encoding='utf-8')
    m = re.search(r'window\.VAR_INS_DATA\.click\s*=\s*(\{.*\});\s*$', txt, re.S)
    return json.loads(m.group(1))


d = load()
qs = d['questions']
ROUNDS = ['s1', 's2', 'c1r1', 'c1r2', 'c2r1', 'c2r2', 'c3r1', 'c3r2', 'c4r1', 'c4r2']

print('\n[1] 규모')
check('문항 200개', len(qs) == 200, len(qs))
check('세트 10개', [r['id'] for r in d['rounds']] == ROUNDS, [r['id'] for r in d['rounds']])
for rid, want in [('s1', 40), ('s2', 40)] + [('c%dr%d' % (c, r), 15) for c in (1, 2, 3, 4) for r in (1, 2)]:
    got = len([q for q in qs if q['round'] == rid])
    check('%s %d문항' % (rid, want), got == want, got)
names = [r['name'] for r in d['rounds']]
check('실전 회차 이름', names[:2] == ['실전 1회', '실전 2회'], names[:2])
check('장별 회차 이름 8개', names[2:] == ['1장 1회', '1장 2회', '2장 1회', '2장 2회',
                                          '3장 1회', '3장 2회', '4장 1회', '4장 2회'], names[2:])
check('세트마다 sub 표기', all(r.get('sub') for r in d['rounds']))

print('\n[2] 파트 구성')
for rid in ('s1', 's2'):
    areas = {q['area'] for q in qs if q['round'] == rid}
    check(rid + ' 4개 장', areas <= {'제1장', '제2장', '제3장', '제4장'}, sorted(areas))
for c in (1, 2, 3, 4):
    for r in (1, 2):
        rid = 'c%dr%d' % (c, r)
        areas = {q['area'] for q in qs if q['round'] == rid}
        check(rid + ' 제%d장 단일' % c, areas == {'제%d장' % c}, sorted(areas))

print('\n[3] 문항 필드')
ids = [q['id'] for q in qs]
check('id 중복 없음', len(ids) == len(set(ids)), len(ids) - len(set(ids)))
bad = []
for q in qs:
    if len(q['opts']) != 4 or any(not o.strip() for o in q['opts']):
        bad.append((q['id'], 'opts', len(q['opts'])))
    if not (0 <= q['ans'] < len(q['opts'])):
        bad.append((q['id'], 'ans', q['ans']))
    if q['type'] != 'choice':
        bad.append((q['id'], 'type', q['type']))
    if len(q['stem'].strip()) < 8:
        bad.append((q['id'], 'stem', q['stem']))
    if len(q['exp'].strip()) < 5:
        bad.append((q['id'], 'exp', q['exp']))
    if re.search(r'None|=====|\ufffd|①|②|③|④', q['stem'] + q['exp'] + ''.join(q['opts'])):
        bad.append((q['id'], 'garbage'))
    if len(set(q['opts'])) != len(q['opts']):
        bad.append((q['id'], 'dup opt'))
check('필드 전수 이상 없음', not bad, bad[:5])
print('   4지선다 %d문항' % len(qs))
from collections import Counter
print('   정답 번호 분포', dict(sorted(Counter(q['ans'] for q in qs).items())))
check('정답 번호 고른 분포(각 40~60)', all(40 <= v <= 60 for v in Counter(q['ans'] for q in qs).values()),
      Counter(q['ans'] for q in qs))
def norm(s):
    return re.sub(r'[^가-힣A-Za-z0-9]', '', s)
seen, dup = {}, []
for q in qs:
    k = norm(q['stem'])[:40]
    if k in seen:
        dup.append(q['id'])
    seen.setdefault(k, q['id'])
check('문항 발문 중복 없음', not dup, dup[:5])

print('\n[4] 요약본')
sm = d['summary']
check('요약 장 6개', len(sm) == 6, [c['title'] for c in sm])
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
            if b['k'] == 'table' and not (b.get('head') and b.get('rows')):
                sbad.append((c['id'], 'table'))
            if b['k'] == 'table':
                for r in b['rows']:
                    if len(r) != len(b['head']):
                        sbad.append((c['id'], s['t'], 'row len', r[:1]))
check('블록 종류 정상', kinds <= {'p', 'ul', 'tip', 'table', 'trap'}, kinds)
check('요약 블록 이상 없음', not sbad, sbad[:5])
check('요약 분량 충분', nsec > 25 and nblk > 45, (nsec, nblk))
for c in sm:
    print('   %-18s %2d개 절 / %2d개 블록' % (c['title'][:18], len(c['sections']),
                                             sum(len(s['blocks']) for s in c['sections'])))
txt = json.dumps(sm, ensure_ascii=False)
for kw in ('GMAB', 'GMDB', '예금자보호', '특별계정', '적합성', '적정성', '기준가격',
           '투입보험료', '1억원', '14일', '자체 연습'):
    check('요약에 "%s" 포함' % kw, kw in txt)
# 요약집 PDF 쪽수 전체가 반영됐는지(9쪽 분량의 핵심 항목)
drills = [c for c in sm if c['id'] == 'drill'][0]
rows = sum(len(b['rows']) for s in drills['sections'] for b in s['blocks'] if b['k'] == 'table')
check('자체 연습 50문항 수록', rows == 50, rows)
guide = [c for c in sm if c['id'] == 'guide'][0]
rows = sum(len(b['rows']) for s in guide['sections'] for b in s['blocks'] if b['k'] == 'table')
check('학습표·기준 표 34행(시험기준 6·교재순서 4·Day 14·압축 10)', rows == 34, rows)

print('\n[5] 원본 JSON ↔ data/click.js 일치')
js_txt = (ROOT / 'data' / 'click.js').read_text(encoding='utf-8')
mm = re.search(r'window\.VAR_INS_DATA\.click\s*=\s*(\{.*\});\s*$', js_txt, re.S)
js_data = json.loads(mm.group(1)) if mm else {}
if SRC.exists():
    check('JS가 JSON과 동일', js_data == json.loads(SRC.read_text(encoding='utf-8')),
          '재생성 필요: python3 tools/build_click.py')
else:
    print('   (JSON 원본 없음 — JS만 점검)')

print('\n[6] 세트 간 중복 문항')
print('   발문 중복 0건' if not dup else '   중복 %d건' % len(dup))

print('\n==== 결과 ====')
if FAIL:
    print('실패 %d건:' % len(FAIL))
    for f in FAIL:
        print(' -', f)
    sys.exit(1)
print('모든 점검 통과')
