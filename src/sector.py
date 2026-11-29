# -*- coding: utf-8 -*-
"""7단계: 제조업 밖의 업종 하나를 같은 방법으로 만들어 봄. 먼저 도매 및 소매업(G). 표준 라이브러리만 씀.
이 파일은 견줄 표(기업생멸행정통계의 그 업종 줄)의 값을 받기 전에 방법과 잣대를 적어 커밋함.

방법: 제조업과 같음(make_firms2.generate, 가려진 업종은 묶음, 매출 분포는 고치지 않음).
- 전국 그 업종의 규모·업력·조직형태 분포는 API로 받은 표(kosis_raw/BR11_A002 등 8개)에서 읽음.
  읽는 법이 맞는지는 제조업 줄을 읽어, 화면에서 옮긴 표로 만든 모형과 똑같은지로 확인함(check_parser).
- 전국 표에서 가려진 칸(도소매업은 소기업·중기업의 200~299인, 300~499인 칸)은 하나하나 풀지 않음. 소계에서 남는 기업 수·종사자 수를
  가려진 칸들에 나누지 않고, 남는 것의 평균 종사자 수가 드는 칸 하나에 모아 「모양」으로만 씀(중기업 67곳, 소기업 2곳).
- 큰 기업의 꼬리 모양은 기업활동조사의 그 업종 줄에서 어림함(업종 전체 값. 중분류마다 따로 잡히면 그것을 씀).
- 성향 열은 붙이지 않음(다음 단계).

잣대(견줄 표의 값을 받기 전에 정함). 견줄 표: 기업생멸행정통계 2024의 시도 × 그 업종 × 종사자 규모 / 매출액 규모별 기업 수.
- P1 종사자 규모(8칸): 「그 시도의 비율 − 전국의 비율」이 표와 어긋난 정도가 「지역 차이 없음」보다 작은 시도가
     17곳 가운데 13곳 이상이고, 17개 시도 평균도 작으면 통과.
- P2 매출액 규모(5칸): 같은 잣대.
- 둘 다 통과해야 다른 업종으로 넓힘. 하나라도 통과하지 못하면 넓히지 않고 보고함.
- 제조업에서는 같은 것을 결과를 본 뒤에 쟀고(종사자 17곳, 매출 16곳) 그래서 이번에는 미리 정함.
자기검사(검증 아님): 기업 수·종사자·매출 합계, 17개 시도 합의 칸별 비(만든 것 ÷ 기본통계 전국 표), 한 곳도 없는 칸.

8단계(2026-11-28, 숙박 및 음식점업 I. 견줄 표 BD_I_*의 값을 받기 전에 적어 커밋함. 도소매의 판정은 바꾸지 않음):
- 도소매를 뒤에 본 것(posthoc7.py): P1의 어긋남은 1인·2~4인 칸에 몰려 있었고, 기본통계가 시도별로 주는 소상공인 평균 종사자 수와
  기업생멸의 시도별 1인 기업 비율의 상관계수가 제조업 -0.90, 도소매 -0.10이었음. 도소매에서는 두 통계가 지역 차이를 달리 말함.
- 판정은 P1·P2 각각 셋 가운데 하나(평균은 반올림하지 않은 17개 시도 평균으로 견줌. 시도 수는 7단계처럼 시도별 값을
  소수 둘째 자리로 반올림해 세고, 같으면 작은 것으로 세지 않음):
    통과         = 어긋난 정도가 「지역 차이 없음」보다 작은 시도가 13곳 이상이고, 평균도 작음(7단계와 같은 잣대)
    통과 못 함   = 통과가 아니고, 「지역 차이 없음」의 평균이 3.0%p보다 큼(잡을 지역 차이가 있었는데 못 잡음)
    판정 불가    = 통과가 아니고, 「지역 차이 없음」의 평균이 3.0%p 이하(가려낼 힘 없음). 통과로 세지 않음
  3.0%p는 제조업(2.94)·도소매(2.90)에서 본 이 방법의 어긋난 정도라서, 도소매의 값을 본 뒤에 정한 수임.
  「지역 차이 없음」은 어긋난 정도가 자기 자신과 같아서 통과할 수 없음.
- 함께 내는 진단 D1(방법과 무관, 두 통계만으로 계산): 기본통계의 시도별 소상공인 평균 종사자 수와 기업생멸의 시도별 1인 기업 비율의 상관계수.
  -0.5보다 0에 가까우면 「두 통계가 이 업종의 지역 차이에서 맞지 않음」으로 읽고, P1이 통과가 아니어도 방법의 흠이라고 쓰지 않음.
  -0.5 이하인데 P1이 통과가 아니면 방법의 흠으로 읽음.
- 미리 적는 예상: 숙박 및 음식점업도 소상공인이 대부분이라 P1은 통과가 아닐 것, P2는 통과할 것.
- 이번 결과가 허락하는 것은 보고까지. 통과해도 전 산업 확대나 공개로 넘어가지 않음.

9단계(2026-11-28, 건설업 F. 견줄 표 BD_F_*의 값을 받기 전에 적어 커밋함. 앞 업종의 판정은 바꾸지 않음):
- 이미 열어 본 세 업종에서 본 것(diagnose9.py, 탐색): 칸의 평균 종사자 수를 맞출 때 전국 분포를 「구간 평균」으로 기울이면(지금 방법 A)
  큰 구간이 먼저 움직여 1인·2~4인의 지역 차이가 작게 나옴. 「구간 평균의 로그」로 기울이면(후보 B) 어긋난 정도가
  제조업 2.95 -> 2.16, 숙박·음식점 2.60 -> 2.38, 도소매 2.88 -> 2.88%p였고, A보다 가까운 시도는 14, 13, 9곳이었음.
  기본통계 자신의 전국 종사자 11칸과의 거리는 B가 세 업종 모두 A 이하였음(1.28 -> 1.24, 0.60 -> 0.53, 0.73 -> 0.38%p).
  B는 이 세 업종의 기업생멸 값을 보고 골랐으므로, 건설업이 B의 하나뿐인 독립 시험임. 후보는 B 하나만 시험함.
- 건설업을 A와 B로 같은 씨앗으로 만들어(파일 둘) 같은 표와 견줌.
- Q1(주 잣대, 고친 것이 나은가): 종사자 8칸의 어긋난 정도가 B에서 A보다 작은 시도가 17곳 가운데 13곳 이상이고
  (시도별 값은 소수 둘째 자리로 반올림해 견주고 같으면 세지 않음), 17개 시도 평균(반올림 전)도 B가 작으면 통과.
  D1이 -0.5보다 0에 가까우면 통과가 아니어도 「판정 불가」로 둠(두 통계가 맞지 않는 업종에서는 가려낼 수 없음).
- 지킴 조건: 기본통계 자신의 전국 종사자 11칸(중소기업)과의 거리가 B에서 A보다 0.10%p 넘게 커지면 Q1은 통과가 아님.
- P1·P2(넓히기 잣대)는 8단계와 같은 판정 셋으로 A와 B 각각에 냄. 숙박·음식점업은 B로도 11곳이었으므로,
  건설업의 P1은 방법보다 건설업의 지역 차이 크기에 달릴 것으로 봄(통과 여부를 미리 맞히지 않음).
- 미리 적는 예상: Q1은 통과할 것.
- 이번이 마지막 시험임. 잣대를 고쳐 가며 세 번째이므로 결과가 어떻든 여기서 멈추고 보고함.
- 이번 결과가 허락하는 것은 제안까지. Q1을 통과해도 공개한 제조업 판을 B로 바꾸지 않음(만든 사람의 결정). B를 공개 판에 쓰면
  제조업의 「17곳 모두 나음」은 검증이 아니라 「맞춘 표와의 대조」가 됨.

27단계(2026-11-29. 경제총조사 시도별 표와 J·M의 견줄 표 값을 받기 전에 적어 커밋함.
2판: 세 곳 외부 검토(지적 26개) 뒤 고침. 지적표 공개준비/외부검토/27단계/지적표_가상기업_27단계_빌려오기.md):
- 무엇을 고치나: 7~9단계 P1 어긋남의 69~89%가 「1인 : 2~4인」 나눔에서 나옴(posthoc_merge14.py, 이미 본 세 업종의 탐색).
- 빌려 오는 재료: 경제총조사 2020 「시∙도별/산업소분류별/종사자규모별 총괄」(101, DT_2KI2013_11, 11차 분류)의 그 업종 중분류별 사업체수 중 1명·2~4명.
  표(중분류마다): node kosis_fetch.mjs data 101 DT_2KI2013_11 2020 EC13_<업종>_<중분류> ALL <중분류> ALL itm=T10 prd=F (보고용 대분류: EC13_<업종>)
- 시도 오즈비 k(맨텔–헨젤 공통 오즈비, 중분류 구성 차이를 빼려고): 시도 r, 중분류 j마다 a=그 시도 1명, b=그 시도 2~4명, c=전국 1명, d=전국 2~4명, N=a+b+c+d.
  k_r = Σ_j (a·d/N) ÷ Σ_j (b·c/N). 네 값 가운데 하나라도 0·결측·가림(숫자가 아님)이면 그 중분류는 그 시도에서 뺌. 남는 중분류가 없으면 k=1(메모).
  k는 양의 유한수여야 함(아니면 멈춤). 상·하한 없음. 재료 표는 이것 하나만 쓰고 바꿔 가며 다시 하지 않음.
- 빌려 오는 법(B″, 검토 뒤 정함): 칸마다 지금 방법(A)대로 기울인 뒤, 1~4명 몫(앞 두 칸 합)은 그대로 두고 그 안의 「1인 : 2~4인」 오즈만 k배(make_firms2.shift_1).
  5인 이상 칸은 A와 같음. 평균의 작은 어긋남(가짜 k 0.8·1.25로 도소매에서 잰 것: 칸 평균의 4% 안팎)은 원래의 합계 맞추기가 구간 안에서 흡수.
  처음 안(바꾼 뒤 기울이기)은 가짜 k 점검에서 빌려 온 차이의 절반쯤을 지웠고, 1~4명을 묶어 기울이는 안은 5인 이상 몫을 2.6%p까지 밀어내서 쓰지 않음.
  업종 안 모든 중분류·모든 중소기업 규모 칸에 같은 k(1~4명은 거의 소상공인 칸). 큰 기업 칸과 매출 분포는 손대지 않음. emp_log=False(A·B 모두).
- 한계: 2020년(가상 기업은 2024년), 사업체 단위(기업 아님, 지사·분사무소), 2020→2024 행정구역 변화(군위군 등). 견줄 표(기업생멸 2024)와는 다른 통계.
- 시험 업종: 정보통신업(J), 전문 과학 및 기술 서비스업(M). 두 업종의 기업생멸 값은 아직 받지 않았음(받아 둔 BD 파일은 C·G·I·F뿐).
  만드는 재료(중소기업기본통계 BR11_*)는 전 업종이 이미 받아져 있음. 같은 씨앗으로 A와 B를 만들어 같은 견줄 표와 견줌.
- 차례: J·M을 판정해 커밋한 뒤에 이미 본 G·I·F에 B를 만들어 보고만 함(판정하지 않음, 방법을 고치지 않음).
- 판정 1 「B를 쓰나」(업종마다): 모두 맞아야 B를 씀
    (1) B가 A보다 가까운 시도 13곳 이상(P1 시도별 값을 소수 둘째 자리로 반올림해 견주고 같으면 세지 않음), (2) P1 평균(반올림 전) B < A,
    (3) 지킴: 기본통계 자신의 전국 종사자 11칸과의 거리 B ≤ A + 0.10%p, (4) 지킴: 1~4명을 합친 7칸 P1 평균 B ≤ A + 0.10%p,
    (5) 지킴: 「목표 평균에 못 맞춘 칸」+「합계를 못 맞춘 칸」 수 B ≤ A.
- 판정 2 「업종을 넣나」(판정 1로 고른 방법 X로, 8단계의 P1·P2 판정 셋을 그대로 씀):
    판정 불가  = X의 P1이 「판정 불가」(지역 차이 없음 평균 3.0%p 이하). 이번 판에 넣지 않고, 잣대를 바꿔 다시 시험하지 않음.
    통과       = X의 P1이 「통과」이고 X의 P2가 「통과」 또는 「판정 불가」(판정 불가면 「매출의 시도 차이는 가려내지 못함」을 문서에 밝힘)
    통과 못 함 = 그 밖. D1·D2로 까닭을 가름.
  A·B 네 경우: B를 쓰고 B가 통과 -> B로 넣음 / B를 안 쓰고 A가 통과 -> A로 넣음(빌려 오기는 효과 없음으로 보고) / 그 밖 -> 넣지 않음.
- 보고만(판정에 안 씀): D1(8단계), D2 = 시도별 log k와 기업생멸 시도별 log(1인÷2~4인 오즈비)의 상관(경제총조사가 견줄 표와 같은 쪽을 가리키나),
  D3 = 가상 B의 시도별 오즈비 ÷ k(빌려 온 것이 남았나), 1인 칸 편차의 부호가 표와 같은 시도 수(A, B), 기업 수 가중 P1 평균(A, B),
  씨앗 5개(기본 씨앗 + 1~4)의 P1 「더 가까운 시도」와 「B가 A보다 가까운 시도」 범위. 판정은 기본 씨앗 하나로 함.
- 잣대는 7~9단계 그대로라 한계도 그대로: 차이가 몇 시도에 몰린 업종은 완전히 맞혀도 13곳을 못 넘을 수 있고, 3.0%p 규칙은 시도 차이가 작은 업종을 판정 불가로 둠.
- 판정 뒤: 넣는 업종은 4.0판 후보. 공개는 만든 사람이 확인한 뒤에만.
- 미리 적는 예상: 맞히지 않음.
- 실행: python sector.py make J ; python sector.py make J ec ; (견줄 표 받은 뒤) python sector.py judge J ; python sector.py judge J ec ; python sector.py s27 J

29단계(2026-11-29, 4.0판 뒤. 다음에 새로 시험하는 업종부터 씀. 이미 판정한 C·G·I·F·J·M에는 소급하지 않음):
- 까닭: 27단계에서 「17곳 중 13곳」 경계의 판정이 씨앗에 따라 갈렸음(M 매출 13·11·13·13·13, J 매출 12·12·13·15·12, I 종사자 11·13·14·13·13).
- 씨앗 다섯(고정, 모든 업종 같음): seed_add 0(기본)·1·2·3·4. 시도 k의 씨앗은 SEED7 + k + 1000 × seed_add. 지금 방법(A)만.
  같은 견줄 표, 같은 P1·P2와 8단계의 판정 셋. 한 업종은 같은 표로 한 번만 시험함(씨앗을 바꿔 다시 돌려 고르지 않음).
- 씨앗 하나의 통과 = 그 씨앗의 P1이 「통과」이고 P2가 「통과」 또는 「판정 불가(가려낼 힘 없음)」.
- 업종 판정
    통과       = 기본 씨앗이 통과하고, 다섯 가운데 넷 이상 통과
    판정 불가  = 통과가 아니고, 떨어진 씨앗들의 P1이 「판정 불가」
    통과 못 함 = 그 밖
  (8단계 판정은 「통과」를 먼저 보고, 통과가 아닐 때만 「지역 차이 없음」 3.0%p 이하면 「판정 불가」로 둠. 그래서 한 업종 안에서 씨앗마다
   「통과」와 「판정 불가」가 섞일 수 있음(건설업이 그랬음). 떨어진 씨앗들의 P1 판정은 견줄 표만으로 정해지므로 모두 같아야 하고, 다르면 멈춤.)
  기본 씨앗을 요구하는 까닭: 공개하는 파일은 기본 씨앗의 판 하나라, 떨어진 판을 내지 않고 통과한 씨앗을 골라 내지도 않으려고.
  「넷 이상」(검토 뒤 셋에서 올림): 기본 씨앗을 요구하면 「셋」은 나머지 넷 중 둘이라 경계 업종을 거르는 힘이 약함.
- 재는 것은 같은 표·같은 방법에서 난수만 바꾼 흔들림뿐임(표나 방법의 오차는 재지 않음).
- 쓰는 곳: 다음에 새로 시험하는 업종, 그리고 이미 판정한 업종이라도 새 연도 표로 다시 시험할 때. 이미 판정한 업종을 같은 표로 다시 판정하지 않음.
- 보고만: 씨앗별 P1·P2 시도 수와 평균, 통과한 씨앗 가운데 가장 적은 시도 수.
- 이미 판정한 업종에 대 본 것(보고만, 판정을 바꾸지 않음): 전문·과학·기술 서비스업은 다섯 중 넷 통과·기본 통과라 이 규칙으로도 통과.
  정보통신업·숙박음식점업은 기본 씨앗이 떨어져 통과 못 함, 도소매·건설은 판정 불가.
- 실행: python sector.py make L ; python sector.py judge L ; (그 뒤) python sector.py s29 L

실행: python sector.py check      (읽는 법 확인: 제조업 줄이 화면에서 옮긴 표와 같은가)
      python sector.py make G     (만들고 자기검사. 견줄 표 없이 돌아감)
      python sector.py judge G    (견줄 표를 받은 뒤)
      python sector.py make F log / judge F log   (9단계 후보 B)
      python sector.py q1 F       (A와 B의 짝 비교)
"""
import collections, csv, io, json, math, os, random, sys, time
import make_firms as m
import make_firms2 as g
import validate2 as v
import all_regions as a
import make_firms3 as f3

