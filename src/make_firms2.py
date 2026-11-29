# -*- coding: utf-8 -*-
"""2단계: 경기도 제조업 가상 기업에 한 곳 한 곳의 종사자 수·매출액을 붙임. 표준 라이브러리만 씀.

1단계(make_firms.py)와 다른 점
- 평균을 빌리지 않고 경기도 자신의 「업종 × 기업규모별 기업수·종사자수·매출액」에 칸마다 맞춤.
- 전국 제조업의 규모 분포는 "모양"으로만 쓰고, 칸의 평균이 경기도 값이 되도록 기울임.
- 큰 기업(중소기업 외, 가려져 합친 「중기업 이상」)은 평균이 아니라 꼬리가 긴 분포로 따로 만듦.
실행: python make_firms2.py
"""
import csv, io, json, math, os, random
from bisect import bisect_right
from statistics import NormalDist
import make_firms as m

SEED2 = m.SEED + 2
RAW = os.path.join(m.HERE, "kosis_raw")
EMP_LO = [1, 2, 5, 10, 20, 30, 50, 100, 200, 300, 500]
EMP_HI = [1, 4, 9, 19, 29, 49, 99, 199, 299, 499, None]
SAL_LO = [0, 0.5, 1, 5, 10, 50, 100, 500]        # 억원. 구간은 (아래, 위]
SAL_HI = [0.5, 1, 5, 10, 50, 100, 500, None]
SIGMA_P = 0.5   # 정해 넣은 숫자: 큰 기업의 "같은 크기 안에서 매출이 흩어지는 정도". 표에서 추정하지 못함
ALPHA_RANGE = (0.8, 3.0)  # 꼬리 지수를 이 범위로 묶음(정해 넣은 숫자)
PHI = NormalDist().cdf


def bisect_solve(f, lo, hi, target, n=80):
    """f가 늘어나는 함수일 때 f(x)=target인 x."""
    for _ in range(n):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def tilt(q, means, target, log=False):
    """분포 q의 모양을 되도록 지키면서 평균이 target이 되게 기울임. (기울인 분포, 맞췄는지)
    log=True면 구간 평균의 로그로 기울임(9단계 후보. 작은 구간 사이가 더 많이 움직임). 기본은 그대로."""
    idx = [i for i, w in enumerate(q) if w > 0 and means[i] is not None]
    top = max(means[i] for i in idx)
    x = {i: math.log(means[i]) / math.log(top) if log and top > 1 else means[i] / top for i in idx}

    def mean_at(lam):
        mx = max(lam * x[i] for i in idx)
        w = {i: q[i] * math.exp(lam * x[i] - mx) for i in idx}
        return sum(w[i] * means[i] for i in idx) / sum(w.values())

    lo_m, hi_m = min(means[i] for i in idx), top
    ok = lo_m < target < hi_m
    t = min(max(target, lo_m + 1e-9 * (hi_m - lo_m)), hi_m - 1e-9 * (hi_m - lo_m))
    lam = bisect_solve(mean_at, -4000.0, 4000.0, t)
    mx = max(lam * x[i] for i in idx)
    out = [0.0] * len(q)
    for i in idx:
        out[i] = q[i] * math.exp(lam * x[i] - mx)
    s = sum(out)
    return [v / s for v in out], ok


def shift_1(q, odds):
    """27단계 B″: 1~4명 몫(앞 두 칸 합)은 그대로 두고, 그 안의 「1인 : 2~4인」 오즈만 odds배로 바꿈. 기울인 뒤에 씀(기울이기가 지우지 않게)."""
    assert odds > 0 and math.isfinite(odds), ("오즈비가 양의 유한수가 아님", odds)   # 0·음수·NaN·무한대는 k 계산에서 걸러야 함
    a, b = q[0], q[1]
    if a <= 0 or b <= 0 or odds == 1:
        return list(q)
    o = a / b * odds
    return [(a + b) * o / (1 + o), (a + b) / (1 + o)] + list(q[2:])


assert shift_1([0.6, 0.2, 0.2], 1) == [0.6, 0.2, 0.2]
assert all(abs(x - y) < 1e-12 for x, y in zip(shift_1([0.6, 0.2, 0.2], 1 / 3), [0.4, 0.4, 0.2]))


_cache = {}


