# -*- coding: utf-8 -*-
"""3단계: 제조업 17개 시도의 가상 기업. 2단계(make_firms2)에 두 가지를 더함.
이 파일은 결과를 보기 전에 방법과 잣대를 적어 커밋함.

더한 것
③ 가려진 업종: 한 시도에 가려진 업종이 둘 이상이면 「제조업 계 − 만든 업종」을 한 묶음(업종 미상)으로 만듦.
   하나뿐이면 만들지 않음(빼면 그것이 곧 가려 둔 칸). 기업수·종사자·매출 표마다, 칸마다 따로 셈(make_firms2.unknown_rows).
① 매출액 규모 분포: 기업생멸행정통계에서 「그 시도가 전국과 다른 정도」만 빌림.
   - 「다른 정도」는 비율(교차비)로 봄: 기업생멸의 「시도 × 매출 규모 5칸」 표에서 줄 합(시도별 기업 수)과 칸 합(전국의 규모 분포)을
     중소기업기본통계 것으로 바꿔 끼움(반복 비례 맞춤). 그래서 17개 시도를 더하면 기본통계의 전국 분포로 돌아옴.
   - 전국은 그 시도를 포함한 전국. (견줄 때의 「그 시도를 뺀 전국」 규칙은 여기에 쓰지 않음: 빼면 합이 전국 표로 돌아오지 않음)
   - 입히는 자리: 칸(업종 × 기업규모)마다 곱하지 않고, 그 시도 전체에 매출 규모 5칸의 배수 한 벌을 둠. 칸마다 평균 매출은
     2단계처럼 기본통계의 그 시도 값에 맞추고, 시도 전체의 분포가 목표에 오도록 배수를 되풀이해 풂.
     부딪치면 기본통계의 칸 합계가 이기고, 못 맞춘 양을 적음.
   - 큰 기업 묶음(중소기업 외, 가려져 합친 「중기업 이상」)은 대상이 아님(기본통계에 규모 분포 표가 없음).

잣대 (결과를 보기 전에 정함)
- 기업생멸 2024년 매출 규모 표와의 거리는 이제 검증이 아님. 「맞춘 표와의 대조」로만 적음(판 「올해 것」).
- T1 해가 바뀌어도 유지되는가: 기업생멸 2023년의 「다른 정도」로 만든 판(「작년 것」)을 2024년 표와 견줌.
     「배수 없음」 판보다 가까운 시도가 17곳 가운데 13곳 이상이고, 17개 시도 평균 거리가 「다른 시도 분포를 빌림」보다 작으면 통과.
     통과해도 뜻은 「기업생멸 기준의 지역 차이가 안정적」까지이고, 기본통계 기준의 시도별 매출 분포가 맞다는 증거는 아님.
- T2 해치지 않는가: 전국 「종사자 규모별 매출액」(기본통계, 맞추는 데 쓰지 않은 표)의 몫과의 거리가 「배수 없음」 판보다 0.5%p 넘게 나빠지지 않으면 통과.
- T3 종사자 규모 분포(기업생멸 2024, 남긴 표)와의 17개 시도 평균 거리가 0.2%p 넘게 나빠지지 않으면 통과.
- 자기검사(검증 아님): 17개 시도 합의 매출 규모·종사자 규모 분포와 기본통계 전국 표의 거리, 만든 기업 수·종사자·매출 합과 표의 계.
거리는 2단계와 같음: 비율 차이의 절댓값을 더해 반으로 나눈 것(%p).

실행: python make_firms3.py   (판 셋을 차례로 만들어 견주고, 「올해 것」 판을 파일로 남김)
"""
import csv, io, json, os, time
import make_firms as m
import make_firms2 as g
import validate2 as v
import all_regions as a

SEED3 = m.SEED + 3
BIG = (m.OUT, m.MID_UP)
COLS = ["번호", "시도", "산업중분류", "산업이름", "기업규모", "조직형태", "종사자수", "매출액_백만원", "종사자규모", "매출액규모", "업력"]


def sme_cells(rows3):
    """기울여 만드는 칸(큰 기업 묶음 제외): [(규모 표의 줄, 기업 수, 평균 매출 억원)]."""
    out = []
    for code in rows3[0]:
        if code != "C":
            out += [(m.ROW[cls], n, S / n) for cls, n, E, S in g.cells_of(rows3, code) or [] if cls not in BIG]
    return out


def expected_grid(model, cells, mult):
    """배수를 곱하고 칸 평균에 맞춰 기울였을 때, 그 시도의 매출 규모 5칸 기업 수(기댓값)."""
    out = [0.0] * 5
    for r, n, mean in cells:
        ps, _ = g.tilt([x * y for x, y in zip(model.sal_n[r], mult)], model.sal_mean[r], mean)
        for j, p in enumerate(ps):
            out[v.S1_SAL[j]] += n * p
    return out


