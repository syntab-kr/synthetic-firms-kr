# -*- coding: utf-8 -*-
"""예제 2: 교육자료나 설문 미리 시험에 쓸 예시 기업을 조건으로 골라 서술을 봅니다.
실행(저장소 맨 위에서): python examples/02_pick_example_firms.py [업종 일부] [규모]
규모는 소상공인 / 소기업(소상공인 제외) / 중기업 / 중소기업 외 가운데 하나를 그대로 적습니다.
예: python examples/02_pick_example_firms.py 식료품 소상공인
    python examples/02_pick_example_firms.py 연구개발
제조업 240곳과 전문·과학·기술 서비스업 40곳 묶음에서 고릅니다. 모두 지어낸 가상 기업입니다.
"""
import csv, sys

ind = sys.argv[1] if len(sys.argv) > 1 else ""
size = sys.argv[2] if len(sys.argv) > 2 else ""
rows = []
for path in ("data/persona_examples_by_industry_240.csv", "data/persona_examples_scitech_40.csv"):
    with open(path, encoding="utf-8-sig", newline="") as fp:
        rows += list(csv.DictReader(fp))
hit = [r for r in rows if ind in r["산업이름"] and (not size or r["기업규모"] == size)]   # 규모는 이름이 같은 것만(「소상공인」이 「소기업(소상공인 제외)」에 걸리지 않게)
print("고른 곳: %d (조건: 업종 「%s」, 규모 「%s」)\n" % (len(hit), ind or "전부", size or "전부"))
for r in hit[:5]:
    print("[%s] %s · %s · %s" % (r["번호"], r["시도"], r["산업이름"], r["기업규모"]))
    print("  " + r["서술"] + "\n")
if len(hit) > 5:
    print("... %d곳 더 있음" % (len(hit) - 5))
print("이 예시는 업종을 고르게 뽑은 것이라 전체 기업의 구성과 다릅니다. 비율을 세지 마십시오.")
