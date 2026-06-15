"""설정 로딩: config.yaml + 환경변수(${VAR} 치환).

토큰 등 비밀값은 환경변수 우선. config.yaml 의 "${OANDA_API_TOKEN}" 같은 값은
동일 이름의 환경변수로 치환된다.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

_ENV_PATTERN = re.compile(r"\$\{([A-Z0-9_]+)\}")


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        def repl(m: re.Match) -> str:
            return os.environ.get(m.group(1), "")
        return _ENV_PATTERN.sub(repl, value)
    if isinstance(value, dict):
        return {k: _expand_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env(v) for v in value]
    return value


def load_config(path: str | os.PathLike = "config/config.yaml") -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(
            f"설정 파일이 없습니다: {p}\n"
            f"config/config.example.yaml 을 복사해 만드세요."
        )
    with p.open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    cfg = _expand_env(raw)
    _validate(cfg)
    return cfg


def _validate(cfg: dict) -> None:
    sched = cfg.get("schedule", {})
    if not sched.get("trade_times"):
        raise ValueError("schedule.trade_times 가 비어 있습니다.")
    if not sched.get("reference_timezone"):
        raise ValueError("schedule.reference_timezone 가 필요합니다.")
    # 토큰/계정은 dry-run/preview 시 없어도 되므로 경고 수준으로만.
