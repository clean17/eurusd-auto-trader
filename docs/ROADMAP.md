# 개발 로드맵 / 체크리스트

## Phase 0 — 셋업 (기반)
- [ ] OANDA Practice(데모) 계좌 생성 → API 토큰 발급
- [ ] 환경변수 `OANDA_API_TOKEN`, `OANDA_ACCOUNT_ID` 설정
- [ ] 파이썬 가상환경 + `requirements.txt` 설치
- [ ] `config.yaml` 작성 (토큰은 환경변수 권장)

## Phase 1 — 시간/스케줄 (요구사항 4) ★우선
- [ ] `session_time.py`: 뉴욕 앵커 → KST/UTC 변환, DST 검증
- [ ] DST 전환일(봄/가을) 단위 테스트
- [ ] `scheduler.py`: 판단(T-1m) / 집행(T) 잡 등록
- [ ] `--preview-schedule`로 향후 N일 매매 시각 출력 검증

## Phase 2 — 데이터 (요구사항 2,3)
- [ ] `data.py`: OANDA H8 캔들 수집(REST), 확정봉만 반환
- [ ] 캔들 정렬(alignment)이 앵커와 일치하는지 검증
- [ ] 결측/지연 봉 처리

## Phase 3 — 자동 로그인 / 브로커 (요구사항 6)
- [ ] `broker_oanda.py`: 토큰 인증, 계좌 조회, 주문/청산
- [ ] 멱등 client order id로 중복 주문 방지
- [ ] `--dry-run`(주문 미전송) 모드

## Phase 4 — 전략/리스크 (요구사항 5)
- [ ] `strategy.py`: MA 크로스 신호 (파라미터화)
- [ ] `risk.py`: 스탑로스(고정/ATR), N봉 청산(3/5봉)
- [ ] `state.py`: 진입봉/대기결정/포지션 영속화 + 재시작 복구

## Phase 5 — 검증
- [ ] 간이 백테스트(과거 H8)
- [ ] 데모 포워드 테스트(수 주)
- [ ] 로그/리포트 정리

## Phase 6 — 운영
- [ ] 자동 기동(Windows 작업 스케줄러 / systemd)
- [ ] 알림(텔레그램/이메일 등, 무료)
- [ ] 모니터링/헬스체크

## Phase 7 (옵션) — 진짜 선물
- [ ] IBKR 6E 어댑터 검토(자동 로그인 트레이드오프 평가)

---

## 다음 액션 (추천 순서)
1. OANDA 데모 계좌 + 토큰 발급 (사람이 1회 수행)
2. `--preview-schedule`로 매매 시각 DST 검증
3. `data.py`로 H8 캔들이 잘 들어오는지 확인
4. 전략 파라미터 확정(미결정 항목) 후 `strategy.py`/`risk.py` 구현
