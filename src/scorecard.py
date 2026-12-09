# -*- coding: utf-8 -*-
"""가상 기업 공개 4.6판 자동 품질 성적표 (2026-12-09)

파이썬 표준 라이브러리만 씁니다. 새 API 호출 없음 — 저장소에 실린 KOSIS 표(src/kosis_raw)와 칸 집계(src/datagokr)만 읽습니다.
4.5판 성적표의 비교는 모두 그대로 두고(같은 숫자), 4.6판에서 아래 「4.6판 추가 비교」를 더했습니다.

하는 일
  1. 파일별 무결성: 줄 수 · 열 수 · 빈칸 수/비율 · SHA256SUMS.txt 대조(압축 파일과 「압축을 푼 것」 모두) · 숫자 열의 빈칸→0 오염 검사
     + 영국 ONS 합성 스펙트럼 수준(견줄 만한 수준, 공식 등급 아님)과 우리 검증 등급을 나란히.
  2. 공표 교차표 대비 총변동거리(TVD, %p = ½ Σ|차| × 100). (A) 생성에 쓴 표 = 맞춤 확인(검증 아님) / (B) 생성에 안 쓴 표 = 다시 잼(모두 이미 연 표).
     k-marginal 요약: (A)·(B) × 1차·2차 × 업종 × 잼(기업 수 / 종사자·매출)마다 따로 평균. 업종 고정은 차원으로 세지 않음.
  3. 건강 지표: 성별 두 열 불일치율, 소상공인 나이 × 업력 R1, 매출 50억 원 초과 & 업력 1년 이하, 번호 조인.
  4. 관계 대장 JSON(--ledger)과 실제 열 목록 대조.
  4.6판 추가 비교(모두 (A) 생성에 쓴 표 = 맞춤 확인, k-marginal 평균에는 넣지 않음 — 4.5판 요약과 그대로 견주도록):
     A02r 업종 미상 복원 열의 시도 × 중분류 / S 실태조사 일곱 열 + 설비투자 · 경기전망 / P 소상공인 일곱 열 /
     N 소득수준(국민연금 칸 집계) / K 자본금(광업제조업조사) / A18b 내연차 부품 노출 + 건강 지표의 채용 합계 · 입지계수 다시 계산 · 소득 순위 상관.
     비율(%) 표가 대부분이라 묶음(규모 · 업종 · 시도 · 종사자 구간)별 조건부 거리를 가상 기업 수로 가중 평균한 값을 씁니다.

비교 목록 · (A)/(B) 분류 · 구간 합치기 · 대상 범위는 실제 숫자를 보기 전에 이 파일에 고정했습니다(통과·실패 기준은 두지 않음).

실행
  python src/scorecard.py --selftest
  python src/scorecard.py --data data --raw src/kosis_raw --raw src/datagokr [--ledger <관계 대장 JSON>] --out <결과 폴더>
"""
import argparse, csv, gzip, hashlib, io, json, os, shutil, sys, tempfile
from collections import Counter, defaultdict

VERSION = "4.6판"

# ---------- 공통 이름 ----------
MICRO, SMALL, MID, OUT = "소상공인", "소기업(소상공인 제외)", "중기업", "중소기업 외"
SMALL_ALL, MID_UP = "소기업(합침)", "중기업 이상(합침)"
S3 = ["소상공인", "소상공인제외", "중기업"]          # 중소기업 세 규모(표의 묶음 이름)
BIG = (OUT, MID_UP)                                   # 공개판에서 종사자·매출·업력을 비운 묶음
AGE = ["1년 이하", "1년초과~3년 이하", "3년초과~5년 이하", "5년초과~7년 이하", "7년초과~10년 이하",
       "10년초과~15년 이하", "15년초과~20년 이하", "20년초과~25년 이하", "25년초과~30년 이하",
       "30년초과~40년 이하", "40년 초과"]
EMP = ["1인", "2~4인", "5~9인", "10~19인", "20~29인", "30~49인", "50~99인", "100~199인", "200~299인", "300~499인", "500인 이상"]
SALES = ["5천만원 이하", "5천만원~1억원", "1억원~5억원", "5억원~10억원", "10억원~50억원",
         "50억원~100억원", "100억원~500억원", "500억원 초과"]
SIDO = {"11": "서울", "21": "부산", "22": "대구", "23": "인천", "24": "광주", "25": "대전", "26": "울산", "29": "세종",
        "31": "경기", "32": "강원", "33": "충북", "34": "충남", "35": "전북", "36": "전남", "37": "경북", "38": "경남", "39": "제주"}
# 기업생멸행정통계(DT_6BD1130·1131)와 견줄 공통 구간(4-1·4-2와 같은 합치기)
EMP_BD = {"1인": "1인", "2~4인": "2~4인", "5~9인": "5~9인", "10~19인": "10~49인", "20~29인": "10~49인", "30~49인": "10~49인",
          "50~99인": "50~99인", "100~199인": "100~199인", "200~299인": "200~299인", "300~499인": "300인 이상", "500인 이상": "300인 이상"}
EMP_BD_CODE = {"1": "1인", "2": "2~4인", "3": "5~9인", "4": "10~49인", "5": "50~99인", "6": "100~199인", "7": "100~199인",
               "8": "200~299인", "9": "200~299인", "10": "300인 이상"}
SAL_BD = {"5천만원 이하": "5천만 미만", "5천만원~1억원": "5천만~1억", "1억원~5억원": "1억~10억", "5억원~10억원": "1억~10억",
          "10억원~50억원": "10억~100억", "50억원~100억원": "10억~100억", "100억원~500억원": "100억 이상", "500억원 초과": "100억 이상"}
SAL_BD_CODE = {"1": "5천만 미만", "2": "5천만~1억", "3": "1억~10억", "4": "10억~100억", "5": "100억 이상", "6": "100억 이상"}
# 기본통계 A001 계열 규모 칸 이름 → 표 묶음
A001_SIZE = {"전체기업": "전체", "소상공인": "소상공인", "소상공인 제외": "소상공인제외", "중기업": "중기업", "중소기업": "중소기업",
             "중소기업 외": "중소기업외", "소기업": "소기업"}
HEAD_NAME = {"중소기업": "중소기업", "소상공인": "소상공인", "소기업(소상공인 제외)": "소상공인제외", "소기업소계": "소기업", "중기업": "중기업"}
# 업력 표(A007·B007·C007) 코드 — A007에서 읽은 배열(B007·C007도 같은 꼴, 구조가 다르면 멈춤)
AGE_CODES = {"중소기업": ("T012", "중소기업", ["T0%d" % n for n in range(13, 24)]),
             "소상공인": ("T0211", "소상공인", ["T0222", "T0233"] + ["T0%d" % n for n in range(24, 33)]),
             "소상공인제외": ("T033", "소기업(소상공인 제외)", ["T0%d" % n for n in range(34, 45)]),
             "중기업": ("T057", "중기업", ["T0%d" % n for n in range(58, 69)])}
# 대표자 연령(실험 열 라벨 → 기본통계 A005 라벨). 「연령 미상」 칸은 빼고 다시 나눔
AGE_REP = {"30세 미만": "30대 미만", "30대": "30대", "40대": "40대", "50대": "50대", "60세 이상": "60대 이상"}
# 10-4절 R1(persona_check.py 22~23·39줄을 그대로 옮김): 신규창업인데 업력 아래 끝 > 대표자 나이대 위 끝 − 18
AGE_TOP = {"30세 미만": 29, "30대": 39, "40대": 49, "50대": 59}
FIRM_LO = dict(zip(AGE, [0, 1, 3, 5, 7, 10, 15, 20, 25, 30, 40]))
# 수위탁 표(DT_G26019) 업종 줄 이름 → 중분류(코드 a14~a37, 담배 줄 없음)
G19_KW = [("식료품", "10"), ("음료", "11"), ("섬유", "13"), ("의복", "14"), ("가죽", "15"), ("목재", "16"), ("펄프", "17"),
          ("인쇄", "18"), ("코크스", "19"), ("화학", "20"), ("의약", "21"), ("고무", "22"), ("비금속", "23"), ("1차금속", "24"),
          ("금속가공", "25"), ("전자", "26"), ("의료정밀", "27"), ("전기장비", "28"), ("기타기계", "29"), ("자동차", "30"),
          ("기타운송", "31"), ("가구", "32"), ("기타제품", "33"), ("산업용기계", "34")]

SECTORS = {
    "C": {"이름": "제조업", "main": "synthetic_firms_kr_mfg_2024_v2.csv.gz", "exp": "synthetic_firms_kr_mfg_2024_v2_experimental.csv.gz",
          "one": "synthetic_firms_kr_mfg_2024_v4_oneperson_experimental.csv.gz",
          "scn": "synthetic_firms_kr_mfg_2024_v4_scenario_exposure_experimental.csv.gz",
          "ind_rec": "synthetic_firms_kr_mfg_2024_v4_industry_recovery_experimental.csv.gz",
          "ind": "151427C", "a001": "IM_C", "micro": 10, "bd": "BD_", "sfx": "", "one_row": "A0302"},
    "M": {"이름": "전문·과학·기술 서비스업", "main": "synthetic_firms_kr_scitech_2024_v4.csv.gz",
          "exp": "synthetic_firms_kr_scitech_2024_v4_experimental.csv.gz",
          "one": "synthetic_firms_kr_scitech_2024_v4_oneperson_experimental.csv.gz", "scn": None, "ind_rec": None,
          "ind": "151427M", "a001": "IM_M", "micro": 5, "bd": "BD_M_", "sfx": "_M", "one_row": "A0306"},
}
SUBSETS = {   # 본판의 부분집합이어야 하는 파일(번호 열)
    "synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv": "C",
    "persona_examples_by_industry_240.csv": "C", "persona_narratives_v2_1030.csv": "C", "sample_300_v2.csv": "C",
    "persona_examples_scitech_40.csv": "M",
}
# 영국 ONS 합성 스펙트럼 — UK ONS, Methodology Working Paper Series No. 16: Synthetic Data Pilot. 2026-12-09 웹 원문과 대조한 이름·뜻
ONS_SOURCE = "UK Office for National Statistics(ONS), Methodology Working Paper Series No. 16: Synthetic Data Pilot"
ONS_LEVELS = {1: "구조(Structural, 순수 합성) — 메타데이터(열 이름·자료형·파일 형식)만 일치. 분석 가치 없음, 노출 위험 0",
              2: "유효(Valid, 순수 합성) — 허용 범위·기본 논리 제약(예: 나이 0~100) 충족. 원본 통계 분포와는 무관",
              3: "일변량 그럴듯함(Univariate Plausible, 합성 보강) — 개별 변수의 주변분포·결측 빈도를 재현, 변수 사이 관계는 보존하지 않음",
              4: "다변량 그럴듯함(Multivariate Plausible, 합성 보강) — 상위 집계·거친 수준에서 다변량 관계를 대략 보존",
              5: "다변량 상세(Multivariate Detailed, 합성 보강) — 세부 교차표·미시 결합분포를 정밀하게 보존",
              6: "복제(Replica, 합성 보강) — 이상치·세부 구조까지 원본에 거의 근접(노출 위험 최고)"}
