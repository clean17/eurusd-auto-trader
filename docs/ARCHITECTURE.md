# 아키텍처

## 1. 전체 흐름

```
            ┌──────────────────────────────────────────────┐
            │                main.py (entrypoint)          │
            │   설정 로드 → 스케줄러 기동 → 무한 대기        │
            └───────────────┬──────────────────────────────┘
                            │
              ┌─────────────▼──────────────┐
              │        scheduler.py        │  ← APScheduler (NY 타임존, DST 자동)
              │  판단 잡(T-1m) / 집행 잡(T) │
              └───────┬─────────────┬──────┘
            판단(T-1m)│             │집행(T)
        ┌─────────────▼───┐   ┌─────▼───────────────┐
        │     data.py     │   │   broker_oanda.py   │
        │ 8H 캔들 수집     │   │ 주문/포지션/체결     │
        └────────┬────────┘   └─────────┬───────────┘
                 │                       │
        ┌────────▼────────┐    ┌─────────▼─────────┐
        │   strategy.py   │    │      risk.py      │
        │ MA 크로스 신호   │    │ 스탑로스/N봉 청산 │
        └────────┬────────┘    └─────────┬─────────┘
                 │                       │
                 └──────────┬────────────┘
                       ┌────▼─────┐
                       │ state.py │  ← 대기결정/포지션/멱등키 (state.json)
                       └──────────┘
```

## 2. 모듈 책임

| 모듈 | 책임 |
|------|------|
| `main.py` | 진입점. CLI 인자 처리(`--dry-run`, `--preview-schedule`, `--env`), 스케줄러 기동 |
| `config.py` | `config.yaml` + 환경변수 로딩, 검증, 기본값 |
| `session_time.py` | 뉴욕 앵커 + zoneinfo로 매매 시각/판단 시각 계산 (DST) |
| `scheduler.py` | 판단 잡(T-1m)·집행 잡(T) 등록 및 실행 |
| `data.py` | OANDA REST로 H8 캔들 수집, 확정봉만 반환, 결측 감지 |
| `strategy.py` | 매매 신호 생성(MA 크로스 등). **로직 추후 보완**. 순수함수 지향 |
| `risk.py` | 스탑로스 가격 계산, N봉 경과 청산, 포지션 사이징 |
| `broker_oanda.py` | 주문/청산/포지션 조회. 멱등 client order id |
| `state.py` | 대기 결정·포지션·진입봉 인덱스 등 영속화(`state.json`) |

## 3. 브로커 선택 (무료 + 자동 로그인)

### 권장: OANDA (1차)
- **인증**: API 토큰(Bearer). 환경변수에 두면 매번 로그인 불필요 → 요구사항 6 충족.
- **무료**: Practice(데모) 계좌 무료, 시세/주문/캔들 API 제공.
- **상품**: `EUR_USD`는 현물/CFD. "선물"은 아니지만 가격 흐름/전략 검증에는 충분.
- **API**: REST(`https://api-fxpractice.oanda.com`) / 실계좌(`https://api-fxtrade.oanda.com`).

### 대안: Interactive Brokers (진짜 선물 6E)
- CME 상장 **EUR/USD 선물(6E)** 직접 거래 가능.
- **단점**: IB Gateway/TWS가 떠 있어야 하고, 무인 자동 로그인이 까다로움(세션 만료/2FA).
  - `IBC`(IBController) 등으로 자동화 가능하나 설정 복잡 → 요구사항 6과 상충.
- 결론: 1차는 OANDA, 진짜 선물 필요 시 2차 옵션으로 분리.

### 데이터 전용 무료 소스(백테스트/보조)
- OANDA 캔들(기본). 보조로 Dukascopy(틱/무료), Alpha Vantage(무료 키, 호출 제한), Yahoo Finance(`EURUSD=X`).

> 추상화: `broker_oanda.py`는 `Broker` 인터페이스(가칭)를 구현하도록 두어, 추후 IBKR 어댑터를 추가해도
> 상위 로직(scheduler/strategy/risk)은 바뀌지 않게 한다.

## 4. 자동 로그인 설계 (요구사항 6)

- OANDA는 사람이 매번 로그인할 필요가 없는 **토큰 인증**.
- 토큰 보관 우선순위: `환경변수(OANDA_API_TOKEN)` > `config.yaml`.
- 토큰/계정 ID는 **절대 깃에 커밋하지 않음**(`.gitignore`로 `config.yaml`, `.env`, `state.json` 제외).
- 프로세스가 자동 기동되도록:
  - Windows: 작업 스케줄러로 부팅 시 `python -m src.main` 실행, 죽으면 재시작.
  - Linux: `systemd` 서비스(`Restart=always`).

## 5. 데이터/시간 규칙

- 내부 저장·연산은 모두 **UTC**. 사람이 보는 출력만 KST/뉴욕 변환.
- 신호 계산은 **확정된 봉(complete=true)** 만 사용.
- 멱등성: 모든 주문에 `clientOrderId = f"{trade_slot}-{candle_open_utc}"` 형태 키 부여 → 중복 집행 방지.

## 6. 장애/복구

- 네트워크 호출은 지수 백오프 재시도.
- 집행 직전 포지션/주문 상태를 재조회해 실제 상태와 동기화.
- `state.json`으로 재시작 시 진입봉/스탑/대기결정 복구.
