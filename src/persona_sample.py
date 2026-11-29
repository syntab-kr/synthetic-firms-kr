# -*- coding: utf-8 -*-
"""26단계: 업종별로 고르게 뽑은 예시 기업 묶음.
교육자료 예시·설문 미리 시험에 바로 쓰려고, 업종(중분류 24개, 업종 미상 빼기)마다 10곳을 규모별로 나눠 뽑아 서술을 붙인다.
규모 나눔(업종마다): 소상공인 4, 소기업(소상공인 제외) 3, 중기업 2, 중소기업 외 1. 모자라면 같은 업종의 다른 규모에서 채움(소상공인 → 소기업 → 중기업 차례).
3곳 미만인 칸(공개판에서 비운 줄)과 「합침」 규모는 뽑지 않는다. 씨앗 26.
서술은 persona_write.write(3.0판 본판 + 실험 열)를 그대로 쓰고, 21단계 잣대 N1·N2·N3·N6을 서술마다 다시 검사한다(어기면 멈춤).
결과: 페르소나_예시묶음_업종별10.csv(번호·속성 몇 가지·서술), 페르소나_예시묶음_업종별10.md(읽기용)
실행: python persona_sample.py
"""
import collections, csv, io, os, random, re, sys
import persona_write as pw

SRC = pw.SRC
PLAN = (("소상공인", 4), ("소기업(소상공인 제외)", 3), ("중기업", 2), ("중소기업 외", 1))
FILL = ("소상공인", "소기업(소상공인 제외)", "중기업")
KEEP = ["번호", "시도", "산업이름", "기업규모", "조직형태", "종사자수", "종사자규모", "매출액_백만원", "업력", "연구개발_2024", "수출_2024"]


def read(name):
    with io.open(os.path.join(SRC, name), encoding="utf-8-sig") as fp:
        return list(csv.DictReader(fp))


def pick(main_rows, seed=26):
    rnd = random.Random(seed)
    by = collections.defaultdict(list)
    for r in main_rows:
        if r["산업중분류"] != "미상" and r["조직형태"]:   # 조직형태가 빈 줄 = 3곳 미만인 칸
            by[(r["산업중분류"], r["기업규모"])].append(r)
    out = []
    for mid in sorted({k[0] for k in by}):
        chosen, short = [], 0
        for size, n in PLAN:
            pool = by.get((mid, size), [])
            take = rnd.sample(pool, min(n, len(pool)))
            chosen += take
            short += n - len(take)
        for size in FILL:   # 모자란 만큼 채움
            if short <= 0:
                break
            pool = [r for r in by.get((mid, size), []) if r not in chosen]
            take = rnd.sample(pool, min(short, len(pool)))
            chosen += take
            short -= len(take)
        out += chosen
    return out


def main():
    main_rows = read("가상기업_제조업_2024_본판.csv")
    exp = {x["번호"]: x for x in read("가상기업_제조업_2024_실험열.csv")}
    rows = pick(main_rows)
    res = []
    for r in rows:
        x = exp[r["번호"]]
        t, u = pw.write(r, x)
        assert not pw.check_n1(t, u), (r["번호"], pw.check_n1(t, u))
        assert not pw.NAME_LIKE.search(t) and not pw.GRAMMAR.search(t), r["번호"]
        assert not pw.FIN_WORDS.search(t) and not (not r["종사자수"] and re.search(r"\d+명", t)), r["번호"]
        res.append((r, x, t))
    with io.open(os.path.join(pw.m.HERE, "페르소나_예시묶음_업종별10.csv"), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(KEEP + ["소득수준_연금고지액", "서술"])
        for r, x, t in res:
            w.writerow([r[c] for c in KEEP] + [x.get("소득수준_연금고지액", ""), t.split("\n", 1)[1]])
    md = ["# 업종별 예시 기업 (가상 기업 3.0판에서 업종마다 10곳)", "",
          "모두 지어낸 가상 기업입니다. 통계에 맞춰 뽑은 값이라 실제 기업이 아니며, 교육자료·설문 시험의 예시로만 쓰십시오.",
          "업종마다 소상공인 4 · 소기업 3 · 중기업 2 · 중소기업 외 1곳을 뽑았습니다(모자라면 작은 규모에서 채움).", ""]
    cur = None
    for r, x, t in res:
        if r["산업이름"] != cur:
            cur = r["산업이름"]
            md += ["", "## %s" % cur, ""]
        hd, body = t.split("\n", 1)
        md.append("- **%s** · %s · %s  \n  %s" % (r["번호"], r["시도"], r["기업규모"], body))
    io.open(os.path.join(pw.m.HERE, "페르소나_예시묶음_업종별10.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    cnt = collections.Counter(r["기업규모"] for r, _, _ in res)
    sys.stdout.reconfigure(encoding="utf-8")
    print("ok", len(res), "업종", len({r["산업중분류"] for r, _, _ in res}), dict(cnt),
          "소득 문장", sum(1 for _, x, _ in res if x.get("소득수준_연금고지액")))


if __name__ == "__main__":
    main()
