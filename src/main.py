"""진입점.

사용 예:
  python -m src.main --preview-schedule       # 매매 시각만 미리보기(주문 없음)
  python -m src.main --dry-run                # 실주문 없이 실제 흐름 실행
  python -m src.main --env practice           # 데모 계좌로 실행
"""
from __future__ import annotations

import argparse
import logging
from datetime import datetime

from . import config as config_mod
from . import data as data_mod
from . import strategy as strategy_mod
from . import risk as risk_mod
from .session_time import upcoming_slots
from .state import State

log = logging.getLogger("main")


def _setup_logging(log_file: str | None) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        handlers=handlers,
    )


def preview_schedule(cfg: dict, days: int = 3) -> None:
    s = cfg["schedule"]
    slots = upcoming_slots(
        trade_times=s["trade_times"],
        reference_timezone=s["reference_timezone"],
        decision_lead_minutes=int(s.get("decision_lead_minutes", 1)),
        days=days,
    )
    disp = s.get("display_timezone", "Asia/Seoul")
    print(f"\n향후 {days}일 매매 시각 (표시: {disp})\n" + "-" * 60)
    for slot in slots:
        d = slot.to_tz(disp)
        print(
            f"판단 {d.decision_at:%m-%d %H:%M}  →  집행 {d.execute_at:%m-%d %H:%M}   "
            f"[{slot.anchor_label}]"
        )
    print()


def run(cfg: dict, *, dry_run: bool) -> None:
    """실제 스케줄러 기동. 콜백 안에서 데이터→신호→집행을 연결한다."""
    from .scheduler import build_scheduler  # APScheduler 의존성 지연 임포트

    state = State(cfg.get("runtime", {}).get("state_file", "state.json"))
    oanda = cfg.get("oanda", {})
    token = oanda.get("api_token") or ""
    instrument = oanda.get("instrument", "EUR_USD")
    env = cfg.get("env", "practice")

    def on_decision(label: str) -> None:
        log.info("[판단] %s 신호 계산 시작", label)
        try:
            candles = data_mod.fetch_candles(
                env=env, token=token, instrument=instrument,
                granularity=cfg["schedule"].get("candle_granularity", "H8"),
            )
            sig = strategy_mod.generate_signal(candles, **{
                "fast_ma": cfg["strategy"]["fast_ma"],
                "slow_ma": cfg["strategy"]["slow_ma"],
                "ma_type": cfg["strategy"]["ma_type"],
                "direction": cfg["strategy"]["direction"],
            })
            decision = {
                "slot": label,
                "decided_at": datetime.utcnow().isoformat() + "Z",
                "action": sig["action"],
                "reason": sig["reason"],
                "ref_price": sig["ref_price"],
            }
            state.set_pending(decision)
            log.info("[판단] 결과: %s (%s)", sig["action"], sig["reason"])
        except Exception:
            log.exception("[판단] 실패")

    def on_execute(label: str) -> None:
        log.info("[집행] %s", label)
        decision = state.get_pending()
        if not decision or decision.get("slot") != label:
            log.warning("[집행] 대기 결정 없음 → 관망")
            return
        action = decision["action"]
        if action == "HOLD":
            log.info("[집행] HOLD → 주문 없음")
            return
        # TODO: 실제 진입/청산 + 스탑로스 연결 (broker_oanda 사용)
        #       멱등 키: f"{label}|{decision['decided_at']}"
        log.info("[집행] (스텁) action=%s, dry_run=%s — 실제 주문 로직 추후 연결", action, dry_run)

    scheduler = build_scheduler(cfg, on_decision, on_execute)
    log.info("스케줄러 기동. Ctrl+C 로 종료.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("종료")


def main() -> None:
    parser = argparse.ArgumentParser(description="EUR/USD 8시간봉 자동매매 봇")
    parser.add_argument("--config", default="config/config.yaml")
    parser.add_argument("--env", choices=["practice", "live"], default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--preview-schedule", action="store_true",
                        help="매매 시각만 출력하고 종료(주문 없음)")
    parser.add_argument("--days", type=int, default=3)
    args = parser.parse_args()

    cfg = config_mod.load_config(args.config)
    if args.env:
        cfg["env"] = args.env
    if args.dry_run:
        cfg.setdefault("runtime", {})["dry_run"] = True

    _setup_logging(cfg.get("runtime", {}).get("log_file"))

    if args.preview_schedule:
        preview_schedule(cfg, days=args.days)
        return

    run(cfg, dry_run=cfg.get("runtime", {}).get("dry_run", False))


if __name__ == "__main__":
    main()
