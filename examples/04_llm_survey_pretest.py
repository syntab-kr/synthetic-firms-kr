# -*- coding: utf-8 -*-
"""예제 4: 설문 문항 미리 점검 — 가상 기업 대표의 입장에서 문항을 읽게 할 언어 모델(LLM) 프롬프트를 만듭니다.
파이썬 표준 라이브러리만 씁니다. 기본 실행은 네트워크에 아무것도 보내지 않고 프롬프트만 보여 줍니다.
실행(저장소 맨 위에서):
  python examples/04_llm_survey_pretest.py
  python examples/04_llm_survey_pretest.py --sector mfg --industry 식료품 --size 소상공인 --n 5 --seed 42
  python examples/04_llm_survey_pretest.py --question "귀사는 올해 정책자금을 신청하셨습니까?" --out prompts.jsonl
  (--question은 여러 번 줄 수 있고, 주면 기본 문항 셋 대신 씁니다)
선택: --call-openai-compat 를 주고 환경 변수 OPENAI_BASE_URL, OPENAI_MODEL, OPENAI_API_KEY 셋이 모두 있을 때만
OpenAI 호환 주소(/chat/completions)로 보냅니다. 내 PC의 Ollama라면 OPENAI_BASE_URL=http://localhost:11434/v1 ,
키는 아무 글자나 넣으면 됩니다. 남의 서비스로 보낼 때는 그 서비스의 요금과 이용 조건을 먼저 확인하십시오.
예시 묶음은 업종을 고르게 뽑은 가상 기업입니다. 실제 기업이 아니고, 전체 기업의 구성 비율과 다릅니다.
"""
import argparse, csv, json, os, random, sys, urllib.error, urllib.request

try:
    sys.stdout.reconfigure(errors="replace")   # 한글을 못 찍는 터미널에서도 멈추지 않게
except AttributeError:
    pass

DEFAULT_QUESTIONS = [
    "귀사는 내년에 정부·지자체의 정책자금(융자·보증·보조금)을 신청할 계획이 있습니까? "
    "① 있다 ② 없다 ③ 아직 모르겠다 — 「있다」면 필요한 금액은 대략 얼마입니까?",
    "업무 전산화·스마트공장·온라인 판매 같은 디지털 전환을 하려 할 때 가장 큰 어려움은 무엇입니까? (하나만) "
    "① 비용 부담 ② 다룰 사람이 없음 ③ 효과를 알기 어려움 ④ 필요하지 않음 ⑤ 기타",
    "내년에 직원을 새로 뽑을 계획이 있습니까? 있다면 몇 명이며, 사람을 구하기 어려운 가장 큰 까닭은 무엇입니까?",
]
SYSTEM = (
    "당신은 설문 문항을 미리 점검하는 일을 돕습니다. 사용자가 주는 가상 기업(실제 기업이 아님)의 대표가 되었다고 생각하고 "
    "문항을 읽은 뒤, 헷갈리는 표현이나 답하기 어려운 부분을 짚어 주십시오. 실제 응답을 만드는 것이 아니라 문항을 점검하는 것입니다. "
    "가상 기업 소개에 없는 사실(예: 수출 경험, 매출 변화, 정책자금을 받은 적)은 지어내지 말고 「소개에 없음」이라고 적으십시오."
)
CAUTIONS = [
    "① 서술의 속성 대부분은 칸 비율대로 서로 무관하게 뽑은 값입니다. 모델이 우연한 속성 조합에 그럴듯한 이유를 지어 붙일 수 있습니다.",
    "② 서술에 없는 사실(예: 수출 경험)을 모델이 지어내 답했다면, 그 답은 문항이 분명하다는 근거가 되지 않습니다.",
    "③ 모델의 답은 나이·성별에 대한 흔한 생각을 따르기 쉽고, 실제 응답자에게 하는 사전 조사나 인지 면접을 대신하지 않습니다.",
]
SOURCE = "출처: synthetic-firms-kr(가상 기업 자료, 통계 아님) CC BY 4.0 / 대표자 속성: NVIDIA Nemotron-Personas-Korea CC BY 4.0"


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def load(sector):
    files = []
    if sector in ("all", "mfg"):
        files.append(("data/persona_examples_by_industry_240.csv", "제조업"))
    if sector in ("all", "scitech"):
        files.append(("data/persona_examples_scitech_40.csv", "전문·과학·기술"))
    ceo = {r["번호"]: r for r in read("data/persona_examples_ceo_280.csv")}
    rows = []
    for path, name in files:
        for r in read(path):
            r["업종구분"] = name
            r["대표자"] = ceo.get(r["번호"], {})   # 번호로 합침
            rows.append(r)
    return rows


def describe(r):
    c = r["대표자"]
    lines = ["[가상 기업 소개] 번호 %s (가상 기업 · 실제 기업 아님)" % r["번호"], r["서술"], "", "[대표자 속성]"]
    for key, label in (("대표자_학력", "학력"), ("대표자_전공", "전공"), ("대표자_혼인", "혼인"), ("대표자_가구", "가구"), ("대표자_취미", "취미")):
        lines.append("- %s: %s" % (label, c.get(key) or "(없음)"))
    if c.get("대표자_직업서술"):
        lines.append("- 직업 서술: " + c["대표자_직업서술"])
    if c.get("대표자_요약"):
        lines.append("- 요약: " + c["대표자_요약"])
    lines.append("(대표자 글 속의 지명·나이·건강 이야기는 원자료 가상 인물의 설정이며, 이 가상 기업의 소재지나 대표 나이가 아닙니다.)")
    return "\n".join(lines)


