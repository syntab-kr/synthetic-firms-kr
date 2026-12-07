# 59단계: 시나리오 노출 실험 열(예측 아님) — 수위탁 · 내연차 부품 · 시도 × 업종 입지계수. 본판은 읽기만 한다.
# 규칙은 docs/방법과_검증.md 15-1(표 값을 열기 전에 적어 둠). 값을 본 뒤 몫 · 문턱은 바꾸지 않았고, 대상은 한 번 줄임(15-2).
# 쓰는 법(저장소 맨 위에서): python src/step59_exposure.py data <결과 폴더>
#   -> <결과 폴더>/mfg_시나리오노출_실험.csv(번호 + 세 열, data/의 …_scenario_exposure_experimental.csv.gz를 푼 것과 같은 바이트),
#      검수_59단계.json(관문 · 집계). 관문이 하나라도 실패하면 csv를 남기지 않는다.
# 충격을 넣은 결과 값(매출 변화 등)이나 폐업 표시는 만들지 않는다. 노출 꼬리표일 뿐이다.
import csv, gzip, hashlib, io, json, math, os, random, statistics, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_firms4 as f4   # 실태조사 표 읽기(sme_table)와 업종 × 규모 몫 맞추기(fit_shares): 본판 성향 열과 같은 함수
import validate2 as v

SEED, P_ICE, ICE_EMP = 59, 0.47, (0.42, 0.52)
TARGET = ("소기업(소상공인 제외)", "중기업")
COLS = ("수위탁_실험", "내연차부품노출_실험", "시도업종입지계수_실험")
SG = ("수급기업·1순위 위탁기업 대기업", "수급기업·1순위 위탁기업 중소", "수급기업 아님")
ICE = ("신품 부품·내연 노출", "신품 부품·노출 아님", "부품 아님")
BANDS = ((10, 19, "2"), (20, 49, "3"), (50, 99, "4"), (100, 199, "5"), (200, 299, "6"), (300, 499, "7"), (500, 999, "8"), (1000, 10 ** 9, "9"))
SUBS = ("C301", "C302", "C303", "C304")
SIDO = {"11": ("서울", "서울특별시"), "21": ("부산", "부산광역시"), "22": ("대구", "대구광역시"), "23": ("인천", "인천광역시"),
        "24": ("광주", "광주광역시"), "25": ("대전", "대전광역시"), "26": ("울산", "울산광역시"), "29": ("세종", "세종특별자치시"),
        "31": ("경기", "경기도"), "32": ("강원", "강원특별자치도", "강원도"), "33": ("충북", "충청북도"), "34": ("충남", "충청남도"),
        "35": ("전북", "전북특별자치도", "전라북도"), "36": ("전남", "전라남도"), "37": ("경북", "경상북도"), "38": ("경남", "경상남도"),
        "39": ("제주", "제주특별자치도")}
MAIN = "synthetic_firms_kr_mfg_2024_v2.csv"


def sround(x, rng):
    """확률 반올림: 기대값이 x인 정수."""
    k = int(math.floor(x))
    return k + (rng.random() < x - k)


def allot(idx, p, rng):
    """idx 가운데 정확히 sround(len*p)곳을 무작위로 고름 -> (고른 번호 집합, 목표 개수)."""
    k = sround(len(idx) * p, rng)
    return set(rng.sample(list(idx), k)), k


def lq(e_rj, e_r, e_j, e):
    return None if None in (e_rj, e_r, e_j) or not (e_r and e_j and e) else round((e_rj / e_r) / (e_j / e), 3)


def pick_def(row):
    """수급기업 비중 a7(%)이 어느 합인지 -> '가' / '나' / None. a1만 업체수(개), a2~a7은 업체수 대비 %."""
    a = {k: row.get(k) for k in ("a2", "a3", "a5", "a6", "a7")}
    cands = {"가": ("a2", "a6"), "나": ("a3", "a5")}
    calc = {"가": lambda: 100 - a["a2"] - a["a6"], "나": lambda: a["a3"] + a["a5"]}
    ok = [k for k, need in cands.items()
          if a["a7"] is not None and None not in (a[need[0]], a[need[1]]) and abs(calc[k]() - a["a7"]) <= 0.15]
    return ok[0] if len(ok) == 1 else None   # 빈 값이 끼거나 두 후보가 다 맞으면 정하지 않음(멈춤)