def solve_mult(model, cells, target, rounds=2000):
    """시도 전체의 매출 규모 5칸 비율이 target이 되게 하는 배수(8칸으로 펼침)와 못 맞춘 거리(%p).
    칸 평균에 맞추는 기울임이 배수의 한 방향을 지워서 배수 값 자체는 하나로 정해지지 않음(분포는 정해짐).
    그래서 가운데 칸을 1로 두고 1e-6~1e6으로 묶음. 칸 평균과 목표가 부딪치면 여기서 멈추고 못 맞춘 거리가 남음."""
    k, best = [1.0] * 5, None
    for _ in range(rounds):
        cur = v.share(expected_grid(model, cells, [k[i] for i in v.S1_SAL]))
        gap = sum(abs(x - y) for x, y in zip(cur, target))
        if best is None or gap < best[0]:
            best = (gap, list(k))
        if gap < 1e-5:
            break
        k = [ki * (t / c) ** 0.7 if c > 0 and t > 0 else ki for ki, t, c in zip(k, target, cur)]   # 0.7: 출렁임을 줄임
        k = [min(max(ki / k[2], 1e-6), 1e6) for ki in k]
    mult = [best[1][i] for i in v.S1_SAL]
    return mult, v.dist(v.share(expected_grid(model, cells, mult)), target)


def ipf(seed, row_sum, col_sum, rounds=300):
    """표 seed의 줄 합·칸 합을 주어진 값으로 바꿔 끼움(교차비는 seed 것 그대로)."""
    t = [list(r) for r in seed]
    for _ in range(rounds):
        t = [[x * rs / sum(r) for x in r] for r, rs in zip(t, row_sum)]
        for j, cs in enumerate(col_sum):
            s = sum(r[j] for r in t)
            for r in t:
                r[j] *= cs / s
    return t


def tally(firms):
    """한 시도의 가상 기업을 견줄 모양으로 셈."""
    t = {"e": [0] * 8, "s": [0] * 5, "n": len(firms), "emp": 0, "sal": 0,
         "sme_s8": [0] * 8, "sme_e11": [0] * 11, "sme_sal_by_e11": [0] * 11}
    for f in firms:
        e, s = f["종사자수"], f["매출액_백만원"]
        t["e"][v.grid_emp(e)] += 1
        t["s"][v.grid_sal(s / 100)] += 1
        t["emp"] += e
        t["sal"] += s
        if f["기업규모"] not in BIG:
            i = g.emp_bin(e)
            t["sme_s8"][g.sal_bin(s / 100)] += 1
            t["sme_e11"][i] += 1
            t["sme_sal_by_e11"][i] += s
    return t