def emp_in_bin(row, i, t, mean):
    """구간 i 안에서 t(0~1) 자리에 해당하는 종사자 수(정수). 구간 평균이 mean이 되게 한쪽으로 쏠린 분포."""
    lo, hi = EMP_LO[i], EMP_HI[i]
    if hi is None:
        return lo + int(-math.log(max(1 - t, 1e-12)) * max(mean - lo, 0.5))
    if lo == hi:
        return lo
    key = ("e", row, i)
    if key not in _cache:
        def mean_r(lr):
            w = [math.exp(lr * (k - lo)) for k in range(lo, hi + 1)]
            return sum(k * wk for k, wk in zip(range(lo, hi + 1), w)) / sum(w)
        lr = bisect_solve(mean_r, -8.0, 8.0, min(max(mean, lo + 1e-6), hi - 1e-6))
        w = [math.exp(lr * (k - lo)) for k in range(lo, hi + 1)]
        _cache[key] = m.cum(w)
    return lo + m.pick(_cache[key], t)


def sal_in_bin(row, i, t, mean):
    """구간 i 안에서 t 자리에 해당하는 매출액(억원)."""
    lo, hi = SAL_LO[i], SAL_HI[i]
    if hi is None:
        return lo - math.log(max(1 - t, 1e-12)) * max(mean - lo, 1.0)
    w = hi - lo
    key = ("s", row, i)
    if key not in _cache:
        def mean_th(th):   # 구간 폭을 1로 놓았을 때의 평균 자리
            if abs(th) < 1e-9:
                return 0.5
            return 1 / (1 - math.exp(-th)) - 1 / th
        _cache[key] = bisect_solve(mean_th, -60.0, 60.0, min(max((mean - lo) / w, 1e-4), 1 - 1e-4))
    th = _cache[key]
    pos = t if abs(th) < 1e-9 else math.log1p(t * math.expm1(th)) / th
    return lo + w * min(max(pos, 1e-9), 1.0)


def fix_total(vals, los, his, target, rng):
    """정수 값들의 합을 target에 정확히 맞춤. 저마다 자기 구간(los~his)을 벗어나지 않게. 못 맞춘 나머지를 돌려줌."""
    for _ in range(60):
        diff = target - sum(vals)
        if diff == 0:
            return 0
        up = diff > 0
        slack = [((h - v) if h is not None else max(v, 1)) if up else (v - lo) for v, lo, h in zip(vals, los, his)]
        tot = sum(slack)
        if tot <= 0:
            return diff
        f = min(1.0, abs(diff) / tot)
        moved = 0
        for k, s in enumerate(slack):
            if s <= 0:
                continue
            d = min(s, int(s * f + rng.random()), abs(diff) - moved)
            if d > 0:
                vals[k] += d if up else -d
                moved += d
            if moved >= abs(diff):
                break
    return target - sum(vals)


def emp_bin(v):
    return bisect_right(EMP_LO, v) - 1


def sal_bin(eok):
    for i, hi in enumerate(SAL_HI):
        if hi is None or eok <= hi:
            return i


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None   # X(가림) 같은 글자


def big_firm_shape(sector="C", codes=None):
    """기업활동조사(50인 이상·자본금 3억 원 이상 회사법인, 전국 2024)에서 업종별 꼬리 지수 alpha와
    크기–매출 관계 beta를 추정. 대상에 중기업이 섞여 있어 "큰 기업의 모양"의 근사임."""
    n = json.load(io.open(os.path.join(RAW, "EP_기업체수.json"), encoding="utf-8"))
    s = json.load(io.open(os.path.join(RAW, "EP_매출액.json"), encoding="utf-8"))
    cnt = {(r["C1"], r["C2"]): num(r["DT"]) for r in n}
    sal = {(r["C1"], r["C2"]): num(r["DT"]) for r in s}
    thresholds = [(100, "23456"), (250, "3456"), (300, "456"), (500, "56"), (1000, "6")]
    mids = {"2": 160.0, "3": 275.0, "4": 385.0, "5": 700.0}

    def fit(code):
        pts = []
        for x, bins in thresholds:
            vals = [cnt.get((code, b)) for b in bins]
            if any(v is None for v in vals) and not all(v is None for v in vals):
                return None
            tot = sum(v for v in vals if v is not None) if any(v is not None for v in vals) else 0
            pts.append((math.log(x), tot))
        if pts[-1][1] < 5:
            return None   # 1,000인 이상이 5곳도 안 되면 업종 따로 추정하지 않음
        xs, ys = [p[0] for p in pts], [math.log(p[1]) for p in pts]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        alpha = -sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs)
        bp = []
        for b, mid in mids.items():
            c, v = cnt.get((code, b)), sal.get((code, b))
            if not c or c < 5 or not v:
                return None
            bp.append((math.log(mid), math.log(v / c)))
        mx, my = sum(p[0] for p in bp) / 4, sum(p[1] for p in bp) / 4
        beta = sum((a - mx) * (b - my) for a, b in bp) / sum((a - mx) ** 2 for a, _ in bp)
        return min(max(alpha, ALPHA_RANGE[0]), ALPHA_RANGE[1]), beta

    base = fit(sector)
    assert base is not None, "업종 전체의 큰 기업 모양을 추정하지 못함"
    shape, own = {}, 0
    for code in (codes or m.NAMES):
        got = fit(sector + code)
        own += got is not None
        shape[code] = got or base
    return shape, base, own


