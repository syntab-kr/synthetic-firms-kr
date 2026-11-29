# -*- coding: utf-8 -*-
"""10단계: 대표자 성별·연령대를 모든 가상 기업(제조업 611,107곳)에 붙임.
지금 판의 두 열(대표자성별_2024·대표자연령대_2024, 중소기업실태조사로 6만 7천 곳에만, 시도 차이 없음)은 그대로 두고 새 열을 더함.
방법과 잣대는 남긴 표(아래 「남김」)의 값을 받기 전에 이 파일에 적어 둠. 어느 표를 어떻게 쓸지와 문턱 숫자는 만든 사람의 판단.

표마다 역할은 하나: 맞춤(그 표에 맞춤) / 빌림(차이만 빌려 입힘, 검증 없음) / 남김(맞추지 않고 검증에만) / 보고(통과 기준 없이 차이만 적음)
  성별  맞춤  중소기업기본통계 2024 여성경영인 기업수, 제조업: A011 시도 × 규모, A019 중분류 × 규모, A013 종사자규모 × 규모, A012 조직형태 × 규모.
             비율(여성 기업 ÷ 전체 기업, 분모는 같은 통계의 A001·A003·A002)을 가상 기업의 그 칸 수에 곱해 목표로 삼음.
        남김  전국사업체조사 2024 「시도·산업·대표자성별 사업체수」 F05(H1), 기본통계 「시도별 여성경영인 종사자수」 B011(H2).
  연령  맞춤  기본통계 A005 대표자연령별 기업수, 제조업 × 규모(소상공인·소기업(소상공인 제외)·중기업). 「연령 미상」(제조업 0.9%)은 빼고 나눔.
             중소기업 외는 표에 없어 중기업의 비율을 씀(가정).
        빌림  전국사업체조사 F07 「시도·산업·대표자연령대별 사업체수」: 시도별·중분류별로 전국과 다른 정도만 빌림(가상 기업 수로 가운데를 맞춤).
             사업체 단위라 수준은 쓰지 않음. **시도·업종별 연령 차이는 검증하지 않은 것**으로 적음.
        보고  기본통계 B005 대표자연령별 종사자수(H3), 기업생멸행정통계 산업별 대표자 성·연령별 기업수(H4: 성별 × 연령 짝).
  참고  중소기업실태조사 2024 경영자 성별·연령(이미 본 표. 잣대 아님, 연령 구간이 달라 60대 이상은 합쳐 견줌).

규모 네 칸: 소상공인 / 소상공인 제외 / 중기업 / 중소기업 외. 가려져 합친 칸의 기업은 맞출 때만 이렇게 나눔(가정):
  소기업(합침) -> 종사자 10명 미만이면 소상공인, 아니면 소상공인 제외(제조업 소상공인 기준). 중기업 이상(합침) -> 300명 이상이면 중소기업 외, 아니면 중기업.
표의 가려진 칸(*)은 그 칸을 맞추지 않음. 산업 「미상」 기업은 중분류 칸을 맞추지 않음.

입히는 법: 기업을 (시도, 중분류, 규모, 종사자규모, 조직형태) 묶음으로 나누고, 표마다 칸별 값(로짓·로그)을 더한 확률을 반복해 고침(레이킹).
  성별: P(여) = σ(기본 + 시도·규모 값 + 중분류·규모 값 + 종사자규모·규모 값 + 조직형태·규모 값). 연령: 다섯 구간 각각 같은 꼴(소프트맥스).
  한 묶음 안에서는 종사자 수·매출액과 무관하게 뽑음. **성별과 연령은 엮은 표가 없어 서로 무관하게 뽑음(무관하게 뽑은 짝).**

잣대(남긴 표로, 미리 정함)
  H1(성별, F05): 시도 × 중분류 칸에서 「지역 차이」 = 그 칸의 여성 비율 − 같은 중분류의 전국 여성 비율.
     칸 오차 = |가상의 지역 차이 − F05의 지역 차이|, 시도마다 가상 기업 수로 가중 평균. 칸은 F05 사업체 30곳 이상이고 가상 기업 30곳 이상인 곳만.
     비교 판 B0 = 시도 표(A011)를 맞추지 않은 판. 통과: 시도 17곳 중 13곳 이상에서 본판 오차 < B0 오차이고, 17곳 평균도 본판이 작음.
     판정 불가: F05 지역 차이의 크기(가중 평균 |F05 지역 차이|)의 17곳 평균이 1.0%p 미만, 또는 가려낼 힘(본판과 B0의 지역 차이의 차, 같은 가중 평균의 17곳 평균)이 0.3%p 미만.
  H2(성별, B011 ÷ B001): 시도마다 「여성 대표 기업의 종사자 비중」 = 여성 대표 기업 종사자 ÷ 전체 종사자(제조업 전체 기업).
     비교 판 B1 = 종사자규모 표(A013)를 맞추지 않은 판. 통과: 17곳 중 13곳 이상에서 |본판 − 표| < |B1 − 표|이고 평균도 작음.
     판정 불가: 가려낼 힘(17곳 평균 |본판 − B1|)이 0.3%p 미만.
  떨어지면: 그 판은 공개판 교체 후보에서 빼고, 어긋난 칸을 결과에 적음. 같은 재료로 방법을 다듬어 다시 재지 않음(9단계 교훈).
  H3(보고): 규모별로 대표자 연령대별 종사자 비중, 가상 대 B005. 한 칸이라도 3%p 넘게 다르면 「나이와 기업 크기의 관계가 덜 담김」 한계로 적음.
  H4(보고): 제조업 연령대별 여성 비율, 가상(무관하게 뽑음) 대 기업생멸. 무관하게 뽑은 대가를 적음.

28단계(2026-11-29, 전문·과학·기술 서비스업 M, SYNTH_SECTOR=M. F05·B011·B005의 M 줄을 받기 전에 적어 커밋함):
  제조업과 같은 맞춤·빌림·잣대(H1·H2 통과 기준, 판정 불가 기준, H3 보고, H4 안 함)를 그대로 씀. 다른 것은 표의 업종 줄뿐:
  기본통계는 업종 151427M, 중분류 70~73(A019는 전 업종 파일에 있음), 전국사업체조사는 M70~M73. 제조업만 받아 둔 표는 _M 파일로 받음.
  소상공인 문턱은 5명 미만(M 뼈대에는 「소기업(합침)」이 없어 쓰이지 않음). 결과 파일 이름 끝에 _M.
  떨어지면: 제조업과 같이 그 판은 공개판 교체 후보에서 빼고 결과에 적음. 방법을 다듬어 다시 재지 않음.

실행: python make_firms6.py fit    맞춤·빌림 표로 본판·비교 판을 만들고 가려낼 힘을 계산(남긴 표는 읽지 않음)
      python make_firms6.py judge  남긴 표를 받은 뒤 H1~H4와 참고 대조
"""
import collections, csv, io, json, math, os, random, sys
import make_firms as m
import validate2 as v
import all_regions as a

