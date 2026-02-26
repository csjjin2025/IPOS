# IPOS Project — Status

> 프로젝트 진행 상태 및 Next Actions 관리 문서
> **최종 업데이트**: 2026-02-27

---

## 현재 Phase

**Phase 2: 구현 완성** (기본 파이프라인 완료, 데이터 수집 모듈 마무리 필요)

---

## 완료 항목 (Done)

| 날짜 | 항목 | 산출물 | 상태 |
|------|------|--------|------|
| 2026-02-22 | PDF 연구 설계 문서 분석 (v26.2.19) | RQ1~RQ5 구조 파악 | ✅ |
| 2026-02-22 | Fixed/Manipulated/Eval 구조 정리 | 3덩어리 분류표 | ✅ |
| 2026-02-22 | 프롬프트 템플릿 작성 (Style A/B/C) | prompt_templates.md | ✅ |
| 2026-02-22 | CLAUDE.md v1 작성 | Claude_work/CLAUDE.md | ✅ |
| 2026-02-22 | PRD.md v1 작성 | Claude_work/PRD.md | ✅ |
| 2026-02-22 | issue.md v1 작성 | Claude_work/issue.md | ✅ |
| 2026-02-22 | **src/config.py** 구현 | Enum, TickerConfig, ExperimentConfig | ✅ |
| 2026-02-22 | **src/data_collector.py** 구현 | X_numeric, X_quant ✅ / X_news, X_macro(일부) ⚠️ | ✅ |
| 2026-02-22 | **src/prompt_builder.py** 구현 | Style A/B/C, Ablation Hook, Regime 삽입 | ✅ |
| 2026-02-22 | **src/llm_client.py** 구현 | OpenAI, Anthropic, Mock 클라이언트 | ✅ |
| 2026-02-22 | **src/regime_detector.py** 구현 | Bull/Bear 판정, VIX 보정 | ✅ |
| 2026-02-22 | **src/evaluator.py** 구현 | MAE/RMSE, Δk, Regime별, Multi-LLM | ✅ |
| 2026-02-22 | **src/pipeline.py** 구현 | run_rq1/2/5_experiment(), run_full_experiment() | ✅ |
| 2026-02-22 | **tests/test_pipeline.py** 작성 | 9개 테스트, 전체 PASS | ✅ |
| 2026-02-27 | PDF 연구 설계 문서 분석 (v26.2.27 최신) | 변경사항 확인 및 PRD v2 반영 | ✅ |
| 2026-02-27 | CLAUDE.md v2 작성 | Claude_work_2.25/CLAUDE.md | ✅ |
| 2026-02-27 | PRD.md v2 작성 | Claude_work_2.25/PRD.md | ✅ |

---

## 진행 중 (In Progress)

