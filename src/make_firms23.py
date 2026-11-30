# -*- coding: utf-8 -*-
"""42단계: 제조업 법인(종사자 10명 이상)에 「자본금규모_2024」 열(대조표_42단계, 견줄 표 받기 전에 커밋).
재료: 광업제조업조사 2024 DT_1FJY1102(회사법인 업종 × 자본금 8구간 × 종사자 8구간 기업 수),
      DT_1FJY1104(같은 칸의 부가가치 — 같은 종사자 구간 안에서 자본금이 클수록 얼마나 큰지).
방법: 칸(업종 × 종사자 구간)마다 재료 몫대로 자본금 구간을 나누어 붙인다. 열쇠 = log(매출) + σ·z 가 큰 기업부터 큰 자본금.
  우리 판: σ를 재료(부가가치 비)에 맞춰 고름. 무관 판: 열쇠 = z(매출과 무관). 순서 판: σ = 0(매출 순서 그대로).
견줄 표(만들 때 안 씀): 기업활동조사 2024 DT_1EP1302_1·_2(제조업 × 종사자 × 자본금 기업 수·매출액).
실행: python make_firms23.py make | fake | verify | export  [--public: 공개 본판 위에서, 파일 이름 뒤에 _본판]
  --public 없이 돌리면 공개하지 않은 작업 판(큰 기업 값을 비우기 전) 파일을 읽으므로, 공개 저장소만으로는 사전 검증을 다시 낼 수 없음.
견줄 표를 받은 뒤 고친 것(판정 규칙은 그대로): 매출 표(_2)의 항목 번호 읽기(TS), --public·export 추가, 빈 값·중복 번호·재료 0칸 검사."""
import collections, csv, io, json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 42
PUB = "--public" in sys.argv   # 공개 본판 위에서 같은 방법으로 다시 붙임(판정은 「다시 잼」)
SRC = os.path.join(HERE, "공개준비", "2판", "가상기업_제조업_2024_본판.csv") if PUB else os.path.join(HERE, "가상기업_제조업_2024.csv")
SUF = "_본판" if PUB else ""
OUT = os.path.join(HERE, "가상기업_제조업_2024_자본금%s.csv" % SUF)
EMP = [(19, "2"), (49, "3"), (99, "4"), (199, "5"), (299, "6"), (499, "7"), (999, "8"), (10 ** 9, "9")]   # 1FJY 종사자 코드
CAP = ["1", "2", "3", "4", "5", "6", "7", "8"]   # 1억 미만 … 500억 이상(1FJY 자본금 코드)
CAP_NM = {"1": "1억 미만", "2": "1~2억", "3": "2~5억", "4": "5~10억", "5": "10~50억", "6": "50~100억", "7": "100~500억", "8": "500억 이상"}
GRID = [0, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5, 8, 12]
INF = None   # 무관 판


def emp_code(e):
    return next(c for up, c in EMP if e <= up)


def material():
    n, va = {}, {}
    for f, dst in (("FJY1102_2024.json", n), ("FJY1104_2024.json", va)):
        for r in json.load(io.open(os.path.join(HERE, "kosis_raw", f), encoding="utf-8")):
            if r["C2"] == "1" and r["C1"].startswith("C") and r["DT"] not in ("X", "-", ""):
                dst[(r["C1"], r["C4"], r["C3"])] = float(r["DT"])
    return n, va


def firms():
    out = collections.defaultdict(list)
    for r in csv.DictReader(io.open(SRC, encoding="utf-8-sig")):
        if r["조직형태"] == "법인기업" and r["종사자수"] and r["매출액_백만원"] and int(r["종사자수"]) >= 10 and r["산업중분류"].isdigit():
            out[("C" + r["산업중분류"].zfill(2), emp_code(int(r["종사자수"])))].append(r)
    return out


def shares(n, cell):
    """칸의 자본금 몫. 칸이 비면 제조업 전체의 같은 종사자 구간."""
    ind, ec = cell
    row = [n.get((ind, ec, c), 0) for c in CAP]
    if sum(row) == 0:
        row = [n.get(("C", ec, c), 0) for c in CAP]
        assert sum(row) > 0, "재료의 제조업 전체 칸도 비어 있음: " + ec
        return row, "제조업 전체로 넓힘"
    return row, ""


