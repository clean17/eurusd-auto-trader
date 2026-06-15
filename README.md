# EUR/USD 선물 자동매매 봇 (eurusd-auto-trader)

EUR/USD(유로/달러) 선물을 **8시간봉 기준**으로 자동매매하는 개인용 봇 프로젝트입니다.
무료 서비스 위주로 구성하며, 실행할 때마다 수동 로그인 없이 **완전 자동 로그인(토큰 기반)** 으로 동작하는 것을 목표로 합니다.

> ⚠️ **면책**: 이 프로젝트는 개인 학습/연구용입니다. 자동매매는 원금 손실 위험이 있습니다.
> 반드시 **데모(Practice) 계좌**에서 충분히 검증한 뒤에만 실계좌 적용을 고려하세요.

---

## 핵심 요구사항 요약

| # | 요구사항 | 설계 반영 |
|---|----------|-----------|
| 1 | EUR/USD 선물 거래 | OANDA(데모/실계좌) `EUR_USD` 사용. 진짜 CME 6E 선물은 IBKR 경로(부록 참고) |
| 2 | 최대한 무료 서비스 | OANDA Practice(데모) 무료 API, 무료 시세, 오픈소스 라이브러리만 사용 |
| 3 | 실시간 데이터 불필요 | 1분 전 폴링(REST) 방식. 스트리밍 불필요 |
| 4 | 8시간봉 + 썸머타임 | 매매 시각을 뉴욕 타임존에 앵커링 → DST 자동 반영 (KST 07/15/23 ↔ 08/00/16) |
| 5 | MA 크로스 + N봉 청산 + 스탑로스 | 전략 모듈 분리, `docs/TRADING_LOGIC.md`에 명세. 로직은 추후 보완 |
| 6 | 자동 로그인 | OANDA는 **API 토큰** 인증 → 매번 로그인 프로세스 없음 (핵심 선정 이유) |

---

## 왜 OANDA인가? (자동 로그인 + 무료의 핵심)

요구사항 6번(자동 로그인)과 2번(무료)을 동시에 만족하는 가장 현실적인 선택입니다.

- **토큰 인증**: API 토큰 1개를 환경변수에 넣어두면 끝. 매번 ID/비밀번호/OTP 입력 없음 → 진정한 무인 자동 로그인.
- **무료 데모 계좌**: Practice 계좌는 무료이며 실시간에 준하는 시세 + 주문 API 제공.
- **무료 캔들 데이터**: 8시간봉(`H8`) 등 다양한 봉을 REST로 무료 제공.
- **간단한 REST API**: 파이썬에서 `requests`만으로도 충분히 구현 가능.

> 참고: OANDA의 EUR/USD는 엄밀히는 **현물/CFD**입니다. CME에 상장된 진짜 EUR/USD **선물(6E)** 을 거래하려면
> Interactive Brokers(IBKR) 경로가 필요합니다. 다만 IBKR Gateway는 무인 자동 로그인이 까다롭고 설정이 복잡합니다.
> 자세한 비교는 `docs/ARCHITECTURE.md`의 "브로커 선택" 절을 참고하세요.

---

## 문서 안내

- [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) — **기획서** (목표, 범위, 요구사항, 리스크)
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — 아키텍처, 모듈 구조, 브로커 선택, DST/시간 설계
- [`docs/TRADING_LOGIC.md`](docs/TRADING_LOGIC.md) — 매매 로직 명세 (MA 크로스, N봉 청산, 스탑로스)
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — 단계별 개발 로드맵 / 체크리스트
- [`docs/SCHEDULE_DST.md`](docs/SCHEDULE_DST.md) — 8시간봉 매매 시각 & 썸머타임 계산 상세

---

## 빠른 시작 (개발 환경)

```powershell
# 1) 파이썬 가상환경
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2) 의존성 설치
pip install -r requirements.txt

# 3) 설정 파일 준비
copy config\config.example.yaml config\config.yaml
#   → config.yaml 에 OANDA 토큰/계좌ID 입력 (또는 환경변수 사용)

# 4) 스케줄 미리보기 (실제 주문 없이 매매 시각만 출력)
python -m src.main --dry-run --preview-schedule

# 5) 데모 모드 실행
python -m src.main --env practice
```

## 프로젝트 구조

```
eurusd-auto-trader/
├─ README.md
├─ requirements.txt
├─ .gitignore
├─ config/
│  └─ config.example.yaml      # 설정 템플릿 (토큰은 환경변수 권장)
├─ docs/
│  ├─ PROJECT_PLAN.md
│  ├─ ARCHITECTURE.md
│  ├─ TRADING_LOGIC.md
│  ├─ ROADMAP.md
│  └─ SCHEDULE_DST.md
└─ src/
   ├─ __init__.py
   ├─ main.py                  # 진입점 (스케줄러 기동)
   ├─ config.py                # 설정 로딩
   ├─ scheduler.py             # 8시간봉 매매 시각 스케줄러 (DST 반영)
   ├─ session_time.py          # 매매 시각 계산 (뉴욕 앵커 + zoneinfo)
   ├─ data.py                  # 캔들 데이터 수집 (OANDA REST)
   ├─ strategy.py              # 매매 신호 (MA 크로스 등) — 추후 보완
   ├─ broker_oanda.py          # 주문/포지션 (OANDA REST)
   ├─ risk.py                  # 스탑로스 / N봉 청산 관리
   └─ state.py                 # 상태 저장 (대기 결정, 포지션 등)
```