# 파일별 수준(손으로 매김. 규칙: 대장에서 칸 안 독립 배정인 열은 일변량(3)까지, 공표 근거로 엮은 짝만 4쪽, 가정값은 2) · 우리 검증 등급
FILE_GRADES = {
    "synthetic_firms_kr_mfg_2024_v2.csv.gz": (3, "3(엮은 짝 일부만 4쪽)",
        "시도 × 중분류 × 규모 기업 수와 칸 합계를 공표 교차표에 칸 단위로 맞춤(뼈대). 종사자↔매출, 조직형태↔매출, 성별↔종사자 규모·조직형태만 엮었고 나머지 열은 칸 안 독립 → 다변량 관계 보존(4)이라 할 근거 부족",
        "열마다 다름: 뼈대 자기검사, 종사자·매출 규모 분포 대조(공개 뒤 넓혀 잼), 조직형태 사전 검증(미달 포함), 대표자성별_기본통계 사전 검증 + 다시 잼, 실태조사 7열 검증 없음"),
    "synthetic_firms_kr_scitech_2024_v4.csv.gz": (3, "3(엮은 짝 일부만 4쪽)", "제조업 본판과 같은 방법",
        "시도별 규모 분포 경계 통과(종사자 14곳·매출 13곳, 씨앗 하나는 11곳) + 제조업과 같은 열별 등급"),
    "synthetic_firms_kr_mfg_2024_v2_experimental.csv.gz": (3, "3",
        "대표자 연령대·소상공인 일곱 열은 칸 분포에 맞춘 독립 배정(승계여부만 향후계획에 딸림, 나이 × 업력은 제약), 소득수준만 칸 안 1인당 매출과 엮음",
        "검증 없음(대표자 연령대·일곱 열) / 소득수준 사전 검증 통과(업종 순위 0.805)"),
    "synthetic_firms_kr_scitech_2024_v4_experimental.csv.gz": (3, "3", "제조업 실험 열과 같음(소득수준은 모두 빈칸)", "검증 없음"),
    "synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv": (3, "3(관계는 쓰지 말 것)",
        "업종 × 종사자 구간 칸 몫 맞춤 + 칸 안 매출 순위로 약하게 엮음. 300명 이상 칸은 큰 기업 몫이 섞여 칸 몫도 어긋남",
        "작업 판 사전 검증 통과 → 공개 본판 다시 잼 통과 못 함(8/15)"),
    "synthetic_firms_kr_mfg_2024_v4_oneperson_experimental.csv.gz": (3, "3(대상은 근사)",
        "업종 대분류 줄 분포에서 기업마다 따로 뽑음(R10 제약 하나), 다른 열과 무관", "검증 없음(자기검사만)"),
    "synthetic_firms_kr_scitech_2024_v4_oneperson_experimental.csv.gz": (3, "3(대상은 근사)", "제조업 1인 창조 열과 같음", "검증 없음(자기검사만)"),
    "synthetic_firms_kr_mfg_2024_v4_scenario_exposure_experimental.csv.gz": (2, "2~3(입지계수는 해당 없음)",
        "수급기업 몫·신품 부품 몫은 칸 분포 맞춤(3), 1순위 대기업 몫(전 업종 같은 값)·내연 47%는 가정(2), 입지계수는 공표표 계산값(합성 아님)",
        "칸 분포 맞춤 · 검증 없음(가정) · 공표표 계산"),
    "synthetic_firms_kr_mfg_2024_v4_industry_recovery_experimental.csv.gz": (3, "3(시도 × 중분류 기업 수 공표 합계 맞춤, 칸 안 배정은 실험)",
        "업종 미상 줄 가운데 시도 × 중분류 전체기업이 공표된 칸의 기업 수 합계만 맞춤. 어느 기업이 어느 업종으로 가는지는 크기 순위 + 잡음(실험), 다른 열과의 관계는 보존하지 않음",
        "시도 × 중분류 전체기업 공표 57개 칸 17,804곳 합계 맞춤(자기검사) · 비밀 칸 3,752곳 미상 유지"),
    "persona_narratives_v2_1030.csv": (None, "해당 행과 같음(글로 옮김)", "본판·실험 열 값을 문장 틀로 옮긴 글. 새 분포를 만들지 않음",
        "통계 검증 아님(서술 잣대 N1·N2·N3·N6 검사)"),
    "persona_examples_by_industry_240.csv": (3, "3(본판 행 + 글)", "본판 행을 고른 것 + 문장 틀 서술", "본판과 같음 + 서술 잣대"),
    "persona_examples_scitech_40.csv": (3, "3(본판 행 + 글)", "M 본판 행을 고른 것 + 문장 틀 서술", "본판과 같음 + 서술 잣대"),
    "persona_examples_ceo_280.csv": (2, "2",
        "다른 합성 인물 자료(Nemotron-Personas-Korea)에서 성별·나이대·시도만 맞춰 옮긴 사람 속성. 기업 열과의 관계는 그 셋뿐(서술 6곳만 사람이 읽어 맞춤)",
        "검증 없음(한 사람이 읽은 판정 6곳)"),
    "sample_300_v2.csv": (3, "3(본판 행)", "제조업 본판 300줄 그대로", "본판과 같음"),
}
NUMERIC = {   # 열: (0이면 오염으로 볼지, 설명)
    "종사자수": (True, "값이 있으면 1 이상이어야 함"),
    "매출액_백만원": (False, "0은 1백만 원 미만 반올림일 수 있어 개수만 보고"),
    "채용계획인원_기대값": (False, "기대값(소수). 0 개수만 보고"),
    "시도업종입지계수_실험": (True, "비밀 칸은 빈칸이어야 하고 0으로 반올림된 값이 없어야 함(15-1)"),
}

# ---------- 4.6판 추가 비교의 표 대응(각 열을 만든 코드의 표 읽기를 그대로 옮김) ----------
REC_FILLED = "공표합계복원"
# 실태조사 열(make_firms4.py의 EXTRA): (열, 표, [(답, 항목 코드의 끝)]). 설비투자는 「함」 = 설비투자 업체수 ÷ 업체수
SME_COLS = [("설비투자_2024", "SME_설비투자유무", None),
            ("연구개발_2024", "SME_연구개발유무", [("함", "142T2514"), ("안 함", "T002")]),
            ("수출_2024", "SME_수출여부", [("내수", "a2"), ("직접수출", "a3"), ("간접수출", "a4"), ("직접·간접 병행", "a5")]),
            ("사업전환_최근3년", "SME_사업전환", [("완료", "a2"), ("진행 중", "a3"), ("계획 마련 중", "a4"), ("계획 없으나 의사 있음", "a5"), ("계획 없음", "a6")]),
            ("ESG경영_2024", "SME_ESG", [("적극 도입", "a2"), ("일부 도입", "a3"), ("알지만 미도입", "a4"), ("과거 도입 현재 미추진", "a5"), ("모름", "a6")]),
            ("주사업장보유_2024", "SME_사업장보유", [("자가", "142T2513"), ("임차", "142T2514"), ("자가·임차 병행", "142T2517")]),
            ("대표자연령대_2024", "SME_경영자연령", [("30세 미만", "b1"), ("30대", "b2"), ("40대", "b3"), ("50대", "b4"), ("60대", "b5"), ("70세 이상", "b6")]),
            ("대표자성별_2024", "SME_경영자성별", [("남", "1"), ("여", "2")])]