SECTORS = {"C": ("제조업", None),
           "G": ("도매 및 소매업", {"45": "자동차·부품 판매", "46": "도매·상품 중개", "47": "소매(자동차 제외)"}),
           "I": ("숙박 및 음식점업", {"55": "숙박", "56": "음식점·주점"}),
           "F": ("건설업", {"41": "종합 건설", "42": "전문직별 공사"}),
           "J": ("정보통신업", {"58": "출판", "59": "영상·오디오 기록물 제작·배급", "60": "방송", "61": "우편·통신",
                               "62": "컴퓨터 프로그래밍·시스템 통합·관리", "63": "정보서비스"}),
           "M": ("전문 과학 및 기술 서비스업", {"70": "연구개발", "71": "전문 서비스", "72": "건축기술·엔지니어링·기타 과학기술 서비스",
                                              "73": "기타 전문·과학·기술 서비스"})}
VARIANT = {"": "", "log": "_로그", "ec": "_경제총조사"}


def ec_odds(letter, memo=None):
    """27단계: 경제총조사 2020 중분류별 표로 시도별 맨텔–헨젤 공통 오즈비 k(1명 대 2~4명, 그 시도 대 전국)."""
    cnt = collections.defaultdict(dict)   # (시도, 중분류) -> {"1": 값, "2": 값}
    for code in SECTORS[letter][1]:
        for r in v.load("EC13_%s_%s" % (letter, code)):
            if r["ITM_ID"] == "T10" and r["C3"] in ("1", "2"):
                try:
                    x = float(r["DT"])
                except ValueError:
                    x = None   # 가림·결측
                cnt[(a.short(r["C1_NM"]), code)][r["C3"]] = x
    regs = sorted({reg for reg, _ in cnt if reg != "전국"})
    out = {}
    for reg in regs:
        num = den = 0.0
        used = 0
        for code in SECTORS[letter][1]:
            x, y = cnt.get((reg, code), {}), cnt.get(("전국", code), {})
            vals = [x.get("1"), x.get("2"), y.get("1"), y.get("2")]
            if any(t is None or t <= 0 for t in vals):
                continue
            aa, bb, cc, dd = vals
            nn = aa + bb + cc + dd
            num += aa * dd / nn; den += bb * cc / nn; used += 1
        k = num / den if used else 1.0
        assert k > 0 and k == k and k != float("inf"), (reg, k)
        out[reg] = k
        if memo is not None and used < len(SECTORS[letter][1]):
            memo.append([reg, "쓴 중분류 %d/%d" % (used, len(SECTORS[letter][1]))])
    return out


