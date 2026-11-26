"""
Data models and foundational enumerations for Subscription Reminder.
"""

from dataclasses import dataclass, asdict, field
from datetime import datetime, date
from enum import Enum
import uuid
from typing import Optional, Dict, Any


class BillingFrequency(str, Enum):
    WEEKLY = "Weekly"
    MONTHLY = "Monthly"
    QUARTERLY = "Quarterly"
    YEARLY = "Yearly"

    @classmethod
    def list_values(cls) -> list[str]:
        return [item.value for item in cls]


class Category(str, Enum):
    ENTERTAINMENT = "Entertainment"
    SOFTWARE = "Software & Cloud"
    UTILITIES = "Utilities"
    FITNESS = "Health & Fitness"
    EDUCATION = "Work & Education"
    LIFESTYLE = "Personal & Lifestyle"
    OTHER = "Other"

    @classmethod
    def list_values(cls) -> list[str]:
        return [item.value for item in cls]


class SubscriptionStatus(str, Enum):
    ACTIVE = "Active"
    EXPIRING_SOON = "Expiring Soon"
    OVERDUE = "Overdue"
    PAUSED = "Paused"
    CANCELLED = "Cancelled"

    @classmethod
    def list_values(cls) -> list[str]:
        return [item.value for item in cls]


@dataclass
class Subscription:
    name: str
    cost: float
    renewal_date: str  # YYYY-MM-DD
    frequency: str = BillingFrequency.MONTHLY.value
    category: str = Category.ENTERTAINMENT.value
    currency: str = "USD"
    reminder_days: int = 7
    auto_renew: bool = True
    status: str = SubscriptionStatus.ACTIVE.value
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def __post_init__(self):
        # Normalize and sanitize upon creation
        self.name = str(self.name).strip()
        self.cost = round(float(self.cost), 2)
        self.currency = str(self.currency).strip().upper() or "USD"
        self.reminder_days = int(self.reminder_days)
        self.notes = str(self.notes or "").strip()
        
        # Standardize frequency
        matched_freq = next((f.value for f in BillingFrequency if f.value.lower() == str(self.frequency).strip().lower()), None)
        self.frequency = matched_freq if matched_freq else BillingFrequency.MONTHLY.value

        # Standardize category
        matched_cat = next((c.value for c in Category if c.value.lower() == str(self.category).strip().lower()), None)
        self.category = matched_cat if matched_cat else Category.OTHER.value

    def get_parsed_renewal_date(self) -> date:
        """Returns the parsed date object for renewal_date."""
        return datetime.strptime(self.renewal_date, "%Y-%m-%d").date()

    def days_until_renewal(self, reference_date: Optional[date] = None) -> int:
        """Calculates days remaining until next renewal."""
        ref = reference_date or date.today()
        renewal = self.get_parsed_renewal_date()
        return (renewal - ref).days

    def compute_dynamic_status(self, reference_date: Optional[date] = None) -> str:
        """
        Dynamically derives operational status based on renewal date and user flag:
        - If explicitly PAUSED or CANCELLED, preserves it.
        - If past due date -> OVERDUE
        - If days remaining <= reminder_days -> EXPIRING_SOON
        - Otherwise -> ACTIVE
        """
        if self.status in (SubscriptionStatus.PAUSED.value, SubscriptionStatus.CANCELLED.value):
            return self.status

        days_left = self.days_until_renewal(reference_date)
        if days_left < 0:
            return SubscriptionStatus.OVERDUE.value
        elif days_left <= self.reminder_days:
            return SubscriptionStatus.EXPIRING_SOON.value
        return SubscriptionStatus.ACTIVE.value

    @property
    def monthly_cost(self) -> float:
        """Normalizes any billing frequency into an equivalent monthly expense."""
        freq = self.frequency
        if freq == BillingFrequency.WEEKLY.value:
            return round((self.cost * 52.0) / 12.0, 2)
        elif freq == BillingFrequency.MONTHLY.value:
            return round(self.cost, 2)
        elif freq == BillingFrequency.QUARTERLY.value:
            return round(self.cost / 3.0, 2)
        elif freq == BillingFrequency.YEARLY.value:
            return round(self.cost / 12.0, 2)
        return round(self.cost, 2)

    @property
    def annual_cost(self) -> float:
        """Normalizes any billing frequency into an equivalent annual expense."""
        freq = self.frequency
        if freq == BillingFrequency.WEEKLY.value:
            return round(self.cost * 52.0, 2)
        elif freq == BillingFrequency.MONTHLY.value:
            return round(self.cost * 12.0, 2)
        elif freq == BillingFrequency.QUARTERLY.value:
            return round(self.cost * 4.0, 2)
        elif freq == BillingFrequency.YEARLY.value:
            return round(self.cost, 2)
        return round(self.cost * 12.0, 2)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes dataclass to a plain dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Subscription":
        """Deserializes dictionary into a Subscription instance with defensive fallbacks."""
        return cls(
            name=data.get("name", "Unnamed Subscription"),
            cost=float(data.get("cost", 0.0)),
            renewal_date=data.get("renewal_date", date.today().strftime("%Y-%m-%d")),
            frequency=data.get("frequency", BillingFrequency.MONTHLY.value),
            category=data.get("category", Category.OTHER.value),
            currency=data.get("currency", "USD"),
            reminder_days=int(data.get("reminder_days", 7)),
            auto_renew=bool(data.get("auto_renew", True)),
            status=data.get("status", SubscriptionStatus.ACTIVE.value),
            notes=data.get("notes", ""),
            id=str(data.get("id") or str(uuid.uuid4())[:8]),
            created_at=data.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
