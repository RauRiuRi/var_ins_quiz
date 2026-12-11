#!/usr/bin/env python3
"""data/buyi.js 전수 점검 — 문항 수·보기 수·정답 범위·해설·요약본 구조를 검사한다.
사용: python3 tools/check_buyi.py [JSON경로]
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'tools' / 'buyi_data.json'
FAIL = []
def check(name, cond, extra=''):
    print(('  OK  ' if cond else ' FAIL ') + name + ((' — ' + str(extra)) if extra else ''))
    if not cond: FAIL.append(name)

def load():
    if SRC.exists():
        return json.loads(SRC.read_text(encoding='utf-8'))
    txt = (ROOT / 'data' / 'buyi.js').read_text(encoding='utf-8')
    m = re.search(r'window\.VAR_INS_DATA\.buyi\s*=\s*(\{.*\});\s*$', txt, re.S)
    return json.loads(m.group(1))

d = load()
qs = d['questions']
print('\n[1] 규모')
check('문항 200개', len(qs) == 200, len(qs))
check('회차 4개', [r['id'] for r in d['rounds']] == ['gi1', 'gi2', 'ch1', 'ch2'], d['rounds'])
for rid, want in [('gi1', 40), ('gi2', 40), ('ch1', 60), ('ch2', 60)]:
    got = len([q for q in qs if q['round'] == rid])
    check('%s %d문항' % (rid, want), got == want, got)

print('\n[2] 파트 구성')
gi1a = sorted({q['area'] for q in qs if q['round'] == 'gi1'})
check('기출 파트 4종(태그)', len(gi1a) == 4, gi1a)
for rid in ('ch1', 'ch2'):
    areas = {q['area'] for q in qs if q['round'] == rid}
    check(rid + ' 4개 장', areas == {'제1장', '제2장', '제3장', '제4장'}, sorted(areas))
    for ch in ('제1장', '제2장', '제3장', '제4장'):
        c = len([q for q in qs if q['round'] == rid and q['area'] == ch])
        check('%s %s 15문항' % (rid, ch), c == 15, c)

print('\n[3] 문항 필드')
ids = [q['id'] for q in qs]
check('id 중복 없음', len(ids) == len(set(ids)), len(ids) - len(set(ids)))
bad = []
for q in qs:
    if len(q['opts']) not in (2, 4): bad.append((q['id'], 'opts', len(q['opts'])))
    if not (0 <= q['ans'] < len(q['opts'])): bad.append((q['id'], 'ans', q['ans']))
    if len(q['opts']) == 2 and q['type'] != 'ox': bad.append((q['id'], 'type', q['type']))
    if len(q['opts']) == 4 and q['type'] != 'choice': bad.append((q['id'], 'type', q['type']))
    if len(q['stem'].strip()) < 8: bad.append((q['id'], 'stem', q['stem']))
    if len(q['exp'].strip()) < 5: bad.append((q['id'], 'exp', q['exp']))
    if re.search(r'None|=====|\ufffd', q['stem'] + q['exp'] + ''.join(q['opts'])): bad.append((q['id'], 'garbage'))
    if any(not o.strip() for o in q['opts']): bad.append((q['id'], 'empty opt'))
check('필드 전수 이상 없음', not bad, bad[:5])
check('O/X 문항 존재', any(q['type'] == 'ox' for q in qs))
check('4지선다 문항 존재', any(q['type'] == 'choice' for q in qs))
ox = [q for q in qs if q['type'] == 'ox']
check('O/X 정답은 0 또는 1', all(q['ans'] in (0, 1) for q in ox), len(ox))
check('O/X 보기 문구', all(q['opts'] == ['○ 맞다', '× 틀리다'] for q in ox))
print('   O/X 문항 %d개 / 4지선다 %d개' % (len(ox), len(qs) - len(ox)))

print('\n[4] 요약본')
sm = d['summary']
check('요약 장 5개(개요+4장)', len(sm) == 5, [c['title'] for c in sm])
kinds = set()
nsec = nblk = 0
sbad = []
for c in sm:
    nsec += len(c['sections'])
    for s in c['sections']:
        if not s['t'].strip(): sbad.append(('제목없음', c['id']))
        for b in s['blocks']:
            nblk += 1
            kinds.add(b['k'])
            if b['k'] in ('ul', 'tip'):
                xs = b['x'] if isinstance(b['x'], list) else [b['x']]
                if not xs or any(not str(v).strip() for v in xs): sbad.append((c['id'], s['t'], b['k']))
            if b['k'] == 'table' and not (b.get('head') and b.get('rows')): sbad.append((c['id'], 'table'))
check('블록 종류 정상', kinds <= {'p', 'ul', 'tip', 'table', 'trap'}, kinds)
check('요약 블록 이상 없음', not sbad, sbad[:5])
check('요약 분량 충분', nsec > 150 and nblk > 400, (nsec, nblk))
for c in sm:
    print('   %-14s %3d개 절 / %3d개 블록' % (c['title'][:14], len(c['sections']), sum(len(s['blocks']) for s in c['sections'])))
txt = json.dumps(sm, ensure_ascii=False)
for kw in ('GMAB', '예금자보호', '특별계정', '적합성 진단', '금융소득'):
    check('요약에 "%s" 포함' % kw, kw in txt)

print('\n[5] 원본 JSON ↔ data/buyi.js 일치')
js_txt = (ROOT / 'data' / 'buyi.js').read_text(encoding='utf-8')
mm = re.search(r'window\.VAR_INS_DATA\.buyi\s*=\s*(\{.*\});\s*$', js_txt, re.S)
js_data = json.loads(mm.group(1)) if mm else {}
if SRC.exists():
    check('JS가 JSON과 동일', js_data == json.loads(SRC.read_text(encoding='utf-8')), '재생성 필요: python3 tools/build_buyi.py')
else:
    print('   (JSON 원본 없음 — JS만 점검)')

print('\n[6] 중복 문항(세트 간)')
def norm(s): return re.sub(r'[^가-힣A-Za-z0-9]', '', s)
seen = {}
dup = []
for q in qs:
    k = norm(q['stem'])[:40]
    if k in seen and seen[k] != q['round']:
        dup.append((q['id'], seen[k], q['round']))
    seen.setdefault(k, q['round'])
print('   세트 간 유사 발문 %d쌍' % len(dup))
for x in dup[:6]: print('    ', x)

print('\n==== 결과 ====')
if FAIL:
    print('실패 %d건:' % len(FAIL))
    for f in FAIL: print(' -', f)
    sys.exit(1)
print('모든 점검 통과')
