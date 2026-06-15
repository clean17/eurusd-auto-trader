"""매매 신호 생성 (이동평균선 크로스).

⚠️ 매매 로직은 미정 — 추후 보완. 현재는 MA 크로스 뼈대만 구현.
입력은 확정봉 리스트(과거→현재 순), 출력은 신호 dict.
"""
from __future__ import annotations

from typing import Any


def _sma(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = []
    for i in range(len(values)):
        if i + 1 < period:
            out.append(None)
        else:
            out.append(sum(values[i + 1 - period : i + 1]) / period)
    return out


def _ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = []
    k = 2 / (period + 1)
    ema: float | None = None
    for i, v in enumerate(values):
        if i + 1 < period:
            out.append(None)
            continue
        if ema is None:
            ema = sum(values[i + 1 - period : i + 1]) / period
        else:
            ema = v * k + ema * (1 - k)
        out.append(ema)
    return out


def _ma(values: list[float], period: int, ma_type: str) -> list[float | None]:
    return _ema(values, period) if ma_type.upper() == "EMA" else _sma(values, period)


def generate_signal(
    candles: list[dict[str, Any]],
    *,
    fast_ma: int = 9,
    slow_ma: int = 21,
    ma_type: str = "EMA",
    direction: str = "both",
) -> dict[str, Any]:
    """마지막 확정봉 기준 신호를 만든다.

    반환: {"action": "ENTER_LONG|ENTER_SHORT|HOLD", "reason": str, "ref_price": float}
    """
    closes = [c["c"] for c in candles]
    if len(closes) < slow_ma + 2:
        return {"action": "HOLD", "reason": "데이터 부족", "ref_price": closes[-1] if closes else None}

    fast = _ma(closes, fast_ma, ma_type)
    slow = _ma(closes, slow_ma, ma_type)

    f_prev, f_now = fast[-2], fast[-1]
    s_prev, s_now = slow[-2], slow[-1]
    if None in (f_prev, f_now, s_prev, s_now):
        return {"action": "HOLD", "reason": "지표 계산 불가", "ref_price": closes[-1]}

    golden = f_prev <= s_prev and f_now > s_now
    dead = f_prev >= s_prev and f_now < s_now

    action, reason = "HOLD", "no_cross"
    if golden and direction in ("both", "long_only"):
        action, reason = "ENTER_LONG", f"golden_cross {ma_type} {fast_ma}/{slow_ma}"
    elif dead and direction == "both":
        action, reason = "ENTER_SHORT", f"dead_cross {ma_type} {fast_ma}/{slow_ma}"

    return {"action": action, "reason": reason, "ref_price": closes[-1]}
