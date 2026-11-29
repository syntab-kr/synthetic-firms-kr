# -*- coding: utf-8 -*-
"""13단계: 조직형태(개인·법인)를 매출과 엮어 다시 고름.
지금 뼈대는 종사자 수·매출을 뽑은 뒤 조직형태를 무작위로 붙여(make_firms2.generate), 가상 법인의 매출이 국세통계보다 작게 몰림.
이 파일은 남긴 표의 값을 받기 전에 적어 둠. 엮는 꼴·문턱은 만든 사람의 판단.

하는 일: 종사자 수·매출·업력 등 다른 열은 하나도 바꾸지 않고, 같은 칸(시도 × 중분류 × 기업규모) 안에서
  법인 수는 지금 그대로 두고 「어느 기업이 법인인가」만 다시 고름.
  칸 안 매출 순위를 정규 점수 z로 바꾸고, 열쇠 = w × z + ε(기업마다 고정한 표준정규 난수), 열쇠가 큰 기업부터 법인.
  w는 규모 네 칸(10단계와 같은 칸: 소상공인 / 소상공인 제외 / 중기업 / 중소기업 외)마다 하나.
맞춤: 중소기업기본통계 2024 「조직형태별·기업규모별 매출액」(C002) 제조업의 「법인 매출 ÷ 전체 매출」을 규모마다 맞춤(w는 0~6에서 반으로 나눠 찾음).
남김(검증)
  V1 「조직형태별·기업규모별 종사자수」(B002): 규모마다 「법인 종사자 ÷ 전체 종사자」. 비교 판 B0 = 지금 뼈대(무작위).
     통과: 규모 네 칸 중 세 칸 이상에서 본판이 표에 더 가깝고, 제조업 전체에서도 더 가까움. 판정 불가: 네 칸 모두 B0와 표의 차가 0.5%p 미만.
  V2 국세통계 「법인사업자 업태별·과세표준규모별 부가가치세 신고 현황」(DT_133N_915) 제조업, 2기: 반기 과세표준 10칸의 신고인원 분포 대 가상 법인의 「매출 ÷ 2」 분포.
  V3 「일반사업자(개인) 업태별·과세표준규모별」(DT_133N_924) 제조업, 2기: 간이과세자가 빠진 표라 반기 1억 원 이상 다섯 칸(1억~2억, 2억~5억, 5억~10억, 10억~20억, 20억 이상)만
     그 안에서 나눈 분포 대 가상 개인기업 같은 칸 분포.
     V2·V3 통과: 분포 거리(½Σ|차|)가 B0보다 작고, 줄어든 폭이 B0 거리의 3분의 1 이상. 판정 불가: B0 거리가 2%p 미만.
  단서: 부가세는 사업장 단위로 신고할 수 있고 과세표준은 매출과 조금 다름(면세 매출 빠짐). 2기는 7~12월.
참고(이미 본 표): 국세통계 법인세 수입금액 규모별 신고법인 분포(A091).
떨어지면: 그 결과를 적고 같은 재료로 엮는 꼴을 바꿔 다시 재지 않음.
뒤에 할 것(이 파일 밖): 10~12단계 열(대표자·재무)은 조직형태를 쓰므로 새 뼈대 위에서 다시 만들어야 함.

실행: python make_firms9.py fit | judge
"""
import bisect, collections, csv, io, json, math, os, random, sys
from statistics import NormalDist
import make_firms as m
import validate2 as v
import make_firms6 as s6

SEED9 = m.SEED + 9
IN, OUT = "가상기업_제조업_2024_성향.csv", "가상기업_제조업_2024_조직형태.csv"
ND = NormalDist()
S4 = s6.S4
NO_V1, NO_DIST = 0.5, 2.0


def load():
    with io.open(os.path.join(m.HERE, IN), encoding="utf-8-sig") as fp:
        firms = list(csv.DictReader(fp))
    for f in firms:
        f["종사자수"], f["매출액_백만원"] = int(f["종사자수"]), int(f["매출액_백만원"])
        f["_g"] = s6.size4(f)
    return firms


def prepare(firms):
    rng = random.Random(SEED9)
    cells = collections.defaultdict(list)
    for f in firms:
        f["_e"] = rng.gauss(0, 1)
        cells[(f["시도"], f["산업중분류"], f["기업규모"])].append(f)
    for fs in cells.values():
        fs.sort(key=lambda f: (f["매출액_백만원"], f["번호"]))
        for r, f in enumerate(fs):
            f["_z"] = ND.inv_cdf((r + 0.5) / len(fs))
        f0 = sum(1 for f in fs if f["조직형태"] == "법인기업")
        for f in fs:
            f["_ncorp"] = f0
    return cells


