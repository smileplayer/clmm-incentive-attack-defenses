from __future__ import annotations

import math

import pandas as pd

COLUMNS = [
    "t", "seq", "kind", "owner", "role", "position_id", "tick_lower", "tick_upper", "liquidity",
    "amount0", "amount1", "fee0", "fee1", "sqrt_price_after", "tick_after",
    "liquidity_active_after", "external_price",
]
_COT = frozenset(COLUMNS)
_MAU = dict.fromkeys(COLUMNS, math.nan) | dict(amount0=0.0, amount1=0.0, fee0=0.0, fee1=0.0)
KINDS = {"mint", "burn", "collect", "swap", "subsidy", "step", "donate"}


class EventLog:

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self._t: int | None = None
        self._seq = 0

    def append(self, t: int, kind: str, owner: str, **fields) -> dict:
        if kind not in KINDS:
            raise ValueError(f"kind không hợp lệ: {kind}")
        if t != self._t:
            self._t, self._seq = t, 0
        if not fields.keys() <= _COT:
            raise ValueError(f"cột lạ: {sorted(fields.keys() - _COT)}")
        row = _MAU.copy()
        row.update(fields)
        row.update(t=t, seq=self._seq, kind=kind, owner=owner, role=owner.split(":")[0])
        self._seq += 1
        self.rows.append(row)
        return row

    def __len__(self) -> int:
        return len(self.rows)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows, columns=COLUMNS)

    def to_csv(self, path) -> None:
        self.to_frame().to_csv(path, index=False)
