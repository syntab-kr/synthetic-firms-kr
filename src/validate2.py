# -*- coding: utf-8 -*-
"""2단계 검증. 이 파일은 남겨 둔 표(기업생멸행정통계, 기업활동조사 시도 표)의 값을 받기 전에 써서 커밋함.

견주는 상대(맞추는 데 쓰지 않은 통계)
- 기업생멸행정통계 2024: 시도 × 제조업 × 종사자 규모별 / 매출액 규모별 활동기업 수, 종사자 규모별 종사자 수
- 기업활동조사 2024: 산업대분류 × 시도 주요지표(50인 이상·자본금 3억 원 이상 회사법인)

미리 정한 잣대
① 바닥선: 두 통계는 기업 범위와 종사자 정의가 다름. 전국 제조업에서 둘의 분포 차이를 재서 "이만큼은 원래 다르다"로 둠.
② 이겨야 할 상대 둘: 1단계 파일(값을 기울이지 않은 것), 그리고 "경기를 뺀 다른 시도의 분포를 그대로 빌린 것".
③ 지역 차이를 잡았는가: (경기 − 전국)의 비율 차이를 실제(기업생멸)와 가상(가상 경기 − 기본통계 전국)으로 견줌.
   상대는 "지역 차이가 없다고 본 것"(0). 이보다 가깝지 않으면 2단계는 지역 차이를 못 잡은 것.
④ 큰 기업 시험 칸: 300인 이상 기업 수, 매출 1,000억 원 이상 기업 수, 기업활동조사 경기 제조업의 기업체수·종사자수·매출액.
거리는 "비율 차이의 절댓값을 더해 반으로 나눈 것"(%p). 0이면 똑같고 100이면 완전히 다름.
"""
import csv, io, json, os
import make_firms as m

