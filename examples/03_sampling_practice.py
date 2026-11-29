# -*- coding: utf-8 -*-
"""예제 3: 표본설계 연습 — 시도 × 기업규모로 층을 나눠 비례 배분으로 뽑고, 가중치로 모집단 수를 되돌려 봅니다.
실행(저장소 맨 위에서): python examples/03_sampling_practice.py [표본 크기]   (기본 1,000곳, 씨앗 1)
크기에 비례해 뽑는 연습에는 종사자 수 대신 구간 열(`종사자규모`)을 쓰십시오. 큰 기업 줄은 종사자 수가 비어 있습니다.
"""
import collections, csv, gzip, random, sys

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
with gzip.open("data/synthetic_firms_kr_mfg_2024_v2.csv.gz", "rt", encoding="utf-8-sig", newline="") as fp:
    rows = list(csv.DictReader(fp))
strata = collections.defaultdict(list)
for r in rows:
    strata[(r["시도"], r["기업규모"])].append(r)
N = len(rows)
rng = random.Random(1)
sample = []
for key, members in sorted(strata.items()):
    n_h = max(1, round(n * len(members) / N))   # 비례 배분(층마다 1곳 이상)
    n_h = min(n_h, len(members))
    w = len(members) / n_h                        # 가중치 = 층 크기 ÷ 표본 수
    for r in rng.sample(members, n_h):
        sample.append((r, w))
print("층 수: %d, 표본: %d곳(목표 %d)" % (len(strata), len(sample), n))
print("가중치 합: %.0f (모집단 %d곳과 같아야 함)" % (sum(w for _, w in sample), N))
est = collections.Counter()
for r, w in sample:
    est[r["조직형태"] or "(빈칸)"] += w
true = collections.Counter(r["조직형태"] or "(빈칸)" for r in rows)
print("\n조직형태별 기업 수: 추정 대 모집단")
for k in sorted(true):
    print("  %-8s %10.0f %10d" % (k, est[k], true[k]))
print("\n이 자료는 가상 기업이라, 여기서 낸 숫자를 한국 제조업의 통계로 쓰지 마십시오.")
