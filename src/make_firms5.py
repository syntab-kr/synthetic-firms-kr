# -*- coding: utf-8 -*-
"""6단계: 공개할 기본 판을 만듦 — 매출 분포를 고치지 않은 판(2단계 방법 + 3단계의 업종 미상 묶음).
3단계의 「배수 없음」 판과 같은 씨앗·같은 방법이라 3·5단계에서 그 판으로 잰 값이 그대로 이 파일의 값임
(같은지는 5단계 집계와 대조해 확인함). 3·4단계의 파일(가상기업_제조업_전국*.csv)은 건드리지 않고 새 이름으로 씀.

자기검사(검증 아님)는 거리 하나로 보지 않고 칸별로 냄: 만든 기업 수 ÷ 기본통계 전국 표, 그리고 0곳인 칸.
실행: python make_firms5.py
"""
import collections, csv, io, json, os, random, time
import make_firms as m
import make_firms2 as g
import validate2 as v
import all_regions as a
import make_firms3 as f3
import make_firms4 as f4

OUT = "가상기업_제조업_2024.csv"
FILES = {"in": OUT, "full": "가상기업_제조업_2024_성향.csv", "public": "가상기업_제조업_2024_공개용.csv",
         "sample": "가상기업_제조업_2024_공개용_보기300.csv", "check": "만든결과5_성향_자기검사.json", "check_public": "만든결과5_공개용_자기검사.json"}
EDGE9 = [500, 1000, 5000, 10000, 30000, 40000, 100000, 500000]   # validate5와 같은 9칸(5단계 집계와 대조용)


def main():
    t0 = time.time()
    model = m.Model(m.load())
    N, E, S = a.br11("A001"), a.br11("B001"), a.br11("C001")
    regions = sorted(r for r in N if r != "전국")
    for reg in regions:
        for code in m.NAMES:
            for tab in (N, E, S):
                tab[reg].setdefault(code, dict.fromkeys(m.A1, 0))
    made, notes_all = [], {}
    for k, reg in enumerate(regions):
        firms, _, _, notes, _ = g.generate(rows3=(N[reg], E[reg], S[reg]), seed=f3.SEED3 + k, region=reg, unknown=True, sal_mult=None)
        made += firms
        notes_all[reg] = {key: notes[key] for key in ("목표 평균에 못 맞춘 칸", "합계를 못 맞춘 칸", "다시 뽑은 칸") if notes[key]}
    random.Random(f3.SEED3).shuffle(made)
    for i, f in enumerate(made, 1):
        f["번호"] = "가상-%06d" % i
    with io.open(os.path.join(m.HERE, OUT), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=f3.COLS)
        w.writeheader()
        w.writerows(made)

    # 자기검사: 합계, 칸별 비, 0곳인 칸, 5단계에서 잰 판과 같은가
    s8, e11 = collections.defaultdict(lambda: [0] * 8), collections.defaultdict(lambda: [0] * 11)
    c9 = collections.defaultdict(lambda: [0] * 9)
    for f in made:
        e, s = f["종사자수"], f["매출액_백만원"]
        if f["기업규모"] not in f3.BIG:
            s8[f["시도"]][g.sal_bin(s / 100)] += 1
            e11[f["시도"]][g.emp_bin(e)] += 1
        if e >= 10:
            c9[f["시도"]][sum(s >= x for x in EDGE9)] += 1
    tot = lambda d, k: [sum(d[reg][j] for reg in regions) for j in range(k)]
    n_sme = sum(sum(x) for x in s8.values())
    ratio = lambda got, nat: [round(x / (y * n_sme / sum(nat)), 3) for x, y in zip(got, nat)]
    p5 = os.path.join(m.HERE, "검증5_가상집계.json")   # validate5.py make가 만든 것. 없으면 대조하지 않음
    step5 = json.load(io.open(p5, encoding="utf-8"))["판"]["배수 없음"]["시도별 10명 이상 기업 수(매출 9칸)"] if os.path.exists(p5) else None
    check = {
        "만든 기업 수": len(made), "표의 기업 수": N["전국"]["C"]["전체기업"],
        "종사자 합": sum(f["종사자수"] for f in made), "표의 종사자": E["전국"]["C"]["전체기업"],
        "매출 합(억원)": sum(f["매출액_백만원"] for f in made) // 100, "표의 매출(억원)": S["전국"]["C"]["전체기업"],
        "5단계에서 잰 「배수 없음」 판과 같은가(시도별 10명 이상 기업의 매출 9칸)": dict(c9) == step5 if step5 else "대조 안 함",
        "매출 8칸": m.SALES, "매출 8칸 기업 수(중소기업 묶음, 17개 시도 합)": tot(s8, 8), "기본통계 전국 표": [round(x) for x in model.sal_n[0]],
        "매출 8칸: 만든 것 ÷ 표": ratio(tot(s8, 8), model.sal_n[0]),
        "종사자 11칸": m.EMP, "종사자 11칸 기업 수(중소기업 묶음, 17개 시도 합)": tot(e11, 11), "기본통계 전국 표(종사자)": [round(x) for x in model.emp_n[0]],
        "종사자 11칸: 만든 것 ÷ 표": ratio(tot(e11, 11), model.emp_n[0]),
        "매출 8칸에서 0곳인 시도와 칸": [[reg, m.SALES[j]] for reg in regions for j in range(8) if s8[reg][j] == 0],
        "종사자 11칸에서 0곳인 시도와 칸": [[reg, m.EMP[j]] for reg in regions for j in range(11) if e11[reg][j] == 0],
        "시도별 매출 8칸 기업 수": {reg: s8[reg] for reg in regions},
        "칸 메모": notes_all,
    }
    io.open(os.path.join(m.HERE, "만든결과5_기본판_자기검사.json"), "w", encoding="utf-8").write(json.dumps(check, ensure_ascii=False, indent=1))
    print("기본 판 끝", len(made), round(time.time() - t0), "초", flush=True)
    f4.main(FILES)


if __name__ == "__main__":
    main()
