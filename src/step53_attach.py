# 53단계: 1인 창조기업 실태조사(2025년 호, 2024-12-31 기준) 두 표를 본판 적용 후보에 붙인다.
# 규칙 R1~R12는 docs/방법과_검증.md 14-1(값을 받기 전에 적어 둠). 값을 본 뒤 바꾸지 않음.
# 쓰는 법(저장소 맨 위에서): python src/step53_attach.py data <결과 폴더>
import csv, gzip, hashlib, json, os, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# R1·R3: 업종 줄 둘, 응답 보기 칸만(사례수·평균 뺌). 보기 차례는 표 차례.
ROWS = {'mfg': 'A0302', 'scitech': 'A0306'}
TABLES = {
    '1인창조_첫매출기간_실험': ('A034', [('A14215B02', '3개월 미만'), ('A15', '3~6개월 미만'), ('A16', '6~9개월 미만'),
                                  ('A17', '9개월~1년 미만'), ('A18', '1년 이상')], 'A14215B01'),
    '1인창조_주요거래처_실험': ('A053', [('a2', '소비자(B2C)'), ('a3', '기업체(B2B)'), ('a4', '정부·공공(B2G)'), ('a5', '기타')], 'a1'),
}
MFG_OUT = {'12', '19', '24'}   # 1인 창조기업 업종에서 빠지는 제조 중분류(G2)
YOUNG = '1년 이하'             # R10
LONG = '1년 이상'

stop = []
dist, ncase = {}, {}
for col, (tbl, opts, case_code) in TABLES.items():
    rows = json.load(open(os.path.join(HERE, 'kosis_raw', f'값_1인창조_{tbl}.json'), encoding='utf-8'))
    for key, c1 in ROWS.items():
        got = {r['C2']: r['DT'] for r in rows if r['C1'] == c1}
        cells = [got.get(code) for code, _ in opts]
        if any(v is None or str(v).strip() in ('', '-', '*', 'x', 'X') for v in cells):   # R6
            stop.append(f'{col} {key}: 비공개·빈 칸'); continue
        vals = [float(v) for v in cells]
        tot = sum(vals)
        if not 99.0 <= tot <= 101.0:                                                    # R5
            stop.append(f'{col} {key}: 보기 합 {tot}'); continue
        case = float(got.get(case_code, 0))
        ncase[(col, key)] = case
        if case < 100:                                                                   # R7
            stop.append(f'{col} {key}: 사례수 {case} < 100'); continue
        dist[(col, key)] = {'labels': [l for _, l in opts], 'raw': vals, 'sum': tot, 'p': [v / tot for v in vals]}

def u01(fid, col):   # R8: 번호 + 열 이름의 해시
    h = hashlib.sha256(f'{fid}|{col}'.encode('utf-8')).digest()
    return int.from_bytes(h[:8], 'big') / 2 ** 64

def draw(p, labels, u):
    acc = 0.0
    for pi, lab in zip(p, labels):
        acc += pi
        if u < acc: return lab
    return [lab for pi, lab in zip(p, labels) if pi > 0][-1]   # 누적합이 1에 조금 못 미칠 때: 확률이 0인 보기는 주지 않음