def band_of(n):
    for lo, hi, b in BANDS:
        if lo <= n <= hi:
            return b
    return None


def mh_or(event, expo, cell):
    """칸으로 묶은 Mantel–Haenszel 오즈비(세 목록은 줄마다 같은 차례)."""
    t = {}
    for e, x, c in zip(event, expo, cell):
        q = t.setdefault(c, [0, 0, 0, 0])
        q[(0 if x else 2) + (0 if e else 1)] += 1
    num = sum(a * d / (a + b + cc + d) for a, b, cc, d in t.values())
    den = sum(b * cc / (a + b + cc + d) for a, b, cc, d in t.values())
    return round(num / den, 3) if den > 0 else None


def tbl(name, key2, itm=None):
    """KOSIS 표 -> {C1: {C2: 값 또는 None(비밀·빈 값)}}, {C1: 이름}."""
    by, nm = {}, {}
    for r in v.load(name):
        if itm and r.get("ITM_ID") != itm:
            continue
        by.setdefault(r["C1"], {})[r[key2]] = v.num(r["DT"])
        nm[r["C1"]] = r["C1_NM"]
    return by, nm


def read_inputs():
    p_i, p_s, p_all = f4.sme_table("S59_G26019", lambda d: d["a7"] / 100)   # 1단계 수급기업 몫(137줄)
    raw_all = {}
    for r in v.load("S59_G26019"):
        if r["C1"] == f4.SME_ALL:
            raw_all[r["C2"]] = v.num(r["DT"])
            assert "제조" in r["C1_NM"], r["C1_NM"]
    definition = pick_def(raw_all)
    assert definition, "수급기업 비중의 정의를 산수로 못 맞춤 — 멈춤"
    b21, n21 = tbl("S59_G26021", "C2")   # 2단계 1순위 위탁기업 대기업 몫(제조업 소·중)
    assert "제조" in n21["a9"] and n21["a10"] == "소기업" and n21["a11"] == "중기업", (n21["a9"], n21["a10"], n21["a11"])
    big = [b21[c]["7"] / (b21[c]["7"] + b21[c]["8"]) for c in ("a10", "a11")]
    assert all(0 <= x <= 1 for x in big)
    b22, n22 = tbl("S59_G26022", "C2")
    assert n22["a10"] == "소기업" and n22["a11"] == "중기업"
    dep = [b22[c].get("16142T2514") for c in ("a10", "a11")]
    fj, _ = tbl("S59_FJY1109_2024", "C2", itm="T10")   # 소분류 몫(10명 이상 기업체수)
    p303 = {}
    for b in ["0"] + [x[2] for x in BANDS]:   # 비밀 값이 없는 구간(합계 줄 "0" 포함)은 모두 C30 = 네 소분류 합(±1)
        vals, tot = [fj[s].get(b) for s in SUBS], fj["C30"].get(b)
        if None not in vals and tot is not None:
            assert abs(tot - sum(vals)) <= 1, ("C30 ≠ 소분류 합", b)
    pooled = fj["C303"]["0"] / sum(fj[s]["0"] for s in SUBS)
    for lo, hi, b in BANDS:
        vals = [fj[s].get(b) for s in SUBS]
        tot = fj["C30"].get(b)
        p303[b] = pooled if None in vals or tot is None or tot < 30 else vals[2] / sum(vals)
    E, names = {}, {}   # 시도 × 중분류 종사자(10명 이상 사업체)
    for code in ["00"] + list(SIDO):
        by, nm = tbl("S59_FS1101_" + code, "C2", itm="T02")
        E[code] = by[code]
        names[code] = nm[code]
    for code, ok in SIDO.items():
        assert names[code] in ok[1:], ("시도 이름", code, names[code])
    return dict(p_i=p_i, p_s=p_s, p_all=p_all, definition=definition, big=big, dep=dep, p303=p303, pooled=pooled, E=E)


