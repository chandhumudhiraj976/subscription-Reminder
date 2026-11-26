"""
Unit tests for persistence storage and corruption auto-recovery.
"""

import json
from pathlib import Path
import pytest
from src.models import Subscription
from src.storage import SubscriptionStorage


def test_storage_json_roundtrip(tmp_path):
    json_file = tmp_path / "test_subs.json"
    storage = SubscriptionStorage(json_path=json_file)

    # Initial load creates clean template
    subs, warnings = storage.load_from_json()
    assert subs == []
    assert json_file.exists()

    # Save and reload
    sub1 = Subscription(name="Netflix", cost=19.99, renewal_date="2026-12-01")
    sub2 = Subscription(name="Spotify", cost=10.99, renewal_date="2026-12-15")
    storage.save_to_json([sub1, sub2])

    loaded, _ = storage.load_from_json()
    assert len(loaded) == 2
    assert loaded[0].name == "Netflix"
    assert loaded[1].cost == 10.99


def test_storage_corruption_recovery(tmp_path):
    json_file = tmp_path / "corrupted_subs.json"

    # Write corrupt JSON bytes
    with open(json_file, "w") as f:
        f.write("{ invalid json formatting content ::: !!!")

    storage = SubscriptionStorage(json_path=json_file)
    subs, warnings = storage.load_from_json()

    # Must recover cleanly without crashing
    assert subs == []
    assert any("Corrupted JSON detected" in w for w in warnings)

    # Corrupt backup file must have been created
    backups = list(tmp_path.glob("*.corrupted_*.bak"))
    assert len(backups) == 1


def test_storage_csv_roundtrip(tmp_path):
    csv_file = tmp_path / "test_subs.csv"
    storage = SubscriptionStorage(csv_path=csv_file)

    sub = Subscription(name="Duolingo", cost=7.99, renewal_date="2026-12-05", frequency="Monthly", category="Work & Education")
    storage.save_to_csv([sub])

    loaded, warnings = storage.load_from_csv()
    assert len(loaded) == 1
    assert loaded[0].name == "Duolingo"
    assert loaded[0].cost == 7.99
    assert loaded[0].category == "Work & Education"


def test_storage_bulk_csv_import_with_errors(tmp_path):
    csv_file = tmp_path / "bulk_import.csv"
    content = (
        "Service Name,Price,Due Date,Billing Cycle,Category\n"
        "Valid App,15.00,2026-12-10,Monthly,Entertainment\n"
        ",20.00,2026-12-11,Monthly,Software\n"  # missing name
        "Bad Date App,10.00,not-a-date,Monthly,Utilities\n" # bad date
        "Valid Tool,50.00,2027-01-01,Yearly,Software & Cloud\n"
    )
    with open(csv_file, "w", encoding="utf-8") as f:
        f.write(content)

    storage = SubscriptionStorage()
    imported, errors = storage.bulk_import_csv(csv_file)

    assert len(imported) == 2
    assert imported[0].name == "Valid App"
    assert imported[1].name == "Valid Tool"

    assert len(errors) == 2
    assert any("name cannot be empty" in e for e in errors)
    assert any("format YYYY-MM-DD" in e for e in errors)
