# -*- coding: utf-8 -*-
"""5단계 범위 대조(값을 받기 전): 광업제조업조사의 기업체수·사업체수가 기본통계·가상 기업의 「종사자 10명 이상」과 얼마나 같은 범위인지.
출하액·출하액 규모별 값은 여기서 받지도 읽지도 않는다(개수만)."""
import collections, csv, io, json, os

D = os.path.dirname(os.path.abspath(__file__))
J = lambda name: json.load(io.open(os.path.join(D, "kosis_raw", name), encoding="utf-8"))
num = lambda s: None if s in ("", "-", "*", "X", None) else float(s)

BANDS = ["10~19", "20~49", "50~99", "100~199", "200~299", "300~499", "500 이상"]
MM_BAND = {"2": 0, "3": 1, "4": 2, "5": 3, "6": 4, "7": 5, "8": 6, "9": 6}   # 광업제조업조사 종사자규모 코드


def band(n):
    for i, lo in enumerate((10, 20, 50, 100, 200, 300, 500)):
        if n < lo:
            return i - 1
    return 6


def main():
    out = {}
    # 광업제조업조사 기업체수: 제조업 계(C)와 중분류(C10~C34)
    mm = collections.defaultdict(lambda: [0.0] * 7)
    mm_tot = {}
    for r in J("MM_기업체수_산업x종사자규모.json"):
        a, b, v = r["C1"], r["C2"], num(r["DT"])
        if not (a == "C" or (len(a) == 3 and a[0] == "C")) or v is None:
            continue
        if b == "0":
            mm_tot[a] = v
        elif b in MM_BAND:
            mm[a][MM_BAND[b]] += v
    # 가상 기업(전국, 올해 것): 종사자 10명 이상인 기업 수 — 기본통계 합계에 맞춘 것이라 기본통계 쪽 수로 봄
    syn = collections.defaultdict(lambda: [0] * 7)
    reg = collections.Counter()
    for f in csv.DictReader(io.open(os.path.join(D, "가상기업_제조업_전국.csv"), encoding="utf-8-sig")):
        n = int(f["종사자수"])
        if n >= 10:
            syn["C"][band(n)] += 1
            syn["C" + f["산업중분류"]][band(n)] += 1
            reg[f["시도"]] += 1
    out["광업제조업조사 기업체수(제조업, 종사자 규모별)"] = dict(zip(BANDS, mm["C"]))
    out["가상 기업 수(제조업, 종사자 10명 이상, 종사자 규모별)"] = dict(zip(BANDS, syn["C"]))
    out["비(광업제조업조사 ÷ 가상)"] = {b: round(x / y, 3) if y else None for b, x, y in zip(BANDS, mm["C"], syn["C"])}
    out["합계_[광업제조업조사, 가상]"] = [mm_tot.get("C"), sum(syn["C"])]
    out["업종별 합계 비(광업제조업조사 ÷ 가상)"] = {k: round(sum(mm[k]) / sum(syn[k]), 3) for k in sorted(mm) if k != "C" and sum(syn[k])}
    # 사업체수(시도별 계) 대 가상 기업 수(10명 이상)
    est = {r["C1_NM"]: num(r["DT"]) for r in J("MM_사업체수_시도_계.json")}
    out["사업체수(시도별, 10명 이상)"] = est
    out["가상 기업 수(시도별, 10명 이상)"] = dict(reg)
    io.open(os.path.join(D, "검증5_범위대조.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok")


if __name__ == "__main__":
    main()
