# -*- coding: utf-8 -*-
"""예제 5: 개발자 시연용 — 본판에서 일부를 뽑아 SQLite DB와 JSON 샘플을 만듭니다. 파이썬 표준 라이브러리만 씁니다.
실행(저장소 맨 위에서):
  python examples/05_export_sqlite_json.py
  python examples/05_export_sqlite_json.py --limit 10000 --seed 42 --sector all --json-limit 500 --out-dir demo_out
  python examples/05_export_sqlite_json.py --with-demo-name      (시연용 가상 상호 열을 더함)
만드는 것: <out-dir>/demo_firms.sqlite (표 firms, persona_examples, 찾기 색인 셋), <out-dir>/demo_firms_sample.json
- 빈칸은 0이 아닙니다. 숫자 열(종사자수, 매출액_백만원, 채용계획인원_기대값)의 빈칸은 SQL NULL / JSON null 로 둡니다.
  큰 기업 줄은 종사자 수·매출이 비어 있으므로, 평균을 내면 큰 기업이 빠진 값입니다.
- sector=all 이면 두 업종의 줄 수에 비례해 나눠 뽑습니다. 같은 씨앗이면 같은 줄이 같은 차례로 뽑힙니다.
- 가상 기업 자료이며 통계가 아닙니다. 여기서 낸 숫자를 한국 기업의 통계로 쓰지 마십시오.
"""
import argparse, csv, gzip, json, os, random, sqlite3

FILES = {
    "mfg": ("data/synthetic_firms_kr_mfg_2024_v2.csv.gz", "제조업"),
    "scitech": ("data/synthetic_firms_kr_scitech_2024_v4.csv.gz", "전문·과학·기술"),
}
INT_COLS = {"종사자수", "매출액_백만원"}
REAL_COLS = {"채용계획인원_기대값"}
NOTICE = "가상 기업 자료이며 통계가 아닙니다(실제 기업 아님). 출처: synthetic-firms-kr, CC BY 4.0"
DEMO_PREFIX = ["한빛", "새솔", "다온", "누리", "가람", "도담", "라온", "미르", "보람", "솔빛", "아라", "온새", "하람", "푸른", "큰길", "늘봄"]
DEMO_SUFFIX = ["", "산업", "테크", "정밀", "상사", "연구소", "솔루션", "공방"]


def q(name):
    return '"%s"' % name.replace('"', '""')


def typed(col, v):
    if col in INT_COLS:
        return int(v) if v != "" else None
    if col in REAL_COLS:
        return float(v) if v != "" else None
    return v


def count_rows(path):
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as fp:
        rd = csv.reader(fp)
        head = next(rd)
        return head, sum(1 for _ in rd)


def pick_rows(path, chosen):
    want, out = set(chosen), []
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as fp:
        rd = csv.reader(fp)
        next(rd)
        for i, row in enumerate(rd):
            if i in want:
                out.append(row)
    return out


