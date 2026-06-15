"""매매 시각 계산 (8시간봉 경계 + 썸머타임 자동 반영).

핵심 아이디어:
  매매 시각을 KST로 고정하지 않고, DST를 관측하는 기준 타임존(기본 America/New_York)에
  앵커링한 뒤 매일 변환한다. 그러면 썸머타임 전환은 zoneinfo가 자동 처리한다.

검증(앵커 02:00/10:00/18:00 New York):
  여름(EDT) -> KST 15:00 / 23:00 / 07:00
  겨울(EST) -> KST 16:00 / 00:00 / 08:00   (자동 +1시간)
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

# Python 3.9+ 는 표준 zoneinfo, 3.8 등에서는 dateutil 로 폴백.
try:
    from zoneinfo import ZoneInfo  # type: ignore
except ImportError:  # pragma: no cover
    from dateutil.tz import gettz

    def ZoneInfo(name: str):  # type: ignore
        tz = gettz(name)
        if tz is None:
            raise ValueError(f"알 수 없는 타임존: {name}")
        return tz


@dataclass(frozen=True)
class TradeSlot:
    """하루의 한 매매 슬롯."""
    decision_at: datetime   # 신호 판단 시각 (예정 시각 - lead). tz-aware
    execute_at: datetime    # 집행(주문) 시각. tz-aware
    anchor_label: str       # 기준 타임존 기준 라벨 (예: "18:00 America/New_York")

    def to_tz(self, tzname: str) -> "TradeSlot":
        tz = ZoneInfo(tzname)
        return TradeSlot(
            decision_at=self.decision_at.astimezone(tz),
            execute_at=self.execute_at.astimezone(tz),
            anchor_label=self.anchor_label,
        )


def _parse_hhmm(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def trade_slots_for_day(
    day: date,
    trade_times: list[str],
    reference_timezone: str = "America/New_York",
    decision_lead_minutes: int = 1,
) -> list[TradeSlot]:
    """특정 '기준 타임존 날짜'의 매매 슬롯들을 생성한다.

    반환되는 datetime 은 모두 tz-aware (기준 타임존). 필요 시 .to_tz()로 변환.
    """
    ref = ZoneInfo(reference_timezone)
    slots: list[TradeSlot] = []
    for hhmm in trade_times:
        t = _parse_hhmm(hhmm)
        execute_at = datetime.combine(day, t, tzinfo=ref)
        decision_at = execute_at - timedelta(minutes=decision_lead_minutes)
        slots.append(
            TradeSlot(
                decision_at=decision_at,
                execute_at=execute_at,
                anchor_label=f"{hhmm} {reference_timezone}",
            )
        )
    return slots


def upcoming_slots(
    now: datetime | None = None,
    *,
    trade_times: list[str],
    reference_timezone: str = "America/New_York",
    decision_lead_minutes: int = 1,
    days: int = 3,
) -> list[TradeSlot]:
    """현재 시각 이후의 매매 슬롯을 days 일치 만큼 반환(집행 시각 기준 정렬)."""
    ref = ZoneInfo(reference_timezone)
    if now is None:
        now = datetime.now(ref)
    now = now.astimezone(ref)

    out: list[TradeSlot] = []
    start_day = now.date() - timedelta(days=1)  # 경계 케이스 대비 하루 앞에서 시작
    for d in range(days + 2):
        day = start_day + timedelta(days=d)
        for slot in trade_slots_for_day(
            day, trade_times, reference_timezone, decision_lead_minutes
        ):
            if slot.execute_at >= now:
                out.append(slot)
    out.sort(key=lambda s: s.execute_at)
    return out


if __name__ == "__main__":
    # 간단한 자가 점검: 향후 슬롯을 KST/UTC로 출력
    tt = ["02:00", "10:00", "18:00"]
    print("기준: America/New_York 02:00/10:00/18:00  (decision_lead=1m)\n")
    for s in upcoming_slots(trade_times=tt, days=2):
        kst = s.to_tz("Asia/Seoul")
        utc = s.to_tz("UTC")
        print(
            f"[{s.anchor_label}]\n"
            f"  판단(KST): {kst.decision_at:%Y-%m-%d %H:%M}  "
            f"집행(KST): {kst.execute_at:%Y-%m-%d %H:%M}  "
            f"(UTC {utc.execute_at:%m-%d %H:%M})"
        )
