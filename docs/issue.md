# IPOS Project — Issue Tracker

> 미결 이슈 및 결정 필요 사항 관리 문서
> **최종 업데이트**: 2026-02-27

---

## Decision Needed (결정 필요)

### Issue #003: 프롬프트 품질(Quality) 측정 방법 정의
**Status**: 🟡 Open
**Priority**: P2
**Created**: 2026-02-22
**결정 필요일**: 2026-03-01 (RQ3 실험 전)

**배경**: RQ3에서 `Corr(Quality(P_t), Loss | Regime)`를 분석하려면 프롬프트 품질을 정량화해야 함.

**선택지**:
| 옵션 | 설명 | 측정 방법 | 장점 | 단점 |
|------|------|----------|------|------|
| A (권장) | 스타일 코드화 | A=1, B=2, C=3 (순서형 변수) | 단순, 즉시 적용 | 구조화 수준 차이만 반영 |
| B | 구조화 점수 | 섹션 수, 키워드 포함 여부 체크리스트 | 세밀한 측정 | 주관적 기준 개입 |
| C | LLM 자체 평가 | 다른 LLM에게 프롬프트 품질 점수 요청 | 객관적 | 추가 API 비용, 순환 논리 |
| D | 출력 일관성 | 동일 입력 반복 시 출력 분산 | 행동 기반 측정 | 추가 실험 필요 |

**권장**: 옵션 A (스타일 코드화) — 현재 evaluator.py에 `style_scores = {A:1, B:2, C:3}` 구현됨

---

### Issue #004: 데이터 수집 자동화 범위
**Status**: 🟡 Open
**Priority**: P1
**Created**: 2026-02-22
**결정 필요일**: 2026-02-28

**배경**: 실험 기간(3월 한 달) 동안 매일 데이터를 수집해야 함.

**선택지**:
| 옵션 | 설명 | 장점 | 단점 |
|------|------|------|------|
| A | 완전 자동화 (APScheduler/cron) | 무인 운영 | 구현 복잡, 장애 모니터링 필요 |
| B (파일럿) | 반자동 (수동 트리거) | 단순 구현 | 매일 수동 실행 필요 |
| C | 사전 수집 + 실시간 보완 | 안정적 | 실시간성 일부 상실 |

**권장**: 파일럿은 옵션 B, 본실험은 옵션 A

---

### Issue #005: LLM API 버전 고정
**Status**: 🟡 Open
**Priority**: P1
**Created**: 2026-02-22
**결정 필요일**: 2026-03-01 (본실험 전)

**배경**: 실험 30일 동안 동일 모델 파라미터를 유지해야 하므로, 버전 변경이 없는 고정 버전 필요.

**확인 필요 사항**:
- [ ] `gpt-4o` 고정 버전 확인 (예: `gpt-4o-2024-11-20`)
- [ ] `claude-sonnet-4-20250514` 접근 권한 확보
- [ ] 월간 예상 비용 산정 (19,800 calls, 평균 2,000 tokens/call 기준)
- [ ] 모델 버전 변경 시 대응 방안 (실험 중단 vs 결과 분리)

---

### Issue #008: Intraday 4H 데이터 수집 방법
**Status**: 🔴 Open
**Priority**: P1
**Created**: 2026-02-27
**결정 필요일**: 2026-03-01

**배경**: PRD에서 4H-1(09:00→13:00), 4H-2(13:00→Close) 예측을 포함하나, 현재 파이프라인은 1D(Close→Close)만 구현되어 있음.

**선택지**:
| 옵션 | 설명 | 장점 | 단점 |
|------|------|------|------|
| A | yfinance interval="1h" | 무료, 간편 | 60일 이상 과거 데이터 제한, KR 장중 데이터 불안정 |
| B | 실시간 수집 (매 시간 cron) | 실제 실시간 | 인프라 필요, 복잡도 높음 |
| C | 1D만 사용 (4H 제외) | 구현 간소화 | RQ 실험 범위 축소 |
| D | 파일럿에서 1D만, 이후 4H 추가 | 단계적 접근 | 실험 일관성 문제 |

