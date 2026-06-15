"""매매 스케줄러.

각 매매 슬롯마다 두 개의 잡을 건다:
  - 판단 잡 (집행 시각 - lead): 신호 계산 → state 에 대기 결정 저장
  - 집행 잡 (집행 시각 정각): 대기 결정대로 주문/청산 (멱등)

APScheduler 의 CronTrigger 에 reference_timezone 을 주어 DST 를 자동 처리한다.
"""
from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

log = logging.getLogger("scheduler")


def _hhmm(s: str) -> tuple[int, int]:
    h, m = s.split(":")
    return int(h), int(m)


def build_scheduler(cfg: dict, on_decision, on_execute) -> BlockingScheduler:
    """on_decision(slot_label)/on_execute(slot_label) 콜백을 받아 잡을 등록한다."""
    sched_cfg = cfg["schedule"]
    tz = ZoneInfo(sched_cfg["reference_timezone"])
    lead = int(sched_cfg.get("decision_lead_minutes", 1))

    scheduler = BlockingScheduler(timezone=tz)

    for hhmm in sched_cfg["trade_times"]:
        h, m = _hhmm(hhmm)
        label = f"{hhmm} {sched_cfg['reference_timezone']}"

        # 집행 잡: 정각
        scheduler.add_job(
            on_execute,
            CronTrigger(hour=h, minute=m, timezone=tz),
            args=[label],
            id=f"exec-{hhmm}",
            misfire_grace_time=120,
        )

        # 판단 잡: 정각 - lead분  (분 음수 방지를 위해 전체 분으로 계산)
        total = (h * 60 + m - lead) % (24 * 60)
        dh, dm = divmod(total, 60)
        scheduler.add_job(
            on_decision,
            CronTrigger(hour=dh, minute=dm, timezone=tz),
            args=[label],
            id=f"decide-{hhmm}",
            misfire_grace_time=120,
        )
        log.info("등록: 판단 %02d:%02d / 집행 %02d:%02d (%s)", dh, dm, h, m, tz)

    return scheduler
