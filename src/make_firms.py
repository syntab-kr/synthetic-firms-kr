# -*- coding: utf-8 -*-
"""경기도 제조업 가상 기업 뼈대 만들기 (1단계). 표준 라이브러리만 씀.

재료: 읽은표_KOSIS_중소기업기본통계_2024.txt (KOSIS 화면에서 뽑은 집계표)
실행: python make_firms.py            -> 가상 기업 파일과 맞춘 표 대조
      python make_firms.py --validate -> 남겨 둔 표(B001·C001 경기 줄)와 견줌
"""
import csv, io, json, math, os, random, sys
from bisect import bisect_right
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "읽은표_KOSIS_중소기업기본통계_2024.txt")
SEED = 20241231  # 같은 씨앗이면 같은 결과가 나옴

EMP = ["1인", "2~4인", "5~9인", "10~19인", "20~29인", "30~49인", "50~99인",
       "100~199인", "200~299인", "300~499인", "500인 이상"]
SALES = ["5천만원 이하", "5천만원~1억원", "1억원~5억원", "5억원~10억원", "10억원~50억원",
         "50억원~100억원", "100억원~500억원", "500억원 초과"]
AGE = ["1년 이하", "1년초과~3년 이하", "3년초과~5년 이하", "5년초과~7년 이하", "7년초과~10년 이하",
       "10년초과~15년 이하", "15년초과~20년 이하", "20년초과~25년 이하", "25년초과~30년 이하",
       "30년초과~40년 이하", "40년 초과"]
NAMES = {"10": "식료품", "11": "음료", "12": "담배", "13": "섬유제품", "14": "의복·모피", "15": "가죽·가방·신발",
         "16": "목재·나무제품", "17": "펄프·종이", "18": "인쇄·기록매체", "19": "코크스·석유정제", "20": "화학제품",
         "21": "의약품", "22": "고무·플라스틱", "23": "비금속 광물", "24": "1차 금속", "25": "금속 가공",
         "26": "전자부품·컴퓨터·통신", "27": "의료·정밀·광학", "28": "전기장비", "29": "기타 기계·장비",
         "30": "자동차·트레일러", "31": "기타 운송장비", "32": "가구", "33": "기타 제품", "34": "산업용 기계 수리"}

# 규모 표의 줄 차례: 0 중소기업, 1 소기업소계, 2 소상공인, 3 소기업(소상공인 제외), 4 중기업
MICRO, SMALL, MID, OUT = "소상공인", "소기업(소상공인 제외)", "중기업", "중소기업 외"
SMALL_ALL, MID_UP = "소기업(합침)", "중기업 이상(합침)"  # 원자료가 가린 칸은 풀지 않고 합쳐서 씀
ROW = {MICRO: 2, SMALL: 3, MID: 4, SMALL_ALL: 1, MID_UP: 4, OUT: None}
ORG = {MICRO: "소상공인", SMALL: "소상공인제외", MID: "중기업", SMALL_ALL: "소기업", MID_UP: "중기업", OUT: "중소기업외"}
A1 = ["전체기업", "중소기업", "소기업", "소상공인", "소상공인제외", "중기업", "중소기업외"]


def num(v):
    """'*' 가려진 칸은 None, '-' 자료 없음은 0."""
    return None if v == "*" else 0 if v == "-" else int(v)


