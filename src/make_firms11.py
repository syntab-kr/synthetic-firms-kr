# -*- coding: utf-8 -*-
"""17단계: 대표자 나이와 업력·향후 계획을 논리 제약으로 엮음.
입력 15단계 판(가상기업_제조업_2024_소상공인.csv), 결과 새 파일. 돌리기 전에 적어 둠. 제약과 문턱은 만든 사람의 판단.

제약(소상공인만: 창업형태·향후운영계획이 있는 기업. 규칙은 16단계 persona_check.py의 R1·R2와 같음)
  C1 신규창업이면 업력의 아래 끝 ≤ 대표자 나이의 위 끝 − 18 (18살 전에 창업하지 않음). 60세 이상은 늘 됨.
  C2 향후운영계획이 「폐업 및 은퇴」이면 대표자가 40대 이상.
하는 법: 같은 묶음(시도 × 중분류 × 규모 네 칸) 안에서 제약을 어긴 기업의 대표자연령대를 다른 기업과 맞바꿈.
  맞바꾼 뒤 두 기업 모두 제약을 지켜야 함. 맞바꿀 상대는 묶음 안에서 나이가 위인 기업부터 찾음(씨앗 고정으로 섞은 차례).
  묶음 안 연령대 수는 그대로이므로 10·14단계에서 맞춘 규모별·시도별·업종별 연령 비율은 바뀌지 않음.
  대표자성별과 다른 열은 바꾸지 않음. 소상공인이 아닌 기업은 손대지 않음.
잣대
  S1: 제약을 어긴 기업이 C1·C2 각각 소상공인의 0.1% 이하로 줄어듦(못 줄인 수는 적음).
  S2(검사): 묶음마다 연령대 수가 같음, 다른 열은 한 칸도 바뀌지 않음 — 어기면 멈춤.
  보고: 업력 구간별 대표자 평균 나이(구간 가운데 값)의 전후, 맞바꾼 수, 16단계 R3(집에서 5명 이상)는 그대로임.

실행: python make_firms11.py
"""
import collections, csv, io, json, os, random
import make_firms as m
import make_firms6 as s6
import persona_check as pc

SEED11 = m.SEED + 12
IN, OUT = s6.PREFIX + "_소상공인.csv", s6.PREFIX + "_소상공인2.csv"
AGES = ["30세 미만", "30대", "40대", "50대", "60세 이상"]
MID_AGE = {"30세 미만": 25, "30대": 35, "40대": 45, "50대": 55, "60세 이상": 67}
LIMIT = 0.1
sz = lambda f: s6.size4(dict(f, 종사자수=int(f["종사자수"])))   # 파일에서 읽은 종사자수는 글자


def ok(f, age):
    top = pc.AGE_TOP.get(age)
    if f["창업형태"] == "신규창업" and top is not None and pc.FIRM_LO[f["업력"]] > top - 18:
        return False
    if f["향후운영계획"] == "폐업 및 은퇴" and age in ("30세 미만", "30대"):
        return False
    return True


def fix(fs, rng):
    """한 묶음 안에서 맞바꿈. -> 맞바꾼 수."""
    n = 0
    order = fs[:]
    rng.shuffle(order)
    for f in order:
        if ok(f, f["대표자연령대"]):
            continue
        a = AGES.index(f["대표자연령대"])
        for g in sorted(order, key=lambda g: -AGES.index(g["대표자연령대"])):
            if AGES.index(g["대표자연령대"]) <= a:
                break
            if ok(f, g["대표자연령대"]) and ok(g, f["대표자연령대"]):
                f["대표자연령대"], g["대표자연령대"] = g["대표자연령대"], f["대표자연령대"]
                n += 1
                break
    return n


def selftest():
    mk = lambda age, yr, plan="계속운영": {"대표자연령대": age, "업력": yr, "창업형태": "신규창업", "향후운영계획": plan}
    fs = [mk("30세 미만", "15년초과~20년 이하"), mk("60세 이상", "1년 이하"), mk("30대", "1년 이하", "폐업 및 은퇴"), mk("50대", "3년초과~5년 이하")]
    n = fix(fs, random.Random(1))
    assert n == 2 and all(ok(f, f["대표자연령대"]) for f in fs)
    assert sorted(f["대표자연령대"] for f in fs) == sorted(["30세 미만", "60세 이상", "30대", "50대"])


def main():
    selftest()
    with io.open(os.path.join(m.HERE, IN), encoding="utf-8-sig") as fp:
        firms = list(csv.DictReader(fp))
    before = [dict(f) for f in firms]
    micro = [f for f in firms if f["창업형태"]]
    bad0 = {c: sum(1 for f in micro if not pc_rule(f, c)) for c in ("C1", "C2")}
    mean_by = lambda fs: {y: round(sum(MID_AGE[f["대표자연령대"]] for f in fs if f["업력"] == y) / max(1, sum(1 for f in fs if f["업력"] == y)), 1) for y in m.AGE}
    m0 = mean_by(micro)
    cells = collections.defaultdict(list)
    for f in micro:
        cells[(f["시도"], f["산업중분류"], sz(f))].append(f)
    rng = random.Random(SEED11)
    swaps = sum(fix(fs, rng) for _, fs in sorted(cells.items()))
    bad1 = {c: sum(1 for f in micro if not pc_rule(f, c)) for c in ("C1", "C2")}
    # S2 검사
    cnt = lambda rows: collections.Counter((r["시도"], r["산업중분류"], sz(r), r["대표자연령대"]) for r in rows if r["창업형태"])
    assert cnt(before) == cnt(firms), "묶음 안 연령대 수가 바뀜"
    for a_, b_ in zip(before, firms):
        assert all(a_[k] == b_[k] for k in a_ if k != "대표자연령대"), "다른 열이 바뀜"
    N = len(micro)
    s1 = {c: round(100 * bad1[c] / N, 3) for c in bad1}
    out = {"소상공인 수": N, "맞바꾼 수": swaps, "제약을 어긴 기업_[전, 뒤]": {c: [bad0[c], bad1[c]] for c in bad0},
           "S1 판정": "통과" if max(s1.values()) <= LIMIT else "통과 못 함", "뒤 비율(%)": s1,
           "업력 구간별 대표자 평균 나이(구간 가운데 값)_[전, 뒤]": {y: [m0[y], mean_by(micro)[y]] for y in m.AGE},
           "R3 집에서 5명 이상(바꾸지 않음)": sum(1 for f in micro if "R3" in pc.rules(f))}
    io.open(os.path.join(m.HERE, "만든결과11_나이업력%s.json" % s6.SUF), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    with io.open(os.path.join(m.HERE, OUT), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(firms[0].keys()))
        w.writeheader()
        w.writerows(firms)
    print("ok", swaps, out["제약을 어긴 기업_[전, 뒤]"], out["S1 판정"])


def pc_rule(f, c):
    """C1·C2를 지키면 True."""
    age = f["대표자연령대"]
    if c == "C1":
        top = pc.AGE_TOP.get(age)
        return not (f["창업형태"] == "신규창업" and top is not None and pc.FIRM_LO[f["업력"]] > top - 18)
    return not (f["향후운영계획"] == "폐업 및 은퇴" and age in ("30세 미만", "30대"))


if __name__ == "__main__":
    main()