SEED6 = m.SEED + 6
S4 = ["소상공인", "소상공인제외", "중기업", "중소기업외"]
AGES = ["30세 미만", "30대", "40대", "50대", "60세 이상"]
F07_AGE = {"29세 이하": 0, "30~39세": 1, "40~49세": 2, "50~59세": 3, "60세 이상": 4}
A005_AGE = {"30대 미만": 0, "30대": 1, "40대": 2, "50대": 3, "60대 이상": 4}
GROUP = {"소상공인": "소상공인", "소상공인 제외": "소상공인제외", "소기업(소상공인 제외)": "소상공인제외", "소기업(소상공인제외)": "소상공인제외",
         "중기업": "중기업", "중소기업 외": "중소기업외"}
# 28단계: 업종 설정(기본 제조업 그대로). SYNTH_SECTOR=M 이면 전문·과학·기술 서비스업: 표의 업종 번호, 중분류 범위, 파일 이름 끝 _M,
#   소상공인 문턱 5명 미만(소상공인기본법: 광업·제조업·건설업·운수업은 10명 미만, 그 밖은 5명 미만).
SECTOR = os.environ.get("SYNTH_SECTOR", "C")
IND_ID, MID_LO, MID_HI, MICRO_MAX, SUF, PREFIX = {"C": ("151427C", 10, 34, 10, "", "가상기업_제조업_2024"),
                                                  "M": ("151427M", 70, 73, 5, "_M", "가상기업_전문과학및기술서비스업_2024")}[SECTOR]