def build(rows, I, rng):
    out = {r["번호"]: {c: "" for c in COLS} for r in rows}
    target = [r for r in rows if r["기업규모"] in TARGET]
    gates, cells = {}, {}
    # 수위탁: 업종 × 규모 칸마다 정확한 개수
    N = {i: [0, 0] for i in f4.SME_IND}
    for r in target:
        if r["산업중분류"] in N:
            N[r["산업중분류"]][TARGET.index(r["기업규모"])] += 1
    P, miss = f4.fit_shares(N, {i: [I["p_i"][i], 1 - I["p_i"][i]] for i in f4.SME_IND}, [[x, 1 - x] for x in I["p_s"]])
    by_cell = {}
    for r in target:
        by_cell.setdefault((r["산업중분류"], TARGET.index(r["기업규모"])), []).append(r["번호"])
    want = []   # (번호 목록, 셀 값 집합, 목표 개수): 다 쓴 뒤 out에서 따로 다시 세어 견줌
    for (i, s), ids in sorted(by_cell.items()):
        p = P[i][s][0] if i in P else I["p_s"][s]   # 업종 「미상」 줄은 표에 업종 줄이 없어 규모별 몫(15-2)
        sg, k = allot(ids, p, rng)
        big, k2 = allot(sorted(sg), I["big"][s], rng)
        want += [(ids, "수위탁_실험", SG[:2], k), (ids, "수위탁_실험", SG[:1], k2)]
        for b in ids:
            out[b]["수위탁_실험"] = SG[0] if b in big else SG[1] if b in sg else SG[2]
        cells[(i, s)] = (len(ids), len(sg))
    gates["fit_shares 규모별 못 맞춘 최대 차 %p"] = miss
    gates["업종 미상 대상 줄(규모별 몫)"] = sum(len(ids) for (i, s), ids in by_cell.items() if i not in P)
    # 내연차 부품: 10명 미만(매출로 중기업)은 소분류 표 밖이라 빈칸
    c30_all = [r for r in target if r["산업중분류"] == "30"]
    under = {r["번호"] for r in c30_all if (v.num(r["종사자수"]) if r["종사자수"] else None) is not None and v.num(r["종사자수"]) < 10}
    c30 = [r for r in c30_all if r["번호"] not in under]
    emp = {r["번호"]: v.num(r["종사자수"]) for r in c30}
    gates["10명 미만 대상 C30 줄(빈칸)"] = len(under)
    grp = {}
    for r in c30:
        b = band_of(emp[r["번호"]]) if emp[r["번호"]] is not None else None
        grp.setdefault(b, []).append(r["번호"])
    parts = set()
    for b, ids in sorted(grp.items(), key=lambda x: str(x[0])):
        got, k = allot(sorted(ids), I["p303"].get(b, I["pooled"]), rng)   # 종사자 구간마다 정확한 개수(소·중 함께)
        want.append((ids, "내연차부품노출_실험", ICE[:2], k))
        parts |= got
    ice, k = allot(sorted(parts), P_ICE, rng)
    want.append((list(emp), "내연차부품노출_실험", ICE[:1], k))
    for b in emp:
        out[b]["내연차부품노출_실험"] = ICE[0] if b in ice else ICE[1] if b in parts else ICE[2]
    e_all = sum(emp[b] or 0 for b in parts)
    ice_emp = sum(emp[b] or 0 for b in ice) / e_all if e_all else None
    gates["10명 미만 대상 C30 줄 빈칸"] = all(out[b]["내연차부품노출_실험"] == "" for b in under)
    gates["칸별 배정 개수 = 목표(결과에서 다시 셈)"] = all(sum(out[b][c] in vals for b in ids) == k for ids, c, vals, k in want)
    gates["대상 줄 수위탁 빈칸 없음"] = all(out[r["번호"]]["수위탁_실험"] in SG for r in target)
    gates["내연 노출 종사자 몫"] = round(ice_emp, 3) if ice_emp is not None else None
    gates["내연 노출 종사자 몫 42~52%"] = ice_emp is not None and ICE_EMP[0] <= ice_emp <= ICE_EMP[1]
    # 입지계수: 뽑기 없음
    short = {ok[0]: code for code, ok in SIDO.items()}
    gates["본판 시도 = 17곳(1:1)"] = {r["시도"] for r in rows if r["시도"]} == set(short)
    E, why = I["E"], Counter()
    for r in rows:
        if r["시도"] not in short or r["산업중분류"] in ("", "미상"):
            why["업종 미상 · 시도 없음"] += 1
            continue
        c, j = short[r["시도"]], "C" + r["산업중분류"]
        x = lq(E[c].get(j), E[c].get("C"), E["00"].get(j), E["00"].get("C"))
        if x is None:
            why["표에 줄 없음" if j not in E[c] else "비밀(X)"] += 1
        out[r["번호"]]["시도업종입지계수_실험"] = "" if x is None else x
    gates["입지계수 빈 줄 까닭"] = dict(why)
    gates["입지계수 0으로 반올림된 줄 없음"] = not any(out[b]["시도업종입지계수_실험"] == 0 for b in out)
    return out, gates, cells, len(parts), len(ice), len(c30)


