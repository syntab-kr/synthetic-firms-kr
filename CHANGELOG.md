# 변경 이력 (Changelog)

[← README로 돌아가기](README.md) · [상세 안내](docs/상세_안내.md) · [방법과 검증](docs/방법과_검증.md)

> 「판 4.6」 · 「판 4.5」 · 「판 4.4」 · 「판 4.3」 절은 이 파일에 처음 쓴 것입니다. 그 아래(판 4.2 이전) 본문은 4.2판까지 README에 있던 「판 ○○에서 바뀐 것」을 글자 그대로 옮긴 것입니다. 본문이 「아래 「파일」」, 「아래 「열 설명 — 실험 열 파일」」, 「아래 「단계별 검증 등급」」처럼 가리키는 절은 이제 이 파일이 아니라 [README](README.md)(파일, 공개 파일의 합계, 다시 만드는 법)와 [docs/상세_안내.md](docs/상세_안내.md)(열 설명, 서술, 단계별 검증 등급, 한계)에 있습니다. 본문의 백틱 경로(`docs/…`, `data/…`, `src/…`)는 저장소 맨 위를 기준으로 한 것입니다.

## 판 4.6 (2026-12-09)에서 바뀐 것

- **있던 자료 파일의 값은 바뀌지 않았습니다.** 실험 열 파일 하나를 더했고 그 밖의 `data/` 파일 13개는 4.5판과 지문까지 같습니다(`data/SHA256SUMS.txt`에는 새 파일의 줄이 더해짐). 열만 더했으므로 작은 번호(4.5 → 4.6)를 올렸습니다.
- `data/synthetic_firms_kr_mfg_2024_v4_industry_recovery_experimental.csv.gz`(611,107줄): **업종 미상 복원 실험 열**. 열은 `번호`, `복원_산업중분류_실험`, `복원_산업이름_실험`, `복원_구분`입니다.
  - 까닭: 본판은 시도 × 중분류의 규모 칸(기업 수 · 종사자 · 매출)이 둘 이상 가려진 업종을 만들지 않고 「미상」으로 모았습니다. 그래서 원표가 시도 × 중분류의 전체 기업 수는 공표했는데도 「미상」으로 간 기업이 있었습니다(제조업 57개 칸, 17,804곳 — 「미상」 21,556곳의 82.6%).
  - 만든 법: 그 57개 칸의 기업 수만큼 「미상」 줄에 업종을 되돌려 붙였습니다(칸 오차 0). 규모 묶음(소기업 쪽 · 중기업 이상 쪽)마다 원표에 공표된 세부 규모 값이 허락하는 범위 안에서 개수를 나눴고, 칸 안에서 어느 기업을 고를지는 크기 순위 + 무작위(씨앗 73)입니다. 원표가 전체 기업 수를 가린(*) 13개 칸의 몫 3,752곳은 세부 칸으로 역산하지 않고 「미상」으로 두었습니다.
  - 결과: 시도 × 중분류 분포와 원표의 거리 2.91%p → 0.00%p, 업종 「미상」 비중 3.53% → 0.61%.
  - 등급: 공표 합계 맞춤(같은 표에 맞춘 자기검사라 검증이 아님). 칸 안 배정은 실험입니다. 본판의 성향 열 · 실험 열은 원래 「미상」 묶음으로 뽑혔으므로, 복원한 업종과 그 열들의 관계를 분석하지 마십시오.
  - 자세한 규칙 · 관문 · 한계: `docs/방법과_검증.md` 16-1절.
- `src/`: 만드는 코드 `step73_unmask_industry.py`(관문이 하나라도 어긋나면 결과를 남기지 않음)와 자동 품질 성적표 `scorecard.py`를 더했습니다. 성적표가 쓰는 업력별 매출 · 종사자 표 `kosis_raw/BR11_C007.json` · `BR11_B007.json`도 실어, 이제 `src/kosis_raw/` · `src/datagokr/`만으로 성적표의 모든 표를 읽습니다.
- 문서 바로잡음: `docs/방법과_검증.md` 10-4절(소상공인인데 종사자가 10명 이상인 줄의 까닭 — 원표에도 그런 기업이 공표돼 있음), 12-1절(업력 × 매출 · 종사자 표가 중소기업기본통계에 있었음). README에 성별 두 열을 섞어 쓰지 말라는 줄을 더했습니다.
- `examples/04_llm_survey_pretest.py`: `--format`(both = 속성 표 + 서술 + 대표자, 기본 / table / narrative = 예전 방식)을 더하고, 부탁을 「이해 · 문항 자체 결함 · 해당 없음(분기 필요) · 고칠 표현」 네 칸으로 나눴습니다. 다문항 설문으로 해 본 작은 추가 측정 결과(나눠 물으면 오탐은 줄지만 일반 결함 감지도 약해지고, 숫자 구간 틈은 놓치기 쉬움)를 「주의할 점」 ⑤와 `docs/방법과_검증.md` 16-2절에 적었습니다. Colab 노트북 `04_llm_survey_pretest.ipynb`(`FORMAT` 설정)와 가상 기업 탐색기 `docs/index.html`의 프롬프트 복사도 같은 속성 표 + 네 칸 부탁으로 맞췄고, 탐색기의 판 표지를 4.6으로 올렸습니다.

