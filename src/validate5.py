# -*- coding: utf-8 -*-
"""5단계: 실행 안 했던 「다른 통계로 하는 매출 검증」.
견줄 통계는 광업제조업조사 2024(국가데이터처). 이 파일은 출하액 값을 받기 전에 방법과 잣대를 적어 커밋함.
값을 받기 전에 본 것은 개수뿐임(scope5.py: 기업체수·시도별 사업체수 계).

먼저 알아 둘 것(범위가 다름 — 검증5_범위대조.json, 통계설명자료 승인번호 101009)
- 광업제조업조사는 「종사자 10인 이상 광업·제조업 사업체」 조사. 기업체 표는 그 사업체를 기업으로 묶은 것으로 보임
  (묶는 방법은 설명자료에 없음 = 미확인). 제조업 기업체수 68,340 대 가상 기업(종사자 10명 이상) 75,910.
  규모가 클수록 벌어짐(10~19명 0.93배 → 500명 이상 0.55배).
- 출하액은 매출액이 아님(제품출하 + 부산물·폐품 + 임가공 + 수리 수입. 상품 매출·그 밖의 영업수입은 빠짐).
- 그래서 금액의 크기나 기업 수를 맞대지 않고 「모양」만 견줌. 아래 A는 참고, B가 ①(지역 차이 빌리기)을 볼 수 있는 하나뿐인 잣대.

A (참고) 업종별로 「규모가 클수록 1인당 매출이 얼마나 커지는가」 — 전국, 기업체 표(DT_1FJY1109)
- 시도 축이 없어서 「배수 없음」과 「올해 것」이 거의 같게 나옴. ①을 지지도 반박도 못 함. 2단계의 뼈대(종사자·매출 관계)를 보는 것.
- 업종마다 종사자 규모 8칸(10~19 … 1000명 이상)에서, 표의 종사자 몫 × 가상 기업의 「칸별 1인당 매출」로 출하액 몫을 짐작해
  표의 출하액 몫과의 거리를 잼. 견줄 바닥선은 「1인당 출하액이 규모와 무관하다」(출하액 몫 = 종사자 몫).
- 잣대 A: 쓸 수 있는 업종의 3분의 2 이상에서 바닥선보다 가깝고, 제조업 계에서도 가까우면 「모양을 잡음(참고)」.
- 가려진 칸은 그 칸을 빼고 다시 비율을 냄(빼기로 풀지 않음). 쓸 칸이 4개 미만인 업종은 뺌. 업종 미상 묶음은 제조업 계에만 들어감.

B 시도별 지역 차이 — 사업체 표(DT_1FS1103 「시도 × 출하액 규모」, 제조업 계, 10명 이상). 기업생멸이 아닌 통계.
- 3단계 뒤에 본 것(posthoc3)과 같은 꼴: (시도 − 전국)의 비율 차이를 표와 가상 기업에서 구해 견줌. 못 잡은 양 = 차이의 절댓값 합의 절반(%p).
- 가상 기업은 종사자 10명 이상인 기업을 매출액으로 나눔. 칸은 배수가 움직일 수 있는 경계(10억·100억)로만 묶은 3칸:
  10억 미만 / 10억~100억 / 100억 이상. (표의 9칸 거리는 참고로만 적음: 더 잘게 나눈 칸은 배수가 건드리지 않음)
- 판 넷: 차이 없음(시도 = 전국) / 배수 없음 / 작년 것 / 올해 것.
- 가려낼 힘(값을 받기 전에 계산, make 단계): 「배수 없음」과 「올해 것」의 지역 차이가 17개 시도 평균 0.5%p 미만으로만 다르면
  이 잣대로는 가려낼 수 없다고 보고 판정을 내지 않음.
- 잣대 B: 「올해 것」이 「배수 없음」보다 못 잡은 양이 작은 시도가 17곳 가운데 13곳 이상이고 평균도 작으면 「고친 판에 유리」.
  4곳 이하이고 평균이 크면 「고친 판에 불리」. 그 사이는 「가려내지 못함」.
- 한계: 표는 사업체 기준이고 공장이 있는 시도로 셈(가상 기업은 기업 기준). 출하액은 매출액이 아님. 유리하게 나와도
  「사업체 기준 출하액의 지역 차이와 같은 쪽」이라는 뜻까지임.

실행: python validate5.py make    (판 셋을 다시 만들어 가상 기업 쪽 집계만 저장 — 표의 값 없이 돌아감)
      python validate5.py judge   (표의 값을 받은 뒤)
"""
import collections, csv, hashlib, io, json, os, sys, time
import make_firms as m
import make_firms2 as g
import validate2 as v
import all_regions as a
import make_firms3 as f3

