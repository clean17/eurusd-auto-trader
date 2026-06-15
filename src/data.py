"""캔들 데이터 수집 (OANDA REST).

요구사항 3(실시간 불필요)에 맞춰 판단 시점에 1회 폴링한다.
신호 계산에는 '확정된 봉(complete=true)'만 사용한다.
"""
from __future__ import annotations

from typing import Any

import requests

_HOSTS = {
    "practice": "https://api-fxpractice.oanda.com",
    "live": "https://api-fxtrade.oanda.com",
}


def fetch_candles(
    *,
    env: str,
    token: str,
    instrument: str = "EUR_USD",
    granularity: str = "H8",
    count: int = 100,
    price: str = "M",  # M=midpoint, B=bid, A=ask
) -> list[dict[str, Any]]:
    """최근 count개의 캔들을 반환. 미완성 봉은 제외한다.

    반환 형식(예):
      [{"time": "...Z", "o": 1.07, "h": .., "l": .., "c": .., "volume": ..}, ...]
    """
    host = _HOSTS[env]
    url = f"{host}/v3/instruments/{instrument}/candles"
    params = {"granularity": granularity, "count": count, "price": price}
    headers = {"Authorization": f"Bearer {token}"}

    resp = requests.get(url, params=params, headers=headers, timeout=20)
    resp.raise_for_status()
    raw = resp.json().get("candles", [])

    out: list[dict[str, Any]] = []
    for c in raw:
        if not c.get("complete"):
            continue  # 확정봉만
        mid = c.get("mid") or c.get("bid") or c.get("ask") or {}
        out.append(
            {
                "time": c["time"],
                "o": float(mid["o"]),
                "h": float(mid["h"]),
                "l": float(mid["l"]),
                "c": float(mid["c"]),
                "volume": c.get("volume", 0),
            }
        )
    return out