*Version 4.6 adds one experimental column file (`*_v4_industry_recovery_experimental.csv.gz`) for manufacturing that restores an industry division to 17,804 of the 21,556 firms whose division was "unknown" (미상) in the main file. The main file had pooled a province x division as unknown whenever two or more of its size cells were suppressed, even when KOSIS published the province x division firm total; for those 57 cells the restored column matches the published firm counts exactly (province x division distance 2.91 → 0.00 percentage points; unknown share 3.53% → 0.61%). Size-group counts stay within the bounds set by the published size cells, and which firm goes to which division within a cell is experimental (size rank plus noise, seed 73). The 3,752 firms belonging to the 13 province x division cells whose firm total is suppressed (*) stay unknown; suppressed cells are not back-calculated. Other columns were drawn within the unknown pool, so do not analyse relations between the restored division and them. Also new: `src/step73_unmask_industry.py`, an automatic quality scorecard `src/scorecard.py` that reads only `data/`, `src/kosis_raw/` and `src/datagokr/` (the age-by-sales and age-by-employment tables BR11_C007/B007 are now included), corrections to methods sections 10-4 and 12-1, and a `--format` option with a four-part request in `examples/04_llm_survey_pretest.py`; the Colab notebook and the browser explorer (`docs/index.html`) now copy the same attribute table and four-part request, and a small follow-up measurement (splitting "item defect" from "not applicable" cut false alarms but also general defect detection, and missed gaps in numeric answer bands) is noted as a fifth caution. No existing data values changed. Methods section 16.*

## 판 4.5 (2026-12-07)에서 바뀐 것

- **있던 자료 파일의 값은 바뀌지 않았습니다.** 실험 열 파일 하나를 더했고 그 밖의 `data/` 파일은 4.4판과 같습니다(`data/SHA256SUMS.txt`에는 새 파일의 줄이 더해짐). 열만 더했으므로 작은 번호(4.4 → 4.5)를 올렸습니다.
- `data/synthetic_firms_kr_mfg_2024_v4_scenario_exposure_experimental.csv.gz`(611,107줄): **시나리오 노출 실험 열(예측 아님)**. 열은 `번호`, `수위탁_실험`, `내연차부품노출_실험`, `시도업종입지계수_실험`입니다. 대기업 부진의 협력업체 파급, 내연차에서 전기차로의 전환, 지역 산업 집중이라는 세 경로에 대해 어떤 가상 기업이 어느 자리에 있는지 붙인 꼬리표이며, 충격을 넣은 결과 값이나 폐업 표시는 없습니다. 입지계수는 지역 집중의 정도일 뿐 다른 업종과의 거래 관계를 뜻하지 않습니다.
  - 재료: 중소기업실태조사 2024(중소벤처기업부)의 KOSIS 표 `DT_G26019`(수·위탁 거래 유형) · `DT_G26021`(1순위 위탁기업 규모: 대기업 / 중소기업 두 칸) · `DT_G26022`(모기업 의존도, 열로 만들지 않고 문서에만 적음), 광업제조업조사 2024(국가데이터처)의 `DT_1FJY1109`(산업소분류 × 종사자 규모 기업체수) · `DT_1FS1101`(시도 × 산업 종사자수, 10명 이상 사업체).
  - 대상과 빈칸: 수위탁 열은 기업규모가 「소기업(소상공인 제외)」 · 「중기업」인 64,486줄에만, 내연차 열은 그 가운데 자동차(중분류 30) · 종사자 10명 이상인 3,271줄에만 값이 있습니다. 입지계수는 586,736줄에 값이 있고, 업종 미상 · 표의 비밀(X) 칸 · 표에 없는 칸은 빈칸입니다. 빈칸은 「수급기업 아님」이나 「노출 아님」이 아니라 대상 밖입니다.
  - 만든 법: 수위탁 열은 업종 × 규모 칸마다 실태조사 표의 수급기업 몫에 맞춰 정확한 개수로 뽑았고, 「1순위 위탁기업이 대기업인가」는 제조업 전체의 소 · 중기업 두 값(19.0% · 34.7%)을 모든 업종에 똑같이 넣은 **가정**입니다. 내연차 열은 종사자 규모 구간마다 신품 부품 몫에 맞춰 뽑았고(그래서 구간에 따라 몫이 다름), 그 가운데 47%를 「내연 노출」로 뽑았습니다. 입지계수는 뽑지 않고 시도 × 업종으로 정해지는 계산값입니다. 씨앗은 59입니다.
  - 등급: 수급기업 몫 · 소분류 몫은 칸 분포 맞춤(같은 표에 다시 댄 자기검사라 검증이 아님), 입지계수는 공표표 계산, **1순위 대기업 몫을 모든 업종에 넣은 것과 내연 노출 몫 47%는 검증 없음(가정, 47%는 2021년 업계 실태조사 보도자료의 값)**. 다른 열과의 관계도 검증하지 않았고, 경로를 과거 사건으로 시험하지 않았습니다.
  - 자세한 규칙 · 관문 · 규칙에 없던 처리 · 열로 만들지 않은 숫자 · 한계: `docs/방법과_검증.md` 15절.
- `src/`: 만드는 코드 `step59_exposure.py`(공개 저장소의 `data/` 압축 파일을 바로 읽음, 표준 라이브러리만)와 재료 표 `kosis_raw/S59_*.json`을 더했습니다.
- README · `docs/상세_안내.md` · 영어 열 사전 · 인용 정보에 새 파일과 열을 적었습니다.
- 올린 뒤 덧붙임(같은 날, 자료 값 그대로): 시작 노트북 `examples/06_quickstart_pandas.ipynb`과 탐색기(`docs/index.html`)의 데이터셋 설명 표지(schema.org, 검색 엔진용)를 더했습니다.

*Version 4.5 adds one experimental column file (`*_v4_scenario_exposure_experimental.csv.gz`) for manufacturing with three scenario exposure tags. `수위탁_실험`: whether a small or medium firm (64,486 rows) is a subcontracting supplier, fitted per industry x size cell to the SME Survey 2024, and whether its largest-supply contracting (parent) firm is large or an SME, using one manufacturing-wide share per size class for all industries (an assumption). `내연차부품노출_실험`: for motor-vehicle firms with 10 or more employees among those rows (3,271), whether the firm makes new parts (share by employment size band, Mining and Manufacturing Survey 2024) and, if so, exposure to the internal-combustion powertrain (47% of new-parts makers, an assumption taken from a 2021 industry survey). `시도업종입지계수_실험`: employment location quotient of the firm's province x industry division (denominator: manufacturing employment; establishments with 10 or more employees), computed, not drawn. Blank means outside the target rows, not "no". These are exposure tags, not forecasts: no shocked outcomes or closure flags; unvalidated beyond self-checks against the source tables, relations with other columns untested, and the paths were not tested against past events. No existing data values changed. Methods section 15.*

