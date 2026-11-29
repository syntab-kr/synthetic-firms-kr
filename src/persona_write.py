# -*- coding: utf-8 -*-
"""21단계: 페르소나 서술 잣대와 서술 만들기.
재료는 공개 2판 파일만(공개준비/2판/ 본판 + 실험 열). 개인기업 재무(18~20단계)는 쓰지 않음. 바깥 AI 없이 문장 틀에 속성을 채움.
1차: N1·N2·N3 통과, N4 다양성 24.9%로 통과 못 함, 읽어 보니 문법 흠.
2차(이 판): 문장 틀을 늘리고 고침, N6 문법 검사를 더함. 잣대 N1~N5의 문턱은 1차와 같음. 문턱은 만든 사람의 판단.
  이 잣대는 통계 검증이 아니라 문장 틀의 품질 기준이라, 고쳐서 다시 재는 것을 1차·2차로 나눠 적음.

잣대(서술 하나하나에 대해 기계로 검사)
  N1 속성 일치(주 잣대): 서술에 나온 속성마다 그 줄의 값을 뜻하는 낱말이 있고, 같은 속성의 다른 값 낱말이 섞이지 않음. 모두(100%).
  N2 지어낸 이름 없음: 「주식회사」「(주)」「㈜」, 영문 대문자 두 자 이상, 「~씨」「~님」 0건.
  N3 공개 안 하는 값 없음: 재무 낱말(영업이익·순이익·자산·부채·이익률) 0건, 종사자 수·매출액이 비어 있는 줄은 그 숫자를 쓰지 않음.
  N4 다양성: 숫자와 속성 낱말을 지운 「문장 뼈대」가 서로 다른 서술의 몫 ≥ 30%.
  N5 보고: 16단계 어색한 짝 규칙(R1~R4)에 걸린 서술 수, 걸린 서술은 표시.
  N6 문법(2차에 더함): 「입고,」「)로」「년초과」「이하입니다」 같은 틀 찌꺼기, 겹친 띄어쓰기 0건.
대상: 무작위 1,000곳(씨앗 고정) + 16단계 시안 30곳의 번호.
결과: 페르소나_서술_1000.md, 페르소나_서술_1000.csv, 검사21_서술.json.

실행: python persona_write.py
"""
import csv, hashlib, io, json, os, random, re, sys
import make_firms as m
import persona_check as pc

SRC = os.path.join(m.HERE, "공개준비", "2판")
N, SEED = 1000, m.SEED + 21
DIV_MIN = 30.0

SIZE_WORD = {"소상공인": "소상공인", "소기업(소상공인 제외)": "소기업", "소기업(합침)": "소기업", "중기업": "중기업",
             "중기업 이상(합침)": "중기업 이상", "중소기업 외": "중소기업이 아닌 큰 기업"}
SEX = {"남": "남성", "여": "여성"}
PLACE = {"사무실 상가 공장 등": "사무실·상가·공장 같은 사업장에서", "가구 내(간판 있음)": "집에서 간판을 걸고", "가구 내(간판 없음)": "간판 없이 집에서"}
START = {"신규창업": "새로 창업한", "인수창업": "다른 사업체를 인수해 시작한", "가업승계": "집안의 사업을 물려받은"}
MOTIVE = {"임금근로자로 취업이 어려워서": "취업이 어려워", "자신만의 사업을 직접 경영하고 싶어서": "직접 경영하고 싶어",
          "수입이 더 많을 것 같아서": "수입이 더 많을 것 같아", "기타": "다른 까닭으로"}
OWN = {"소유": "사업장은 소유하고 있습니다", "임차": "사업장은 빌려 쓰고 있습니다"}
EC = {"예": "온라인(전자상거래)으로도 팝니다", "아니오": "온라인 판매는 하지 않습니다"}
PLAN = {"계속운영": "앞으로도 계속 운영할 생각", "사업전환": "다른 사업으로 바꿀 생각",
        "폐업 후 임금근로자 희망": "문을 닫고 직장에 들어갈 생각", "폐업 및 은퇴": "문을 닫고 은퇴할 생각"}
SUCC = {"예": "물려줄 생각이 있습니다", "아니오": "물려줄 생각은 없습니다"}
INCOME = {"낮은 편": "낮은 편", "가운데": "중간쯤", "높은 편": "높은 편"}
AGE_RANGE = {"1년 이하": None, "1년초과~3년 이하": "1~3년", "3년초과~5년 이하": "3~5년", "5년초과~7년 이하": "5~7년",
             "7년초과~10년 이하": "7~10년", "10년초과~15년 이하": "10~15년", "15년초과~20년 이하": "15~20년",
             "20년초과~25년 이하": "20~25년", "25년초과~30년 이하": "25~30년", "30년초과~40년 이하": "30~40년", "40년 초과": None}
