# -*- coding: utf-8 -*-
"""23단계: 가상 법인기업에 「연금 고지액 기준 소득 수준」(낮은 편 / 가운데 / 높은 편)을 붙임.
이 파일은 검증 표(광업제조업조사 연간급여액)의 값을 받기 전에 적어 둔다. 방법·문턱은 만든 사람의 판단.

재료: 국민연금공단 「국민연금 가입 사업장 내역」 2025-01-23 등록 판(자료생성년월 2024-12, 공공데이터포털 15083277, 이용허락 제한 없음).
  이 판은 법인 사업장만, 가입자 3명 이상만 담음. 실제 사업장 명부라 PC 안(nps_raw/, git 제외)에서만 읽고, 사업장 한 곳의 값은 어디에도 옮기지 않는다.
  쓰는 것은 칸별 「세 구간의 사업장 비율」뿐이고, 사업장이 30곳 이상인 칸만 쓴다.
  업종은 nps_map.py로 옮긴 11차 제조업 중분류. 시도는 법정동 시도 코드(강원 42·51, 전북 45·52는 옛 코드와 새 코드를 합침).

만드는 법
  1. 사업장마다 「1인당 고지액 = 당월고지금액 ÷ 가입자수」. 고지액은 기준소득월액 상한으로 위쪽이 잘리므로 임금이 아니라 「연금 고지액 기준 소득 수준」이라 부른다.
  2. 전국 제조업 법인 사업장(가입자 3명 이상)의 1인당 고지액을 셋으로 똑같이 나누는 두 값(3분위 경계)을 구함. 사업장 수 기준(사람 수 기준 아님).
  3. 칸 = 시도 × 중분류 × 규모(가입자 3~4 / 5~9 / 10~49 / 50~299 / 300+). 칸마다 세 구간의 사업장 비율.
     칸 사업장이 30곳 미만이면 (중분류 × 규모), 그래도 모자라면 (규모)의 비율을 씀. 업종 「미상」은 (시도 × 규모) → (규모).
  4. 가상 기업: 조직형태가 법인기업이고 종사자가 3명 이상인 줄. 규모는 종사자수(없으면 종사자규모 구간)로 같은 다섯 칸에 넣음
     (종사자 「2~4인」 구간은 종사자수가 있는 줄만 씀). 칸 비율대로 씨앗 23으로 뽑음. 한 칸 안에서는 매출·업력·대표자 등 다른 열과 무관(가정).
     종사자 수와 가입자 수, 기업과 사업장은 같지 않다(단서).
  5. 개인기업, 종사자 3명 미만인 법인, 3곳 미만인 칸(공개판에서 비우는 줄)은 비움.

잣대(값을 받기 전에 정함)
  주 잣대 V1(업종 순위): 광업제조업조사 2024 「산업소분류/종사자규모별(전체기업) 총괄」(DT_1FJY1109)의 제조업 중분류별
     「연간급여액(퇴직금제외) ÷ 종사자수」(10명 이상 사업체 전체)와, 가상 법인 가운데 종사자 10명 이상인 기업의 업종별 점수
     「높은 편 몫 − 낮은 편 몫」의 순위 상관(스피어만). 대상 업종은 두 쪽 모두 값이 있는 중분류(미상 제외).
     비교 판 B0 = 업종 칸을 쓰지 않고 (시도 × 규모)로만 붙인 판(같은 씨앗).
     통과: 본판 ρ ≥ 0.6 이고 본판 ρ > B0 ρ. 판정 불가: 대상 업종이 15곳 미만.
  보고 V2(규모 기울기): 업종마다 「10~49명 → 50~299명」에서 가상 점수가 오르는지와 1인당 급여가 오르는지의 방향이 같은 업종 수.
  단서: 고지액은 상한이 있는 연금 기준 소득, 급여액은 퇴직금을 뺀 연간 급여로 정의가 다르다(수준은 견주지 않고 순위만 봄).
     광업제조업조사는 사업체(10명 이상) 단위이고 개인 사업체도 들어 있다. 국민연금도 사업장 단위다. 두 자료는 다른 출처(행정 자료와 조사)다.
  떨어지면: 결과를 적고 같은 재료로 방법을 다듬어 다시 재지 않는다.

실행: python make_firms15.py fit      국민연금 자료만 읽어 열을 만듦(검증 표는 읽지 않음) -> 가상기업_제조업_2024_소득수준.csv(git 제외), 만든결과15_소득수준.json,
                                     공개용 집계 datagokr/국민연금_칸비율_2024-12.json(30곳 이상인 칸만)
      python make_firms15.py cells    원자료 없이 그 집계만으로 같은 열을 만듦(공개 저장소에서 다시 만드는 길)
      python make_firms15.py judge    검증 표를 받은 뒤 V1·V2 -> 검증15_소득수준.json
      python make_firms15.py test     스스로 시험
"""
import bisect, collections, csv, io, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NPS = os.path.join(HERE, "nps_raw", "국민연금_가입사업장_20250123.csv")
BASE = os.path.join(HERE, "공개준비", "2판", "가상기업_제조업_2024_본판.csv")
OUT = os.path.join(HERE, "가상기업_제조업_2024_소득수준.csv")
CELLS = os.path.join(HERE, "datagokr", "국민연금_칸비율_2024-12.json")   # 공개용 집계: 사업장 30곳 이상인 칸의 세 구간 사업장 수와 3분위 경계만
SIDO = {"11": "서울", "26": "부산", "27": "대구", "28": "인천", "29": "광주", "30": "대전", "31": "울산", "36": "세종", "41": "경기",
        "42": "강원", "51": "강원", "43": "충북", "44": "충남", "45": "전북", "52": "전북", "46": "전남", "47": "경북", "48": "경남", "50": "제주"}