## 판 4.4 (2026-12-07)에서 바뀐 것

- **있던 자료 파일의 값은 바뀌지 않았습니다.** 실험 열 파일 둘을 더했고 그 밖의 `data/` 파일은 4.3판과 같습니다(`data/SHA256SUMS.txt`에는 새 두 파일의 줄이 더해짐). 열만 더했으므로 작은 번호(4.3 → 4.4)를 올렸습니다.
- `data/synthetic_firms_kr_mfg_2024_v4_oneperson_experimental.csv.gz`(611,107줄), `data/synthetic_firms_kr_scitech_2024_v4_oneperson_experimental.csv.gz`(355,406줄): **1인 창조기업 실험 열**. 열은 `번호`, `1인창조_적용후보`(예 / 아니오), `1인창조_첫매출기간_실험`(5구간), `1인창조_주요거래처_실험`(4보기)이고, 본판과 `번호`로 잇습니다.
  - 재료: 1인 창조기업 실태조사(중소벤처기업부 · 창업진흥원, 2025년 호. 조사 기준일 2024-12-31, 모집단 틀은 2023-12-31 기준 기업통계등록부)의 KOSIS 표 `DT_2024_A034`(창업 후 첫 매출까지 걸린 기간) · `DT_2024_A053`(주요 거래처 1순위)의 업종 줄 「제조업」 · 「전문 과학 및 기술 서비스업」.
  - 대상: 종사자 1명이고 1인 창조기업 업종인 기업(제조업은 중분류 12 · 19 · 24 뺌, 중분류 「미상」 12,045곳은 넣음), 개인 · 법인 모두. 제조업 307,241곳, 전문·과학·기술 250,070곳. 법에서 말하는 1인 창조기업이라는 뜻이 아니라 근사입니다. 조사의 모집단(업종 줄 사례수 245,976곳 · 129,614곳)보다 크고, 조사 모집단 틀은 본판보다 한 해 앞입니다.
  - 만든 법: 업종 줄의 분포에서 기업마다 따로 뽑았습니다(「번호 + 열 이름」의 해시, 업력 「1년 이하」는 첫 매출 「1년 이상」을 뽑지 않음). 업종 대분류와 이 업력 규칙(R10) 말고는 두 열이 서로, 그리고 다른 열과 무관합니다.
  - 등급: **검증 없음.** 뽑은 결과가 표의 분포와 맞는지(R10을 반영한 기대 분포와의 업종 줄 최대 차 0.12%p)만 보았고, 같은 표에 다시 댄 것이라 검증이 아닙니다.
  - 자세한 규칙과 한계: `docs/방법과_검증.md` 14절.
- `src/`: 만드는 코드 `step53_attach.py`(공개 저장소의 `data/` 압축 파일을 바로 읽음)와 재료 표 `kosis_raw/값_1인창조_A034.json` · `값_1인창조_A053.json`을 더했습니다.
- `docs/방법과_검증.md`: 14절을 더하고, 13-2 「해 보고 싣지 않은 것」에 제조업 법인 재무 줄을 더했습니다(만들어 보았으나 안전 검사나 표 대조를 통과하지 못해 싣지 않음).
- README · `docs/상세_안내.md` · 영어 열 사전 · 인용 정보에 새 파일과 열을 적었습니다.

*Version 4.4 adds two experimental column files (`*_v4_oneperson_experimental.csv.gz`) with two columns drawn from the published industry-level KOSIS tables of the One-person Creative Enterprise Survey (2025 edition; survey reference date 2024-12-31, population frame the 2023-12-31 business register): time to first sales and main customer type. They are filled only for firms with one person engaged (종사자 1명) in the industries the survey covers, including 12,045 manufacturing firms whose division is unknown. This is an approximation, not legal status, and covers more firms than the survey population. Values are drawn per firm from the industry-level distribution, independently of all other columns except the industry section and one rule (firms aged 1 year or less never get "1 year or more"). Unvalidated: the only check compares the draws with the same tables. No existing data values changed.*

## 판 4.3 (2026-12-04)에서 바뀐 것