def assign(cells, w, only=None):
    for fs in (cells.values() if only is None else only):
        k = fs[0]["_ncorp"]
        order = sorted(fs, key=lambda f: -(w[f["_g"]] * f["_z"] + f["_e"]))
        for i, f in enumerate(order):
            f["조직형태"] = "법인기업" if i < k else "개인기업"


def share(firms, col, g):
    t = c = 0
    for f in firms:
        if f["_g"] == g:
            t += f[col]
            c += f[col] if f["조직형태"] == "법인기업" else 0
    return c / t if t else None


def targets(name, tbl):
    d = s6.nested(name, tbl)
    return {g: d[(g, "법인기업")] / d[(g, "소계")] for g in S4 if d.get((g, "법인기업")) is not None and d.get((g, "소계"))}


def selftest():
    fs = [{"_g": "소상공인", "_z": ND.inv_cdf((r + 0.5) / 10), "_e": 0.0, "_ncorp": 3, "매출액_백만원": r + 1, "조직형태": ""} for r in range(10)]
    assign({1: fs}, {g: 5.0 for g in S4})
    assert [f["조직형태"] for f in fs].count("법인기업") == 3 and all(f["조직형태"] == "법인기업" for f in fs[-3:])


def fit():
    selftest()
    firms = load()
    before = {g: share(firms, "매출액_백만원", g) for g in S4}
    cells = prepare(firms)
    T = targets("BR11_C002", "DT_BR11_C002")
    w = {g: 0.0 for g in S4}
    note = {}
    for g in S4:
        if g not in T:
            note[g] = "표 없음, 0"
            continue
        lo, hi = 0.0, 6.0
        mine = [fs for fs in cells.values() if any(f["_g"] == g for f in fs)]
        for _ in range(25):
            w[g] = (lo + hi) / 2
            assign(cells, w, mine)
            if share(firms, "매출액_백만원", g) < T[g]:
                lo = w[g]
            else:
                hi = w[g]
        w[g] = (lo + hi) / 2
        note[g] = "맞춤" if hi < 5.99 and lo > 0.01 else "끝값"
    assign(cells, w)
    made = {"w": {g: round(x, 3) for g, x in w.items()}, "맞춤 메모": note,
            "법인 매출 비중(%)_[다시 고르기 전, 뒤, 표]": {g: [round(100 * before[g], 1), round(100 * share(firms, "매출액_백만원", g), 1), round(100 * T[g], 1) if g in T else None] for g in S4},
            "법인 수(바뀌면 안 됨)": sum(f["조직형태"] == "법인기업" for f in firms)}
    io.open(os.path.join(m.HERE, "만든결과9_조직형태.json"), "w", encoding="utf-8").write(json.dumps(made, ensure_ascii=False, indent=1))
    cols = [c for c in firms[0] if not c.startswith("_")]
    with io.open(os.path.join(m.HERE, OUT), "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.DictWriter(fp, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        wr.writerows(firms)
    print("ok", made["w"], made["법인 수(바뀌면 안 됨)"])


def vat(name, cls_obj, keep):
    """부가세 표 -> {칸 이름: 2기 신고인원}, 제조업."""
    out = {}
    for r in v.load(name):
        d = {r["C%d_OBJ_NM" % i]: r["C%d_NM" % i].strip() for i in (1, 2, 3) if "C%d_OBJ_NM" % i in r}
        if r["ITM_NM"] == "신고인원" and d.get("업태별") == "제조업" and d.get("과세기간별") == "2기" and d.get(cls_obj) in keep:
            out[d[cls_obj]] = v.num(r["DT"]) or 0.0
    return out


V2_BINS = [("50백만 미만", 0, 50), ("50백만 이상", 50, 500), ("5억 이상", 500, 1500), ("15억 이상", 1500, 2500), ("25억 이상", 2500, 5000),
           ("50억 이상", 5000, 7500), ("75억 이상", 7500, 10000), ("100억 이상", 10000, 25000), ("250억 이상", 25000, 50000), ("500억 이상", 50000, 1e18)]
V3_BINS = [("1억 이상", 100, 200), ("2억 이상", 200, 500), ("5억 이상", 500, 1000), ("10억 이상", 1000, 2000), ("20억 이상", 2000, 1e18)]


def half_dist(firms, org, bins):
    n = [0] * len(bins)
    for f in firms:
        if f["조직형태"] == org:
            h = f["매출액_백만원"] / 2
            for i, (_, lo, hi) in enumerate(bins):
                if lo <= h < hi:
                    n[i] += 1
    s = sum(n)
    return [x / s for x in n] if s else n


def dist(p, q):
    return 50 * sum(abs(a - b) for a, b in zip(p, q))


def judge():
    with io.open(os.path.join(m.HERE, OUT), encoding="utf-8-sig") as fp:
        new = list(csv.DictReader(fp))
    base = load()
    for f in new:
        f["종사자수"], f["매출액_백만원"] = int(f["종사자수"]), int(f["매출액_백만원"])
        f["_g"] = s6.size4(f)
    TB = targets("BR11_B002", "DT_BR11_B002")
    rows = {}
    for g in S4:
        if g in TB:
            a, b = share(new, "종사자수", g), share(base, "종사자수", g)
            rows[g] = [round(100 * a, 2), round(100 * b, 2), round(100 * TB[g], 2)]
    wins = sum(abs(x[0] - x[2]) < abs(x[1] - x[2]) for x in rows.values())
    tot = lambda fs: 100 * sum(f["종사자수"] for f in fs if f["조직형태"] == "법인기업") / sum(f["종사자수"] for f in fs)
    v1_all = [round(tot(new), 2), round(tot(base), 2)]
    no = all(abs(x[1] - x[2]) < NO_V1 for x in rows.values())
    v1 = {"판정": "판정 불가" if no else "통과" if wins >= 3 else "통과 못 함", "본판이 더 가까운 규모 수": wins, "규모 수": len(rows),
          "법인 종사자 비중(%)_[본판, B0, 표]": rows, "제조업 전체 법인 종사자 비중(%)_[본판, B0]": v1_all,
          "메모": "제조업 전체의 표 값은 규모별 표를 종사자 수로 합쳐 비교함"}
    # 제조업 전체: 규모별 표 비율을 가상의 규모별 종사자 수로 가중해 합침
    emp_g = {g: sum(f["종사자수"] for f in new if f["_g"] == g) for g in rows}
    t_all = sum(emp_g[g] * rows[g][2] for g in rows) / sum(emp_g.values())
    all_ok = abs(v1_all[0] - t_all) < abs(v1_all[1] - t_all)
    v1["제조업 전체 표(규모별 표의 가중)"] = round(t_all, 2)
    if v1["판정"] == "통과" and not all_ok:
        v1["판정"] = "통과 못 함"

    def vcheck(name, obj, bins, org):
        t = vat(name, obj, [b[0] for b in bins])
        tp = [t.get(b[0], 0.0) for b in bins]
        tp = [x / sum(tp) for x in tp]
        pm, pb = half_dist(new, org, bins), half_dist(base, org, bins)
        dm, db = dist(pm, tp), dist(pb, tp)
        verdict = "판정 불가" if db < NO_DIST else "통과" if dm < db and (db - dm) >= db / 3 else "통과 못 함"
        return {"판정": verdict, "분포 거리(%p)_[본판, B0]": [round(dm, 2), round(db, 2)], "칸": [b[0] for b in bins],
                "본판%": [round(100 * x, 1) for x in pm], "B0%": [round(100 * x, 1) for x in pb], "표%": [round(100 * x, 1) for x in tp]}
    v2 = vcheck("NTS_VAT_법인_2024", "과세표준규모별", V2_BINS, "법인기업")
    v3 = vcheck("NTS_VAT_개인_2023", "과세표준규모별", V3_BINS, "개인기업")   # 이 표는 2024년 값이 없어(KOSIS 오류 30) 2023년을 씀(받을 때 고침)
    out = {"V1 법인 종사자 비중(B002)": v1, "V2 법인 부가세 과세표준 분포": v2, "V3 개인 일반사업자 부가세 과세표준 분포(반기 1억 이상)": v3}
    io.open(os.path.join(m.HERE, "검증13_조직형태.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok", v1["판정"], v2["판정"], v3["판정"])


if __name__ == "__main__":
    {"fit": fit, "judge": judge}[sys.argv[1]]()
