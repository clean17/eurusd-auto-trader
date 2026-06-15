"""리스크 관리: 스탑로스 계산, N봉 청산 판단, 포지션 사이징.

⚠️ 세부 규칙은 미정 — 추후 보완. 현재는 뼈대.
청산 우선순위: 스탑로스 > N봉 강제청산 > 신호 청산.
"""
from __future__ import annotations

from typing import Any

PIP = 0.0001  # EUR/USD 1 pip


def _atr(candles: list[dict[str, Any]], period: int) -> float | None:
    if len(candles) < period + 1:
        return None
    trs: list[float] = []
    for i in range(1, len(candles)):
        h, l = candles[i]["h"], candles[i]["l"]
        prev_c = candles[i - 1]["c"]
        trs.append(max(h - l, abs(h - prev_c), abs(l - prev_c)))
    return sum(trs[-period:]) / period


def stop_loss_price(
    *,
    side: str,            # "long" | "short"
    entry_price: float,
    candles: list[dict[str, Any]],
    mode: str = "pips",
    pips: float = 30,
    atr_mult: float = 1.5,
    atr_period: int = 14,
) -> float:
    if mode == "atr":
        atr = _atr(candles, atr_period) or (pips * PIP)
        dist = atr * atr_mult
    else:
        dist = pips * PIP
    return entry_price - dist if side == "long" else entry_price + dist


def should_time_exit(bars_since_entry: int, *, eval_after_bars: int, max_hold_bars: int) -> bool:
    """N봉 기반 청산 판단.

    - max_hold_bars 경과: 무조건 청산(타임 스탑).
    - eval_after_bars 이후: (추후) 수익률/추세 조건으로 청산 판단 — 현재는 미구현.
    """
    if bars_since_entry >= max_hold_bars:
        return True
    # TODO: eval_after_bars 이후 조건부 청산 로직 (추후 보완)
    return False


def position_units(configured_units: int, side: str) -> int:
    """OANDA는 양수=롱, 음수=숏. 사이징 고도화는 추후."""
    u = abs(configured_units)
    return u if side == "long" else -u