report = {'멈춤': stop, '사례수': {f'{c}|{k}': v for (c, k), v in ncase.items()}, '분포': {}, '대상수': {}, '매출빈칸0': {}}
for key in ROWS:
    tally = defaultdict(Counter)   # (열, 묶음) -> 보기별 곳 수
    young_n = Counter()            # (열, 묶음) -> 그 안의 업력 1년 이하 곳 수
    n_target = Counter()
    zero_sales = 0
    src = os.path.join(SRC, f'{key}.csv')
    if not os.path.exists(src):   # 공개 저장소의 data/ 폴더(압축 파일 그대로)도 됨
        src = os.path.join(SRC, {'mfg': 'synthetic_firms_kr_mfg_2024_v2.csv.gz', 'scitech': 'synthetic_firms_kr_scitech_2024_v4.csv.gz'}[key])
    dst = os.path.join(OUT, f'{key}_1인창조_실험.csv')
    opener = gzip.open if src.endswith('.gz') else open
    with opener(src, 'rt', encoding='utf-8-sig', newline='') as fi, open(dst, 'w', encoding='utf-8-sig', newline='') as fo:
        w = csv.writer(fo, lineterminator='\n')
        w.writerow(['번호', '1인창조_적용후보', *TABLES])
        for r in csv.DictReader(fi):
            ind = r['산업중분류']
            in_scope = r['종사자수'] == '1' and (ind in {'70', '71', '72', '73'} if key == 'scitech'
                                                 else ind not in MFG_OUT)   # R2의 307,241곳 = 중분류 「미상」 12,045곳 포함
            if not in_scope:                                                             # R9
                w.writerow([r['번호'], '아니오', *[''] * len(TABLES)]); continue
            n_target['전체'] += 1; n_target[r['조직형태'] or '빈칸'] += 1
            if r['매출액_백만원'] in ('', '0'): zero_sales += 1
            young = r['업력'] == YOUNG
            out = []
            for col in TABLES:
                d = dist.get((col, key))
                if d is None: out.append(''); continue
                labels, p = d['labels'], d['p']
                if young and col == '1인창조_첫매출기간_실험':                            # R10
                    keep = [i for i, l in enumerate(labels) if l != LONG]
                    s = sum(p[i] for i in keep)
                    labels, p = [labels[i] for i in keep], [p[i] / s for i in keep]
                v = draw(p, labels, u01(r['번호'], col))
                out.append(v)
                org = r['조직형태'] or '빈칸'
                age = '업력1년이하' if young else '업력1년초과'
                for grp in ('전체', org, age, f'{org}·{age}'):
                    tally[(col, grp)][v] += 1
                    young_n[(col, grp)] += young
            w.writerow([r['번호'], '예', *out])
    report['대상수'][key] = dict(n_target)
    report['매출빈칸0'][key] = zero_sales

    # R12 검수
    for col in TABLES:
        d = dist.get((col, key))
        if d is None: continue
        tab = dict(zip(d['labels'], [x * 100 for x in d['p']]))
        r10 = col == '1인창조_첫매출기간_실험'
        young_tab = {l: (0 if l == LONG else tab[l] * 100 / (100 - tab[LONG])) for l in tab} if r10 else tab

        def expected(n, ny):   # 묶음의 기대 분포: 업력 1년 이하 몫은 R10 분포, 나머지는 표 그대로
            return {l: (tab[l] * (n - ny) + young_tab[l] * ny) / n for l in tab}
        res = {}
        for grp, cnt in tally.items():
            if grp[0] != col: continue
            g = grp[1]; n = sum(cnt.values())
            base = expected(n, young_n[grp])
            share = {l: cnt[l] / n * 100 for l in tab}
            res[g] = {'곳수': n, '업력1년이하': young_n[grp], '뽑은%': {l: round(share[l], 2) for l in tab},
                      '기대%': {l: round(base[l], 2) for l in tab},
                      '최대차%p': round(max(abs(share[l] - base[l]) for l in tab), 3)}
        all_n = sum(tally[(col, '전체')].values())
        exp_all = expected(all_n, young_n[(col, '전체')])
        res['R10몫_전체기대-표%p'] = {l: round(exp_all[l] - tab[l], 3) for l in tab}
        res['표%(합100으로맞춤)'] = {l: round(tab[l], 3) for l in tab}
        report['분포'][f'{col}|{key}'] = res

json.dump(report, open(os.path.join(OUT, '검수_53단계.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for f in sorted(os.listdir(OUT)):
    if f.endswith('.csv'):
        print(f, hashlib.sha256(open(os.path.join(OUT, f), 'rb').read()).hexdigest()[:16])

# 멈춤(R5~R7)이나 R12(전체 · 개인 · 법인 묶음, 칸마다 ±1.0%p) 밖이면 0이 아닌 종료 코드
bad = list(stop) + [f'{k} {g} {v["최대차%p"]}' for k, res in report['분포'].items()
                    for g, v in res.items() if g in ('전체', '개인기업', '법인기업') and v['최대차%p'] > 1.0]
if bad:
    print('멈춤 또는 R12 밖:', *bad, sep=' | ')
    sys.exit(1)
