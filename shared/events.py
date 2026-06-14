from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any

CHANNEL_RECEIPT = "inventory.receipt"
CHANNEL_ISSUE = "inventory.issue"


@dataclass(frozen=True)
class InventoryEvent:
    event_id: int
    event_type: str
    sku: str
    warehouse: str
    qty: int

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> InventoryEvent:
        required = ("event_id", "event_type", "sku", "warehouse", "qty")
        missing = [field for field in required if field not in data]
        if missing:
            raise ValueError(f"Missing fields: {', '.join(missing)}")

        event_type = str(data["event_type"])
        if event_type not in (CHANNEL_RECEIPT, CHANNEL_ISSUE):
            raise ValueError(f"Unknown event_type: {event_type}")

        qty = int(data["qty"])
        if qty <= 0:
            raise ValueError("qty must be positive")

        return cls(
            event_id=int(data["event_id"]),
            event_type=event_type,
            sku=str(data["sku"]),
            warehouse=str(data["warehouse"]),
            qty=qty,
        )

    @classmethod
    def from_json(cls, payload: str) -> InventoryEvent:
        return cls.from_dict(json.loads(payload))
