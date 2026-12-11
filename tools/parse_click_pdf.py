#!/usr/bin/env python3
"""클릭(Click) 변액보험 PDF 4종(문제·정답) → tools/click_q.json

- 실전 모의고사 2회분(문제지 + 정답과해설): 40문항 × 2
- 장별 모의고사 8회분(문제지 + 정답해설지): 15문항 × 8 (4개 장 × 2회)
- 요약본은 손으로 옮긴 tools/click_summary.json 이 원본이다 (build_click.py 가 합친다).
- 정답은 '정답표'와 '문항별 해설 머리' 두 곳을 모두 읽어 서로 대조한 뒤 넣는다.
  장별은 해설에 적힌 정답 문구와 보기 텍스트까지 대조한다.

사용: python3 tools/parse_click_pdf.py [PDF폴더]
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
CIRC = set('①②③④')
IDX = {c: i for i, c in enumerate('①②③④')}
FOOT = re.compile(r'^(변액보험판매자격시험 /|실전 모의고사|2026년 12월 24일 대비|교재 쪽수는|\d+ / \d+$|$)')
CHFOOT = re.compile(r'^(변액보험판매자격시험 대비|장별 모의고사|2026년 12월 24일 대비|\d+ / \d+$|$)')

DEFAULT_DIR = pathlib.Path('/workspace/attachments/2026-12-11')
FILES = {
    'mock_q': '변액보험_실전모의고사_2회분_문제지-40e709f352b14c7ca6931065ce2c82dc.pdf',
    'mock_a': '변액보험_실전모의고사_2회분_정답과해설-5dba61c856224cbb96856a34471d7d31.pdf',
    'chap_q': '변액보험_장별_모의고사_8회분_문제지-1-0d8be62adfc14d12ba9698694a3d2505.pdf',
    'chap_a': '변액보험_장별_모의고사_8회분_정답해설지-bd6378f096534508a1e4fd48db1c8f2a.pdf',
}


def pages(pdf):
    import pymupdf
    doc = pymupdf.open(pdf)
    return [[l.strip() for l in page.get_text().split('\n')]
            for page in doc]


def parse_mock_q(pgs):
    out, rnd, num = [], 0, 0
    for lines in pgs:
        for l in lines[:8]:
            m = re.match(r'^변액보험 실전 모의고사 제(\d)회$', l)
            if m:
                rnd = int(m.group(1))
        try:
            start = next(i for i, l in enumerate(lines) if re.match(r'^문제 \d+–\d+$', l))
        except StopIteration:
            continue
        cur = None
        for l in lines[start + 1:]:
            m = re.match(r'^(\d{2})\.\s*(.*)$', l)
            if m and (cur is None or int(m.group(1)) == num + 1):
                num = int(m.group(1))
                cur = {'round': rnd, 'num': num, 'stem': [m.group(2)], 'opts': []}
                out.append(cur)
                continue
            if cur is None:
                continue
            if l in CIRC:
                cur['opts'].append([])
                continue
            if FOOT.match(l):
                continue
            if cur['opts']:
                cur['opts'][-1].append(l)
            else:
                cur['stem'].append(l)
    return out


def parse_mock_a(pgs):
    res = {}
    for lines in pgs:
        rnd = None
        for l in lines[:8]:
            m = re.match(r'^제(\d)회 정답과 해설$', l)
            if m:
                rnd = int(m.group(1))
        if not rnd:
            continue
        r = res.setdefault(rnd, {'tab': {}, 'expl': {}})
        for i, l in enumerate(lines):
            if l == '문항' and i + 2 < len(lines):
                j = i + 1
                nums = []
                while j < len(lines) and re.match(r'^\d{2}$', lines[j]):
                    nums.append(int(lines[j]))
                    j += 1
                if j < len(lines) and lines[j] == '정답':
                    j += 1
                    marks = []
                    while j < len(lines) and len(lines[j]) == 1 and lines[j] in CIRC:
                        marks.append(IDX[lines[j]])
                        j += 1
                    for n, mk in zip(nums, marks):
                        r['tab'][n] = mk
        q = None
        for l in lines:
            m = re.match(r'^(\d{2})\. ([①②③④])$', l)
            if m:
                q = int(m.group(1))
                r['expl'][q] = {'mark': IDX[m.group(2)], 'body': '', 'src': ''}
                continue
            m2 = re.match(r'^제(\d)장 · (.+?)(?: · (.+))?$', l)
            if m2 and q:
                r['expl'][q]['src'] = l
                continue
            if q and l and not FOOT.match(l) and not l.startswith('정답 및 해설'):
                r['expl'][q]['body'] = (r['expl'][q]['body'] + ' ' + l).strip()
    return res


def parse_chap_q(pgs):
    out = []
    for pg in pgs:
        head = None
        for l in pg[:8]:
            m = re.match(r'^교재 제(\d)장 / 제(\d)회(?: / 계속)?$', l)
            if m:
                head = (int(m.group(1)), int(m.group(2)))
        if not head:
            continue
        cur = None
        for l in pg:
            m = re.match(r'^(\d{2})\.$', l)
            if m:
                cur = {'chap': head[0], 'rnd': head[1], 'num': int(m.group(1)), 'stem': [], 'opts': []}
                out.append(cur)
                continue
            if cur is None:
                continue
            m2 = re.match(r'^([①②③④])(.*)$', l)
            if m2:
                cur['opts'].append([m2.group(2)])
                continue
            if cur['opts']:
                if CHFOOT.match(l):
                    continue
                cur['opts'][-1].append(l)
            elif l and not CHFOOT.match(l):
                cur['stem'].append(l)
    return out


def parse_chap_a(pgs):
    tab, expl = {}, {}
    for pg in pgs:
        head = None
        for l in pg[:8]:
            m = re.match(r'^교재 제(\d)장 / 제(\d)회(?: / 계속)?$', l)
            if m:
                head = (int(m.group(1)), int(m.group(2)))
        if not head:
            continue
        for i, l in enumerate(pg):
            if re.match(r'^\d{2}$', l) and i + 1 < len(pg) and pg[i + 1] in CIRC:
                tab.setdefault(head, {})[int(l)] = IDX[pg[i + 1]]
        q = None
        for l in pg:
            m = re.match(r'^(\d{2})\. ([①②③④])\s*(.*)$', l)
            if m:
                q = int(m.group(1))
                expl.setdefault(head, {})[q] = {'mark': IDX[m.group(2)],
                                                'ans_text': m.group(3).strip(), 'body': ''}
                continue
            if q and l and not CHFOOT.match(l) and not l.startswith('정답·해설지'):
                expl[head][q]['body'] = (expl[head][q]['body'] + ' ' + l).strip()
    return tab, expl


def norm(s):
    return re.sub(r'[\s,·]', '', s)


# 줄바꿈이 단어 중간에서 끊긴 자리(원문 대조로 확인한 3곳) 교정
FIX = [('효과 를', '효과를'), ('적용 될', '적용될'), ('평가 액이', '평가액이')]


def clean(s):
    for a, b in FIX:
        s = s.replace(a, b)
    return re.sub(r'\s{2,}', ' ', s).strip()


def main():
    folder = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DIR
    pdf = {k: folder / v for k, v in FILES.items()}
    for k, p in pdf.items():
        if not p.exists():
            sys.exit('PDF 없음: %s' % p)

    mq = parse_mock_q(pages(pdf['mock_q']))
    ma = parse_mock_a(pages(pdf['mock_a']))
    cq = parse_chap_q(pages(pdf['chap_q']))
    ct, ce = parse_chap_a(pages(pdf['chap_a']))

    # --- 전수 검증 (정답표 ↔ 문항별 해설 ↔ 보기 텍스트)
    errs = []
    if len(mq) != 80:
        errs.append('실전 문항 %d' % len(mq))
    if len(cq) != 120:
        errs.append('장별 문항 %d' % len(cq))
    for rnd in (1, 2):
        qs = [q for q in mq if q['round'] == rnd]
        if len(qs) != 40:
            errs.append('실전 %d회 %d문항' % (rnd, len(qs)))
        for q in qs:
            q['stem'] = clean(' '.join(q['stem']))
            q['opts'] = [clean(' '.join(o)) for o in q['opts']]
            t, e = ma[rnd]['tab'].get(q['num']), ma[rnd]['expl'].get(q['num'])
            if t is None or e is None:
                errs.append('실전%d %d 정답 누락' % (rnd, q['num'])); continue
            if t != e['mark']:
                errs.append('실전%d %d 정답표≠해설(%d/%d)' % (rnd, q['num'], t, e['mark']))
            if len(q['opts']) != 4 or any(not o for o in q['opts']):
                errs.append('실전%d %d 보기 이상' % (rnd, q['num']))
            if not e['src']:
                errs.append('실전%d %d 출처 없음' % (rnd, q['num']))
    for q in cq:
        q['stem'] = clean(' '.join(q['stem']))
        q['opts'] = [clean(' '.join(o)) for o in q['opts']]
        k = (q['chap'], q['rnd'])
        t, e = ct[k].get(q['num']), ce[k].get(q['num'])
        if t is None or e is None:
            errs.append('장별%d-%d %d 정답 누락' % (k[0], k[1], q['num'])); continue
        if t != e['mark']:
            errs.append('장별%d-%d %d 정답표≠해설' % (k[0], k[1], q['num']))
        if len(q['opts']) != 4 or any(not o for o in q['opts']):
            errs.append('장별%d-%d %d 보기 이상' % (k[0], k[1], q['num']))
        elif norm(q['opts'][t]) != norm(e['ans_text']):
            errs.append('장별%d-%d %d 정답 보기≠해설 문구 (%s / %s)' %
                        (k[0], k[1], q['num'], q['opts'][t], e['ans_text']))
    if errs:
        print('\n'.join(' ✗ ' + e for e in errs))
        sys.exit(1)

    rounds = [
        {'id': 's1', 'name': '실전 1회', 'sub': '40문항 · 60분'},
        {'id': 's2', 'name': '실전 2회', 'sub': '40문항 · 60분'},
    ]
    chap_name = {1: '금융시장', 2: '생명보험', 3: '변액보험', 4: '공시·예금자보호'}
    for ch in (1, 2, 3, 4):
        for rn in (1, 2):
            rounds.append({'id': 'c%dr%d' % (ch, rn), 'name': '%d장 %d회' % (ch, rn),
                           'sub': '%s · 15문항' % chap_name[ch]})

    questions = []
    for rnd in (1, 2):
        rid = 's%d' % rnd
        for q in [x for x in mq if x['round'] == rnd]:
            e = ma[rnd]['expl'][q['num']]
            area = '제%s장' % re.search(r'제(\d)장', e['src']).group(1)
            pages_txt = e['src'].split('·')[-1].strip()
            exp = e['body'] + ' (교재 ' + pages_txt + ')'
            questions.append({
                'id': 'click-s%d-%02d' % (rnd, q['num']), 'round': rid, 'area': area,
                'type': 'choice', 'stem': q['stem'], 'opts': q['opts'],
                'ans': ma[rnd]['tab'][q['num']], 'exp': clean(exp),
            })
    for ch in (1, 2, 3, 4):
        for rn in (1, 2):
            rid = 'c%dr%d' % (ch, rn)
            for q in [x for x in cq if x['chap'] == ch and x['rnd'] == rn]:
                e = ce[(ch, rn)][q['num']]
                questions.append({
                    'id': 'click-%s-%02d' % (rid, q['num']), 'round': rid,
                    'area': '제%d장' % ch, 'type': 'choice',
                    'stem': q['stem'], 'opts': q['opts'],
                    'ans': ct[(ch, rn)][q['num']], 'exp': clean(e['body']),
                })

    data = {
        'id': 'click',
        'exam': {'items': 40, 'minutes': 60, 'pass': 70, 'perItem': 2.5, 'passText': '100점 만점 70점 이상'},
        'rounds': rounds,
        'questions': questions,
    }
    out = HERE / 'click_q.json'
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    print('tools/click_q.json — %d문항 · %d세트 · %d bytes' % (len(questions), len(rounds), out.stat().st_size))
    for r in rounds:
        print('   %-6s %-10s %2d문항' % (r['id'], r['name'], sum(1 for q in questions if q['round'] == r['id'])))


if __name__ == '__main__':
    main()