def report(rows, out, I, cells):
    tgt = [r for r in rows if r["기업규모"] in TARGET]
    sg = lambda r: out[r["번호"]]["수위탁_실험"] in SG[:2]
    ind = {}
    for (i, s), (n, k) in cells.items():
        ind.setdefault(i, [0, 0])
        ind[i][0] += n; ind[i][1] += k
    by_ind = {i: [round(100 * k / n, 1), round(100 * I["p_i"][i], 1) if i in I["p_i"] else None] for i, (n, k) in sorted(ind.items()) if n}
    by_size = {}
    for s, name in enumerate(TARGET):
        g = [r for r in tgt if r["기업규모"] == name]
        by_size[name] = [round(100 * sum(map(sg, g)) / len(g), 1) if g else None, round(100 * I["p_s"][s], 1)]
    big = {}
    for name in TARGET:
        n_sg = sum(sg(r) for r in tgt if r["기업규모"] == name)
        big[name] = round(100 * sum(out[r["번호"]]["수위탁_실험"] == SG[0] for r in tgt if r["기업규모"] == name) / n_sg, 1) if n_sg else None
    cell = [r["산업중분류"] + "|" + r["기업규모"] for r in tgt]
    n_cell = Counter(cell)
    rel = {}
    for col, yes in (("연구개발_2024", lambda x: x == "함"), ("수출_2024", lambda x: x not in ("", "내수"))):
        keep = [k for k, r in enumerate(tgt) if r[col] != "" and n_cell[cell[k]] >= 200]   # 200곳 이상 칸만
        rel["수급기업 × " + col] = mh_or([yes(tgt[k][col]) for k in keep], [sg(tgt[k]) for k in keep], [cell[k] for k in keep])
    lqs = sorted(x for x in (out[r["번호"]]["시도업종입지계수_실험"] for r in rows) if x != "")
    return {"수급기업 몫 %_업종별_[가상, 표]": by_ind, "수급기업 몫 %_규모별_[가상, 표(대비만 씀)]": by_size,
            "수급기업 중 1순위 위탁기업 대기업 %_[가상]": big, "표의 1순위 대기업 몫 %": [round(100 * x, 1) for x in I["big"]],
            "칸 안 MH 오즈비(200곳 이상 칸)": rel,
            "입지계수": {"값 있는 줄": len(lqs), "빈 줄": len(rows) - len(lqs),
                       "최솟값·중앙값·최댓값": [lqs[0], statistics.median(lqs), lqs[-1]] if lqs else None}}


def main_path(src):
    """data 폴더면 압축 본판(없으면 csv), 파일이면 그 파일."""
    if not os.path.isdir(src):
        return src
    gz = os.path.join(src, MAIN + ".gz")
    return gz if os.path.exists(gz) else os.path.join(src, MAIN)