def make_user(r, questions):
    qs = "\n".join("%d. %s" % (i + 1, q) for i, q in enumerate(questions))
    return (describe(r) + "\n\n[점검할 설문 문항]\n" + qs + "\n\n[부탁]\n"
            "이 가상 기업 대표의 입장에서 위 설문 문항을 읽고, 헷갈리는 표현이나 답하기 어려운 부분을 짚어 주십시오.\n"
            "문항마다 다음 세 가지를 적어 주십시오.\n"
            "(1) 이 대표라면 문항을 어떻게 이해할지\n"
            "(2) 헷갈리거나 답하기 어려운 곳과 그 까닭(소개에 없는 사실이 필요하면 「소개에 없음」)\n"
            "(3) 바꾸면 좋을 표현")


def call_openai_compat(messages):
    base = os.environ["OPENAI_BASE_URL"].rstrip("/")
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    body = json.dumps({"model": os.environ["OPENAI_MODEL"], "messages": messages, "temperature": 0.2}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=120) as res:
        data = json.loads(res.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser(description="가상 기업 대표의 입장에서 설문 문항을 미리 점검할 LLM 프롬프트를 만듭니다(기본은 네트워크 호출 없음).")
    ap.add_argument("--sector", choices=("all", "mfg", "scitech"), default="all", help="all=280곳, mfg=제조업 240곳, scitech=전문·과학·기술 40곳")
    ap.add_argument("--industry", default="", help="산업이름의 일부(예: 식료품, 연구개발)")
    ap.add_argument("--size", default="", help="기업규모를 그대로(소상공인 / 소기업(소상공인 제외) / 중기업 / 중소기업 외). 본판에 있는 「중기업 이상(합침)」은 예시 280곳에 없어 주면 0곳이 나옴")
    ap.add_argument("--n", type=int, default=5, help="뽑을 가상 기업 수(기본 5)")
    ap.add_argument("--seed", type=int, default=42, help="씨앗(같으면 같은 기업이 뽑힘, 기본 42)")
    ap.add_argument("--question", action="append", default=None, help="점검할 문항. 여러 번 줄 수 있음(주면 기본 문항 대신 씀)")
    ap.add_argument("--out", default="", help="프롬프트를 JSONL 파일로 저장할 경로")
    ap.add_argument("--call-openai-compat", action="store_true",
                    help="환경 변수 OPENAI_BASE_URL, OPENAI_MODEL, OPENAI_API_KEY가 모두 있을 때만 OpenAI 호환 주소로 보냄")
    a = ap.parse_args()

    rows = load(a.sector)
    hit = [r for r in rows if a.industry in r["산업이름"] and (not a.size or r["기업규모"] == a.size)]
    picked = random.Random(a.seed).sample(hit, min(max(a.n, 0), len(hit)))
    questions = a.question or DEFAULT_QUESTIONS
    print("조건에 맞는 가상 기업 %d곳 가운데 %d곳을 씨앗 %d로 뽑았습니다(업종구분 %s, 업종 「%s」, 규모 「%s」)."
          % (len(hit), len(picked), a.seed, a.sector, a.industry or "전부", a.size or "전부"))
    if not picked:
        print("뽑힌 곳이 없습니다. 조건을 넓혀 보십시오.")
        print_cautions()
        return

    records = []
    for r in picked:
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": make_user(r, questions)}]
        records.append({"번호": r["번호"], "업종구분": r["업종구분"], "시도": r["시도"], "산업이름": r["산업이름"],
                        "기업규모": r["기업규모"], "messages": messages, "_notice": "가상 기업 · 실제 기업 아님. " + SOURCE})

    if a.call_openai_compat:
        need = [k for k in ("OPENAI_BASE_URL", "OPENAI_MODEL", "OPENAI_API_KEY") if not os.environ.get(k)]
        if need:
            print("\n[호출 안 함] 환경 변수가 비어 있습니다: %s. 프롬프트만 보여 줍니다." % ", ".join(need))
        else:
            print("\n%s 로 %d건을 보냅니다(모델: %s)." % (os.environ["OPENAI_BASE_URL"], len(records), os.environ["OPENAI_MODEL"]))
            for rec in records:
                try:
                    rec["reply"] = call_openai_compat(rec["messages"])
                except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
                    rec["reply_error"] = "%s: %s" % (type(e).__name__, e)

    for i, rec in enumerate(records[:2]):
        print("\n" + "=" * 70)
        print("[%d] %s · %s · %s · %s" % (i + 1, rec["번호"], rec["시도"], rec["산업이름"], rec["기업규모"]))
        print("-" * 70)
        print("(system)\n" + rec["messages"][0]["content"])
        print("\n(user)\n" + rec["messages"][1]["content"])
        if "reply" in rec:
            print("\n(모델의 답)\n" + rec["reply"])
        elif "reply_error" in rec:
            print("\n(호출 실패) " + rec["reply_error"])
    if len(records) > 2:
        print("\n" + "=" * 70)
        print("나머지 %d건(%s):" % (len(records) - 2, "프롬프트 전문은 --out 파일에 있음" if a.out else "--out 파일이름.jsonl 을 주면 전문을 저장"))
        for rec in records[2:]:
            state = " · 답 받음" if "reply" in rec else (" · 호출 실패" if "reply_error" in rec else "")
            print("  %s · %s · %s · %s%s" % (rec["번호"], rec["시도"], rec["산업이름"], rec["기업규모"], state))

    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fo:
            for rec in records:
                fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("\n저장: %s (%d줄, 한 줄에 가상 기업 한 곳)" % (a.out, len(records)))
    print_cautions()


def print_cautions():
    print("\n언어 모델로 시험할 때 알아 둘 세 가지")
    for line in CAUTIONS:
        print("  " + line)
    print("  " + SOURCE)


if __name__ == "__main__":
    main()