COL = {m.MICRO: "소상공인", m.SMALL: "소상공인제외", m.MID: "중기업", m.OUT: "중소기업외", m.SMALL_ALL: "소기업"}
UNKNOWN = "미상"   # 가려진 업종을 합친 묶음의 업종 코드(3단계)


def cell_total(rows, code, cls):
    r = rows[code]
    return r["전체기업"] - r["소기업"] if cls == m.MID_UP else r[COL[cls]]


def cells_of(rows3, code):
    """한 업종의 [(묶음, 기업수, 종사자, 매출억)]. 기업 수나 합계가 가려져 있으면 None(풀지 않음)."""
    n_rows, e_rows, s_rows = rows3
    try:
        cells = [(cls, n, cell_total(e_rows, code, cls), cell_total(s_rows, code, cls)) for cls, n in m.classes_of(n_rows[code]).items()]
        assert all(v is not None and v > 0 for c in cells for v in c[2:])
        return cells
    except (TypeError, AssertionError):
        return None


def unknown_rows(rows3, hidden):
    """3단계(2026-11-28 결정): 가려진 업종이 둘 이상이면 「제조업 계 − 만든 업종」을 한 묶음(업종 미상)으로.
    표마다 따로 셈: 어느 표의 어느 칸에서 가려진 업종이 하나뿐이면 묶음에서 공개된 값을 빼 그 칸이 나오므로 그 칸은 쓰지 않음.
    (세 표의 줄, 이유)를 돌려줌. 못 만들면 줄은 None."""
    if len(hidden) < 2:
        return None, "가려진 업종이 %d개" % len(hidden)
    made = [c for c in rows3[0] if c != "C" and c not in hidden]
    out = []
    for rows in rows3:
        r = {}
        for col in m.A1:
            vals = [rows["C"][col]] + [rows[c][col] for c in made]
            alone = sum(rows[c][col] is None for c in hidden) == 1
            r[col] = None if alone or any(v is None for v in vals) else vals[0] - sum(vals[1:])
        out.append(r)
    for a, b in (("소상공인", "소상공인제외"), ("중기업", "중소기업외")):   # 세 표의 묶음 나눔을 같게
        if any(r[a] is None or r[b] is None for r in out):
            for r in out:
                r[a] = r[b] = None
    if any(r["전체기업"] is None or r["소기업"] is None for r in out):
        return None, "계나 소기업 합계를 구할 수 없음"
    return out, ""


def with_unknown(rows3):
    """(업종 미상 묶음을 더한 세 표, 메모). 못 만들면 세 표는 그대로."""
    hidden = [c for c in sorted(rows3[0]) if c != "C" and cells_of(rows3, c) is None]
    extra, why = unknown_rows(rows3, hidden)
    if extra and cells_of(tuple({UNKNOWN: r} for r in extra), UNKNOWN) is not None:
        return tuple({**rows, UNKNOWN: r} for rows, r in zip(rows3, extra)), "만듦(가려진 업종 %d개)" % len(hidden)
    return rows3, "안 만듦: " + (why or "묶음의 합계가 0 이하이거나 가려짐")


