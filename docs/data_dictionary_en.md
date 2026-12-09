# Data dictionary (English)

Synthetic firm-level records, not statistics. Column names and values are in Korean; this page glosses them. The Korean README is the authoritative documentation (limitations, validation, which columns are unvalidated).

## Files

| File | Rows | Content |
|---|---|---|
| `data/synthetic_firms_kr_mfg_2024_v2.csv.gz` | 611,107 | Manufacturing (KSIC C, divisions 10–34), main file |
| `data/synthetic_firms_kr_mfg_2024_v2_experimental.csv.gz` | 611,107 | Manufacturing, experimental (unvalidated) columns, joined by `번호` |
| `data/synthetic_firms_kr_scitech_2024_v4.csv.gz` | 355,406 | Professional, scientific and technical services (KSIC M, divisions 70–73), main file (v4.0) |
| `data/synthetic_firms_kr_scitech_2024_v4_experimental.csv.gz` | 355,406 | Same, experimental columns |
| `data/persona_narratives_v2_1030.csv` | 1,030 | Template-based Korean descriptions of manufacturing firms |
| `data/persona_examples_ceo_280.csv` | 280 | (v4.1) Owner attributes for the 280 example firms, joined by `번호`: education, major, marital status, household type, hobbies; work narrative and summary for 6 firms only. Adapted from NVIDIA Nemotron-Personas-Korea (CC BY 4.0): persons matched on sex, age band and region; names replaced with 「대표」; hobby texts mentioning a workplace blanked. Place names, finer ages and health remarks inside the texts belong to the synthetic person, not to the firm. Not directly linked to firm sales, employment, finance or age of business |
| `data/synthetic_firms_kr_mfg_2024_v4_capital_experimental.csv` | 54,213 | (v4.2) Manufacturing corporations with 10 or more employees and non-blank values: `번호`, `자본금규모_실험` (paid-in capital band: 1억 미만 under KRW 0.1 bn / 1~2억 / 2~5억 / 5~10억 / 10~50억 / 50~100억 / 100~500억 / 500억 이상 KRW 50 bn or more). Joined by `번호`. Drawn from the Mining and Manufacturing Survey 2024 shares within industry × employee-size cells, weakly coupled with sales. A pre-set check (sales ratios by capital band within employee bands of 50 or more, capital KRW 0.5 bn or more; Survey of Business Activities 2024) was passed on the pre-release file but failed when re-measured on the released file, where large-firm rows are blanked and missing from the 300+ band. The check also passes when capital is unrelated to sales, so it says only that the ratios match within a factor of 1.5. Only 11% of the rows (50+ employees, capital KRW 0.5 bn or more) are covered by the check. Do not analyse its relation to sales or employment (methods doc, section 13) |
| `data/synthetic_firms_kr_mfg_2024_v4_oneperson_experimental.csv.gz`, `data/synthetic_firms_kr_scitech_2024_v4_oneperson_experimental.csv.gz` | 611,107, 355,406 | (v4.4) One-person creative enterprise columns, joined by `번호`: `1인창조_적용후보` (예 yes / 아니오 no: one person engaged (종사자 1명) and an industry covered by the survey; manufacturing excludes divisions 12, 19, 24 but includes 12,045 firms whose division is unknown (미상). An approximation, not legal status), `1인창조_첫매출기간_실험` (time from start-up to first sales: 3개월 미만 under 3 months / 3~6개월 미만 3 to under 6 months / 6~9개월 미만 6 to under 9 months / 9개월~1년 미만 9 months to under 1 year / 1년 이상 1 year or more), `1인창조_주요거래처_실험` (main customer type: 소비자(B2C) consumers / 기업체(B2B) businesses / 정부·공공(B2G) government and public bodies / 기타 other). Blank when `1인창조_적용후보` is 아니오. Drawn per firm from the industry-level distribution of the One-person Creative Enterprise Survey (KOSIS `DT_2024_A034`, `DT_2024_A053`, 2025 edition; survey reference date 2024-12-31, population frame the 2023-12-31 business register, one year before the 2024 base data), independently of each other and of all other columns except the industry section, and except that firms aged 1 year or less never get 1년 이상. Unvalidated: the only check compares the draws with the same tables. The tables pool sole proprietors and corporations, so the columns carry no difference by legal form, region, division, size or sales. The survey population (245,976 manufacturing, 129,614 services firms) is smaller than the eligible rows here (307,241 and 250,070). Do not read relations with other columns (methods doc, section 14) |
| `data/synthetic_firms_kr_mfg_2024_v4_scenario_exposure_experimental.csv.gz` | 611,107 | (v4.5) Manufacturing scenario exposure columns, joined by `번호`. **Exposure tags, not forecasts**: no shocked outcomes or closure flags. `수위탁_실험` (subcontracting: 수급기업·1순위 위탁기업 대기업 supplier whose contracting (parent) firm with the largest supply value is large / 수급기업·1순위 위탁기업 중소 the same firm is an SME / 수급기업 아님 not a supplier; small (excluding micro) and medium firms only, 64,486 rows; supplier share fitted to industry x size cells of the SME Survey 2024; the large-parent share is one manufacturing-wide value per size class applied to all industries, an assumption). `내연차부품노출_실험` (신품 부품·내연 노출 new-parts maker exposed to the internal-combustion powertrain / 신품 부품·노출 아님 new-parts maker, not exposed / 부품 아님 not a new-parts maker (vehicles and engines, bodies and trailers, or remanufactured parts); motor vehicles (division 30) with 10 or more employees among those rows, 3,271 rows; new-parts share by employment size band from the Mining and Manufacturing Survey 2024, so it varies with firm size; the 47% exposure share is an assumption from a 2021 industry survey). `시도업종입지계수_실험` (employment location quotient of the firm's province x industry division, denominator manufacturing employment, Mining and Manufacturing Survey 2024, establishments with 10 or more employees; computed, not drawn; regional concentration only, not a trade link; blank where the industry is unknown or the cell is confidential or absent). Blank means outside the target rows, not "no". The two drawn columns are independent of other columns within their allocation units. Unvalidated beyond self-checks against the source tables. Methods section 15. |
| `data/synthetic_firms_kr_mfg_2024_v4_industry_recovery_experimental.csv.gz` | 611,107 | (v4.6) Manufacturing industry-recovery column, joined by `번호` (same row order): `복원_산업중분류_실험` (division code; equals the main file where the division is known), `복원_산업이름_실험` (division name, `미상` when still unknown), `복원_구분` (원본유지 kept from main file 589,551 / 공표합계복원 restored to a published province x division total 17,804 / 완전가림미상 still unknown because the KOSIS cell total is suppressed 3,752). Only cell totals match the published table; which firm goes to which division within a cell is experimental (size rank plus noise). Other columns were drawn within the unknown pool: do not analyse relations between the restored division and them. Methods section 16-1 |
| `data/persona_examples_by_industry_240.csv`, `data/persona_examples_scitech_40.csv` | 240, 40 | Example firms balanced by industry and size, with descriptions (not representative; do not compute shares) |

All CSV files are UTF-8 with BOM (`encoding="utf-8-sig"`). **Blank cells are not zero**: they mean "not assigned" (see "Blank when").

## Main file columns

| Column | Meaning | Values / unit | Blank when |
|---|---|---|---|
| 번호 | Row ID (no meaning) | e.g. `가상-000001`, `가상-M-0000001` | — |
| 시도 | Region (17 provinces/metropolitan cities) | 서울 Seoul, 경기 Gyeonggi, … | — |
| 산업중분류 · 산업이름 | KSIC division code · name | `10` 식료품 (food), `70` 연구개발 (R&D), … `미상` = masked industries pooled | — |
| 기업규모 | Legal size class | 소상공인 micro, 소기업(소상공인 제외) small (excl. micro), 중기업 medium, 중소기업 외 large; `…(합침)` = masked classes pooled | — |
| 조직형태 | Legal form | 개인기업 sole proprietorship, 법인기업 corporation | cells with <3 firms |
| 종사자수 | Persons employed (incl. owners) | persons | large-firm rows |
| 매출액_백만원 | Sales | million KRW | large-firm rows |
| 종사자규모 · 매출액규모 | Employment band · sales band | 11 / 8 bands | cells with <3 firms |
| 업력 | Firm age band | 11 bands | large-firm rows |
| 설비투자_2024 | Capital investment in 2024 | 함 yes / 안 함 no | outside small (excl. micro) and medium firms |
| 경기전망_2024 | Business outlook (5 levels) | 매우나쁨 … 매우좋음 | sales ≤ 500 million KRW, large firms |
| 채용계획인원_기대값 | Expected planned hires (cell rate × employees, fractional; not a firm's answer) | persons | as 설비투자 |
| 연구개발_2024 | R&D in 2024 | 함 / 안 함 | as 설비투자 |
| 수출_2024 | Export mode | 내수 domestic only, 직접수출 direct, 간접수출 indirect, 직접·간접 병행 both | as 설비투자 |
| 사업전환_최근3년 | Business conversion in last 3 years | 5 levels | as 설비투자 |
| ESG경영_2024 | ESG awareness/adoption | 5 levels | as 설비투자 |
| 주사업장보유_2024 | Main site owned or leased | 자가 owned, 임차 leased, 자가·임차 병행 both | as 설비투자 |
| 대표자연령대_2024 · 대표자성별_2024 | Owner age band · sex (from the SME Survey shares) | 6 bands · 남 male / 여 female | as 설비투자 |
| 대표자성별_기본통계 | Owner sex fitted to SME Basic Statistics (all firms) | 남 / 여 | cells with <3 firms |

## Experimental file columns (unvalidated except as noted)

| Column | Meaning |
|---|---|
| 대표자연령대_실험 | Owner age band (5 bands), all firms |
| 사업장운영장소, 창업형태, 창업동기, 사업장점유형태, 전자상거래실적, 향후운영계획, 승계여부 | Micro-enterprise attributes (site type, start-up type, motive, site tenure, e-commerce, future plan, succession). Micro firms only. **In professional services, blank for divisions 70–71** (the source survey barely covers them) |
| 소득수준_연금고지액 | Relative income band from national-pension contributions (낮은 편 low / 가운데 middle / 높은 편 high). Manufacturing corporations with ≥3 employees only; blank in professional services |

## Narratives

`서술` and `서술_소득수준포함` are one-paragraph Korean descriptions filled from the columns by templates (no language model). They add nothing that is not in the columns.

## Reading in Python / R

```python
import pandas as pd
url = "https://github.com/syntab-kr/synthetic-firms-kr/raw/main/data/synthetic_firms_kr_mfg_2024_v2.csv.gz"
df = pd.read_csv(url, compression="gzip", encoding="utf-8-sig", dtype=str, keep_default_na=False)
```

```r
df <- readr::read_csv("https://github.com/syntab-kr/synthetic-firms-kr/raw/main/data/synthetic_firms_kr_mfg_2024_v2.csv.gz",
                      col_types = readr::cols(.default = "c"), na = character(),
                      locale = readr::locale(encoding = "UTF-8"))
```

The R code was not tested. Reading every column as text keeps blank cells as blanks; convert `종사자수` and `매출액_백만원` to numbers yourself and keep blanks out of sums.
