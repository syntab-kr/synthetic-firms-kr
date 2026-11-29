# -*- coding: utf-8 -*-
"""16단계: 페르소나 서술 시안 전에 「어색한 짝」을 셈.
규칙은 표본을 보기 전에 이 파일에 적어 둠. 규칙과 문턱은 만든 사람의 판단(어색함의 판단).
대상: 15단계 판(가상기업_제조업_2024_소상공인.csv)의 소상공인 540,292곳 전부와 무작위 30곳.

규칙(한 기업 안에서 서로 무관하게 뽑은 열이 만나 생기는 것)
  R1 나이와 업력(거의 불가능): 창업형태가 신규창업인데 업력의 아래 끝 > 대표자 나이의 위 끝 − 18
     (대표자가 18살이 되기 전에 창업했다는 뜻). 나이 위 끝: 30세 미만 29, 30대 39, 40대 49, 50대 59, 60세 이상은 검사 안 함.
  R2 젊은 은퇴(어색): 대표자가 30대 이하인데 향후운영계획이 「폐업 및 은퇴」.
  R3 집에서 여럿(어색): 사업장운영장소가 가구 내(간판 있음·없음)인데 종사자 5명 이상.
  R4 매출과 사람(어색): 매출액 5천만 원 이하인데 종사자 5명 이상(한 사람에 1천만 원 이하).
각 규칙마다 걸린 수와 비율을 내고, 무작위 30곳에서 걸린 번호를 적음. 어느 열이 어떻게 엮여 있는지(엮음·무관)도 표로 냄.

실행: python persona_check.py -> 페르소나_검사.json, 페르소나_표본30.csv
"""
import csv, io, json, os, random
import make_firms as m
import make_firms6 as s6

SEED = m.SEED + 11
IN = "가상기업_제조업_2024_소상공인.csv"
AGE_TOP = {"30세 미만": 29, "30대": 39, "40대": 49, "50대": 59}
FIRM_LO = {lab: lo for lab, lo in zip(m.AGE, [0, 1, 3, 5, 7, 10, 15, 20, 25, 30, 40])}
# 열이 어떻게 만들어졌는지(이 판 기준)
HOW = {
    "시도·업종·기업규모": "뼈대 칸(중소기업기본통계 A001) — 기업 수를 그대로 맞춤",
    "종사자수·매출액": "같은 칸 안에서 서로 엮어 뽑음(뼈대의 상관 ρ), 칸 평균을 맞춤",
    "업력": "칸 안에서 종사자·매출과 무관",
    "조직형태": "칸 안에서 매출 순위와 엮음(13단계)",
    "대표자성별": "시도·업종·규모·종사자규모·조직형태에 맞춘 확률(14단계) — 매출·업력과는 묶음 안에서 무관",
    "대표자연령대": "규모(기본통계)와 시도·업종(사업체조사 빌림)에 맞춘 확률 — 성별·업력·매출과 무관",
    "소상공인 일곱 열": "시도·업종 표에 맞춘 확률(15단계) — 서로, 그리고 위 모든 열과 무관(승계여부만 향후운영계획 「계속운영」에 딸림)",
}


def rules(f):
    hit = []
    top = AGE_TOP.get(f["대표자연령대"])
    if f["창업형태"] == "신규창업" and top is not None and FIRM_LO[f["업력"]] > top - 18:
        hit.append("R1")
    if f["대표자연령대"] in ("30세 미만", "30대") and f["향후운영계획"] == "폐업 및 은퇴":
        hit.append("R2")
    if f["사업장운영장소"].startswith("가구 내") and int(f["종사자수"]) >= 5:
        hit.append("R3")
    if int(f["매출액_백만원"]) <= 50 and int(f["종사자수"]) >= 5:
        hit.append("R4")
    return hit


def selftest():
    base = {"창업형태": "신규창업", "대표자연령대": "30세 미만", "업력": "15년초과~20년 이하", "향후운영계획": "계속운영",
            "사업장운영장소": "사무실 상가 공장 등", "종사자수": "1", "매출액_백만원": "100"}
    assert rules(base) == ["R1"]
    assert rules(dict(base, 업력="7년초과~10년 이하")) == []
    assert rules(dict(base, 업력="1년 이하", 향후운영계획="폐업 및 은퇴", 사업장운영장소="가구 내(간판 없음)", 종사자수="6", 매출액_백만원="40")) == ["R2", "R3", "R4"]


def main():
    selftest()
    with io.open(os.path.join(m.HERE, IN), encoding="utf-8-sig") as fp:
        micro = [f for f in csv.DictReader(fp) if f["창업형태"]]
    cnt = {r: 0 for r in ("R1", "R2", "R3", "R4")}
    for f in micro:
        for r in rules(f):
            cnt[r] += 1
    sample = random.Random(SEED).sample(micro, 30)
    keep = ["번호", "시도", "산업이름", "조직형태", "종사자수", "매출액_백만원", "업력", "대표자성별", "대표자연령대",
            "사업장운영장소", "창업형태", "창업동기", "사업장점유형태", "전자상거래실적", "향후운영계획", "승계여부"]
    with io.open(os.path.join(m.HERE, "페르소나_표본30.csv"), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=keep + ["걸린 규칙"], extrasaction="ignore")
        w.writeheader()
        for f in sample:
            w.writerow(dict(f, **{"걸린 규칙": ",".join(rules(f))}))
    out = {"소상공인 수": len(micro), "규칙별_[걸린 수, %]": {r: [n, round(100 * n / len(micro), 2)] for r, n in cnt.items()},
           "하나라도 걸린 기업 %": round(100 * sum(1 for f in micro if rules(f)) / len(micro), 2),
           "표본 30곳에서 걸린 것": {f["번호"]: rules(f) for f in sample if rules(f)}, "열이 만들어진 길": HOW}
    io.open(os.path.join(m.HERE, "페르소나_검사.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok", out["규칙별_[걸린 수, %]"], out["하나라도 걸린 기업 %"])


if __name__ == "__main__":
    main()