def generate(rows3=None, seed=SEED2, region="경기", unknown=False, sal_mult=None, model=None, shapes=None, emp_log=False, emp_odds=None):
    """unknown: 가려진 업종을 묶음으로 만들지. sal_mult: 매출 규모 8칸에 곱할 배수(그 시도 전체에 하나). 둘 다 3단계에서 씀."""
    if model is None:   # model·shapes를 주면 다른 업종에도 씀(sector.py)
        T = m.load()
        model = m.Model(T)
    n_rows, e_rows, s_rows = rows3 or tuple(m.a001_rows(T[t], "경기") for t in ("A001", "B001", "C001"))
    shape, base_shape, own = shapes or big_firm_shape()
    rng = random.Random(seed)
    firms, notes = [], {"목표 평균에 못 맞춘 칸": [], "합계를 못 맞춘 칸": [], "가려져 만들지 못한 업종": [], "다시 뽑은 칸": [], "업종 따로 모양을 잡은 큰 기업 업종 수": own,
                        "큰 기업 모양(제조업 전체) alpha, beta": [round(v, 3) for v in base_shape]}
    if unknown:
        (n_rows, e_rows, s_rows), notes["업종 미상 묶음"] = with_unknown((n_rows, e_rows, s_rows))

    for code in sorted(c for c in n_rows if c != "C"):
        cells = cells_of((n_rows, e_rows, s_rows), code)
        if cells is None:   # 다른 시도에는 기업 수나 합계가 가려진 업종이 있음: 풀지 않고 그 업종은 만들지 않음
            notes["가려져 만들지 못한 업종"].append(code)
            continue
        for cls, n, E, S in cells:
            S *= 100   # 매출은 백만원으로
            person, corp = model.org[m.ORG[cls]]
            r = m.ROW[cls]
            big = cls in (m.OUT, m.MID_UP)
            if not big:
                pe, ok1 = tilt(model.emp_n[r], model.emp_mean[r], E / n, emp_log)
                if emp_odds is not None:   # 27단계 B″: 기울인 뒤 1인:2~4인 오즈만 바꿈. 평균의 작은 어긋남은 아래 합계 맞추기가 흡수
                    pe = shift_1(pe, emp_odds)
                ps, ok2 = tilt(model.sal_n[r] if sal_mult is None else [a * b for a, b in zip(model.sal_n[r], sal_mult)],
                               model.sal_mean[r], S / 100 / n)
                if not (ok1 and ok2):
                    notes["목표 평균에 못 맞춘 칸"].append([code, cls])
                ce, cs, ca = m.cum(pe), m.cum(ps), m.cum(model.age_n[r])
                rho = model.rho[r]
                sq = math.sqrt(1 - rho * rho)
                for attempt in range(400):   # 작은 칸은 뽑힌 구간으로 합계를 못 맞출 수 있어, 맞출 수 있는 조합이 나올 때까지 다시 뽑음
                    emps, sals, elo, ehi, slo, shi = [], [], [], [], [], []
                    for _ in range(n):
                        z, e = rng.gauss(0, 1), rng.gauss(0, 1)
                        u1, u2 = PHI(z), PHI(rho * z + sq * e)
                        i, j = m.pick(ce, u1), m.pick(cs, u2)
                        t1 = (u1 - (ce[i - 1] if i else 0)) / max(ce[i] - (ce[i - 1] if i else 0), 1e-12)
                        t2 = (u2 - (cs[j - 1] if j else 0)) / max(cs[j] - (cs[j - 1] if j else 0), 1e-12)
                        emps.append(emp_in_bin(r, i, min(max(t1, 0), 1), model.emp_mean[r][i]))
                        sals.append(max(1, round(100 * sal_in_bin(r, j, min(max(t2, 0), 1), model.sal_mean[r][j]))))
                        elo.append(EMP_LO[i]); ehi.append(EMP_HI[i])
                        slo.append(int(SAL_LO[j] * 100) + 1); shi.append(None if SAL_HI[j] is None else int(SAL_HI[j] * 100))
                    if (sum(elo) <= E <= sum(h if h is not None else 10 ** 9 for h in ehi)
                            and sum(slo) <= S <= sum(h if h is not None else 10 ** 15 for h in shi)):
                        break
                if attempt:
                    notes["다시 뽑은 칸"].append([code, cls, attempt])

            else:
                alpha, beta = shape.get(code, base_shape)
                raw_e, raw_s = [], []
                for _ in range(n):
                    u = rng.random()
                    x = (1 - u) ** (-1 / alpha)
                    raw_e.append(x)
                    raw_s.append(x ** beta * math.exp(SIGMA_P * rng.gauss(0, 1)))
                ke, ks = E / sum(raw_e), S / sum(raw_s)
                emps = [max(1, round(x * ke)) for x in raw_e]
                sals = [max(1, round(x * ks)) for x in raw_s]
                elo, ehi, slo, shi = [1] * n, [None] * n, [1] * n, [None] * n
                ca = None
            left_e = fix_total(emps, elo, ehi, E, rng)
            left_s = fix_total(sals, slo, shi, S, rng)
            if left_e or left_s:
                notes["합계를 못 맞춘 칸"].append([code, cls, left_e, left_s])
            for k in range(n):
                firms.append({
                    "시도": region, "산업중분류": code, "산업이름": m.NAMES.get(code, "업종 미상"), "기업규모": cls,
                    "조직형태": "개인기업" if rng.random() < person / (person + corp) else "법인기업",
                    "종사자수": emps[k], "매출액_백만원": sals[k],
                    "종사자규모": m.EMP[emp_bin(emps[k])], "매출액규모": m.SALES[sal_bin(sals[k] / 100)],
                    "업력": m.AGE[m.pick(ca, rng.random())] if ca else ""})
    rng.shuffle(firms)
    for i, f in enumerate(firms, 1):
        f["번호"] = "가상-%06d" % i
    return firms, (n_rows, e_rows, s_rows), model, notes, cell_total