GROUP_ROW = {"중소기업": 0, "소기업소계": 1, "소상공인": 2, "소기업(소상공인 제외)": 3, "중기업": 4}
A007_GROUPS = [("T012", ["T%03d" % i for i in range(13, 24)]), ("T0211", ["T0222", "T0233"] + ["T%03d" % i for i in range(24, 33)]),
               ("T033", ["T%03d" % i for i in range(34, 45)]), ("T045", ["T%03d" % i for i in range(46, 57)]), ("T057", ["T%03d" % i for i in range(58, 69)])]
SEED7 = m.SEED + 7


def raw(table, letter):
    """한 업종의 줄을 {항목 코드: (이름, 값 글자)}로. 코드 차례는 표의 차례."""
    out = collections.OrderedDict()
    for r in v.load("BR11_" + table):
        if r["C1_NM"].startswith(letter + ".") or r["C1_NM"].startswith(letter + " "):
            out[r["C2"]] = (r["C2_NM"].strip(), r["DT"])
    assert out, (table, letter)
    return out


def groups_by_name(table, letter, bins):
    """종사자 규모 표: 묶음 이름 줄 다음에 그 묶음의 칸이 이어짐. -> {줄 번호: [소계, 칸…]}(없는 칸은 0)."""
    rows, cur = {}, None
    for code, (name, val) in sorted(raw(table, letter).items()):
        if name in GROUP_ROW:
            cur = GROUP_ROW[name]
            rows[cur] = [val] + ["0"] * len(bins)
        else:
            rows[cur][1 + bins.index(name)] = val
    return [rows[i] for i in range(5)]