def demo_name(firm_id, industry):
    """번호와 업종에서 정해지는 시연용 이름. 끝에 늘 (가상)을 붙여 실재 기업명과 헷갈리지 않게 함."""
    d = int("".join(ch for ch in firm_id if ch.isdigit()) or "0")
    kw = industry.split("·")[0].replace("기타", "").replace(" ", "") or "산업"
    return DEMO_PREFIX[d % len(DEMO_PREFIX)] + kw + DEMO_SUFFIX[(d // len(DEMO_PREFIX)) % len(DEMO_SUFFIX)] + "(가상)"


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fp:
        rd = csv.DictReader(fp)
        return rd.fieldnames, list(rd)


def main():
    ap = argparse.ArgumentParser(description="본판에서 일부를 뽑아 시연용 SQLite DB와 JSON 샘플을 만듭니다(가상 기업 자료).")
    ap.add_argument("--limit", type=int, default=10000, help="DB에 넣을 줄 수(기본 10,000)")
    ap.add_argument("--seed", type=int, default=42, help="씨앗(기본 42)")
    ap.add_argument("--sector", choices=("all", "mfg", "scitech"), default="all", help="all=두 업종을 줄 수에 비례해, mfg=제조업, scitech=전문·과학·기술")
    ap.add_argument("--json-limit", type=int, default=500, help="JSON에 넣을 앞쪽 줄 수(기본 500)")
    ap.add_argument("--with-demo-name", action="store_true", help="시연용_가상상호 열을 더함(조합한 이름, 끝에 (가상))")
    ap.add_argument("--out-dir", default="demo_out", help="만든 파일을 둘 폴더(기본 demo_out)")
    a = ap.parse_args()

    keys = ["mfg", "scitech"] if a.sector == "all" else [a.sector]
    head, sizes = None, {}
    for k in keys:
        h, n = count_rows(FILES[k][0])
        if head is None:
            head = h
        assert h == head, "두 본판의 열이 다릅니다: " + FILES[k][0]
        sizes[k] = n
    total = sum(sizes.values())
    limit = max(1, min(a.limit, total))
    alloc, left = {}, limit
    for i, k in enumerate(keys):   # 줄 수에 비례해 나눔(마지막 업종이 나머지)
        alloc[k] = left if i == len(keys) - 1 else round(limit * sizes[k] / total)
        left -= alloc[k]

    rng = random.Random(a.seed)
    firms = []
    for k in keys:
        chosen = sorted(rng.sample(range(sizes[k]), alloc[k]))
        for row in pick_rows(FILES[k][0], chosen):
            rec = {"업종구분": FILES[k][1]}
            rec.update((col, typed(col, v)) for col, v in zip(head, row))
            if a.with_demo_name:
                rec["시연용_가상상호"] = demo_name(rec["번호"], rec["산업이름"])
            firms.append(rec)
    rng.shuffle(firms)   # 두 업종이 섞인 차례(씨앗이 같으면 같음)
    print("뽑은 줄: %s곳 (%s)" % (format(len(firms), ","), ", ".join("%s %s곳 중 %s곳" % (FILES[k][1], format(sizes[k], ","), format(alloc[k], ",")) for k in keys)))
    if a.with_demo_name:
        print("「시연용_가상상호」는 시연용으로 조합한 가상의 이름이며 실재 기업이 아닙니다.")

    os.makedirs(a.out_dir, exist_ok=True)
    db_path = os.path.join(a.out_dir, "demo_firms.sqlite")
    if os.path.exists(db_path):   # 다시 돌리면 새로 만듦(이 스크립트가 만든 파일만)
        os.remove(db_path)
    con = sqlite3.connect(db_path)
    cols = ["업종구분"] + head + (["시연용_가상상호"] if a.with_demo_name else [])

    def ctype(c):
        return "INTEGER" if c in INT_COLS else "REAL" if c in REAL_COLS else "TEXT"
    con.execute("CREATE TABLE firms (%s)" % ", ".join("%s %s" % (q(c), ctype(c) + (" PRIMARY KEY" if c == "번호" else "")) for c in cols))
    con.executemany("INSERT INTO firms VALUES (%s)" % ", ".join("?" * len(cols)), (tuple(f[c] for c in cols) for f in firms))
    con.execute('CREATE INDEX idx_firms_region ON firms ("시도")')
    con.execute('CREATE INDEX idx_firms_industry ON firms ("산업이름")')
    con.execute('CREATE INDEX idx_firms_size ON firms ("기업규모")')

    # 예시 280곳 + 대표자 280명(번호로 합침)
    ex_head, ex_rows = read_csv("data/persona_examples_by_industry_240.csv")
    _, sci_rows = read_csv("data/persona_examples_scitech_40.csv")
    ceo_head, ceo_rows = read_csv("data/persona_examples_ceo_280.csv")
    ceo = {r["번호"]: r for r in ceo_rows}
    pcols = ["업종구분"] + ex_head + [c for c in ceo_head if c != "번호"]
    con.execute("CREATE TABLE persona_examples (%s)" % ", ".join("%s %s" % (q(c), ctype(c) + (" PRIMARY KEY" if c == "번호" else "")) for c in pcols))
    prow = []
    for sector, rows in (("제조업", ex_rows), ("전문·과학·기술", sci_rows)):
        for r in rows:
            rec = {"업종구분": sector}
            rec.update((c, typed(c, r.get(c, ""))) for c in ex_head)   # 전문·과학·기술 묶음에는 소득수준 열이 없음 → 빈 글자
            rec.update((c, v) for c, v in ceo.get(r["번호"], {}).items() if c != "번호")
            prow.append(tuple(rec.get(c, "") for c in pcols))
    con.executemany("INSERT INTO persona_examples VALUES (%s)" % ", ".join("?" * len(pcols)), prow)
    con.commit()
    print("저장: %s (firms %s줄, persona_examples %d줄)" % (db_path, format(len(firms), ","), len(prow)))

    json_path = os.path.join(a.out_dir, "demo_firms_sample.json")
    sample = firms[:max(0, a.json_limit)]
    with open(json_path, "w", encoding="utf-8", newline="\n") as fo:
        json.dump({"_notice": NOTICE + ". 빈 숫자 칸은 null이며 0이 아닙니다.", "seed": a.seed, "sector": a.sector,
                   "count": len(sample), "firms": sample}, fo, ensure_ascii=False, indent=2)
        fo.write("\n")
    print("저장: %s (%d줄)" % (json_path, len(sample)))

    print("\n예시 쿼리 ① 시도별 기업 수 상위 5곳")
    for region, n in con.execute('SELECT "시도", COUNT(*) FROM firms GROUP BY "시도" ORDER BY COUNT(*) DESC, "시도" LIMIT 5'):
        print("  %-4s %8s" % (region, format(n, ",")))
    print("\n예시 쿼리 ② 기업규모별 평균 종사자·매출(NULL인 줄은 평균에서 빠짐 — 큰 기업은 비어 있음)")
    print("  %-18s %7s %9s %9s %9s %12s" % ("기업규모", "줄 수", "종사자 값", "평균 종사자", "매출 값", "평균 매출(백만)"))
    sql = ('SELECT "기업규모", COUNT(*), COUNT("종사자수"), AVG("종사자수"), COUNT("매출액_백만원"), AVG("매출액_백만원") '
           'FROM firms GROUP BY "기업규모" ORDER BY COUNT(*) DESC')
    for size, n, ne, ae, ns, asl in con.execute(sql):
        print("  %-18s %7d %9d %9s %9d %12s" % (size, n, ne, "-" if ae is None else "%.1f" % ae, ns, "-" if asl is None else format(round(asl), ",")))
    print("\n예시 쿼리 ③ 예시 페르소나 표의 건수")
    for sector, n, job in con.execute('SELECT "업종구분", COUNT(*), SUM(LENGTH("대표자_직업서술") > 0) FROM persona_examples GROUP BY "업종구분" ORDER BY COUNT(*) DESC'):
        print("  %-10s %4d곳 (대표자 직업 서술이 있는 곳 %d)" % (sector, n, job or 0))
    con.close()
    print("\n" + NOTICE)


if __name__ == "__main__":
    main()