def assign(cells, n, sigma, seed=SEED):
    rng = random.Random(seed)
    got, notes = {}, collections.Counter()
    nos = [f["번호"] for fs in cells.values() for f in fs]
    assert len(nos) == len(set(nos)), "번호가 겹침"
    for cell in sorted(cells):
        fs = cells[cell]
        row, note = shares(n, cell)
        if note:
            notes[note] += 1
        tot = sum(row)
        raw = [len(fs) * x / tot for x in row]
        k = [int(x) for x in raw]
        for i in sorted(range(len(CAP)), key=lambda i: raw[i] - k[i], reverse=True)[:len(fs) - sum(k)]:
            k[i] += 1
        keyed = []
        for f in fs:
            z = rng.gauss(0, 1)
            keyed.append(((z if sigma is INF else math.log(max(int(f["매출액_백만원"]), 1)) + sigma * z), f["번호"], f))
        keyed.sort(key=lambda t: t[0], reverse=True)
        i = 0
        for c, kk in zip(reversed(CAP), reversed(k)):
            for _, no, f in keyed[i:i + kk]:
                got[no] = c
            i += kk
    return got, notes


def q_target(n, va):
    """같은 칸 안에서 자본금 구간 평균 부가가치 ÷ 칸 평균, 기업 수로 묶음(재료 쪽)."""
    num, den = collections.Counter(), collections.Counter()
    for (ind, ec, c), x in n.items():
        if ind == "C" or c == "0" or ec == "0" or x == 0:
            continue
        tot_n, tot_v = n.get((ind, ec, "0"), 0), va.get((ind, ec, "0"), 0)
        if tot_n and tot_v and (ind, ec, c) in va:
            num[c] += x * (va[(ind, ec, c)] / x) / (tot_v / tot_n)
            den[c] += x
    return {c: num[c] / den[c] for c in CAP if den[c]}, den


def q_synth(cells, got):
    num, den = collections.Counter(), collections.Counter()
    for cell, fs in cells.items():
        m = sum(int(f["매출액_백만원"]) for f in fs) / len(fs)
        by = collections.defaultdict(list)
        for f in fs:
            by[got[f["번호"]]].append(int(f["매출액_백만원"]))
        for c, v in by.items():
            num[c] += len(v) * (sum(v) / len(v)) / m
            den[c] += len(v)
    return {c: num[c] / den[c] for c in CAP if den[c]}


def loss(qs, qt, w):
    tw = sum(w.values())
    return sum(w[c] / tw * (math.log(qs[c]) - math.log(qt[c])) ** 2 for c in qt if c in qs and qs[c] > 0)


def ep_cells(got, cells):
    """견줄 칸: 종사자 50~99 / 100~299 / 300 이상 × 자본금 5~10·10~50·50~100·100~500·500억 이상, 칸 안 평균 매출 ÷ 그 종사자 구간(5억 이상) 평균."""
    grp = lambda e: "50~99" if e < 100 else ("100~299" if e < 300 else "300 이상")
    s = collections.defaultdict(list)
    for fs in cells.values():
        for f in fs:
            e, c = int(f["종사자수"]), got[f["번호"]]
            if e >= 50 and c in ("4", "5", "6", "7", "8"):
                s[(grp(e), c)].append(int(f["매출액_백만원"]))
    out = {}
    for g in ("50~99", "100~299", "300 이상"):
        allv = [x for c in "45678" for x in s[(g, c)]]
        for c in "45678":
            if s[(g, c)] and allv:
                out["%s|%s" % (g, CAP_NM[c])] = {"기업": len(s[(g, c)]), "비": (sum(s[(g, c)]) / len(s[(g, c)])) / (sum(allv) / len(allv))}
    return out


