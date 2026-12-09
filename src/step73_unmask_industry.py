# -*- coding: utf-8 -*-
# 73단계: 제조업 「업종 미상」 줄에 공표 합계로 업종을 되돌려 붙인 실험 열(4.6판). 본판은 읽기만 한다.
# 규칙은 docs/방법과_검증.md 16-1. 원표 칸 값(57칸 · 가린 13칸)을 본 상태에서 규칙을 정했고, 배정 결과를 내기 전에 코드를 적어 둠.
# 첫 실행 뒤 한 줄을 넓힘(16-1 「실행 뒤 고친 것」). 표준 라이브러리만 쓴다.
# 쓰는 법(저장소 맨 위에서): python src/step73_unmask_industry.py data <결과 폴더>
#         자기 시험:          python src/step73_unmask_industry.py --selftest
#   -> <결과 폴더>/mfg_업종미상복원_실험.csv(번호 + 세 열, 본판과 같은 줄 차례),
#      검수_73단계.json(관문 · 집계). 관문이 하나라도 실패하면 csv를 남기지 않는다.
#
# 규칙(요약)
#  1. 본판에 0곳인데 DT_BR11_A001의 (시도, 중분류, 전체기업)이 숫자로 공표(> 0)된 칸만 되돌린다. 그 칸의 기업 수 T를 정확히 맞춘다.
#     전체기업이 「*」(비밀)인 칸은 세부 규모 칸 값으로 역산하지 않고, 그 몫(미상 − 공표 합계)은 「미상」(완전가림미상)으로 둔다.
#  2. 규모 묶음 정합: 미상 줄을 중기업이상쪽(중기업 · 중소기업 외 · 중기업 이상(합침))과 소기업쪽(소상공인 · 소기업(소상공인 제외) · 소기업(합침))으로 나눈다.
#     칸마다 중기업이상쪽 개수 u의 범위 [lo, hi]를 그 칸에 공표된 값만으로 정한다(가린 값은 0이나 다른 값으로 메우지 않음):
#       소기업 공표 또는 (소상공인과 소상공인 제외 둘 다 공표) → lo = hi = T − 소기업
#       아니면 lo = 중기업(공표분) + 중소기업 외(공표분), hi = T − (소상공인(공표분) + 소상공인 제외(공표분))
#     완전가림미상 몫도 같은 식으로 [lo, hi]를 둔다(가린 칸들에 공표된 세부 값의 합만 씀). Σu = 미상 중기업이상쪽 줄 수.
#     하한에서 시작해 남는 개수는 가중치 max(0.1, B001 종사자 − 2 × T) 비례 최대잔여법으로 나눈다(상한에 닿으면 다시 나눔).
#     완전가림미상 몫의 가중치는 0.1(종사자 합계도 가려져 있어 크기 정보를 쓰지 않음).
#  3. 미상 줄이 소상공인 · 소기업(소상공인 제외)으로 나뉜 시도는, 소상공인 줄을 칸마다 공표된 소상공인 수만큼 정확히 배정한다
#     (공표 소상공인 합 = 미상 소상공인 줄 수여야 함, 관문). 소기업(소상공인 제외) 줄은 T − u − 소상공인.
#  4. 같은 (시도, 규모 묶음) 안에서 기업 고르기: 먼저 완전가림미상 몫을 씨앗 고정 무작위로 떼어 낸다(크기 정보 안 씀).
#     남은 줄은 크기 점수(값이 있으면 log(매출+1) + log(종사자+1), 큰 기업 빈칸 줄은 종사자 · 매출 구간 번호 합)의 순위 정규점수
#     + 표준정규 잡음(σ = 1)으로 줄 세우고, 되돌릴 칸을 공표 평균 규모 점수 log(C001/T + 1) + log(B001/T + 1)이 작은 칸부터 채운다.
#     → 평균 규모가 큰 칸에 큰 기업이 조금 더 자주 가지만 완전히 갈리지는 않는다.
#  본판의 다른 열(성향 · 실험 열)은 원래 「미상」 묶음으로 뽑혔다. 이 열의 업종과 다른 열 사이의 관계를 분석하지 말 것.
import csv, gzip, hashlib, io, json, math, os, random, shutil, statistics, sys, tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SEED = 73
MAINS = ("synthetic_firms_kr_mfg_2024_v2.csv.gz", "synthetic_firms_kr_mfg_2024_v2.csv", "가상기업_제조업_2024_본판.csv")
OUT_NAME = "mfg_업종미상복원_실험.csv"
COLS = ("번호", "복원_산업중분류_실험", "복원_산업이름_실험", "복원_구분")
KEEP, FILLED, HIDDEN = "원본유지", "공표합계복원", "완전가림미상"
UNK = "미상"
MICRO, SMALL, MID, OUT = "소상공인", "소기업(소상공인 제외)", "중기업", "중소기업 외"
SMALL_ALL, MID_UP = "소기업(합침)", "중기업 이상(합침)"
UP, LOW = (MID, OUT, MID_UP), (MICRO, SMALL, SMALL_ALL)
REM = "~"   # 완전가림미상 몫의 열쇠(중분류 코드보다 뒤에 정렬)
# 중분류 이름표(본판을 만든 make_firms.py의 NAMES와 같음, 관문에서 본판과 대조)
NAMES = {"10": "식료품", "11": "음료", "12": "담배", "13": "섬유제품", "14": "의복·모피", "15": "가죽·가방·신발",
         "16": "목재·나무제품", "17": "펄프·종이", "18": "인쇄·기록매체", "19": "코크스·석유정제", "20": "화학제품",
         "21": "의약품", "22": "고무·플라스틱", "23": "비금속 광물", "24": "1차 금속", "25": "금속 가공",
         "26": "전자부품·컴퓨터·통신", "27": "의료·정밀·광학", "28": "전기장비", "29": "기타 기계·장비",
         "30": "자동차·트레일러", "31": "기타 운송장비", "32": "가구", "33": "기타 제품", "34": "산업용 기계 수리"}
