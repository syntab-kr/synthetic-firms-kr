# -*- coding: utf-8 -*-
"""15단계: 소상공인에게 성향 일곱 열을 붙임.
입력은 14단계 판(새 뼈대 + 대표자 열, 가상기업_제조업_2024_조직형태_대표자.csv), 결과는 새 파일. 공개판은 그대로.
이 파일은 표의 값을 받기 전에 적어 둠. 어느 표·열을 고를지와 문턱은 만든 사람의 판단.

붙이는 것(규모가 소상공인인 기업만: 10단계 규모 네 칸의 「소상공인」, 가려 합친 소기업은 종사자 10명 미만이면 소상공인)
  재료: 소상공인실태조사(등록기반, 2023년~ 묶음의 가장 최근 해) 「시도/산업중분류별」 표, 한 가지만 고르는 답만.
  사업장운영장소   DT_3ME0103  사무실·상가·공장 등 / 가구 내(간판 있음) / 가구 내(간판 없음)
  창업형태         DT_3ME0107  신규창업 / 인수창업 / 가업승계
  창업동기         DT_3ME0112  취업이 어려워서 / 직접 경영하고 싶어서 / 수입이 더 많을 것 같아서 / 기타
  사업장점유형태   DT_3ME0130  소유 / 임차
  전자상거래실적   DT_3ME0145  예 / 아니오
  향후운영계획     DT_3ME0154  계속운영 / 사업전환 / 폐업 후 임금근로자 희망 / 폐업 및 은퇴
  승계여부         DT_3ME0155  예 / 아니오 — 향후운영계획이 「계속운영」인 기업에만(표 이름이 「계속 운영 시」)
뽑는 법(값을 받은 뒤, 판정을 보기 전에 고침 — 처음 적어 둔 판은 시도 × 업종 칸이 있다고 보았음):
  받아 보니 표 이름과 달리 시도별 값은 대분류(제조업 전체)까지만 있고 업종(중분류)별 값은 전국에만 있음.
  그래서 기업을 (시도, 업종) 묶음으로 나누고 「시도별 제조업」과 「전국 업종별」 두 표의 답 비율에 함께 맞춘 확률로 뽑음
  (10단계의 rake_multi, 시작은 전국 제조업 비율). 표에 없는 업종(11·12·18·19·21·31·34·미상)은 시도 표만 맞춤.
  승계여부는 향후운영계획이 「계속운영」인 기업만을 묶음 수로 씀.
  **한 칸 안에서 열끼리, 그리고 매출·종사자·업력·대표자 열과 무관하게 뽑음(가정).** 표 하나가 곧 그 열이라 따로 검증할 표가 없음(검증 없음).
잣대
  P1(모집단 대조): 표 「주요지표」(DT_3ME0100)의 소상공인 기업체 수로 ① 시도 17칸 분포 ② 전국 업종(18갈래 + 그 밖) 분포를 가상 소상공인과 견줌.
     둘 다 분포 거리(½Σ|차|)가 5%p 이하면 「같은 모집단으로 보고 붙여도 됨」. 넘으면 붙인 열에 단서를 달고 결과에 적음.
  P2(보고): 「매출액규모별 기업체수 비율」(DT_3ME0142) 네 칸 대 가상 소상공인의 매출 분포(뼈대 확인), 전국과 시도 평균 거리.
  P3(보고): 「대표자 성별 기업체수」(DT_3ME0101): 시도 × 업종 칸이 없어 시도별 소상공인 여성 대표 비율만, 14단계 성별(기본통계 A011로 맞춘 것)과 견줌
     (두 조사가 같은 말을 하는지: 시도 지역 차이의 상관과 평균 차). 10·14단계 판정은 바꾸지 않음.

28단계(2026-11-29, 전문·과학·기술 서비스업 M, SYNTH_SECTOR=M. 붙이기 전에 적어 커밋함): 같은 표·같은 뽑는 법·같은 잣대(P1 5%p, P2·P3 보고).
  표의 업종 줄은 M(17개 시도)과 중분류 71·72·73. 70(연구개발업)은 표에 없어 시도 표만 맞춤(제조업의 「표에 없는 업종」과 같음). 결과 이름 끝에 _M.

실행: python make_firms10.py
"""
import collections, csv, io, json, os, random
import make_firms as m
import validate2 as v
import make_firms6 as s6
import all_regions as a

