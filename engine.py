"""
Core Business Logic Engine for Subscription Reminder.
Provides computational algorithms, status evaluations, query & filtering,
executive summary aggregations, and threshold warning indicators.
"""

from datetime import date, datetime
from typing import List, Dict, Any, Optional, Tuple

from src.models import Subscription, SubscriptionStatus, Category, BillingFrequency


class SubscriptionEngine:
    def __init__(self, subscriptions: Optional[List[Subscription]] = None):
        self.subscriptions: List[Subscription] = subscriptions or []

    def set_subscriptions(self, subscriptions: List[Subscription]):
        """Sets or replaces the active list of subscriptions."""
        self.subscriptions = subscriptions

    def add_subscription(self, subscription: Subscription) -> Subscription:
        """Adds a new subscription to the repository."""
        self.subscriptions.append(subscription)
        return subscription

    def get_by_id(self, sub_id: str) -> Optional[Subscription]:
        """Finds a subscription by its unique ID."""
        for sub in self.subscriptions:
            if sub.id.lower() == sub_id.strip().lower():
                return sub
        return None

    def update_subscription(self, sub_id: str, updated_fields: Dict[str, Any]) -> Tuple[bool, Optional[Subscription], str]:
        """Updates attributes of an existing subscription."""
        sub = self.get_by_id(sub_id)
        if not sub:
            return False, None, f"Subscription with ID '{sub_id}' not found."

        for key, value in updated_fields.items():
            if hasattr(sub, key) and key not in ("id", "created_at"):
                setattr(sub, key, value)
        
        # Trigger post-init re-validation
        sub.__post_init__()
        return True, sub, "Successfully updated."

    def delete_subscription(self, sub_id: str) -> Tuple[bool, str]:
        """Removes a subscription by ID."""
        sub = self.get_by_id(sub_id)
        if not sub:
            return False, f"Subscription with ID '{sub_id}' not found."
        self.subscriptions.remove(sub)
        return True, f"Subscription '{sub.name}' removed successfully."

    def query(
        self,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        status: Optional[str] = None,
        min_cost: Optional[float] = None,
        max_cost: Optional[float] = None,
        sort_by: str = "renewal_date",
        ascending: bool = True,
        ref_date: Optional[date] = None
    ) -> List[Subscription]:
        """
        Filters and sorts subscriptions based on keyword, category, status, and price ranges.
        """
        reference = ref_date or date.today()
        results = []

        for sub in self.subscriptions:
            # Keyword filter (searches name and notes)
            if keyword:
                kw = keyword.strip().lower()
                name_match = kw in sub.name.lower()
                notes_match = kw in sub.notes.lower()
                if not (name_match or notes_match):
                    continue

            # Category filter
            if category and category.lower() != "all":
                if sub.category.lower() != category.strip().lower():
                    continue

            # Status filter (using dynamic operational status)
            computed_status = sub.compute_dynamic_status(reference)
            if status and status.lower() != "all":
                if computed_status.lower() != status.strip().lower():
                    continue

            # Price filters (against normalized monthly cost)
            m_cost = sub.monthly_cost
            if min_cost is not None and m_cost < min_cost:
                continue
            if max_cost is not None and m_cost > max_cost:
                continue

            results.append(sub)

        # Sorting logic
        def sort_key(s: Subscription):
            if sort_by == "cost":
                return s.monthly_cost
            elif sort_by == "name":
                return s.name.lower()
            elif sort_by == "days_until_renewal":
                return s.days_until_renewal(reference)
            elif sort_by == "category":
                return s.category.lower()
            # Default: renewal_date
            return s.get_parsed_renewal_date()

        results.sort(key=sort_key, reverse=not ascending)
        return results

    def compute_executive_summary(self, ref_date: Optional[date] = None) -> Dict[str, Any]:
        """
        Comprehensive aggregation module computing totals, averages, status indicators,
        and category breakdowns.
        """
        reference = ref_date or date.today()
        total_count = len(self.subscriptions)
        if total_count == 0:
            return {
                "total_count": 0,
                "active_count": 0,
                "expiring_soon_count": 0,
                "overdue_count": 0,
                "paused_count": 0,
                "total_monthly_spend": 0.0,
                "projected_annual_spend": 0.0,
                "avg_monthly_spend": 0.0,
                "highest_cost_subscription": None,
                "category_breakdown": {},
                "frequency_breakdown": {},
                "upcoming_next_7_days": [],
                "upcoming_next_30_days": [],
            }

        active_count = 0
        expiring_soon_count = 0
        overdue_count = 0
        paused_count = 0
        total_monthly_spend = 0.0
        projected_annual_spend = 0.0

        highest_sub: Optional[Subscription] = None
        highest_monthly_cost = -1.0

        category_data: Dict[str, Dict[str, Any]] = {}
        frequency_data: Dict[str, int] = {}
        upcoming_7 = []
        upcoming_30 = []

        for sub in self.subscriptions:
            dyn_status = sub.compute_dynamic_status(reference)
            m_cost = sub.monthly_cost
            a_cost = sub.annual_cost

            # Track status counts
            if dyn_status == SubscriptionStatus.OVERDUE.value:
                overdue_count += 1
            elif dyn_status == SubscriptionStatus.EXPIRING_SOON.value:
                expiring_soon_count += 1
            elif dyn_status == SubscriptionStatus.PAUSED.value:
                paused_count += 1
            elif dyn_status == SubscriptionStatus.ACTIVE.value:
                active_count += 1

            # Only count active, expiring soon, and overdue towards spend (skip cancelled/paused)
            if dyn_status not in (SubscriptionStatus.CANCELLED.value, SubscriptionStatus.PAUSED.value):
                total_monthly_spend += m_cost
                projected_annual_spend += a_cost

                if m_cost > highest_monthly_cost:
                    highest_monthly_cost = m_cost
                    highest_sub = sub

            # Category aggregation
            cat = sub.category
            if cat not in category_data:
                category_data[cat] = {"count": 0, "monthly_spend": 0.0, "annual_spend": 0.0}
            category_data[cat]["count"] += 1
            if dyn_status not in (SubscriptionStatus.CANCELLED.value, SubscriptionStatus.PAUSED.value):
                category_data[cat]["monthly_spend"] = round(category_data[cat]["monthly_spend"] + m_cost, 2)
                category_data[cat]["annual_spend"] = round(category_data[cat]["annual_spend"] + a_cost, 2)

            # Frequency breakdown
            freq = sub.frequency
            frequency_data[freq] = frequency_data.get(freq, 0) + 1

            # Upcoming renewals
            days_left = sub.days_until_renewal(reference)
            if 0 <= days_left <= 7 and dyn_status != SubscriptionStatus.CANCELLED.value:
                upcoming_7.append(sub)
            if 0 <= days_left <= 30 and dyn_status != SubscriptionStatus.CANCELLED.value:
                upcoming_30.append(sub)

        # Sort upcoming
        upcoming_7.sort(key=lambda s: s.days_until_renewal(reference))
        upcoming_30.sort(key=lambda s: s.days_until_renewal(reference))

        effective_active = active_count + expiring_soon_count + overdue_count
        avg_monthly = round(total_monthly_spend / max(effective_active, 1), 2)

        # Calculate category percentages
        for cat, val in category_data.items():
            pct = (val["monthly_spend"] / total_monthly_spend * 100) if total_monthly_spend > 0 else 0.0
            val["percentage"] = round(pct, 1)

        return {
            "total_count": total_count,
            "active_count": active_count,
            "expiring_soon_count": expiring_soon_count,
            "overdue_count": overdue_count,
            "paused_count": paused_count,
            "total_monthly_spend": round(total_monthly_spend, 2),
            "projected_annual_spend": round(projected_annual_spend, 2),
            "avg_monthly_spend": avg_monthly,
            "highest_cost_subscription": highest_sub,
            "category_breakdown": category_data,
            "frequency_breakdown": frequency_data,
            "upcoming_next_7_days": upcoming_7,
            "upcoming_next_30_days": upcoming_30,
        }

    def detect_warnings_and_anomalies(
        self,
        budget_limit: Optional[float] = None,
        ref_date: Optional[date] = None
    ) -> List[Dict[str, str]]:
        """
        Automated warning flags highlighting overdue deadlines, anomalous entries,
        or critical budget limit breaches.
        Returns a list of warning dicts: {"level": "CRITICAL"|"WARNING"|"INFO", "title": str, "message": str}
        """
        reference = ref_date or date.today()
        warnings = []
        summary = self.compute_executive_summary(reference)

        # 1. Budget breach warning
        if budget_limit is not None and summary["total_monthly_spend"] > budget_limit:
            overage = summary["total_monthly_spend"] - budget_limit
            warnings.append({
                "level": "CRITICAL",
                "title": "Monthly Budget Limit Exceeded",
                "message": (
                    f"Total monthly spend is ${summary['total_monthly_spend']:,.2f}, which exceeds "
                    f"your monthly budget threshold of ${budget_limit:,.2f} by ${overage:,.2f}."
                )
            })

        # 2. Overdue subscriptions
        for sub in self.subscriptions:
            days_left = sub.days_until_renewal(reference)
            if days_left < 0 and sub.status not in (SubscriptionStatus.PAUSED.value, SubscriptionStatus.CANCELLED.value):
                warnings.append({
                    "level": "CRITICAL",
                    "title": f"Overdue Payment: {sub.name}",
                    "message": f"Renewal was due {abs(days_left)} day(s) ago on {sub.renewal_date} (${sub.cost:,.2f} {sub.currency})."
                })

        # 3. Imminent renewal warning (< 48 hours)
        for sub in self.subscriptions:
            days_left = sub.days_until_renewal(reference)
            if 0 <= days_left <= 2 and sub.status not in (SubscriptionStatus.PAUSED.value, SubscriptionStatus.CANCELLED.value):
                timing = "TODAY" if days_left == 0 else f"in {days_left} day(s)"
                warnings.append({
                    "level": "WARNING",
                    "title": f"Immediate Renewal: {sub.name}",
                    "message": f"Renews {timing} ({sub.renewal_date}) for ${sub.cost:,.2f} {sub.currency}."
                })

        # 4. Cost anomaly detection (high expense relative to portfolio or >= $200/mo)
        avg_cost = summary["avg_monthly_spend"]
        for sub in self.subscriptions:
            m_cost = sub.monthly_cost
            if avg_cost > 0 and (m_cost >= max(avg_cost * 1.8, 100.0) or m_cost >= 200.0):
                warnings.append({
                    "level": "INFO",
                    "title": f"High Expense Anomaly: {sub.name}",
                    "message": (
                        f"Monthly cost of ${m_cost:,.2f} is significantly higher than the average "
                        f"subscription spend (${avg_cost:,.2f})."
                    )
                })

        # 5. Non-auto-renew expiring soon
        for sub in self.subscriptions:
            days_left = sub.days_until_renewal(reference)
            if 0 <= days_left <= 14 and not sub.auto_renew and sub.status != SubscriptionStatus.CANCELLED.value:
                warnings.append({
                    "level": "INFO",
                    "title": f"Manual Renewal Needed: {sub.name}",
                    "message": f"Auto-renew is OFF. Service will lapse on {sub.renewal_date} unless manually renewed."
                })

        return warnings
