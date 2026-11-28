# -*- coding: utf-8 -*-
"""검증을 본 뒤 더한 것: 같은 방법(make_firms2) 그대로 제조업 17개 시도를 만들어, 시도마다 기업생멸행정통계와 견줌.
가상 기업 파일은 저장하지 않고(61만 줄) 견준 결과만 남김. 실행: python all_regions.py"""
import io, json, os
import make_firms as m
import make_firms2 as g
import validate2 as v

COLS = {"전체기업": "전체기업", "중소기업": "중소기업", "소기업": "소기업", "소상공인": "소상공인",
        "소상공인 제외": "소상공인제외", "중기업": "중기업", "중소기업 외": "중소기업외"}


def short(name):
    """시도 이름을 두 글자로: 충청북도 -> 충북, 강원특별자치도 -> 강원."""
    n = name.replace(" ", "")
    for a in ("충청", "전라", "경상"):
        if n.startswith(a):
            return a[0] + ("북" if "북" in n else "남")
    return n[:2]


def br11(table):
    """API로 받은 표 -> {시도: {업종코드: {칸: 값}}}. '*'는 None(가려짐), 줄이 없으면 0(자료 없음)."""
    out = {}
    for r in v.load("BR11_" + table):
        dims = {r["C%d_OBJ_NM" % i]: r["C%d_NM" % i] for i in (1, 2, 3)}
        reg, ind, size = dims["지역별"], dims["산업별(11차)중분류별"], dims["기업규모별"]
        code = "C" if ind.startswith("C.") else ind[:2] if ind[:2].isdigit() and 10 <= int(ind[:2]) <= 34 else None
        if code is None or size not in COLS:
            continue
        row = out.setdefault(short(reg), {}).setdefault(code, dict.fromkeys(m.A1, 0))
        row[COLS[size]] = None if r["DT"] == "*" else int(float(r["DT"]))
    return out


def bd_all(name, mapping, n):
    out = {}
    for r in v.load(name):
        if r["C3"] in mapping:
            vec = out.setdefault(short(r["C1_NM"]), [0.0] * n)
            vec[mapping[r["C3"]]] += v.num(r["DT"]) or 0
    return out


def main():
    T = m.load()
    model = m.Model(T)
    N, E, S = br11("A001"), br11("B001"), br11("C001")
    bd_e, bd_s = bd_all("BD_종사자규모_기업수", v.BD_EMP, 8), bd_all("BD_매출액규모_기업수", v.BD_SAL, 5)
    regions = [r for r in N if r != "전국"]
    rows, tot_made, tot_table = [], 0, 0
    for k, reg in enumerate(sorted(regions)):
        for code in m.NAMES:   # 그 시도에 없는 업종도 빈 줄로 채움
            for tab in (N, E, S):
                tab[reg].setdefault(code, dict.fromkeys(m.A1, 0))
        firms, _, _, notes, _ = g.generate(rows3=(N[reg], E[reg], S[reg]), seed=g.SEED2 + 100 + k, region=reg)
        s2e, s2s, s1e, s1s = [0] * 8, [0] * 5, [0.0] * 8, [0.0] * 5
        for f in firms:
            s2e[v.grid_emp(f["종사자수"])] += 1
            s2s[v.grid_sal(f["매출액_백만원"] / 100)] += 1
        for code in m.NAMES:   # 1단계 방식: 전국 제조업 분포를 그 시도의 기업규모 구성에 그대로 입힘(큰 기업 제외)
            if code in notes["가려져 만들지 못한 업종"]:
                continue
            for cls, n in m.classes_of(N[reg][code]).items():
                r = m.ROW[cls]
                if r is None:
                    continue
                for i, x in enumerate(model.emp_n[r]):
                    s1e[v.S1_EMP[i]] += n * x / sum(model.emp_n[r])
                for i, x in enumerate(model.sal_n[r]):
                    s1s[v.S1_SAL[i]] += n * x / sum(model.sal_n[r])
        line = {"시도": reg, "가상 기업 수": len(firms)}
        for lab, bd, s1, s2 in (("종사자", bd_e, s1e, s2e), ("매출", bd_s, s1s, s2s)):
            true = v.share(bd[reg])
            other = v.share([a - b for a, b in zip(bd["전국"], bd[reg])])
            line[lab + ": 1단계 방식"] = v.dist(v.share(s1), true)
            line[lab + ": 2단계"] = v.dist(v.share(s2), true)
            line[lab + ": 다른 시도"] = v.dist(other, true)
        rows.append(line)
        tot_made += len(firms)
        tot_table += N[reg]["C"]["전체기업"]
    n = len(rows)
    mean = lambda key: round(sum(r[key] for r in rows) / n, 2)
    win = lambda a, b: sum(r[a] < r[b] for r in rows)
    summary = {
        "n_reg": n, "made": "{:,}".format(tot_made), "table": "{:,}".format(tot_table), "skipped": "{:,}".format(tot_table - tot_made),
        "e1": mean("종사자: 1단계 방식"), "e2": mean("종사자: 2단계"), "eo": mean("종사자: 다른 시도"),
        "s1": mean("매출: 1단계 방식"), "s2": mean("매출: 2단계"), "so": mean("매출: 다른 시도"),
        "e_win1": win("종사자: 2단계", "종사자: 1단계 방식"), "e_wino": win("종사자: 2단계", "종사자: 다른 시도"),
        "s_win1": win("매출: 2단계", "매출: 1단계 방식"), "s_wino": win("매출: 2단계", "매출: 다른 시도"),
    }
    io.open(os.path.join(m.HERE, "검증3_전시도.json"), "w", encoding="utf-8").write(
        json.dumps({"시도별": rows, "요약": summary}, ensure_ascii=False, indent=1))
    print("ok", n, tot_made, tot_table)


if __name__ == "__main__":
    main()