def groups_by_total(table, letter, bins, totals=None):
    """매출액 규모 표: 묶음 줄이 모두 「소계」라 이름으로 못 가림. 소계가 totals(줄 번호별 기업 수)와 같은 줄로 정함.
    totals가 없으면(종사자 수·매출액 표) 기업 수 표에서 정한 코드 차례를 그대로 씀. -> (줄들, {묶음 코드: 줄 번호})"""
    chunks, cur = [], None
    for code, (name, val) in sorted(raw(table, letter).items()):
        if name == "소계":
            cur = [code, [val] + ["0"] * len(bins)]
            chunks.append(cur)
        else:
            cur[1][1 + bins.index(name)] = val
    assert len(chunks) == 5
    if isinstance(totals, dict):
        order = totals
    else:
        order = {}
        for code, row in chunks:
            hit = [i for i, t in enumerate(totals) if str(t) == row[0] and i not in order.values()]
            assert hit, ("소계가 맞는 묶음이 없음", table, row[0])
            order[code] = hit[0]
    rows = {order[code]: row for code, row in chunks}
    return [rows[i] for i in range(5)], order


def fill_masked(T, tabs=("A003", "B003", "C003"), names=m.EMP, lo=g.EMP_LO, hi=g.EMP_HI, slack=1):
    """규모 표의 가려진 칸: 소계에서 남는 것을 그 평균(종사자 수 또는 매출)이 드는 칸 하나에 모음(풀어서 나누지 않음). -> 메모
    27단계: 매출 표(A004·B004·C004)에도 씀(slack=0, 구간은 (아래, 위])."""
    memo, k = [], len(names)
    for i in range(5):
        rows = [T[t][i] for t in tabs]
        masked = [j for j in range(1, k + 1) if rows[0][j] == "*"]
        assert all([j for j in range(1, k + 1) if r[j] == "*"] == masked for r in rows), "세 표의 가려진 칸이 다름"
        if not masked:
            continue
        left = [float(r[0]) - sum(float(x) for j, x in enumerate(r) if j and j not in masked) for r in rows]
        mean = left[1] / left[0] if left[0] else 0
        hit = [j for j in masked if lo[j - 1] <= mean and (hi[j - 1] is None or mean <= hi[j - 1] + slack)]
        put = hit[0] if hit else masked[0]
        for r, x in zip(rows, left):
            for j in masked:
                r[j] = str(round(x)) if j == put else "0"
        memo.append({"표": tabs[0], "줄": i, "가려진 칸": [names[j - 1] for j in masked], "남는 기업 수": round(left[0]), "모은 칸": names[put - 1]})
    return memo


def fill_org(rows):
    """27단계: 조직형태 표 [이름, 소계, 개인, 법인]의 가린 칸을 묶음 사이 합으로 채움. 끝까지 남으면 중소기업외 개인 = 0. -> 메모"""
    by = {r[0]: r for r in rows}
    if not any("*" in r for r in rows):
        return []
    eqs = [("전체기업", "중소기업", "중소기업외"), ("중소기업", "소기업", "중기업"), ("소기업", "소상공인", "소상공인제외")]
    val = lambda r, c: None if r[c] == "*" else int(r[c])
    def settle():
        moved = True
        while moved:
            moved = False
            for r in rows:   # 한 줄: 소계 = 개인 + 법인
                if (val(r, 2) is None) != (val(r, 3) is None):
                    c, d = (2, 3) if val(r, 2) is None else (3, 2)
                    r[c] = str(int(r[1]) - int(r[d])); moved = True
            for c in (2, 3):
                for p, x, y in eqs:
                    vs = [val(by[n], c) for n in (p, x, y)]
                    if vs.count(None) == 1:
                        i = vs.index(None)
                        pv, xv, yv = vs
                        by[(p, x, y)[i]][c] = str(xv + yv if i == 0 else pv - yv if i == 1 else pv - xv)   # 부모 = 두 자식의 합
                        moved = True
    settle()
    assumed = []
    if any("*" in r for r in rows):
        by["중소기업외"][2], by["중소기업외"][3] = "0", by["중소기업외"][1]
        assumed.append("중소기업외 개인기업 = 0")
        settle()
    assert not any("*" in r for r in rows) and all(int(r[2]) >= 0 and int(r[3]) >= 0 for r in rows), ("조직형태 가린 칸을 채우지 못함", rows)
    return [{"표": "A002", "채운 묶음": "묶음 사이 합", "가정": assumed}]


