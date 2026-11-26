"""
Unit tests for multi-format report exports and visual plotting.
"""

from pathlib import Path
from datetime import date
from src.models import Subscription
from src.engine import SubscriptionEngine
from src.exporter import ReportExporter
from src.visualizer import generate_all_visual_reports, MATPLOTLIB_AVAILABLE


def test_multi_format_exports(tmp_path):
    exporter = ReportExporter(export_dir=tmp_path)
    ref = date(2026, 11, 23)

    s1 = Subscription(name="Netflix", cost=15.99, renewal_date="2026-11-25")
    s2 = Subscription(name="Spotify", cost=10.99, renewal_date="2026-12-05")
    engine = SubscriptionEngine([s1, s2])

    summary = engine.compute_executive_summary(ref_date=ref)
    warnings = engine.detect_warnings_and_anomalies(ref_date=ref)

    paths = exporter.export_all(summary, [s1, s2], warnings, ref_date=ref)

    assert paths["markdown"].exists()
    assert paths["audit_log"].exists()
    assert paths["csv"].exists()

    # Verify Markdown contents
    with open(paths["markdown"], "r", encoding="utf-8") as f:
        md_text = f.read()
    assert "Key Performance Indicators" in md_text
    assert "Netflix" in md_text
    assert "$26.98" in md_text  # total monthly

    # Verify Audit log
    with open(paths["audit_log"], "r", encoding="utf-8") as f:
        log_text = f.read()
    assert "SYSTEM AUDIT LOG" in log_text
    assert "Netflix" in log_text

    # Verify CSV
    with open(paths["csv"], "r", encoding="utf-8") as f:
        csv_text = f.read()
    assert "Netflix" in csv_text
    assert "Spotify" in csv_text


def test_visual_charts_generation(tmp_path):
    if not MATPLOTLIB_AVAILABLE:
        return

    s1 = Subscription(name="AWS Cloud", cost=120.00, renewal_date="2026-11-25", category="Software & Cloud")
    s2 = Subscription(name="Gym Pass", cost=60.00, renewal_date="2026-12-01", category="Health & Fitness")
    engine = SubscriptionEngine([s1, s2])
    summary = engine.compute_executive_summary()

    chart_files = generate_all_visual_reports(summary, [s1, s2], export_dir=tmp_path)
    assert len(chart_files) == 3
    assert (tmp_path / "category_distribution.png").exists()
    assert (tmp_path / "top_expenses.png").exists()
    assert (tmp_path / "renewal_schedule.png").exists()
