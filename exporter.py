"""
Multi-Format Summary Exporter for Subscription Reminder.
Generates structured Markdown reports, plain-text audit logs, and standardized CSV files.
"""

from datetime import datetime, date
from pathlib import Path
from typing import List, Dict, Any, Optional

from src.models import Subscription, SubscriptionStatus
from src.storage import SubscriptionStorage


class ReportExporter:
    def __init__(self, export_dir: Optional[Path] = None):
        self.export_dir = Path(export_dir) if export_dir else Path(__file__).resolve().parent.parent / "exports"
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def export_markdown_summary(
        self,
        summary: Dict[str, Any],
        subscriptions: List[Subscription],
        warnings: Optional[List[Dict[str, str]]] = None,
        file_path: Optional[Path] = None,
        ref_date: Optional[date] = None
    ) -> Path:
        """Generates a professional executive summary in GitHub-Flavored Markdown."""
        target_path = file_path or (self.export_dir / "summary_report.md")
        reference = ref_date or date.today()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        lines = [
            "# 📊 Subscription Reminder — Executive Summary Report",
            f"**Generated:** {now_str}  ",
            f"**Reference Date:** {reference.strftime('%Y-%m-%d')}  ",
            "",
            "---",
            "",
            "## 1. Key Performance Indicators (KPIs)",
            "",
            "| Metric | Value |",
            "| :--- | :--- |",
            f"| **Total Tracked Subscriptions** | `{summary['total_count']}` |",
            f"| **Active Subscriptions** | `{summary['active_count']}` |",
            f"| **Expiring Soon (<= 7 days)** | `{summary['expiring_soon_count']}` |",
            f"| **Overdue Payments** | `{summary['overdue_count']}` |",
            f"| **Paused / On Hold** | `{summary['paused_count']}` |",
            f"| **Total Monthly Spend (Burn Rate)** | **`${summary['total_monthly_spend']:,.2f}`** |",
            f"| **Projected Annual Outflow** | **`${summary['projected_annual_spend']:,.2f}`** |",
            f"| **Average Monthly Cost per Service** | `${summary['avg_monthly_spend']:,.2f}` |",
        ]

        if summary.get("highest_cost_subscription"):
            h = summary["highest_cost_subscription"]
            lines.append(f"| **Costliest Subscription** | **{h.name}** (${h.monthly_cost:,.2f}/mo) |")

        lines.extend([
            "",
            "---",
            "",
            "## 2. Category Expenditure Breakdown",
            "",
            "| Category | Active Count | Monthly Spend | Annual Spend | Spend Share |",
            "| :--- | :---: | :---: | :---: | :---: |"
        ])

        cat_breakdown = summary.get("category_breakdown", {})
        for cat, data in sorted(cat_breakdown.items(), key=lambda x: x[1].get("monthly_spend", 0), reverse=True):
            lines.append(
                f"| **{cat}** | {data['count']} | ${data['monthly_spend']:,.2f} | "
                f"${data['annual_spend']:,.2f} | `{data['percentage']}%` |"
            )

        # Warnings section
        if warnings:
            lines.extend([
                "",
                "---",
                "",
                "## 3. Threshold & Anomaly Alerts",
                ""
            ])
            for w in warnings:
                icon = "🚨" if w["level"] == "CRITICAL" else ("⚠️" if w["level"] == "WARNING" else "ℹ️")
                lines.append(f"- {icon} **[{w['level']}] {w['title']}**: {w['message']}")

        # Upcoming renewals
        lines.extend([
            "",
            "---",
            "",
            "## 4. Immediate Renewals (Next 30 Days)",
            "",
            "| Service Name | Renewal Date | Days Left | Expected Cost | Frequency | Auto-Renew |",
            "| :--- | :---: | :---: | :---: | :---: | :---: |"
        ])

        upcoming = summary.get("upcoming_next_30_days", [])
        if upcoming:
            for sub in upcoming:
                days_left = sub.days_until_renewal(reference)
                days_badge = f"`{days_left} days`" if days_left > 0 else ("`TODAY`" if days_left == 0 else f"`OVERDUE ({abs(days_left)}d)`")
                ar = "Yes" if sub.auto_renew else "**NO**"
                lines.append(
                    f"| **{sub.name}** | {sub.renewal_date} | {days_badge} | "
                    f"${sub.cost:,.2f} {sub.currency} | {sub.frequency} | {ar} |"
                )
        else:
            lines.append("| *No renewals due in next 30 days* | - | - | - | - | - |")

        # Full inventory
        lines.extend([
            "",
            "---",
            "",
            "## 5. Complete Subscriptions Inventory",
            "",
            "| ID | Name | Category | Cost | Frequency | Normalized Monthly | Next Date | Status |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |"
        ])

        for sub in subscriptions:
            dyn_status = sub.compute_dynamic_status(reference)
            lines.append(
                f"| `{sub.id}` | {sub.name} | {sub.category} | ${sub.cost:,.2f} | {sub.frequency} | "
                f"${sub.monthly_cost:,.2f} | {sub.renewal_date} | `{dyn_status}` |"
            )

        lines.append("\n---\n*Report generated by Subscription Reminder CLI & Streamlit Engine.*\n")

        content = "\n".join(lines)
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(content)

        return target_path

    def export_audit_log(
        self,
        summary: Dict[str, Any],
        subscriptions: List[Subscription],
        warnings: Optional[List[Dict[str, str]]] = None,
        file_path: Optional[Path] = None,
        ref_date: Optional[date] = None
    ) -> Path:
        """Generates a plain-text audit log with timestamped indicators."""
        target_path = file_path or (self.export_dir / "audit_log.txt")
        reference = ref_date or date.today()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        lines = [
            "================================================================================",
            "                   SUBSCRIPTION REMINDER - SYSTEM AUDIT LOG                     ",
            "================================================================================",
            f"Generated At    : {now_str}",
            f"Reference Date  : {reference.strftime('%Y-%m-%d')}",
            f"Total Entities  : {summary['total_count']}",
            f"Monthly Outflow : ${summary['total_monthly_spend']:,.2f}",
            f"Annual Outflow  : ${summary['projected_annual_spend']:,.2f}",
            "--------------------------------------------------------------------------------",
            "STATUS SUMMARY:",
            f"  [+] Active Subscriptions       : {summary['active_count']}",
            f"  [!] Expiring Within 7 Days     : {summary['expiring_soon_count']}",
            f"  [X] Overdue Subscriptions      : {summary['overdue_count']}",
            f"  [-] Paused / Suspended         : {summary['paused_count']}",
            "--------------------------------------------------------------------------------",
            "ACTIVE SYSTEM ALERTS & THRESHOLD BREACHES:"
        ]

        if warnings:
            for idx, w in enumerate(warnings, start=1):
                lines.append(f"  {idx:02d}. [{w['level']}] {w['title']}: {w['message']}")
        else:
            lines.append("  No critical threshold breaches detected.")

        lines.extend([
            "--------------------------------------------------------------------------------",
            "INVENTORY AUDIT TRAIL:"
        ])

        for sub in subscriptions:
            dyn_status = sub.compute_dynamic_status(reference)
            days = sub.days_until_renewal(reference)
            timing = f"in {days}d" if days >= 0 else f"{abs(days)}d OVERDUE"
            lines.append(
                f"  [{sub.id}] {sub.name:<25} | {sub.category:<18} | ${sub.cost:>7.2f} {sub.frequency:<9} "
                f"| Next: {sub.renewal_date} ({timing:<13}) | Status: {dyn_status:<13} | AutoRenew: {sub.auto_renew}"
            )

        lines.extend([
            "================================================================================",
            "END OF AUDIT LOG",
            "================================================================================"
        ])

        content = "\n".join(lines)
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(content)

        return target_path

    def export_standardized_csv(self, subscriptions: List[Subscription], file_path: Optional[Path] = None) -> Path:
        """Exports subscriptions into clean CSV."""
        target_path = file_path or (self.export_dir / "subscriptions_export.csv")
        storage = SubscriptionStorage(csv_path=target_path)
        storage.save_to_csv(subscriptions, custom_path=target_path)
        return target_path

    def export_all(
        self,
        summary: Dict[str, Any],
        subscriptions: List[Subscription],
        warnings: Optional[List[Dict[str, str]]] = None,
        ref_date: Optional[date] = None
    ) -> Dict[str, Path]:
        """Generates all reports (Markdown, Audit TXT, CSV) simultaneously."""
        md_path = self.export_markdown_summary(summary, subscriptions, warnings, ref_date=ref_date)
        txt_path = self.export_audit_log(summary, subscriptions, warnings, ref_date=ref_date)
        csv_path = self.export_standardized_csv(subscriptions)

        return {
            "markdown": md_path,
            "audit_log": txt_path,
            "csv": csv_path
        }
