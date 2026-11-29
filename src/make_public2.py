# -*- coding: utf-8 -*-
"""공개 2판 파일 만들기.
본판: 1차 판 열 그대로 + 13단계 조직형태(바뀜) + 14단계 대표자성별_기본통계.
실험 열 파일: 번호 + 대표자연령대_실험(17단계 뒤) + 소상공인 일곱 열(15단계).
공개 규칙은 1차 판과 같음(make_firms4.main의 public): 큰 기업 묶음 줄은 종사자 수·매출액을 비우고,
기업이 3곳 미만인 칸(시도 × 업종 × 기업규모)의 줄은 구간·조직형태·업력·성향 열까지 비움 — 새 열도 그 칸에서는 비움.
실행: python make_public2.py -> 공개준비/2판/ 아래 csv 둘과 만든결과.json"""
import collections, csv, io, json, os
import make_firms as m
import make_firms3 as f3
import make_firms4 as f4

OUTDIR = os.path.join(m.HERE, "공개준비", "2판")
SRC_MAIN = "가상기업_제조업_2024_조직형태_대표자.csv"   # 14단계 판(새 뼈대 + 대표자 성별)
SRC_EXP = "가상기업_제조업_2024_소상공인2.csv"          # 17단계 판(나이 제약 뒤)
SRC_INCOME = "가상기업_제조업_2024_소득수준_엮음.csv"   # 3.0판: 24단계(칸 안에서 1인당 매출과 엮은 값), 법인 종사자 3명 이상에만. make_firms15.py cells → make_firms16.py 로 같은 값
SEVEN = ["사업장운영장소", "창업형태", "창업동기", "사업장점유형태", "전자상거래실적", "향후운영계획", "승계여부"]


def read(name):
    with io.open(os.path.join(m.HERE, name), encoding="utf-8-sig") as fp:
        return list(csv.DictReader(fp))


def build(income):
    """본판·실험 열 줄을 만든다(파일은 쓰지 않음). make_firms15.py가 본판 줄만 얻으려고 income={}로 부른다."""
    main_rows, exp_rows = read(SRC_MAIN), read(SRC_EXP)
    assert [r["번호"] for r in main_rows] == [r["번호"] for r in exp_rows], "두 판의 줄 차례가 다름"
    cols1 = f3.COLS + f4.NEW                                  # 1차 판 열 차례
    cell_n = collections.Counter((r["시도"], r["산업중분류"], r["기업규모"]) for r in main_rows)
    few = {k for k, n in cell_n.items() if n < 3}
    blank_few = ("종사자수", "매출액_백만원", "종사자규모", "매출액규모", "조직형태", "업력") + tuple(f4.NEW)
    out_main, out_exp = [], []
    for r, e in zip(main_rows, exp_rows):
        row = {c: r[c] for c in cols1}
        row["대표자성별_기본통계"] = r["대표자성별"]
        x = {"번호": r["번호"], "대표자연령대_실험": e["대표자연령대"], **{c: e[c] for c in SEVEN}, "소득수준_연금고지액": income.get(r["번호"], "")}
        k = (r["시도"], r["산업중분류"], r["기업규모"])
        if k in few:
            row.update(dict.fromkeys(blank_few + ("대표자성별_기본통계",), ""))
            x.update(dict.fromkeys(["대표자연령대_실험"] + SEVEN + ["소득수준_연금고지액"], ""))
        elif r["기업규모"] in f3.BIG:
            row.update({"종사자수": "", "매출액_백만원": "", "채용계획인원_기대값": ""})
        out_main.append(row)
        out_exp.append(x)
    return out_main, out_exp, few, cell_n, cols1


def main():
    income = {r["번호"]: r["소득수준_연금고지액_엮음"] for r in read(SRC_INCOME)}
    out_main, out_exp, few, cell_n, cols1 = build(income)
    os.makedirs(OUTDIR, exist_ok=True)
    for name, data in (("가상기업_제조업_2024_본판.csv", out_main), ("가상기업_제조업_2024_실험열.csv", out_exp)):
        with io.open(os.path.join(OUTDIR, name), "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
    # 1차 판과 무엇이 바뀌었나
    v1 = read("가상기업_제조업_2024_공개용.csv")
    changed = collections.Counter()
    for a, b in zip(v1, out_main):
        assert a["번호"] == b["번호"]
        for c in cols1:
            if a.get(c, "") != b[c]:
                changed[c] += 1
    info = {"줄 수": len(out_main), "3곳 미만 칸 수": len(few), "3곳 미만 칸의 줄 수": sum(cell_n[k] for k in few),
            "1차 공개판과 값이 다른 줄 수(열별)": dict(changed), "본판 열": list(out_main[0].keys()), "실험 열 파일 열": list(out_exp[0].keys())}
    io.open(os.path.join(OUTDIR, "만든결과.json"), "w", encoding="utf-8").write(json.dumps(info, ensure_ascii=False, indent=1))
    print("ok", len(out_main), dict(changed))


if __name__ == "__main__":
    main()
