# VERReport

Verification 결과(Google Test, llvm-cov 커버리지, Cppcheck, Lizard)를 하나의 HTML 대시보드와 도구별 상세 페이지로 만들어 주는 Python 도구입니다.
**표준 라이브러리만 사용**하며, 차트는 인라인 SVG라 오프라인(Jenkins 아카이브 등)에서도 그대로 열립니다.

## 사용법

```powershell
python -m verreport --reports ..\clang\ClaudeClang\reports --out out
# out\index.html 을 브라우저로 열기
```

| 옵션 | 설명 |
|---|---|
| `--reports DIR` | 입력 디렉터리 (필수) |
| `--out DIR` | HTML 출력 위치 (기본 `out`) |
| `--config FILE` | 임계값 JSON (기본: 현재 디렉터리의 `config.json`) |
| `--build-time STR` | 빌드 시각 덮어쓰기 (기본: gtest XML 최초 timestamp, 없으면 현재 시각) |
| `--build-number N` | 빌드 번호 (기본: 환경변수 `BUILD_NUMBER`) |
| `--fail-on-violation` | 판정이 FAIL 이면 종료 코드 1 (CI 게이트용) |

## 입력 디렉터리 구조

```
reports/
├─ test/<suite>.xml                 Google Test XML (스위트별 1개)
├─ coverage/<suite>/summary.json    llvm-cov export 요약
├─ coverage/<suite>/coverage.lcov   함수/라인 상세 (선택)
├─ cppcheck.xml                     Cppcheck XML v2
└─ lizard.xml                       Lizard XML (cppncss)
```

없는 항목은 "데이터 없음"으로 표시되며 오류로 중단되지 않습니다.

## 페이지

- `index.html` 총괄 대시보드: 빌드 시각, 전체 판정, 도구별 카드(차트 + 요약 + **상세 결과 보기** 버튼), 총괄 표
- `gtest.html` 스위트 → 테스트 클래스 → 케이스 (실패 메시지 포함)
- `coverage.html` 스위트 → 모듈 → 파일 → 함수 (미실행 라인 표시), 파일 목록 표
- `cppcheck.html` 모듈 → 파일 → 위반 항목
- `lizard.html` CCN 초과 / 함수 라인 초과 함수를 모듈 → 파일 → 함수로 표시

모든 표는 헤더 클릭 정렬과 검색을 지원합니다.

## 판정 기준 (`config.json`)

```json
{
  "lizard":   { "max_ccn": 10, "max_nloc": 80 },
  "coverage": { "lines": 80, "functions": 80, "branches": 70, "mcdc": null },
  "cppcheck": { "fail_on": ["error", "warning", "performance", "portability"] }
}
```

- 커버리지 목표가 `null`이면 해당 지표는 판정에서 제외합니다.
- Lizard의 "함수 라인 수"는 주석을 제외한 NCSS 기준입니다.
- 함수별 커버리지는 lcov의 함수 시작 라인부터 다음 함수 시작 직전까지를 범위로 하는 근사값입니다.
- 모듈은 `src/<module>/...` 경로의 `<module>`입니다.

## 개발

```powershell
python -m pytest
```

```
verreport/
├─ parsers/    gtest.py, llvmcov.py, cppcheck.py, lizard.py
├─ model.py    공통 데이터 모델
├─ aggregate.py 집계 및 판정
├─ charts.py   SVG 차트
├─ render.py   HTML 페이지 생성
└─ cli.py      진입점
```
