"""OANDA 주문/포지션 (REST).

요구사항 6(자동 로그인): API 토큰(Bearer)만으로 인증 → 매번 로그인 불필요.
멱등 client order id로 중복 집행을 방지한다.
"""
from __future__ import annotations

from typing import Any

import requests

_HOSTS = {
    "practice": "https://api-fxpractice.oanda.com",
    "live": "https://api-fxtrade.oanda.com",
}


class OandaBroker:
    def __init__(self, *, env: str, token: str, account_id: str, dry_run: bool = False) -> None:
        self.host = _HOSTS[env]
        self.account_id = account_id
        self.dry_run = dry_run
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {token}"})

    # 내부 ---------------------------------------------------------
    def _post(self, path: str, body: dict) -> dict:
        url = f"{self.host}/v3/accounts/{self.account_id}{path}"
        resp = self.session.post(url, json=body, timeout=20)
        resp.raise_for_status()
        return resp.json()

    def _get(self, path: str) -> dict:
        url = f"{self.host}/v3/accounts/{self.account_id}{path}"
        resp = self.session.get(url, timeout=20)
        resp.raise_for_status()
        return resp.json()

    # 공개 API -----------------------------------------------------
    def get_open_position(self, instrument: str) -> dict | None:
        data = self._get("/openPositions")
        for p in data.get("positions", []):
            if p.get("instrument") == instrument:
                return p
        return None

    def market_order(
        self,
        *,
        instrument: str,
        units: int,
        stop_loss: float | None = None,
        client_id: str | None = None,
    ) -> dict[str, Any]:
        order: dict[str, Any] = {
            "type": "MARKET",
            "instrument": instrument,
            "units": str(units),
            "timeInForce": "FOK",
            "positionFill": "DEFAULT",
        }
        if stop_loss is not None:
            order["stopLossOnFill"] = {"price": f"{stop_loss:.5f}"}
        if client_id is not None:
            order["clientExtensions"] = {"id": client_id}

        if self.dry_run:
            return {"dry_run": True, "order": order}
        return self._post("/orders", {"order": order})

    def close_position(self, instrument: str, side: str = "all") -> dict[str, Any]:
        """side: 'long' | 'short' | 'all'."""
        body: dict[str, Any] = {}
        if side in ("long", "all"):
            body["longUnits"] = "ALL"
        if side in ("short", "all"):
            body["shortUnits"] = "ALL"
        if self.dry_run:
            return {"dry_run": True, "close": body}
        url = f"/positions/{instrument}/close"
        return self._post(url, body)
