# -*- coding: utf-8 -*-
"""28단계: 전문·과학·기술 서비스업(M)에 공개판 열을 붙이는 단계 모음.
업종 설정은 환경 변수 SYNTH_SECTOR=M 으로 각 모듈에 넘김(기본은 제조업이라 제조업 파일은 그대로).
뼈대는 27단계에서 판정받은 파일을 다시 만들지 않고 씀(지문 SKEL_FP를 단계마다 확인).
실행: python step28.py s1   (성향 열)
      python step28.py s2 fit / s2 judge   (조직형태 엮기, judge는 B002의 M 줄을 받은 뒤)
      python step28.py s3 fit / s3 judge   (대표자 성별·연령, judge는 F05·B011·B005의 M 줄을 받은 뒤)
      python step28.py s45   (소상공인 일곱 열과 나이 제약)
"""
import os, sys
os.environ["SYNTH_SECTOR"] = "M"
import csv, hashlib, io
import make_firms as m

NAME = "가상기업_전문과학및기술서비스업_2024"
SKEL_FP = "55560e4d655cc802"


def fp(path):
    with io.open(os.path.join(m.HERE, path), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return hashlib.sha256("\n".join("%s,%s,%s" % (r["번호"], r["종사자수"], r["매출액_백만원"]) for r in rows).encode()).hexdigest()[:16]


def s1():
    import make_firms4 as f4
    assert f4.SECTOR == "M"
    names = {"in": NAME + ".csv", "full": NAME + "_성향.csv", "public": NAME + "_공개용.csv", "sample": NAME + "_공개용_보기300.csv",
             "check": "만든결과28_M_성향_자기검사.json", "check_public": "만든결과28_M_공개용_자기검사.json"}
    assert fp(names["in"]) == SKEL_FP, "뼈대가 27단계 판정 판과 다름"
    f4.main(names)
    assert fp(names["full"]) == SKEL_FP


def s2(step):
    import make_firms9 as f9
    assert f9.s6.SECTOR == "M" and f9.IN == NAME + "_성향.csv"
    {"fit": f9.fit, "judge": f9.judge}[step]()
    assert fp(NAME + "_조직형태.csv") == SKEL_FP


def s3(step):
    sys.argv = ["make_firms6.py", step, "조직형태"]   # make_firms6은 가져올 때 argv로 입력 판(TAG)을 정함
    import make_firms6 as f6
    assert f6.SECTOR == "M" and f6.IN == NAME + "_조직형태.csv"
    {"fit": f6.fit, "judge": f6.judge}[step]()
    assert fp(NAME + "_조직형태_대표자.csv") == SKEL_FP


def s45():
    import make_firms10 as f10, make_firms11 as f11
    assert f10.IN == NAME + "_조직형태_대표자.csv" and f11.OUT == NAME + "_소상공인2.csv"
    f10.main()
    f11.main()
    assert fp(NAME + "_소상공인2.csv") == SKEL_FP


def s6():
    """공개 꼴로 묶기(제조업 make_public2.build를 읽는 파일 이름만 바꿔 부름, 소득 수준은 비움) → 모든 줄 서술 검사 → 예시 묶음.
    결과는 공개준비/M/ (올리지 않음)."""
    import collections, json, re
    import make_public2 as mp2, persona_write as pw, persona_sample as ps
    mp2.SRC_MAIN, mp2.SRC_EXP = NAME + "_조직형태_대표자.csv", NAME + "_소상공인2.csv"
    out_main, out_exp, few, cell_n, cols1 = mp2.build({})
    # 2026-11-29 결정(28단계 5절 1번): 소상공인실태조사가 거의 보지 않은 70(연구개발)·71(전문 서비스)의 소상공인 일곱 열은 비움
    for r, x in zip(out_main, out_exp):
        assert r["번호"] == x["번호"]
        if r["산업중분류"] in ("70", "71"):
            x.update(dict.fromkeys(mp2.SEVEN, ""))
    outdir = os.path.join(m.HERE, "공개준비", "M")
    os.makedirs(outdir, exist_ok=True)
    for name, data in (("가상기업_전문과학기술_2024_본판.csv", out_main), ("가상기업_전문과학기술_2024_실험열.csv", out_exp)):
        with io.open(os.path.join(outdir, name), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
    exp = {x["번호"]: x for x in out_exp}
    bad = collections.Counter()
    examples = collections.defaultdict(list)
    for r in out_main:
        t, u = pw.write(r, exp[r["번호"]])
        if pw.check_n1(t, u):
            bad["N1 속성 불일치"] += 1; examples["N1"].append(r["번호"])
        if pw.NAME_LIKE.search(t):
            bad["N2 이름 같은 말"] += 1; examples["N2"].append(r["번호"])
        if pw.FIN_WORDS.search(t) or (not r["종사자수"] and re.search(r"\d+명", t)):
            bad["N3 재무 낱말·비운 값"] += 1; examples["N3"].append(r["번호"])
        if pw.GRAMMAR.search(t):
            bad["N6 문법"] += 1; examples["N6"].append(r["번호"])
    sample = ps.pick([r for r in out_main])
    rows = []
    for r in sample:
        t, u = pw.write(r, exp[r["번호"]])
        rows.append([r[c] for c in ps.KEEP] + [t.split("\n", 1)[1]])
    with io.open(os.path.join(outdir, "페르소나_예시묶음_전문과학기술.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(ps.KEEP + ["서술"])
        w.writerows(rows)
    res = {"줄 수": len(out_main), "3곳 미만 칸 수": len(few), "3곳 미만 칸의 줄 수": sum(cell_n[k] for k in few),
           "서술 검사(어긴 줄 수)": dict(bad), "어긴 줄 보기(앞 5개)": {k: x[:5] for k, x in examples.items()},
           "예시 묶음 곳 수": len(rows), "예시 규모별": dict(collections.Counter(r["기업규모"] for r in sample))}
    io.open(os.path.join(m.HERE, "만든결과28_M_공개묶음.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    print("ok", json.dumps(res, ensure_ascii=False)[:600])


if __name__ == "__main__":
    {"s1": s1, "s2": lambda: s2(sys.argv[2]), "s3": lambda: s3(sys.argv[2]), "s45": s45, "s6": s6}[sys.argv[1]]()
