# 가상 기업 자료: 한국 제조업 · 전문·과학·기술 서비스업 2024 (`synthetic-firms-kr` 4.6판)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24652090.svg)](https://doi.org/10.5281/zenodo.24652090)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dataset-yellow)](https://huggingface.co/datasets/syntab-kr/synthetic-firms-kr)
[![License: Code MIT | Data CC BY 4.0](https://img.shields.io/badge/License-Code%20MIT%20%7C%20Data%20CC%20BY%204.0-blue)](LICENSE-DATA.md)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/syntab-kr/synthetic-firms-kr/blob/main/examples/04_llm_survey_pretest.ipynb)

공개된 국가승인통계(KOSIS)의 집계표로 만든 **한국 가상 기업 966,513곳**(제조업 611,107곳 + 전문·과학·기술 서비스업 355,406곳)과 **한국어 기업 서술·대표자 속성**입니다. 실제 기업을 조사한 자료나 실제 기업의 장부는 쓰지 않았습니다. 열 하나(`소득수준_연금고지액`)만은 공공데이터포털에 사업장별로 공개된 국민연금 가입 사업장 자료를 칸별로 센 비율로 만들었고, 표에서 알 수 없는 곳(큰 기업의 크기를 나누는 모양 등)에는 정해 넣은 숫자가 있습니다.
실제 기업 자료를 쓸 수 없는 테스트 DB, 수업·표본설계 실습, 언어 모델(LLM)로 하는 설문 미리 시험에 쓸 수 있습니다.

> *Synthetic firm-level records for Korea (2024): 611,107 manufacturing firms and 355,406 professional, scientific and technical services firms, generated from published KOSIS aggregate tables (plus one income-band column from public National Pension Service workplace counts); a few shape parameters that the tables cannot identify were set by assumption. Not real firms and not official statistics; large-firm employee counts and sales are blanked in the released CSVs (size bands remain). The generating scripts in `src/` use only the Python standard library. The Korean documentation is authoritative: this README plus [docs/상세_안내.md](docs/상세_안내.md), which holds the column notes, validation grades, sources and limitations moved verbatim from earlier versions of this README. Version history (including the English version notes) is in [CHANGELOG.md](CHANGELOG.md). See also the [English data dictionary](docs/data_dictionary_en.md) and the [Hugging Face dataset](https://huggingface.co/datasets/syntab-kr/synthetic-firms-kr).*

---

## 한눈에 보기

| 항목 | 내용 |
|---|---|
| 규모 | 제조업 **611,107곳** + 전문·과학·기술 서비스업 **355,406곳** (2024년 기준) |
| 서술·대표자 | 제조업 1,030곳의 한 문단 서술, 업종별 예시 280곳(제조업 240 + 전문·과학·기술 40)과 그 대표자 속성 |
| 재료 | KOSIS 집계표(중소기업기본통계·중소기업실태조사·소상공인실태조사·기업활동조사 등), 국민연금 가입 사업장 칸 집계(열 하나), NVIDIA Nemotron-Personas-Korea(예시 대표자 280명) |
| 다시 만들기 | 파이썬 표준 라이브러리만 쓰는 스크립트로 본판·실험 열·서술 파일이 지문(SHA256)까지 같게 다시 나옴(Python 3.12.10, Windows에서 확인. 대상 파일은 아래 「다시 만드는 법」의 표) |
| 이용 조건 | 코드 MIT / 가상 기업 자료·문서 CC BY 4.0 (`src/kosis_raw/`의 원표는 KOSIS 이용지침을 따름) |

---

## 자료가 이렇게 생겼습니다 (실제 파일의 두 줄)

`data/persona_examples_by_industry_240.csv`에 있는 가상 기업 두 곳을 열 이름 그대로 옮겼습니다.

| 열 | `가상-470797` | `가상-350251` |
|---|---|---|
| 시도 | 경기 | 서울 |
| 산업이름 | 전자부품·컴퓨터·통신 | 음료 |
| 기업규모 | 중기업 | 소상공인 |
| 조직형태 | 법인기업 | 개인기업 |
| 종사자수 | 15 | 2 |
| 종사자규모 | 10~19인 | 2~4인 |
| 매출액_백만원 | 18383 (183억 8,300만 원) | 28 (2,800만 원) |
| 업력 | 15년초과~20년 이하 | 3년초과~5년 이하 |
| 연구개발_2024 | 함 | (빈칸) |
| 수출_2024 | 내수 | (빈칸) |
| 소득수준_연금고지액 | 높은 편 | (빈칸) |

빈칸은 「없음」이나 「안 함」이 아니라 그 열을 붙이지 않은 것입니다. 연구개발·수출은 소기업(소상공인 제외)·중기업에만, 소득 수준은 법인이고 종사자 3명 이상인 줄에만 있습니다.

**서술** (`서술` 열, 문장 틀에 값만 채운 글이며 언어 모델이 쓴 글이 아님)

- `가상-470797`: 「40대 남성 대표가 꾸려 가는 전자부품·컴퓨터·통신 업체입니다. 자리는 경기이고, 중기업이며 법인기업입니다. 한 해 183억 8천만 원쯤 파는 곳으로, 15명이 일합니다. 업력은 15~20년입니다. 종사자 1인당 국민연금 고지액으로 본 소득 수준은 제조업 법인 가운데 높은 편으로 추정됩니다(이 기업의 실제 값이 아니라 비슷한 법인들의 비율로 뽑고 1인당 매출과 엮은 값입니다). 2024년에 설비투자를 했습니다.」
- `가상-350251`: 「서울에 있는 음료 업체로, 30대 여성 대표가 이끄는 소상공인입니다. 조직형태는 개인기업입니다. 일하는 사람은 2명, 매출은 한 해 3천만 원 가까이 됩니다. 3~5년째 이어 오는 곳입니다. 직접 경영하고 싶어 새로 창업한 곳입니다. 온라인(전자상거래)으로도 팝니다. 사무실·상가·공장 같은 사업장에서 일합니다. 사업장은 소유하고 있습니다. 앞으로도 계속 운영할 생각이고, 물려줄 생각은 없습니다.」

서술에는 대표자·창업·계획·설비투자처럼 위 표에 없는 속성(본판과 실험 열 파일의 값)이 들어 있고, 매출은 반올림한 값이라 정확한 값은 열을 보십시오.

**대표자 속성** (`data/persona_examples_ceo_280.csv`, 4.1판, NVIDIA Nemotron-Personas-Korea를 고쳐 옮긴 것)

`가상-470797`은 직업 서술까지 붙은 6곳 가운데 하나입니다(`대표자_붙인것`: 서술까지).

| 열 | 값 |
|---|---|
| 대표자_학력 · 대표자_전공 | 대학원 · 공학·제조·건설 |
| 대표자_혼인 · 대표자_가구 | 배우자있음 · 비친족 동거 |

- `대표자_직업서술`: 「대표는 수원 영통의 전자부품 공장에서 공정 수율을 0.1%라도 더 올리기 위해 밤늦게까지 설계도를 분석하는 대표이사입니다. 대표는 협력사 사장들이 무리한 요구를 할 때면 묵묵히 끝까지 듣고 나서 현실적인 타협점을 찾아내 계약서에 도장을 찍게 만듭니다.」
- `대표자_취미`: 「퇴근 후 광교 호수공원 산책길을 천천히 걸으며 복잡한 머릿속을 정리합니다. 매일 밤 배달 앱으로 주문한 짬뽕이나 나물 비빔밥을 먹으며 유튜브에서 최신 전자기기 리뷰 영상을 시청합니다.」

성별 · 나이대 · 시도가 같은 가상 인물을 골라 옮긴 것이라, 글 속의 시군구(수원 영통, 광교) · 나이 · 건강 이야기는 그 가상 인물의 설정이고 가상 기업의 소재지 · 대표 나이가 아닙니다. 기업의 매출 · 종사자 수 · 재무 · 업력과는 직접 엮지 않았습니다.

---

## 바로 쓰기 (Quickstart)

내려받지 않고 파이썬(pandas)에서 바로 읽을 수 있습니다. 모든 열을 글자로 읽어야 빈칸이 0으로 바뀌지 않습니다.

```python
import pandas as pd
url = "https://github.com/syntab-kr/synthetic-firms-kr/raw/main/data/synthetic_firms_kr_mfg_2024_v2.csv.gz"
df = pd.read_csv(url, compression="gzip", encoding="utf-8-sig", dtype=str, keep_default_na=False)
print(df.shape)   # (611107, 22)
```

- 전문·과학·기술 서비스업(355,406곳)은 파일 이름만 `synthetic_firms_kr_scitech_2024_v4.csv.gz`로 바꾸십시오.
- 받지 않고 화면에서 표를 미리 보려면 [Hugging Face](https://huggingface.co/datasets/syntab-kr/synthetic-firms-kr)를 쓰십시오. 같은 자료 파일이고, `datasets` 라이브러리로 읽을 수 있습니다(그쪽에서는 숫자 열이 숫자로, 빈칸이 빈 값으로 읽힘).

  ```python
  from datasets import load_dataset
  ds = load_dataset("syntab-kr/synthetic-firms-kr", "manufacturing")
  ```
- 설치 없이 브라우저에서 보려면 **가상 기업 탐색기**(https://syntab-kr.github.io/synthetic-firms-kr/)를 여십시오. 예시 280곳을 업종·규모·시도 등 조건으로 골라 서술과 대표자 속성을 보고, 소개 글·LLM 점검 프롬프트를 복사하고, 고른 결과를 CSV·JSON으로 받습니다. 저장소의 `docs/index.html`을 내려받아 바로 열어도 동작합니다(같은 폴더의 `explorer_data.js`가 함께 있어야 함).
- 저장소를 받았다면 파이썬 표준 라이브러리만 쓰는 예제가 있습니다.
  - `python examples/01_load_and_summary.py`: 불러오기와 기업규모·시도별 수
  - `python examples/02_pick_example_firms.py 식료품 소상공인`: 교육자료·설문 시험용 예시 기업 고르기
  - `python examples/03_sampling_practice.py`: 층화 표본 뽑기와 가중치 연습
  - `python examples/04_llm_survey_pretest.py --industry 식료품 --n 5`: 가상 기업 대표의 입장에서 설문 문항을 점검할 LLM 프롬프트 만들기(기본은 네트워크 호출 없음, `--out`으로 JSONL 저장). `--format both`(기본: 속성 표 + 서술 + 대표자) · `table` · `narrative`(4.5판까지의 방식)
  - `examples/04_llm_survey_pretest.ipynb`: 같은 일을 Colab에서 바로(위 「Open In Colab」 배지). 마지막 API 셀은 선택
  - `python examples/05_export_sqlite_json.py --limit 10000`: 시연용 SQLite DB와 JSON 샘플 만들기(빈 숫자 칸은 0이 아니라 NULL)
  - `examples/06_quickstart_pandas.ipynb`: pandas로 본판을 불러와 빈칸 · 분포를 보고 실험 열을 `번호`로 붙이는 시작 노트북(Kaggle에서는 압축이 풀린 `.csv`를, 이 저장소에서는 `data/`의 `.csv.gz`를 읽음)
- 영어 열 사전은 [docs/data_dictionary_en.md](docs/data_dictionary_en.md)입니다(R로 읽는 법 포함, R 코드는 시험하지 않았습니다).

---

## 어디에 쓰면 좋나요? / 어디에 쓰면 안 되나요?

| 이렇게 쓰세요 | 이렇게 쓰지 마세요 |
|---|---|
| **분석 도구·화면·DB 시험**: 실제 기업정보 대신 넣어 도구가 도는지 봅니다. 강의와 시연 화면에 실제 숫자 대신 씁니다 | **실제 기업 찾기**: 한 줄 한 줄은 표의 합계에 맞게 뽑은 지어낸 값입니다. 어느 줄을 실제 기업의 사실로 읽지 마십시오 |
| **표본설계·가중치 연습**: 실제 명부 없이 층 나누기, 배분, 가중치 계산을 끝까지 돌려 봅니다. 큰 기업 줄은 종사자 수·매출이 비어 있으니 구간 열(`종사자규모`·`매출액규모`)을 쓰십시오 | **통계로 인용**: 공개 파일은 큰 기업 줄의 종사자(34%)·매출(70%)이 비어 있습니다. 통계는 원표를 보십시오 |
| **설문 미리 시험**: 갈라지는 문항이 제대로 흐르는지 따라가 보고, 서술을 언어 모델에 주어 헷갈리는 문항을 찾습니다. 모델이 우연한 조합에 이유를 지어 붙이거나 흔한 생각을 따를 수 있어, 실제 응답자에게 하는 사전 조사를 대신하지 않습니다 | **열 사이의 관계·재무 분석**: 성향 열과 실험 열은 한 칸 안에서 서로 무관하게 뽑았습니다. 재무 열은 싣지 않았습니다. 수요 조사를 대신하지 않습니다 |
| **교육자료·안내서의 예시 기업**: 실제 기업 이름이나 응답 없이 현실과 비슷한 예를 고릅니다. 예시라는 표시는 꼭 해 주십시오 | **실험 열을 본판처럼 쓰기**: 실험 열 파일의 여덟 열은 검증하지 못한 열이고, 자본금 열은 공개 판에서 검증을 통과하지 못했습니다 |

전체 글(예외, 숫자, 언어 모델로 시험할 때 알아 둘 세 가지)은 [docs/상세_안내.md](docs/상세_안내.md)의 「이렇게 쓰세요」, 「이렇게 쓰지 마세요」에 그대로 있습니다.

---

## 주요 파일 안내

| 파일 | 줄 수 | 설명 |
|---|---|---|
| `data/synthetic_firms_kr_mfg_2024_v2.csv.gz` | 611,107 | **제조업 본판** (UTF-8, 압축을 풀면 약 89MB) |
| `data/synthetic_firms_kr_mfg_2024_v2_experimental.csv.gz` | 611,107 | 제조업 실험 열 파일. `번호`와 열 아홉 개(검증하지 못한 여덟 개: 대표자 연령대, 소상공인 일곱 열 / 2.1판에서 더한 `소득수준_연금고지액`) |
| `data/synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv` | 54,213 | (4.2판) 제조업 법인(종사자 10명 이상, 값이 있는 줄)의 자본금 규모 8구간 실험 열 |
| `data/synthetic_firms_kr_mfg_2024_v4_oneperson_experimental.csv.gz` | 611,107 | (4.4판) 제조업 1인 창조기업 실험 열. `번호`, `1인창조_적용후보`(예 / 아니오), `1인창조_첫매출기간_실험`, `1인창조_주요거래처_실험`. 「예」인 307,241곳(종사자 1명 + 1인 창조기업 업종, 중분류 「미상」 12,045곳 포함)에만 값이 있음. 근사이며 법적 지위가 아님 |
| `data/synthetic_firms_kr_scitech_2024_v4_oneperson_experimental.csv.gz` | 355,406 | (4.4판) 전문·과학·기술 서비스업의 같은 열. 「예」인 곳은 250,070곳 |
| `data/synthetic_firms_kr_mfg_2024_v4_scenario_exposure_experimental.csv.gz` | 611,107 | (4.5판) 제조업 **시나리오 노출 실험 열(예측 아님)**. `번호`, `수위탁_실험`(수급기업인지, 그렇다면 납품액 1순위 위탁기업이 대기업인지. 소 · 중기업 64,486줄), `내연차부품노출_실험`(자동차 신품 부품 기업인지, 그 가운데 내연기관 부품 노출인지. 자동차 10명 이상 3,271줄), `시도업종입지계수_실험`(시도 × 업종 종사자 입지계수, 586,736줄). 빈칸은 대상 밖. 충격을 넣은 결과 값은 없음 |
| `data/synthetic_firms_kr_mfg_2024_v4_industry_recovery_experimental.csv.gz` | 611,107 | (4.6판) 제조업 **업종 미상 복원 실험 열**. `번호`, `복원_산업중분류_실험`, `복원_산업이름_실험`, `복원_구분`(원본유지 589,551 / 공표합계복원 17,804 / 완전가림미상 3,752). 본판에서 업종 「미상」인 21,556곳 가운데, 원표가 시도 × 중분류 기업 수를 공표한 57개 칸의 17,804곳에 업종을 되돌려 붙임(칸 합계만 맞춤, 어느 기업이 어느 업종으로 갈지는 실험). 원표가 가린 칸의 몫 3,752곳은 「미상」 그대로 |
| `data/synthetic_firms_kr_scitech_2024_v4.csv.gz` | 355,406 | (4.0판) **전문·과학·기술 서비스업 본판**. 열은 제조업 본판과 같음 |
| `data/synthetic_firms_kr_scitech_2024_v4_experimental.csv.gz` | 355,406 | (4.0판) 전문·과학·기술 서비스업 실험 열 파일. `소득수준_연금고지액`은 모두 빈칸, 소상공인 일곱 열은 중분류 72·73에만 있음 |
| `data/persona_examples_by_industry_240.csv` | 240 | (3.1판, 4.0판에서 서술 글 바뀜) 제조업 24개 업종의 예시 기업 10곳씩과 한 문단 서술 |
| `data/persona_examples_scitech_40.csv` | 40 | (4.0판) 전문·과학·기술 서비스업 예시 기업 40곳과 서술 |
| `data/persona_examples_ceo_280.csv` | 280 | (4.1판) 위 예시 280곳의 대표자 속성(NVIDIA Nemotron-Personas-Korea를 고쳐 옮긴 것) |
| `data/persona_narratives_v2_1030.csv` | 1,030 | 제조업 1,030곳의 문장 틀 서술(2.1판에서 `서술_소득수준포함` 열 더함, 4.0판에서 서술 글 바뀜) |
| `data/sample_300_v2.csv` | 300 | 제조업 본판의 보기 300줄(앞 280줄과 큰 기업 줄 20줄) |
| `data/SHA256SUMS.txt` | | 위 파일들의 지문 |
| `src/` | | 만드는 스크립트(파이썬 표준 라이브러리만 씀)와 검증 스크립트. `src/kosis_raw/`는 재료로 쓴 KOSIS 집계표(공개 API로 받은 그대로), `src/datagokr/`는 국민연금 가입 사업장 자료에서 센 칸 집계(원자료는 싣지 않음), `src/읽은표_KOSIS_중소기업기본통계_2024.txt`는 KOSIS 화면에서 옮겨 적은 표, `src/scorecard.py`는 (4.6판) 자동 품질 성적표 |
| `examples/` | | 표준 라이브러리만 쓰는 예제 다섯(01~05)과 pandas를 쓰는 Colab 노트북 둘(`04_llm_survey_pretest.ipynb` 설문 문항 점검, `06_quickstart_pandas.ipynb` 빠른 시작) |
| `docs/index.html` | | 가상 기업 탐색기(GitHub Pages 화면 한 장, 바깥 글꼴·프로그램을 불러오지 않음). 자료는 같은 폴더의 `docs/explorer_data.js`(예시 280곳과 대표자 280명 CSV를 옮긴 것), 링크 미리보기 그림은 `docs/og_preview.png` |
| `docs/상세_안내.md` | | 열 설명, 서술, 단계별 검증 등급, 재료로 쓴 통계, 한계, 이용 조건(옛 README의 글 그대로) |
| `docs/방법과_검증.md` | | 만든 방법, 견줘 본 것과 통과하지 못한 것, 해 보고 싣지 않은 것 |
| `docs/data_dictionary_en.md` | | 영어 열 사전(Data dictionary in English) |
| `CHANGELOG.md` | | 판마다 바뀐 것(판 2.0 ~ 4.6, 1판과 견준 표 포함) |
| `CITATION.cff` | | 인용 정보(깃허브의 「Cite this repository」) |
| `LICENSE`, `LICENSE-DATA.md` | | 이용 조건(코드 MIT, 가상 기업 자료·문서·`src/datagokr/` 칸 집계 CC BY 4.0, KOSIS 표는 별도) |

---

## 더 자세한 설명은 어디에 있나요

- **[docs/상세_안내.md](docs/상세_안내.md)**: 열 설명(본판·실험 열 파일), 서술, 단계별 검증 등급, 1판의 열에 대한 설명, 어떻게 만들었나, 재료로 쓴 통계, 맞춘 것·견줘 본 것·확인하지 못한 것, 한계, 이용 조건과 출처 표시. 4.2판까지 이 README에 있던 글을 그대로 옮겼습니다. 영어 열 사전이 「기준 문서」라고 부르는 한국어 설명은 이 README와 이 문서를 함께 가리킵니다.
- **[CHANGELOG.md](CHANGELOG.md)**: 판 2.0 ~ 4.6에서 바뀐 것과 이전 판 파일이 있는 커밋, 판 번호 규칙.
- **[docs/방법과_검증.md](docs/방법과_검증.md)**: 만든 방법, 미리 정한 잣대와 결과, 통과하지 못한 것, 어느 열 짝을 서로 무관하게 뽑았는지(12-1), 해 보고 싣지 않은 것.

---

## 검증 결과와 한계

열마다 검증 등급이 다릅니다. **사전 검증**은 방법과 잣대를 적어 둔 뒤 처음 받은 표로 판정한 것이고, 그 밖에 **다시 잼**(이미 본 표로 다시 판정, 독립 검증이 아님), **방법 고침**, **검증 없음**이 있습니다.

- 통과하지 못하거나 판정할 수 없던 업종과, 표와 맞지 않은 열(재무 열 등)은 싣지 않았습니다.
- 공개 판에서 검증을 통과하지 못한 자본금 열은 본판이 아니라 실험 열 파일로 냈습니다.
- 1인 창조기업 두 열(4.4판)은 견줄 표가 없어 검증하지 못했고, 실험 열 파일로 냈습니다. 대상도 「종사자 1명 + 업종」으로 잡은 근사입니다. 조사 기준일은 2024-12-31이고 조사 모집단 틀은 2023-12-31 기준 기업통계등록부라, 본판(2024년)과 기준이 한 해 다릅니다.
- 시나리오 노출 세 열(4.5판)은 **예측이 아니라 노출 꼬리표**입니다. 충격을 넣은 결과 값이나 폐업 표시는 없고, 그 경로를 과거 사건으로 시험하지도 않았습니다. 내연 노출 몫 47%와, 1순위 위탁기업이 대기업인 몫을 모든 업종에 똑같이 넣은 것은 가정입니다.
- 업종 미상 복원 열(4.6판)은 시도 × 중분류 기업 수 합계만 원표에 맞춘 실험 열입니다. 본판의 성향 열 · 실험 열은 원래 「미상」 묶음으로 뽑혔으므로, 복원한 업종과 그 열들 사이의 관계를 분석하지 마십시오. 원표가 가린(*) 칸의 몫은 역산하지 않고 「미상」으로 두었습니다.
- 대표자 성별 열은 둘입니다. `대표자성별_2024`(실태조사 비율, 소기업(소상공인 제외) · 중기업만)와 `대표자성별_기본통계`(기본통계 여성경영인 표)는 **따로 뽑아 서로 독립**이라, 둘 다 값이 있는 줄의 21.0%(전문·과학·기술 25.5%)에서 서로 다릅니다(따로 뽑았을 때 기대되는 만큼). 한 기업의 성별로 두 열을 섞어 쓰지 말고 목적에 맞는 하나만 쓰십시오.
- 통과하지 못한 대조가 있는 채 본판에 실은 열도 있습니다(조직형태, `대표자성별_기본통계` — 아래 표).
- 그 까닭과 숫자는 [docs/방법과_검증.md](docs/방법과_검증.md)에 있습니다.

### 공개 파일의 합계

큰 기업 줄은 기업규모가 「중소기업 외」 또는 「중기업 이상(합침)」인 4,570줄(0.75%, 제조업 본판)이고, 종사자 수·매출액·업력을 비우고 구간과 조직형태만 남겼습니다. 수가 적어 한 줄의 값이 어느 실제 기업의 값처럼 읽히기 쉬워서입니다. 이 저장소의 스크립트를 돌리면 비우기 전의 값이 그대로 다시 나옵니다.

「표와 같다」는 것은 값을 비우기 전의 이야기입니다. 공개 파일의 열을 그대로 더하면 큰 기업 몫이 빠집니다. 2판에서도 같습니다(종사자 수·매출액은 1판과 같음).

| | 만들 때(비우기 전) | 공개 파일의 열을 더한 값 | 표 |
|---|---|---|---|
| 기업 수 | 611,107곳 | 611,107줄 | 611,107곳 |
| 종사자 | 5,053,197명 | 3,315,255명 | 5,053,197명 |
| 매출액 | 26,620,601억 원 | 7,945,297억 원 | 26,620,588억 원 |

큰 기업은 줄 수로는 0.75%이지만 종사자의 34%, 매출의 70%를 차지합니다. 제조업 전체의 종사자나 매출을 보시려면 이 파일이 아니라 원표를 쓰셔야 합니다. 여기서 「표와 같다」는 기업규모 묶음까지 나눈 칸마다의 합계가 같다는 뜻입니다(매출은 표의 칸들이 저마다 반올림돼 있어 전체로 13억 원 다름).

### 주요 열의 검증 요약

| 열 / 업종 | 등급·방식 | 결과 |
|---|---|---|
| 제조업 시도별 종사자·매출 규모 분포 | 기업생멸행정통계와 대조(결과를 본 뒤 17개 시도로 넓혀 잰 것, 독립 검증 아님) | 「시도 − 전국」 모양의 어긋남 평균 2.94%p(종사자) · 4.94%p(매출). 지역 차이를 넣지 않은 판(6.24%p · 7.38%p)보다 작음 |
| 전문·과학·기술 서비스업(4.0판) | 기업생멸행정통계 시도별 규모 분포(17개 시도 중 13곳 이상) | 종사자 14곳 · 매출 13곳으로 경계에 걸린 통과. 씨앗 다섯 번 가운데 한 번은 매출 11곳. 같은 잣대로 시험한 다른 업종은 숙박음식·정보통신이 통과하지 못했고, 도소매·건설·교육 서비스업(4.2판에 시험)은 판정 불가 |
| 조직형태(2판) | 사전 검증 | 부가가치세 신고 분포 대조 둘은 통과하지 못함 |
| 대표자성별_기본통계 | 사전 검증, 공개한 열은 다시 잼 | 시도별 「여성 대표 기업의 종사자 비중」 15/17곳(기준 13곳) 통과. 시도 × 업종 칸의 지역 차이는 통과하지 못함 |
| 소득수준_연금고지액 | 사전 검증 | 광업제조업조사 업종별 1인당 급여와 업종 순위 상관 **0.805**(기준 0.6)로 통과 |
| 자본금규모_실험(4.2판) | 공개 전 작업 판에서 사전 검증, 공개한 열은 다시 잼 | 작업 판 11/15칸 통과 → 공개 본판 위 8/15칸으로 통과하지 못함 → 실험 열 파일로 냄 |
| 소상공인 일곱 열 · 대표자연령대_실험 | 검증 없음 | 표의 비율에 맞췄으나 견줄 표가 없음 → 실험 열 파일 |
| 수위탁_실험 · 내연차부품노출_실험 · 시도업종입지계수_실험(4.5판) | 칸 분포 맞춤 · 공표표 계산, 1순위 대기업 몫(전 업종 같은 값)과 내연 노출 47%는 검증 없음(가정) | 실태조사 · 광업제조업조사 2024 표의 몫에 배정 단위마다 정확한 개수로 맞춤(같은 표에 다시 댄 자기검사라 검증이 아님). 뽑은 두 열은 배정 단위 안에서 다른 열과 무관, 입지계수는 계산값 → 실험 열 파일 |
| 복원_산업중분류_실험(4.6판) | 공표 합계 맞춤(자기검사) | 시도 × 중분류 기업 수가 공표된 57개 칸 모두 칸 합계 오차 0, 시도 × 중분류 거리 2.91%p → 0.00%p, 업종 「미상」 비중 3.53% → 0.61%. 같은 표에 맞춘 것이라 검증이 아님. 칸 안에서 어느 기업이 어느 업종으로 갈지는 크기 순위 + 무작위(실험) → 실험 열 파일 |
| 1인창조_첫매출기간_실험 · 1인창조_주요거래처_실험(4.4판) | 검증 없음 | 1인 창조기업 실태조사의 업종 줄 분포에서 기업마다 따로 뽑음. 뽑은 결과가 그 분포와 맞는지만 봄(R10을 반영한 기대 분포와의 업종 줄 최대 차 0.12%p. 같은 표에 다시 댄 자기검사라 검증이 아님). 업종 대분류와 R10(업력 「1년 이하」는 첫 매출 「1년 이상」을 받지 않음) 말고는 다른 열과 관계가 없음 → 실험 열 파일 |

열마다의 전체 등급표와 한계는 [docs/상세_안내.md](docs/상세_안내.md), 자세한 숫자와 해 보고 버린 시도는 [docs/방법과_검증.md](docs/방법과_검증.md)에 있습니다.

---

## 다시 만드는 법

```
cd src
python make_firms5.py
python make_firms9.py fit
python make_firms6.py fit 조직형태
python make_firms10.py
python make_firms11.py
python make_firms15.py cells
python make_firms16.py
python make_public2.py
python persona_check.py
python persona_write.py
python persona_sample.py
```

전문·과학·기술 서비스업(4.0판)은 그다음에 이어서 돌립니다(제조업 파일은 건드리지 않음).

```
python sector.py make M
python step28.py s1
python step28.py s2 fit
python step28.py s3 fit
python step28.py s45
python step28.py s6
```

- `make_firms5.py`는 1판 파일(`가상기업_제조업_2024_공개용.csv`)을 만듭니다(1분쯤).
- 그다음 차례대로 돌리면 아래 파일이 생깁니다. 이름은 다르지만 내용은 `data/`의 파일과 같습니다. `data/SHA256SUMS.txt`에는 압축 파일과 「압축을 푼 것」의 지문이 따로 적혀 있으니, 만든 파일은 「압축을 푼 것」의 지문과 견주십시오.

| 스크립트가 만드는 파일 | `data/`의 파일 |
|---|---|
| `src/공개준비/2판/가상기업_제조업_2024_본판.csv` | `synthetic_firms_kr_mfg_2024_v2.csv.gz`를 푼 것 |
| `src/공개준비/2판/가상기업_제조업_2024_실험열.csv` | `synthetic_firms_kr_mfg_2024_v2_experimental.csv.gz`를 푼 것(2.1판) |
| `src/페르소나_예시묶음_업종별10.csv`(저장소에 싣지 않음, `persona_sample.py`가 만듦) | `persona_examples_by_industry_240.csv`(이름만 다름, 3.1판) |
| `src/공개준비/M/가상기업_전문과학기술_2024_본판.csv`, `…_실험열.csv` | (4.0판) `synthetic_firms_kr_scitech_2024_v4.csv.gz`, `…_experimental.csv.gz`를 푼 것 |
| `src/공개준비/M/페르소나_예시묶음_전문과학기술.csv` | (4.0판) `persona_examples_scitech_40.csv`(이름만 다름) |
| `src/페르소나_서술_1000.csv` | `persona_narratives_v2_1030.csv`(이름만 다름, 2.1판) |
| (스크립트가 만들지 않음) | `sample_300_v2.csv`: 본판에서 1판 보기(`make_firms5.py`가 만드는 `가상기업_제조업_2024_공개용_보기300.csv`)와 같은 번호의 300줄을 같은 차례로 뽑은 것 |

1인 창조기업 실험 열(4.4판)은 저장소 맨 위에서 `data/`의 본판 압축 파일을 읽어 만듭니다. 결과 폴더의 `mfg_1인창조_실험.csv`·`scitech_1인창조_실험.csv`가 `data/`의 `…_oneperson_experimental.csv.gz`를 푼 것과 같습니다.

```
python src/step53_attach.py data <결과 폴더>
```

시나리오 노출 실험 열(4.5판)도 `data/`의 제조업 본판 압축 파일을 읽어 만듭니다. 결과 폴더의 `mfg_시나리오노출_실험.csv`가 `data/`의 `…_scenario_exposure_experimental.csv.gz`를 푼 것과 바이트까지 같습니다(압축 파일끼리는 압축 시각 때문에 다를 수 있음).

```
python src/step59_exposure.py data <결과 폴더>
```

업종 미상 복원 실험 열(4.6판)도 `data/`의 제조업 본판 압축 파일과 `src/kosis_raw/`의 `BR11_A001`·`B001`·`C001`을 읽어 만듭니다. 결과 폴더의 `mfg_업종미상복원_실험.csv`가 `data/`의 `…_industry_recovery_experimental.csv.gz`를 푼 것과 바이트까지 같습니다. 관문(칸 합계 · 규모 범위 · 원본 줄 그대로 등)이 하나라도 어긋나면 csv를 남기지 않습니다.

```
python src/step73_unmask_industry.py data <결과 폴더>
```

자동 품질 성적표(4.6판)는 `data/`의 모든 파일과 `src/kosis_raw/`·`src/datagokr/`만 읽어, 파일별 무결성(줄 · 열 · 빈칸 · SHA256SUMS 대조), 공표표 대비 거리(생성에 쓴 표의 맞춤 확인과 안 쓴 표의 다시 잼), 건강 지표를 `품질성적표_v4.6.json`·`.md`로 씁니다. 통과 · 실패 기준은 두지 않았습니다.

```
python src/scorecard.py --data data --raw src/kosis_raw --raw src/datagokr --out <결과 폴더>
```

- 이 저장소의 `src/`만 놓은 빈 폴더에서 위 파일들(4.0판의 전문·과학·기술 서비스업 파일과 고친 서술 포함)의 지문이 같음을 확인했습니다(Python 3.12.10, Windows. 다른 판에서 같은 결과가 나오는지는 확인하지 않았습니다). 모두 합쳐 몇 분 걸립니다.
- 같은 씨앗을 쓰므로 돌릴 때마다 같은 결과가 나옵니다.
- 2판의 검증 숫자는 `python make_firms9.py judge`, `python make_firms6.py judge 조직형태`, `python make_firms15.py judge`로 다시 낼 수 있습니다. 4.0판 업종의 넓히기 판정은 `python sector.py judge M`(지금 방법의 판정), 열 검증은 `python step28.py s2 judge`·`python step28.py s3 judge`로 냅니다. 모두 저장소에 실린 표만 쓰고 원자료나 키가 필요 없습니다(`make_firms15.py judge`는 `cells`를 먼저 돌린 뒤).
- `make_firms15.py cells`와 그 뒤의 `make_firms16.py`(3.0판의 엮기)는 국민연금 원자료 없이 `src/datagokr/`의 칸 집계만으로 소득 수준 열을 만듭니다. 원자료로 집계를 만드는 `fit`은 원자료 파일이 있어야 돌아갑니다(원자료는 싣지 않음. 공공데이터포털에서 같은 판을 받으면 다시 셀 수 있음).
- 표를 새로 받으려면 `src/kosis_fetch.mjs`(Node 18 이상)를 씁니다. KOSIS 공개 API 키는 각자 발급받아 파일에 두고, 그 경로를 환경 변수 `KOSIS_KEY_FILE`에 넣습니다. 이 저장소에는 키가 없습니다.

---

## 인용과 출처 표시

- 인용은 저장소 오른쪽의 「Cite this repository」(`CITATION.cff`)나 Zenodo의 인용 번호 https://doi.org/10.5281/zenodo.24652090 (모든 판을 아우르는 번호, 판마다 따로 번호가 있음)를 쓰십시오.
- 쓰실 때의 표기 예: 「synthetic-firms-kr 4.6, syntab-kr, https://github.com/syntab-kr/synthetic-firms-kr, CC BY 4.0. 가상 기업 자료이며 통계가 아님. 재료로 쓴 자료: KOSIS 국가통계포털의 중소기업기본통계·중소기업실태조사·소상공인실태조사(중소벤처기업부), 1인 창조기업 실태조사(중소벤처기업부 · 창업진흥원), 기업활동조사·전국사업체조사·기업생멸행정통계·광업제조업조사(국가데이터처), 중소기업경기전망조사(중소기업중앙회), 공공데이터포털의 국민연금 가입 사업장 내역(국민연금공단), 2026-11 조회(1인 창조기업 실태조사는 2026-12 조회).」 고쳐 쓰셨다면 고쳤다는 것도 함께 적어 주십시오.
- `data/persona_examples_ceo_280.csv`를 쓰실 때는 NVIDIA 「Nemotron-Personas-Korea」(CC BY 4.0)의 출처도 함께 밝혀 주십시오.
- 이용 조건 전체(KOSIS 원표의 이용지침, 국민연금 칸 집계의 출처 표시 포함)는 [docs/상세_안내.md](docs/상세_안내.md)의 「이용 조건과 출처 표시」, [LICENSE](LICENSE), [LICENSE-DATA.md](LICENSE-DATA.md)에 있습니다.

---

## 의견 · 필요한 업종 제안

이 자료를 테스트 DB, 강의 실습, 언어 모델 페르소나 실험 등에 써 보셨거나, 있으면 좋을 업종·형태(예: SQLite 파일, 다른 업종, 활용 예제)가 있으면 [Issues](https://github.com/syntab-kr/synthetic-firms-kr/issues)에 남겨 주십시오.

## 만든 사람

syntab-kr
