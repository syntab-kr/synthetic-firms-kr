# -*- coding: utf-8 -*-
"""화면에서 옮겨 적은 전국 표(읽은표 txt)의 숫자가 API로 받은 값(kosis_raw/BR11_A002 등 8개, 제조업 줄)과 같은지 대조.
값의 모음끼리 견줌(옮긴 숫자가 모두 API에 있고, API의 숫자가 모두 옮긴 표에 있는가). 자리까지 하나씩 맞춰 보지는 않음.
실행: python check_txt.py
"""
import collections, io, json, os, re
import make_firms as m

tabs, cur = {}, None
for line in io.open(m.SRC, encoding="utf-8"):
    line = line.rstrip("\n")
    if line.startswith("@"):
        cur = line[1:].split(" ")[0]
        tabs[cur] = []
    elif cur and line and not line.startswith("#"):
        tabs[cur].append(line)
total = bad = 0
for t in ("A002", "A003", "B003", "C003", "A004", "B004", "C004", "A007"):
    rows = json.load(io.open(os.path.join(m.HERE, "kosis_raw", "BR11_%s.json" % t), encoding="utf-8"))
    api = collections.Counter(r["DT"].replace(",", "") for r in rows if "제조업" in str(r.get("C1_NM", "")))
    vals = [x for l in tabs["DT_BR11_" + t] for x in l.split(",") if re.fullmatch(r"\d+", x)]
    seen = collections.Counter(vals)
    miss = [x for x in vals if not api[x]] + [k for k in api if re.fullmatch(r"\d+", k) and not seen[k]]
    total += len(vals)
    bad += len(miss)
    print(t, len(vals), len(miss))
assert bad == 0, "옮긴 표와 API 값이 다름"
print("ok", total)
