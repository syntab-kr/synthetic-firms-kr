# -*- coding: utf-8 -*-
"""예제 1: 본판을 불러와 시도 · 기업규모별 기업 수와 빈칸을 셉니다. 파이썬 표준 라이브러리만 씁니다.
실행(저장소 맨 위에서): python examples/01_load_and_summary.py [data/파일.csv.gz]
기본은 제조업 본판입니다. 전문·과학·기술 서비스업은 data/synthetic_firms_kr_scitech_2024_v4.csv.gz 를 주십시오.
"""
import collections, csv, gzip, io, sys

path = sys.argv[1] if len(sys.argv) > 1 else "data/synthetic_firms_kr_mfg_2024_v2.csv.gz"
with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as fp:
    rows = list(csv.DictReader(fp))
print("줄 수:", len(rows))
print("열:", ", ".join(rows[0].keys()))

size = collections.Counter(r["기업규모"] for r in rows)
print("\n기업규모별 기업 수")
for k, n in size.most_common():
    print("  %-16s %9d" % (k, n))

region = collections.Counter(r["시도"] for r in rows)
print("\n시도별 기업 수(많은 차례로 5곳)")
for k, n in region.most_common(5):
    print("  %-4s %9d" % (k, n))

# 빈칸은 0이 아닙니다. 큰 기업 줄은 종사자 수·매출이 비어 있고 구간 열만 있습니다(README 「공개 파일의 합계」).
blank = sum(1 for r in rows if not r["매출액_백만원"])
total = sum(int(r["매출액_백만원"]) for r in rows if r["매출액_백만원"])
print("\n매출이 빈 줄: %d (구간 열 `매출액규모`는 있음)" % blank)
print("적힌 매출의 합: %.1f조 원(빈 줄은 빠졌으므로 업종 전체 매출이 아님)" % (total / 1e6))
