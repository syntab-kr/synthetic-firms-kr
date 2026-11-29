# -*- coding: utf-8 -*-
"""24단계: 소득 수준을 같은 칸 안에서 1인당 매출과 엮음.
이 파일은 돌리기 전에 적어 둔다. 엮는 세기와 잣대는 만든 사람의 판단.

왜: 23단계의 소득 수준은 칸 안에서 매출과 무관하게 뽑아, 「종사자 3명, 매출 1억 원대인데 높은 편」 같은 짝이 나온다(2.1판 외부 검토 지적).
하는 일: 23단계와 같은 칸 비율로 먼저 뽑은 뒤(make_firms15.attach, 같은 씨앗), 같은 칸(그 기업이 쓴 칸 열쇠) 안에서 구간별 기업 수는
  그대로 두고 「누가 어느 구간인가」만 다시 고른다. 칸 안 1인당 매출 순위를 정규 점수 z로 바꾸고, 열쇠 = W × z + ε(표준정규, 씨앗 24),
  열쇠가 큰 기업부터 높은 편 → 가운데 → 낮은 편. 구간별 수가 칸마다 같으므로 23단계의 칸 비율·업종 점수는 바뀌지 않는다.
  W = 1.0(가정: 칸 안에서 1인당 매출과 소득 구간이 중간쯤 함께 움직임). 이를 정할 표가 없다. W = 0.5, 2.0도 보고로 함께 잰다.
  고침(돌린 뒤, C1 숫자를 보기 전): 처음 판은 모든 칸에서 다시 골랐는데, 업종이 섞인 굵은 칸(시도×규모, 규모)에서 다시 고르면 구간이 업종 사이로
  옮겨 가 C2가 깨졌다(멈춤 검사에 걸림). 그래서 업종이 하나인 칸(시도×업종×규모, 업종×규모)에서만 다시 고르고, 굵은 칸으로 붙은 기업은 23단계 값 그대로 둔다.
  1인당 매출은 비우기 전 판(가상기업_제조업_2024_조직형태_대표자.csv)의 매출 ÷ 종사자수. 다른 열은 하나도 바꾸지 않는다.

잣대(돌리기 전에 정함)
  C1(주): 「구간의 아래 경계로 잡은 1인당 연간 소득이 1인당 매출보다 큰 짝」의 수. 아래 경계 = 그 구간의 1인당 월 고지액 하한 ÷ 0.09
     (2024년 국민연금 보험료율 9%) × 12. 낮은 편은 하한이 없어 세지 않는다. 가운데 하한 27만 700원, 높은 편 하한 33만 4,400원(100원 반올림 값).
     통과: 엮은 판의 짝 수가 엮기 전(23단계 판)의 절반 이하.
  C2(지킴): 23단계의 V1(업종 순위 상관 0.805)이 그대로(구간 수를 칸마다 지키므로 같아야 함). 어기면 멈춤.
  보고: 칸 안에서 1인당 매출과 구간(낮은 편 0·가운데 1·높은 편 2)의 순위 상관, 가상 법인 전체 평균. W 세 값의 C1.
  떨어지면 결과를 적고 W를 바꿔 다시 재지 않는다.

실행: python make_firms16.py      -> 가상기업_제조업_2024_소득수준_엮음.csv(git 제외), 만든결과16_소득엮기.json
      python make_firms16.py test
"""
import collections, csv, io, json, math, os, random, sys
from statistics import NormalDist
import make_firms15 as f

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = os.path.join(HERE, "가상기업_제조업_2024_조직형태_대표자.csv")
OUT = os.path.join(HERE, "가상기업_제조업_2024_소득수준_엮음.csv")
W = 1.0
RATE = 0.09
LOW = {"가운데": 270700, "높은 편": 334400}   # 1인당 월 고지액 하한(원)


def group_key(r, tabs, use_mid=True):
    """make_firms15.attach와 같은 차례로 그 기업이 쓴 칸 열쇠를 돌려줌."""
    full, mid_t, sido_t, size_t = tabs
    b = f.firm_band(r) if r["조직형태"] == "법인기업" else None
    if not b:
        return None
    keys = []
    if r["산업중분류"] != "미상" and use_mid:
        keys += [("칸", (r["시도"], r["산업중분류"], b), full), ("업종×규모", (r["산업중분류"], b), mid_t)]
    keys += [("시도×규모", (r["시도"], b), sido_t), ("규모", b, size_t)]
    for name, k, t in keys:
        c = t.get(k)
        if c and sum(c.values()) >= f.MIN_CELL:
            return (name, k)
    return ("규모", b)


