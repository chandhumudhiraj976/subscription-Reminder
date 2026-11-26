"""
Unit tests for defensive validation and sanitization routines.
"""

import pytest
from src.validation import (
    validate_name,
    validate_cost,
    validate_date,
    validate_frequency,
    validate_category,
    validate_reminder_days,
    validate_subscription_payload,
    sanitize_string
)


def test_sanitize_string():
    assert sanitize_string("  Hello World  ") == "Hello World"
    assert sanitize_string("Test\x00\x1fString") == "TestString"
    assert sanitize_string(None) == ""
    assert len(sanitize_string("a" * 150, max_len=10)) == 10


def test_validate_name():
    # Valid
    ok, name, err = validate_name("Netflix")
    assert ok and name == "Netflix" and err == ""

    # Blank / whitespace
    ok, _, err = validate_name("   ")
    assert not ok and "cannot be empty" in err

    # Too short
    ok, _, err = validate_name("A")
    assert not ok and "at least 2 characters" in err


def test_validate_cost():
    # Valid float and int
    ok, cost, _ = validate_cost(14.99)
    assert ok and cost == 14.99

    ok, cost, _ = validate_cost(" $24.50 ")
    assert ok and cost == 24.50

    ok, cost, _ = validate_cost("0.99")
    assert ok and cost == 0.99

    # Free tier / 0.0
    ok, cost, _ = validate_cost(0.0)
    assert ok and cost == 0.0

    # Negative
    ok, _, err = validate_cost(-5.0)
    assert not ok and "cannot be negative" in err

    # Non-numeric string
    ok, _, err = validate_cost("abc")
    assert not ok and "valid numeric amount" in err

    # Outrageous typo value
    ok, _, err = validate_cost(2_000_000)
    assert not ok and "exceeds maximum allowable threshold" in err


def test_validate_date():
    # Valid ISO date
    ok, d, _ = validate_date("2026-11-23")
    assert ok and d == "2026-11-23"

    # Leap year valid
    ok, d, _ = validate_date("2028-02-29")
    assert ok and d == "2028-02-29"

    # Non-leap year Feb 29
    ok, _, err = validate_date("2027-02-29")
    assert not ok and "Invalid calendar date" in err

    # Malformed syntax
    ok, _, err = validate_date("23-11-2026")
    assert not ok and "format YYYY-MM-DD" in err

    ok, _, err = validate_date("")
    assert not ok and "required" in err


def test_validate_frequency():
    ok, freq, _ = validate_frequency("monthly")
    assert ok and freq == "Monthly"

    ok, freq, _ = validate_frequency("YEARLY")
    assert ok and freq == "Yearly"

    ok, freq, _ = validate_frequency("quarterly")
    assert ok and freq == "Quarterly"

    ok, freq, _ = validate_frequency("weekly")
    assert ok and freq == "Weekly"

    # Default fallback on empty
    ok, freq, _ = validate_frequency(None)
    assert ok and freq == "Monthly"

    # Invalid
    ok, _, err = validate_frequency("bi-annually")
    assert not ok and "Invalid frequency" in err


def test_validate_reminder_days():
    ok, days, _ = validate_reminder_days(7)
    assert ok and days == 7

    ok, days, _ = validate_reminder_days("14")
    assert ok and days == 14

    ok, _, err = validate_reminder_days(-1)
    assert not ok and "between 0 and 365" in err

    ok, _, err = validate_reminder_days("invalid")
    assert not ok and "must be an integer" in err


def test_validate_subscription_payload():
    valid_payload = {
        "name": "Spotify Family",
        "cost": "16.99",
        "renewal_date": "2026-12-01",
        "frequency": "monthly",
        "category": "Entertainment",
        "reminder_days": 5,
        "auto_renew": "true",
        "notes": "Premium plan"
    }
    is_valid, cleaned, errors = validate_subscription_payload(valid_payload)
    assert is_valid
    assert len(errors) == 0
    assert cleaned["name"] == "Spotify Family"
    assert cleaned["cost"] == 16.99
    assert cleaned["frequency"] == "Monthly"
    assert cleaned["auto_renew"] is True

    # Bad payload
    bad_payload = {
        "name": "",
        "cost": "not-a-number",
        "renewal_date": "invalid-date"
    }
    is_valid, cleaned, errors = validate_subscription_payload(bad_payload)
    assert not is_valid
    assert len(errors) == 3