def load():
    tables, cur = {}, None
    for line in io.open(SRC, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            cur = line[1:].split("|")[0].strip().replace("DT_BR11_", "")
            tables[cur] = []
        else:
            tables[cur].append(line.split(","))
    return tables


def size_vec(table, row, bins, money=False):
    """규모 표의 한 줄을 칸 차례(bins)에 맞춘 목록으로. 소계와 칸 합이 같은지도 봄.
    금액 표(억원)는 칸마다 반올림돼 있어 칸 수만큼의 차이는 받아들임."""
    vals = [num(v) for v in table[row]]
    total, cells = vals[0], vals[1:]
    if len(cells) == len(bins):
        pad = (0, 0)   # 칸이 빠짐없이 들어온 줄(다른 업종용, sector.py)
    elif bins is EMP:
        pad = {2: (0, len(EMP) - 4), 3: (2, 0)}.get(row, (0, 0))  # 소상공인은 19인까지, 제외는 5인부터
    elif bins is SALES:
        pad = (0, 1) if row in (1, 2, 3) else (0, 0)             # 소기업 쪽은 500억 초과 칸이 없음
    else:
        pad = (0, 0)
    out = [0] * pad[0] + cells + [0] * pad[1]
    assert len(out) == len(bins), (row, len(out))
    assert abs(sum(out) - total) <= (len(bins) if money else 0), ("소계와 칸 합이 다름", row, sum(out), total)
    return out


def a001_rows(table, region):
    rows = {}
    for r in table:
        if r[0] == region:
            rows[r[1]] = dict(zip(A1, [num(v) for v in r[2:]]))
    return rows


def check_a001(rows):
    """합계식 검사: 가려진 칸이 낀 식은 건너뜀."""
    for code, r in rows.items():
        for whole, parts in (("전체기업", ("중소기업", "중소기업외")), ("중소기업", ("소기업", "중기업")),
                             ("소기업", ("소상공인", "소상공인제외"))):
            if r[whole] is not None and all(r[p] is not None for p in parts):
                assert r[whole] == sum(r[p] for p in parts), (code, whole)
    for col in A1:
        cells = [r[col] for c, r in rows.items() if c != "C"]
        if all(v is not None for v in cells):
            assert sum(cells) == rows["C"][col], ("중분류 합이 제조업 계와 다름", col)


def classes_of(r):
    """한 중분류 줄을 규모 묶음별 기업 수로. 가려진 칸은 합친 묶음으로 돌림."""
    out = {}
    if r["소상공인"] is None or r["소상공인제외"] is None:
        out[SMALL_ALL] = r["소기업"]
    else:
        out[MICRO], out[SMALL] = r["소상공인"], r["소상공인제외"]
    if r["중기업"] is None or r["중소기업외"] is None:
        out[MID_UP] = r["전체기업"] - r["소기업"]
    else:
        out[MID], out[OUT] = r["중기업"], r["중소기업외"]
    assert sum(out.values()) == r["전체기업"]
    return {k: v for k, v in out.items() if v}


def cum(weights):
    total, acc, out = float(sum(weights)), 0.0, []
    for w in weights:
        acc += w
        out.append(acc / total)
    out[-1] = 1.0
    return out


def pick(cumulative, u):
    return min(bisect_right(cumulative, u), len(cumulative) - 1)


def ratio(a, b):
    return [x / y if y else None for x, y in zip(a, b)]


class Model:
    """전국 제조업 표에서 규모 묶음별 분포와, 종사자 규모와 매출 규모를 잇는 세기(rho)를 정함."""

    def __init__(self, T):
        self.T, self.phi = T, NormalDist().cdf
        self.emp_n = {r: size_vec(T["A003"], r, EMP) for r in range(5)}
        self.emp_sum = {r: size_vec(T["B003"], r, EMP) for r in range(5)}
        self.sal_n = {r: size_vec(T["A004"], r, SALES) for r in range(5)}
        self.sal_sum = {r: size_vec(T["C004"], r, SALES, money=True) for r in range(5)}
        self.emp_by_sal = {r: size_vec(T["B004"], r, SALES) for r in range(5)}
        self.sal_by_emp = {r: size_vec(T["C003"], r, EMP, money=True) for r in range(5)}  # 맞추는 데 쓰지 않고 견주기만 함
        self.age_n = {r: size_vec(T["A007"], r, AGE) for r in range(5)}
        self.org = {r[0]: (int(r[2]), int(r[3])) for r in T["A002"]}
        for r in range(5):  # 같은 묶음의 기업 수는 표가 달라도 같아야 함
            assert sum(self.emp_n[r]) == sum(self.sal_n[r]) == sum(self.age_n[r])
        self.emp_mean = {r: ratio(self.emp_sum[r], self.emp_n[r]) for r in range(5)}
        self.sal_mean = {r: ratio(self.sal_sum[r], self.sal_n[r]) for r in range(5)}
        # 구간 평균이 그 구간 안에 드는지: 표를 옮기다 칸이 뒤바뀌면 여기서 걸림(금액은 반올림만큼 봐줌)
        emp_lo = [1, 2, 5, 10, 20, 30, 50, 100, 200, 300, 500]
        sal_lo = [0, 0.5, 1, 5, 10, 50, 100, 500]
        for r in range(5):
            for means, lows, counts, slack in ((self.emp_mean[r], emp_lo, self.emp_n[r], 0),
                                               (self.sal_mean[r], sal_lo, self.sal_n[r], 0.5)):
                for i, v in enumerate(means):
                    if v is not None and counts[i]:
                        hi = lows[i + 1] if i + 1 < len(lows) else float("inf")
                        eps = slack / counts[i]
                        assert lows[i] - eps <= v <= hi + eps, ("구간 평균이 구간 밖", r, i, v)
        self.rho, self.fit = {}, {}
        for r in (1, 2, 3, 4):
            self.rho[r], self.fit[r] = self.calibrate(r)

    def joint(self, r, rho, pairs):
        ce, cs = cum(self.emp_n[r]), cum(self.sal_n[r])
        s = math.sqrt(1 - rho * rho)
        return [(pick(ce, self.phi(z)), pick(cs, self.phi(rho * z + s * e))) for z, e in pairs]

    def calibrate(self, r, n=40000):
        """매출 규모별 평균 종사자 수(B004/A004)에 가장 가까운 rho를 고름."""
        rng = random.Random(SEED + r)
        pairs = [(rng.gauss(0, 1), rng.gauss(0, 1)) for _ in range(n)]
        target, weight = ratio(self.emp_by_sal[r], self.sal_n[r]), self.sal_n[r]
        best = None
        for rho in (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.99):
            cells = self.joint(r, rho, pairs)
            tot, cnt = [0.0] * len(SALES), [0] * len(SALES)
            for i, j in cells:
                tot[j] += self.emp_mean[r][i]
                cnt[j] += 1
            err = sum(w * abs(tot[j] / cnt[j] - target[j]) / target[j]
                      for j, w in enumerate(weight) if w and cnt[j] and target[j]) / sum(weight)
            if best is None or err < best[1]:
                best = (rho, err, cells)
        rho, err, cells = best
        # 견주기(맞추는 데 안 쓴 표): 종사자 규모별 평균 매출 C003/A003
        tot, cnt = [0.0] * len(EMP), [0] * len(EMP)
        for i, j in cells:
            tot[i] += self.sal_mean[r][j]
            cnt[i] += 1
        actual = ratio(self.sal_by_emp[r], self.emp_n[r])
        check = [(EMP[i], self.emp_n[r][i], round(tot[i] / cnt[i], 2) if cnt[i] else None,
                  round(actual[i], 2) if actual[i] else None) for i in range(len(EMP)) if self.emp_n[r][i]]
        return rho, {"맞춤오차": round(err, 4), "종사자규모별_평균매출(억원)_[칸,기업수,만든값,실제]": check}


def generate(T, model):
    rows = a001_rows(T["A001"], "경기")
    check_a001(rows)
    check_a001(a001_rows(T["A001"], "전국"))
    rng, phi, firms = random.Random(SEED), NormalDist().cdf, []
    for code in sorted(c for c in rows if c != "C"):
        for cls, n in classes_of(rows[code]).items():
            r = ROW[cls]
            person, corp = model.org[ORG[cls]]
            if r is not None:
                ce, cs, ca = cum(model.emp_n[r]), cum(model.sal_n[r]), cum(model.age_n[r])
                rho = model.rho[r]
                s = math.sqrt(1 - rho * rho)
            for _ in range(n):
                f = {"시도": "경기", "산업중분류": code, "산업이름": NAMES[code], "기업규모": cls,
                     "조직형태": "개인기업" if rng.random() < person / (person + corp) else "법인기업",
                     "종사자규모": "", "매출액규모": "", "업력": ""}
                if r is not None:  # 중소기업 외는 이 통계에 규모·업력 표가 없어 비워 둠
                    z, e = rng.gauss(0, 1), rng.gauss(0, 1)
                    f["종사자규모"] = EMP[pick(ce, phi(z))]
                    f["매출액규모"] = SALES[pick(cs, phi(rho * z + s * e))]
                    f["업력"] = AGE[pick(ca, rng.random())]
                firms.append(f)
    assert len(firms) == rows["C"]["전체기업"], "만든 수가 경기 제조업 기업 수와 다름"
    rng.shuffle(firms)
    for i, f in enumerate(firms, 1):
        f["번호"] = "가상-%06d" % i  # 일련번호. 실제 사업자번호·이름은 만들지 않음
    return firms, rows


def self_check(firms, rows, model):
    """① 중분류 × 규모 묶음 수가 표와 같은지 ② 표에 없는(0곳) 조합이 생기지 않았는지."""
    count = {}
    for f in firms:
        count[(f["산업중분류"], f["기업규모"])] = count.get((f["산업중분류"], f["기업규모"]), 0) + 1
    for code, r in rows.items():
        if code != "C":
            for cls, n in classes_of(r).items():
                assert count.get((code, cls), 0) == n, (code, cls)
    for f in firms:
        r = ROW[f["기업규모"]]
        if r is None:
            assert f["종사자규모"] == "" and f["업력"] == ""
        else:
            assert model.emp_n[r][EMP.index(f["종사자규모"])] > 0, f
            assert model.sal_n[r][SALES.index(f["매출액규모"])] > 0, f
            assert model.age_n[r][AGE.index(f["업력"])] > 0, f


def share_table(firms, key, bins, model, vec):
    """맞춘 표 대조: 만든 자료의 비율과, 전국 제조업 분포를 경기 규모 구성에 입힌 기대 비율."""
    have = [f for f in firms if f[key]]
    got = [sum(1 for f in have if f[key] == b) for b in bins]
    exp = [0.0] * len(bins)
    for cls in set(f["기업규모"] for f in have):
        n, v = sum(1 for f in have if f["기업규모"] == cls), vec[ROW[cls]]
        for i, x in enumerate(v):
            exp[i] += n * x / sum(v)
    return [(b, got[i], round(100 * got[i] / len(have), 2), round(100 * exp[i] / len(have), 2)) for i, b in enumerate(bins)]


def validate(T, model):
    """남겨 둔 표: 경기 × 중분류의 종사자수(B001)·매출액(C001)을 두 방법으로 맞혀 봄.
    방법1 = 전국 제조업 전체의 규모 묶음별 평균, 방법2 = 전국 같은 중분류의 규모 묶음별 평균(없으면 방법1)."""
    nat_n, gg_n = a001_rows(T["A001"], "전국"), a001_rows(T["A001"], "경기")
    report = {}
    for tid, label in (("B001", "종사자수(명)"), ("C001", "매출액(억원)")):
        nat_v, gg_v = a001_rows(T[tid], "전국"), a001_rows(T[tid], "경기")

        def mean(code, cls):
            n, v = nat_n[code], nat_v[code]
            if cls == MID_UP:
                a, b = (v["전체기업"], v["소기업"]), (n["전체기업"], n["소기업"])
                return None if None in a + b or b[0] == b[1] else (a[0] - a[1]) / (b[0] - b[1])
            col = {MICRO: "소상공인", SMALL: "소상공인제외", MID: "중기업", OUT: "중소기업외", SMALL_ALL: "소기업"}[cls]
            return None if v[col] is None or not n[col] else v[col] / n[col]

        lines, tot = [], [0.0, 0.0, 0.0]
        for code in sorted(c for c in gg_n if c != "C"):
            actual = gg_v[code]["전체기업"]
            p1 = p2 = 0.0
            for cls, n in classes_of(gg_n[code]).items():
                m1 = mean("C", cls)
                m2 = mean(code, cls)
                p1 += n * m1
                p2 += n * (m2 if m2 is not None else m1)
            if actual is None:
                lines.append((code, NAMES[code], None, round(p1), round(p2), None, None))
                continue
            lines.append((code, NAMES[code], actual, round(p1), round(p2),
                          round(100 * (p1 - actual) / actual, 1), round(100 * (p2 - actual) / actual, 1)))
            tot = [tot[0] + actual, tot[1] + p1, tot[2] + p2]
        seen = [l for l in lines if l[2] is not None]
        report[label] = {
            "중분류별_[코드,이름,실제,방법1,방법2,방법1차이%,방법2차이%]": lines,
            "경기_제조업_계(견준 줄만)": {"실제": round(tot[0]), "방법1": round(tot[1]), "방법2": round(tot[2]),
                                  "방법1차이%": round(100 * (tot[1] - tot[0]) / tot[0], 1),
                                  "방법2차이%": round(100 * (tot[2] - tot[0]) / tot[0], 1)},
            "중분류별_차이의_크기(실제값으로 가중한 평균 절대 차이 %)": {
                "방법1": round(100 * sum(abs(l[3] - l[2]) for l in seen) / tot[0], 1),
                "방법2": round(100 * sum(abs(l[4] - l[2]) for l in seen) / tot[0], 1)},
        }
    return report


def main():
    T = load()
    model = Model(T)
    if "--validate" in sys.argv:
        out = validate(T, model)
        name = "검증_남긴표.json"
    else:
        firms, rows = generate(T, model)
        self_check(firms, rows, model)
        cols = ["번호", "시도", "산업중분류", "산업이름", "기업규모", "조직형태", "종사자규모", "매출액규모", "업력"]
        for fname, data in (("가상기업_경기제조업_뼈대.csv", firms), ("가상기업_보기300.csv", firms[:300])):
            with io.open(os.path.join(HERE, fname), "w", encoding="utf-8-sig", newline="") as fp:
                w = csv.DictWriter(fp, fieldnames=cols)
                w.writeheader()
                w.writerows(data)
        by_cls = {}
        for f in firms:
            by_cls[f["기업규모"]] = by_cls.get(f["기업규모"], 0) + 1
        out = {
            "만든_기업_수": len(firms), "규모_묶음별": by_cls,
            "잇는_세기_rho": {["", "소기업(합침)", MICRO, SMALL, MID][r]: v for r, v in model.rho.items()},
            "rho_맞춤과_견주기": {["", "소기업(합침)", MICRO, SMALL, MID][r]: v for r, v in model.fit.items()},
            "종사자규모_[칸,수,만든%,기대%]": share_table(firms, "종사자규모", EMP, model, model.emp_n),
            "매출액규모_[칸,수,만든%,기대%]": share_table(firms, "매출액규모", SALES, model, model.sal_n),
            "업력_[칸,수,만든%,기대%]": share_table(firms, "업력", AGE, model, model.age_n),
            "법인기업_비율%": round(100 * sum(1 for f in firms if f["조직형태"] == "법인기업") / len(firms), 2),
        }
        name = "만든결과_맞춘표대조.json"
    with io.open(os.path.join(HERE, name), "w", encoding="utf-8") as fp:
        json.dump(out, fp, ensure_ascii=False, indent=1)
    print("저장:", name)


if __name__ == "__main__":
    main()