| 항목 | 시작일 | 현황 | 블로커 |
|------|--------|------|--------|
| News RSS 수집 구현 | 2026-02-27 | 미착수 | feedparser + FinBERT 패키지 설치 필요 |
| FRED API 10Y yield 연동 | 2026-02-27 | 미착수 | FRED API Key 발급 필요 (Issue #007) |
| Fundamental earnings_dates 수정 | 2026-02-27 | 미착수 | yfinance API 변경 확인 필요 |

---

## 구현 완료 상태 상세

### src/data_collector.py

| 컨텍스트 | 구현 상태 | 비고 |
|---------|---------|------|
| X_numeric (yfinance) | ✅ 완료 | yfinance 멀티인덱스 처리 포함 |
| X_quant | ✅ 완료 | 1D/5D return, RSI(14), Vol ratio, MA diff |
| X_news | ⚠️ 더미 반환 | feedparser + FinBERT 미구현. `news_score=0.0`, `headlines=[]` 반환 중 |
| X_fundamental | ⚠️ 부분구현 | yfinance .info 기반 EPS 근사치. earnings_dates 기반 Surprise 미구현 |
| X_macro | ⚠️ VIX만 | FRED DGS10(10Y yield) 미연동. `yield_10y=0.0`, `yield_delta=0.0` 반환 중 |

### 테스트 현황

```
tests/test_pipeline.py::TestMockLLMClient::test_predict_returns_valid_result  PASS
tests/test_pipeline.py::TestMockLLMClient::test_predict_model_name            PASS
tests/test_pipeline.py::TestEvaluator::test_empty_evaluation                  PASS
tests/test_pipeline.py::TestEvaluator::test_single_record_evaluation          PASS
tests/test_pipeline.py::TestEvaluator::test_directional_accuracy              PASS
tests/test_pipeline.py::TestEvaluator::test_evaluate_by_style                 PASS
tests/test_pipeline.py::TestDeltaK::test_positive_contribution                PASS
tests/test_pipeline.py::TestDeltaK::test_negative_contribution                PASS
tests/test_pipeline.py::TestConfig::test_tickers_count                        PASS
tests/test_pipeline.py::TestConfig::test_prompt_styles                        PASS
tests/test_pipeline.py::TestConfig::test_context_types                        PASS
```

---

## Next Actions (실행 가능한 액션 Top 5)

### [Next 1] News RSS + FinBERT 구현 ← P0, 즉시

**목적**: `_collect_news()` 더미 반환 → 실제 RSS 수집 + 감성 분석으로 교체

**구현 순서**:
1. `pip install feedparser transformers torch` 패키지 추가 (requirements.txt 업데이트)
2. KR: `feedparser.parse("https://finance.naver.com/item/news_news.naver?code={code}")`
3. US: `feedparser.parse("https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}")`
4. KR 감성: `snunlp/KR-FinBert-SC` / US 감성: `ProsusAI/finbert`
5. 뉴스 없는 날 → `return {"block": None, "available": False}` (더미 금지)

**검증**: 삼성전자(005930.KS), AAPL 각 1일치 뉴스 수집 + 감성 점수 출력

**참고**: [PDF Appendix 2. NEWS 컨텍스트 수집코드]

---

### [Next 2] FRED API 10Y yield 연동 ← P0, 즉시

**목적**: `_collect_macro()` 내 `yield_10y=0.0` 더미 → 실제 FRED DGS10 데이터로 교체

**구현**:
```python
fred = fredapi.Fred(api_key=FRED_API_KEY)
dgs10 = fred.get_series("DGS10", observation_start=t_prev, observation_end=date)
yield_delta = dgs10.iloc[-1] - dgs10.iloc[-2]
```

**검증**: 2025-03-05 기준 10Y yield 및 delta 출력 일치 확인

**참고**: [PDF Appendix 4. Macro 컨텍스트 수집코드] + Issue #007

---

### [Next 3] Fundamental earnings_dates 수정 ← P1, 이번 주

**목적**: yfinance `.info` 기반 EPS 근사치 → `.earnings_dates` 기반 실제 Surprise 계산

**구현**:
```python
earnings = stock.earnings_dates  # DataFrame
recent = earnings[(earnings.index <= target) & (earnings.index >= target - 90days)]
eps_surprise = (actual - estimate) / abs(estimate)
```

**검증**: AAPL 최근 분기 EPS Surprise 계산 결과 검증

**참고**: [PDF Appendix 3. Fundamental 컨텍스트 수집코드]

---

### [Next 4] Intraday (4H) 데이터 수집 구현 ← P1, 이번 주

**목적**: 현재 1D 예측만 가능 → 4H-1 (09:00→13:00), 4H-2 (13:00→Close) 예측 추가

**핵심 이슈**: yfinance로 장중 OHLC 수집 (interval="1h" 또는 "30m")

**검증**: AAPL 1일치 09:00, 13:00 종가 수집 테스트

---

### [Next 5] 파일럿 실험 실행 (3일) ← P1, 02-28까지

**목적**: 전체 파이프라인 안정성 검증 및 API 비용 추정

**조건**:
- 종목: AAPL, 삼성전자 각 1종목
- 기간: 3거래일
- 스타일: A, B, C
- 컨텍스트: Full (News/Fundamental/Macro 더미 사용 가능)
- LLM: Mock → GPT-4o 순서로 테스트

**성공 기준**: 3일 × 2종목 × 3스타일 × 5컨텍스트 = 90 calls 정상 완료

---

## Backlog (대기 항목)

| 항목 | 의존성 | 우선순위 |
|------|--------|----------|
| 스케줄러 자동화 (APScheduler/cron) | 파일럿 완료 후 | P2 |
| 결과 시각화 대시보드 | 본실험 시작 후 | P3 |
| RQ3/RQ4 Regime 조건부 실험 로직 보강 | 파일럿 완료 후 | P2 |
| RQ5 Multi-LLM 병렬 호출 최적화 | LLM API 키 확보 후 | P2 |
| 인트라데이 4H 예측 시간 스케줄링 | 4H 구현 완료 후 | P2 |
| USD/KRW 환율 Macro 컨텍스트 추가 | FRED API 연동 후 | P3 |

---

## 블로커 (Blockers)

| ID | 항목 | 상태 | 해결 방안 |
|----|------|------|----------|
| B-001 | FRED API Key 미확보 | 🔴 Open | FRED 계정 생성 및 API Key 발급 필요 (무료) |
| B-002 | GPT-4o API Key 미확보 | 🟡 Pending | OpenAI 계정 및 크레딧 확인 필요 |
| B-003 | Anthropic API Key 미확보 | 🟡 Pending | Anthropic 계정 및 크레딧 확인 필요 |

---

## 주간 목표

### Week of 2026-03-01 (파일럿 주간)

- [ ] News RSS 수집 구현 완료 및 테스트
- [ ] FRED API 10Y yield 연동 완료
- [ ] requirements.txt 업데이트 (feedparser, transformers, fredapi)
- [ ] 파일럿 실험 3일치 실행 및 결과 저장
- [ ] Issue #001~#005 최종 결정 완료

---

## 메모

- **API 비용**: 단일 LLM 19,800 calls/month. GPT-4o 기준 gpt-4o-mini 대비 비용 차이 검토 필요
- **Look-ahead bias**: `df[df.index <= target_date]` 필터가 모든 수집 함수에 적용되어 있음 (2026-02-22 구현 완료)
- **yfinance 멀티인덱스**: `if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)` 적용 완료
- **VIX 프롬프트 주입 금지**: Regime 라벨링 전용 — `_collect_macro()` 에서 VIX_z는 수집하지만 LLM 프롬프트 블록에 포함 금지

---

## 버전 이력

| 버전 | 날짜 | 변경 내용 |
|------|------|----------|
| 1.0 | 2026-02-22 | 초기 버전 작성 (설계 단계) |
| 2.0 | 2026-02-27 | 구현 완료 현황 반영. 테스트 결과 추가. Next Actions 업데이트. PDF v26.2.27 변경사항 반영 |