CATS = ("낮은 편", "가운데", "높은 편")
MIN_CELL = 30
BAND_OF = {"5~9인": "5~9", "10~19인": "10~49", "20~29인": "10~49", "30~49인": "10~49", "50~99인": "50~299", "100~199인": "50~299",
           "200~299인": "50~299", "300~499인": "300+", "500인 이상": "300+"}


def band(n):
    return None if n < 3 else "3~4" if n < 5 else "5~9" if n < 10 else "10~49" if n < 50 else "50~299" if n < 300 else "300+"


def cuts(values):
    v = sorted(values)
    return v[len(v) // 3], v[2 * len(v) // 3]


def cat(x, c):
    return CATS[bisect.bisect_right(c, x)]


def nps_rows():
    import nps_map as m
    t = io.open(NPS, encoding="cp949").read()
    rd = csv.reader(io.StringIO(t))
    h = next(rd)
    ix = {k: i for i, k in enumerate(h)}
    st = [k for k in h if "가입상태" in k][0]
    fk = [k for k in h if "형태구분" in k][0]
    out = []
    for r in rd:
        if len(r) != len(h) or r[ix[st]] != "1" or r[ix[fk]] != "1":
            continue
        mid = m.map_code(r[ix["사업장업종코드"]], r[ix["사업장업종코드명"]])
        n = int(r[ix["가입자수"]] or 0)
        sido = SIDO.get(r[ix["법정동주소광역시도코드"]])
        if not mid or n < 3 or not sido:
            continue
        out.append((sido, "%02d" % mid, band(n), int(r[ix["당월고지금액"]] or 0) / n))   # 칸 열쇠와 1인당 고지액만 남김
    return out


def shares(rows, c, keyf):
    cnt = collections.defaultdict(collections.Counter)
    for x in rows:
        cnt[keyf(x)][cat(x[3], c)] += 1
    return cnt


def firm_band(r):
    if r["종사자수"]:
        return band(int(r["종사자수"]))
    return BAND_OF.get(r["종사자규모"])


def attach(base, tabs, use_mid=True, seed=23):
    full, mid_t, sido_t, size_t = tabs
    rnd = random.Random(seed)
    out, level = {}, collections.Counter()
    for r in base:
        b = firm_band(r) if r["조직형태"] == "법인기업" else None
        if not b:
            continue
        keys = []
        if r["산업중분류"] != "미상" and use_mid:
            keys += [("칸", full.get((r["시도"], r["산업중분류"], b))), ("업종×규모", mid_t.get((r["산업중분류"], b)))]
        keys += [("시도×규모", sido_t.get((r["시도"], b))), ("규모", size_t.get(b))]
        for name, c in keys:
            if c and sum(c.values()) >= MIN_CELL:
                break
        tot = sum(c.values())
        u, acc = rnd.random() * tot, 0
        for k in CATS:
            acc += c[k]
            if u < acc:
                out[r["번호"]] = k
                break
        level[name] += 1
    return out, level


def build_tabs(rows, c):
    return (shares(rows, c, lambda x: (x[0], x[1], x[2])), shares(rows, c, lambda x: (x[1], x[2])),
            shares(rows, c, lambda x: (x[0], x[2])), shares(rows, c, lambda x: x[2]))


def read_base():
    """공개 본판과 같은 줄(3곳 미만 칸·큰 기업 줄을 비운 것)을 make_public2.build로 바로 만든다(본판 파일을 읽지 않으니 만드는 차례가 돌지 않음)."""
    import make_public2
    return make_public2.build({})[0]


def save_cells(c, tabs):
    keep = lambda t: [[list(k) if isinstance(k, tuple) else [k], [v[x] for x in CATS]] for k, v in sorted(t.items()) if sum(v.values()) >= MIN_CELL]
    io.open(CELLS, "w", encoding="utf-8").write(json.dumps({
        "출처": "국민연금공단 국민연금 가입 사업장 내역 2025-01-23 등록 판(자료생성년월 2024-12), 공공데이터포털 15083277",
        "뜻": "제조업 법인 사업장(가입자 3명 이상)의 1인당 월 고지액을 3분위로 나눈 세 구간별 사업장 수. 사업장 30곳 이상인 칸만",
        "3분위 경계(원, 100원 단위로 반올림 — 정확한 값은 사업장 한 곳의 값이라 싣지 않음)": [round(x, -2) for x in c], "구간": list(CATS), "칸 열쇠": ["시도,중분류,규모", "중분류,규모", "시도,규모", "규모"],
        "표": [keep(t) for t in tabs]}, ensure_ascii=False, indent=0))


def load_cells():
    d = json.load(io.open(CELLS, encoding="utf-8"))
    tabs = []
    for t in d["표"]:
        tabs.append({(tuple(k) if len(k) > 1 else k[0]): collections.Counter(dict(zip(CATS, v))) for k, v in t})
    return tuple(tabs)


def write_out(base, col, col0):
    with io.open(OUT, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["번호", "소득수준_연금고지액", "소득수준_비교판B0"])
        for r in base:
            w.writerow([r["번호"], col.get(r["번호"], ""), col0.get(r["번호"], "")])


def from_cells():
    """공개 저장소에서 다시 만드는 길: 원자료 없이 집계 파일(datagokr/국민연금_칸비율_2024-12.json)만으로 같은 열을 만든다."""
    tabs = load_cells()
    base = read_base()
    col, _ = attach(base, tabs)
    col0, _ = attach(base, tabs, use_mid=False)
    write_out(base, col, col0)
    sys.stdout.reconfigure(encoding="utf-8")
    print("ok", len(col))


def fit():
    rows = nps_rows()
    c = cuts([x[3] for x in rows])
    tabs = build_tabs(rows, c)
    save_cells(c, tabs)
    base = read_base()
    col, level = attach(base, tabs)
    col0, _ = attach(base, tabs, use_mid=False)
    write_out(base, col, col0)
    by = collections.Counter(col.values())
    self_chk = {}
    for b in ("3~4", "5~9", "10~49", "50~299", "300+"):   # 규모별로 붙인 몫과 국민연금 몫(자기검사)
        got = collections.Counter(v for r in base for k, v in [(r["번호"], col.get(r["번호"]))] if v and firm_band(r) == b and r["조직형태"] == "법인기업")
        ref = tabs[3].get(b, collections.Counter())
        self_chk[b] = {"가상%": [round(100 * got[k] / max(sum(got.values()), 1), 1) for k in CATS],
                       "국민연금%": [round(100 * ref[k] / max(sum(ref.values()), 1), 1) for k in CATS], "가상 기업 수": sum(got.values())}
    made = {"국민연금 제조업 법인 사업장(가입자 3명 이상, 2024-12)": len(rows),
            "3분위 경계(1인당 월 고지액, 원, 사업장 기준)": [round(c[0], -2), round(c[1], -2)],
            "30곳 이상인 칸 수": sum(1 for v in tabs[0].values() if sum(v.values()) >= MIN_CELL), "칸 수": len(tabs[0]),
            "붙인 가상 기업": len(col), "구간별": {k: by[k] for k in CATS}, "쓴 칸 수준별 기업 수": dict(level), "자기검사(규모별)": self_chk}
    io.open(os.path.join(HERE, "만든결과15_소득수준.json"), "w", encoding="utf-8").write(json.dumps(made, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print("ok", len(rows), made["3분위 경계(1인당 월 고지액, 원, 사업장 기준)"], len(col), dict(level))


def spearman(a, b):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rank(a), rank(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else 0.0


MM = os.path.join(HERE, "kosis_raw", "MM_급여_산업x종사자규모.json")   # node kosis_fetch.mjs data 101 DT_1FJY1109 2024 MM_급여_산업x종사자규모 ALL ALL itm=T30+T40
MM_BAND = {"10-19": "10~49", "20-49": "10~49", "50-99": "50~299", "100-199": "50~299", "200-299": "50~299"}


def mm_pay():
    """중분류(2자리) -> {규모: [급여 합, 종사자 합]}, 규모 「계」는 10명 이상 전체."""
    d = json.load(io.open(MM, encoding="utf-8"))
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: [0.0, 0.0]))
    for r in d:
        code = str(r.get("C1", ""))
        if not (len(code) == 3 and code[0] == "C" and code[1:].isdigit()):
            continue
        v = r.get("DT", "")
        try:
            v = float(v)
        except ValueError:
            continue
        b = "계" if r.get("C2_NM") == "계" else MM_BAND.get(r.get("C2_NM"))
        if not b:
            continue
        out[code[1:]][b][0 if "급여" in r.get("ITM_NM", "") else 1] += v
    return out


def scores(base, col, bands):
    cnt = collections.defaultdict(collections.Counter)
    for r in base:
        v = col.get(r["번호"])
        b = firm_band(r) if v else None
        if v and b in bands and r["산업중분류"] != "미상":
            cnt[r["산업중분류"]][v] += 1
    return {k: (c["높은 편"] - c["낮은 편"]) / sum(c.values()) for k, c in cnt.items() if sum(c.values())}


def judge():
    base = read_base()
    col, col0 = {}, {}
    with io.open(OUT, encoding="utf-8-sig") as fp:
        for r in csv.DictReader(fp):
            if r["소득수준_연금고지액"]:
                col[r["번호"]] = r["소득수준_연금고지액"]
            if r["소득수준_비교판B0"]:
                col0[r["번호"]] = r["소득수준_비교판B0"]
    pay = mm_pay()
    per = {k: v["계"][0] / v["계"][1] for k, v in pay.items() if v["계"][1] > 0}
    big = ("10~49", "50~299", "300+")
    s1, s0 = scores(base, col, big), scores(base, col0, big)
    ks = sorted(set(per) & set(s1) & set(s0))
    r1 = spearman([s1[k] for k in ks], [per[k] for k in ks])
    r0 = spearman([s0[k] for k in ks], [per[k] for k in ks])
    v1 = "판정 불가(업종 15곳 미만)" if len(ks) < 15 else ("통과" if r1 >= 0.6 and r1 > r0 else "통과 못 함")
    sa, sb = scores(base, col, ("10~49",)), scores(base, col, ("50~299",))
    same, n2 = 0, 0
    for k in ks:
        pa, pb = pay[k].get("10~49"), pay[k].get("50~299")
        if k in sa and k in sb and pa and pb and pa[1] and pb[1]:
            n2 += 1
            same += ((sb[k] - sa[k]) > 0) == ((pb[0] / pb[1] - pa[0] / pa[1]) > 0)
    out = {"V1 업종 순위(주)": {"판정": v1, "대상 업종 수": len(ks), "본판 ρ": round(r1, 3), "비교 판 B0 ρ": round(r0, 3),
                             "업종별 [가상 점수, 1인당 연간급여(백만원)]": {k: [round(s1[k], 3), round(per[k], 2)] for k in ks}},
           "V2 규모 기울기(보고)": {"방향이 같은 업종": same, "견준 업종": n2},
           "단서": "급여액 단위는 표에 적힌 백만원(판정 코드를 쓸 때는 천원으로 적었다가 표를 받은 뒤 이름표만 고침). 순위만 보므로 판정에 영향 없음"}
    io.open(os.path.join(HERE, "검증15_소득수준.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print("ok", v1, len(ks), round(r1, 3), round(r0, 3), same, n2)


def selftest():
    assert band(2) is None and band(3) == "3~4" and band(10) == "10~49" and band(300) == "300+"
    c = cuts([1, 2, 3, 4, 5, 6])
    assert c == (3, 5) and cat(2.9, c) == "낮은 편" and cat(3, c) == "가운데" and cat(5, c) == "높은 편"
    assert abs(spearman([1, 2, 3], [10, 20, 30]) - 1) < 1e-9 and abs(spearman([1, 2, 3], [3, 2, 1]) + 1) < 1e-9
    rows = [("서울", "10", "5~9", v) for v in range(40)] + [("서울", "11", "5~9", 1)] * 5
    tabs = build_tabs(rows, cuts([x[3] for x in rows]))
    base = [{"번호": "a", "조직형태": "법인기업", "종사자수": "6", "종사자규모": "5~9인", "시도": "서울", "산업중분류": "10"},
            {"번호": "b", "조직형태": "법인기업", "종사자수": "6", "종사자규모": "5~9인", "시도": "서울", "산업중분류": "11"},
            {"번호": "c", "조직형태": "개인기업", "종사자수": "6", "종사자규모": "5~9인", "시도": "서울", "산업중분류": "10"},
            {"번호": "d", "조직형태": "법인기업", "종사자수": "2", "종사자규모": "2~4인", "시도": "서울", "산업중분류": "10"}]
    col, level = attach(base, tabs)
    assert set(col) == {"a", "b"} and level["칸"] == 1 and level["시도×규모"] == 1   # 11은 5곳뿐이라 굵은 칸으로
    sc = scores(base, {"a": "높은 편", "b": "낮은 편"}, ("5~9",))
    assert sc == {"10": 1.0, "11": -1.0}


if __name__ == "__main__":
    selftest()
    {"fit": fit, "cells": from_cells, "judge": judge, "test": lambda: print("selftest ok")}[sys.argv[1]]()