J = lambda name: json.load(io.open(os.path.join(m.HERE, name), encoding="utf-8"))
num = lambda s: None if s in ("", "-", "*", "X", None) else float(s)
EDGE9 = [500, 1000, 5000, 10000, 30000, 40000, 100000, 500000]      # 백만원: 표의 출하액 규모 9칸 경계
TO3 = [0, 0, 1, 1, 2, 2, 2, 2, 2]                                     # 9칸 -> 10억 미만 / 10억~100억 / 100억 이상
EMP8 = [10, 20, 50, 100, 200, 300, 500, 1000]
REG = {"11": "서울", "21": "부산", "22": "대구", "23": "인천", "24": "광주", "25": "대전", "26": "울산", "29": "세종", "31": "경기",
       "32": "강원", "33": "충북", "34": "충남", "35": "전북", "36": "전남", "37": "경북", "38": "경남", "39": "제주"}
bin_of = lambda x, edges: sum(x >= e for e in edges)
half = lambda xs, ys: round(50 * sum(abs(x - y) for x, y in zip(xs, ys)), 2)


def share(xs):
    s = float(sum(xs))
    return [x / s for x in xs]


def sig(rows):
    """기업 묶음이 같은지 보는 지문(순서와 번호는 보지 않음)."""
    h = hashlib.sha256()
    for line in sorted("%s,%s,%s,%s,%s" % r for r in rows):
        h.update(line.encode("utf-8"))
    return h.hexdigest()[:16]