IN, OUT = PREFIX + "_성향.csv", PREFIX + "_대표자.csv"
TAG = ""


def load_any(name):
    """제조업만 받아 둔 표는 M일 때 이름 끝에 _M인 파일을 읽음. 전 업종이 든 표(A002·A003·A019 등)는 그대로."""
    if SUF and os.path.exists(os.path.join(v.RAW, name + SUF + ".json")):
        return v.load(name + SUF)
    return v.load(name)


def br11(table):
    if SECTOR == "C":
        return a.br11(table)
    import sector as sc
    return sc.br11(table, "M", {"70": 1, "71": 1, "72": 1, "73": 1})   # 다른 뼈대 위에서 돌릴 때(14단계): python make_firms6.py fit 조직형태 -> 입력 _조직형태.csv, 결과 이름 끝에 _조직형태
if len(sys.argv) > 2:
    TAG = "_" + sys.argv[2]
    IN, OUT = PREFIX + "%s.csv" % TAG, PREFIX + "%s_대표자.csv" % TAG
MIN_CELL, PASS_N, NO_DIFF, NO_POWER = 30, 13, 1.0, 0.3


def size4(f):
    k, e = f["기업규모"], f["종사자수"]
    if k == m.SMALL_ALL:
        return "소상공인" if e < MICRO_MAX else "소상공인제외"
    if k == m.MID_UP:
        return "중소기업외" if e >= 300 else "중기업"
    return {m.MICRO: "소상공인", m.SMALL: "소상공인제외", m.MID: "중기업", m.OUT: "중소기업외"}[k]


def nested(name, tbl):
    """계층 분류 표(규모 아래에 구간·조직형태·연령) -> {(규모 네 칸, 아래 칸 이름): 값}. 제조업 줄만. '*'는 None."""
    meta = json.load(io.open(os.path.join(v.RAW, "meta_%s.json" % tbl), encoding="utf-8"))
    items = {i["id"]: i for o in meta["objs"] if o["name"] == "기업규모별" or "연령" in o["name"] or "조직" in o["name"] for i in o["items"]}
    out = {}
    for r in load_any(name):
        if r["C1"] != IND_ID:
            continue
        it = items[r["C2"]]
        if not it.get("up"):
            continue
        g = GROUP.get(items[it["up"]]["name"].strip())
        if g:
            out[(g, r["C2_NM"].strip())] = None if r["DT"] == "*" else float(r["DT"])
    return out


def flat(name, dim):
    """A011·A019 -> {(시도 또는 중분류 코드, 규모 네 칸): 여성 기업 수}."""
    out = {}
    for r in load_any(name):
        d = {r["C%d_OBJ_NM" % i]: r["C%d_NM" % i] for i in (1, 2, 3) if "C%d_OBJ_NM" % i in r}
        size = GROUP.get(d["기업규모별"].strip(), "전체기업" if d["기업규모별"].strip() == "전체기업" else None)
        if dim == "시도":
            if r["C1"] != IND_ID or not size or d["지역별"].strip() == "전국":
                continue
            key = a.short(d["지역별"])
        else:
            ind = d["산업별(11차)중분류별"]
            if not (ind[:2].isdigit() and MID_LO <= int(ind[:2]) <= MID_HI) or not size:
                continue
            key = ind[:2]
        out[(key, size)] = None if r["DT"] == "*" else float(r["DT"])
    return out


def shares(num, den):
    return {k: x / den[k] for k, x in num.items() if x is not None and den.get(k) and 0 <= x <= den[k]}