RAW = os.path.join(m.HERE, "kosis_raw")
EMP_G = ["1인", "2~4인", "5~9인", "10~49인", "50~99인", "100~199인", "200~299인", "300인 이상"]
EMP_G_LO = [1, 2, 5, 10, 50, 100, 200, 300]
BD_EMP = {"1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5, "7": 5, "8": 6, "9": 6, "10": 7}
S1_EMP = [0, 1, 2, 3, 3, 3, 4, 5, 6, 7, 7]            # 1단계의 11개 구간 -> 공통 8칸
SAL_G = ["5천만 원 이하", "5천만~1억 원", "1억~10억 원", "10억~100억 원", "100억 원 초과"]
BD_SAL = {"1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 4}
S1_SAL = [0, 1, 2, 2, 3, 3, 4, 4]                      # 1단계의 8개 구간 -> 공통 5칸


def load(name):
    return json.load(io.open(os.path.join(RAW, name + ".json"), encoding="utf-8"))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def bd(name, mapping, n):
    """기업생멸 표 -> {'경기': [...], '전국': [...]} (제조업, 활동기업)."""
    out = {"경기": [0.0] * n, "전국": [0.0] * n}
    masked = 0
    for r in load(name):
        reg = "경기" if "경기" in r["C1_NM"] else "전국" if r["C1_NM"].replace(" ", "") == "전국" else None
        if reg is None or r["C3"] not in mapping:
            continue
        v = num(r["DT"])
        if v is None:
            masked += 1
            continue
        out[reg][mapping[r["C3"]]] += v
    return out, masked


def share(v):
    s = sum(v)
    return [x / s for x in v]


def dist(p, q):
    return round(50 * sum(abs(a - b) for a, b in zip(p, q)), 2)


def grid_emp(v):
    return max(i for i, lo in enumerate(EMP_G_LO) if v >= lo)


def grid_sal(eok):
    return 0 if eok <= 0.5 else 1 if eok <= 1 else 2 if eok <= 10 else 3 if eok <= 100 else 4


def main():
    T = m.load()
    model = m.Model(T)
    out = {}
    # 가상 기업 두 판
    s1e, s1s = [0] * 8, [0] * 5
    with io.open(os.path.join(m.HERE, "가상기업_경기제조업_뼈대.csv"), encoding="utf-8-sig") as fp:
        for f in csv.DictReader(fp):
            if f["종사자규모"]:
                s1e[S1_EMP[m.EMP.index(f["종사자규모"])]] += 1
                s1s[S1_SAL[m.SALES.index(f["매출액규모"])]] += 1
    s2e, s2s, s2e_sme, s2s_sme, s2_empsum = [0] * 8, [0] * 5, [0] * 8, [0] * 5, [0] * 8
    n300 = n1000 = 0
    ep = {"기업체수": 0, "종사자수": 0, "매출액(백만원)": 0}
    with io.open(os.path.join(m.HERE, "가상기업_경기제조업_값.csv"), encoding="utf-8-sig") as fp:
        for f in csv.DictReader(fp):
            e, s = int(f["종사자수"]), int(f["매출액_백만원"])
            ge, gs = grid_emp(e), grid_sal(s / 100)
            s2e[ge] += 1; s2s[gs] += 1; s2_empsum[ge] += e
            if f["기업규모"] not in (m.OUT, m.MID_UP):
                s2e_sme[ge] += 1; s2s_sme[gs] += 1
            n300 += e >= 300
            n1000 += s > 100000
            if e >= 50 and f["조직형태"] == "법인기업":
                ep["기업체수"] += 1; ep["종사자수"] += e; ep["매출액(백만원)"] += s
    b_nat_e = [0.0] * 8
    for i, v in enumerate(model.emp_n[0]):
        b_nat_e[S1_EMP[i]] += v
    b_nat_s = [0.0] * 5
    for i, v in enumerate(model.sal_n[0]):
        b_nat_s[S1_SAL[i]] += v

    for label, grid, name, mapping, s1, s2, s2sme, bnat in (
            ("종사자 규모", EMP_G, "BD_종사자규모_기업수", BD_EMP, s1e, s2e, s2e_sme, b_nat_e),
            ("매출액 규모", SAL_G, "BD_매출액규모_기업수", BD_SAL, s1s, s2s, s2s_sme, b_nat_s)):
        a, masked = bd(name, mapping, len(grid))
        gg, nat = a["경기"], a["전국"]
        oth = [x - y for x, y in zip(nat, gg)]
        p_gg, p_nat, p_oth, p_b = share(gg), share(nat), share(oth), share(bnat)
        p1, p2, p2s = share(s1), share(s2), share(s2sme)
        d_true = [x - y for x, y in zip(p_gg, p_nat)]
        d1 = [x - y for x, y in zip(p1, p_b)]
        d2 = [x - y for x, y in zip(p2s, p_b)]
        out[label] = {
            "칸": grid, "가린 칸 수": masked,
            "기업생멸 경기 제조업 기업 수": [round(x) for x in gg], "가상 2단계 기업 수": s2,
            "비율%_[기업생멸 경기, 1단계, 2단계, 다른 시도(기업생멸), 기업생멸 전국, 기본통계 전국]": [
                [round(100 * v[i], 2) for v in (p_gg, p1, p2, p_oth, p_nat, p_b)] for i in range(len(grid))],
            "① 바닥선(전국에서 두 통계의 차이)": dist(p_b, p_nat),
            "② 경기와의 거리": {"1단계": dist(p1, p_gg), "2단계": dist(p2, p_gg), "다른 시도 분포를 빌림": dist(p_oth, p_gg)},
            "③ 지역 차이": {"지역 차이가 없다고 봄": round(50 * sum(abs(x) for x in d_true), 2),
                          "1단계": dist(d1, d_true), "2단계": dist(d2, d_true),
                          "칸별 %p_[실제, 1단계, 2단계]": [[round(100 * v[i], 2) for v in (d_true, d1, d2)] for i in range(len(grid))]},
        }
    # 종사자 규모별 종사자 수
    a, masked = bd("BD_종사자규모_종사자수", BD_EMP, 8)
    out["종사자 규모별 종사자 수"] = {"칸": EMP_G, "가린 칸 수": masked, "기업생멸 경기 제조업": [round(x) for x in a["경기"]],
                             "가상 2단계": s2_empsum, "거리": dist(share(a["경기"]), share(s2_empsum))}
    # ④ 큰 기업 시험 칸
    fine = {"1000": 0.0}
    for r in load("BD_매출액규모_기업수"):
        if "경기" in r["C1_NM"] and r["C3"] == "6":
            fine["1000"] += num(r["DT"]) or 0
    big = {"300인 이상 기업 수": {"기업생멸": out["종사자 규모"]["기업생멸 경기 제조업 기업 수"][7], "가상": n300},
           "매출 1,000억 원 초과 기업 수": {"기업생멸": round(fine["1000"]), "가상": n1000}}
    rows = [r for r in load("EP_시도") if any("경기" in str(r.get(k, "")) for k in ("C1_NM", "C2_NM"))
            and any(str(r.get(k, "")).replace(" ", "") == "제조업" for k in ("C1_NM", "C2_NM"))]
    big["기업활동조사 경기 제조업(50인 이상·자본금 3억 원 이상 회사법인)"] = {r["ITM_NM"]: [r["DT"], r.get("UNIT_NM", "")] for r in rows}
    big["가상: 법인기업이고 50인 이상(자본금 조건은 볼 수 없음)"] = ep
    out["④ 큰 기업 시험 칸"] = big
    io.open(os.path.join(m.HERE, "검증2_남긴표.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("저장: 검증2_남긴표.json")


if __name__ == "__main__":
    main()