- **있던 자료 파일의 값은 바뀌지 않았습니다.** `data/`의 파일과 `data/SHA256SUMS.txt`는 4.2판과 같습니다. 문서와 체험 도구만 바뀌었습니다. 그래서 작은 번호(4.2 → 4.3)를 올렸습니다.
- 문서 첫 화면을 고쳤습니다. README는 한눈에 보기, 실제 파일의 두 줄, 바로 쓰기, 쓰면 좋은 곳과 안 되는 곳, 주요 파일, 검증 요약 중심으로 줄였습니다. 판마다 바뀐 것은 이 파일(`CHANGELOG.md`)로, 열 설명·서술·단계별 검증 등급·재료·한계·이용 조건은 `docs/상세_안내.md`로 글자 그대로 옮겼습니다.
- **가상 기업 탐색기**(`docs/index.html`, GitHub Pages https://syntab-kr.github.io/synthetic-firms-kr/): 예시 280곳(제조업 240 + 전문·과학·기술 40)을 업종·규모·시도 등 조건으로 골라 서술과 대표자 속성을 보고, 소개 글·LLM 점검 프롬프트를 복사하고, 고른 결과를 CSV·JSON으로 받는 화면 한 장입니다. 바깥 글꼴·프로그램을 불러오지 않고, 자료는 `docs/explorer_data.js`(예시 280곳과 대표자 280명 CSV를 옮긴 것)에서 읽습니다. 링크를 붙였을 때 보이는 미리보기(`og:`·`twitter:` 태그)와 그 그림 `docs/og_preview.png`도 더했습니다.
- 예제 둘과 노트북 하나를 더했습니다.
  - `examples/04_llm_survey_pretest.py`: 가상 기업 대표의 입장에서 설문 문항을 점검할 LLM 프롬프트를 만듭니다. 기본은 네트워크 호출이 없고, 선택 인자를 줄 때만 OpenAI 호환 주소로 보냅니다.
  - `examples/04_llm_survey_pretest.ipynb`: 같은 일을 Colab에서 합니다(README 맨 위 「Open In Colab」 배지).
  - `examples/05_export_sqlite_json.py`: 시연용 SQLite DB와 JSON 샘플을 만듭니다(빈 숫자 칸은 0이 아니라 NULL).
- `LICENSE-DATA.md`: 적용 범위를 고쳤습니다. `CHANGELOG.md`, `docs/explorer_data.js`, 탐색기 미리보기 그림 `docs/og_preview.png`는 CC BY 4.0, 탐색기 화면 `docs/index.html`과 노트북의 코드는 MIT입니다. `docs/explorer_data.js`의 대표자 속성에도 Nemotron-Personas-Korea의 출처 표시가 적용됩니다.

## 판 4.2 (2026-11-30)에서 바뀐 것

- **있던 파일의 값은 바뀌지 않았습니다.** 실험 열 파일 하나와 문서 한 절(13절)을 더했고, 이 README · 영어 열 사전 · 인용 정보 · `src/`(만드는 코드 `make_firms23.py`, 재료·견줄 표)를 고쳤습니다.
- `data/synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv`: 제조업 가상 법인 가운데 종사자 10명 이상이고 값이 비지 않은 **54,213곳의 자본금 규모 8구간**(`자본금규모_실험`). 본판과 `번호`로 잇습니다. 개인기업, 종사자 10명 미만, 값을 비운 큰 기업 줄은 이 파일에 없습니다.
  - 만든 법: 광업제조업조사 2024의 회사법인 「업종 × 종사자 규모 × 자본금 규모」 기업 수 몫(큰 기업 포함)을 칸마다 이 파일의 기업에 나눠 붙였습니다. 같은 칸 안에서는 매출이 큰 기업이 조금 더 큰 자본금을 받게 약하게 엮었습니다(세기는 같은 조사의 부가가치에 맞춤). 구간은 재료 표의 구간 이름을 그대로 옮겼고, 경곗값을 어느 쪽에 넣는지는 표에 적혀 있지 않습니다.
  - 검증: 기업활동조사 2024(50인 이상 · 자본금 3억 원 이상 회사법인)의 「종사자 규모(50~99 / 100~299 / 300 이상) 안에서 자본금 구간별 평균 매출 ÷ 그 규모의 자본금 5억 이상 평균」 15칸과 견줬습니다. 1.5배 안이 견준 칸의 3분의 2 이상이고, 「매출 순서 그대로 자본금을 붙인 판」보다 어긋남이 작아야 통과입니다. 견줄 표를 받기 전에 정한 기준입니다.
  - 이 통과의 뜻: 「관계가 약함」과 「관계 없음」도 통과합니다(견줄 표를 받기 전 가짜 표로 시험). 통과는 「자본금 구간별 매출 비가 1.5배 안에서 맞고, 매출 순서만큼 강한 관계는 아님」까지만 말합니다.
  - **검증한 범위는 종사자 50명 이상이고 자본금 5억 원 이상인 6,017곳(이 파일의 11%)뿐입니다.** 자본금 5억 원 미만(이 파일의 65%)과 종사자 10~49명은 견준 적이 없습니다.
    - 공개 전 작업 판(큰 기업 값을 비우기 전)에서는 **11칸으로 통과**했습니다.
    - 공개한 본판 위에서 같은 방법으로 다시 붙여 재니 **8칸으로 통과하지 못했습니다**. 300명 이상 구간 다섯 칸이 모두 1.5배 밖이었습니다(50~299명 열 칸은 8칸이 안, 결과를 본 뒤 나눈 보고).
    - 까닭으로 보이는 것: 본판은 큰 기업 줄의 종사자 수가 비어 있어 이 파일에 없습니다. 그래서 300명 이상 구간에는 큰 기업이 빠진 채(이 파일의 300명 이상은 285곳), 큰 기업까지 담은 재료의 자본금 몫이 남은 기업에 붙었습니다. 다만 두 판은 조직형태(작업 판은 1판의 무작위 조직형태)와 고른 세기(σ 5 대 3)도 달라, 큰 기업이 빠진 것만의 영향은 따로 재지 않았습니다.
  - 그래서 본판이 아니라 실험 열 파일로 냅니다. 이 파일에서도 실측보다 양 끝에서 관계가 약합니다. 자본금 500억 원 이상 기업의 매출 비가 실측 3.2배(50~99명)인데 이 파일은 1.8배입니다. 300명 이상 구간은 이 파일에서 자본금에 따른 차이가 거의 없습니다(실측 0.11~3.7배, 이 파일 0.62~1.08배). **이 열로 자본금과 매출 · 종사자 수의 관계를 분석하지 마십시오.** 자세한 것은 `docs/방법과_검증.md` 13절.
- `docs/방법과_검증.md` 13-2: 해 보고 싣지 않은 것 넷(교육 서비스업, 소상공인 통관 수출 여부, 벤처기업 확인 여부, 도소매·건설·사업지원·교육의 새 잣대).

## 판 4.1 (2026-11-30)에서 바뀐 것

- **있던 파일의 값은 바뀌지 않았습니다.** 파일 하나와 문서 한 절을 더했습니다.
- `data/persona_examples_ceo_280.csv`: 예시 280곳(240 + 40)의 대표자 열. NVIDIA 「Nemotron-Personas-Korea」(CC BY 4.0)에서 성별 · 나이대 · 시도가 같은 사람을 골라 학력 · 전공 · 혼인 · 가구 형태 · 취미를 옮겼고, 업종과 대표 역할이 맞다고 읽어 확인한 6곳은 직업 서술까지 실었습니다. 고쳐 옮긴 것입니다(이름을 「대표」로 바꿈, 일터가 나오는 취미 비움 등 — `LICENSE-DATA.md`). 글 속의 시군구 · 나이 · 건강 이야기는 그 가상 인물의 것이고 가상 기업의 소재지 · 대표 나이가 아닙니다. 기업의 매출 · 종사자 수 · 재무 · 업력과는 직접 엮지 않았습니다. 만든 법과 버린 시도는 `docs/방법과_검증.md` 12-2.
- `docs/방법과_검증.md` 12절: 어느 열을 엮어 만들었고 **어느 짝을 서로 무관하게 뽑았는지**(12-1, 이 짝으로 관계를 분석하지 마십시오), 해 보고 싣지 않은 것 셋(수출 비중, 통관 수출 여부, 금융위원회 개인사업자 합성데이터, 12-3).

## 판 4.0 (2026-11-29)에서 바뀐 것

- **업종을 하나 더했습니다: 전문·과학·기술 서비스업(표준산업분류 M, 중분류 70~73) 가상 기업 355,406곳.** 제조업과 따로 둔 파일 둘(본판·실험 열)과 예시 40곳입니다(아래 「파일」). 제조업 본판·실험 열 파일은 3.0·3.1과 지문까지 같습니다.
- 만든 법은 제조업과 같습니다. 중소기업기본통계 2024의 시도 × 중분류 × 기업규모 칸마다 기업 수·종사자 수·매출액 합계에 맞췄고, 같은 열을 같은 차례로 붙였습니다. 표는 그 업종의 줄을 썼습니다(`docs/방법과_검증.md` 11절).
- **왜 이 업종이고, 얼마나 믿을 수 있나**
  - 잣대는 기업생멸행정통계 2024의 시도 × 업종 대분류 × 종사자 규모(8칸)·매출 규모(5칸)와 견줍니다. 견주는 것은 시도 비율 자체가 아니라 「그 시도가 전국과 다른 모양」(시도 비율 − 전국 비율)입니다. 그 어긋남이 「모든 시도를 전국 모양으로 둔 판」보다 작은 시도가 17곳 가운데 13곳 이상이고 평균도 작아야 통과입니다. 「전국 모양으로 둔 판」의 어긋남 평균이 3.0%p 이하면 가려낼 힘이 없다고 보아 「판정 불가」로 둡니다.
  - 판정: 도소매·건설은 종사자 규모에서 판정 불가, 숙박음식은 종사자 규모 11곳, 정보통신업은 매출 규모 12곳으로 통과하지 못했습니다. 전문·과학·기술 서비스업만 종사자 규모 14곳, 매출 규모 13곳으로 통과했습니다. 판정 불가 기준은 도소매의 값을 본 뒤에 더한 것이고, 정보통신업과 전문·과학·기술 서비스업은 그 잣대로 처음 견줬습니다.
  - **경계에 걸린 통과입니다.** 판정은 기본 씨앗 하나로 했습니다. (「씨앗」은 가상 기업을 무작위로 뽑을 때 쓰는 출발 번호입니다. 같은 씨앗으로 돌리면 같은 파일이 다시 나오고, 씨앗만 바꾸면 방법과 표는 그대로인 채 무작위로 뽑힌 결과만 달라집니다. 공개 파일은 정해 둔 「기본 씨앗」 하나로 만든 것입니다.) 판정 뒤 씨앗만 바꿔 네 번 더 만들어 보니, 매출 규모가 다섯 번(기본 씨앗 포함) 가운데 한 번은 11곳이었습니다. 반대로 정보통신업 매출은 다섯 번 중 두 번, 숙박음식 종사자는 기본 씨앗 말고 네 번 모두 13곳 이상이었습니다. 이 잣대의 13곳 경계는 씨앗에 따라 갈립니다.
  - **통과가 이 업종에 방법이 더 잘 맞는다는 뜻은 아닙니다.** 가상 쪽 어긋남(종사자 규모 2.24%p)은 다른 업종과 비슷하고, 이 업종은 시도 사이 차이(3.94%p)가 커서 넘을 수 있었습니다. 검증은 업종 대분류 단위이고, 시도 × 중분류(예: 인천의 연구개발업)의 규모 분포는 견준 적이 없습니다. 시도별 분포를 쓰는 분석에는 조심해 주십시오.
- **검증 표가 있는 열**
  - 조직형태(매출과 엮기): 견줄 수 있는 규모 칸 둘(소상공인·중기업)과 업종 전체에서, 무작위로 붙인 판보다 표(조직형태별 종사자수)에 가까웠습니다.
    - 잣대는 제조업의 「규모 네 칸 중 세 칸」 대신 「견줄 수 있는 칸 모두와 업종 전체」로, 값을 받기 전에 바꿨습니다. 이 업종은 표가 가려 견줄 칸이 둘뿐입니다.
    - 제조업에서 쓴 국세통계 검증 둘은 이 업종의 줄이 없어 쓰지 못했습니다(제조업에서는 통과하지 못한 검증).
    - 가려진 규모 칸은 묶음 사이 합으로 채워 맞추고 검증에서는 뺐습니다. 끝까지 남는 하나인 「중소기업 외 694곳 가운데 개인기업 수」는 0으로 두었습니다(가정). 그래서 이 업종의 중소기업 외 기업은 모두 법인이며, 이것은 자료에서 나온 결과가 아닙니다.
  - 대표자 성별: 두 검증을 모두 통과했습니다. 시도 × 업종의 여성 대표 비율은 17곳 중 16곳, 여성 대표 기업의 종사자 비중은 17곳 중 14곳이 비교 판보다 가까웠습니다.
  - 대표자 연령대(실험 열, 검증 없음): 기본통계 「대표자연령별 종사자수」와 견주면 중기업의 연령대별 종사자 비중이 최대 12.3%p 다릅니다(제조업은 5.5%p). 서술의 연령대는 성별만큼 믿을 수 있는 값이 아닙니다.
- **제조업과 다른 점, 빈칸**
  - `소득수준_연금고지액`은 이 업종에 없습니다(모두 빈칸). 검증할 표가 제조업에만 있습니다.
  - 성향 열(설비투자·경기전망 등)은 제조업과 같이 소기업(소상공인 제외)·중기업(경기전망은 매출 5억 원 초과 중소기업)에만 있습니다. 「중기업 이상(합침)」 846곳과 중소기업 외 639곳은 비어 있습니다.
  - 경기전망: 표에 이 업종의 중분류가 없어 업종 전체의 비율 하나를 네 중분류에 같이 썼고, 규모 대비는 비제조업 전체의 것입니다.
  - 기업규모는 법정 기준(상시 근로자 수·매출)이고 종사자 수에는 대표자 등이 들어가므로, 종사자가 5명 이상인 소상공인도 있습니다.
  - **소상공인 일곱 열은 중분류 72·73의 소상공인에만 있습니다. 70·71의 소상공인 180,708곳(이 업종 소상공인 322,280곳의 56.1%)은 비웠습니다.**
    - 까닭: 소상공인실태조사가 센 이 업종 소상공인은 177,251곳으로, 기본통계보다 적습니다. 70(연구개발)은 조사 표에 줄이 없고(0곳이라는 뜻은 아님), 71(전문 서비스)은 46,624곳으로 기본통계 165,926곳의 28%입니다. 72(53,252곳 대 56,026곳)·73(77,375곳 대 85,546곳)은 비슷합니다.
    - 비운 것은 결과를 본 뒤 정했습니다. 미리 정한 규칙은 「분포가 5%p 넘게 다르면 단서를 단다」였습니다. 조사가 왜 70·71을 적게 셌는지는 확인하지 못했습니다.
    - 빈칸의 뜻이 둘입니다. 소상공인이 아닌 줄은 「해당 없음」이고, 70·71의 소상공인 줄은 「근거가 없어 비움」입니다. `산업중분류`와 `기업규모`로 가릴 수 있습니다.
    - **이 일곱 열로 「이 업종 소상공인」 전체의 비율을 내지 마십시오.** 72·73만의 값입니다.
    - 72·73의 값은 시도별 표(이 업종 전체, 71 포함)와 전국 중분류별 표를 함께 맞춘 비율로 뽑았습니다. 72·73이 같은 모집단이라는 근거는 기업 수 대조뿐이고, 승계여부는 표의 비율과 최대 9%p 다릅니다.
- **서술을 두 곳 고쳤습니다(제조업 서술 파일도 바뀜)**
  - 매출: 천만 원 아래를 버리던 것을 반올림으로 바꿨습니다(2,800만 원 → 「3천만 원쯤」). 반올림으로 값이 올라간 줄에는 「남짓」 대신 「가까이」를 씁니다(888백만 원 → 「8억 9천만 원 가까이」).
  - 소득 문장: 「종사자 1인당 국민연금 고지액으로 본 소득 수준은 제조업 법인 가운데 ○○으로 추정됩니다(이 기업의 실제 값이 아니라 비슷한 법인들의 비율로 뽑고 1인당 매출과 엮은 값입니다)」로 고쳤습니다. 매출을 비운 큰 기업 줄의 괄호는 「이 기업의 실제 값이 아니라 비슷한 법인들의 비율로 뽑은 값입니다」입니다. 큰 기업도 엮을 때는 비우기 전 매출을 썼지만, 공개 파일에 그 값이 없어 서술에서 말하지 않습니다.
  - 있던 값(서술 글)이 바뀌어 큰 번호(4.0)를 올렸습니다. 서술 파일과 예시 240곳의 파일 이름은 그대로입니다. 3.1의 서술은 이 저장소의 커밋 `59c4abe`에 있습니다.
- 한 줄씩 보는 서술 검사(속성 일치·지어낸 이름·공개 안 하는 값·문법)는 제조업 1,030곳과 전문·과학·기술 서비스업 355,406곳 모두 통과했습니다. 서술끼리 얼마나 다른지 보는 다양성 검사는 제조업 1,030곳에서 3.x와 같이 통과하지 못했고(서로 다른 뼈대 26.0%), 전문·과학·기술 서비스업에서는 재지 않았습니다.
- 코드
  - 이 업종을 만드는 `src/sector.py`와 단계 모음 `src/step28.py`를 더했습니다.
  - 다른 스크립트에는 업종 설정(환경 변수 `SYNTH_SECTOR`, 기본은 제조업)을 더했고, 제조업 결과는 바뀌지 않습니다.
  - `make_firms.py`·`make_firms2.py`는 3.x까지 1판의 코드로 고정해 실었는데, 이번에는 작업본을 그대로 싣습니다. 더해진 선택 인자는 기본값이면 쓰이지 않습니다.

## 판 3.1 (2026-11-29)에서 바뀐 것

- 예시 기업 묶음 `data/persona_examples_by_industry_240.csv`를 더했습니다. 업종마다 소상공인 4 · 소기업 3 · 중기업 2 · 중소기업 외 1곳(모자라면 작은 규모에서 채움), 24개 업종 240곳의 속성 몇 가지와 서술입니다. 담배는 쓸 수 있는 줄이 「소기업(합침)」뿐이라 빠졌고, 업종 미상과 3곳 미만인 칸의 줄은 뽑지 않았습니다.
- 교육자료 예시나 설문 미리 시험에 바로 고를 수 있게 만든 것입니다. 3.0의 본판·실험 열 값만 문장 틀에 채운 것이고, 다른 파일은 3.0과 같습니다(파일만 더해 작은 번호).
- 240곳은 업종을 고르게 뽑은 것이라 전체 기업의 구성과 다릅니다. 이 묶음으로 비율을 세지 마십시오.
- 뽑은 법: 씨앗 26. 업종 안에서 규모마다 무작위로 뽑고, 모자란 수는 소상공인 → 소기업(소상공인 제외) → 중기업 차례로 채웠습니다. 「3곳 미만인 칸」은 시도 × 업종 × 기업규모 칸입니다.
- 열과 빈칸: `매출액_백만원`은 백만 원 단위이고 큰 기업 줄(중소기업 외)은 비어 있으며 `종사자수` 대신 `종사자규모` 구간이 들어 있습니다. `연구개발_2024`·`수출_2024`는 소기업(소상공인 제외)·중기업에만 있습니다(1판부터 그 대상). `소득수준_연금고지액`은 법인이고 종사자 3명 이상인 줄에만 있습니다. 빈칸은 「없음」이나 「안 함」이 아니라 그 열을 붙이지 않은 것입니다.
- 서술과 열: 서술은 `서술_소득수준포함`과 같은 글입니다. 서술에는 대표자·창업·계획·설비투자처럼 표에 없는 속성이 들어 있고, 연구개발·수출은 서술에 쓰지 않았습니다. 서술의 「소기업」은 `소기업(소상공인 제외)`, 「중소기업이 아닌 큰 기업」은 `중소기업 외`, 「중간쯤」은 `가운데`입니다. 서술의 매출은 천만 원 아래를 버린 값이라(예: 2,800만 원 → 「2천만 원쯤」) 정확한 값은 열을 보십시오.
- 기업규모는 중소기업기본통계의 규모(업종별 매출 등 법정 기준)라 종사자 수만으로 정해지지 않습니다. 그래서 종사자가 적은 「중소기업 외」나 매출이 큰 「소상공인」이 있습니다.
- 소득 문장(「비슷한 법인들의 비율로 뽑고 1인당 매출과 엮은 추정값」)은 모든 법인에 같은 꼴로 붙습니다. 큰 기업 줄은 공개 파일에서 매출이 비어 있지만 엮을 때는 비우기 전 값을 썼고, 업종이 섞인 굵은 칸으로 붙은 기업은 엮지 않았습니다. 이 구간은 그 기업 직원의 임금을 잰 값이 아닙니다.

## 판 3.0 (2026-11-29)에서 바뀐 것

- 실험 열 파일의 `소득수준_연금고지액`을 업종이 하나인 칸(시도 × 업종 × 규모, 업종 × 규모) 안에서 1인당 매출과 엮어 다시 골랐습니다. 칸마다 세 구간의 기업 수는 2.1과 같고 「누가 어느 구간인가」만 바뀌었습니다(117,778곳 가운데 67,514곳). 업종이 섞인 굵은 칸(시도 × 규모, 규모)으로 붙은 5,902곳은 다시 고르지 않아, 업종별 점수와 검증(업종 순위 상관 0.805)이 그대로입니다. 엮는 세기는 정할 표가 없어 가정입니다.
- 왜: 2.1에서는 칸 안에서 매출과 무관하게 뽑아 1인당 매출이 적은데 「높은 편」인 짝이 나왔습니다. 그 가운데 가장 말이 안 되는 꼴(구간 하한으로 본 1인당 연 소득이 1인당 매출보다 큼, 재료비 등은 따지지 않음)이 1,420곳에서 280곳으로 줄었습니다(미리 정한 기준: 절반 이하). 이 기준은 엮는 세기가 맞는지는 가려내지 못합니다(세기를 절반으로 해도 통과). 남은 280곳 가운데 141곳은 다시 고르지 않은 굵은 칸에 있습니다.
- 서술 파일의 `서술_소득수준포함`도 그에 따라 구간이 바뀐 곳이 있고, 문장도 「비슷한 법인들의 비율로 뽑고 1인당 매출과 엮은 추정값」으로 고쳤습니다. `서술` 열과 본판, 그 밖의 열은 그대로입니다(본판은 지문까지 같음).
- 있던 열의 값이 바뀌었으므로 큰 번호(3.0)를 올렸습니다. 파일 이름은 그대로(`_v2`)라, 따로 보관한 파일이 어느 판인지는 지문으로 가려 주십시오. 압축을 푼 실험 열 파일의 지문 앞 16자리는 2.1이 `0cb6ff40a739d6b2`, 3.0이 `548313f3…`(`data/SHA256SUMS.txt`)입니다. 2.1의 소득 수준이나 그 서술을 쓴 분석은 3.0으로 다시 돌려 주십시오. 2.1 파일은 이 저장소의 커밋 `7c8730f`에 있습니다.
- 개인기업(종사자 10명 이상)에도 국민연금 2026년 10월 자료로 붙여 보았으나, 연도가 다르고 업종 순위 근거가 약해(순위 상관 0.182) 싣지 않았습니다(`docs/방법과_검증.md` 10-10).

## 판 2.1 (2026-11-29)에서 바뀐 것

- 실험 열 파일 맨 끝에 `소득수준_연금고지액`(낮은 편 / 가운데 / 높은 편)을 더했습니다. 법인이고 종사자가 3명 이상인 117,778곳에만 있습니다(아래 「열 설명 — 실험 열 파일」).
- 서술 파일 맨 끝에 `서술_소득수준포함` 열을 더했습니다. 그 열이 있는 220곳에만 소득 수준 한 문장이 더해져 있고, 나머지는 `서술`과 같습니다. 원래의 `서술` 열은 2.0과 글자까지 같습니다.
- 본판과 실험 열 파일·서술 파일의 다른 열은 2.0과 한 칸도 다르지 않습니다(본판 파일은 지문까지 같음).
- 있던 값이 바뀌지 않고 열만 더했으므로 작은 번호(2.0 → 2.1)를 올렸습니다. 2.0 파일은 이 저장소의 커밋 `9f049dc`에 그대로 있습니다.

**2.0을 쓰신 분께.** 파일 이름은 그대로(`_v2`)이지만 실험 열 파일과 서술 파일은 맨 끝에 열이 하나씩 늘어 지문이 달라졌습니다. 열 수를 고정해 읽는 설정이면 맨 끝 열을 받게 고쳐 주십시오. 지문은 `data/SHA256SUMS.txt`의 새 값과 견주십시오.

## 판 2.0 (2026-11-29)에서 바뀐 것

| | 1판(1.0) | 2판(2.0) |
|---|---|---|
| 조직형태 | 같은 칸 안에서 매출·종사자와 **무관하게** 무작위로 정함 | 같은 칸 안에서 **매출이 큰 기업일수록 법인이 되기 쉽게** 다시 고름(칸별 법인 수는 그대로) |
| 대표자 성별 | 실태조사로 6만 4천 곳에만(`대표자성별_2024`) | 그대로 두고, 기본통계로 모든 기업에 붙인 `대표자성별_기본통계`를 더함 |
| 대표자 연령대 | 실태조사로 6만 4천 곳에만(`대표자연령대_2024`) | 그대로 두고, 모든 기업에 붙인 `대표자연령대_실험`을 실험 열 파일에 더함 |
| 소상공인의 성향 | 없음 | 실험 열 파일에 일곱 열(사업장 장소, 창업형태·동기, 점유, 전자상거래, 향후 계획, 승계) |
| 서술(페르소나) | 없음 | 1,030곳의 한 문단 서술 |
| 그 밖의 열 | | **1판과 한 칸도 다르지 않습니다**(번호, 시도, 업종, 규모, 종사자 수, 매출, 업력, 성향 열) |

**1판을 쓰신 분께.**
- 1판의 `조직형태`는 같은 칸(시도 × 업종 × 기업규모) 안에서 매출·종사자와 무관하게 무작위로 정했습니다. 그래서 같은 칸 안에서 법인과 개인기업의 매출을 견주면 실제와 달리 차이가 0에 가깝게 나옵니다(칸 하나에서는 우연한 차이가 날 수 있고, 칸을 섞어 모으면 칸마다 법인 몫이 달라서 차이가 생깁니다). 칸별 법인 수와 그 밖의 열은 그대로 써도 됩니다.
- 2판에서는 조직형태가 215,516줄에서 바뀌었습니다. 1판의 조직형태를 쓴 분석은 2판으로 다시 돌려 주십시오. 다만 2판의 조직형태도 부가가치세 신고 분포와의 대조 둘은 통과하지 못했습니다(아래 「단계별 검증 등급」).
- 파일 이름이 바뀌었고(`data/synthetic_firms_kr_mfg_2024_v2.csv.gz`), 본판 맨 끝에 `대표자성별_기본통계` 열이 하나 늘었습니다. 1판의 `대표자성별_2024`와는 따로 뽑은 열이라 서로 다른 줄이 있습니다.
- 1판 파일은 이 저장소의 커밋 `dc46b68`에 그대로 있습니다.

판 번호는 있던 값이 바뀌면 큰 번호(1 → 2), 열을 더하기만 했거나 문서만 바뀌면 작은 번호(2.0 → 2.1)를 올립니다. `번호`는 판이 바뀌어도 같은 줄을 가리킵니다.

## Version notes in English (moved from the README)

*Synthetic firm-level records for Korean manufacturing (2024), generated from published aggregate tables of official statistics (KOSIS). Apart from one column added in version 2.1 (see below), no firm-level source data was used; a few shape parameters that the tables cannot identify were set by assumption. Before release, cell totals (region × industry × size class) were matched to the SME Basic Statistics tables. In the released file, employee counts and sales of large-firm rows are blanked (size bands remain), so column sums cover only about 66% of employees and 30% of sales. Version 2 re-draws the legal form (corporation vs. sole proprietor) so that it depends on sales, adds an owner-sex column to the main file and an unvalidated owner-age column plus seven unvalidated micro-enterprise columns to a separate experimental file (all blank for the 19 rows in cells with fewer than 3 firms), and 1,030 template-based Korean descriptions ("personas"). Version 2.1 adds one column for corporations with 3 or more employees: a relative income band by national-pension contributions, drawn from cell shares counted from the National Pension Service workplace file (publicly released per workplace on data.go.kr, December 2024). It also adds a second narrative column that includes this band; the original narrative column is unchanged. Version 3.0 re-draws that income band within single-industry cells so that it moves with sales per employee (band counts per cell unchanged; 5,902 firms on mixed-industry fallback cells are left as in 2.1; the coupling strength is an assumption). This changes existing values (and the narrative column that includes the band), hence the major version; file names stay `_v2`, and 2.1 is at commit `7c8730f`. Version 4.0 adds a second industry in separate files: 355,406 synthetic firms in professional, scientific and technical services (KSIC section M), built the same way. It was the only one of five non-manufacturing industries tested that passed the pre-set regional size-distribution check, and only at the threshold (14 and 13 of 17 regions; the sales check falls to 11 under one of five random seeds). The income band is not available for it, and the seven micro-enterprise columns are left blank in divisions 70 and 71, which the micro-enterprise survey barely covers. Version 4.0 also rounds sales in the narratives (previously truncated) and rewords the income sentence, which changes existing narrative text. Version 4.1 changes no existing values; it adds `data/persona_examples_ceo_280.csv`, owner attributes for the 280 example firms taken (with changes: names replaced, workplace mentions removed) from NVIDIA Nemotron-Personas-Korea (CC BY 4.0), and a ledger of which column pairs were drawn independently (methods doc, section 12). Version 4.2 changes no existing values; it adds an experimental file with a capital-size band (8 bands) for the 54,213 manufacturing corporations with 10 or more employees and non-blank values, drawn from the Mining and Manufacturing Survey 2024 within industry × employee-size cells and weakly coupled with sales. It passed a check set before the comparison table was downloaded (sales ratio by capital band within employee bands, Survey of Business Activities 2024, 11 of 15 cells within a factor of 1.5) on the pre-release file, but failed when re-measured on the released file (8 of 15), because large-firm rows are blanked there and drop out of the 300+ employee band (methods doc, section 13). Version 4.3 changes no data files; it reorganises the documentation (a shorter README, this changelog, and `docs/상세_안내.md` holding the moved detail text) and adds a browser explorer for the 280 example firms (`docs/index.html`, GitHub Pages), two examples (LLM survey pre-test prompts with a Colab notebook, and SQLite/JSON export) and a link-preview image. Column names and documentation are in Korean.*
