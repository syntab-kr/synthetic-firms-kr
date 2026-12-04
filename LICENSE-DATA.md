# 자료의 이용 조건

## 가상 기업 자료 (`data/`, `docs/explorer_data.js`), 문서 (`README.md`, `CHANGELOG.md`, `docs/`의 `.md`), 그림 (`docs/og_preview.png`), 칸 집계 (`src/datagokr/`)

Creative Commons Attribution 4.0 International (CC BY 4.0).
https://creativecommons.org/licenses/by/4.0/

`docs/explorer_data.js`는 가상 기업 탐색기(`docs/index.html`)가 읽도록 `data/persona_examples_by_industry_240.csv`, `data/persona_examples_scitech_40.csv`, `data/persona_examples_ceo_280.csv`(예시 280곳과 대표자 280명)를 웹 화면용으로 옮긴 파일입니다. 값은 CSV와 같고, 이 파일에도 CC BY 4.0과 아래 Nemotron-Personas-Korea의 출처 표시가 똑같이 적용됩니다. `docs/og_preview.png`는 탐색기 주소를 붙였을 때 보이는 링크 미리보기 그림이며, 이 저장소가 만든 것입니다.

출처를 밝히면 자유롭게 쓰고, 고치고, 다시 나눌 수 있습니다. CC BY 4.0에 따라 고쳐 쓰셨다면 고쳤다는 것도 밝혀 주십시오. 이 자료가 **가상의 기업**이며 통계 수치를 그대로 옮긴 것이 아니라는 점도 함께 밝혀 주시기를 부탁드립니다(이용 조건에 더하는 제한은 아닙니다).

문서에 옮겨 적은 통계 수치(표의 값이라고 적은 것)는 각 통계의 것이며 CC BY 4.0의 대상이 아닙니다. 어느 표의 값인지는 `docs/방법과_검증.md` 7절에 있습니다.

## KOSIS에서 받은 표 (`src/kosis_raw/`, `src/읽은표_…txt`)

위 CC BY 4.0은 이 표들에 적용되지 않습니다. KOSIS 국가통계포털(kosis.kr)에서 받은 통계표이며(`kosis_raw/`는 공개 API로 받은 그대로, `읽은표_…txt`는 화면에서 옮겨 적은 것) KOSIS 통계정보 이용지침(https://kosis.kr/serviceInfo/useGuide.do)을 따릅니다. 지침의 요지는 출처(통계 이름, 작성기관, KOSIS)를 밝힐 것, 수치와 뜻을 바꿔 배포하지 말 것, 개인·사업체를 알아낼 목적으로 다른 정보와 잇지 말 것입니다. 통계가 고쳐질 수 있으므로 쓰실 때는 KOSIS에서 새로 받으시기를 권합니다.

## 국민연금 자료로 만든 칸 집계 (`src/datagokr/`)

국민연금공단 「국민연금 가입 사업장 내역」(공공데이터포털 15083277, 2025-01-23 등록 판, 자료생성년월 2024-12)에서 이 저장소가 센 집계입니다. 원자료(사업장 명부)는 싣지 않았고, 사업장 30곳 이상인 칸의 구간별 사업장 수와 100원 단위로 반올림한 구간 경계만 있습니다. 30곳 이상인 칸 가운데에도 한 구간이 1~2곳인 칸이 있고, 더 넓은 칸의 합계에서 실린 칸을 빼면 30곳 미만 묶음의 수가 계산됩니다. 그래도 가리지 않은 것은, 원자료가 사업장 이름·가입자 수·고지액까지 사업장별로 공개된 자료라 누구나 원자료에서 각 사업장의 구간을 바로 셀 수 있어, 이 집계로 새로 드러나는 정보가 없기 때문입니다(2026-11-29 결정). 집계에는 위 CC BY 4.0이 적용되며, 쓰실 때는 원자료의 출처(국민연금공단, 공공데이터포털)를 함께 밝혀 주십시오. 원자료의 이용 조건은 공공데이터포털 화면에 「이용허락범위 제한 없음」으로 적혀 있습니다(2026-11-29 확인). 원자료가 고쳐질 수 있으므로 필요하면 공공데이터포털에서 새로 받으시기를 권합니다.

## Nemotron-Personas-Korea에서 옮긴 대표자 열 (`data/persona_examples_ceo_280.csv`, 같은 값을 옮긴 `docs/explorer_data.js`의 대표자 속성)

NVIDIA 「Nemotron-Personas-Korea」(https://huggingface.co/datasets/nvidia/Nemotron-Personas-Korea , 2026-11-30에 받은 공개 판, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/)의 인물 속성과 서술을 **고쳐 옮긴 것**입니다. 고친 것: 가상 기업과 성별 · 나이대 · 시도가 같은 사람을 고름, 직업 서술(`professional_persona`)과 요약(`persona`)은 6곳만 싣고 사람 이름을 「대표」로 바꿈, 일터가 나오는 취미 글(`hobbies_and_interests`)을 비움, 정확한 나이 · 시군구 열은 싣지 않음(글 속의 지명 · 나이 표현은 남아 있음). 열과 원본 항목의 대응은 `docs/방법과_검증.md` 12-2. 이 파일에도 CC BY 4.0이 적용되며, 쓰실 때는 이 저장소와 함께 Nemotron-Personas-Korea(NVIDIA)의 출처를 밝혀 주십시오.

## 스크립트 (`src/`의 `.py`·`.mjs`, `examples/`의 `.py`·`.ipynb`, `docs/index.html`)

MIT. `LICENSE` 파일을 보십시오. 노트북(`.ipynb`)과 탐색기 화면(`docs/index.html`)의 코드도 MIT이고, 그 화면·노트북이 읽어 보여 주는 가상 기업 자료와 대표자 속성은 위의 CC BY 4.0을 따릅니다.
