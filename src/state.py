"""상태 영속화: 대기 결정 / 포지션 / 진입봉 인덱스 등 (state.json).

재시작 시 복구를 위해 사용. 멱등 키로 중복 집행을 막는다.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class State:
    def __init__(self, path: str = "state.json") -> None:
        self.path = Path(path)
        self.data: dict[str, Any] = {
            "pending_decision": None,   # 판단(T-1m) 결과
            "position": None,           # 현재 포지션 스냅샷
            "entry_candle_open_utc": None,
            "executed_keys": [],        # 멱등 키 목록(중복 집행 방지)
        }
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            self.data.update(json.loads(self.path.read_text(encoding="utf-8")))

    def save(self) -> None:
        self.path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # 멱등 처리 ----------------------------------------------------
    def already_executed(self, key: str) -> bool:
        return key in self.data["executed_keys"]

    def mark_executed(self, key: str) -> None:
        self.data["executed_keys"].append(key)
        # 너무 커지지 않게 최근 200개만 유지
        self.data["executed_keys"] = self.data["executed_keys"][-200:]
        self.save()

    # 대기 결정 ----------------------------------------------------
    def set_pending(self, decision: dict | None) -> None:
        self.data["pending_decision"] = decision
        self.save()

    def get_pending(self) -> dict | None:
        return self.data["pending_decision"]
