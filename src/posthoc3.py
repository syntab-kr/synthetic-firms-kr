# -*- coding: utf-8 -*-
"""3단계 결과를 본 뒤에 더한 계산(미리 정한 잣대가 아님).

미리 정한 T1은 「기업생멸 2024년 표와의 거리가 줄었는가」였는데, 이 방법은 기업생멸의 비율을 그대로 맞추지 않고
「그 시도가 전국과 다른 정도」만 빌리므로 거리가 어느 시도에서나 「두 통계가 전국에서 원래 다른 만큼」 근처로 모임.
그래서 여기서는 2단계 검증 ③과 같은 눈으로 다시 봄: (그 시도 − 전국)의 비율 차이를 가상과 기업생멸에서 따로 구해 서로 견줌.
상대는 「지역 차이가 없다고 본 것」(0). 전국은 그 시도를 포함한 전국(가상은 17개 시도 합).
실행: python posthoc3.py -> 검증4_뒤에본것.json
"""
import io, json, os
import make_firms as m
import validate2 as v
import all_regions as a

d = json.load(io.open(os.path.join(m.HERE, "검증4_3단계.json"), encoding="utf-8"))
bd = {"매출": a.bd_all("BD_매출액규모_기업수", v.BD_SAL, 5), "종사자": a.bd_all("BD_종사자규모_기업수", v.BD_EMP, 8)}
KEY = {"매출": "매출 규모 5칸 기업 수", "종사자": "종사자 규모 8칸 기업 수"}
out = {}
for lab in ("매출", "종사자"):
    res = {}
    for name, p in d["판"].items():
        rows = {r["시도"]: r[KEY[lab]] for r in p["시도별"]}
        nat = v.share([sum(col) for col in zip(*rows.values())])
        bnat = v.share(bd[lab]["전국"])
        per = {}
        for reg, cnt in rows.items():
            true = [x - y for x, y in zip(v.share(bd[lab][reg]), bnat)]
            syn = [x - y for x, y in zip(v.share(cnt), nat)]
            per[reg] = [round(50 * sum(abs(x) for x in true), 2), v.dist(syn, true)]
        res[name] = {"시도별_[지역 차이가 없다고 봄, 이 판]": per,
                     "평균_[지역 차이가 없다고 봄, 이 판]": [round(sum(x[i] for x in per.values()) / len(per), 2) for i in (0, 1)],
                     "지역 차이가 없다고 본 것보다 가까운 시도 수": sum(x[1] < x[0] for x in per.values()),
                     "17개 시도 합과 기업생멸 전국의 거리(두 통계가 원래 다른 만큼)": v.dist(nat, bnat)}
    base = res["배수 없음"]["시도별_[지역 차이가 없다고 봄, 이 판]"]
    for name in ("작년 것", "올해 것"):
        per = res[name]["시도별_[지역 차이가 없다고 봄, 이 판]"]
        res[name]["배수 없음보다 가까운 시도 수"] = sum(per[r][1] < base[r][1] for r in per)
    out[lab] = res
io.open(os.path.join(m.HERE, "검증4_뒤에본것.json"), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
print("ok")