FIN_WORDS = re.compile(r"영업이익|순이익|자산|부채|이익률")
NAME_LIKE = re.compile(r"주식회사|\(주\)|㈜|[A-Z]{2,}|[가-힣]씨\b|[가-힣]님\b")
GRAMMAR = re.compile(r"입고,|\)로|년초과|이하입니다|  |\.\.|이다\.")


def money(mil):
    """백만 원 -> 글. 4.0판: 천만 원 단위 반올림(3.x는 버림이라 28 -> 2천만 원이었음)."""
    v = int(mil)
    if v < 10:
        return "%d백만 원" % v
    t = (v + 5) // 10   # 천만 원 단위, 반올림
    eok, rest = divmod(t, 10)
    if not eok:
        return "%d천만 원" % rest
    return "%d억 %d천만 원" % (eok, rest) if rest else "%d억 원" % eok


assert [money(x) for x in (7, 28, 45, 96, 104, 7218, 12697)] == ["7백만 원", "3천만 원", "5천만 원", "1억 원", "1억 원", "72억 2천만 원", "127억 원"]


def firm_age(lab):
    """업력 구간 -> (문장, 검사 낱말)."""
    if lab == "1년 이하":
        return "문을 연 지 1년이 안 됐습니다.", "1년이 안"
    if lab == "40년 초과":
        return "문을 연 지 40년이 넘었습니다.", "40년이 넘"
    return None, AGE_RANGE[lab]


def h(key, salt, n):
    return int(hashlib.md5((key + salt).encode()).hexdigest(), 16) % n


