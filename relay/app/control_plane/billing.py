from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class InvoiceStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


@dataclass
class Invoice:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    period_start: float = 0.0
    period_end: float = 0.0
    status: InvoiceStatus = InvoiceStatus.PENDING
    base_cost: float = 0.0
    usage_cost: float = 0.0
    overage_cost: float = 0.0
    total_cost: float = 0.0
    created_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "status": self.status.value,
            "base_cost": self.base_cost,
            "usage_cost": self.usage_cost,
            "overage_cost": self.overage_cost,
            "total_cost": self.total_cost,
            "period_start": self.period_start,
            "period_end": self.period_end,
        }


PLAN_PRICING = {
    "free": {"base": 0.0, "included_tokens": 100_000, "included_requests": 10_000},
    "team": {"base": 49.0, "included_tokens": 1_000_000, "included_requests": 100_000},
    "business": {"base": 199.0, "included_tokens": 10_000_000, "included_requests": 1_000_000},
    "enterprise": {"base": 999.0, "included_tokens": 100_000_000, "included_requests": 10_000_000},
}


class BillingEngine:
    def __init__(self) -> None:
        self._invoices: dict[str, list[Invoice]] = {}

    def create_invoice(
        self, org_id: str, plan: str, usage_cost: float, period_start: float, period_end: float
    ) -> Invoice:
        pricing = PLAN_PRICING.get(plan, PLAN_PRICING["free"])
        base = pricing["base"]
        overage = max(0, usage_cost - base * 0.5)
        inv = Invoice(
            org_id=org_id,
            period_start=period_start,
            period_end=period_end,
            base_cost=base,
            usage_cost=usage_cost,
            overage_cost=overage,
            total_cost=base + usage_cost + overage,
        )
        if org_id not in self._invoices:
            self._invoices[org_id] = []
        self._invoices[org_id].append(inv)
        return inv

    def get_invoices(self, org_id: str) -> list[Invoice]:
        return self._invoices.get(org_id, [])

    def get_latest(self, org_id: str) -> Invoice | None:
        invs = self._invoices.get(org_id, [])
        return invs[-1] if invs else None

    def mark_paid(self, org_id: str, invoice_id: str) -> bool:
        for inv in self._invoices.get(org_id, []):
            if inv.id == invoice_id:
                inv.status = InvoiceStatus.PAID
                return True
        return False

    def total_billed(self, org_id: str) -> float:
        return sum(inv.total_cost for inv in self._invoices.get(org_id, []))