def gender_targets():
    N = br11("A001")
    den_s = {(s, g): N[s]["C"].get(a.COLS[{"소상공인제외": "소상공인 제외", "중소기업외": "중소기업 외"}.get(g, g)])
             for s in N if s != "전국" for g in S4}
    den_i = {(i, g): N["전국"][i].get(a.COLS[{"소상공인제외": "소상공인 제외", "중소기업외": "중소기업 외"}.get(g, g)])
             for i in N["전국"] if i != "C" for g in S4}
    den_e = {(g, b): x for (g, b), x in nested("BR11_A003", "DT_BR11_A003").items()}
    den_o = {(g, b): x for (g, b), x in nested("BR11_A002", "DT_BR11_A002").items()}
    fe = {(b, g): x for (g, b), x in nested("BR11_A013", "DT_BR11_A013").items()}
    fo = {(b, g): x for (g, b), x in nested("BR11_A012", "DT_BR11_A012").items() if b != "소계"}
    return {"시도": shares(flat("BR11_A011", "시도"), den_s), "중분류": shares(flat("BR11_A019", "중분류"), den_i),
            "종사자규모": shares(fe, {(b, g): x for (g, b), x in den_e.items()}),
            "조직형태": shares(fo, {(b, g): x for (g, b), x in den_o.items()})}


def age_tables(groups):
    """A005(맞춤) -> 규모별 다섯 구간 비율, F07(빌림) -> 시도별·중분류별 목표 비율. groups: {묶음: 기업 수}."""
    raw = nested("BR11_A005", "DT_BR11_A005")
    by_g, unknown = {}, {}
    for g in S4[:3]:
        vec = [0.0] * 5
        for (gg, b), x in raw.items():
            if gg == g and b in A005_AGE:
                vec[A005_AGE[b]] += x or 0.0
        unknown[g] = raw.get((g, "연령 미상"))
        by_g[g] = v.share(vec)
    by_g["중소기업외"] = by_g["중기업"]   # 표에 없음(가정)
    f07_s, f07_i, f07_n = collections.defaultdict(lambda: [0.0] * 5), collections.defaultdict(lambda: [0.0] * 5), [0.0] * 5
    for r in load_any("SB_F07"):
        if r["C3_NM"] not in F07_AGE:
            continue
        x = v.num(r["DT"]) or 0.0
        if r["C1"] == "00":
            f07_i[r["C2"][1:]][F07_AGE[r["C3_NM"]]] += x
            f07_n[F07_AGE[r["C3_NM"]]] += x
        else:
            f07_s[a.short(r["C1_NM"])][F07_AGE[r["C3_NM"]]] += x
    n_g, n_s, n_i = collections.Counter(), collections.Counter(), collections.Counter()
    for k, n in groups.items():
        n_g[k[2]] += n
        n_s[k[0]] += n
        n_i[k[1]] += n
    N = sum(groups.values())
    r = [sum(n_g[g] * by_g[g][q] for g in S4) / N for q in range(5)]       # 맞춤 표가 말하는 가상 기업 전체의 비율
    fn = v.share(f07_n)

    def borrow(f07, n_by):
        keys = [k for k in n_by if k in f07 and sum(f07[k]) > 0]
        d = {k: [x - y for x, y in zip(v.share(f07[k]), fn)] for k in keys}
        w = sum(n_by[k] for k in keys)
        mid = [sum(n_by[k] * d[k][q] for k in keys) / w for q in range(5)]   # 가상 기업 수로 가운데를 맞춤
        return {k: v.share([max(r[q] + d[k][q] - mid[q], 0.001) for q in range(5)]) for k in keys}
    return by_g, borrow(f07_s, n_s), borrow(f07_i, n_i), {"연령 미상_[규모별 기업 수]": unknown, "F07 제조업 전국 비율": [round(100 * x, 1) for x in fn],
                                                         "A005가 말하는 가상 기업 전체 비율": [round(100 * x, 1) for x in r]}


def sig(x):
    return 1 / (1 + math.exp(-x))


