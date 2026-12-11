#!/usr/bin/env python3
"""하크(Hark) 변액보험 PDF 4종(문제·정답) → tools/hark_q.json

- 모의고사 1·2회(문제지 + 해설): 40문항 × 2
- 과목별 문제 1·2회(1~4장 × 2회, 문제지 + 해설): 10문항 × 8
- 요약본(13일 합격 플랜)은 손으로 옮긴 tools/hark_summary.json 이 원본이다(build_hark.py 가 합친다).
- 정답은 '정답표'와 '문항별 해설 머리' 두 곳을 모두 읽어 서로 대조하고,
  해설에 실린 발문 텍스트를 문제지 발문과 전수 대조한다. 어긋나면 실패한다.

사용: python3 tools/parse_hark_pdf.py [PDF폴더]
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ANS = re.compile(r'^(O|X|\([1-4]\))$')
NOISE = re.compile(r'^(변액보험 (모의고사|과목별) (문제지|문제|정답·해설|문제 정답·해설)$|'
                   r'변액보험 판매자격시험 실전 모의고사 제\d회$|제\d회 정답 및 해설$|'
                   r'과목별 문제 정답 및 해설$|40문항 · 60분.*|※ .*|회당 10문항\.?$|'
                   r'\d+$|제\d장 .+ · [12]회$)')

DEFAULT_DIR = pathlib.Path('/workspace/attachments/2026-12-11')
FILES = {
    'mock_q': '변액보험_모의고사_1-2회_문제지-12ff35be497d4671be37f6caf45cea2c.pdf',
    'mock_a': '변액보험_모의고사_1-2회_해설-03d21b47f59640a6a186294c3410f76f.pdf',
    'sub_q': '변액보험_과목별문제_2회_문제지-66a141b2176346609bb9c4dbe10db9d3.pdf',
    'sub_a': '변액보험_과목별문제_2회_해설-bbef48642969460697e779a20927edae.pdf',
}

CHAP_NAME = {1: '금융시장', 2: '생명보험', 3: '변액보험', 4: '공시·예금자보호'}

# 모의고사는 해설에 장 표기가 없어, 발문 주제로 장을 붙인다(발문 주제와 1:1 확인).
_MOCK1 = {1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 1, 10: 3, 11: 3, 12: 3, 13: 3, 14: 4,
          15: 1, 16: 1, 17: 1, 18: 1, 19: 1, 20: 1, 21: 1, 22: 1, 23: 1, 24: 1, 25: 1, 26: 1,
          27: 4, 28: 4, 29: 4, 30: 4, 31: 4, 32: 4, 33: 4, 34: 2, 35: 2, 36: 2, 37: 2, 38: 2,
          39: 2, 40: 0}
_MOCK2 = {1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 1, 10: 3, 11: 3, 12: 3, 13: 3, 14: 4,
          15: 1, 16: 1, 17: 1, 18: 1, 19: 1, 20: 1, 21: 1, 22: 1, 23: 1, 24: 1, 25: 1, 26: 1,
          27: 4, 28: 4, 29: 4, 30: 4, 31: 4, 32: 4, 33: 4, 34: 4, 35: 2, 36: 2, 37: 2, 38: 2,
          39: 2, 40: 0}
MOCK_AREA = {}
for _rn, _m in ((1, _MOCK1), (2, _MOCK2)):
    for _n, _ch in _m.items():
        MOCK_AREA[('m', _rn, _n)] = '직업윤리' if _ch == 0 else '제%d장' % _ch


def pages(pdf):
    import pymupdf
    doc = pymupdf.open(pdf)
    return [[l.strip() for l in page.get_text().split('\n')] for page in doc]


def head_key(l):
    m = re.match(r'^변액보험 판매자격시험 실전 모의고사 제(\d)회$', l)
    if m:
        return ('m', int(m.group(1)))
    m = re.match(r'^제(\d)회 정답 및 해설$', l)
    if m:
        return ('m', int(m.group(1)))
    m = re.match(r'^제(\d)장 .+ · ([12])회$', l)
    if m:
        return ('s', int(m.group(1)), int(m.group(2)))
    return None


def parse_questions(pgs):
    out, errs = [], []
    key, num, cur = None, 0, None
    for lines in pgs:
        for l in lines:
            h = head_key(l)
            if h and h[0] == 'm' or (h and h[0] == 's'):
                key, num, cur = h, 0, None
                continue
            if key is None or not l:
                continue
            if l == '[OX]':
                if cur:
                    cur['ox'] = True
                continue
            if l == '( O / X )':
                if cur:
                    cur['ox'] = True
                continue
            if NOISE.match(l):
                continue
            m = re.match(r'^(\d{1,2})\.\s*(.*)$', l)
            if m and int(m.group(1)) == num + 1:
                num += 1
                cur = {'key': key, 'num': num, 'stem': [], 'opts': [], 'ox': False}
                out.append(cur)
                rest = m.group(2)
                if rest.endswith('[OX]'):
                    cur['ox'] = True
                    rest = rest[:-4].strip()
                if rest:
                    cur['stem'].append(rest)
                continue
            if cur is None:
                continue
            m2 = re.match(r'^\((\d)\)\s*(.*)$', l)
            if m2:
                cur['opts'].append(m2.group(2))
                continue
            if cur['opts']:
                cur['opts'][-1] = (cur['opts'][-1] + ' ' + l).strip()
            else:
                cur['stem'].append(l)
    for q in out:
        q['stem'] = re.sub(r'\s{2,}', ' ', ' '.join(q['stem'])).strip()
        q['opts'] = [re.sub(r'\s{2,}', ' ', o).strip() for o in q['opts'] if o.strip()]
        if q['ox']:
            if q['opts']:
                errs.append('%s OX 인데 보기 %s' % (q['key'], q['opts']))
            q['opts'] = ['O', 'X']
        elif len(q['opts']) != 4:
            errs.append('%s %d번 보기 %d개' % (q['key'] + (q['num'],), len(q['opts'])))
    want = {'m': 40, 's': 10}
    from collections import Counter
    cnt = Counter(q['key'] for q in out)
    for k, n in cnt.items():
        if n != want[k[0]]:
            errs.append('%s 문항 %d개 (기대 %d)' % (k, n, want[k[0]]))
    return out, errs


def mark_idx(s):
    s = s.strip()
    if s == 'O':
        return 0
    if s == 'X':
        return 1
    return int(s[1]) - 1


def parse_solutions(pgs):
    """{(kind,key...,num): idx} 정답표, {(kind,key...,num): {'mark','qtext','body'}} 해설

    정답표(숫자 줄 + 바로 다음 정답 줄)와 문항별 해설(‘N. 발문 … 정답 X’ + 본문)을
    한 번의 스캔으로 나눈다. 표의 정답 줄만 건너뛰고, 해설 속 ‘정답\n(3)’ 은 본문에 남긴다.
    """
    tab, buf, key, last = {}, {}, None, None
    for lines in pgs:
        idx = 0
        while idx < len(lines):
            l = lines[idx]
            h = head_key(l)
            if h:
                key, last = h, None
                idx += 1
                continue
            if key is None or l == '':
                idx += 1
                continue
            if re.match(r'^(\d{1,2})$', l) and idx + 1 < len(lines) and ANS.match(lines[idx + 1]):
                tab[key + (int(l),)] = mark_idx(lines[idx + 1])
                idx += 2
                continue
            if NOISE.match(l):          # 쪽번호·머리글은 해설에 넣지 않는다
                idx += 1
                continue
            m = re.match(r'^(\d{1,2})\.\s*(.*)$', l)
            if m:
                last = key + (int(m.group(1)),)
                buf[last] = [m.group(2)]
                idx += 1
                continue
            if last:
                buf[last].append(l)
            idx += 1
    expl = {}
    for k, parts in buf.items():
        text = re.sub(r'\s{2,}', ' ', ' '.join(parts)).strip()
        m = re.search(r'\s*정답\s*(O|X|\([1-4]\))', text)
        if not m:
            expl[k] = {'mark': None, 'qtext': text, 'body': ''}
            continue
        expl[k] = {'mark': mark_idx(m.group(1)),
                   'qtext': text[:m.start()].strip(),
                   'body': text[m.end():].strip()}
    return tab, expl


def norm(s):
    return re.sub(r'[^가-힣A-Za-z0-9]', '', s)


def main():
    folder = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DIR
    pdf = {k: folder / v for k, v in FILES.items()}
    for k, p in pdf.items():
        if not p.exists():
            sys.exit('PDF 없음: %s' % p)

    qs, errs = [], []
    for tag in ('mock_q', 'sub_q'):
        got, e = parse_questions(pages(pdf[tag]))
        errs += e
        qs += got

    tab, expl = {}, {}
    for tag in ('mock_a', 'sub_a'):
        t, e = parse_solutions(pages(pdf[tag]))
        for k, v in t.items():
            if k in tab:
                errs.append('정답표 중복 %s' % (k,))
            tab[k] = v
        for k, v in e.items():
            if k in expl:
                errs.append('해설 중복 %s' % (k,))
            expl[k] = v

    for q in qs:
        k = q['key'] + (q['num'],)
        t, e = tab.get(k), expl.get(k)
        if t is None:
            errs.append('%s 정답표 누락' % (k,))
            continue
        if e is None:
            errs.append('%s 해설 누락' % (k,))
            continue
        if t != e['mark']:
            errs.append('%s 정답표≠해설(%s/%s)' % (k, t, e['mark']))
        if norm(q['stem']) != norm(e['qtext']):
            errs.append('%s 발문≠해설 발문\n   문제: %s\n   해설: %s' % (k, q['stem'], e['qtext']))
        if not e['body']:
            errs.append('%s 해설 본문 없음' % (k,))
        if q['ox'] and t not in (0, 1):
            errs.append('%s OX 인데 정답 %s' % (k, t))
    known = {q['key'] + (q['num'],) for q in qs}
    for name, d in (('정답표', tab), ('해설', expl)):
        extra = set(d) - known
        if extra:
            errs.append('%s에만 있는 항목 %d개 %s' % (name, len(extra), sorted(extra)[:4]))

    if errs:
        print('\n'.join(' ✗ ' + str(e) for e in errs[:40]))
        print('실패 %d건' % len(errs))
        sys.exit(1)

    qs.sort(key=lambda q: (0 if q['key'][0] == 'm' else 1,
                           q['key'][1] if q['key'][0] == 'm' else q['key'][1] * 10 + q['key'][2],
                           q['num']))

    rounds = [
        {'id': 's1', 'name': '모의 1회', 'sub': '40문항 · 60분'},
        {'id': 's2', 'name': '모의 2회', 'sub': '40문항 · 60분'},
    ]
    for ch in (1, 2, 3, 4):
        for rn in (1, 2):
            rounds.append({'id': 'c%dr%d' % (ch, rn), 'name': '%d장 %d회' % (ch, rn),
                           'sub': '%s · 10문항' % CHAP_NAME[ch]})

    questions = []
    for q in qs:
        k = q['key'] + (q['num'],)
        rid = 's%d' % q['key'][1] if q['key'][0] == 'm' else 'c%dr%d' % q['key'][1:]
        questions.append({
            'id': 'hack-%s-%02d' % (rid, q['num']),
            'round': rid,
            'area': MOCK_AREA[k] if q['key'][0] == 'm' else '제%d장' % q['key'][1],
            'type': 'ox' if q['ox'] else 'choice',
            'stem': q['stem'],
            'opts': q['opts'],
            'ans': tab[k],
            'exp': expl[k]['body'],
        })

    data = {
        'id': 'hack',
        'exam': {'items': 40, 'minutes': 60, 'pass': 70, 'perItem': 2.5,
                 'passText': '100점 만점 70점 이상'},
        'rounds': rounds,
        'questions': questions,
    }
    out = HERE / 'hark_q.json'
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    print('tools/hark_q.json — %d문항 · %d세트 · %d bytes' %
          (len(questions), len(rounds), out.stat().st_size))
    for r in rounds:
        n = sum(1 for q in questions if q['round'] == r['id'])
        print('   %-6s %-8s %2d문항' % (r['id'], r['name'], n))
    print('   O/X %d · 4지선다 %d' % (sum(1 for q in questions if q['type'] == 'ox'),
                                     sum(1 for q in questions if q['type'] == 'choice')))


if __name__ == '__main__':
    main()