def couple(base, col, tabs, per_sales, w, seed=24):
    rnd = random.Random(seed)
    groups = collections.defaultdict(list)
    for r in base:
        if r["번호"] in col:
            groups[group_key(r, tabs)].append(r["번호"])
    nd, out = NormalDist(), {}
    for g in sorted(groups, key=str):
        ids = groups[g]
        if g[0] not in ("칸", "업종×규모"):   # 업종이 섞인 굵은 칸은 그대로(업종 점수를 지킴)
            out.update({i: col[i] for i in ids})
            continue
        cnt = collections.Counter(col[i] for i in ids)
        order = sorted(ids, key=lambda i: per_sales[i])
        n = len(order)
        z = {i: nd.inv_cdf((k + 0.5) / n) for k, i in enumerate(order)}
        key = {i: w * z[i] + rnd.gauss(0, 1) for i in sorted(ids)}
        ranked = sorted(ids, key=lambda i: -key[i])
        pos = 0
        for c in ("높은 편", "가운데", "낮은 편"):
            for i in ranked[pos:pos + cnt[c]]:
                out[i] = c
            pos += cnt[c]
    return out


def odd_pairs(col, per_sales):
    n = 0
    for i, c in col.items():
        if c in LOW and LOW[c] / RATE * 12 > per_sales[i] * 1e6:
            n += 1
    return n


def within_rho(base, col, tabs, per_sales):
    groups = collections.defaultdict(list)
    for r in base:
        if r["번호"] in col:
            groups[group_key(r, tabs)].append(r["번호"])
    lvl = {"낮은 편": 0, "가운데": 1, "높은 편": 2}
    tot, wsum = 0.0, 0
    for ids in groups.values():
        if len(ids) < 10:
            continue
        rho = f.spearman([per_sales[i] for i in ids], [lvl[col[i]] for i in ids])
        tot += rho * len(ids)
        wsum += len(ids)
    return round(tot / wsum, 3) if wsum else None


def main():
    tabs = f.load_cells()
    base = f.read_base()
    col, _ = f.attach(base, tabs)
    with io.open(FULL, encoding="utf-8-sig") as fp:
        per_sales = {r["번호"]: int(r["매출액_백만원"]) / int(r["종사자수"]) for r in csv.DictReader(fp) if r["번호"] in col}
    res = {"엮기 전": {"C1 어긋난 짝": odd_pairs(col, per_sales), "칸 안 순위 상관": within_rho(base, col, tabs, per_sales)}}
    made = {}
    for w in (0.5, 1.0, 2.0):
        c2 = couple(base, col, tabs, per_sales, w)
        assert collections.Counter(c2.values()) == collections.Counter(col.values()) and set(c2) == set(col)
        res["W=%s" % w] = {"C1 어긋난 짝": odd_pairs(c2, per_sales), "칸 안 순위 상관": within_rho(base, c2, tabs, per_sales)}
        made[w] = c2
    new = made[W]
    # C2: 업종 점수(10명 이상)가 그대로인지
    big = ("10~49", "50~299", "300+")
    s_old, s_new = f.scores(base, col, big), f.scores(base, new, big)
    same = all(abs(s_old[k] - s_new[k]) < 1e-12 for k in s_old) and set(s_old) == set(s_new)
    assert same, "C2 어김: 업종 점수가 바뀜"
    before, after = res["엮기 전"]["C1 어긋난 짝"], res["W=%s" % W]["C1 어긋난 짝"]
    res["C1 판정(주)"] = "통과" if after <= before / 2 else "통과 못 함"
    res["C2 판정(지킴)"] = "지킴(업종 점수 그대로)"
    res["붙인 기업"] = len(new)
    with io.open(OUT, "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.writer(fp)
        wr.writerow(["번호", "소득수준_연금고지액_엮음"])
        for r in base:
            wr.writerow([r["번호"], new.get(r["번호"], "")])
    io.open(os.path.join(HERE, "만든결과16_소득엮기.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print("ok", json.dumps(res, ensure_ascii=False))


def selftest():
    base = [{"번호": str(i), "조직형태": "법인기업", "종사자수": "6", "종사자규모": "5~9인", "시도": "서울", "산업중분류": "10"} for i in range(40)]
    tabs = ({("서울", "10", "5~9"): collections.Counter({"낮은 편": 10, "가운데": 10, "높은 편": 20})}, {}, {}, {"5~9": collections.Counter({"가운데": 30})})
    col = {str(i): ("높은 편" if i % 2 else "낮은 편") for i in range(40)}
    ps = {str(i): float(i) for i in range(40)}
    c2 = couple(base, col, tabs, ps, 50.0)
    assert collections.Counter(c2.values()) == collections.Counter(col.values())
    assert all(c2[str(i)] == "높은 편" for i in range(20, 40)) and all(c2[str(i)] == "낮은 편" for i in range(20))   # 세기가 크면 매출 순서대로
    assert odd_pairs({"a": "높은 편", "b": "낮은 편"}, {"a": 40.0, "b": 1.0}) == 1   # 높은 편 하한 연 4,459만 원 > 4천만 원


if __name__ == "__main__":
    selftest()
    print("selftest ok") if sys.argv[1:] == ["test"] else main()