**권장**: 옵션 D (파일럿에서 1D 검증 후 4H 추가) — 단, 본실험 전 결정 필수

---

### Issue #009: KOSPI 뉴스 수집 소스 확정
**Status**: 🟡 Open
**Priority**: P1
**Created**: 2026-02-27
**결정 필요일**: 2026-02-28

**배경**: PDF Appendix에서 KR 뉴스 소스로 네이버 금융 RSS와 DART OpenAPI를 제시했으나, 각각의 커버리지와 제약 조건 확인 필요.

**소스 비교**:
| 소스 | URL | 장점 | 단점 |
|------|-----|------|------|
| 네이버 금융 RSS | `finance.naver.com/item/news_news.naver?code={종목코드}` | 무료, 실시간 | RSS 구조 변경 가능성, 구문 분석 필요 |
| DART OpenAPI | `opendart.fss.or.kr/api/list.json` | 공식 공시 뉴스 | API Key 필요, 공시 발표 중심 (실시간 뉴스 아님) |
| NAVER News API | `openapi.naver.com/v1/search/news` | 구조화된 JSON | 무료 100req/day 제한 |

**권장**: 기본 소스는 네이버 금융 RSS (feedparser), 공시 뉴스 보완은 DART OpenAPI

---

## Open Issues (미해결)

| ID | 제목 | 우선순위 | 상태 | 생성일 | 결정 필요일 |
|----|------|----------|------|--------|------------|
| #003 | 프롬프트 품질 측정 방법 | P2 | 🟡 Open | 2026-02-22 | 2026-03-01 |
| #004 | 데이터 수집 자동화 범위 | P1 | 🟡 Open | 2026-02-22 | 2026-02-28 |
| #005 | LLM API 버전 고정 | P1 | 🟡 Open | 2026-02-22 | 2026-03-01 |
| #007 | FRED API 10Y yield 연동 | P0 | 🔴 Open | 2026-02-27 | 2026-02-28 |
| #008 | Intraday 4H 데이터 수집 | P1 | 🔴 Open | 2026-02-27 | 2026-03-01 |
| #009 | KOSPI 뉴스 수집 소스 확정 | P1 | 🟡 Open | 2026-02-27 | 2026-02-28 |
| #010 | News FinBERT 모델 선택 | P1 | 🟡 Open | 2026-02-27 | 2026-02-28 |
| #011 | 파일럿 실험 비용 한도 | P1 | 🟡 Open | 2026-02-27 | 2026-02-28 |

---

## New Issues (신규 등록)

### Issue #007: FRED API 10Y yield 연동 누락
**Status**: 🔴 Open
**Priority**: P0
**Created**: 2026-02-27
**결정 필요일**: 2026-02-28

**배경**: `data_collector._collect_macro()`에서 VIX만 수집되고 있음. 10Y Treasury yield(`DGS10`) 및 yield delta가 `0.0`으로 반환 중. Macro 컨텍스트의 핵심 지표가 누락된 상태.

**현재 코드**:
```python
# src/data_collector.py, line 317
yield_10y=0.0,      # TODO: FRED 연동
yield_delta=0.0,    # TODO: FRED 연동
```

**해결 방안**:
```python
# fredapi 패키지 설치 필요
# FRED_API_KEY 환경변수 설정 필요 (무료 발급: fred.stlouisfed.org)
fred = fredapi.Fred(api_key=os.getenv("FRED_API_KEY"))
dgs10_today = fred.get_series("DGS10", observation_start=date, observation_end=date)
dgs10_prev  = fred.get_series("DGS10", observation_start=prev_date, observation_end=prev_date)
```

**참고**: [PDF Appendix 4. Macro 컨텍스트 수집코드]

---