SEED10 = m.SEED + 10
IN, OUT = s6.PREFIX + "_조직형태_대표자.csv", s6.PREFIX + "_소상공인.csv"
COLS = [("사업장운영장소", "SC_0103", ["사무실 상가 공장 등", "가구 내(간판 있음)", "가구 내(간판 없음)"]),
        ("창업형태", "SC_0107", ["신규창업", "인수창업", "가업승계"]),
        ("창업동기", "SC_0112", ["임금근로자로 취업이 어려워서", "자신만의 사업을 직접 경영하고 싶어서", "수입이 더 많을 것 같아서", "기타"]),
        ("사업장점유형태", "SC_0130", ["소유", "임차"]),
        ("전자상거래실적", "SC_0145", ["예", "아니오"]),
        ("향후운영계획", "SC_0154", ["계속운영", "사업전환", "폐업 후 임금근로자 희망", "폐업 및 은퇴"]),
        ("승계여부", "SC_0155", ["예", "아니오"])]
GROUPS = ["10", "13", "14", "15", "16", "17", "20", "22", "23", "24", "25", "26", "27", "28", "29", "30", "32", "33"]
LETTER = "C"
if s6.SECTOR == "M":   # 28단계
    GROUPS, LETTER = ["71", "72", "73"], "M"
P1_MAX = 5.0


def table(name, labels=None):
    """-> {(시도 짧은 이름 또는 '전국', 'C' 또는 '10'): {항목 이름: 값}} 제조업만."""
    out = collections.defaultdict(dict)
    for r in v.load(name):
        code = r["C2"]
        if not (code == LETTER or (code.startswith(LETTER) and code[1:].isdigit())):
            continue
        s = "전국" if r["C1"] == "00" else a.short(r["C1_NM"])
        x = v.num(r["DT"])
        if x is not None:
            out[(s, "C" if code == LETTER else code[1:])][r["ITM_NM"].strip()] = x   # 업종 계는 늘 "C" 열쇠(M도)
    return out


def shares(T, labels):
    sh = {}
    for k, d in T.items():
        vals = [d.get(l) for l in labels]
        if all(x is not None for x in vals) and sum(vals) > 0:
            sh[k] = [x / sum(vals) for x in vals]
    return sh


def pick_cell(sh, s, i):
    for k in ((s, i), (s, "C"), ("전국", i), ("전국", "C")):
        if k in sh:
            return k
    raise KeyError((s, i))


def is_micro(f):
    return s6.size4(f) == "소상공인"


def group(i):
    return i if i in GROUPS else "그 밖"


def selftest():
    sh = {("서울", "C"): [0.5, 0.5], ("전국", "10"): [1.0, 0.0]}
    assert pick_cell(sh, "서울", "10") == ("서울", "C") and pick_cell(sh, "부산", "10") == ("전국", "10")