def load_T(letter):
    """화면에서 옮긴 표(make_firms.load)와 같은 꼴의 표 묶음을 API로 받은 표에서 만듦."""
    T = {}
    for t in ("A003", "B003", "C003"):
        T[t] = groups_by_name(t, letter, m.EMP)
    T["_가려진 칸 처리"] = fill_masked(T)
    n_tot = [int(float(r[0])) for r in T["A003"]]
    T["A004"], order = groups_by_total("A004", letter, m.SALES, n_tot)
    for t in ("B004", "C004"):
        T[t], _ = groups_by_total(t, letter, m.SALES, order)
    T["_가려진 칸 처리"] += fill_masked(T, ("A004", "B004", "C004"), m.SALES, g.SAL_LO, g.SAL_HI, 0)
    d, rows = raw("A007", letter), {}
    for head, cells in A007_GROUPS:
        rows[GROUP_ROW[d[head][0]]] = [d[head][1]] + [d[c][1] if c in d else "0" for c in cells]
    T["A007"] = [rows[i] for i in range(5)]
    # 조직형태: (소계, 개인, 법인) 일곱 묶음. 어느 기업규모인지는 소계를 기업수 표의 전국 값과 맞춰 정함
    nat = br11("A001", letter)["전국"]["C"]
    T["A002"] = []
    for kind, val in raw("A002", letter).values():   # 0곳인 줄은 표에 없음(숙박·음식점업의 큰 기업에는 개인기업 줄이 없음) -> 소계 줄에서 묶음을 새로 엶
        if kind == "소계":
            name = [k for k, x in nat.items() if x is not None and str(x) == val]
            assert len(name) == 1, ("조직형태 묶음을 정하지 못함", val)
            T["A002"].append([name[0], val, "0", "0"])
        else:
            T["A002"][-1][{"개인기업": 2, "법인기업": 3}[kind]] = val
    T["_가려진 칸 처리"] += fill_org(T["A002"])
    assert len(T["A002"]) == 7 and all(int(r[1]) == int(r[2]) + int(r[3]) for r in T["A002"]), "조직형태 표의 소계가 맞지 않음"
    return T


def br11(table, letter, codes=None):
    """시도 × 중분류 × 기업규모 표 -> {시도: {중분류 코드 또는 "C"(그 업종 계): {칸: 값}}}. 만드는 함수가 계를 "C"로 찾음."""
    out = {}
    for r in v.load("BR11_" + table):
        dims = {r["C%d_OBJ_NM" % i]: r["C%d_NM" % i] for i in (1, 2, 3)}
        reg, ind, size = dims["지역별"], dims["산업별(11차)중분류별"], dims["기업규모별"]
        code = "C" if ind.startswith(letter + ".") else ind[:2] if codes and ind[:2] in codes else None
        if code is None or size not in a.COLS:
            continue
        row = out.setdefault(a.short(reg), {}).setdefault(code, dict.fromkeys(m.A1, 0))
        row[a.COLS[size]] = None if r["DT"] == "*" else int(float(r["DT"]))
    return out


def check_parser():
    """읽는 법 확인: 제조업 줄을 API 표에서 읽어 만든 모형이, 화면에서 옮긴 표로 만든 모형과 같은가."""
    old, new = m.Model(m.load()), m.Model(load_T("C"))
    for key in ("emp_n", "emp_sum", "sal_n", "sal_sum", "emp_by_sal", "sal_by_emp", "age_n", "org", "rho"):
        assert getattr(old, key) == getattr(new, key), key
    print("ok: 제조업 줄이 화면에서 옮긴 표와 같음")


def setup(letter):
    name, names = SECTORS[letter]
    m.NAMES = names   # 만드는 함수가 업종 이름을 여기서 찾음(이 스크립트 안에서만 바꿈)
    model = m.Model(load_T(letter))
    N, E, S = (br11(t, letter, names) for t in ("A001", "B001", "C001"))
    regions = sorted(r for r in N if r != "전국")
    for reg in regions:
        for code in names:
            for tab in (N, E, S):
                tab[reg].setdefault(code, dict.fromkeys(m.A1, 0))
    return name, names, model, N, E, S, regions


def make(letter, variant="", seed_add=0):
    t0 = time.time()
    log, suf = variant == "log", VARIANT[variant] + ("_s%d" % seed_add if seed_add else "")
    k_memo = []
    odds = ec_odds(letter, k_memo) if variant == "ec" else {}
    name, names, model, N, E, S, regions = setup(letter)
    shapes = g.big_firm_shape(letter, list(names))
    out = "가상기업_%s_2024%s.csv" % (name.replace(" ", ""), suf)
    path = os.devnull if seed_add else os.path.join(m.HERE, out)   # 씨앗 보고용은 csv를 남기지 않음
    s8, e11 = collections.defaultdict(lambda: [0] * 8), collections.defaultdict(lambda: [0] * 11)
    g8, g5 = collections.defaultdict(lambda: [0] * 8), collections.defaultdict(lambda: [0] * 5)   # 견줄 칸(큰 기업 포함)
    tot, notes_all, bundles, serial = [0, 0, 0], {}, {}, 0
    with io.open(path, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=f3.COLS)
        w.writeheader()
        for k, reg in enumerate(regions):
            firms, _, _, notes, _ = g.generate(rows3=(N[reg], E[reg], S[reg]), seed=SEED7 + k + 1000 * seed_add, region=reg, unknown=True, model=model, shapes=shapes, emp_log=log, emp_odds=odds.get(reg) if variant == "ec" else None)
            random.Random(SEED7 + k).shuffle(firms)
            for f in firms:
                serial += 1
                f["번호"] = "가상-%s-%07d" % (letter, serial)
                e, s = f["종사자수"], f["매출액_백만원"]
                tot[0] += 1; tot[1] += e; tot[2] += s
                g8[reg][v.grid_emp(e)] += 1
                g5[reg][v.grid_sal(s / 100)] += 1
                if f["기업규모"] not in f3.BIG:
                    s8[reg][g.sal_bin(s / 100)] += 1
                    e11[reg][g.emp_bin(e)] += 1
            w.writerows(firms)
            notes_all[reg] = {key: notes[key] for key in ("목표 평균에 못 맞춘 칸", "합계를 못 맞춘 칸", "가려져 만들지 못한 업종", "다시 뽑은 칸") if notes[key]}
            bundles[reg] = notes.get("업종 미상 묶음")
            print(reg, len(firms), round(time.time() - t0), flush=True)
    col = lambda d, n: [sum(d[reg][j] for reg in regions) for j in range(n)]
    n_sme = sum(sum(x) for x in s8.values())
    ratio = lambda got, nat: [round(x / (y * n_sme / sum(nat)), 3) if y else None for x, y in zip(got, nat)]

    def signal(d, n):   # 가상 쪽만으로 본 지역 차이의 크기: 시도별 50·Σ|시도 − 전국|의 평균(%p)
        nat = v.share(col(d, n))
        return round(sum(50 * sum(abs(x - y) for x, y in zip(v.share(d[reg]), nat)) for reg in regions) / len(regions), 2)
    check = {
        "업종": name, "파일": out, "경제총조사 오즈비(시도별)": {r: round(x, 4) for r, x in odds.items()}, "오즈비 메모": k_memo, "전국 표의 가려진 칸 처리": model.T["_가려진 칸 처리"], "큰 기업 모양(업종 전체) [꼬리 지수, 크기–매출]": [round(x, 3) for x in shapes[1]], "중분류 따로 모양을 잡은 수": shapes[2],
        "만든 기업 수": tot[0], "표의 기업 수": N["전국"]["C"]["전체기업"], "종사자 합": tot[1], "표의 종사자": E["전국"]["C"]["전체기업"],
        "매출 합(억원)": tot[2] // 100, "표의 매출(억원)": S["전국"]["C"]["전체기업"],
        "매출 8칸": m.SALES, "매출 8칸: 만든 것 ÷ 표": ratio(col(s8, 8), model.sal_n[0]),
        "매출 8칸 기업 수_[만든 것, 표]": [col(s8, 8), [round(x) for x in model.sal_n[0]]],
        "종사자 11칸": m.EMP, "종사자 11칸: 만든 것 ÷ 표": ratio(col(e11, 11), model.emp_n[0]),
        "종사자 11칸 기업 수_[만든 것, 표]": [col(e11, 11), [round(x) for x in model.emp_n[0]]],
        "매출 8칸에서 0곳인 시도와 칸": [[reg, m.SALES[j]] for reg in regions for j in range(8) if s8[reg][j] == 0],
        "칸 메모 개수": {key: sum(len(x.get(key, [])) for x in notes_all.values()) for key in ("목표 평균에 못 맞춘 칸", "합계를 못 맞춘 칸", "가려져 만들지 못한 업종", "다시 뽑은 칸")},
        "칸 메모": notes_all, "업종 미상 묶음": bundles,
        "가상 쪽 지역 차이의 크기(%p)_[종사자 8칸, 매출 5칸]": [signal(g8, 8), signal(g5, 5)],
        "견줄 칸_시도별 종사자 8칸": {reg: g8[reg] for reg in regions}, "견줄 칸_시도별 매출 5칸": {reg: g5[reg] for reg in regions},
    }
    io.open(os.path.join(m.HERE, "만든결과7_%s_자기검사.json" % (letter + suf)), "w", encoding="utf-8").write(json.dumps(check, ensure_ascii=False, indent=1))
    print("ok", tot[0], round(time.time() - t0), flush=True)