_SME_IND_C = ["10", "11", "13", "14", "15", "16", "17", "18", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34"]
SME_ROWS = {"C": ({c: "a%d" % (14 + i) for i, c in enumerate(_SME_IND_C)}, ("a12", "a13"), "a11"),   # (업종 줄, (소기업, 중기업) 줄, 업종 계 줄)
            "M": ({"70": "a80", "71": "a81", "72": "a82", "73": "a83"}, ("a78", "a79"), "a77")}
SBHI_ANS = ["매우나쁨", "다소나쁨", "동일", "다소좋음", "매우좋음"]
SBHI_ROWS = {"C": ({c: "15340a.b4%02d" % (i + 1) for i, c in enumerate(x for x in _SME_IND_C if x != "19")}, ("15340a.b31", "15340a.b32")),
             "M": (dict.fromkeys(("70", "71", "72", "73"), "15340a.c3206"), ("15340a.c11", "15340a.c12"))}
SME_SIZE_OF = {SMALL: "소기업", MID: "중기업"}                                       # 실태조사 열의 대상
SBHI_SIZE_OF = {MICRO: "소기업", SMALL: "소기업", SMALL_ALL: "소기업", MID: "중기업"}  # 경기전망 열의 대상(매출 5억 원 초과)
# 소상공인 일곱 열(make_firms10.py의 COLS·GROUPS): 시도별 표는 업종 계까지, 업종별 표는 전국만
SC_COLS = [("사업장운영장소", "SC_0103", ["사무실 상가 공장 등", "가구 내(간판 있음)", "가구 내(간판 없음)"]),
           ("창업형태", "SC_0107", ["신규창업", "인수창업", "가업승계"]),
           ("창업동기", "SC_0112", ["임금근로자로 취업이 어려워서", "자신만의 사업을 직접 경영하고 싶어서", "수입이 더 많을 것 같아서", "기타"]),
           ("사업장점유형태", "SC_0130", ["소유", "임차"]),
           ("전자상거래실적", "SC_0145", ["예", "아니오"]),
           ("향후운영계획", "SC_0154", ["계속운영", "사업전환", "폐업 후 임금근로자 희망", "폐업 및 은퇴"]),
           ("승계여부", "SC_0155", ["예", "아니오"])]
SC_GROUPS = {"C": ["10", "13", "14", "15", "16", "17", "20", "22", "23", "24", "25", "26", "27", "28", "29", "30", "32", "33"],
             "M": ["71", "72", "73"]}
# 소득수준(make_firms15.py): 국민연금 칸 집계의 세 구간과 규모 다섯 칸, 광업제조업조사 급여 구간
NPS_TABLE, NPS_CATS = "국민연금_칸비율_2024-12", ("낮은 편", "가운데", "높은 편")
NPS_BAND_OF = {"5~9인": "5~9", "10~19인": "10~49", "20~29인": "10~49", "30~49인": "10~49", "50~99인": "50~299", "100~199인": "50~299",
               "200~299인": "50~299", "300~499인": "300+", "500인 이상": "300+"}
MM_BAND = {"10-19": "10~49", "20-49": "10~49", "50-99": "50~299", "100-199": "50~299", "200-299": "50~299"}
# 자본금(make_firms23.py): 회사법인(C2 = 1) · 자본금 8구간(C3) · 종사자 구간(C4)
CAP_FILE = "synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv"
CAP_NM = {"1": "1억 미만", "2": "1~2억", "3": "2~5억", "4": "5~10억", "5": "10~50억", "6": "50~100억", "7": "100~500억", "8": "500억 이상"}
CAP_EMP = [(19, "2"), (49, "3"), (99, "4"), (199, "5"), (299, "6"), (499, "7"), (999, "8"), (10 ** 9, "9")]
# 시나리오(step59_exposure.py): 자동차(C30) 소분류 네 개, 종사자 구간, 시도 코드
SCN_SUBS = ("C301", "C302", "C303", "C304")
SCN_BANDS = ((10, 19, "2"), (20, 49, "3"), (50, 99, "4"), (100, 199, "5"), (200, 299, "6"), (300, 499, "7"), (500, 999, "8"), (1000, 10 ** 9, "9"))


# ---------- 기본 계산 ----------
def tvd(p, q):
    """두 분포(값 합이 1이 아니어도 됨, 키 합집합)의 총변동거리 %p"""
    sp, sq = float(sum(p.values())), float(sum(q.values()))
    if sp <= 0 or sq <= 0:
        return None
    keys = set(p) | set(q)
    return 50.0 * sum(abs(p.get(k, 0) / sp - q.get(k, 0) / sq) for k in keys)


def r1(start_type, rep_age, firm_age):
    top = AGE_TOP.get(rep_age)
    return start_type == "신규창업" and top is not None and firm_age in FIRM_LO and FIRM_LO[firm_age] > top - 18


def size3(gy, emp, micro):
    if gy == SMALL_ALL:
        return None if emp is None else ("소상공인" if emp < micro else "소상공인제외")
    return {MICRO: "소상공인", SMALL: "소상공인제외", MID: "중기업", OUT: "중소기업외"}.get(gy)


def vnum(x):
    """4.6판 추가 비교용 — 생성 코드와 같은 읽기(숫자가 아니면 None: 「X」「-」 포함)"""
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def spearman(a, b):
    """make_firms15.py와 같은 순위 상관(같은 값은 평균 순위)"""
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r, i = [0.0] * len(v), 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rank(a), rank(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    num_ = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num_ / den if den else 0.0


def lq(e_rj, e_r, e_j, e):
    """step59_exposure.py와 같은 입지계수(소수 셋째 자리)"""
    return None if None in (e_rj, e_r, e_j) or not (e_r and e_j and e) else round((e_rj / e_r) / (e_j / e), 3)


def nps_band(emp_raw, emp_band):
    """make_firms15.py firm_band: 종사자수(없으면 종사자 구간) → 3~4 / 5~9 / 10~49 / 50~299 / 300+"""
    if emp_raw:
        n = int(emp_raw)
        return None if n < 3 else "3~4" if n < 5 else "5~9" if n < 10 else "10~49" if n < 50 else "50~299" if n < 300 else "300+"
    return NPS_BAND_OF.get(emp_band)


def num(x):
    if x in ("", "-", None):
        return 0.0 if x == "-" else None
    if x == "*":
        return None
    return float(x)


def sha_file(path, gunzip=False):
    h = hashlib.sha256()
    op = gzip.open if gunzip else open
    with op(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def open_csv(path):
    if path.endswith(".gz"):
        return io.TextIOWrapper(gzip.open(path, "rb"), encoding="utf-8-sig", newline="")
    return open(path, encoding="utf-8-sig", newline="")


def read_rows(path):
    """→ (머리줄, 줄 반복자). 빈칸은 ''(읽는 쪽에서 None으로 바꿈)"""
    f = open_csv(path)
    rd = csv.reader(f)
    head = next(rd)
    return head, rd, f


class Raw:
    """kosis_raw 폴더 여럿에서 표 json을 찾음. 없으면 None"""
    def __init__(self, dirs):
        self.dirs, self.used = dirs, {}

    def load(self, name):
        for d in self.dirs:
            p = os.path.join(d, name + ".json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    rows = json.load(f)
                self.used[name] = {"경로": os.path.basename(d) + "/" + name + ".json", "SHA-256 앞 16자": sha_file(p)[:16]}
                return rows
        self.used[name] = "표 없음"
        return None


# ---------- 표 읽기 ----------
def code_key(c):
    c = c.split("_")[-1]
    c = "T045" if c == "T04" else c          # A005·B005의 「T04」(30대)는 T045 자리
    return int(c[1:]) if c[1:].isdigit() else 10 ** 9


def grouped(rows, ind):
    """머리 칸(묶음 이름 또는 「소계」) 아래 구간이 이어지는 기본통계 표 → [(머리코드, 머리이름, 머리값, [(구간이름, 값)])]"""
    rs = sorted([r for r in rows if r.get("C1") == ind], key=lambda r: code_key(r["C2"]))
    out = []
    for r in rs:
        nm = r["C2_NM"].strip()
        if nm in HEAD_NAME or nm == "소계":
            out.append([r["C2"].split("_")[-1], nm, num(r["DT"]), []])
        elif out:
            out[-1][3].append((nm, num(r["DT"])))
    return out


def map_heads(groups, totals):
    """머리 → 묶음 이름. 이름이 있으면 이름으로, 「소계」면 기업 수 합계가 같은 묶음(하나뿐이어야 함)으로"""
    m = {}
    for code, nm, val, _ in groups:
        if nm in HEAD_NAME:
            m[code] = HEAD_NAME[nm]
        else:
            hit = [k for k, v in totals.items() if v is not None and val is not None and abs(v - val) < 0.5]
            if len(hit) != 1:
                raise ValueError(f"소계 묶음을 정할 수 없음: {code} 후보 {hit}")
            m[code] = hit[0]
    return m


def age_table(rows, ind):
    d = {r["C2"]: (r["C2_NM"].strip(), r["DT"]) for r in rows if r.get("C1") == ind}
    out = {}
    for g, (head, hname, bins) in AGE_CODES.items():
        if head not in d or d[head][0] != hname or any(b not in d or d[b][0] != a for b, a in zip(bins, AGE)):
            raise ValueError(f"업력 표 구조가 다름: {g}")
        vs = [num(d[b][1]) for b in bins]
        out[g] = None if any(v is None for v in vs) else dict(zip(AGE, vs))
    return out


def a001_cells(rows, prefix):
    """A001·B001 꼴: (시도, 중분류 또는 'ALL', 규모) → 값(가린 칸 None)"""
    out = {}
    for r in rows:
        c1 = r.get("C1", "")
        if c1 == prefix:
            mid = "ALL"
        elif c1.startswith(prefix + "_"):
            mid = c1[len(prefix) + 1:]
        else:
            continue
        sz = A001_SIZE.get(r["C3_NM"].strip())
        if sz:
            out[(r["C2_NM"].strip(), mid, sz)] = num(r["DT"])
    return out


def region_size(rows, ind):
    """A011·B011 꼴: (시도, 규모) → 값"""
    return {(r["C2_NM"].strip(), A001_SIZE.get(r["C3_NM"].strip())): num(r["DT"]) for r in rows if r.get("C1") == ind}


def bd_table(rows, codemap):
    """기업생멸 시도별 표 → {(시도 또는 '전국', 공통 구간): 기업 수}(2024, 활동)"""
    out = Counter()
    for r in rows:
        if r.get("PRD_DE") != "2024" or r.get("ITM_ID") != "T01":
            continue
        b = codemap.get(r["C3"])
        if b is None:
            continue
        reg = "전국" if r["C1"] == "00" else SIDO.get(r["C1"])
        v = num(r["DT"])
        if reg and v is not None:
            out[(reg, b)] += v
    return out


# ---------- 공개 파일 읽기(한 번에 셈) ----------
def scan_main(path, micro):
    head, rd, f = read_rows(path)
    ix = {c: i for i, c in enumerate(head)}
    A = defaultdict(Counter)        # 이름 → Counter
    ids, ages, s3s, emps, mids, sals = [], [], [], [], [], []
    sidos, orgs, eraw, ebands = [], [], [], []      # 4.6판 추가 비교용
    sme_here = [c for c, _, _ in SME_COLS if c in ix]
    h = Counter()
    for row in rd:
        g = lambda c: row[ix[c]]
        gy, sido, mid = g("기업규모"), g("시도"), g("산업중분류")
        e = int(g("종사자수")) if g("종사자수") else None
        s = int(g("매출액_백만원")) if g("매출액_백만원") else None
        age, eb, sb, org = g("업력"), g("종사자규모"), g("매출액규모"), g("조직형태")
        s3 = size3(gy, e, micro)
        ids.append(g("번호")); ages.append(age); s3s.append(s3); emps.append(e or 0); mids.append(mid); sals.append(s or 0)
        sidos.append(sido); orgs.append(org); eraw.append(g("종사자수")); ebands.append(eb)
        if gy in SME_SIZE_OF:   # 4.6판: 실태조사 열(규모, 업종, 답)과 채용 계획
            A["채용 대상"][mid] += 1
            if "채용계획인원_기대값" in ix and g("채용계획인원_기대값"):
                A["채용 합"][mid] += float(g("채용계획인원_기대값"))
            for c in sme_here:
                if g(c):
                    A["S " + c][(SME_SIZE_OF[gy], mid, g(c))] += 1
        if "경기전망_2024" in ix and g("경기전망_2024") and gy in SBHI_SIZE_OF:
            A["S 경기전망_2024"][(SBHI_SIZE_OF[gy], mid, g("경기전망_2024"))] += 1
        A["시도"][sido] += 1
        A["시도×중분류"][(sido, mid)] += 1
        A["시도×중분류×규모"][(sido, mid, gy)] += 1
        A["규모2"]["중기업 이상" if gy in (MID, OUT, MID_UP) else "소기업"] += 1
        if s3 in S3:
            if age:
                A["업력 기업"][(s3, age)] += 1; A["업력 매출"][(s3, age)] += s; A["업력 종사자"][(s3, age)] += e
            if eb:
                A["종사자구간 기업"][(s3, eb)] += 1; A["종사자구간 종사자"][(s3, eb)] += e; A["종사자구간 매출"][(s3, eb)] += s
            if sb:
                A["매출구간 기업"][(s3, sb)] += 1; A["매출구간 종사자"][(s3, sb)] += e; A["매출구간 매출"][(s3, sb)] += s
            A["조직 매출"][(s3, org)] += s; A["조직 종사자"][(s3, org)] += e
        if s3 in S3 + ["중소기업외"]:
            A["조직 기업"][(s3, org)] += 1
        if eb:
            A["BD 종사자"][(sido, EMP_BD[eb])] += 1
        if sb:
            A["BD 매출"][(sido, SAL_BD[sb])] += 1
        gb, g24 = g("대표자성별_기본통계"), g("대표자성별_2024")
        if gb:
            A["성별 기업"][(sido, gb)] += 1
            if s3 in S3:
                A["성별 종사자"][(sido, gb)] += e
        if gb and g24:
            h["성별 둘 다"] += 1; h["성별 불일치"] += gb != g24.replace("성", "")
            h["기본통계 여"] += gb == "여"; h["2024 여"] += g24.startswith("여")
        h["라벨 기본통계 " + gb] += 1; h["라벨 2024 " + g24] += 1
        if s is not None and s > 5000 and age == AGE[0]:
            h["매출 50억 초과 & 업력 1년 이하"] += 1
        if gy in BIG:
            h["큰 기업 줄"] += 1
            h["큰 기업 줄인데 종사자·매출·업력에 값"] += bool(g("종사자수") or g("매출액_백만원") or age)
    f.close()
    return A, h, {"번호": ids, "업력": ages, "s3": s3s, "종사자": emps, "중분류": mids, "매출": sals,
                  "시도": sidos, "조직형태": orgs, "종사자수": eraw, "종사자규모": ebands}


def scan_side(path, ids, cols):
    """번호로 본판과 잇는 옆 파일 → (같은 차례인가, {열: 본판 차례로 맞춘 값 목록}, 빠짐·남음 수)"""
    head, rd, f = read_rows(path)
    ix = {c: i for i, c in enumerate(head)}
    got_ids, vals = [], {c: [] for c in cols}
    for row in rd:
        got_ids.append(row[ix["번호"]])
        for c in cols:
            vals[c].append(row[ix[c]])
    f.close()
    same_order = got_ids == ids
    if not same_order:
        pos = {k: i for i, k in enumerate(got_ids)}
        vals = {c: [vals[c][pos[k]] if k in pos else "" for k in ids] for c in cols}
    sid, sg = set(ids), set(got_ids)
    return same_order, vals, {"빠짐(본판에만)": len(sid - sg), "남음(옆 파일에만)": len(sg - sid), "줄 수": len(got_ids),
                              "번호 겹침": len(got_ids) - len(sg)}


# ---------- 무결성 ----------
def parse_sums(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line.strip():
                continue
            h, rest = line.split(None, 1)
            rest = rest.lstrip("*").strip()
            unz = rest.endswith("(압축을 푼 것)")
            name = rest.replace("(압축을 푼 것)", "").strip()
            out[(name, unz)] = h.lower()
    return out


def integrity(data_dir):
    sums = parse_sums(os.path.join(data_dir, "SHA256SUMS.txt"))
    files = sorted(fn for fn in os.listdir(data_dir) if fn != "SHA256SUMS.txt" and (fn.endswith(".csv") or fn.endswith(".csv.gz")))
    res, sum_rows = [], []
    for (name, unz), want in sorted(sums.items()):
        p = os.path.join(data_dir, name + ".gz" if unz else name)
        if not os.path.exists(p):
            sum_rows.append({"줄": name + (" (압축을 푼 것)" if unz else ""), "결과": "파일 없음"})
            continue
        got = sha_file(p, gunzip=unz)
        sum_rows.append({"줄": name + (" (압축을 푼 것)" if unz else ""), "결과": "일치" if got == want else "불일치",
                         "SHA-256 앞 16자": got[:16]})
    listed = {n for (n, u) in sums if not u}
    for fn in files:
        p = os.path.join(data_dir, fn)
        head, rd, f = read_rows(p)
        n, blanks, colblank, zero, bad, nonnum = 0, 0, Counter(), Counter(), Counter(), Counter()
        ix = {c: i for i, c in enumerate(head)}
        for row in rd:
            n += 1
            if len(row) != len(head):
                bad["열 수 다른 줄"] += 1
            for c, i in ix.items():
                v = row[i] if i < len(row) else ""
                if v == "":
                    blanks += 1; colblank[c] += 1
                elif c in NUMERIC:
                    try:
                        x = float(v)
                    except ValueError:
                        nonnum[c] += 1; continue
                    if x == 0:
                        zero[c] += 1
            if "기업규모" in ix and row[ix["기업규모"]] in BIG:
                for c in ("종사자수", "매출액_백만원", "업력"):
                    if c in ix and row[ix[c]] != "":
                        bad[f"큰 기업 줄 {c}에 값"] += 1
        f.close()
        cells = n * len(head)
        contam = {c: zero[c] for c in NUMERIC if NUMERIC[c][0] and zero[c]}
        ons = FILE_GRADES.get(fn, (None, "미분류", "", ""))
        res.append({"파일": fn, "목록에 있음": fn in listed, "줄 수": n, "열 수": len(head), "빈칸 수": blanks,
                    "빈칸 비율 %": round(100 * blanks / cells, 2) if cells else None,
                    "열별 빈칸": {c: colblank[c] for c in head if colblank[c]},
                    "숫자 열 0 개수": {c: zero[c] for c in head if c in NUMERIC},
                    "숫자 아닌 값": dict(nonnum), "꼴 오류": dict(bad), "빈칸→0 오염 의심": contam,
                    "ONS 수준(견줄 만한)": ons[1], "ONS 근거": ons[2], "우리 검증 등급": ons[3]})
    return res, sum_rows, sorted(set(files) - listed)


# ---------- 비교(TVD) ----------
def full_groups(gr, code2g, want):
    """머리별 구간이 모두 숫자인 묶음만 {(묶음, 구간): 값}. 가린 칸(*)이 하나라도 있는 묶음은 통째로 뺌"""
    q = Counter()
    for code, n, _, bins in gr:
        g = code2g.get(code)
        if g in want and bins and all(v is not None for _, v in bins):
            for b, v in bins:
                q[(g, b)] += v
    return q


def comp(cid, table, group, dims, measure, scope, p, q, note="", in_avg=True, detail=None):
    detail = dict(detail or {})
    if p is not None and q is not None and dims >= 2 and q and all(isinstance(k, tuple) for k in q):
        # 표가 가린(그래서 표 쪽에 없는) 첫 칸 묶음은 공개판 쪽에서도 뺌(한쪽에만 있으면 거리가 부풀므로)
        keep = {k[0] for k in q}
        drop = sorted({k[0] for k in p if isinstance(k, tuple)} - keep)
        if drop:
            p = {k: v for k, v in p.items() if k[0] in keep}
            detail["표가 가려 양쪽에서 뺀 묶음"] = drop
    d = tvd(p, q) if p is not None and q is not None else None
    return {"id": cid, "표": table, "구분": group, "차원": dims, "잼": measure, "대상": scope,
            "거리 %p": None if d is None else round(d, 2), "평균에 넣음": in_avg and d is not None,
            "주": note, "세부": detail or {}}


def cond(pub, tab, groups):
    """묶음별 조건부 거리 {묶음: %p}"""
    out = {}
    for g in groups:
        p = {k[1]: v for k, v in pub.items() if k[0] == g}
        q = {k[1]: v for k, v in tab.items() if k[0] == g}
        d = tvd(p, q)
        out[g] = None if d is None else round(d, 2)
    return out


def marg(c, i=1):
    out = Counter()
    for k, v in c.items():
        out[k[i]] += v
    return out


def comparisons(sec, cf, raw, A, sides):
    """한 업종의 비교 목록(고정). 반환: 비교 dict 목록"""
    out, ind, nm = [], cf["ind"], cf["이름"]
    G = lambda name: raw.load(name)
    a001 = G("BR11_A001")
    cells = a001_cells(a001, cf["a001"]) if a001 else {}
    nat = {sz: cells.get(("전국", "ALL", sz)) for sz in A001_SIZE.values()}
    regs = sorted(SIDO.values())
    # ---- (A) A001 뼈대 ----
    if a001:
        q = {r: cells.get((r, "ALL", "전체")) or 0 for r in regs}
        out.append(comp(f"{sec}-A01", "DT_BR11_A001", "A", 1, "기업 수", "전체(큰 기업 포함)", A["시도"], q, "시도별 기업 수"))
        mids = sorted({k[1] for k in cells if k[1] != "ALL"})
        pub, q = sido_mid(cells, regs, A["시도×중분류"])
        out.append(comp(f"{sec}-A02", "DT_BR11_A001", "A", 2, "기업 수", "전체 — 가린 중분류와 업종 「미상」은 시도마다 한 칸(가림·미상)",
                        pub, q, "시도 × 중분류. 표가 가린 칸은 공개판에서도 같은 칸으로 모음"))
        sz4 = {MICRO: "소상공인", SMALL: "소상공인제외", MID: "중기업", OUT: "중소기업외"}
        q, pub = Counter(), Counter()
        for r in regs:
            tot = cells.get((r, "ALL", "전체")) or 0
            acc = 0
            for m in mids:
                for s in sz4.values():
                    v = cells.get((r, m, s))
                    if v is not None:
                        q[(r, m, s)] = v; acc += v
            q[(r, "나머지", "")] = tot - acc
        for (r, m, gy), v in A["시도×중분류×규모"].items():
            k = (r, m, sz4.get(gy))
            pub[k if k in q else (r, "나머지", "")] += v
        out.append(comp(f"{sec}-A03", "DT_BR11_A001", "A", 3, "기업 수",
                        "전체 — 표가 가린 칸·합친 규모(소기업(합침)·중기업 이상(합침))·업종 미상은 시도마다 「나머지」 한 칸",
                        pub, q, "시도 × 중분류 × 규모(생성 뼈대 그 자체). 3차라 평균에 안 넣음", in_avg=False))
        q = {"소기업": nat.get("소기업") or 0, "중기업 이상": (nat.get("중기업") or 0) + (nat.get("중소기업외") or 0)}
        out.append(comp(f"{sec}-A04", "DT_BR11_A001", "A", 1, "기업 수", "전체 — 소기업(합침)은 소기업, 중기업 이상(합침)은 중기업 이상으로(정확히 대응)",
                        A["규모2"], q, "규모 2구분"))
    # 규모 합계(소계 머리 찾기용)
    totals = {k: v for k, v in nat.items() if v is not None}
    # ---- (A) 업력 A007 ----
    t = G("BR11_A007")
    if t:
        T = age_table(t, ind)
        q = {(g, a): v for g in S3 if T[g] for a, v in T[g].items()}
        out.append(comp(f"{sec}-A05", "DT_BR11_A007", "A", 1, "기업 수", "중소기업(규모를 아는 줄, 업력 있음)", marg(A["업력 기업"]),
                        T["중소기업"], "업력별 기업 수"))
        out.append(comp(f"{sec}-A06", "DT_BR11_A007", "A", 2, "기업 수", "중소기업 세 규모", A["업력 기업"], q, "규모 × 업력",
                        detail={"규모별 조건부 %p": cond(A["업력 기업"], q, S3)}))
    # ---- (A)/(B) 종사자 구간 A003·B003·C003 ----
    for tb, group, measure, key, cid in (("BR11_A003", "A", "기업 수", "종사자구간 기업", "A07"),
                                         ("BR11_B003", "A", "종사자", "종사자구간 종사자", "A08"),
                                         ("BR11_C003", "B", "매출", "종사자구간 매출", "B01")):
        t = G(tb)
        if not t:
            continue
        gr = grouped(t, ind)
        heads = map_heads(gr, totals)
        q = full_groups(gr, heads, S3)
        tot = {b: v for code, n, _, bins in gr if heads.get(code) == "중소기업" for b, v in bins if v is not None}
        note = {"A": "생성에 씀(구간 모양·구간 평균)", "B": "생성에 안 씀(4-3에서 견줌, 다시 잼)"}[group]
        out.append(comp(f"{sec}-{cid}a", "DT_" + tb, group, 1, measure, "중소기업", marg(A[key]), tot, "종사자 규모 구간별 " + measure + ". " + note))
        out.append(comp(f"{sec}-{cid}b", "DT_" + tb, group, 2, measure, "중소기업 세 규모", A[key], q, "규모 × 종사자 구간. " + note,
                        detail={"규모별 조건부 %p": cond(A[key], q, S3)}))
    # ---- (A) 매출 구간 A004·B004·C004 ----
    t4 = G("BR11_A004")
    if t4:
        gr4 = grouped(t4, ind)
        heads4 = map_heads(gr4, totals)
        for tb, measure, key, cid in (("BR11_A004", "기업 수", "매출구간 기업", "A09"), ("BR11_B004", "종사자", "매출구간 종사자", "A10"),
                                      ("BR11_C004", "매출", "매출구간 매출", "A11")):
            t = t4 if tb == "BR11_A004" else G(tb)
            if not t:
                continue
            gr = grouped(t, ind)
            q = full_groups(gr, heads4, S3)
            tot = {b: v for code, n, _, bins in gr if heads4.get(code) == "중소기업" for b, v in bins if v is not None}
            out.append(comp(f"{sec}-{cid}a", "DT_" + tb, "A", 1, measure, "중소기업", marg(A[key]), tot, "매출 규모 구간별 " + measure + ". 생성에 씀"))
            out.append(comp(f"{sec}-{cid}b", "DT_" + tb, "A", 2, measure, "중소기업 세 규모", A[key], q, "규모 × 매출 구간. 생성에 씀",
                            detail={"규모별 조건부 %p": cond(A[key], q, S3)}))
    # ---- (A)/(B) 조직형태 A002·C002·B002 ----
    t2 = G("BR11_A002")
    if t2:
        rs = [r for r in t2 if r.get("C1") == ind]
        gr2 = grouped(rs, ind)
        heads2 = map_heads(gr2, totals)
        q = full_groups(gr2, heads2, S3 + ["중소기업외"])
        out.append(comp(f"{sec}-A12", "DT_BR11_A002", "A", 2, "기업 수", "중소기업 세 규모 + 중소기업 외(중기업 이상(합침) 줄 뺌)",
                        A["조직 기업"], q, "규모 × 조직형태. 생성에 씀(칸 법인 수)", detail={"규모별 조건부 %p": cond(A["조직 기업"], q, S3 + ["중소기업외"])}))
        code2 = {c: heads2[c] for c, _, _, _ in gr2}
        for tb, group, measure, key, cid, note in (("BR11_C002", "A", "매출", "조직 매출", "A13", "생성에 씀(법인 매출 비중 맞춤 w)"),
                                                   ("BR11_B002", "B", "종사자", "조직 종사자", "B02", "생성에 안 씀(10-1 V1, 다시 잼)")):
            t = G(tb + cf["sfx"])
            if not t:
                out.append(comp(f"{sec}-{cid}", "DT_" + tb, group, 2, measure, "—", None, None, "표 없음", in_avg=False))
                continue
            gr = grouped([r for r in t if r.get("C1") == ind], ind)
            q = full_groups(gr, code2, S3)
            out.append(comp(f"{sec}-{cid}", "DT_" + tb, group, 2, measure, "중소기업 세 규모(큰 기업은 공개판에 값 없음)", A[key], q,
                            "규모 × 조직형태 " + measure + " 몫. " + note, detail={"규모별 조건부 %p": cond(A[key], q, S3)}))
    # ---- (B) 업력별 매출·종사자 C007·B007 ----
    for tb, measure, key, cid in (("BR11_C007", "매출", "업력 매출", "B03"), ("BR11_B007", "종사자", "업력 종사자", "B04")):
        t = G(tb)
        if not t:
            out.append(comp(f"{sec}-{cid}a", "DT_" + tb, "B", 1, measure, "—", None, None, "표 없음", in_avg=False))
            continue
        T = age_table(t, ind)
        q = {(g, a): v for g in S3 if T[g] for a, v in T[g].items()}
        foot = ("2판 생성에는 안 씀. 업력을 매출과 엮어 본 시험 판(공개 안 함, 방법 12-1)의 맞춤 재료(이미 연 표)" if tb == "BR11_C007"
                else "2판 생성에는 안 씀. 위 시험 판의 사전 검증에 쓴 표(이미 연 표)")
        out.append(comp(f"{sec}-{cid}a", "DT_" + tb, "B", 1, measure, "중소기업(업력 있는 줄)", marg(A[key]), T["중소기업"], "업력별 " + measure + " 몫. " + foot))
        out.append(comp(f"{sec}-{cid}b", "DT_" + tb, "B", 2, measure, "중소기업 세 규모", A[key], q, "규모 × 업력 " + measure + " 몫. " + foot,
                        detail={"규모별 조건부 %p": cond(A[key], q, S3)}))
    # ---- (B) 기업생멸 시도별 종사자·매출 규모 ----
    for kind, codemap, key, cid in (("종사자규모", EMP_BD_CODE, "BD 종사자", "B05"), ("매출액규모", SAL_BD_CODE, "BD 매출", "B06")):
        t = G(cf["bd"] + kind + "_기업수")
        if not t:
            continue
        T = bd_table(t, codemap)
        q = Counter({k: v for k, v in T.items() if k[0] != "전국"})
        per = cond({(k[0], k[1]): v for k, v in A[key].items()}, q, regs)
        vals = [v for v in per.values() if v is not None]
        note = ("생성에 안 씀(4-1·4-2, 공개 뒤 17개 시도로 넓혀 잼 → 다시 잼). 기업 범위·종사자 정의가 기본통계와 달라 비율만 견줌. "
                + ("매출 첫 구간은 공개판 「이하」 대 표 「미만」" if kind == "매출액규모" else "구간을 8칸으로 합침"))
        out.append(comp(f"{sec}-{cid}a", "DT_6BD113" + ("0" if kind == "종사자규모" else "1"), "B", 1, "기업 수",
                        "전체(큰 기업은 구간 열로, 모두 빈 줄은 뺌)", marg(A[key]), {k[1]: v for k, v in T.items() if k[0] == "전국"},
                        "전국 " + kind + " 분포. " + note))
        out.append(comp(f"{sec}-{cid}b", "DT_6BD113" + ("0" if kind == "종사자규모" else "1"), "B", 2, "기업 수",
                        "전체(위와 같음), 17개 시도", A[key], q, "시도 × " + kind + ". " + note,
                        detail={"시도별 조건부 평균 %p(4-1·4-2의 「표와의 거리」와 같은 꼴)": round(sum(vals) / len(vals), 2) if vals else None,
                                "시도별 조건부 %p": per}))
        # 참고선: 두 공식 통계끼리(기본통계 중소기업 전국 vs 기업생멸 전국) — 평균에 안 넣음
        src = G("BR11_A003" if kind == "종사자규모" else "BR11_A004")
        if src:
            gr = grouped(src, ind)
            hm = map_heads(gr, totals)
            tot = Counter()
            for code, n, _, bins in gr:
                if hm.get(code) == "중소기업":
                    for b, v in bins:
                        mp = EMP_BD if kind == "종사자규모" else SAL_BD
                        if v is not None and b in mp:
                            tot[mp[b]] += v
            out.append(comp(f"{sec}-{cid}r", "기본통계 A00" + ("3" if kind == "종사자규모" else "4") + " 대 기업생멸 전국", "참고선", 1, "기업 수",
                            "두 공식 통계끼리(기본통계는 중소기업만, 기업생멸은 전체)", tot, {k[1]: v for k, v in T.items() if k[0] == "전국"},
                            "두 통계의 차이 크기(가상 기업과 무관). 평균에 안 넣음", in_avg=False))
    # ---- (A)/(B) 대표자 연령 A005·B005, 성별 A011·B011 ----
    ex = sides.get("exp")
    if ex:
        same, vals = ex
        jc, je, c5 = Counter(), Counter(), {}
        for s3, e, a in zip(A["_s3"], A["_emp"], vals["대표자연령대_실험"]):
            if s3 in S3 and a in AGE_REP:
                jc[(s3, AGE_REP[a])] += 1; je[(s3, AGE_REP[a])] += e
        for tb, group, measure, pub, cid, note in (("BR11_A005", "A", "기업 수", jc, "A14", "생성에 씀(규모별 맞춤)"),
                                                   ("BR11_B005", "B", "종사자", je, "B07", "생성에 안 씀(10-2 H3 보고, 다시 잼)")):
            t = G(tb + cf["sfx"])
            if not t:
                out.append(comp(f"{sec}-{cid}", "DT_" + tb, group, 2, measure, "—", None, None, "표 없음", in_avg=False))
                continue
            if tb == "BR11_A005":
                gr5 = grouped(t, ind)
                h5 = map_heads(gr5, totals)
                c5 = {c: h5[c] for c, _, _, _ in gr5}
            gr = grouped(t, ind)
            q = Counter({k: v for k, v in full_groups(gr, c5, S3).items() if k[1] != "연령 미상"})
            out.append(comp(f"{sec}-{cid}", "DT_" + tb, group, 2, measure, "중소기업 세 규모, 실험 열 대표자연령대_실험이 있는 줄(표의 「연령 미상」은 빼고 다시 나눔)",
                            pub, q, "규모 × 대표자 연령 " + measure + ". " + note, detail={"규모별 조건부 %p": cond(pub, q, S3)}))
    for tb, group, measure, key, cid, scope, note in (
            ("BR11_A011", "A", "기업 수", "성별 기업", "A15", "전체(성별 칸이 있는 줄)", "생성에 씀(여성경영인 표로 맞춤)"),
            ("BR11_B011", "B", "종사자", "성별 종사자", "B08", "중소기업 세 규모(큰 기업은 종사자 값 없음)", "생성에 안 씀(10-2 H2, 공개 열은 다시 잼)")):
        t = G(tb + cf["sfx"])
        base = G("BR11_A001" if tb == "BR11_A011" else "BR11_B001")
        if not t or not base:
            out.append(comp(f"{sec}-{cid}", "DT_" + tb, group, 2, measure, "—", None, None, "표 없음", in_avg=False))
            continue
        fem = region_size(t, ind)
        bc = a001_cells(base, cf["a001"])
        col = "전체" if tb == "BR11_A011" else "중소기업"
        q = Counter()
        for r in regs:
            f_, a_ = fem.get((r, col)), bc.get((r, "ALL", col))
            if f_ is not None and a_ is not None:
                q[(r, "여")] = f_; q[(r, "남")] = a_ - f_
        out.append(comp(f"{sec}-{cid}", "DT_" + tb + " · " + ("A001" if tb == "BR11_A011" else "B001"), group, 2, measure, scope, A[key], q,
                        "시도 × 대표자 성별(대표자성별_기본통계) " + measure + ". " + note))
    # ---- (A) 1인 창조기업 A034·A053 ----
    one = sides.get("one")
    if one:
        _, vals = one
        cand = [i for i, v in enumerate(vals["1인창조_적용후보"]) if v == "예"]
        for tbl, col, cid, kw in (("값_1인창조_A034", "1인창조_첫매출기간_실험", "A16", None),
                                  ("값_1인창조_A053", "1인창조_주요거래처_실험", "A17", ("소비자", "기업체", "정부", "기타"))):
            t = G(tbl)
            if not t:
                continue
            key = (lambda s: next((k for k in kw if s.startswith(k)), s)) if kw else (lambda s: s)
            q = {key(r["C2_NM"].strip()): num(r["DT"]) for r in t if r.get("C1") == cf["one_row"] and r.get("UNIT_NM") == "%"}
            pub = Counter(key(vals[col][i]) for i in cand if vals[col][i])
            out.append(comp(f"{sec}-{cid}", "DT_2024_" + tbl[-4:], "A", 1, "기업 수", "1인창조_적용후보 「예」(근사 대상)", pub, q,
                            "업종 줄 분포에서 뽑음(R10 때문에 「1년 이상」이 표보다 작은 것은 규칙에서 온 차이)"))
    # ---- (A) 수위탁 G26019(제조업만) ----
    scn = sides.get("scn")
    if scn:
        _, vals = scn
        t = G("S59_G26019")
        if t:
            share = {}
            for r in t:
                c1 = r.get("C1", "")
                if r.get("C2") == "a7" and c1[:1] == "a" and c1[1:].isdigit() and 14 <= int(c1[1:]) <= 37:
                    nm_ = r["C1_NM"].replace(" ", "")
                    code = next((c for k, c in G19_KW if k in nm_), None)
                    share[code] = num(r["DT"]) / 100.0
            assert len(share) == 24 and None not in share, "수위탁 표 업종 줄 대응 실패"
            pub_n, pub_y = Counter(), Counter()
            for m, v in zip(A["_mid"], vals["수위탁_실험"]):
                if v:
                    pub_n[m] += 1; pub_y[m] += v.startswith("수급기업·")
            w = {m: pub_n[m] for m in share if pub_n[m]}
            W = sum(w.values())
            d = sum(w[m] / W * abs(pub_y[m] / pub_n[m] - share[m]) for m in w) * 100
            x = comp(f"{sec}-A18", "DT_G26019", "A", 2, "기업 수", "수위탁_실험 값이 있는 줄(소·중기업), 업종 미상·담배 뺌", None, None,
                     "업종 × 수급기업 여부, 업종 몫은 공개판 것으로 고정한 조건부 거리 가중 평균(= 업종별 |차| 가중 평균). 꼴이 달라 평균에 안 넣음", in_avg=False,
                     detail={"업종별 수급 몫 %p 차 최대": round(max(abs(pub_y[m] / pub_n[m] - share[m]) for m in w) * 100, 2)})
            x["거리 %p"] = round(d, 2)
            out.append(x)
    return out


def sido_mid(cells, regs, counts):
    """A02 꼴: 시도 × 중분류(표가 가린 중분류와 업종 미상은 시도마다 「가림·미상」 한 칸) → (공개판 쪽, 표 쪽)"""
    mids = sorted({k[1] for k in cells if k[1] != "ALL"})
    q, pub = Counter(), Counter()
    for r in regs:
        known = {m: cells.get((r, m, "전체")) for m in mids}
        for m, v in known.items():
            if v is not None:
                q[(r, m)] = v
        q[(r, "가림·미상")] = (cells.get((r, "ALL", "전체")) or 0) - sum(v for v in known.values() if v is not None)
    for (r, m), v in counts.items():
        pub[(r, m) if (r, m) in q and m in mids else (r, "가림·미상")] += v
    return pub, q


def cond_comp(cid, table, scope, p, q, note):
    """4.6판 추가 비교: 묶음(열쇠 첫 칸)별 조건부 거리를 공개판 쪽 기업 수로 가중 평균(%p). 표에 없는 묶음은 뺌. 평균에 안 넣음"""
    gp, gq = {k[0] for k in p}, {k[0] for k in q}
    per, w = {}, {}
    for g in sorted(gp & gq, key=str):
        pp = {k[1]: v for k, v in p.items() if k[0] == g}
        d = tvd(pp, {k[1]: v for k, v in q.items() if k[0] == g})
        if d is not None:
            per[g], w[g] = d, sum(pp.values())
    W = sum(w.values())
    c = comp(cid, table, "A", 2, "기업 수", scope, None, None, note, in_avg=False,
             detail={"묶음별 조건부 %p": {str(g): round(v, 2) for g, v in per.items()}, "표에 없어 뺀 묶음": sorted(str(g) for g in gp - gq)})
    c["거리 %p"] = round(sum(w[g] * per[g] for g in per) / W, 2) if W else None
    return c


def full_only(q, labels):
    """답이 하나라도 빠진(가린) 묶음은 통째로 뺌"""
    ok = {g for g in {k[0] for k in q} if all((g, l) in q for l in labels) and sum(q[(g, l)] for l in labels) > 0}
    return {k: v for k, v in q.items() if k[0] in ok and k[1] in labels}


def comparisons46(sec, cf, raw, A, sides, data_dir):
    """4.6판 추가 비교(모두 (A) 맞춤 확인, 평균에 안 넣음) → (비교 목록, 건강 지표에 더할 것)"""
    out, hx, G = [], {}, raw.load
    regs = sorted(SIDO.values())
    # ① 업종 미상 복원 열: 시도 × 중분류(본판 A02와 같은 셈)
    rec = sides.get("ind_rec")
    a001 = G("BR11_A001") if rec else None
    if rec and a001:
        _, vals = rec
        cells = a001_cells(a001, cf["a001"])
        cnt = Counter(zip(A["_sido"], vals["복원_산업중분류_실험"]))
        pub, q = sido_mid(cells, regs, cnt)
        kinds = Counter(vals["복원_구분"])
        filled = sorted({(s, m) for s, m, k in zip(A["_sido"], vals["복원_산업중분류_실험"], vals["복원_구분"]) if k == REC_FILLED})
        err = max((abs(cnt[k] - (cells.get((k[0], k[1], "전체")) or 0)) for k in filled), default=None)
        detail = {"구분별 줄 수": dict(sorted(kinds.items())), "되돌린 칸 수": len(filled), "되돌린 칸 기업 수 − 공표 기업 수 최대 차": err}
        out.append(comp(f"{sec}-A02r", "DT_BR11_A001", "A", 2, "기업 수", "전체 — 본판 A02와 같은 셈, 업종은 복원_산업중분류_실험",
                        pub, q, "시도 × 중분류(4.6판 업종 미상 복원 실험 열). 본판 A02와 나란히 보려고 평균에 안 넣음", in_avg=False, detail=detail))
        hx["⑤ 업종 미상 복원 열 구분별 줄 수"] = detail["구분별 줄 수"]
        hx["⑤ 되돌린 칸 수 · 칸 기업 수 최대 오차"] = [len(filled), err]
    # ② 실태조사 일곱 열 + 설비투자(규모 × 답, 업종 × 답), 경기전망, 채용 계획
    rows_map, size_rows, all_row = SME_ROWS[sec]
    for k, (col, tb, answers) in enumerate(SME_COLS, 1):
        P = A["S " + col]
        if not P:
            continue
        t = G(tb)
        if not t:
            out.append(comp(f"{sec}-S{k}s", tb, "A", 2, "기업 수", "—", None, None, "표 없음", in_avg=False)); continue
        by = defaultdict(dict)
        for r in t:
            by[r["C1"]][r["C2"]] = vnum(r["DT"]) or 0.0   # make_firms4.sme_table과 같이 빈 값은 0
        if answers is None:
            labels, pick = ["함", "안 함"], (lambda d: [d["16142T2513"] / d["16142T1810"], 1 - d["16142T2513"] / d["16142T1810"]])
        else:
            labels = [a for a, _ in answers]
            pick = lambda d, answers=answers: [next(v for c2, v in d.items() if c2.endswith(suf)) for _, suf in answers]
        q_s = {(nm, l): v for nm, code in zip(("소기업", "중기업"), size_rows) for l, v in zip(labels, pick(by[code]))}
        q_i = {(ind, l): v for ind, code in rows_map.items() for l, v in zip(labels, pick(by[code]))}
        p_s, p_i = Counter(), Counter()
        for (sz, mid, ans), n in P.items():
            p_s[(sz, ans)] += n; p_i[(mid, ans)] += n
        out.append(cond_comp(f"{sec}-S{k}s", tb, "소기업(소상공인 제외) · 중기업, " + col + " 값이 있는 줄", p_s, q_s,
                             "규모 × 답. 생성은 업종별 비율과 규모 「대비」만 맞춤(규모별 수준은 업종별 합에 맞춰 다시 잡음) → 0이 아닌 것이 정상"))
        out.append(cond_comp(f"{sec}-S{k}i", tb, "위와 같음, 표에 줄이 있는 업종", p_i, q_i, "업종 × 답. 생성 때 칸 비율로 맞춘 축(뽑기 오차와 규모 대비를 함께 맞춘 차)"))
    P = A["S 경기전망_2024"]
    t = G("SBHI_경기전망_2024") if P else None
    if t:
        acc = defaultdict(Counter)
        for r in t:
            if r["ITM_NM"] in SBHI_ANS:
                acc[r["C1"]][r["ITM_NM"]] += vnum(r["DT"]) or 0.0   # 열두 달 합(비율이므로 평균과 같은 모양)
        rows_b, size_b = SBHI_ROWS[sec]
        q_s = {(nm, l): acc[code][l] for nm, code in zip(("소기업", "중기업"), size_b) for l in SBHI_ANS}
        q_i = {(ind, l): acc[code][l] for ind, code in rows_b.items() for l in SBHI_ANS}
        p_s, p_i = Counter(), Counter()
        for (sz, mid, ans), n in P.items():
            p_s[(sz, ans)] += n; p_i[(mid, ans)] += n
        out.append(cond_comp(f"{sec}-S9s", "SBHI_경기전망_2024", "경기전망_2024 값이 있는 줄(매출 5억 원 초과 소·중기업)", p_s, full_only(q_s, SBHI_ANS),
                             "규모 × 답(열두 달 평균). 생성은 조사가 소·중기업을 섞은 비율로 다시 섞어 맞춤 → 규모별은 대비만, 0이 아닌 것이 정상"))
        out.append(cond_comp(f"{sec}-S9i", "SBHI_경기전망_2024", "위와 같음, 표에 줄이 있는 업종", p_i, full_only(q_i, SBHI_ANS),
                             "업종 × 답. 업종 비율은 조사가 섞은 규모 구성으로 맞춤(가상 기업 구성과 달라 0이 아님)"))
    t = G("SME_채용계획") if A["채용 대상"] else None
    if t:
        by = defaultdict(dict)
        for r in t:
            by[r["C1"]][r["C2"]] = vnum(r["DT"]) or 0.0
        per = {ind: by[code]["16142T1810"] / by[code]["16142T181011"] for ind, code in rows_map.items() if by[code].get("16142T181011")}
        want = sum(A["채용 대상"][i] * per[i] for i in per)
        got = sum(A["채용 합"][i] for i in per)
        hx["④ 채용계획인원_기대값 합(표에 줄이 있는 업종)"] = {
            "가상 합(값이 있는 줄)": round(got), "표 기업당 인원 × 가상 대상 기업 수": round(want),
            "차 %": round(100 * (got - want) / want, 2) if want else None, "가상 합(모든 업종)": round(sum(A["채용 합"].values())),
            "표 공표 인원(업종 계, 조사 모집단 — 규모가 달라 견주지 않음)": round(by[all_row].get("16142T1810", 0))}
    # ③ 소상공인 일곱 열(시도 × 답: 시도별 업종 계 줄, 업종 × 답: 전국 업종 줄)
    ex = sides.get("exp")
    if ex:
        _, vals = ex
        letter = "C" if sec == "C" else "M"
        for k, (col, tb, labels) in enumerate(SC_COLS, 1):
            p_s, p_i = Counter(), Counter()
            for sd, mid, v in zip(A["_sido"], A["_mid"], vals[col]):
                if v:
                    p_s[(sd, v)] += 1; p_i[(mid, v)] += 1
            t = G(tb) if p_s else None
            if not t:
                continue
            q_s, q_i = {}, {}
            for r in t:
                nm, x, c2 = r["ITM_NM"].strip(), vnum(r["DT"]), r["C2"]
                if nm not in labels or x is None:
                    continue
                if c2 == letter and r["C1"] in SIDO:
                    q_s[(SIDO[r["C1"]], nm)] = x
                elif r["C1"] == "00" and c2[:1] == letter and c2[1:] in SC_GROUPS[sec]:
                    q_i[(c2[1:], nm)] = x
            scope = col + " 값이 있는 줄(소상공인" + (", 향후운영계획 「계속운영」" if col == "승계여부" else "") + ")"
            out.append(cond_comp(f"{sec}-P{k}s", tb, scope, p_s, full_only(q_s, labels), "시도(업종 계) × 답. 생성 때 시도 표와 전국 업종 표에 함께 맞춘 축"))
            out.append(cond_comp(f"{sec}-P{k}i", tb, scope + ", 표에 줄이 있는 업종", p_i, full_only(q_i, labels),
                                 "업종(전국) × 답. 표에 없는 업종은 시도 표만 맞춰 여기서 빠짐"))
        # ④ 소득수준(국민연금 칸 집계의 규모 칸) · 업종 점수 대 1인당 급여 순위 상관
        inc = vals.get("소득수준_연금고지액")
        nps = G(NPS_TABLE) if inc and any(inc) else None
        if nps:
            size_t = {key[0]: dict(zip(NPS_CATS, v)) for key, v in nps["표"][3]}
            p, q = Counter(), {}
            for org, er, eb, v in zip(A["_org"], A["_eraw"], A["_eband"], inc):
                b = nps_band(er, eb) if v and org == "법인기업" else None
                if b:
                    p[(b, v)] += 1
            for b, d in size_t.items():
                for c_, n in d.items():
                    q[(b, c_)] = n
            out.append(cond_comp(f"{sec}-N01", "국민연금 칸 집계(2024-12)", "소득수준_연금고지액 값이 있는 법인(종사자 3명 이상)", p, q,
                                 "규모(가입자 다섯 칸) × 세 구간. 생성은 시도 × 중분류 × 규모 칸 → 모자라면 넓은 칸 비율(맞춤 확인). 종사자 수와 가입자 수는 같지 않음"))
            mm = G("MM_급여_산업x종사자규모")
            if mm:
                pay = defaultdict(lambda: [0.0, 0.0])
                for r in mm:
                    code = str(r.get("C1", ""))
                    if len(code) == 3 and code[0] == "C" and code[1:].isdigit() and r.get("C2_NM") == "계" and vnum(r.get("DT")) is not None:
                        pay[code[1:]][0 if "급여" in r.get("ITM_NM", "") else 1] += vnum(r["DT"])
                per = {k: v[0] / v[1] for k, v in pay.items() if v[1] > 0}
                cnt = defaultdict(Counter)
                for mid, er, eb, v in zip(A["_mid"], A["_eraw"], A["_eband"], inc):
                    if v and mid != "미상" and nps_band(er, eb) in ("10~49", "50~299", "300+"):
                        cnt[mid][v] += 1
                sc = {k: (c["높은 편"] - c["낮은 편"]) / sum(c.values()) for k, c in cnt.items() if sum(c.values())}
                ks = sorted(set(per) & set(sc))
                hx["⑥ 소득 점수 대 1인당 급여 순위 상관((B) 사전 검증 다시 잼, 10명 이상 법인)"] = {
                    "ρ": round(spearman([sc[k] for k in ks], [per[k] for k in ks]), 3) if len(ks) > 1 else None, "업종 수": len(ks)}
    if sec != "C":
        return out, hx
    # ⑤ 4.2판 자본금 실험 열(회사법인 × 자본금 8구간, 종사자 구간은 가상에 있는 구간만)
    capp = os.path.join(data_dir, CAP_FILE)
    t = G("FJY1102_2024") if os.path.exists(capp) else None
    if t:
        pos = {b: i for i, b in enumerate(A["_ids"])}
        p2, nobody = Counter(), 0
        with open_csv(capp) as f:
            for r in csv.DictReader(f):
                i = pos.get(r["번호"])
                e = A["_eraw"][i] if i is not None else ""
                if not e:
                    nobody += 1; continue
                code = next(c for up, c in CAP_EMP if int(e) <= up)
                p2[((A["_mid"][i], code), r["자본금규모_실험"])] += 1
        q2, emp_nm = {}, {}
        for r in t:
            if r["C2"] == "1" and r["C1"].startswith("C") and r["C1"][1:].isdigit() and r["C4"] != "0" and r["C3"] in CAP_NM and r.get("ITM_ID") == "T1":
                x = vnum(r["DT"])
                if x is not None:
                    q2[((r["C1"][1:], r["C4"]), CAP_NM[r["C3"]])] = x
                    emp_nm[r["C4"]] = r["C4_NM"]
        used = {k[0][1] for k in p2}
        p1, q1 = Counter(), Counter()
        for k, v in p2.items():
            p1[k[1]] += v
        for k, v in q2.items():
            if k[0][1] in used:
                q1[k[1]] += v
        note = "300명 이상 큰 기업 줄은 공개판에서 종사자 값이 비어 열이 없음 → 표도 가상에 있는 종사자 구간만 더함"
        out.append(comp(f"{sec}-K01", "DT_1FJY1102", "A", 1, "기업 수", "자본금규모_실험 값이 있는 줄(법인, 종사자 10명 이상, 종사자 값 있음)", p1, q1,
                        "자본금 8구간(회사법인). " + note + ". 평균에 안 넣음", in_avg=False,
                        detail={"쓴 종사자 구간": [emp_nm.get(c, c) for c in sorted(used)], "종사자 값이 없어 뺀 줄": nobody}))
        cell = lambda g_: "%s·%s" % (g_[0], emp_nm.get(g_[1], g_[1]))   # 「중분류·종사자 구간」
        out.append(cond_comp(f"{sec}-K02", "DT_1FJY1102", "위와 같음", {(cell(g_), c_): v for (g_, c_), v in p2.items()},
                             {(cell(g_), c_): v for (g_, c_), v in q2.items()},
                             "업종 × 종사자 구간 칸별 자본금 몫(생성 때 맞춘 칸). 회사법인 표 대 가상 법인(개인 아닌 기타법인 포함)"))
    # ⑥ 4.5판 시나리오: 내연차 부품(신품 부품 몫, 종사자 구간별), 입지계수 다시 계산
    scn = sides.get("scn")
    if scn:
        _, vals = scn
        t = G("S59_FJY1109_2024")
        if t:
            fj = defaultdict(dict)
            for r in t:
                if r.get("ITM_ID") == "T10":
                    fj[r["C1"]][r["C2"]] = vnum(r["DT"])
            q = {}
            for lo_, hi_, b in SCN_BANDS:
                v4, tot = [fj[x].get(b) for x in SCN_SUBS], fj["C30"].get(b)
                if None not in v4 and tot is not None and tot >= 30:   # step59가 구간 몫을 쓴 구간(나머지는 합계 몫)
                    q[(b, "신품 부품")], q[(b, "부품 아님")] = v4[2], sum(v4) - v4[2]
            p = Counter()
            for er, v in zip(A["_eraw"], vals["내연차부품노출_실험"]):
                if v and er:
                    b = next((c for lo_, hi_, c in SCN_BANDS if lo_ <= int(er) <= hi_), None)
                    p[(b, "신품 부품" if v.startswith("신품 부품") else "부품 아님")] += 1
            pooled = fj["C303"].get("0") / sum(fj[x].get("0") for x in SCN_SUBS)
            n_all = sum(p.values())
            c = cond_comp(f"{sec}-A18b", "S59_FJY1109_2024", "내연차부품노출_실험 값이 있는 줄(C30, 소·중기업, 종사자 10명 이상)", p, q,
                          "종사자 구간 × 신품 부품 여부. 표의 구간 몫을 쓴 구간만(비밀·30곳 미만 구간은 합계 몫을 써서 빠짐)")
            c["세부"]["신품 부품 몫 %_[가상 전체, 표 합계]"] = [round(100 * sum(v for k, v in p.items() if k[1] == "신품 부품") / n_all, 1) if n_all else None,
                                                    round(100 * pooled, 1)]
            out.append(c)
        E, ok = {}, True
        for code in ["00"] + sorted(SIDO):
            tt = G("S59_FS1101_" + code)
            if not tt:
                ok = False; break
            E[code] = {r["C2"]: vnum(r["DT"]) for r in tt if r.get("ITM_ID") == "T02" and r.get("C1") == code}
        if ok:
            short = {v: k for k, v in SIDO.items()}
            bad, n = 0, 0
            for sd, mid, v in zip(A["_sido"], A["_mid"], vals["시도업종입지계수_실험"]):
                n += 1
                if sd not in short or mid in ("", "미상"):
                    x = None
                else:
                    c_, j = short[sd], "C" + mid
                    x = lq(E[c_].get(j), E[c_].get("C"), E["00"].get(j), E["00"].get("C"))
                bad += (x is None) != (v == "") or (x is not None and v != "" and abs(float(v) - x) > 1e-9)
            hx["⑦ 시도업종입지계수_실험을 S59_FS1101 표로 다시 계산해 다른 줄"] = {"다른 줄": bad, "견준 줄": n}
    return out, hx


def summary46(comps):
    """4.6판 추가 비교의 묶음별 평균(평균에 안 넣은 것만, 비교 수와 함께)"""
    fam = {"A02r": "업종 미상 복원(시도 × 중분류)", "S": "실태조사 · 경기전망", "P": "소상공인 일곱 열", "N": "소득수준", "K": "자본금", "A18b": "내연차 부품"}
    acc = defaultdict(list)
    for c in comps:
        tail = c["id"].split("-", 1)[1]
        key = next((v for k, v in fam.items() if tail == k or (len(k) == 1 and tail.startswith(k))), None)
        if key and c["거리 %p"] is not None:
            axis = "" if tail in ("A02r", "A18b") or tail.startswith(("N", "K")) else (" — 규모·시도 축" if tail.endswith("s") else " — 업종 축")
            acc[key + axis].append(c["거리 %p"])
    return {k: {"평균 %p": round(sum(v) / len(v), 2), "비교 수": len(v)} for k, v in acc.items()}


def kmarg(comps):
    """(A)/(B) × 1차/2차 × 잼(기업 수 / 종사자·매출) 평균"""
    acc = defaultdict(list)
    for c in comps:
        if c["평균에 넣음"] and c["차원"] in (1, 2) and c["구분"] in ("A", "B"):
            cls = "기업 수" if c["잼"] == "기업 수" else "종사자·매출"
            acc[(c["구분"], c["차원"], cls)].append(c["거리 %p"])
    return {f"{g}·{d}차·{cls}": {"평균 %p": round(sum(v) / len(v), 2), "비교 수": len(v)} for (g, d, cls), v in sorted(acc.items())}


# ---------- 건강 지표 ----------
def health(sec, h, A, sides):
    out = {}
    nb = h["성별 둘 다"]
    if nb:
        pf, pg = h["기본통계 여"] / nb, h["2024 여"] / nb
        out["① 대표자성별_2024 대 대표자성별_기본통계 불일치율 %"] = round(100 * h["성별 불일치"] / nb, 2)
        out["① 두 열 모두 값 있는 줄"] = nb
        out["① 따로 뽑았다고 볼 때 기대 불일치율 %(두 열 여성 몫으로 계산)"] = round(100 * (pf * (1 - pg) + (1 - pf) * pg), 2)
    out["① 라벨"] = {k: v for k, v in h.items() if k.startswith("라벨")}
    ex = sides.get("exp")
    if ex:
        _, vals = ex
        n = sum(r1(st, ra, fa) for st, ra, fa in zip(vals["창업형태"], vals["대표자연령대_실험"], A["_age"]))
        out["② 소상공인 나이 × 업력 R1 위반"] = n
        out["② 검사한 신규창업 줄"] = sum(1 for st in vals["창업형태"] if st == "신규창업")
    out["③ 매출 50억 원 초과 & 업력 1년 이하"] = h["매출 50억 초과 & 업력 1년 이하"]
    out["큰 기업 줄 수"] = h["큰 기업 줄"]
    out["큰 기업 줄인데 종사자·매출·업력에 값"] = h["큰 기업 줄인데 종사자·매출·업력에 값"]
    return out


def subset_checks(data_dir, ids_by_sec, main_rows_for):
    """부분집합 파일 + 대표자 280 = 예시 240 ∪ 40 + 공통 열 값 일치"""
    out = {}
    sets = {}
    for fn, sec in SUBSETS.items():
        p = os.path.join(data_dir, fn)
        if not os.path.exists(p):
            out[fn] = "파일 없음"; continue
        head, rd, f = read_rows(p)
        ix = {c: i for i, c in enumerate(head)}
        rows = [r for r in rd]
        f.close()
        got = [r[ix["번호"]] for r in rows]
        sets[fn] = set(got)
        miss = [k for k in got if k not in ids_by_sec[sec]]
        ref = main_rows_for(sec, set(got))
        common = [c for c in head if c in ref.get("__head__", []) and c != "번호"]
        diff = Counter()
        for r in rows:
            m = ref.get(r[ix["번호"]])
            if m is None:
                continue
            for c in common:
                if r[ix[c]] != m[c]:
                    diff[c] += 1
        out[fn] = {"줄": len(got), "본판에 없는 번호": len(miss), "번호 겹침": len(got) - len(set(got)),
                   "공통 열": common, "공통 열 값이 본판과 다른 칸": dict(diff)}
    p = os.path.join(data_dir, "persona_examples_ceo_280.csv")
    if os.path.exists(p):
        head, rd, f = read_rows(p)
        got = [r[0] for r in rd]
        f.close()
        u = sets.get("persona_examples_by_industry_240.csv", set()) | sets.get("persona_examples_scitech_40.csv", set())
        out["persona_examples_ceo_280.csv"] = {"줄": len(got), "예시 240 ∪ 40과 같음": set(got) == u and len(got) == len(u),
                                               "예시에 없는 번호": len(set(got) - u), "예시에만 있는 번호": len(u - set(got))}
    return out


def main_rows_reader(data_dir):
    def f(sec, want):
        head, rd, fp = read_rows(os.path.join(data_dir, SECTORS[sec]["main"]))
        ix = {c: i for i, c in enumerate(head)}
        out = {"__head__": head}
        for r in rd:
            if r[ix["번호"]] in want:
                out[r[ix["번호"]]] = {c: r[i] for c, i in ix.items()}
        fp.close()
        return out
    return f


# ---------- 관계 대장 대조 ----------
def ledger_check(ledger_path, data_dir):
    with open(ledger_path, encoding="utf-8") as f:
        L = json.load(f)
    out = {}
    for ent in L["파일"]:
        fn = ent["파일"]
        p = os.path.join(data_dir, fn)
        if not os.path.exists(p):
            out[fn] = {"결과": "파일 없음"}; continue
        head, rd, fp = read_rows(p)
        fp.close()
        lc = [c["열"] for c in ent["열"]]
        allowed = set(L.get("유형", {}))
        notype = [] if ent.get("같은 구조") else [c["열"] for c in ent["열"] if not c.get("유형")]
        badtype = [c["열"] for c in ent["열"] if allowed and any(t not in allowed for t in c.get("유형", []))]
        out[fn] = {"결과": "일치" if lc == head and not notype and not badtype else "다름", "대장에 없는 열": [c for c in head if c not in lc],
                   "파일에 없는 열": [c for c in lc if c not in head], "유형 빠진 열": notype, "정한 유형 밖": badtype}
    data_files = sorted(fn for fn in os.listdir(data_dir) if fn.endswith((".csv", ".csv.gz")))
    out["대장에 없는 파일"] = [fn for fn in data_files if fn not in {e["파일"] for e in L["파일"]}]
    return out


# ---------- 실행 ----------
def run(data_dir, raw_dirs, ledger, out_dir, quiet=False):
    raw = Raw(raw_dirs)
    integ, sums, unlisted = integrity(data_dir)
    result = {"판": VERSION, "자료 폴더": os.path.basename(os.path.normpath(data_dir)), "무결성": integ, "SHA256SUMS 대조": sums,
              "목록에 없는 데이터 파일": unlisted, "업종": {}}
    ids_by_sec = {}
    for sec, cf in SECTORS.items():
        mp = os.path.join(data_dir, cf["main"])
        if not os.path.exists(mp):
            continue
        A, h, L = scan_main(mp, cf["micro"])
        A["_s3"], A["_emp"], A["_age"], A["_mid"] = L["s3"], L["종사자"], L["업력"], L["중분류"]
        A["_ids"], A["_sido"], A["_org"], A["_eraw"], A["_eband"] = L["번호"], L["시도"], L["조직형태"], L["종사자수"], L["종사자규모"]
        ids_by_sec[sec] = set(L["번호"])
        sides, joins = {}, {}
        exp_cols = ["대표자연령대_실험", "창업형태"] + [c for c, _, _ in SC_COLS if c != "창업형태"] + ["소득수준_연금고지액"]
        for key, cols in (("exp", exp_cols), ("one", ["1인창조_적용후보", "1인창조_첫매출기간_실험", "1인창조_주요거래처_실험"]),
                          ("scn", ["수위탁_실험", "내연차부품노출_실험", "시도업종입지계수_실험"]),
                          ("ind_rec", ["복원_산업중분류_실험", "복원_구분"])):
            fn = cf.get(key)
            if not fn or not os.path.exists(os.path.join(data_dir, fn)):
                continue
            same, vals, j = scan_side(os.path.join(data_dir, fn), L["번호"], cols)
            sides[key] = (same, vals)
            joins[fn] = dict(j, **{"본판과 같은 차례": same, "본판과 1:1": same and j["빠짐(본판에만)"] == 0 and j["남음(옆 파일에만)"] == 0})
        comps = comparisons(sec, cf, raw, A, sides)
        new, hx = comparisons46(sec, cf, raw, A, sides, data_dir)
        result["업종"][sec] = {"이름": cf["이름"], "본판 줄": len(L["번호"]), "비교": comps + new, "k-marginal 요약": kmarg(comps + new),
                               "4.6판 추가 비교 요약": summary46(new),
                               "건강 지표": dict(health(sec, h, A, sides), **hx), "번호 조인(전체 길이 파일)": joins}
    result["번호 조인(부분집합 파일)"] = subset_checks(data_dir, ids_by_sec, main_rows_reader(data_dir))
    if ledger:
        result["관계 대장 대조"] = ledger_check(ledger, data_dir)
    result["읽은 표"] = raw.used
    os.makedirs(out_dir, exist_ok=True)
    jp = os.path.join(out_dir, "품질성적표_v4.6.json")
    with open(jp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "품질성적표_v4.6.md"), "w", encoding="utf-8") as f:
        f.write(render_md(result))
    if not quiet:
        print(json.dumps({s: v["k-marginal 요약"] for s, v in result["업종"].items()}, ensure_ascii=False))
    return result


def fmt(x):
    return "—" if x is None else (f"{x:,}" if isinstance(x, int) else str(x))


def render_md(R):
    L = ["# 품질 성적표 — 가상 기업 공개 %s (`src/scorecard.py` 자동 생성)" % R["판"], "",
         "숫자는 이 파일을 만든 스크립트가 공개 `data/` 파일과 받아 둔 KOSIS 표에서 다시 계산한 것입니다. 거리(TVD)는 두 분포의 비율 차이 절댓값 합의 절반(%p)입니다.",
         "(A)는 **생성에 쓴 표**라 가까운 것이 당연합니다(맞춤 확인, 검증 아님). (B)는 생성에 안 쓴 표이지만 **모두 이미 열어 본 표**라 「다시 잼」입니다(독립 사전 검증 아님). 통과·실패 기준은 두지 않았습니다.",
         "k-marginal 요약은 원자료 없이 공표표로 낸 근사라 미국 NIST·ABS 합성 자료의 k-marginal 점수와 견줄 수 없습니다.",
         "4.6판에서 더한 비교(A02r · S · P · N · K · A18b)는 모두 (A) 맞춤 확인이고 k-marginal 평균에 넣지 않았습니다(4.5판 요약과 그대로 견주도록). "
         "대부분 비율(%) 표라, 묶음(규모 · 업종 · 시도 · 종사자 구간)마다 거리를 잰 뒤 공개판 쪽 기업 수로 가중 평균했습니다(A02r · K01만 보통 거리).", "",
         "## 1. 파일별 무결성과 합성 수준", "",
         "| 파일 | 줄 | 열 | 빈칸 수 | 빈칸 비율 % | 빈칸→0 오염 | 꼴 오류 | ONS 수준(견줄 만한) | 우리 검증 등급 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in R["무결성"]:
        L.append(f"| `{r['파일']}` | {fmt(r['줄 수'])} | {r['열 수']} | {fmt(r['빈칸 수'])} | {r['빈칸 비율 %']} | {r['빈칸→0 오염 의심'] or '없음'} | "
                 f"{r['꼴 오류'] or '없음'} | {r['ONS 수준(견줄 만한)']} | {r['우리 검증 등급']} |")
    L += ["", "ONS 수준 근거(파일별):", ""]
    for r in R["무결성"]:
        L.append(f"- `{r['파일']}`: {r['ONS 근거']}")
    L += ["", f"ONS 합성 스펙트럼 여섯 단계(출처: {ONS_SOURCE}. 이름·뜻은 2026-12-09 웹 원문과 대조함). 이 척도는 원자료를 본떠 만든 합성을 전제하므로, 공표표로 만든 이 자료에는 **공식 등급이 아니라 견줄 만한 수준**으로만 씁니다:", ""]
    for k, v in ONS_LEVELS.items():
        L.append(f"{k}. {v}")
    L += ["", "숫자 열의 0 개수(보고):", ""]
    for r in R["무결성"]:
        if r["숫자 열 0 개수"]:
            L.append(f"- `{r['파일']}`: {r['숫자 열 0 개수']}")
    L += ["", "### SHA256SUMS.txt 대조", "", "| 줄 | 결과 | SHA-256 앞 16자 |", "|---|---|---|"]
    for s in R["SHA256SUMS 대조"]:
        L.append(f"| {s['줄']} | {s['결과']} | {s.get('SHA-256 앞 16자', '—')} |")
    L.append(f"\n목록에 없는 데이터 파일: {R['목록에 없는 데이터 파일'] or '없음'}\n")
    for sec, S in R["업종"].items():
        L += [f"## 2-{sec}. {S['이름']} — 공표표 대비 거리", "", "| id | 표 | 구분 | 차원 | 잼 | 대상 | 거리 %p | 평균 | 주 |", "|---|---|---|---|---|---|---|---|---|"]
        for c in S["비교"]:
            L.append(f"| {c['id']} | {c['표']} | {c['구분']} | {c['차원']} | {c['잼']} | {c['대상']} | {fmt(c['거리 %p'])} | "
                     f"{'넣음' if c['평균에 넣음'] else '안 넣음'} | {c['주']} |")
        L += ["", "규모·시도별 조건부 거리(세부):", ""]
        for c in S["비교"]:
            if c["세부"]:
                L.append(f"- {c['id']}: {json.dumps(c['세부'], ensure_ascii=False)}")
        L += ["", f"### k-marginal 요약({S['이름']})", "", "| 묶음 | 평균 %p | 비교 수 |", "|---|---|---|"]
        for k, v in S["k-marginal 요약"].items():
            L.append(f"| {k} | {v['평균 %p']} | {v['비교 수']} |")
        L += ["", f"### 4.6판 추가 비교 요약({S['이름']}, 평균에 안 넣음)", "", "| 묶음 | 평균 %p | 비교 수 |", "|---|---|---|"]
        for k, v in S["4.6판 추가 비교 요약"].items():
            L.append(f"| {k} | {v['평균 %p']} | {v['비교 수']} |")
        L += ["", f"### 건강 지표({S['이름']})", ""]
        for k, v in S["건강 지표"].items():
            L.append(f"- {k}: {v}")
        L += ["", f"### 번호 조인({S['이름']}, 전체 길이 파일)", ""]
        for k, v in S["번호 조인(전체 길이 파일)"].items():
            L.append(f"- `{k}`: {v}")
        L.append("")
    L += ["## 3. 번호 조인(부분집합 파일)", ""]
    for k, v in R["번호 조인(부분집합 파일)"].items():
        L.append(f"- `{k}`: {v}")
    if "관계 대장 대조" in R:
        L += ["", "## 4. 관계 대장(JSON)과 실제 열 대조", ""]
        for k, v in R["관계 대장 대조"].items():
            L.append(f"- {k}: {v}")
    L += ["", "## 5. 읽은 표", ""]
    for k, v in R["읽은 표"].items():
        L.append(f"- {k}: {v}")
    return "\n".join(L) + "\n"


# ---------- 자기 시험 ----------
def selftest():
    assert abs(tvd({"a": 1, "b": 1}, {"a": 1}) - 50.0) < 1e-12
    assert abs(tvd({"a": 2, "b": 2}, {"a": 1, "b": 1})) < 1e-12
    assert tvd({}, {"a": 1}) is None
    assert size3(SMALL_ALL, 9, 10) == "소상공인" and size3(SMALL_ALL, 10, 10) == "소상공인제외" and size3(MID_UP, None, 10) is None
    assert r1("신규창업", "30세 미만", "15년초과~20년 이하") and not r1("신규창업", "30세 미만", "7년초과~10년 이하")
    assert not r1("신규창업", "60세 이상", "40년 초과") and not r1("가업승계", "30세 미만", "40년 초과")
    # 소계 머리 찾기
    rows = [{"C1": "X", "C2": "T011", "C2_NM": "소계", "DT": "10"}, {"C1": "X", "C2": "T012", "C2_NM": "a", "DT": "4"},
            {"C1": "X", "C2": "T013", "C2_NM": "b", "DT": "6"}, {"C1": "X", "C2": "T021", "C2_NM": "소계", "DT": "7"},
            {"C1": "X", "C2": "T022", "C2_NM": "a", "DT": "*"}]
    g = grouped(rows, "X")
    assert map_heads(g, {"중소기업": 10, "소상공인": 7}) == {"T011": "중소기업", "T021": "소상공인"} and g[1][3] == [("a", None)]
    try:
        map_heads(g, {"중소기업": 10, "소상공인": 10, "중기업": 7}); raise AssertionError("겹치는 합계를 못 잡음")
    except ValueError:
        pass
    assert code_key("T04") == 45 and code_key("T001_T006") == 6
    fg = full_groups([["T1", "소계", 5, [("a", 2.0), ("b", 3.0)]], ["T2", "소계", 4, [("a", None), ("b", 4.0)]]],
                     {"T1": "소상공인", "T2": "중기업"}, S3)
    assert fg == Counter({("소상공인", "a"): 2.0, ("소상공인", "b"): 3.0})
    c = comp("x", "t", "A", 2, "기업 수", "", {("소상공인", "a"): 1, ("중기업", "a"): 5}, {("소상공인", "a"): 1})
    assert c["거리 %p"] == 0.0 and c["세부"]["표가 가려 양쪽에서 뺀 묶음"] == ["중기업"]
    # 4.6판 추가: 묶음별 조건부 거리 가중 평균(손 계산: a 50, b 50, c는 표에 없어 뺌)
    c = cond_comp("y", "t", "", {("a", "x"): 1, ("a", "y"): 1, ("b", "x"): 2, ("c", "x"): 9}, {("a", "x"): 1, ("b", "x"): 1, ("b", "y"): 1}, "")
    assert c["거리 %p"] == 50.0 and c["세부"]["표에 없어 뺀 묶음"] == ["c"] and not c["평균에 넣음"]
    assert full_only({("a", "x"): 1, ("a", "y"): 2, ("b", "x"): 1, ("a", "z"): 5}, ["x", "y"]) == {("a", "x"): 1, ("a", "y"): 2}
    assert abs(spearman([1, 2, 3], [10, 20, 30]) - 1) < 1e-12 and abs(spearman([1, 2, 3], [3, 2, 1]) + 1) < 1e-12
    assert lq(20, 100, 50, 1000) == 4.0 and lq(None, 100, 50, 1000) is None
    assert nps_band("4", "") == "3~4" and nps_band("", "300~499인") == "300+" and nps_band("2", "1인") is None and nps_band("", "2~4인") is None
    # 가짜 공개 묶음: SHA 불일치 · 번호 불일치 · 빈칸→0 오염 · 출력
    tmp = tempfile.mkdtemp(prefix="scorecard72_")
    try:
        d = os.path.join(tmp, "data"); os.makedirs(d)
        main_head = ["번호", "시도", "산업중분류", "산업이름", "기업규모", "조직형태", "종사자수", "매출액_백만원", "종사자규모", "매출액규모", "업력",
                     "대표자성별_2024", "대표자성별_기본통계"]
        rows_ = [["가상-1", "서울", "10", "식료품", MICRO, "개인기업", "1", "10", "1인", "5천만원 이하", "1년 이하", "", "남"],
                 ["가상-2", "서울", "10", "식료품", SMALL, "법인기업", "12", "6000", "10~19인", "50억원~100억원", "1년 이하", "남성", "여"],
                 ["가상-3", "부산", "10", "식료품", OUT, "법인기업", "0", "", "300~499인", "500억원 초과", "", "", "남"]]
        def wcsv(p, head, rows, gz=False):
            op = (lambda: io.TextIOWrapper(gzip.open(p, "wb"), encoding="utf-8", newline="")) if gz else (lambda: open(p, "w", encoding="utf-8", newline=""))
            with op() as f:
                f.write("﻿"); w = csv.writer(f); w.writerow(head); w.writerows(rows)
        mp = os.path.join(d, SECTORS["C"]["main"])
        wcsv(mp, main_head, rows_, gz=True)
        wcsv(os.path.join(d, SECTORS["C"]["scn"]), ["번호", "수위탁_실험", "내연차부품노출_실험", "시도업종입지계수_실험"],
             [["가상-1", "", "", "0.000"], ["가상-2", "수급기업 아님", "", "1.2"], ["가상-9", "", "", ""]], gz=True)
        good = sha_file(mp)
        with open(os.path.join(d, "SHA256SUMS.txt"), "w", encoding="utf-8") as f:
            f.write(f"{good}  {SECTORS['C']['main']}\n{'0' * 64}  {SECTORS['C']['main'][:-3]} (압축을 푼 것)\n")
        integ, sums, unlisted = integrity(d)
        st = {s["줄"]: s["결과"] for s in sums}
        assert st[SECTORS["C"]["main"]] == "일치" and st[SECTORS["C"]["main"][:-3] + " (압축을 푼 것)"] == "불일치"
        assert unlisted == [SECTORS["C"]["scn"]]
        ii = {r["파일"]: r for r in integ}
        assert ii[SECTORS["C"]["main"]]["빈칸→0 오염 의심"] == {"종사자수": 1}, ii[SECTORS["C"]["main"]]["빈칸→0 오염 의심"]
        assert ii[SECTORS["C"]["main"]]["꼴 오류"] == {"큰 기업 줄 종사자수에 값": 1}
        assert ii[SECTORS["C"]["scn"]]["빈칸→0 오염 의심"] == {"시도업종입지계수_실험": 1}
        same, vals, j = scan_side(os.path.join(d, SECTORS["C"]["scn"]), ["가상-1", "가상-2", "가상-3"], ["수위탁_실험"])
        assert not same and j["빠짐(본판에만)"] == 1 and j["남음(옆 파일에만)"] == 1 and vals["수위탁_실험"] == ["", "수급기업 아님", ""]
        # 본판 읽기(작은 판): 성별 불일치 · 50억 & 1년 이하 · 큰 기업 줄 값
        A, h, Lst = scan_main(mp, 10)
        assert h["성별 둘 다"] == 1 and h["성별 불일치"] == 1 and h["매출 50억 초과 & 업력 1년 이하"] == 1 and h["큰 기업 줄인데 종사자·매출·업력에 값"] == 1
        # 출력(JSON·MD) — 표 없이도 돌아야 함
        out = os.path.join(tmp, "out")
        R = run(d, [os.path.join(tmp, "빈 표 폴더")], None, out, quiet=True)
        with open(os.path.join(out, "품질성적표_v4.6.json"), encoding="utf-8") as f:
            J = json.load(f)
        assert J["업종"]["C"]["본판 줄"] == 3 and J["읽은 표"]["BR11_A001"] == "표 없음"
        with open(os.path.join(out, "품질성적표_v4.6.md"), encoding="utf-8") as f:
            md = f.read()
        assert md.startswith("# 품질 성적표") and "불일치" in md and "오염" in md
        # 가짜 A001 표 → CSV → 거리(손 계산): 서울 10곳(중분류 10은 6곳, 11은 가림) · 부산 4곳(10만)
        d2, rw = os.path.join(tmp, "data2"), os.path.join(tmp, "raw2")
        os.makedirs(d2); os.makedirs(rw)
        open(os.path.join(d2, "SHA256SUMS.txt"), "w").close()
        row = lambda i, sido, mid: [f"가상-{i}", sido, mid, "x", MICRO, "개인기업", "1", "10", "1인", "5천만원 이하", "1년 이하", "", "남"]
        rows2 = [row(i, "서울", "10") for i in range(5)] + [row(i + 5, "서울", "미상") for i in range(5)] + [row(i + 10, "부산", "10") for i in range(4)]
        wcsv(os.path.join(d2, SECTORS["C"]["main"]), main_head, rows2, gz=True)
        a = lambda c1, reg, v: {"C1": c1, "C2_NM": reg, "C3_NM": "전체기업", "DT": v}
        with open(os.path.join(rw, "BR11_A001.json"), "w", encoding="utf-8") as f:
            json.dump([a("IM_C", "서울", "10"), a("IM_C_10", "서울", "6"), a("IM_C_11", "서울", "*"), a("IM_C", "부산", "4"), a("IM_C_10", "부산", "4")], f, ensure_ascii=False)
        # 4.6판 업종 복원 열: 서울 미상 5곳 중 1곳을 공표된 10으로(→ 6곳), 4곳은 미상 → A02r 0
        rec = [[f"가상-{i}", "10", "식료품", "원본유지"] for i in range(5)] + [["가상-5", "10", "식료품", REC_FILLED]] +               [[f"가상-{i}", "미상", "미상", "완전가림미상"] for i in range(6, 10)] + [[f"가상-{i + 10}", "10", "식료품", "원본유지"] for i in range(4)]
        wcsv(os.path.join(d2, SECTORS["C"]["ind_rec"]), ["번호", "복원_산업중분류_실험", "복원_산업이름_실험", "복원_구분"], rec, gz=True)
        # 입지계수 다시 계산: 서울·10 = (20/100)/(100/1000) = 2.0, 부산·10 = (5/50)/(100/1000) = 1.0. 일부러 틀린 줄 2개(값 다름 1, 미상인데 값 있음 1)
        lqv = ["2.5"] + ["2.0"] * 4 + ["1.0"] + [""] * 4 + ["1.0"] * 4
        wcsv(os.path.join(d2, SECTORS["C"]["scn"]), ["번호", "수위탁_실험", "내연차부품노출_실험", "시도업종입지계수_실험"],
             [[f"가상-{i}", "", "", v] for i, v in enumerate(lqv)], gz=True)
        E = {"00": (1000, 100), "11": (100, 20), "21": (50, 5)}
        for code in ["00"] + sorted(SIDO):
            tot, c10 = E.get(code, (10, 1))
            with open(os.path.join(rw, "S59_FS1101_" + code + ".json"), "w", encoding="utf-8") as f:
                json.dump([{"C1": code, "C2": "C", "ITM_ID": "T02", "DT": str(tot)}, {"C1": code, "C2": "C10", "ITM_ID": "T02", "DT": str(c10)}], f)
        R2 = run(d2, [rw], None, os.path.join(tmp, "out2"), quiet=True)
        cc = {c["id"]: c["거리 %p"] for c in R2["업종"]["C"]["비교"]}
        assert cc["C-A01"] == 0.0 and cc["C-A02"] == round(50 * 2 / 14, 2), cc   # |5−6|+|5−4| = 2 / 14곳
        assert cc["C-A02r"] == 0.0 and R2["업종"]["C"]["건강 지표"]["⑤ 되돌린 칸 수 · 칸 기업 수 최대 오차"] == [1, 0], cc
        assert R2["업종"]["C"]["k-marginal 요약"]["A·2차·기업 수"]["비교 수"] == 1   # A02만(A02r은 평균에 안 넣음)
        assert R2["업종"]["C"]["건강 지표"]["⑦ 시도업종입지계수_실험을 S59_FS1101 표로 다시 계산해 다른 줄"] == {"다른 줄": 2, "견준 줄": 14}
        # 관계 대장 대조
        lp = os.path.join(tmp, "ledger.json")
        with open(lp, "w", encoding="utf-8") as f:
            json.dump({"파일": [{"파일": SECTORS["C"]["main"], "열": [{"열": c} for c in main_head[:-1]]}]}, f, ensure_ascii=False)
        lc = ledger_check(lp, d)
        assert lc[SECTORS["C"]["main"]]["대장에 없는 열"] == ["대표자성별_기본통계"] and lc["대장에 없는 파일"] == [SECTORS["C"]["scn"]]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("자기 시험 통과")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="가상 기업 공개 4.6판 품질 성적표")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--data")
    ap.add_argument("--raw", action="append", default=[])
    ap.add_argument("--ledger")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.selftest:
        selftest(); sys.exit(0)
    if not (a.data and a.raw and a.out):
        ap.error("--data, --raw, --out 이 필요합니다")
    run(a.data, a.raw, a.ledger, a.out)
