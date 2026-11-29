# -*- coding: utf-8 -*-
"""4단계: 3단계 가상 기업(제조업 17개 시도)에 성향 세 가지를 붙임.
이 파일은 붙인 결과를 보기 전에 방법을 적어 커밋함. 어느 통계·어느 표를 쓸지는 만든 사람의 판단.

붙이는 대상(문턱) — 방법을 적어 둔 뒤 첫 자기검사를 보고 고침
  처음에는 두 통계 모두 「매출액 5억 원 초과 중소기업」(통계설명자료)으로 잡았음. 돌려 보니 그 조건의 가상 기업이 17만 곳인데
  실태조사 표의 업체수는 제조업 67,733곳(소기업 52,448, 중기업 15,285)이었음. 이 수는 중소기업기본통계 2024의
  「소기업(소상공인 제외) 51,595 + 중기업 16,106 = 67,701」과 맞음. 그래서 표의 수를 따름:
  - 중소기업실태조사(A·C): 기업규모가 「소기업(소상공인 제외)」 또는 「중기업」인 가상 기업. 매출 조건은 두지 않음.
    가려져 합친 「소기업(합침)」은 소상공인인지 알 수 없어 빈칸.
  - 중소기업경기전망조사(B): 2025년까지 모집단이 「매출액 5억 원 초과 중소기업(소상공인 포함)」이라고 설명자료에 적혀 있음
    (2026년부터 소상공인 제외). 그래서 중소기업 묶음(소상공인, 소기업(소상공인 제외), 소기업(합침), 중기업)이고 매출 5억 원 초과.
    이쪽은 표에 업체수가 없어 수로 확인하지 못함.
  나머지(중소기업 외, 가려져 합친 「중기업 이상」)는 모두 빈칸.

붙이는 것
A. 설비투자_2024 (함 / 안 함): 중소기업실태조사 2024 「설비투자 유무」. **계획이 아니라 그해에 실제로 했는지**임.
   다음 해 설비투자 계획은 한국산업은행 설비투자계획조사에 업종별·규모별 금액 합계로만 있어 한 기업의 답으로 붙일 수 없음.
B. 경기전망_2024 (매우나쁨 / 다소나쁨 / 동일 / 다소좋음 / 매우좋음): 중소기업경기전망조사 「경기전반 전망」 응답 비율.
   시점은 2024년 1~12월 열두 달의 평균(어느 한 달을 고르지 않음).
C. 채용계획인원_기대값 (명, 소수): 중소기업실태조사 2024 「직종별 채용 계획인원」. 표에 「계획이 있는 기업의 비율」이 없고
   인원 합계만 있어, 정수 답을 지어내지 않고 「그 칸의 종사자 한 명당 채용 계획 인원 × 이 기업의 종사자 수」를 적음.

입히는 법: 표는 「업종별」과 「규모(소기업·중기업)별」이 따로 있고 둘을 엇갈린 표는 없음. 그래서 3단계 가상 기업의
  업종 × 규모 기업 수(문턱 위)를 놓고, 업종별 비율과 규모별 대비가 함께 맞도록 반복 비례 맞춤으로 칸 비율을 정함.
  두 표의 전체 합이 조금 다르므로 규모별 값은 「소기업과 중기업의 대비」만 쓰고 수준은 업종별 표를 따름.
  경기전망은 조사가 소기업과 중기업을 섞은 비율(표에서 구함)로 칸 비율을 정함: 방법을 커밋한 뒤 첫 자기검사를 보고 고친 것.
  표에 없는 업종(담배, 업종 미상, 경기전망의 코크스)은 제조업 전체의 규모별 값을 씀.

한계(미리 적음)
- 「의사결정 모형」이 아니라 「칸별 비율 입힘」임. 한 칸 안에서 세 성향은 서로, 그리고 그 기업의 종사자 수·매출액과 무관하게 뽑힘
  (채용 계획만 종사자 수에 비례). 시도 차이는 없음(표가 전국뿐).
- 검증할 남긴 표가 없음. 확인하는 것은 「붙인 뒤 업종별·규모별 비율이 표와 같은가」(자기검사)뿐.
- 실태조사 대상 기업 수를 업종별로 표의 업체수와 견줌(대상을 제대로 잡았는지 보는 것. 가상 쪽 수는 기본통계에 맞춘 것이라 검증은 아님).

공개용 파일(② 결정): 큰 기업 묶음(중소기업 외, 「중기업 이상(합침)」) 줄은 종사자 수·매출액 값을 비우고 구간만 둠.
  기업이 3곳 미만인 칸의 줄은 구간·조직형태까지 비움(그 칸의 실제 기업과 한 줄씩 대응될 수 있어서).

실행: python make_firms4.py
"""
import csv, io, json, os, random
import make_firms as m
import make_firms2 as g
import make_firms3 as f3
import validate2 as v

