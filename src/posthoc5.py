# -*- coding: utf-8 -*-
"""5단계 결과를 본 뒤의 살펴보기(검증 아님). 판정(검증5_결과.json)은 바꾸지 않음.
B의 9칸(참고)에서 고친 판이 더 멀게 나온 까닭을 찾음:
(가) 17개 시도를 더한 매출 8칸 기업 수를 기본통계 전국 표(중소기업)와 칸별로 견줌 — 「배수 없음」은 기댓값, 「올해 것」은 저장된 파일.
(나) 빌려 온 지역 차이(5칸 목표, 5칸 안의 나눔은 전국 것)가 뜻하는 평균 매출을 기본통계가 정한 그 시도의 평균 매출과 견줌.
     1보다 크면 목표가 「매출이 더 큰 기업이 많다」고 하는데 기본통계의 합계는 그만큼이 아니라는 뜻이고,
     칸 합계가 이기므로(make_firms3) 기울임이 5칸 안에서 아래 칸으로 기업을 밀어냄.
실행: python posthoc5.py
"""
import collections, csv, io, json, os
import make_firms as m
import make_firms2 as g
import validate2 as v
import all_regions as a
import make_firms3 as f3


def grid8(model, cells):
    """배수 없이 칸 평균에만 맞췄을 때 그 시도의 8칸 기업 수와 매출(기댓값)."""
    out, sal = [0.0] * 8, [0.0] * 8
    for r, n, mean in cells:
        ps, _ = g.tilt(list(model.sal_n[r]), model.sal_mean[r], mean)
        for j, p in enumerate(ps):
            out[j] += n * p
            sal[j] += n * p * (model.sal_mean[r][j] or 0)
    return out, sal


def main():
    model = m.Model(m.load())
    N, E, S = a.br11("A001"), a.br11("B001"), a.br11("C001")
    regions = sorted(r for r in N if r != "전국")
    for reg in regions:
        for code in m.NAMES:
            for tab in (N, E, S):
                tab[reg].setdefault(code, dict.fromkeys(m.A1, 0))
    cells = {reg: f3.sme_cells(g.with_unknown((N[reg], E[reg], S[reg]))[0]) for reg in regions}
    row_sum = [sum(n for _, n, _ in cells[reg]) for reg in regions]
    nat8 = list(model.sal_n[0])
    nat5 = [0.0] * 5
    for j, x in enumerate(nat8):
        nat5[v.S1_SAL[j]] += x
    col_sum = [x * sum(row_sum) / sum(nat5) for x in nat5]
    bd = a.bd_all("BD_매출액규모_기업수", v.BD_SAL, 5)
    fitted = f3.ipf([bd[reg] for reg in regions], row_sum, col_sum)
    made = collections.defaultdict(lambda: [0] * 8)
    for f in csv.DictReader(io.open(os.path.join(m.HERE, "가상기업_제조업_전국.csv"), encoding="utf-8-sig")):
        if f["기업규모"] not in f3.BIG:
            made[f["시도"]][g.sal_bin(int(f["매출액_백만원"]) / 100)] += 1
    scale = sum(row_sum) / sum(nat8)
    out = {"매출 8칸": m.SALES, "시도별": {}}
    tot = [0.0] * 8
    for reg, row in zip(regions, fitted):
        got, sal = grid8(model, cells[reg])
        tot = [x + y for x, y in zip(tot, got)]
        binmean = [s / c if c else 0 for s, c in zip(sal, got)]
        t5 = v.share(row)
        t8 = [t5[v.S1_SAL[j]] * nat8[j] / nat5[v.S1_SAL[j]] for j in range(8)]
        n = sum(c for _, c, _ in cells[reg])
        real = sum(c * mean for _, c, mean in cells[reg]) / n
        implied = sum(t * b for t, b in zip(t8, binmean))
        out["시도별"][reg] = {"기본통계가 정한 평균 매출(억원)": round(real, 2), "빌려 온 목표가 뜻하는 평균 매출(억원)": round(implied, 2),
                            "비(목표 ÷ 기본통계)": round(implied / real, 3),
                            "8칸 기업 수_[배수 없음(기댓값), 올해 것(파일)]": [[round(x) for x in got], made[reg]]}
    all_made = [sum(made[reg][j] for reg in regions) for j in range(8)]
    out["17개 시도 합 ÷ 기본통계 전국 8칸_배수 없음(기댓값)"] = [round(x / (y * scale), 3) for x, y in zip(tot, nat8)]
    out["17개 시도 합 ÷ 기본통계 전국 8칸_올해 것(파일)"] = [round(x / (y * scale), 3) for x, y in zip(all_made, nat8)]
    out["기본통계 전국 8칸 기업 수(중소기업)"] = [round(x) for x in nat8]
    out["올해 것 8칸 기업 수"] = all_made
    ratios = [x["비(목표 ÷ 기본통계)"] for x in out["시도별"].values()]
    out["목표가 뜻하는 평균이 기본통계보다 큰 시도 수"] = sum(r > 1 for r in ratios)
    out["올해 것에서 50억~100억 칸이 0곳인 시도"] = [reg for reg in regions if made[reg][5] == 0]
    io.open(os.path.join(m.HERE, "검증5_뒤에본것.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok")


if __name__ == "__main__":
    main()