def self_check(firms, rows, model, cell_total):
    n_rows, e_rows, s_rows = rows
    agg = {}
    for f in firms:
        a = agg.setdefault((f["산업중분류"], f["기업규모"]), [0, 0, 0])
        a[0] += 1; a[1] += f["종사자수"]; a[2] += f["매출액_백만원"]
        assert f["종사자수"] >= 1 and f["매출액_백만원"] >= 1
        r = m.ROW[f["기업규모"]]
        if r is not None and f["기업규모"] != m.MID_UP:   # 중소기업 묶음은 그 묶음에 없는 구간이 나오면 안 됨
            assert model.emp_n[r][m.EMP.index(f["종사자규모"])] > 0, f
            assert model.sal_n[r][m.SALES.index(f["매출액규모"])] > 0, f
    bad = []
    for code in (c for c in n_rows if c != "C"):
        for cls, n in m.classes_of(n_rows[code]).items():
            got = agg[(code, cls)]
            want = (n, cell_total(e_rows, code, cls), cell_total(s_rows, code, cls) * 100)
            if tuple(got) != want:
                bad.append([code, cls, got, list(want)])
    assert len(firms) == n_rows["C"]["전체기업"]
    return bad


def main():
    firms, rows, model, notes, cell_total = generate()
    bad = self_check(firms, rows, model, cell_total)
    cols = ["번호", "시도", "산업중분류", "산업이름", "기업규모", "조직형태", "종사자수", "매출액_백만원", "종사자규모", "매출액규모", "업력"]
    for fname, data in (("가상기업_경기제조업_값.csv", firms), ("가상기업_값_보기300.csv", firms[:300])):
        with io.open(os.path.join(m.HERE, fname), "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=cols)
            w.writeheader()
            w.writerows(data)
    tot_e, tot_s = sum(f["종사자수"] for f in firms), sum(f["매출액_백만원"] for f in firms)
    top = {}
    for f in firms:
        if f["기업규모"] in (m.OUT, m.MID_UP):
            top.setdefault(f["산업중분류"], []).append(f["매출액_백만원"])
    out = {
        "만든 기업 수": len(firms), "종사자 합": tot_e, "매출액 합(억원)": tot_s // 100,
        "표의 경기 제조업 계": {"종사자": rows[1]["C"]["전체기업"], "매출액(억원)": rows[2]["C"]["전체기업"]},
        "칸 합계가 표와 다른 칸(기업수·종사자·매출)": bad, **notes,
        "큰 기업 업종별 맨 위 한 곳의 매출 몫%(가상)": {c: round(100 * max(v) / sum(v), 1) for c, v in sorted(top.items())},
    }
    io.open(os.path.join(m.HERE, "만든결과2_자기검사.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok", len(firms), "bad", len(bad), "tiltfail", len(notes["목표 평균에 못 맞춘 칸"]), "unfixed", len(notes["합계를 못 맞춘 칸"]))


if __name__ == "__main__":
    main()