def make():
    n, va = material()
    cells = firms()
    qt, w = q_target(n, va)
    fit = {}
    for sg in GRID:
        got, _ = assign(cells, n, sg)
        fit[str(sg)] = round(loss(q_synth(cells, got), qt, w), 5)
    best = min(GRID, key=lambda sg: fit[str(sg)])
    res = {"재료 칸 안 부가가치 비(자본금 구간)": {CAP_NM[c]: round(v, 3) for c, v in qt.items()}, "σ별 어긋남": fit, "고른 σ": best,
           "기업 수(법인 10명 이상)": sum(map(len, cells.values()))}
    variants = {"우리": best, "무관": INF, "순서": 0}
    gots = {}
    for name, sg in variants.items():
        got, notes = assign(cells, n, sg)
        gots[name] = got
        res[name] = {"σ": "무관" if sg is INF else sg, "칸 안 매출 비": {CAP_NM[c]: round(v, 3) for c, v in q_synth(cells, got).items()},
                     "넓힌 칸": dict(notes), "견줄 칸 가상 값": {k: {"기업": v["기업"], "비": round(v["비"], 3)} for k, v in ep_cells(got, cells).items()}}
    with io.open(OUT, "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.writer(fp)
        wr.writerow(["번호", "자본금규모_2024", "자본금_무관", "자본금_순서"])
        for no in gots["우리"]:
            wr.writerow([no, CAP_NM[gots["우리"][no]], CAP_NM[gots["무관"][no]], CAP_NM[gots["순서"][no]]])
    io.open(os.path.join(HERE, "만든결과23_자본금%s.json" % SUF), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("우리", "무관", "순서")}, ensure_ascii=False))