### Issue #010: News FinBERT 모델 선택
**Status**: 🟡 Open
**Priority**: P1
**Created**: 2026-02-27
**결정 필요일**: 2026-02-28

**배경**: PDF Appendix에서 KR: `snunlp/KR-FinBert-SC`, US: `ProsusAI/finbert`를 제시했으나, 모델 다운로드 크기와 추론 속도 확인 필요.

**선택지**:
| 모델 | 언어 | 크기 | 추론속도(CPU) | 정확도 |
|------|------|------|-------------|--------|
| snunlp/KR-FinBert-SC | 한국어 | ~400MB | ~0.5초/문장 | 금융 특화 |
| ProsusAI/finbert | 영어 | ~400MB | ~0.5초/문장 | 금융 특화 |
| 경량 대안: cardiffnlp/twitter-roberta-base-sentiment | 영어 | ~125MB | ~0.1초/문장 | 일반 감성 |

**고려사항**: 900 calls/day × 5 headlines = 4,500 FinBERT 추론/day. CPU 기준 약 37분 소요. GPU 또는 배치 추론 고려 필요.

**권장**: PDF 제시안(KR-FinBert + ProsusAI/finbert) 사용. 속도 이슈 시 배치 추론으로 최적화.

---

### Issue #011: 파일럿 실험 API 비용 한도 설정
**Status**: 🟡 Open
**Priority**: P1
**Created**: 2026-02-27
**결정 필요일**: 2026-02-28

**배경**: 파일럿 실험(3일, 2종목, Mock→GPT-4o) 전에 비용 한도와 조기 중단 조건을 명확히 해야 함.

**추정 비용**:
- 파일럿: 2종목 × 3스타일 × 5컨텍스트 × 3단위 × 3일 = 270 calls
- GPT-4o 기준 ~2,000 tokens/call → $0.01/call 추정 → 파일럿 총 ~$2.70
- 본실험(1 LLM): 19,800 calls → ~$198 추정

**결정 필요**: 월 예산 상한 및 GPT-4o vs gpt-4o-mini 선택 (비용 10배 차이)

---

## Closed Issues (해결됨)

| ID | 제목 | 해결일 | 결정 내용 |
|----|------|--------|----------|
| #001 | Numeric Encoder 아키텍처 결정 | 2026-02-22 | **옵션 D(LLM 직접 출력)** 채택. 별도 Numeric Encoder 불필요. LLM 출력값을 예측값으로 직접 사용. 프롬프트 최적화 연구 목적에 부합. `evaluator.py`의 `predicted_return_mid = (return_min + return_max) / 2`로 구현. |
| #002 | Fixed Predictor f_θ 모델 선정 | 2026-02-22 | **LLM 직접 출력 사용** (#001과 동일). `f_θ(h) = LLM output`으로 설정. 별도 ML 모델 학습 불필요. |
| #006 | API 호출량 정정 (18,000 vs 19,800) | 2026-02-27 | **19,800/month (단일 LLM)**으로 정정. 산출식: 20종목 × 3단위 × 3스타일 × 5컨텍스트 = 900/day × 22일 = 19,800. 구버전 18,000은 오기. PRD v2에 반영. |

---

## 범위 이탈 경고 로그

| 날짜 | 요청/상황 | 판단 | 결정 |
|------|---------|------|------|
| 2026-02-22 | 실시간 트레이딩 시스템 연동 검토 | Out-of-Scope | 거부. 연구용 파이프라인만 구현. |
| 2026-02-22 | 포트폴리오 백테스트 추가 | Out-of-Scope | 거부. PRD 1.4 범위 외 명시. |

---

## 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0 | 2026-02-22 | 초기 버전. Issue #001~#005 등록. |
| 2.0 | 2026-02-27 | Issue #001, #002, #006 Close. 신규 Issue #007~#011 등록. PDF v26.2.27 기반 구현 갭 분석 반영. |