def lg(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def rake_binary(groups, margins, base, rounds=300):
    """groups {묶음: 기업 수}, margins [(묶음 -> 칸, {칸: 목표 비율})]. -> ({묶음: P}, 칸별 최대 차 %p)."""
    th = [collections.defaultdict(float) for _ in margins]
    cell = [{k: fn(k) for k in groups} for fn, _ in margins]
    p = {}
    for _ in range(rounds):
        for mi, (fn, tgt) in enumerate(margins):
            p = {k: sig(base + sum(th[j][cell[j][k]] for j in range(len(margins)))) for k in groups}
            E, n = collections.defaultdict(float), collections.defaultdict(float)
            for k, c in groups.items():
                if cell[mi][k] in tgt:
                    E[cell[mi][k]] += c * p[k]
                    n[cell[mi][k]] += c
            for c in E:
                th[mi][c] += lg(tgt[c]) - lg(E[c] / n[c])
    p = {k: sig(base + sum(th[j][cell[j][k]] for j in range(len(margins)))) for k in groups}
    return p, miss_binary(groups, margins, p, cell)


def miss_binary(groups, margins, p, cell):
    worst = 0.0
    for mi, (_, tgt) in enumerate(margins):
        E, n = collections.defaultdict(float), collections.defaultdict(float)
        for k, c in groups.items():
            if cell[mi][k] in tgt:
                E[cell[mi][k]] += c * p[k]
                n[cell[mi][k]] += c
        worst = max([worst] + [abs(E[c] / n[c] - tgt[c]) * 100 for c in E])
    return round(worst, 3)


def rake_multi(groups, margins, base, rounds=300):
    """다섯 구간 판. margins [(묶음 -> 칸, {칸: [비율 5]})]. -> ({묶음: [P 5]}, 칸별 최대 차 %p)."""
    K = len(base)
    th = [collections.defaultdict(lambda: [0.0] * K) for _ in margins]
    cell = [{k: fn(k) for k in groups} for fn, _ in margins]

    def probs():
        out = {}
        for k in groups:
            z = [math.log(base[q]) + sum(th[j][cell[j][k]][q] for j in range(len(margins))) for q in range(K)]
            mx = max(z)
            e = [math.exp(x - mx) for x in z]
            out[k] = [x / sum(e) for x in e]
        return out
    for _ in range(rounds):
        for mi, (fn, tgt) in enumerate(margins):
            p = probs()
            E = collections.defaultdict(lambda: [0.0] * K)
            for k, c in groups.items():
                if cell[mi][k] in tgt:
                    for q in range(K):
                        E[cell[mi][k]][q] += c * p[k][q]
            for c, e in E.items():
                s = sum(e)
                for q in range(K):
                    th[mi][c][q] += math.log(max(tgt[c][q], 1e-6)) - math.log(max(e[q] / s, 1e-9))
    p = probs()
    worst = 0.0
    for mi, (_, tgt) in enumerate(margins):
        E = collections.defaultdict(lambda: [0.0] * K)
        for k, c in groups.items():
            if cell[mi][k] in tgt:
                for q in range(K):
                    E[cell[mi][k]][q] += c * p[k][q]
        worst = max([worst] + [abs(e[q] / sum(e) - tgt[c][q]) * 100 for c, e in E.items() for q in range(K)])
    return p, round(worst, 3)


def selftest():
    """지어낸 묶음 넷과 칸 둘씩에서 두 레이킹이 목표를 지키는지 봄."""
    G = {("a", "x"): 100, ("a", "y"): 50, ("b", "x"): 30, ("b", "y"): 120}
    mg = [(lambda k: k[0], {"a": 0.3, "b": 0.1}), (lambda k: k[1], {"x": 0.25, "y": 27.5 / 170})]   # 두 칸의 합이 같게(전체 60곳)
    p, miss = rake_binary(G, mg, lg(0.2))
    assert miss < 0.01, miss
    mg2 = [(lambda k: k[0], {"a": [0.5, 0.5], "b": [0.2, 0.8]}), (lambda k: k[1], {"x": [0.4, 0.6], "y": [53 / 170, 117 / 170]})]   # 두 칸의 합이 같게
    p2, miss2 = rake_multi(G, mg2, [0.5, 0.5])
    assert miss2 < 0.01, miss2
    assert abs(sum(p2[("a", "x")]) - 1) < 1e-9


def load_firms(name=IN):
    with io.open(os.path.join(m.HERE, name), encoding="utf-8-sig") as fp:
        firms = list(csv.DictReader(fp))
    for f in firms:
        f["종사자수"], f["매출액_백만원"] = int(f["종사자수"]), int(f["매출액_백만원"])
        f["_key"] = (f["시도"], f["산업중분류"], size4(f), f["종사자규모"], f["조직형태"])
    return firms


def gender_margins(T, drop=None):
    spec = {"시도": lambda k: (k[0], k[2]), "중분류": lambda k: (k[1], k[2]),
            "종사자규모": lambda k: (k[3], k[2]), "조직형태": lambda k: (k[4], k[2])}
    return [(spec[name], T[name]) for name in spec if name != drop]


def region_diff(groups, p, n_min=MIN_CELL, keep=None):
    """시도 × 중분류 칸의 지역 차이(여성 비율 − 그 중분류의 전국 비율), %p. -> {(시도, 중분류): (차이, 가상 기업 수)}."""
    E, n, Ei, ni = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    for k, c in groups.items():
        E[(k[0], k[1])] += c * p[k]
        n[(k[0], k[1])] += c
        Ei[k[1]] += c * p[k]
        ni[k[1]] += c
    return {c: (100 * (E[c] / n[c] - Ei[c[1]] / ni[c[1]]), n[c]) for c in n if n[c] >= n_min and (keep is None or c in keep)}


def by_region(diffs, fn):
    acc = collections.defaultdict(lambda: [0.0, 0.0])
    for (s, i), (d, w) in diffs.items():
        acc[s][0] += w * fn((s, i), d)
        acc[s][1] += w
    return {s: x / w for s, (x, w) in acc.items()}


def emp_share(firms, p):
    """시도마다 여성 대표 기업의 종사자 비중(%)."""
    E, T = collections.Counter(), collections.Counter()
    for f in firms:
        E[f["시도"]] += f["종사자수"] * p[f["_key"]]
        T[f["시도"]] += f["종사자수"]
    return {s: 100 * E[s] / T[s] for s in T}


def fit():
    selftest()
    firms = load_firms()
    groups = collections.Counter(f["_key"] for f in firms)
    T = gender_targets()
    base = lg(0.24)
    main_p, miss = rake_binary(groups, gender_margins(T), base)
    b0, miss0 = rake_binary(groups, gender_margins(T, "시도"), base)
    b1, miss1 = rake_binary(groups, gender_margins(T, "종사자규모"), base)
    by_g, t_s, t_i, age_note = age_tables(groups)
    age_p, miss_age = rake_multi(groups, [(lambda k: k[2], by_g), (lambda k: k[0], t_s), (lambda k: k[1], t_i)],
                                 by_g["소상공인"])
    # 가려낼 힘(남긴 표 없이): H1은 본판과 B0의 지역 차이의 차, H2는 본판과 B1의 종사자 비중의 차
    dm, d0 = region_diff(groups, main_p), region_diff(groups, b0)
    pw1 = by_region({c: (abs(dm[c][0] - d0[c][0]), dm[c][1]) for c in dm if c in d0}, lambda c, d: d)
    em, e1 = emp_share(firms, main_p), emp_share(firms, b1)
    rng = random.Random(SEED6)
    for f in firms:
        u1, u2 = rng.random(), rng.random()
        f["대표자성별"] = "여" if u1 < main_p[f["_key"]] else "남"
        f["대표자연령대"] = AGES[m.pick(m.cum(age_p[f["_key"]]), u2)]
    cnt = lambda col, val, fn: {k: round(100 * sum(1 for f in firms if fn(f) == k and f[col] == val) / max(1, sum(1 for f in firms if fn(f) == k)), 1)
                                for k in sorted({fn(f) for f in firms})}
    check = {
        "기업 수": len(firms), "묶음 수": len(groups),
        "성별 맞춤 칸 수": {k: len(x) for k, x in T.items()},
        "성별 맞춘 뒤 칸별 최대 차(%p)_[본판, B0, B1]": [miss, miss0, miss1],
        "연령 맞춘 뒤 칸별 최대 차(%p)": miss_age, "연령 표 메모": age_note,
        "여성 비율(뽑은 값)_규모별 %": cnt("대표자성별", "여", lambda f: size4(f)),
        "여성 비율(뽑은 값)_시도별 %": cnt("대표자성별", "여", lambda f: f["시도"]),
        "연령대(뽑은 값)_규모별 %": {g: [round(100 * sum(1 for f in firms if size4(f) == g and f["대표자연령대"] == q) / max(1, sum(1 for f in firms if size4(f) == g)), 1) for q in AGES] for g in S4},
        "가려낼 힘 H1(본판과 B0의 지역 차이의 차, %p)_시도별": {s: round(x, 2) for s, x in sorted(pw1.items())},
        "가려낼 힘 H1_17곳 평균(%p)": round(sum(pw1.values()) / len(pw1), 2),
        "가려낼 힘 H2(본판과 B1의 여성 대표 기업 종사자 비중의 차, %p)_17곳 평균": round(sum(abs(em[s] - e1[s]) for s in em) / len(em), 2),
        "여성 대표 기업 종사자 비중(기대값, %)_[본판, B1]": {s: [round(em[s], 2), round(e1[s], 2)] for s in sorted(em)},
    }
    io.open(os.path.join(m.HERE, "만든결과6_대표자_맞춤%s.json" % (TAG + SUF)), "w", encoding="utf-8").write(json.dumps(check, ensure_ascii=False, indent=1))
    keep = {"main": main_p, "b0": b0, "b1": b1, "age": age_p}
    io.open(os.path.join(m.HERE, "만든결과6_확률%s.json" % (TAG + SUF)), "w", encoding="utf-8").write(
        json.dumps({n: [[list(k), x] for k, x in p.items()] for n, p in keep.items()}, ensure_ascii=False))
    cols = [c for c in firms[0] if c != "_key"]
    with io.open(os.path.join(m.HERE, OUT), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(firms)
    print("ok", len(firms), len(groups), miss, miss0, miss1, miss_age)


def load_p():
    raw = json.load(io.open(os.path.join(m.HERE, "만든결과6_확률%s.json" % (TAG + SUF)), encoding="utf-8"))
    return {n: {tuple(k): x for k, x in rows} for n, rows in raw.items()}


def f05_cells():
    """F05(남김) -> {(시도 또는 '전국', 중분류): [남, 여]} 사업체 수."""
    out = collections.defaultdict(lambda: [0.0, 0.0])
    for r in load_any("SB_F05"):
        if r["C3_NM"].strip() in ("남자", "여자"):
            s = "전국" if r["C1"] == "00" else a.short(r["C1_NM"])
            out[(s, r["C2"][1:])][r["C3_NM"].strip() == "여자"] += v.num(r["DT"]) or 0.0
    return out


def verdict(wins, mean_m, mean_b, size, power, size_min):
    if size < size_min or power < NO_POWER:
        return "판정 불가"
    return "통과" if wins >= PASS_N and mean_m < mean_b else "통과 못 함"


def judge():
    firms = load_firms(OUT)   # 뽑은 새 열이 든 파일(묶음과 확률은 같음)
    groups = collections.Counter(f["_key"] for f in firms)
    P = load_p()
    avg = lambda d: sum(d.values()) / len(d)
    # H1
    F = f05_cells()
    keep = {c for c, (mm, ff) in F.items() if c[0] != "전국" and mm + ff >= MIN_CELL}
    share = lambda c: F[c][1] / sum(F[c])
    df = {c: 100 * (share(c) - share(("전국", c[1]))) for c in keep if sum(F[("전국", c[1])])}
    dm, d0 = region_diff(groups, P["main"], keep=set(df)), region_diff(groups, P["b0"], keep=set(df))
    err_m = by_region(dm, lambda c, d: abs(d - df[c]))
    err_0 = by_region(d0, lambda c, d: abs(d - df[c]))
    size = by_region(dm, lambda c, d: abs(df[c]))
    power = by_region({c: (abs(dm[c][0] - d0[c][0]), dm[c][1]) for c in dm if c in d0}, lambda c, d: d)
    wins1 = sum(err_m[s] < err_0[s] for s in err_m)
    h1 = {"판정": verdict(wins1, avg(err_m), avg(err_0), avg(size), avg(power), NO_DIFF),
          "본판이 더 가까운 시도 수(17곳 중)": wins1, "오차 17곳 평균(%p)_[본판, B0]": [round(avg(err_m), 2), round(avg(err_0), 2)],
          "F05 지역 차이의 크기 17곳 평균(%p)": round(avg(size), 2), "가려낼 힘 17곳 평균(%p)": round(avg(power), 2),
          "쓴 칸 수": len(dm), "시도별_[본판 오차, B0 오차, F05 지역 차이 크기]": {s: [round(err_m[s], 2), round(err_0[s], 2), round(size[s], 2)] for s in sorted(err_m)}}
    # H2
    N_e = br11("B001")
    fe = flat("BR11_B011", "시도")
    tab = {s: 100 * fe[(s, "전체기업")] / N_e[s]["C"]["전체기업"] for s in N_e if s != "전국" and fe.get((s, "전체기업")) and N_e[s]["C"].get("전체기업")}
    em, e1 = emp_share(firms, P["main"]), emp_share(firms, P["b1"])
    wins2 = sum(abs(em[s] - tab[s]) < abs(e1[s] - tab[s]) for s in tab)
    err2m, err2b = {s: abs(em[s] - tab[s]) for s in tab}, {s: abs(e1[s] - tab[s]) for s in tab}
    h2 = {"판정": verdict(wins2, avg(err2m), avg(err2b), 1.0, avg({s: abs(em[s] - e1[s]) for s in tab}), 0.0),
          "본판이 더 가까운 시도 수": wins2, "시도 수": len(tab), "차 평균(%p)_[본판, B1]": [round(avg(err2m), 2), round(avg(err2b), 2)],
          "시도별_[본판, B1, 표](%)": {s: [round(em[s], 2), round(e1[s], 2), round(tab[s], 2)] for s in sorted(tab)}}
    # H3
    raw = nested("BR11_B005", "DT_BR11_B005")
    h3 = {}
    for g in S4[:3]:
        tv = [0.0] * 5
        for (gg, b), x in raw.items():
            if gg == g and b in A005_AGE:
                tv[A005_AGE[b]] += x or 0.0
        sv = [sum(f["종사자수"] * P["age"][f["_key"]][q] for f in firms if size4(f) == g) for q in range(5)]
        t, s_ = v.share(tv), v.share(sv)
        h3[g] = {"가상%": [round(100 * x, 1) for x in s_], "표%": [round(100 * x, 1) for x in t],
                 "가장 큰 차(%p)": round(max(abs(x - y) for x, y in zip(s_, t)) * 100, 1)}
    # H4(보고)는 하지 못함: 받기 전에 메타를 보니 기업생멸행정통계 「산업별 대표자 성·연령별 기업수」(DT_1BD1104)는
    # 한 분류 안에 계·남자·여자·연령대를 늘어놓은 표라 성별 × 연령 칸이 없음(값을 받기 전에 확인하고 고침).
    h4 = "하지 못함: 기업생멸 표가 성별과 연령을 따로만 줌(엮은 칸 없음)"
    # 참고: 중소기업실태조사(이미 본 표) 대 새 열, 실태조사 대상 기업만
    import make_firms4 as f4
    t_sme = [f for f in firms if f["기업규모"] in f4.SIZE_SME]
    ref = {}
    for col, fname, answers, labels in (("대표자성별", "SME_경영자성별", f4.EXTRA[6][2], ["남", "여"]),
                                        ("대표자연령대", "SME_경영자연령", f4.EXTRA[5][2], AGES)):
        def pick(d, answers=answers):
            return [d[next(k for k in d if k.endswith(suf))] for _, suf in answers]
        _, p_s, p_all = f4.sme_table(fname, pick)
        merge = (lambda x: [x[0], x[1], x[2], x[3], x[4] + x[5]]) if col == "대표자연령대" else (lambda x: x)
        got = [round(100 * sum(f[col] == lab for f in t_sme) / len(t_sme), 1) for lab in labels]
        ref[col] = {"새 열(실태조사 대상 기업)%": got, "실태조사 표 제조업%": [round(100 * x, 1) for x in v.share(merge(p_all))]}
    out = {"H1 성별 지역 차이(F05)": h1, "H2 여성 대표 기업 종사자 비중(B011)": h2, "H3 연령대별 종사자 비중(B005, 보고)": h3,
           "H4 연령대별 여성 비율(기업생멸, 보고)": h4, "참고 중소기업실태조사": ref}
    io.open(os.path.join(m.HERE, "검증10_대표자%s.json" % (TAG + SUF)), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok", h1["판정"], h2["판정"])


if __name__ == "__main__":
    {"fit": fit, "judge": judge}[sys.argv[1]]()