def judge(syn, ep):
    """syn: {판: {칸: 비}}, ep: {칸: 비 또는 None}. 대조표 3절."""
    keys = [k for k in ep if ep[k] is not None and all(k in syn[v] for v in syn)]
    out = {"쓴 칸": len(keys)}
    if len(keys) < 10:
        out["판정"] = "판정 불가"
        out["까닭"] = "견줄 칸 10곳 미만"
        return out
    med = lambda xs: sorted(xs)[len(xs) // 2] if len(xs) % 2 else sum(sorted(xs)[len(xs) // 2 - 1:len(xs) // 2 + 1]) / 2
    e = {v: [abs(math.log(syn[v][k] / ep[k])) for k in keys] for v in syn}
    power = med([abs(math.log(syn["우리"][k] / syn["순서"][k])) for k in keys])
    out.update({"중위 e": {v: round(med(e[v]), 3) for v in e}, "우리 e ≤ log1.5 칸": sum(x <= math.log(1.5) for x in e["우리"]), "힘(우리 대 순서 중위)": round(power, 3),
                "보고: 우리 대 무관 중위 차이(씨앗 잡음과 비슷해 판정에 안 씀)": round(med([abs(math.log(syn["우리"][k] / syn["무관"][k])) for k in keys]), 3)})
    if power < 0.1:
        out["판정"] = "판정 불가"
        out["까닭"] = "우리 판과 순서 판이 거의 같음"
    elif med(e["우리"]) < med(e["순서"]) and out["우리 e ≤ log1.5 칸"] >= math.ceil(2 * len(keys) / 3):
        out["판정"] = "통과"   # 무관 판보다 가까운지는 보고만(재료가 말하는 구간 안 관계가 약해 둘의 차이가 씨앗 잡음만 함)
    else:
        out["판정"] = "통과 못 함"
    return out


def fake():
    """견줄 표를 받기 전 규칙 시험: 가상 판 하나를 「정답」으로 두고 judge가 맞게 가르는지."""
    res = json.load(io.open(os.path.join(HERE, "만든결과23_자본금%s.json" % SUF), encoding="utf-8"))
    syn = {v: {k: x["비"] for k, x in res[v]["견줄 칸 가상 값"].items()} for v in ("우리", "무관", "순서")}
    n, va = material()
    cells = firms()
    half = (res["고른 σ"] + 5) if res["고른 σ"] is not None else 5   # 관계를 약하게 한 틀린 판(σ를 키움)
    got, _ = assign(cells, n, half, seed=SEED + 1)
    weak = {k: v["비"] for k, v in ep_cells(got, cells).items()}
    got2, _ = assign(cells, n, res["고른 σ"], seed=SEED + 1)
    same = {k: v["비"] for k, v in ep_cells(got2, cells).items()}   # 같은 σ, 다른 씨앗(옳은 판)
    out = {"정답 = 우리와 같은 σ(다른 씨앗)": judge(syn, same), "정답 = 무관": judge(syn, syn["무관"]), "정답 = 순서": judge(syn, syn["순서"]),
           "정답 = 관계를 약하게(σ + 5)": judge(syn, weak)}
    io.open(os.path.join(HERE, "시험42_가짜견줄표%s.json" % SUF), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


def verify():
    res = json.load(io.open(os.path.join(HERE, "만든결과23_자본금%s.json" % SUF), encoding="utf-8"))
    syn = {v: {k: x["비"] for k, x in res[v]["견줄 칸 가상 값"].items()} for v in ("우리", "무관", "순서")}
    cnt, sal = {}, {}
    T = {"T03": "5~10억", "T04": "10~50억", "T05": "50~100억", "T06": "100~500억", "T07": "500억 이상"}
    TS = {"T10": "5~10억", "T11": "10~50억", "T12": "50~100억", "T13": "100~500억", "T14": "500억 이상"}   # 매출 표(_2)는 항목 번호가 다름(읽기 고침, 판정 규칙 그대로)
    G = {"1": "50~99", "2": "100~299", "3": "100~299", "4": "300 이상", "5": "300 이상", "6": "300 이상"}
    for f, dst, tm in (("EP1302_1_2024.json", cnt, T), ("EP1302_2_2024.json", sal, TS)):
        for r in json.load(io.open(os.path.join(HERE, "kosis_raw", f), encoding="utf-8")):
            if r["C1"] == "C" and r["C2"] in G and r["ITM_ID"] in tm:
                key = (G[r["C2"]], tm[r["ITM_ID"]])
                v = None if r["DT"] in ("X", "-", "") else float(r["DT"])
                dst.setdefault(key, []).append(v)
    ep = {}
    for g in ("50~99", "100~299", "300 이상"):
        if any(None in cnt.get((g, c), [None]) or None in sal.get((g, c), [None]) for c in T.values()):
            for c in T.values():
                ep["%s|%s" % (g, c)] = None   # 구간 안 칸 하나라도 가려지면 그 종사자 구간 전체를 뺌
            continue
        tn = sum(sum(cnt[(g, c)]) for c in T.values())
        ts = sum(sum(sal[(g, c)]) for c in T.values())
        for c in T.values():
            n_, s_ = sum(cnt[(g, c)]), sum(sal[(g, c)])
            ep["%s|%s" % (g, c)] = (s_ / n_) / (ts / tn) if n_ else None
    out = {"조사 비": {k: (round(v, 3) if v else None) for k, v in ep.items()}}
    out.update(judge(syn, ep))
    io.open(os.path.join(HERE, "검증42_자본금%s.json" % SUF), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))


def export():
    """공개 실험 열 파일(4.2판): 본판 위에서 붙인 우리 판만, 번호와 자본금규모_실험 두 열."""
    assert PUB, "--public 으로만"
    dst = os.path.join(HERE, "공개준비", "저장소_추가", "synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv")
    rows = list(csv.DictReader(io.open(OUT, encoding="utf-8-sig")))
    now = {f["번호"] for fs in firms().values() for f in fs}
    assert now == {r["번호"] for r in rows}, "중간 파일이 지금 본판의 대상과 다름(make --public 을 다시 돌릴 것)"
    order = [r["번호"] for r in csv.DictReader(io.open(SRC, encoding="utf-8-sig"))]   # 본판 차례대로
    got = {r["번호"]: r["자본금규모_2024"] for r in rows}
    with io.open(dst, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["번호", "자본금규모_실험"])
        n = 0
        for no in order:
            if no in got:
                w.writerow([no, got[no]])
                n += 1
    assert n == len(got) == 54213, n
    print("ok", n, dst)


if __name__ == "__main__":
    cmds = {"make": make, "fake": fake, "verify": verify, "export": export}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        raise SystemExit("쓰는 법: python make_firms23.py make|fake|verify|export [--public]")
    cmds[sys.argv[1]]()