def read_main(src):
    p = main_path(src)
    fp = io.TextIOWrapper(gzip.open(p), encoding="utf-8-sig", newline="") if p.endswith(".gz") else \
        open(p, encoding="utf-8-sig", newline="")
    with fp:
        return list(csv.DictReader(fp))


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main(src, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    src_path = main_path(src)
    src_sha = sha_file(src_path)
    rows = read_main(src)
    I = read_inputs()
    out, gates, cells, n_part, n_ice, n_c30 = build(rows, I, random.Random(SEED))
    ids = [r["번호"] for r in rows]
    gates["번호 1:1·줄 수 같음"] = len(set(ids)) == len(ids) == len(out)
    gates["대상 밖 빈칸"] = all(out[r["번호"]]["수위탁_실험"] == "" for r in rows if r["기업규모"] not in TARGET) and \
        all(out[r["번호"]]["내연차부품노출_실험"] == "" for r in rows if r["기업규모"] not in TARGET or r["산업중분류"] != "30")
    gates["본판 지문 실행 전후 같음"] = sha_file(src_path) == src_sha
    path = os.path.join(out_dir, "mfg_시나리오노출_실험.csv")
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(("번호",) + COLS)
        for b in ids:
            w.writerow([b] + [out[b][c] for c in COLS])
    must = [k for k, x in gates.items() if x is False]
    csv_sha = sha_file(tmp)
    if must:
        os.remove(tmp)   # 관문 실패: 결과 csv를 남기지 않음(옛 결과도 지움)
        if os.path.exists(path):
            os.remove(path)
    else:
        os.replace(tmp, path)
    res = {"예측 아님": True, "씨앗": SEED, "관문": gates, "관문 실패": must,
           "수급기업 비중 정의": {"가": "100 − 위탁을 주기만 함(%) − 거래 없음(%)", "나": "위탁을 받기만 함(%) + 일부 재위탁(%)"}[I["definition"]],
           "입력": {"제조업 수급기업 비중 %(표)": round(100 * I["p_all"], 1), "1순위 위탁기업 대기업 몫 %(소·중)": [round(100 * x, 1) for x in I["big"]],
                  "의존도 %(수급기업 매출액 대비, 소·중, 칸 상수)": I["dep"], "구간별 신품 부품 몫 %": {b: round(100 * x, 1) for b, x in I["p303"].items()},
                  "합계 신품 부품 몫 %": round(100 * I["pooled"], 1)},
           "내연차": {"대상 C30 줄": n_c30, "신품 부품": n_part, "내연 노출": n_ice},
           "보고": report(rows, out, I, cells),
           "본판 파일": os.path.basename(src_path), "본판 SHA-256": src_sha,
           "결과 csv SHA-256": csv_sha, "결과 csv 남김": not must}
    json.dump(res, open(os.path.join(out_dir, "검수_59단계.json"), "w", encoding="utf-8", newline=""), ensure_ascii=False, indent=1)
    print("관문 실패 — 멈춤: %s" % must if must else "ok %s" % res["결과 csv SHA-256"][:16])
    sys.exit(1 if must else 0)


def selftest():
    rng = random.Random(1)
    got, k = allot(list(range(1000)), 0.3, rng)
    assert len(got) == k == 300   # 1000 × 0.3은 정수라 반올림 없이 정확히 300
    assert abs(sum(sround(2.4, rng) for _ in range(20000)) / 20000 - 2.4) < 0.02
    assert lq(20, 100, 50, 1000) == 4.0 and lq(None, 100, 50, 1000) is None
    assert pick_def({"a1": 5000, "a2": 10.0, "a3": 30.0, "a5": 5.0, "a6": 50.0, "a7": 40.0}) == "가"
    assert pick_def({"a1": 5000, "a2": 10.0, "a3": 30.0, "a5": 5.0, "a6": 50.0, "a7": 20.0}) is None
    assert pick_def({"a2": None, "a3": 30.0, "a5": 10.0, "a6": 42.9, "a7": 57.1}) is None    # 빈 값은 0으로 보지 않음
    assert pick_def({"a2": 10.0, "a3": 30.0, "a5": 10.0, "a6": 50.0, "a7": 40.0}) is None    # 두 후보가 다 맞으면 멈춤
    assert band_of(10) == "2" and band_of(1200) == "9"
    assert mh_or([True, False, True, False], [True, True, False, False], ["a"] * 4) == 1.0
    print("자기 시험 통과")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 3:
        main(sys.argv[1], sys.argv[2])
    else:
        sys.exit("쓰는 법: python src/step59_exposure.py data <결과 폴더>  또는  --selftest")