def make():
    t0 = time.time()
    model = m.Model(m.load())
    N, E, S = a.br11("A001"), a.br11("B001"), a.br11("C001")
    regions = sorted(r for r in N if r != "전국")
    assert set(regions) == set(REG.values())
    for reg in regions:
        for code in m.NAMES:
            for tab in (N, E, S):
                tab[reg].setdefault(code, dict.fromkeys(m.A1, 0))
    plain = {reg: (N[reg], E[reg], S[reg]) for reg in regions}
    cells = {reg: f3.sme_cells(g.with_unknown(plain[reg])[0]) for reg in regions}
    row_sum = [sum(n for _, n, _ in cells[reg]) for reg in regions]
    nat5 = [0.0] * 5
    for j, x in enumerate(model.sal_n[0]):
        nat5[v.S1_SAL[j]] += x
    col_sum = [x * sum(row_sum) / sum(nat5) for x in nat5]
    mults = {"배수 없음": {reg: None for reg in regions}}
    for name, src in (("작년 것", "BD2023_매출액규모_기업수"), ("올해 것", "BD_매출액규모_기업수")):
        bd = a.bd_all(src, v.BD_SAL, 5)
        fitted = f3.ipf([bd[reg] for reg in regions], row_sum, col_sum)
        mults[name] = {reg: f3.solve_mult(model, cells[reg], v.share(row))[0] for reg, row in zip(regions, fitted)}
    out = {"판": {}}
    for name in mults:
        by_reg, by_ind, keys = {}, collections.defaultdict(lambda: [[0, 0, 0] for _ in EMP8]), []
        for k, reg in enumerate(regions):
            firms = g.generate(rows3=plain[reg], seed=f3.SEED3 + k, region=reg, unknown=True, sal_mult=mults[name][reg])[0]
            c9 = [0] * 9
            for f in firms:
                e, s = f["종사자수"], f["매출액_백만원"]
                if name == "올해 것":
                    keys.append((f["시도"], f["산업중분류"], f["기업규모"], e, s))
                if e >= 10:
                    c9[bin_of(s, EDGE9)] += 1
                    b = bin_of(e, EMP8) - 1
                    for code in ("C", "C" + f["산업중분류"]):
                        cell = by_ind[code][b]
                        cell[0] += 1; cell[1] += e; cell[2] += s
            by_reg[reg] = c9
        out["판"][name] = {"시도별 10명 이상 기업 수(매출 9칸)": by_reg, "업종별 종사자 8칸 [기업 수, 종사자, 매출 백만원]": dict(by_ind)}
        if keys:
            saved = [(f["시도"], f["산업중분류"], f["기업규모"], int(f["종사자수"]), int(f["매출액_백만원"]))
                     for f in csv.DictReader(io.open(os.path.join(m.HERE, "가상기업_제조업_전국.csv"), encoding="utf-8-sig"))]
            out["다시 만든 「올해 것」이 저장된 파일과 같은가"] = [sig(keys), sig(saved), sig(keys) == sig(saved)]
        print(name, "끝", round(time.time() - t0), "초", flush=True)
    d = {name: diffs(out["판"][name]["시도별 10명 이상 기업 수(매출 9칸)"]) for name in mults}
    sep = [half(d["올해 것"][reg], d["배수 없음"][reg]) for reg in regions]
    out["B 가려낼 힘: 「배수 없음」과 「올해 것」의 지역 차이가 다른 정도(%p, 17개 시도 평균)"] = round(sum(sep) / len(sep), 2)
    out["B 가려낼 힘: 시도별"] = dict(zip(regions, sep))
    out["B 판정을 낼 수 있는가(0.5%p 이상)"] = sum(sep) / len(sep) >= 0.5
    io.open(os.path.join(m.HERE, "검증5_가상집계.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok", flush=True)


def diffs(by_reg, to=TO3, k=3):
    """시도별 (시도 − 전국) 비율 차이. by_reg: {시도: 9칸 개수}(전국 줄이 없으면 시도 합)."""
    fold = lambda xs: [sum(x for x, j in zip(xs, to) if j == i) for i in range(k)]
    nat = share(fold(by_reg.get("전국") or [sum(c[i] for c in by_reg.values()) for i in range(9)]))
    return {reg: [x - y for x, y in zip(share(fold(c)), nat)] for reg, c in by_reg.items() if reg != "전국"}


def judge():
    syn = J("검증5_가상집계.json")
    out = {"다시 만든 「올해 것」이 저장된 파일과 같은가": syn["다시 만든 「올해 것」이 저장된 파일과 같은가"]}
    # ---- B
    tab, dropped = collections.defaultdict(lambda: [0.0] * 9), set()
    for r in J("kosis_raw/MM_사업체수_시도x출하액규모.json"):
        if r["C2"] != "C" or r["C3"] == "00":
            continue
        reg = "전국" if r["C1"] == "00" else REG[r["C1"]]
        x = num(r["DT"])
        if x is None and r["DT"] != "-":
            dropped.add(reg)
        tab[reg][int(r["C3"]) - 11] += x or 0.0
    regions = [r for r in sorted(REG.values()) if r not in dropped]
    B = {"가려진 칸이 있어 뺀 시도": sorted(dropped), "판정을 낼 수 있는가(값을 받기 전에 계산)": syn["B 판정을 낼 수 있는가(0.5%p 이상)"],
         "가려낼 힘(%p)": syn["B 가려낼 힘: 「배수 없음」과 「올해 것」의 지역 차이가 다른 정도(%p, 17개 시도 평균)"]}
    for label, to, k in (("3칸(잣대)", TO3, 3), ("9칸(참고)", list(range(9)), 9)):
        d_tab = diffs(dict(tab), to, k)
        miss = {"차이 없음": {reg: half(d_tab[reg], [0] * k) for reg in regions}}
        for name, p in syn["판"].items():
            d = diffs(p["시도별 10명 이상 기업 수(매출 9칸)"], to, k)
            miss[name] = {reg: half(d[reg], d_tab[reg]) for reg in regions}
        mean = {name: round(sum(x.values()) / len(x), 2) for name, x in miss.items()}
        wins = {name: sum(miss[name][reg] < miss["배수 없음"][reg] for reg in regions) for name in ("작년 것", "올해 것")}
        B[label] = {"못 잡은 양 평균(%p)": mean, "배수 없음보다 작은 시도 수": wins, "시도 수": len(regions), "시도별": miss}
    n, w, mean = B["3칸(잣대)"]["시도 수"], B["3칸(잣대)"]["배수 없음보다 작은 시도 수"]["올해 것"], B["3칸(잣대)"]["못 잡은 양 평균(%p)"]
    if not B["판정을 낼 수 있는가(값을 받기 전에 계산)"]:
        B["판정"] = "가려낼 수 없음(두 판의 차이가 작음)"
    elif w >= 13 and mean["올해 것"] < mean["배수 없음"]:
        B["판정"] = "고친 판에 유리"
    elif w <= 4 and mean["올해 것"] > mean["배수 없음"]:
        B["판정"] = "고친 판에 불리"
    else:
        B["판정"] = "가려내지 못함"
    out["B"] = B
    # ---- A
    T = collections.defaultdict(lambda: {"n": [None] * 8, "emp": [None] * 8, "ship": [None] * 8})
    for fname, key in (("MM_기업체수_산업x종사자규모", "n"), ("MM_종사자수_산업x종사자규모", "emp"), ("MM_출하액_산업x종사자규모", "ship")):
        for r in J("kosis_raw/%s.json" % fname):
            code = r["C1"]
            if (code == "C" or (len(code) == 3 and code[0] == "C")) and r["C2"] != "0":
                T[code][key][int(r["C2"]) - 2] = num(r["DT"])
    A = {"업종별": {}}
    for name in ("배수 없음", "올해 것"):
        S = syn["판"][name]["업종별 종사자 8칸 [기업 수, 종사자, 매출 백만원]"]
        rows, wins = {}, 0
        for code in sorted(T):
            t, s = T[code], S.get(code)
            use = [b for b in range(8) if s and t["emp"][b] and t["ship"][b] and s[b][1] > 0]
            if len(use) < 4:
                continue
            ship, emp = share([t["ship"][b] for b in use]), share([t["emp"][b] for b in use])
            pred = share([e * s[b][2] / s[b][1] for e, b in zip(emp, use)])
            rows[code] = [half(pred, ship), half(emp, ship), len(use)]
            wins += code != "C" and rows[code][0] < rows[code][1]
        k = len(rows) - ("C" in rows)
        A[name] = {"바닥선보다 가까운 업종 수": wins, "쓴 업종 수": k, "제조업 계 [가상, 바닥선]": rows.get("C", [None, None])[:2],
                   "업종 평균 [가상, 바닥선]": [round(sum(x[i] for c, x in rows.items() if c != "C") / k, 2) for i in (0, 1)],
                   "판정(참고)": "모양을 잡음" if wins * 3 >= k * 2 and rows["C"][0] < rows["C"][1] else "모양을 못 잡음"}
        A["업종별"][name] = rows
    S = syn["판"]["올해 것"]["업종별 종사자 8칸 [기업 수, 종사자, 매출 백만원]"]["C"]
    tc = T["C"]
    A["크기(범위가 달라 잣대 아님)_[표 ÷ 가상]"] = {
        "기업 수": round(sum(x or 0 for x in tc["n"]) / sum(x[0] for x in S), 3),
        "종사자": round(sum(x or 0 for x in tc["emp"]) / sum(x[1] for x in S), 3),
        "출하액 ÷ 매출액": round(sum(x or 0 for x in tc["ship"]) / sum(x[2] for x in S), 3),
        "출하액 단위": sorted({r["UNIT_NM"] for r in J("kosis_raw/MM_출하액_산업x종사자규모.json")})}
    out["A"] = A
    io.open(os.path.join(m.HERE, "검증5_결과.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok")


if __name__ == "__main__":
    {"make": make, "judge": judge}[sys.argv[1]]()