EMP = ["1인", "2~4인", "5~9인", "10~19인", "20~29인", "30~49인", "50~99인", "100~199인", "200~299인", "300~499인", "500인 이상"]
SALES = ["5천만원 이하", "5천만원~1억원", "1억원~5억원", "5억원~10억원", "10억원~50억원",
         "50억원~100억원", "100억원~500억원", "500억원 초과"]
SIZE = ("전체기업", "소기업", "소상공인", "소상공인 제외", "중기업", "중소기업 외")


def num(x):
    """KOSIS 값: 「*」·빈 값은 None(비밀 · 없음), 「-」는 0."""
    x = (x or "").strip()
    if x in ("", "*", "X", "x"):
        return None
    return 0.0 if x == "-" else float(x)


def a001_cells(rows):
    """A001 · B001 · C001 꼴 → ({(시도, 중분류 또는 'ALL', 규모): 값 또는 None}, 제조업 시도 이름 집합). 제조업(IM_C)만."""
    out = {}
    for r in rows:
        c1 = r.get("C1", "")
        if c1 == "IM_C":
            mid = "ALL"
        elif c1.startswith("IM_C_"):
            mid = c1[5:]
        else:
            continue
        sz = r["C3_NM"].strip()
        if sz in SIZE:
            out[(r["C2_NM"].strip(), mid, sz)] = num(r["DT"])
    return out