def write(r, x):
    """한 줄(본판 r, 실험 열 x) -> (서술, 쓴 속성 {이름: 검사 낱말 목록})."""
    used, k = {}, r["번호"]
    unknown = r["산업이름"] == "업종 미상"
    ind = "업종이 알려지지 않은" if unknown else r["산업이름"]
    used["업종"] = [ind]
    used["시도"] = [r["시도"]]
    size = SIZE_WORD.get(r["기업규모"], r["기업규모"])
    used["규모"] = [size]
    org = r["조직형태"]
    if org:
        used["조직형태"] = [org]
    who = []
    if x["대표자연령대_실험"]:
        who.append(x["대표자연령대_실험"]); used["연령"] = [x["대표자연령대_실험"]]
    if r["대표자성별_기본통계"]:
        who.append(SEX[r["대표자성별_기본통계"]]); used["성별"] = [SEX[r["대표자성별_기본통계"]]]
    boss = " ".join(who + ["대표가"])
    opts = [
        "%s에 있는 %s 업체로, %s 이끄는 %s입니다." % (r["시도"], ind, boss, size) + (" 조직형태는 %s입니다." % org if org else ""),
        "%s 꾸려 가는 %s 업체입니다. 자리는 %s이고, %s%s." % (boss, ind, r["시도"], size, "이며 %s입니다" % org if org else "입니다"),
        "%s의 %s 업체입니다. %s%s, %s 맡고 있습니다." % (r["시도"], ind, size, "이고 %s이며" % org if org else "이며", boss),
    ]
    if not unknown:
        opts.append("%s 일을 하는 %s의 %s입니다. %s 운영하%s." % (ind, r["시도"], size, boss, "는 %s입니다" % org if org else "고 있습니다"))
    parts = [opts[h(k, "s1", len(opts))]]
    if r["종사자수"] and r["매출액_백만원"]:
        e, s = int(r["종사자수"]), r["매출액_백만원"]
        used["종사자수"] = ["%d명" % e]
        used["매출"] = [money(s)]
        parts.append(["%d명이 일하고 한 해 매출은 약 %s입니다." % (e, money(s)),
                      ("일하는 사람은 %d명, 매출은 한 해 %s 남짓입니다." if (int(s) < 10 or (int(s) + 5) // 10 * 10 <= int(s))
                       else "일하는 사람은 %d명, 매출은 한 해 %s 가까이 됩니다.") % (e, money(s)),   # 4.0판: 반올림으로 올라간 값에는 「남짓」을 쓰지 않음
                      "한 해 %s쯤 파는 곳으로, %d명이 일합니다." % (money(s), e)][h(k, "s2", 3)])
    elif r["종사자규모"]:
        used["종사자규모"] = [r["종사자규모"]]
        parts.append("일하는 사람은 %s 규모입니다." % r["종사자규모"])
    if r["업력"]:
        sent, word = firm_age(r["업력"])
        used["업력"] = [word]
        if sent is None:
            sent = ["문을 연 지 %s 됐습니다." % word, "%s째 이어 오는 곳입니다." % word, "업력은 %s입니다." % word][h(k, "s3", 3)]
        parts.append(sent)
    if x["창업형태"]:
        used["창업형태"] = [START[x["창업형태"]]]
        if x["창업동기"]:
            used["창업동기"] = [MOTIVE[x["창업동기"]]]
            parts.append("%s %s 곳입니다." % (MOTIVE[x["창업동기"]], START[x["창업형태"]]))
        else:
            parts.append("%s 곳입니다." % START[x["창업형태"]])
    mid = []
    if x["사업장운영장소"]:
        used["장소"] = [PLACE[x["사업장운영장소"]]]
        mid.append("%s 일합니다." % PLACE[x["사업장운영장소"]])
    if x["사업장점유형태"]:
        used["점유"] = [OWN[x["사업장점유형태"]]]
        mid.append(OWN[x["사업장점유형태"]] + ".")
    if x["전자상거래실적"]:
        used["전자상거래"] = [EC[x["전자상거래실적"]]]
        mid.append(EC[x["전자상거래실적"]] + ".")
    if mid:
        rot = h(k, "mid", len(mid))
        parts += mid[rot:] + mid[:rot]
    if x["향후운영계획"]:
        used["계획"] = [PLAN[x["향후운영계획"]]]
        if x["승계여부"]:
            used["승계"] = [SUCC[x["승계여부"]]]
            parts.append("%s이고, %s." % (PLAN[x["향후운영계획"]], SUCC[x["승계여부"]][:-1] + "다"))
        else:
            parts.append("%s입니다." % PLAN[x["향후운영계획"]])
    if x.get("소득수준_연금고지액"):   # 2.1판: 법인에만. 수준은 전국 제조업 법인 사업장 사이의 상대 위치
        used["소득"] = [INCOME[x["소득수준_연금고지액"]]]
        how = "비슷한 법인들의 비율로 뽑고 1인당 매출과 엮은 값" if r["매출액_백만원"] else "비슷한 법인들의 비율로 뽑은 값"   # 4.0판: 매출을 비운 큰 기업 줄은 매출을 말하지 않음
        parts.append("종사자 1인당 국민연금 고지액으로 본 소득 수준은 제조업 법인 가운데 %s으로 추정됩니다(이 기업의 실제 값이 아니라 %s입니다)." % (INCOME[x["소득수준_연금고지액"]], how))
    if r.get("설비투자_2024"):
        used["설비투자"] = ["설비투자를 " + ("했습니다" if r["설비투자_2024"] == "함" else "하지 않았습니다")]
        parts.append("2024년에 %s." % used["설비투자"][0])
    head = "%s · %s · %s" % (k, r["시도"], r["산업이름"])
    return head + "\n" + " ".join(parts), used


OTHER = {"성별": SEX, "장소": PLACE, "창업형태": START, "창업동기": MOTIVE, "점유": OWN, "전자상거래": EC, "계획": PLAN, "승계": SUCC, "소득": INCOME}


def check_n1(text, used):
    body = text.split("\n", 1)[1]
    bad = []
    for a, words in used.items():
        for w in words:
            if w not in body:
                bad.append((a, "없음: " + w))
        if a in OTHER:
            for w in OTHER[a].values():
                if w not in words and w in body and not any(w in ww for ww in words):
                    bad.append((a, "다른 값: " + w))
    return bad


def skeleton(text, used):
    t = text.split("\n", 1)[1]
    for v in sorted({w for ws in used.values() for w in ws} | {w for d in OTHER.values() for w in d.values()}, key=len, reverse=True):
        t = t.replace(v, "□")
    return re.sub(r"\d+", "#", t)


def selftest():
    assert money(681) == "6억 8천만 원" and money(33) == "3천만 원" and money(6) == "6백만 원" and money(1000) == "10억 원"
    r = {"번호": "가상-1", "시도": "경기", "산업이름": "식료품", "조직형태": "개인기업", "기업규모": "소상공인", "대표자성별_기본통계": "여",
         "종사자수": "3", "매출액_백만원": "150", "종사자규모": "2~4인", "업력": "1년초과~3년 이하"}
    x = {"대표자연령대_실험": "40대", "창업형태": "신규창업", "창업동기": "기타", "사업장운영장소": "가구 내(간판 없음)", "사업장점유형태": "임차",
         "전자상거래실적": "예", "향후운영계획": "계속운영", "승계여부": "아니오"}
    for k in range(8):
        t, u = write(dict(r, 번호="가상-%d" % k), x)
        assert check_n1(t, u) == [], (t, check_n1(t, u))
        assert not FIN_WORDS.search(t) and not NAME_LIKE.search(t) and not GRAMMAR.search(t), t


def main():
    selftest()
    with io.open(os.path.join(SRC, "가상기업_제조업_2024_본판.csv"), encoding="utf-8-sig") as fp:
        main_rows = list(csv.DictReader(fp))
    with io.open(os.path.join(SRC, "가상기업_제조업_2024_실험열.csv"), encoding="utf-8-sig") as fp:
        exp = {x["번호"]: x for x in csv.DictReader(fp)}
    pilot = {l.split(",")[0].lstrip("﻿") for l in io.open(os.path.join(m.HERE, "페르소나_표본30.csv"), encoding="utf-8-sig").read().splitlines()[1:] if l}
    rng = random.Random(SEED)
    pick_rows = rng.sample(main_rows, N)
    pick_rows += [r for r in main_rows if r["번호"] in pilot and r not in pick_rows]
    out, n1_bad, n2_bad, n3_bad, n6_bad, skels, n5 = [], [], [], [], [], set(), []
    for r in pick_rows:
        x = exp[r["번호"]]
        t, u = write(r, x)
        b = check_n1(t, u)
        if b:
            n1_bad.append((r["번호"], b))
        if NAME_LIKE.search(t):
            n2_bad.append(r["번호"])
        if FIN_WORDS.search(t) or (not r["종사자수"] and re.search(r"\d+명", t)):
            n3_bad.append(r["번호"])
        if GRAMMAR.search(t):
            n6_bad.append((r["번호"], GRAMMAR.search(t).group(0)))
        skels.add(skeleton(t, u))
        rules = pc.rules({**r, **x, "대표자연령대": x["대표자연령대_실험"], "종사자수": r["종사자수"] or "0", "매출액_백만원": r["매출액_백만원"] or "0"}) if x["창업형태"] else []
        if rules:
            n5.append((r["번호"], rules))
        t0 = write(r, {**x, "소득수준_연금고지액": ""})[0] if x.get("소득수준_연금고지액") else t   # 2.0과 같은 서술(소득 문장 없이)
        out.append((r["번호"], t0, rules, t))
    total = len(out)
    res = {"판": "2차", "서술 수": total, "N1 속성 일치": {"판정": "통과" if not n1_bad else "통과 못 함", "어긋난 서술": n1_bad[:20], "수": len(n1_bad)},
           "N2 지어낸 이름": {"판정": "통과" if not n2_bad else "통과 못 함", "수": len(n2_bad)},
           "N3 공개 안 하는 값": {"판정": "통과" if not n3_bad else "통과 못 함", "수": len(n3_bad)},
           "N4 다양성": {"판정": "통과" if 100 * len(skels) / total >= DIV_MIN else "통과 못 함", "서로 다른 뼈대 몫 %": round(100 * len(skels) / total, 1)},
           "N5 어색한 짝(보고)": {"수": len(n5), "규칙별": {kk: sum(1 for _, rr in n5 if kk in rr) for kk in ("R1", "R2", "R3", "R4")}},
           "N6 문법": {"판정": "통과" if not n6_bad else "통과 못 함", "수": len(n6_bad), "예": n6_bad[:10]}}
    io.open(os.path.join(m.HERE, "검사21_서술.json"), "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    with io.open(os.path.join(m.HERE, "페르소나_서술_1000.csv"), "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(["번호", "서술", "어색한 짝", "서술_소득수준포함"])   # 서술은 2.0 그대로, 2.1판에서 끝 열을 더함
        for k, t0, rr, t in out:
            w.writerow([k, t0.replace("\n", " — "), ",".join(rr), t.replace("\n", " — ")])
    md = ["# 페르소나 서술 1,000곳 (21단계 2차, 지어낸 기업)", "",
          "공개 2판(본판 + 실험 열)의 속성만 문장 틀에 채운 것입니다. 바깥 AI는 쓰지 않았고 회사 이름은 붙이지 않았습니다.",
          "실험 열(대표자 연령대·소상공인 일곱 열)은 검증 없는 값이고, 대표자 성별은 시도 집계만 검증된 값입니다. 「⚠」는 어색한 짝 규칙에 걸린 서술입니다.", ""]
    for i, (k, _t0, rr, t) in enumerate(out, 1):
        hd, body = t.split("\n", 1)
        md.append("%d. **%s**%s  \n%s" % (i, hd, " ⚠" + ",".join(rr) if rr else "", body))
    io.open(os.path.join(m.HERE, "페르소나_서술_1000.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print("ok", json.dumps({kk: (v.get("판정") if isinstance(v, dict) else v) for kk, v in res.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