def main():
    selftest()
    firms = s6.load_firms(IN)
    micro = [f for f in firms if is_micro(f)]
    rng = random.Random(SEED10)
    used, years = {}, {}
    for f in firms:
        f["_ig"] = f["산업중분류"] if f["산업중분류"] in GROUPS else "그 밖"
    for col, name, labels in COLS:
        raw = v.load(name)
        years[col] = sorted({r["PRD_DE"] for r in raw})
        sh = shares(table(name), labels)
        for f in firms:
            f[col] = ""
        target = [f for f in micro if col != "승계여부" or f["향후운영계획"] == "계속운영"]
        groups = collections.Counter((f["시도"], f["_ig"]) for f in target)
        t_s = {k[0]: sh[k] for k in sh if k[0] != "전국" and k[1] == "C"}
        t_i = {k[1]: sh[k] for k in sh if k[0] == "전국" and k[1] in GROUPS}
        p, miss = s6.rake_multi(groups, [(lambda k: k[0], t_s), (lambda k: k[1], t_i)], sh[("전국", "C")])
        for f in target:
            f[col] = labels[m.pick(m.cum(p[(f["시도"], f["_ig"])]), rng.random())]
        got = [round(100 * sum(f[col] == l for f in target) / len(target), 1) for l in labels]
        used[col] = {"답": labels, "가상 %": got, "표 전국 제조업 %": [round(100 * x, 1) for x in sh[("전국", "C")]],
                     "맞춘 뒤 칸별 최대 차(%p)": miss, "맞춘 시도 칸 수": len(t_s), "맞춘 업종 칸 수": len(t_i), "붙인 기업 수": len(target)}
    # P1 모집단 대조
    T = table("SC_0100")
    t_s = {k[0]: d["기업체 수"] for k, d in T.items() if k[0] != "전국" and k[1] == "C" and "기업체 수" in d}
    t_i = {k[1]: d["기업체 수"] for k, d in T.items() if k[0] == "전국" and k[1] in GROUPS and "기업체 수" in d}
    t_i["그 밖"] = T[("전국", "C")]["기업체 수"] - sum(t_i.values())
    syn_s = collections.Counter(f["시도"] for f in micro)
    syn_i = collections.Counter(f["_ig"] for f in micro)
    dd = lambda A, B: 50 * sum(abs(A.get(k, 0) / sum(A.values()) - B.get(k, 0) / sum(B.values())) for k in set(A) | set(B))
    d1s, d1i = dd(syn_s, t_s), dd(syn_i, t_i)
    p1 = {"판정": "같은 모집단으로 봄" if max(d1s, d1i) <= P1_MAX else "단서 필요", "분포 거리(%p)_[시도, 업종]": [round(d1s, 2), round(d1i, 2)],
          "기업 수_[가상 소상공인, 표]": [len(micro), round(T[("전국", "C")]["기업체 수"])], "표 시점": sorted({r["PRD_DE"] for r in v.load("SC_0100")}),
          "업종별 몫(%)_[가상, 표]": {k: [round(100 * syn_i[k] / len(micro), 1), round(100 * t_i[k] / sum(t_i.values()), 1)] for k in GROUPS + ["그 밖"]}}
    # P2 매출 분포(뼈대 확인)
    bins = [("5천만원 미만", 0, 50), ("5천만원~1억원 미만", 50, 100), ("1억원~2억원 미만", 100, 200), ("2억원 이상", 200, 1e18)]
    S2 = shares(table("SC_0142"), [b[0] for b in bins])

    def syn_dist(fs):
        n = [sum(1 for f in fs if lo <= f["매출액_백만원"] < hi) for _, lo, hi in bins]
        return [x / sum(n) for x in n]
    nat = syn_dist(micro)
    by_s = {s: syn_dist([f for f in micro if f["시도"] == s]) for s in {f["시도"] for f in micro}}
    dd = {s: 50 * sum(abs(x - y) for x, y in zip(by_s[s], S2[(s, "C")])) for s in by_s if (s, "C") in S2}
    p2 = {"칸": [b[0] for b in bins], "전국_[가상%], [표%]": [[round(100 * x, 1) for x in nat], [round(100 * x, 1) for x in S2[("전국", "C")]]],
          "전국 거리(%p)": round(50 * sum(abs(x - y) for x, y in zip(nat, S2[("전국", "C")])), 2), "시도 평균 거리(%p)": round(sum(dd.values()) / len(dd), 2)}
    # P3 성별: 시도별 소상공인 여성 대표 비율, 14단계(본판 확률) 대 실태조사
    P = json.load(io.open(os.path.join(m.HERE, "만든결과6_확률_조직형태%s.json" % s6.SUF), encoding="utf-8"))
    Pm = {tuple(k): x for k, x in P["main"]}
    G = shares(table("SC_0101"), ["성별_남자", "성별_여자"])
    q = collections.defaultdict(lambda: [0.0, 0])
    for f in micro:
        q[f["시도"]][0] += Pm[f["_key"]]
        q[f["시도"]][1] += 1
    regs = sorted(s for s in q if (s, "C") in G)
    qs = [100 * q[s][0] / q[s][1] for s in regs]
    gs = [100 * G[(s, "C")][1] for s in regs]
    qn, gn = 100 * sum(q[s][0] for s in q) / sum(q[s][1] for s in q), 100 * G[("전국", "C")][1]
    dq, dg = [x - qn for x in qs], [x - gn for x in gs]
    mx, my = sum(dq) / len(dq), sum(dg) / len(dg)
    cor = sum((x - mx) * (y - my) for x, y in zip(dq, dg)) / (sum((x - mx) ** 2 for x in dq) * sum((y - my) ** 2 for y in dg)) ** 0.5
    p3 = {"전국 여성 대표 %_[14단계 소상공인, 실태조사]": [round(qn, 1), round(gn, 1)], "시도 지역 차이의 상관": round(cor, 2),
          "시도별 여성 %_[14단계, 실태조사]": {s: [round(x, 1), round(y, 1)] for s, x, y in zip(regs, qs, gs)}}
    out = {"붙인 열": used, "표 시점": years, "P1 모집단 대조": p1, "P2 매출 분포(보고)": p2, "P3 성별 지역 차이(보고, 소상공인)": p3,
           "소상공인 수": len(micro)}
    io.open(os.path.join(m.HERE, "만든결과10_소상공인%s.json" % s6.SUF), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    cols = [c for c in firms[0] if not c.startswith("_")]
    with io.open(os.path.join(m.HERE, OUT), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(firms)
    print("ok", len(micro), p1["판정"], p1["분포 거리(%p)_[시도, 업종]"])


if __name__ == "__main__":
    main()