def load(name, raw_dir):
    with open(os.path.join(raw_dir, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def tvd(p, q):
    sp, sq = float(sum(p.values())), float(sum(q.values()))
    return 50.0 * sum(abs(p.get(k, 0) / sp - q.get(k, 0) / sq) for k in set(p) | set(q))


def a02(rows, col, A, sidos):
    """성적표 C-A02와 같은 셈: 시도 × 중분류(표가 가린 중분류와 미상은 시도마다 한 칸) 거리 %p."""
    mids = sorted({k[1] for k in A if k[1] != "ALL"})
    q, p = Counter(), Counter()
    for s in sidos:
        known = {m: A.get((s, m, "전체기업")) for m in mids}
        for m, v in known.items():
            if v is not None:
                q[(s, m)] = v
        q[(s, "가림·미상")] = (A.get((s, "ALL", "전체기업")) or 0) - sum(v for v in known.values() if v is not None)
    for r, m in zip(rows, col):
        k = (r["시도"], m)
        p[k if k in q and m in mids else (r["시도"], "가림·미상")] += 1
    return round(tvd(p, q), 2)


def bounds(get, T):
    """한 칸(또는 가린 칸 묶음)의 중기업이상쪽 개수 범위. get(규모) → 공표 값 또는 None."""
    sog = get("소기업")
    if sog is None and get("소상공인") is not None and get("소상공인 제외") is not None:
        sog = get("소상공인") + get("소상공인 제외")
    if sog is not None:
        return int(T - sog), int(T - sog)
    return int((get("중기업") or 0) + (get("중소기업 외") or 0)), int(T - ((get("소상공인") or 0) + (get("소상공인 제외") or 0)))


def spread(lo, hi, w, total):
    """하한 lo에서 시작해 total이 되도록 남는 개수를 가중치 w 비례 최대잔여법으로 나눔(상한 hi). 열쇠 차례는 sorted."""
    u = dict(lo)
    left = total - sum(u.values())
    while left > 0:
        room = [k for k in sorted(u) if u[k] < hi[k]]
        if not room:
            raise ValueError("남는 개수를 받을 칸이 없음")
        W = sum(w[k] for k in room)
        share = {k: left * w[k] / W for k in room}
        add = {k: min(int(share[k]), hi[k] - u[k]) for k in room}
        r = left - sum(add.values())
        for k in sorted((k for k in room if add[k] < hi[k] - u[k]), key=lambda k: (-(share[k] - int(share[k])), k))[:r]:
            add[k] += 1
        for k in room:
            u[k] += add[k]
        left = total - sum(u.values())
    return u


def rank_normal(xs):
    """값 목록 → 순위 정규점수(같은 값은 평균 순위, Φ⁻¹((순위 − 0.5)/n))."""
    n, nd = len(xs), statistics.NormalDist()
    order = sorted(range(n), key=lambda i: xs[i])
    rank, i = [0.0] * n, 0
    while i < n:
        j = i
        while j + 1 < n and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            rank[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return [nd.inv_cdf((r - 0.5) / n) for r in rank]


def size_scores(rows):
    """크기 점수의 순위 정규점수. 값이 있는 줄과 큰 기업 빈칸 줄(구간 번호)은 따로 순위를 매김."""
    z, groups = [0.0] * len(rows), {True: [], False: []}
    for i, r in enumerate(rows):
        groups[bool(r["종사자수"] and r["매출액_백만원"])].append(i)
    for has, idx in groups.items():
        if not idx:
            continue
        if has:
            xs = [math.log(float(rows[i]["매출액_백만원"]) + 1) + math.log(float(rows[i]["종사자수"]) + 1) for i in idx]
        else:
            xs = [(EMP.index(rows[i]["종사자규모"]) if rows[i]["종사자규모"] in EMP else 0) +
                  (SALES.index(rows[i]["매출액규모"]) if rows[i]["매출액규모"] in SALES else 0) for i in idx]
        for i, v in zip(idx, rank_normal(xs)):
            z[i] = v
    return z


def restore(rows, A, B, C, seed=SEED):
    """→ (줄마다 (코드, 이름, 구분) 목록, 관문 dict, 칸 기록 목록). rows는 본판 줄(dict) 목록."""
    rng = random.Random(seed)
    res = [(r["산업중분류"], r["산업이름"], KEEP) for r in rows]
    present = {(r["시도"], r["산업중분류"]) for r in rows if r["산업중분류"] != UNK}
    unk_by = {}
    for i, r in enumerate(rows):
        if r["산업중분류"] == UNK:
            unk_by.setdefault(r["시도"], []).append(i)
    mids = sorted({k[1] for k in A if k[1] != "ALL"})
    gates, cells, why = {}, [], []
    for s in sorted(unk_by):
        idx = unk_by[s]
        get = lambda m, z: A.get((s, m, z))
        cand = [m for m in mids if (s, m) not in present and (get(m, "전체기업") or 0) > 0]
        hidden = [m for m in mids if (s, m, "전체기업") in A and get(m, "전체기업") is None]
        T = {m: int(get(m, "전체기업")) for m in cand}
        n_rem = len(idx) - sum(T.values())
        if n_rem < 0 or any((s, m) in present for m in hidden) or (n_rem > 0 and not hidden):
            why.append([s, "미상 줄 수와 공표 합계가 맞지 않음"]); continue
        lo, hi, w = {}, {}, {}
        for m in cand:
            lo[m], hi[m] = bounds(lambda z: get(m, z), T[m])
            w[m] = max(0.1, (B.get((s, m, "전체기업")) or 0) - 2.0 * T[m])
        if n_rem:
            hs = lambda z: (sum(get(m, z) for m in hidden if get(m, z) is not None)
                            if any(get(m, z) is not None for m in hidden) else None)
            sog_lb = sum((get(m, "소기업") if get(m, "소기업") is not None else (get(m, "소상공인") or 0) + (get(m, "소상공인 제외") or 0))
                         for m in hidden)
            lo[REM] = int((hs("중기업") or 0) + (hs("중소기업 외") or 0))
            hi[REM] = int(max(lo[REM], n_rem - sog_lb))
            w[REM] = 0.1
        pools = {g: [i for i in idx if rows[i]["기업규모"] in g] for g in (UP, (MICRO,), (SMALL,), (SMALL_ALL,))}
        split = bool(pools[(MICRO,)] or pools[(SMALL,)])
        # 분리 시도: 공표 소상공인 합은 미상 소상공인 줄 수와 같아야 함(완전가림미상 몫이 있으면 그 이하 — 남는 줄은 미상 그대로)
        if split and (pools[(SMALL_ALL,)] or any(get(m, "소상공인") is None for m in cand)
                      or not (sum(get(m, "소상공인") for m in cand) == len(pools[(MICRO,)]) if not n_rem
                              else sum(get(m, "소상공인") for m in cand) <= len(pools[(MICRO,)]))):
            why.append([s, "소상공인 줄 수가 공표 소상공인 합과 다름"]); continue
        n_up = len(pools[UP])
        if any(lo[k] > hi[k] or lo[k] < 0 for k in lo) or not sum(lo.values()) <= n_up <= sum(hi.values()):
            why.append([s, "중기업이상쪽 개수를 범위 안에 둘 수 없음"]); continue
        u = spread(lo, hi, w, n_up)
        want = {UP: dict(u)}
        if split:
            want[(MICRO,)] = {m: int(get(m, "소상공인")) for m in cand}
            want[(SMALL,)] = {m: T[m] - u[m] - want[(MICRO,)][m] for m in cand}
            if n_rem:
                want[(MICRO,)][REM] = len(pools[(MICRO,)]) - sum(want[(MICRO,)].values())
                want[(SMALL,)][REM] = n_rem - u[REM] - want[(MICRO,)][REM]
        else:
            want[(SMALL_ALL,)] = {k: (T[k] if k != REM else n_rem) - u[k] for k in u}
        if any(v < 0 for d in want.values() for v in d.values()) or any(sum(want[g].values()) != len(pools[g]) for g in want):
            why.append([s, "규모 묶음별 개수가 줄 수와 맞지 않음"]); continue
        order = sorted(cand, key=lambda m: (math.log((C.get((s, m, "전체기업")) or 0) / T[m] + 1.0)
                                            + math.log((B.get((s, m, "전체기업")) or 0) / T[m] + 1.0), m))
        for g, cnt in want.items():
            pool = pools[g]
            k_rem = cnt.get(REM, 0)
            rem = set(rng.sample(pool, k_rem)) if k_rem else set()
            rest = [i for i in pool if i not in rem]
            z = size_scores([rows[i] for i in rest])
            key = [zz + rng.gauss(0.0, 1.0) for zz in z]
            ranked = [i for _, i in sorted(zip(key, rest))]
            at = 0
            for m in order:
                for i in ranked[at:at + cnt[m]]:
                    res[i] = (m, NAMES[m], FILLED)
                at += cnt[m]
            for i in rem:
                res[i] = (UNK, UNK, HIDDEN)   # 이름 칸도 「미상」(본판 산업이름은 「업종 미상」)
        for m in cand:
            cells.append({"시도": s, "중분류": m, "공표 기업 수": T[m], "중기업이상쪽 범위": [lo[m], hi[m]], "중기업이상쪽 배정": u[m],
                          "소상공인 배정": want.get((MICRO,), {}).get(m), "평균 규모 차례": order.index(m) + 1})
        if n_rem:
            cells.append({"시도": s, "중분류": "완전가림미상", "가린 칸": hidden, "기업 수": n_rem,
                          "중기업이상쪽 범위": [lo[REM], hi[REM]], "중기업이상쪽 배정": u[REM]})
    gates["시도마다 규칙대로 나눔(멈춘 시도 없음)"] = not why
    if why:
        gates["멈춘 시도"] = why
    return res, gates, cells


def check(rows, res, A, cells):
    """결과를 다시 세어 관문을 봄(배정 코드와 따로)."""
    g = {}
    got = Counter((r["시도"], m) for r, (m, _, k) in zip(rows, res) if k == FILLED)
    g["복원 칸별 개수 − 공표 기업 수 최대 차"] = max((abs(got[(c["시도"], c["중분류"])] - c["공표 기업 수"]) for c in cells if "공표 기업 수" in c), default=0)
    present = {(r["시도"], r["산업중분류"]) for r in rows if r["산업중분류"] != UNK}
    g["복원 칸이 모두 본판 0곳 · 전체기업 공표 칸"] = all((A.get((s, m, "전체기업")) or 0) > 0 and (s, m) not in present for s, m in got)
    up = Counter((r["시도"], m) for r, (m, _, k) in zip(rows, res) if k == FILLED and r["기업규모"] in UP)
    mic = Counter((r["시도"], m) for r, (m, _, k) in zip(rows, res) if k == FILLED and r["기업규모"] == MICRO)
    g["중기업이상쪽 개수가 범위 안"] = all(c["중기업이상쪽 범위"][0] <= up[(c["시도"], c["중분류"])] <= c["중기업이상쪽 범위"][1]
                                for c in cells if "공표 기업 수" in c)
    g["분리 시도 소상공인 개수 = 공표 값"] = all(mic[(c["시도"], c["중분류"])] == c["소상공인 배정"] for c in cells if c.get("소상공인 배정") is not None)
    g["원본유지 줄 값 그대로"] = all((m, n) == (r["산업중분류"], r["산업이름"]) for r, (m, n, k) in zip(rows, res) if k == KEEP) and \
        all(r["산업중분류"] != UNK for r, (_, _, k) in zip(rows, res) if k == KEEP)
    g["미상 줄만 바뀜"] = all(r["산업중분류"] == UNK for r, (_, _, k) in zip(rows, res) if k != KEEP)
    g["완전가림미상 줄은 미상 그대로"] = all(m == n == UNK for m, n, k in res if k == HIDDEN)
    g["이름표 = 본판 중분류 이름"] = all(NAMES.get(r["산업중분류"]) == r["산업이름"] for r in rows if r["산업중분류"] != UNK)
    g["복원 이름 = 이름표"] = all(NAMES[m] == n for m, n, k in res if k == FILLED)
    return g


def main_path(src):
    if not os.path.isdir(src):
        return src
    for n in MAINS:
        if os.path.exists(os.path.join(src, n)):
            return os.path.join(src, n)
    sys.exit("본판을 찾지 못함: %s 안에 %s" % (src, " / ".join(MAINS)))


def read_main(p):
    fp = io.TextIOWrapper(gzip.open(p), encoding="utf-8-sig", newline="") if p.endswith(".gz") else open(p, encoding="utf-8-sig", newline="")
    with fp:
        return list(csv.DictReader(fp))


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def run(src, out_dir, raw_dir=None):
    raw_dir = raw_dir or os.path.join(HERE, "kosis_raw")
    os.makedirs(out_dir, exist_ok=True)
    p = main_path(src)
    src_sha = sha_file(p)
    rows = read_main(p)
    A, B, C = (a001_cells(load(t, raw_dir)) for t in ("BR11_A001", "BR11_B001", "BR11_C001"))
    res, gates, cells = restore(rows, A, B, C)
    gates.update(check(rows, res, A, cells))
    ids = [r["번호"] for r in rows]
    gates["번호 1:1 · 줄 수 같음"] = len(set(ids)) == len(ids) == len(res)
    sidos = sorted({r["시도"] for r in rows})
    n = len(rows)
    kinds = Counter(k for _, _, k in res)
    before, after = a02(rows, [r["산업중분류"] for r in rows], A, sidos), a02(rows, [m for m, _, _ in res], A, sidos)
    gates["복원 뒤 시도 × 중분류 거리 0.00%p"] = after == 0.0
    gates["본판 지문 실행 전후 같음"] = sha_file(p) == src_sha
    path = os.path.join(out_dir, OUT_NAME)
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for b, (m, nm, k) in zip(ids, res):
            w.writerow([b, m, nm, k])
    fail = [k for k, x in gates.items() if x is False or (k.endswith("최대 차") and x != 0)]
    csv_sha = sha_file(tmp)
    if fail:
        os.remove(tmp)
        if os.path.exists(path):
            os.remove(path)
    else:
        os.replace(tmp, path)
    unk = sum(r["산업중분류"] == UNK for r in rows)
    absent = sorted("%s %s" % (s, m) for s in sidos for m in NAMES if (s, m, "전체기업") not in A)
    hidden = sorted("%s %s" % (s, m) for s in sidos for m in NAMES if (s, m, "전체기업") in A and A[(s, m, "전체기업")] is None)
    fl = [c for c in cells if "공표 기업 수" in c]
    out = {"실험 열": True, "씨앗": SEED, "관문": gates, "관문 실패": fail,
           "줄 수": n, "구분별 줄 수": {k: kinds.get(k, 0) for k in (KEEP, FILLED, HIDDEN)},
           "업종 미상 비율 %": {"복원 전": round(100 * unk / n, 2), "복원 뒤": round(100 * kinds.get(HIDDEN, 0) / n, 2)},
           "시도 × 중분류 거리 %p(성적표 C-A02와 같은 셈)": {"본판": before, "복원 열": after},
           "되돌린 칸 수": len(fl), "되돌린 기업 수": sum(c["공표 기업 수"] for c in fl),
           "전체기업이 가려진(*) 칸": hidden, "A001에 줄이 없는 칸(0곳으로 봄, 복원 안 함)": absent,
           "시도별 복원 수": dict(sorted(Counter(c["시도"] for c in fl for _ in range(c["공표 기업 수"])).items())),
           "시도별 완전가림미상 수": {c["시도"]: c["기업 수"] for c in cells if c["중분류"] == "완전가림미상"},
           "중분류별 복원 수": dict(sorted(Counter(c["중분류"] for c in fl for _ in range(c["공표 기업 수"])).items())),
           "칸 기록": cells, "본판 파일": os.path.basename(p), "본판 SHA-256": src_sha,
           "결과 csv SHA-256": csv_sha, "결과 csv 남김": not fail}
    with open(os.path.join(out_dir, "검수_73단계.json"), "w", encoding="utf-8", newline="") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("관문 실패 — 멈춤: %s" % fail if fail else "ok %s" % csv_sha[:16])
    return 1 if fail else 0


def selftest():
    assert spread({"a": 0, "b": 0}, {"a": 5, "b": 5}, {"a": 1, "b": 3}, 4) == {"a": 1, "b": 3}
    assert spread({"a": 1, "b": 0}, {"a": 1, "b": 9}, {"a": 9, "b": 1}, 4) == {"a": 1, "b": 3}   # 상한에 닿으면 다시 나눔
    assert bounds({"소기업": 4}.get, 5) == (1, 1) and bounds({"소상공인": 2, "소상공인 제외": 1}.get, 5) == (2, 2)
    assert bounds({"중기업": 1, "소상공인": 2}.get, 5) == (1, 3) and bounds({}.get, 3) == (0, 3)
    z = rank_normal([3, 1, 2, 2])
    assert z[1] < z[2] == z[3] < z[0] and abs(sum(z)) < 1e-9
    # 가상 본판: 시도 「가」는 소기업(합침) 8 + 중기업 이상(합침) 2, 「나」는 소상공인 3 + 소기업(소상공인 제외) 1 + 중기업 이상(합침) 1
    def row(i, s, mid, gy, e="", sal="", eb="", sb=""):
        return {"번호": "가상-%02d" % i, "시도": s, "산업중분류": mid, "산업이름": NAMES.get(mid, "업종 미상"), "기업규모": gy,
                "종사자수": e, "매출액_백만원": sal, "종사자규모": eb, "매출액규모": sb}
    rows = [row(0, "가", "10", SMALL_ALL, "3", "100")]
    rows += [row(1 + i, "가", UNK, SMALL_ALL, str(1 + i), str(50 * (i + 1))) for i in range(8)]
    rows += [row(9 + i, "가", UNK, MID_UP, "", "", EMP[9 + i], SALES[6 + i]) for i in range(2)]
    rows += [row(11 + i, "나", UNK, MICRO, "1", str(10 + i)) for i in range(3)] + [row(14, "나", UNK, SMALL, "12", "900"), row(15, "나", UNK, MID_UP, "", "", EMP[10], SALES[7])]
    rows += [row(16 + i, "다", UNK, MICRO, "1", "5") for i in range(2)] + [row(18, "다", UNK, SMALL, "11", "700"), row(19, "다", UNK, MID_UP, "", "", EMP[9], SALES[6])]
    A = {("다", "12", "전체기업"): None, ("다", "12", "중기업"): 1.0, ("다", "ALL", "전체기업"): 4.0,
         ("가", "10", "전체기업"): 1.0, ("가", "11", "전체기업"): 5.0, ("가", "11", "소기업"): 4.0, ("가", "12", "전체기업"): 3.0,
         ("가", "13", "전체기업"): None, ("가", "13", "소기업"): 1.0, ("가", "ALL", "전체기업"): 11.0,
         ("나", "11", "전체기업"): 5.0, ("나", "11", "소상공인"): 3.0, ("나", "11", "중소기업 외"): 1.0, ("나", "ALL", "전체기업"): 5.0}
    B = {(s, m, "전체기업"): 50.0 for s, m, _ in A}
    C = {(s, m, "전체기업"): 90.0 for s, m, _ in A}
    res, gates, cells = restore(rows, A, B, C)
    assert gates["시도마다 규칙대로 나눔(멈춘 시도 없음)"], gates
    g = check(rows, res, A, cells)
    assert all(v is True or v == 0 for v in g.values()), g
    k = Counter(x[2] for x in res)
    assert k == {KEEP: 1, FILLED: 13, HIDDEN: 6}, k               # 「가」 미상 10곳 = 공표 8 + 가림 2, 「다」 4곳은 모두 가림
    assert not any(m == "13" for m, _, _ in res)                   # 가린 칸(13)으로는 역산해 배정하지 않음
    up11 = sum(1 for r, x in zip(rows, res) if x[0] == "11" and r["시도"] == "가" and r["기업규모"] == MID_UP)
    assert up11 == 1                                               # 소기업 4 공표 → 중기업이상쪽 정확히 1
    assert [x[0] for r, x in zip(rows, res) if r["시도"] == "나"] == ["11"] * 5
    assert a02(rows, [x[0] for x in res], A, ["가", "나", "다"]) == 0.0 and a02(rows, [r["산업중분류"] for r in rows], A, ["가", "나", "다"]) > 0
    assert restore(rows, A, B, C)[0] == res                        # 같은 씨앗이면 같은 결과
    bad = dict(A); bad[("나", "11", "소상공인")] = 2.0              # 소상공인 공표 합 ≠ 미상 소상공인 줄 수 → 멈춤
    assert not restore(rows, bad, B, C)[1]["시도마다 규칙대로 나눔(멈춘 시도 없음)"]
    # 파일 경로 전체(가짜 표 폴더 · 결과 csv · 관문 실패 시 csv 없음)
    tmp = tempfile.mkdtemp(prefix="step73_")
    try:
        raw = os.path.join(tmp, "raw"); os.makedirs(raw)
        def dump(name, cells_):
            rr = []
            for (s, m, z), v in cells_.items():
                rr.append({"C1": "IM_C" if m == "ALL" else "IM_C_" + m, "C2_NM": s, "C3_NM": z, "DT": "*" if v is None else str(int(v))})
            json.dump(rr, open(os.path.join(raw, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
        for name, cc in (("BR11_A001", A), ("BR11_B001", B), ("BR11_C001", C)):
            dump(name, cc)
        src = os.path.join(tmp, "data"); os.makedirs(src)
        with open(os.path.join(src, MAINS[1]), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        assert run(src, os.path.join(tmp, "o1"), raw) == 0 and run(src, os.path.join(tmp, "o2"), raw) == 0
        assert sha_file(os.path.join(tmp, "o1", OUT_NAME)) == sha_file(os.path.join(tmp, "o2", OUT_NAME))
        dump("BR11_A001", bad)
        print("(다음 줄의 「관문 실패」는 일부러 틀린 표를 넣은 시험입니다)")
        assert run(src, os.path.join(tmp, "o1"), raw) == 1 and not os.path.exists(os.path.join(tmp, "o1", OUT_NAME))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("자기 시험 통과")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 3:
        sys.exit(run(sys.argv[1], sys.argv[2]))
    else:
        sys.exit("쓰는 법: python src/step73_unmask_industry.py data <결과 폴더>  또는  --selftest")
