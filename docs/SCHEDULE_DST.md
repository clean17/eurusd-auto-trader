# 8시간봉 매매 시각 & 썸머타임(DST) 설계

## 1. 문제 정의

- 8시간봉 경계마다(하루 3회) 매매한다.
- 현재(2026-06-11, 미국 서머타임 기간) 매매 시각: **KST 07:00 / 15:00 / 23:00**.
- "썸머타임을 반영"해야 한다 → 겨울이 되면 매매 시각이 자동으로 바뀌어야 한다.
- 한국(KST)은 DST가 없으므로, 시프트의 원인은 **해외 시장 세션 경계**가 DST를 따라 움직이기 때문이다.

## 2. 핵심 아이디어 — 뉴욕 타임존 앵커링

매매 시각을 KST로 "고정"하면 DST를 못 따라간다.
대신 **DST를 관측하는 기준 타임존(America/New_York)** 에 시각을 고정하고, 매일 KST/UTC로 변환한다.
그러면 DST 전환은 `zoneinfo`가 알아서 처리한다.

앵커 = 뉴욕 **02:00 / 10:00 / 18:00**

## 3. 계산 검증

KST = UTC+9 (고정). EDT = UTC-4(여름), EST = UTC-5(겨울).

### 여름 (EDT, 현재)
| 뉴욕(EDT) | UTC | KST |
|-----------|-----|-----|
| 02:00 | 06:00 | **15:00** |
| 10:00 | 14:00 | **23:00** |
| 18:00 | 22:00 | **07:00** (익일) |

→ KST 07:00 / 15:00 / 23:00 ✅ **요구 시각과 정확히 일치**

### 겨울 (EST)
| 뉴욕(EST) | UTC | KST |
|-----------|-----|-----|
| 02:00 | 07:00 | **16:00** |
| 10:00 | 15:00 | **00:00** |
| 18:00 | 23:00 | **08:00** |

→ KST 08:00 / 16:00 / 00:00 (여름 대비 자동 +1시간) ✅ **DST 자동 반영**

## 4. 판단(1분 전) / 집행(정각) 분리

| 단계 | 뉴욕 시각(여름 예) | 동작 |
|------|----------------------|------|
| 판단 | 01:59 / 09:59 / 17:59 | 8시간봉 데이터 조회 → 신호 계산 → 대기 결정 저장 |
| 집행 | 02:00 / 10:00 / 18:00 | 저장된 결정대로 주문 / 청산 / 관망 |

- 판단 시 **마지막으로 확정된 봉(complete=true)** 만 사용한다(미완성 봉 배제).
- 집행은 판단 결과(state)에 따라 멱등하게 1회만 수행한다.

## 5. 구현 방식

- `APScheduler`의 `CronTrigger(timezone="America/New_York")`로 시각 지정 → DST 자동.
- 또는 `src/session_time.py`처럼 `zoneinfo`로 직접 계산 후 대기.
- Windows에서는 `tzdata` 패키지가 있어야 `zoneinfo`가 동작한다(`requirements.txt` 포함).

```python
from zoneinfo import ZoneInfo
from datetime import datetime, time

NY = ZoneInfo("America/New_York")
KST = ZoneInfo("Asia/Seoul")

def next_trade_times_kst(day):
    anchors = [time(2, 0), time(10, 0), time(18, 0)]
    out = []
    for t in anchors:
        ny_dt = datetime.combine(day, t, tzinfo=NY)
        out.append(ny_dt.astimezone(KST))
    return out
```

## 6. 주의 / 엣지 케이스

- **DST 전환일**: 봄(시계 +1h, 02:00~03:00 결손) / 가을(02:00~03:00 중복). 앵커가 02:00이라 봄 전환일에 02:00이 "존재하지 않는 시각"이 될 수 있음 → `fold`/존재성 검증 단위 테스트 필요.
  - 필요 시 앵커를 01:30/09:30/17:30 등 결손 구간을 피하도록 조정 가능(설정값).
- **미국 vs EU DST**: 전환일이 2~3주 다름. 본 설계는 미국(뉴욕) 기준. EU 기준이 맞다면 `reference_timezone`을 `Europe/London`/`Europe/Berlin`으로 변경.
- **봉 정렬**: 데이터 제공자(OANDA)의 H8 봉 경계가 이 앵커와 일치하는지 확인 필요. OANDA는 `alignmentTimezone`/`dailyAlignment` 파라미터로 봉 정렬을 조정할 수 있음.

## 7. 설정 예 (config.yaml)

```yaml
schedule:
  reference_timezone: "America/New_York"
  trade_times: ["02:00", "10:00", "18:00"]   # 기준 타임존 기준
  decision_lead_minutes: 1                     # 예정 시각 N분 전 판단
  candle_granularity: "H8"                     # 8시간봉
```