def judge(letter, variant="", seed_add=0):
    tag = letter + VARIANT[variant] + ("_s%d" % seed_add if seed_add else "")
    check = json.load(io.open(os.path.join(m.HERE, "만든결과7_%s_자기검사.json" % tag), encoding="utf-8"))
    out = {}
    for label, key, src, mapping, k in (("P1 종사자 규모", "견줄 칸_시도별 종사자 8칸", "BD_%s_종사자규모_기업수" % letter, v.BD_EMP, 8),
                                        ("P2 매출액 규모", "견줄 칸_시도별 매출 5칸", "BD_%s_매출액규모_기업수" % letter, v.BD_SAL, 5)):
        bd, syn = a.bd_all(src, mapping, k), check[key]
        regions = sorted(syn)
        nat_b = v.share(bd["전국"])
        nat_s = v.share([sum(syn[r][j] for r in regions) for j in range(k)])
        miss, none, direct = {}, {}, {}
        for reg in regions:
            d_b = [x - y for x, y in zip(v.share(bd[reg]), nat_b)]
            d_s = [x - y for x, y in zip(v.share(syn[reg]), nat_s)]
            miss[reg] = round(50 * sum(abs(x - y) for x, y in zip(d_s, d_b)), 2)
            none[reg] = round(50 * sum(abs(x) for x in d_b), 2)
            direct[reg] = v.dist(v.share(syn[reg]), v.share(bd[reg]))
        wins = sum(miss[r] < none[r] for r in regions)
        mean = lambda d: round(sum(d.values()) / len(d), 2)
        raw_none = sum(50 * sum(abs(x - y) for x, y in zip(v.share(bd[r]), nat_b)) for r in regions) / len(regions)
        raw_miss = sum(50 * sum(abs((s1 - s0) - (b1 - b0)) for s1, s0, b1, b0 in zip(v.share(syn[r]), nat_s, v.share(bd[r]), nat_b)) for r in regions) / len(regions)
        ok = wins >= 13 and raw_miss < raw_none
        if label.startswith("P1"):   # 진단 D1: 방법과 무관. 두 통계가 이 업종의 지역 차이에서 맞는가
            N, E = br11("A001", letter), br11("B001", letter)
            xs, ys = [E[r]["C"]["소상공인"] / N[r]["C"]["소상공인"] for r in regions], [v.share(bd[r])[0] for r in regions]
            mx, my = sum(xs) / 17, sum(ys) / 17
            d1 = round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5, 3)
            out["D1 기본통계 소상공인 평균 종사자 수와 기업생멸 1인 기업 비율의 상관계수"] = d1
            out["D1 읽기"] = "두 통계가 이 업종의 지역 차이에서 맞지 않음" if d1 > -0.5 else "두 통계가 맞음"
        out[label] = {"어긋난 정도 평균(반올림 전)": raw_miss, "판정(8단계 잣대)": "통과" if ok else "통과 못 함" if raw_none > 3.0 else "판정 불가(가려낼 힘 없음)",
                      "어긋난 정도 평균_[지역 차이 없음, 이 자료]": [mean(none), mean(miss)], "지역 차이 없음보다 작은 시도 수": wins, "시도 수": len(regions),
                      "통과": wins >= 13 and mean(miss) < mean(none), "표와의 거리 평균(참고)": mean(direct),   # "통과"는 7단계 잣대 그대로(반올림한 값). 도소매의 판정은 이것
                      "전국끼리의 거리(참고)": v.dist(nat_s, nat_b), "시도별_[지역 차이 없음, 이 자료]": {r: [none[r], miss[r]] for r in regions}}
    out["둘 다 통과"] = all(x["통과"] for x in out.values() if isinstance(x, dict))
    io.open(os.path.join(m.HERE, "검증7_%s.json" % tag), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok")


def q1(letter):
    """9단계 Q1: 같은 씨앗으로 만든 A(지금 방법)와 B(로그 기울이기)의 짝 비교. 잣대는 맨 위 글."""
    load = lambda kind, tag: json.load(io.open(os.path.join(m.HERE, "%s7_%s%s.json" % (kind, tag, "_자기검사" if kind == "만든결과" else "")), encoding="utf-8"))
    A, B = load("검증", letter), load("검증", letter + "_로그")
    key = "P1 종사자 규모"
    ra, rb = A[key]["시도별_[지역 차이 없음, 이 자료]"], B[key]["시도별_[지역 차이 없음, 이 자료]"]
    wins = sum(rb[r][1] < ra[r][1] for r in ra)
    ma, mb = A[key]["어긋난 정도 평균(반올림 전)"], B[key]["어긋난 정도 평균(반올림 전)"]

    def own(tag):   # 기본통계 자신의 전국 종사자 11칸(중소기업)과의 거리(%p)
        got, want = load("만든결과", tag)["종사자 11칸 기업 수_[만든 것, 표]"]
        return 50 * sum(abs(x - y) for x, y in zip(v.share(got), v.share(want)))
    oa, ob = own(letter), own(letter + "_로그")
    d1 = [x for k, x in A.items() if k.startswith("D1 기본")][0]
    ok = wins >= 13 and mb < ma and ob <= oa + 0.10
    out = {"B가 A보다 가까운 시도 수": wins, "시도 수": len(ra), "어긋난 정도 평균_[A, B]": [round(ma, 2), round(mb, 2)],
           "기본통계 전국 11칸과의 거리(%p)_[A, B]": [round(oa, 2), round(ob, 2)], "지킴 조건(B가 0.10%p 넘게 커지지 않음)": ob <= oa + 0.10,
           "D1": d1, "Q1 판정": "통과" if ok else "판정 불가(두 통계가 맞지 않음)" if d1 > -0.5 else "통과 못 함",
           "넓히기 잣대_[A, B]": {k: [A[k]["판정(8단계 잣대)"], B[k]["판정(8단계 잣대)"]] for k in A if k.startswith("P")},
           "시도별 어긋난 정도_[A, B]": {r: [ra[r][1], rb[r][1]] for r in ra}}
    io.open(os.path.join(m.HERE, "검증9_%s_짝비교.json" % letter), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("ok")


def s27(letter, seeds=4):
    """27단계 판정(맨 위 글 2판). 기본 씨앗의 A·B를 만들어 둔 뒤(make J, make J ec) 부름. judge와 씨앗 보고는 여기서 돌림."""
    for var in ("", "ec"):
        judge(letter, var)
    load = lambda kind, tag: json.load(io.open(os.path.join(m.HERE, "%s7_%s%s.json" % (kind, tag, "_자기검사" if kind == "만든결과" else "")), encoding="utf-8"))
    bd = a.bd_all("BD_%s_종사자규모_기업수" % letter, v.BD_EMP, 8)
    regs = sorted(r for r in bd if r != "전국")
    nat_b = v.share(bd["전국"])
    m7 = lambda x: [x[0] + x[1]] + list(x[2:])

    def stats(tag):
        J_, C_ = load("검증", tag), load("만든결과", tag)
        p1 = J_["P1 종사자 규모"]
        syn = C_["견줄 칸_시도별 종사자 8칸"]
        nat_s = v.share([sum(syn[r][i] for r in regs) for i in range(8)])
        miss7 = sum(50 * sum(abs((s1 - s0) - (b1 - b0)) for s1, s0, b1, b0 in zip(v.share(m7(syn[r])), v.share(m7(nat_s)), v.share(m7(bd[r])), v.share(m7(nat_b)))) for r in regs) / len(regs)
        got, want = C_["종사자 11칸 기업 수_[만든 것, 표]"]
        own = 50 * sum(abs(x - y) for x, y in zip(v.share(got), v.share(want)))
        memo = C_["칸 메모 개수"]
        w = {r: sum(bd[r]) for r in regs}
        wmean = sum(w[r] * p1["시도별_[지역 차이 없음, 이 자료]"][r][1] for r in regs) / sum(w.values())
        sign = sum((v.share(syn[r])[0] - nat_s[0]) * (v.share(bd[r])[0] - nat_b[0]) > 0 for r in regs)
        odds = {r: (syn[r][0] / syn[r][1]) / (nat_s[0] / nat_s[1]) if syn[r][1] and nat_s[1] else None for r in regs}
        return {"P1": p1, "P2": J_["P2 매출액 규모"], "7칸": miss7, "11칸": own, "못 맞춘 칸": memo["목표 평균에 못 맞춘 칸"] + memo["합계를 못 맞춘 칸"],
                "가중 평균": wmean, "1인 부호 같은 시도": sign, "가상 오즈비": odds, "D1": [x for k, x in J_.items() if k.startswith("D1 기본")][0]}
    A, B = stats(letter), stats(letter + "_경제총조사")
    ra, rb = A["P1"]["시도별_[지역 차이 없음, 이 자료]"], B["P1"]["시도별_[지역 차이 없음, 이 자료]"]
    wins = sum(rb[r][1] < ra[r][1] for r in regs)
    use_b = {"(1) B가 A보다 가까운 시도 13곳 이상": wins >= 13, "(2) P1 평균 B < A": B["P1"]["어긋난 정도 평균(반올림 전)"] < A["P1"]["어긋난 정도 평균(반올림 전)"],
             "(3) 전국 11칸 거리 B ≤ A + 0.10": B["11칸"] <= A["11칸"] + 0.10, "(4) 7칸 P1 평균 B ≤ A + 0.10": B["7칸"] <= A["7칸"] + 0.10,
             "(5) 못 맞춘 칸 B ≤ A": B["못 맞춘 칸"] <= A["못 맞춘 칸"]}
    X = B if all(use_b.values()) else A
    p1, p2 = X["P1"]["판정(8단계 잣대)"], X["P2"]["판정(8단계 잣대)"]
    if p1.startswith("판정 불가"):
        verdict = "판정 불가"
    elif p1 == "통과" and (p2 == "통과" or p2.startswith("판정 불가")):
        verdict = "통과"
    else:
        verdict = "통과 못 함"
    k = load("만든결과", letter + "_경제총조사")["경제총조사 오즈비(시도별)"]
    lb = {r: math.log((bd[r][0] / bd[r][1]) / (nat_b[0] / nat_b[1])) for r in regs if bd[r][0] and bd[r][1]}
    lk = {r: math.log(k[r]) for r in regs if r in k}
    both = [r for r in regs if r in lb and r in lk]
    corr = lambda xs, ys: (lambda mx, my: sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5)(sum(xs) / len(xs), sum(ys) / len(ys))
    d3 = [B["가상 오즈비"][r] / A["가상 오즈비"][r] / k[r] for r in regs if B["가상 오즈비"][r] and A["가상 오즈비"][r] and r in k]
    spread = {"A 더 가까운 시도": [], "B 더 가까운 시도": [], "B가 A보다 가까운 시도": []}
    for sd in range(1, seeds + 1):
        for var in ("", "ec"):
            make(letter, var, sd); judge(letter, var, sd)
        sa = load("검증", "%s_s%d" % (letter, sd))["P1 종사자 규모"]; sb = load("검증", "%s_경제총조사_s%d" % (letter, sd))["P1 종사자 규모"]
        spread["A 더 가까운 시도"].append(sa["지역 차이 없음보다 작은 시도 수"]); spread["B 더 가까운 시도"].append(sb["지역 차이 없음보다 작은 시도 수"])
        spread["B가 A보다 가까운 시도"].append(sum(sb["시도별_[지역 차이 없음, 이 자료]"][r][1] < sa["시도별_[지역 차이 없음, 이 자료]"][r][1] for r in regs))
    out = {"업종": SECTORS[letter][0], "판정 2 (업종을 넣나)": verdict, "쓴 방법": "B(경제총조사)" if X is B else "A(지금 방법)",
           "판정 1 (B를 쓰나)": use_b, "쓴 방법의 P1·P2": [p1, p2],
           "P1 평균_[지역 차이 없음, A, B]": [A["P1"]["어긋난 정도 평균_[지역 차이 없음, 이 자료]"][0], round(A["P1"]["어긋난 정도 평균(반올림 전)"], 3), round(B["P1"]["어긋난 정도 평균(반올림 전)"], 3)],
           "P1 더 가까운 시도_[A, B]": [A["P1"]["지역 차이 없음보다 작은 시도 수"], B["P1"]["지역 차이 없음보다 작은 시도 수"]], "B가 A보다 가까운 시도": wins,
           "P2_[A, B]": [A["P2"]["판정(8단계 잣대)"], B["P2"]["판정(8단계 잣대)"]],
           "지킴 값_[A, B]": {"전국 11칸 거리": [round(A["11칸"], 3), round(B["11칸"], 3)], "7칸 P1 평균": [round(A["7칸"], 3), round(B["7칸"], 3)], "못 맞춘 칸": [A["못 맞춘 칸"], B["못 맞춘 칸"]]},
           "보고: D1": B["D1"], "보고: D2 log k와 기업생멸 log 오즈비의 상관": round(corr([lk[r] for r in both], [lb[r] for r in both]), 3) if len(both) > 2 else None,
           "보고: D3 (B 오즈비 ÷ A 오즈비 ÷ k) 평균·최소·최대": [round(sum(d3) / len(d3), 3), round(min(d3), 3), round(max(d3), 3)] if d3 else None,
           "보고: 1인 칸 부호가 표와 같은 시도_[A, B]": [A["1인 부호 같은 시도"], B["1인 부호 같은 시도"]],
           "보고: 기업 수 가중 P1 평균_[A, B]": [round(A["가중 평균"], 3), round(B["가중 평균"], 3)],
           "보고: 씨앗 1~%d" % seeds: spread, "k(시도별)": k}
    io.open(os.path.join(m.HERE, "검증27_%s.json" % letter), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({x: y for x, y in out.items() if x != "k(시도별)"}, ensure_ascii=False))


OK29 = ("통과", "통과 못 함", "판정 불가(가려낼 힘 없음)")


def verdict29(rows):
    """rows: [(씨앗 번호, P1 판정, P2 판정)] 다섯, 씨앗 번호 0이 기본. -> 업종 판정(맨 위 29단계 글)."""
    assert len(rows) == 5 and sorted(sd for sd, _, _ in rows) == [0, 1, 2, 3, 4], "씨앗 다섯(0~4)이 하나씩 있어야 함"
    assert all(p1 in OK29 and p2 in OK29 for _, p1, p2 in rows), "판정 이름이 셋 가운데 하나가 아님"
    fail = {p1 for _, p1, _ in rows if p1 != "통과"}
    assert len(fail) <= 1, "떨어진 씨앗들의 P1 판정이 서로 다름(견줄 표만으로 정해져야 함)"
    ok = {sd: p1 == "통과" and p2 in ("통과", "판정 불가(가려낼 힘 없음)") for sd, p1, p2 in rows}
    if ok[0] and sum(ok.values()) >= 4:
        return "통과"
    return "판정 불가" if fail == {"판정 불가(가려낼 힘 없음)"} else "통과 못 함"


_P, _F, _N = OK29
assert verdict29([(i, _P, _P) for i in range(4)] + [(4, _F, _P)]) == "통과"
assert verdict29([(i, _P, _P) for i in range(3)] + [(3, _F, _P), (4, _F, _P)]) == "통과 못 함"   # 셋은 모자람
assert verdict29([(0, _F, _P)] + [(i, _P, _P) for i in range(1, 5)]) == "통과 못 함"              # 기본 씨앗이 떨어짐
assert verdict29([(i, _P, _N) for i in range(5)]) == "통과"                                        # P2 판정 불가는 통과로 셈
assert verdict29([(i, _N, _P) for i in range(5)]) == "판정 불가"
assert verdict29([(0, _N, _P), (1, _P, _P), (2, _N, _P), (3, _P, _P), (4, _P, _P)]) == "판정 불가"   # 건설업처럼 통과·판정 불가가 섞임
for bad in ([(i, _P, _P) for i in range(4)], [(0, _P, _P)] * 5, [(i, "판정 불가?", _P) for i in range(5)], [(0, _N, _P), (1, _F, _P), (2, _P, _P), (3, _P, _P), (4, _P, _P)]):
    try:
        verdict29(bad)
        raise SystemExit("잘못된 입력을 받음")
    except AssertionError:
        pass


def s29(letter, seeds=4):
    """29단계 판정. 기본 씨앗의 make·judge를 먼저 돌려 둠."""
    load = lambda tag: json.load(io.open(os.path.join(m.HERE, "검증7_%s.json" % tag), encoding="utf-8"))
    for sd in range(1, seeds + 1):
        make(letter, "", sd)
        judge(letter, "", sd)
    tags = [(0, letter)] + [(sd, "%s_s%d" % (letter, sd)) for sd in range(1, seeds + 1)]
    rows, detail = [], {}
    for sd, t in tags:
        d = load(t)
        p1, p2 = d["P1 종사자 규모"], d["P2 매출액 규모"]
        rows.append((sd, p1["판정(8단계 잣대)"], p2["판정(8단계 잣대)"]))
        detail[t] = {"P1_[판정, 더 가까운 시도, 평균]": [p1["판정(8단계 잣대)"], p1["지역 차이 없음보다 작은 시도 수"], round(p1["어긋난 정도 평균(반올림 전)"], 3)],
                     "P2_[판정, 더 가까운 시도, 평균]": [p2["판정(8단계 잣대)"], p2["지역 차이 없음보다 작은 시도 수"], round(p2["어긋난 정도 평균(반올림 전)"], 3)]}
    passed = [t for (sd, p1, p2), (_, t) in zip(rows, tags) if p1 == "통과" and p2 in ("통과", "판정 불가(가려낼 힘 없음)")]
    out = {"업종": SECTORS[letter][0], "29단계 판정": verdict29(rows), "통과한 씨앗 수(다섯 가운데)": len(passed),
           "기본 씨앗": rows[0], "보고: 통과한 씨앗의 가장 적은 시도 수_[P1, P2]": [min((detail[t]["P1_[판정, 더 가까운 시도, 평균]"][1] for t in passed), default=None),
                                                                       min((detail[t]["P2_[판정, 더 가까운 시도, 평균]"][1] for t in passed), default=None)],
           "씨앗별": detail}
    io.open(os.path.join(m.HERE, "검증29_%s.json" % letter), "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "씨앗별"}, ensure_ascii=False))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "check":
        check_parser()
    elif cmd == "q1":
        q1(sys.argv[2])
    elif cmd == "s29":
        s29(sys.argv[2])
    elif cmd == "s27":
        s27(sys.argv[2])
    else:
        {"make": make, "judge": judge}[cmd](sys.argv[2], (sys.argv[3:] or [""])[0])