SEED4 = m.SEED + 4
SME_IND = ["10", "11", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34"]
SBHI_IND = [c for c in SME_IND if c != "19"]
# 28단계: 업종 설정(기본은 제조업 그대로). SYNTH_SECTOR=M 이면 전문·과학·기술 서비스업의 표 줄을 씀.
#   실태조사: M 전체 a77, M 안의 소기업·중기업 a78·a79, 중분류 70~73 = a80~a83.
#   경기전망: 중분류 줄이 없어 M(c3206) 하나를 네 중분류에 같이 쓰고, 규모 대비는 비제조업 전체의 소기업·중기업(c11·c12),
#            조사가 소기업을 섞은 비율(lam)은 비제조업 전체(c)로 구함. 대상 문턱(매출 5억 원 초과)은 제조업과 같게 둠(가정).
SECTOR = os.environ.get("SYNTH_SECTOR", "C")
SME_ROWS = {code: "a%d" % (14 + i) for i, code in enumerate(SME_IND)}
SME_SIZE, SME_ALL = ("a12", "a13"), "a11"
SME_CHECK = {"a14": "식료품", "a29": "전자", "a37": "수리"}
SBHI_ROWS = {code: "b4%02d" % (i + 1) for i, code in enumerate(SBHI_IND)}
SBHI_SIZE, SBHI_ALL, SBHI_MIX = ("b31", "b32"), "b", "b"
SBHI_CHECK = {"15340a.b401": "식료품", "15340a.b415": "전자", "15340a.b423": "수리"}
MIX_SHOW = ("10", "25", "26", "29")
if SECTOR == "M":
    SME_IND = SBHI_IND = ["70", "71", "72", "73"]
    SME_ROWS = {"70": "a80", "71": "a81", "72": "a82", "73": "a83"}
    SME_SIZE, SME_ALL = ("a78", "a79"), "a77"
    SME_CHECK = {"a77": "전문 과학", "a80": "연구개발", "a83": "기타 전문"}
    SBHI_ROWS = dict.fromkeys(SBHI_IND, "c3206")
    SBHI_SIZE, SBHI_ALL, SBHI_MIX = ("c11", "c12"), "c3206", "c"
    SBHI_CHECK = {"15340a.c3206": "전문 과학", "15340a.c11": "소기업", "15340a.c12": "중기업"}
    MIX_SHOW = ("70", "71", "72", "73")
ANS = ["매우나쁨", "다소나쁨", "동일", "다소좋음", "매우좋음"]
SIZES = ["소기업", "중기업"]
SIZE_SME = {m.SMALL: 0, m.MID: 1}                                   # 실태조사(A·C)의 대상과 규모
SIZE_OUT = {m.MICRO: 0, m.SMALL: 0, m.SMALL_ALL: 0, m.MID: 1}       # 경기전망조사(B)의 대상(매출 5억 원 초과일 때)과 규모
# 더 붙이는 열(2026-11-28): 중소기업실태조사 2024의 응답 비율 표. 붙이는 대상과 방법은 설비투자 열과 같음
# (업종별 비율과 규모별 대비가 함께 맞는 칸 비율로 뽑음. 한 칸 안에서 열끼리, 그리고 기업의 크기와 무관함). 남긴 표가 없어 자기검사만 함.
# 해외진출 계획 표는 응답한 업체수가 달라(제조업 9,892곳) 누구에게 물은 것인지 알 수 없어 붙이지 않음.
EXTRA = [   # (열 이름, 표 파일, [(답, 항목 코드의 끝)])
    ("연구개발_2024", "SME_연구개발유무", [("함", "142T2514"), ("안 함", "T002")]),
    ("수출_2024", "SME_수출여부", [("내수", "a2"), ("직접수출", "a3"), ("간접수출", "a4"), ("직접·간접 병행", "a5")]),
    ("사업전환_최근3년", "SME_사업전환", [("완료", "a2"), ("진행 중", "a3"), ("계획 마련 중", "a4"), ("계획 없으나 의사 있음", "a5"), ("계획 없음", "a6")]),
    ("ESG경영_2024", "SME_ESG", [("적극 도입", "a2"), ("일부 도입", "a3"), ("알지만 미도입", "a4"), ("과거 도입 현재 미추진", "a5"), ("모름", "a6")]),
    ("주사업장보유_2024", "SME_사업장보유", [("자가", "142T2513"), ("임차", "142T2514"), ("자가·임차 병행", "142T2517")]),
    ("대표자연령대_2024", "SME_경영자연령", [("30세 미만", "b1"), ("30대", "b2"), ("40대", "b3"), ("50대", "b4"), ("60대", "b5"), ("70세 이상", "b6")]),
    ("대표자성별_2024", "SME_경영자성별", [("남", "1"), ("여", "2")]),
]
NEW = ["설비투자_2024", "경기전망_2024", "채용계획인원_기대값"] + [c for c, _, _ in EXTRA]
# 읽는 파일과 쓰는 파일 이름. 다른 판에 붙일 때는 main(names=...)로 바꿔 줌(make_firms5.py)
FILES = {"in": "가상기업_제조업_전국.csv", "full": "가상기업_제조업_전국_성향.csv", "public": "가상기업_제조업_전국_공개용.csv",
         "sample": "가상기업_공개용_보기300.csv", "check": "만든결과4_성향_자기검사.json", "check_public": "만든결과4_공개용_자기검사.json"}


def sme_table(name, pick):
    """중소기업실태조사 표 -> ({업종코드: 값}, [소기업 값, 중기업 값], 제조업 값). pick(그 줄의 {항목코드: 숫자}) -> 값."""
    by = {}
    for r in v.load(name):
        by.setdefault(r["C1"], {})[r["C2"]] = v.num(r["DT"]) or 0.0
        if r["C1"] in SME_CHECK:
            assert SME_CHECK[r["C1"]] in r["C1_NM"], r["C1_NM"]
        if r["C1"] in SME_SIZE:
            assert r["C1_NM"] == SIZES[SME_SIZE.index(r["C1"])]
    return ({code: pick(by[SME_ROWS[code]]) for code in SME_IND}, [pick(by[x]) for x in SME_SIZE], pick(by[SME_ALL]))


def sbhi_table():
    """경기전반 전망의 응답 비율(열두 달 평균) -> ({업종코드: [5]}, [소기업, 중기업], 제조업)."""
    acc, months = {}, set()
    for r in v.load("SBHI_경기전망_2024"):
        if r["ITM_NM"] in ANS:
            acc.setdefault(r["C1"], [0.0] * 5)[ANS.index(r["ITM_NM"])] += v.num(r["DT"]) or 0.0
            months.add(r["PRD_DE"])
            if r["C1"] in SBHI_CHECK:
                assert SBHI_CHECK[r["C1"]] in r["C1_NM"], r["C1_NM"]
    assert len(months) == 12
    sh = lambda code: v.share(acc["15340a." + code])
    return {code: sh(SBHI_ROWS[code]) for code in SBHI_IND}, [sh(x) for x in SBHI_SIZE], sh(SBHI_ALL), sh(SBHI_MIX)


def fit_shares(N, p_ind, p_size, rounds=300):
    """칸 기업 수 N[업종][규모]에 대해, 업종별 비율 p_ind[업종][답]과 규모별 대비 p_size[규모][답]가 함께 맞는 칸 비율.
    규모별 값은 수준을 업종별 합에 맞춰 다시 잡음(대비만 씀). (칸 비율, 규모별로 못 맞춘 최대 차 %p)"""
    inds, K = list(p_ind), len(p_size[0])
    X = {i: [[N[i][s] * p_ind[i][k] for k in range(K)] for s in (0, 1)] for i in inds}
    tot_k = [sum(sum(N[i]) * p_ind[i][k] for i in inds) for k in range(K)]
    n_s = [sum(N[i][s] for i in inds) for s in (0, 1)]
    raw = [[n_s[s] * p_size[s][k] for k in range(K)] for s in (0, 1)]
    want = f3.ipf(raw, n_s, tot_k)   # 규모 × 답 표: 줄 합은 그 규모의 기업 수, 칸 합은 업종별 표에서 나온 답별 합
    for _ in range(rounds):
        for s in (0, 1):
            for k in range(K):
                cur = sum(X[i][s][k] for i in inds)
                for i in inds:
                    X[i][s][k] *= want[s][k] / cur if cur else 1
        for i in inds:
            for k in range(K):
                cur = X[i][0][k] + X[i][1][k]
                for s in (0, 1):
                    X[i][s][k] *= sum(N[i]) * p_ind[i][k] / cur if cur else 1
            for s in (0, 1):
                cur = sum(X[i][s])
                X[i][s] = [x * N[i][s] / cur if cur else 0.0 for x in X[i][s]]
    P = {i: [[x / N[i][s] if N[i][s] else p_ind[i][k] for k, x in enumerate(X[i][s])] for s in (0, 1)] for i in inds}
    miss = max(abs(sum(X[i][s][k] for i in inds) - want[s][k]) / n_s[s] * 100 for s in (0, 1) for k in range(K))
    return P, round(miss, 3)


def selftest():
    """작은 지어낸 표로 fit_shares가 업종별 비율을 지키고 규모 대비의 방향을 따르는지 봄."""
    N = {"a": [100, 50], "b": [30, 70]}
    p_ind = {"a": [0.8, 0.2], "b": [0.5, 0.5]}
    P, miss = fit_shares(N, p_ind, [[0.6, 0.4], [0.75, 0.25]])
    for i in N:
        assert all(abs(sum(P[i][s]) - 1) < 1e-9 for s in (0, 1))
        assert abs((N[i][0] * P[i][0][0] + N[i][1] * P[i][1][0]) / sum(N[i]) - p_ind[i][0]) < 1e-6
        assert P[i][1][0] > P[i][0][0]   # 중기업 쪽 비율이 더 높게 준 대비를 따름
    assert miss < 0.01


def main(names=FILES):
    selftest()
    path = os.path.join(m.HERE, names["in"])
    with io.open(path, encoding="utf-8-sig") as fp:
        firms = list(csv.DictReader(fp))
    for f in firms:
        f["종사자수"], f["매출액_백만원"] = int(f["종사자수"]), int(f["매출액_백만원"])
    t_sme = [f for f in firms if f["기업규모"] in SIZE_SME]
    t_out = [f for f in firms if f["기업규모"] in SIZE_OUT and f["매출액_백만원"] > 500]

    def count(target, size_of, inds):
        N, EMP = {i: [0, 0] for i in inds}, {i: [0, 0] for i in inds}
        for f in target:
            if f["산업중분류"] in N:
                N[f["산업중분류"]][size_of[f["기업규모"]]] += 1
                EMP[f["산업중분류"]][size_of[f["기업규모"]]] += f["종사자수"]
        return N, EMP
    N, EMP = count(t_sme, SIZE_SME, SME_IND)
    N_out, _ = count(t_out, SIZE_OUT, SBHI_IND)

    inv_i, inv_s, inv_all = sme_table("SME_설비투자유무", lambda d: d["16142T2513"] / d["16142T1810"])
    firms_i, firms_s, firms_all = sme_table("SME_설비투자유무", lambda d: d["16142T1810"])
    hire_i, hire_s, hire_all = sme_table("SME_채용계획", lambda d: d["16142T1810"] / d["16142T181011"])
    out_i, out_s, out_all, out_mix = sbhi_table()
    two = lambda p: [p, 1 - p]

    # 칸 비율
    P_inv, miss_inv = fit_shares(N, {i: two(inv_i[i]) for i in SME_IND}, [two(x) for x in inv_s])
    # 경기전망조사의 「제조업 전체」는 소기업과 중기업을 거의 반반 섞은 값임(표에서 읽힘). 가상 기업은 소기업이 훨씬 많아
    # 우리 기업 수로 섞으면 소기업 쪽 비율이 표와 어긋남. 그래서 조사가 섞은 비율 lam을 표에서 구해 그 비율로 칸 비율을 정함
    # (첫 자기검사를 본 뒤 고침. 업종마다 섞는 비율이 같다고 봄: 표에서 알 수 없음).
    lam = sum((a - c) * (b - c) for a, b, c in zip(out_mix, out_s[0], out_s[1])) / sum((b - c) ** 2 for b, c in zip(out_s[0], out_s[1]))
    N_mix = {i: [sum(N_out[i]) * lam, sum(N_out[i]) * (1 - lam)] for i in SBHI_IND}
    P_out, miss_out = fit_shares(N_mix, out_i, out_s)
    rows_h = [sum(N[i]) * hire_i[i] for i in SME_IND]                         # 업종별 채용 계획 인원(우리 기업 수에 맞춘 것)
    n_s = [sum(N[i][s] for i in SME_IND) for s in (0, 1)]
    cols_h = [n_s[s] * hire_s[s] for s in (0, 1)]
    cols_h = [x * sum(rows_h) / sum(cols_h) for x in cols_h]                 # 수준은 업종별 표, 규모는 대비만
    H = f3.ipf([[max(EMP[i][s], 1e-9) for s in (0, 1)] for i in SME_IND], [max(x, 1e-12) for x in rows_h], cols_h)
    rate = {i: [H[a][s] / EMP[i][s] if EMP[i][s] else 0.0 for s in (0, 1)] for a, i in enumerate(SME_IND)}
    emp_s = [sum(EMP[i][s] for i in SME_IND) for s in (0, 1)]
    rate_all = [cols_h[s] / emp_s[s] for s in (0, 1)]                        # 표에 없는 업종용: 제조업 전체의 규모별 값

    rng = random.Random(SEED4)
    for f in firms:
        for c in NEW:
            f[c] = ""
    for f in t_sme:
        i, s = f["산업중분류"], SIZE_SME[f["기업규모"]]
        f["설비투자_2024"] = "함" if rng.random() < (P_inv[i][s][0] if i in P_inv else inv_s[s]) else "안 함"
        f["채용계획인원_기대값"] = round((rate[i][s] if i in rate else rate_all[s]) * f["종사자수"], 3)
    for f in t_out:
        i, s = f["산업중분류"], SIZE_OUT[f["기업규모"]]
        f["경기전망_2024"] = ANS[m.pick(m.cum(P_out[i][s] if i in P_out else out_s[s]), rng.random())]

    # 자기검사: 붙인 뒤의 비율과 표
    def got(target, col, key, labels):
        acc = {}
        for f in target:
            a = acc.setdefault(key(f), [0] * len(labels))
            a[labels.index(f[col])] += 1
        return {k: [round(100 * x / sum(row), 1) for x in row] for k, row in sorted(acc.items())}
    by_ind = lambda f: f["산업중분류"]
    inv_gi = got(t_sme, "설비투자_2024", by_ind, ["함", "안 함"])
    inv_gs = got(t_sme, "설비투자_2024", lambda f: SIZES[SIZE_SME[f["기업규모"]]], ["함", "안 함"])
    out_gi = got(t_out, "경기전망_2024", by_ind, ANS)
    out_gs = got(t_out, "경기전망_2024", lambda f: SIZES[SIZE_OUT[f["기업규모"]]], ANS)
    hire_ind, hire_size, n_all = {}, [0.0, 0.0], [0, 0]
    for f in t_sme:
        hire_ind[f["산업중분류"]] = hire_ind.get(f["산업중분류"], 0.0) + f["채용계획인원_기대값"]
        hire_size[SIZE_SME[f["기업규모"]]] += f["채용계획인원_기대값"]
        n_all[SIZE_SME[f["기업규모"]]] += 1
    rng2 = random.Random(SEED4 + 1)   # 먼저 붙인 세 열의 값이 바뀌지 않게 따로 뽑음
    extra_check = {}
    for col, fname, answers in EXTRA:
        labels = [a for a, _ in answers]

        def pick(d, answers=answers, fname=fname):
            vals = []
            for _, suf in answers:
                keys = [k for k in d if k.endswith(suf)]
                assert len(keys) == 1, (fname, suf, keys)
                vals.append(d[keys[0]])
            return v.share(vals)
        p_i, p_s, p_all = sme_table(fname, pick)
        P, miss = fit_shares(N, p_i, p_s)
        for f in t_sme:
            i, s = f["산업중분류"], SIZE_SME[f["기업규모"]]
            f[col] = labels[m.pick(m.cum(P[i][s] if i in P else p_s[s]), rng2.random())]
        g_s = got(t_sme, col, lambda f: SIZES[SIZE_SME[f["기업규모"]]], labels)
        g_i = got(t_sme, col, by_ind, labels)
        pct = lambda p: [round(100 * x, 1) for x in p]
        g_all = [round(100 * sum(f[col] == a for f in t_sme) / len(t_sme), 1) for a in labels]
        extra_check[col] = {
            "답": labels, "규모별%_[가상], [표]": {SIZES[s]: [g_s[SIZES[s]], pct(p_s[s])] for s in (0, 1)},
            "전체%_[가상], [표]": [g_all, pct(p_all)],
            "규모별 가장 큰 차(%p)": round(max(abs(a - b) for s in (0, 1) for a, b in zip(g_s[SIZES[s]], pct(p_s[s]))), 1),
            "업종별 가장 큰 차(%p)": round(max(abs(a - b) for i in SME_IND if i in g_i for a, b in zip(g_i[i], pct(p_i[i]))), 1),
            "규모별로 못 맞춘 최대 차(%p)": miss}
    check = {
        "더 붙인 열": extra_check,
        "전체 기업 수": len(firms), "설비투자·채용 계획을 붙인 기업 수": len(t_sme), "경기전망을 붙인 기업 수": len(t_out),
        "실태조사 대상 기업 수_[가상 소기업(소상공인 제외), 가상 중기업] 대 표의 업체수(표에 있는 업종만)": [n_s, [round(x) for x in firms_s]],
        "실태조사 대상 기업 수 업종별_[가상, 표의 업체수]": {i: [sum(N[i]), round(firms_i[i])] for i in SME_IND},
        "실태조사 대상 기업 수 업종별 분포의 거리(%p)": v.dist(v.share([sum(N[i]) for i in SME_IND]), v.share([firms_i[i] for i in SME_IND])),
        "경기전망 대상 기업 수_[가상 소기업, 가상 중기업](표에 있는 업종만)": [sum(N_out[i][s] for i in SBHI_IND) for s in (0, 1)],
        "설비투자 함%_업종별_[가상, 표]": {i: [inv_gi.get(i, [None])[0], round(100 * inv_i[i], 1)] for i in SME_IND},
        "설비투자 함%_규모별_[가상, 표]": {SIZES[s]: [inv_gs[SIZES[s]][0], round(100 * inv_s[s], 1)] for s in (0, 1)},
        "설비투자: 규모별로 못 맞춘 최대 차(%p)": miss_inv,
        "경기전망%_규모별_[가상], [표]": {SIZES[s]: [out_gs[SIZES[s]], [round(100 * x, 1) for x in out_s[s]]] for s in (0, 1)},
        "경기전망%_업종별_[가상], [표]": {i: [out_gi.get(i), [round(100 * x, 1) for x in out_i[i]]] for i in SBHI_IND},
        "경기전망: 규모별로 못 맞춘 최대 차(%p)": miss_out, "경기전망: 조사가 소기업을 섞은 비율(표에서 구함)": round(lam, 3),
        "경기전망%_업종별_조사의 비율로 다시 섞은 값_[가상 칸 비율], [표]": {i: [[round(100 * (lam * P_out[i][0][k] + (1 - lam) * P_out[i][1][k]), 1) for k in range(5)], [round(100 * x, 1) for x in out_i[i]]] for i in MIX_SHOW},
        "채용 계획 인원_업종별_[가상 합, 표의 기업당 인원 × 가상 기업 수]": {i: [round(hire_ind.get(i, 0.0)), round(rows_h[a])] for a, i in enumerate(SME_IND)},
        "채용 계획 인원 합_[가상(표에 없는 업종 포함), 표의 제조업 계]": [round(sum(hire_size)), round(hire_all * firms_all)],
        "기업당 채용 계획 인원_[가상 소기업, 가상 중기업] 대 표": [[round(hire_size[s] / n_all[s], 3) for s in (0, 1)], [round(x, 3) for x in hire_s]],
        "제조업 전체_[설비투자 함% 가상, 표]": [round(100 * sum(f["설비투자_2024"] == "함" for f in t_sme) / len(t_sme), 1), round(100 * inv_all, 1)],
        "제조업 전체 경기전망%_[가상], [표]": [[round(100 * sum(f["경기전망_2024"] == a for f in t_out) / len(t_out), 1) for a in ANS], [round(100 * x, 1) for x in out_all]],
    }
    io.open(os.path.join(m.HERE, names["check"]), "w", encoding="utf-8").write(json.dumps(check, ensure_ascii=False, indent=1))

    cols = f3.COLS + NEW
    cell_n = {}
    for f in firms:
        k = (f["시도"], f["산업중분류"], f["기업규모"])
        cell_n[k] = cell_n.get(k, 0) + 1
    few = {k for k, n in cell_n.items() if n < 3}   # 3곳 미만인 칸: 합계가 곧 한두 기업의 값이라 공개용에서는 값을 비움

    def public(f):   # ② 큰 기업 묶음 줄은 값 대신 구간만. 3곳 미만 칸의 줄은 구간과 조직형태도 비움(그 칸의 실제 기업과 한 줄씩 대응될 수 있음)
        if (f["시도"], f["산업중분류"], f["기업규모"]) in few:
            return {**f, **dict.fromkeys(("종사자수", "매출액_백만원", "종사자규모", "매출액규모", "조직형태", "업력") + tuple(NEW), "")}
        return {**f, "종사자수": "", "매출액_백만원": "", "채용계획인원_기대값": ""} if f["기업규모"] in f3.BIG else f
    check2 = {"3곳 미만인 칸 수": len(few), "그 가운데 중소기업 묶음(큰 기업 묶음이 아닌 것)": sum(k[2] not in f3.BIG for k in few),
              "3곳 미만인 칸의 줄 수(구간·조직형태까지 비움)": sum((f["시도"], f["산업중분류"], f["기업규모"]) in few for f in firms),
              "공개용에서 값을 비운 줄 수": sum(f["기업규모"] in f3.BIG or (f["시도"], f["산업중분류"], f["기업규모"]) in few for f in firms)}
    io.open(os.path.join(m.HERE, names["check_public"]), "w", encoding="utf-8").write(json.dumps(check2, ensure_ascii=False, indent=1))
    sample = firms[:280] + [f for f in firms[280:] if f["기업규모"] in f3.BIG][:20]   # 보기 파일에 큰 기업 줄이 보이도록 20줄을 더함
    for fname, data in ((names["full"], firms), (names["public"], [public(f) for f in firms]),
                        (names["sample"], [public(f) for f in sample])):
        with io.open(os.path.join(m.HERE, fname), "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=cols)
            w.writeheader()
            w.writerows(data)
    print("ok", len(firms), len(t_sme), len(t_out))


if __name__ == "__main__":
    main()
