"""
Unit tests for data models and business logic calculation engine.
"""

from datetime import date
import pytest
from src.models import Subscription, Category, BillingFrequency, SubscriptionStatus
from src.engine import SubscriptionEngine


def test_subscription_cost_normalization():
    # Monthly
    s_monthly = Subscription(name="Service A", cost=15.00, renewal_date="2026-12-01", frequency="Monthly")
    assert s_monthly.monthly_cost == 15.00
    assert s_monthly.annual_cost == 180.00

    # Yearly
    s_yearly = Subscription(name="Service B", cost=120.00, renewal_date="2026-12-01", frequency="Yearly")
    assert s_yearly.monthly_cost == 10.00
    assert s_yearly.annual_cost == 120.00

    # Quarterly
    s_quarterly = Subscription(name="Service C", cost=30.00, renewal_date="2026-12-01", frequency="Quarterly")
    assert s_quarterly.monthly_cost == 10.00
    assert s_quarterly.annual_cost == 120.00

    # Weekly
    s_weekly = Subscription(name="Service D", cost=10.00, renewal_date="2026-12-01", frequency="Weekly")
    assert s_weekly.monthly_cost == round((10.00 * 52.0) / 12.0, 2)
    assert s_weekly.annual_cost == 520.00


def test_dynamic_status_derivation():
    ref = date(2026, 11, 23)

    # Active (far away)
    s_future = Subscription(name="Future Sub", cost=10.0, renewal_date="2026-12-25", reminder_days=7)
    assert s_future.compute_dynamic_status(ref) == SubscriptionStatus.ACTIVE.value

    # Expiring soon (within 7 days)
    s_soon = Subscription(name="Soon Sub", cost=10.0, renewal_date="2026-11-26", reminder_days=7)
    assert s_soon.compute_dynamic_status(ref) == SubscriptionStatus.EXPIRING_SOON.value

    # Overdue (past date)
    s_overdue = Subscription(name="Overdue Sub", cost=10.0, renewal_date="2026-11-20", reminder_days=7)
    assert s_overdue.compute_dynamic_status(ref) == SubscriptionStatus.OVERDUE.value

    # Explicitly paused remains paused
    s_paused = Subscription(name="Paused Sub", cost=10.0, renewal_date="2026-11-20", status=SubscriptionStatus.PAUSED.value)
    assert s_paused.compute_dynamic_status(ref) == SubscriptionStatus.PAUSED.value


def test_engine_crud_operations():
    engine = SubscriptionEngine()
    assert len(engine.subscriptions) == 0

    sub = Subscription(name="Test Sub", cost=9.99, renewal_date="2026-12-01")
    engine.add_subscription(sub)
    assert len(engine.subscriptions) == 1

    fetched = engine.get_by_id(sub.id)
    assert fetched is not None
    assert fetched.name == "Test Sub"

    # Update
    ok, updated, _ = engine.update_subscription(sub.id, {"cost": 12.99, "name": "Updated Sub"})
    assert ok
    assert updated.cost == 12.99
    assert updated.name == "Updated Sub"

    # Delete
    del_ok, _ = engine.delete_subscription(sub.id)
    assert del_ok
    assert len(engine.subscriptions) == 0


def test_engine_query_and_filtering():
    ref = date(2026, 11, 23)
    s1 = Subscription(name="Netflix", cost=20.0, renewal_date="2026-12-01", category=Category.ENTERTAINMENT.value)
    s2 = Subscription(name="Spotify", cost=10.0, renewal_date="2026-11-25", category=Category.ENTERTAINMENT.value)
    s3 = Subscription(name="AWS Cloud", cost=100.0, renewal_date="2026-11-15", category=Category.SOFTWARE.value)

    engine = SubscriptionEngine([s1, s2, s3])

    # Keyword search
    res = engine.query(keyword="net")
    assert len(res) == 1
    assert res[0].name == "Netflix"

    # Category filter
    res = engine.query(category=Category.ENTERTAINMENT.value)
    assert len(res) == 2

    # Status filter
    res_overdue = engine.query(status="Overdue", ref_date=ref)
    assert len(res_overdue) == 1
    assert res_overdue[0].name == "AWS Cloud"

    # Price range
    res_price = engine.query(min_cost=15.0, max_cost=50.0)
    assert len(res_price) == 1
    assert res_price[0].name == "Netflix"


def test_executive_summary_calculations():
    ref = date(2026, 11, 23)
    s1 = Subscription(name="Sub 1", cost=20.0, renewal_date="2026-12-01", frequency="Monthly", category="Entertainment")
    s2 = Subscription(name="Sub 2", cost=120.0, renewal_date="2027-01-01", frequency="Yearly", category="Software & Cloud")
    s3 = Subscription(name="Sub 3", cost=15.0, renewal_date="2026-11-20", frequency="Monthly", category="Entertainment") # overdue

    engine = SubscriptionEngine([s1, s2, s3])
    summary = engine.compute_executive_summary(ref_date=ref)

    assert summary["total_count"] == 3
    assert summary["overdue_count"] == 1
    # Monthly spend: Sub 1 (20) + Sub 2 (10) + Sub 3 (15) = 45.0
    assert summary["total_monthly_spend"] == 45.0
    # Annual spend: 20*12 + 120 + 15*12 = 240 + 120 + 180 = 540.0
    assert summary["projected_annual_spend"] == 540.0
    assert summary["avg_monthly_spend"] == 15.0


def test_warning_indicators_and_budget_breach():
    ref = date(2026, 11, 23)
    s_overdue = Subscription(name="Overdue Service", cost=25.0, renewal_date="2026-11-10")
    s_expensive = Subscription(name="Massive Enterprise Service", cost=400.0, renewal_date="2026-12-20")

    engine = SubscriptionEngine([s_overdue, s_expensive])

    # Check with low budget threshold
    warnings = engine.detect_warnings_and_anomalies(budget_limit=100.0, ref_date=ref)

    titles = [w["title"] for w in warnings]
    assert any("Budget Limit Exceeded" in t for t in titles)
    assert any("Overdue Payment" in t for t in titles)
    assert any("High Expense Anomaly" in t for t in titles)