def main():
    t0 = time.time()
    T = m.load()
    model = m.Model(T)
    N, E, S = a.br11("A001"), a.br11("B001"), a.br11("C001")
    regions = sorted(r for r in N if r != "전국")
    for reg in regions:
        for code in m.NAMES:   # 그 시도에 없는 업종도 빈 줄로 채움
            for tab in (N, E, S):
                tab[reg].setdefault(code, dict.fromkeys(m.A1, 0))
    plain = {reg: (N[reg], E[reg], S[reg]) for reg in regions}
    plans = {reg: g.with_unknown(plain[reg]) for reg in regions}
    cells = {reg: sme_cells(plans[reg][0]) for reg in regions}
    row_sum = [sum(n for _, n, _ in cells[reg]) for reg in regions]
    nat5 = [0.0] * 5
    for j, x in enumerate(model.sal_n[0]):
        nat5[v.S1_SAL[j]] += x
    col_sum = [x * sum(row_sum) / sum(nat5) for x in nat5]
    bd_e = a.bd_all("BD_종사자규모_기업수", v.BD_EMP, 8)
    bd_s = {"올해 것": a.bd_all("BD_매출액규모_기업수", v.BD_SAL, 5), "작년 것": a.bd_all("BD2023_매출액규모_기업수", v.BD_SAL, 5)}
    mults, gaps, targets = {"배수 없음": {reg: None for reg in regions}}, {}, {}
    for name, bd in bd_s.items():
        fitted = ipf([bd[reg] for reg in regions], row_sum, col_sum)
        targets[name] = {reg: v.share(row) for reg, row in zip(regions, fitted)}
        solved = {reg: solve_mult(model, cells[reg], targets[name][reg]) for reg in regions}
        mults[name] = {reg: solved[reg][0] for reg in regions}
        gaps[name] = {reg: solved[reg][1] for reg in regions}
    print("배수 풀기 끝", round(time.time() - t0), "초")

    out = {"시도": regions, "업종 미상 묶음": {reg: plans[reg][1] for reg in regions}, "판": {}}
    keep = None
    for name in ("배수 없음", "작년 것", "올해 것"):
        tal, hidden, made, notes_all = {}, {}, [], {}
        for k, reg in enumerate(regions):
            firms, _, _, notes, _ = g.generate(rows3=plain[reg], seed=SEED3 + k, region=reg, unknown=True, sal_mult=mults[name][reg])
            tal[reg] = tally(firms)
            hidden[reg] = notes["가려져 만들지 못한 업종"]
            notes_all[reg] = {key: notes[key] for key in ("목표 평균에 못 맞춘 칸", "합계를 못 맞춘 칸", "다시 뽑은 칸") if notes[key]}
            if name == "올해 것":
                made += firms
        rows = []
        for reg in regions:
            line = {"시도": reg, "가상 기업 수": tal[reg]["n"], "표의 기업 수": N[reg]["C"]["전체기업"]}
            true_s, true_e = v.share(bd_s["올해 것"][reg]), v.share(bd_e[reg])
            line["종사자 규모 거리"] = v.dist(v.share(tal[reg]["e"]), true_e)
            line["매출 규모 거리"] = v.dist(v.share(tal[reg]["s"]), true_s)
            line["매출: 다른 시도 분포를 빌림"] = v.dist(v.share([x - y for x, y in zip(bd_s["올해 것"]["전국"], bd_s["올해 것"][reg])]), true_s)
            if name != "배수 없음":
                line["배수로 못 맞춘 거리"] = gaps[name][reg]
            line["매출 규모 5칸 기업 수"], line["종사자 규모 8칸 기업 수"] = tal[reg]["s"], tal[reg]["e"]   # 결과를 본 뒤 더함(posthoc3.py용)
            rows.append(line)
        tot = {key: [sum(tal[reg][key][i] for reg in regions) for i in range(len(tal[regions[0]][key]))] for key in ("sme_s8", "sme_e11", "sme_sal_by_e11")}
        mean = lambda key: round(sum(r[key] for r in rows) / len(rows), 2)
        out["판"][name] = {
            "시도별": rows,
            "17개 시도 평균: 종사자 규모 거리": mean("종사자 규모 거리"), "17개 시도 평균: 매출 규모 거리": mean("매출 규모 거리"),
            "17개 시도 평균: 매출, 다른 시도 분포를 빌림": mean("매출: 다른 시도 분포를 빌림"),
            "전국(남긴 표): 종사자 규모별 매출액 몫과의 거리": v.dist(v.share(tot["sme_sal_by_e11"]), v.share(model.sal_by_emp[0])),
            "자기검사: 17개 시도 합의 매출 규모 분포와 기본통계 전국 표의 거리": v.dist(v.share(tot["sme_s8"]), v.share(model.sal_n[0])),
            "자기검사: 17개 시도 합의 종사자 규모 분포와 기본통계 전국 표의 거리": v.dist(v.share(tot["sme_e11"]), v.share(model.emp_n[0])),
            "만든 기업 수": sum(tal[reg]["n"] for reg in regions), "표의 기업 수": N["전국"]["C"]["전체기업"],
            "종사자 합": sum(tal[reg]["emp"] for reg in regions), "표의 종사자": E["전국"]["C"]["전체기업"],
            "매출 합(억원)": sum(tal[reg]["sal"] for reg in regions) // 100, "표의 매출(억원)": S["전국"]["C"]["전체기업"],
            "가려져 만들지 못한 업종(묶음으로 만든 것 포함)": hidden, "칸 메모": notes_all,
        }
        print(name, "끝", round(time.time() - t0), "초")
    base, last, this = (out["판"][k] for k in ("배수 없음", "작년 것", "올해 것"))
    wins = sum(x["매출 규모 거리"] < y["매출 규모 거리"] for x, y in zip(last["시도별"], base["시도별"]))
    out["잣대"] = {
        "T1 작년 것이 배수 없음보다 가까운 시도 수(13 이상이면 통과)": wins,
        "T1 작년 것 평균 거리 < 다른 시도 분포를 빌림 평균": [last["17개 시도 평균: 매출 규모 거리"], last["17개 시도 평균: 매출, 다른 시도 분포를 빌림"]],
        "T1 통과": wins >= 13 and last["17개 시도 평균: 매출 규모 거리"] < last["17개 시도 평균: 매출, 다른 시도 분포를 빌림"],
        "T2 종사자 규모별 매출액 몫 거리 [배수 없음, 올해 것]": [base["전국(남긴 표): 종사자 규모별 매출액 몫과의 거리"], this["전국(남긴 표): 종사자 규모별 매출액 몫과의 거리"]],
        "T2 통과": this["전국(남긴 표): 종사자 규모별 매출액 몫과의 거리"] <= base["전국(남긴 표): 종사자 규모별 매출액 몫과의 거리"] + 0.5,
        "T3 종사자 규모 평균 거리 [배수 없음, 올해 것]": [base["17개 시도 평균: 종사자 규모 거리"], this["17개 시도 평균: 종사자 규모 거리"]],
        "T3 통과": this["17개 시도 평균: 종사자 규모 거리"] <= base["17개 시도 평균: 종사자 규모 거리"] + 0.2,
    }
    io.open(os.path.join(m.HERE, "검증4_3단계.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))

    import random
    random.Random(SEED3).shuffle(made)
    for i, f in enumerate(made, 1):
        f["번호"] = "가상-%06d" % i
    with io.open(os.path.join(m.HERE, "가상기업_제조업_전국.csv"), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=COLS)
        w.writeheader()
        w.writerows(made)
    print("ok", len(made), round(time.time() - t0), "초")


if __name__ == "__main__":
    main()
