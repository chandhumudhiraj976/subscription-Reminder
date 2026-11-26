"""
Interactive Menu-Driven Terminal Interface for Subscription Reminder.
Provides formatted ANSI tables, pagination, defensive input loops,
and guided workflows for financial management.
"""

import sys
import os
from datetime import date, datetime
from typing import List, Optional

from src.models import Subscription, Category, BillingFrequency, SubscriptionStatus
from src.storage import SubscriptionStorage, DEFAULT_JSON_PATH
from src.engine import SubscriptionEngine
from src.validation import (
    validate_name,
    validate_cost,
    validate_date,
    validate_frequency,
    validate_category,
    validate_reminder_days,
    prompt_defensive_input,
    sanitize_string
)
from src.visualizer import generate_all_visual_reports, MATPLOTLIB_AVAILABLE
from src.exporter import ReportExporter


# ANSI color codes
CLR_HEADER = "\033[95m"
CLR_BLUE = "\033[94m"
CLR_CYAN = "\033[96m"
CLR_GREEN = "\033[92m"
CLR_YELLOW = "\033[93m"
CLR_RED = "\033[91m"
CLR_BOLD = "\033[1m"
CLR_DIM = "\033[2m"
CLR_RESET = "\033[0m"


class SubscriptionCLI:
    def __init__(self, storage: Optional[SubscriptionStorage] = None):
        self.storage = storage or SubscriptionStorage()
        self.engine = SubscriptionEngine()
        self.exporter = ReportExporter()
        self.load_data()

    def load_data(self):
        """Loads data into the engine with startup notifications."""
        subs, warnings = self.storage.load_from_json()
        self.engine.set_subscriptions(subs)
        if warnings:
            for w in warnings:
                print(f"  {CLR_YELLOW}[Storage Notice]{CLR_RESET} {w}")

    def save_data(self):
        """Persists current state to JSON and CSV."""
        self.storage.save_to_json(self.engine.subscriptions)
        self.storage.save_to_csv(self.engine.subscriptions)

    def print_banner(self):
        """Displays branded terminal banner."""
        banner = f"""
{CLR_CYAN}{CLR_BOLD}================================================================================
          🔔 SUBSCRIPTION REMINDER — PERSONAL FINANCE DASHBOARD 🔔          
================================================================================{CLR_RESET}
  {CLR_DIM}Track Renewals • Eliminate Friction • Control Monthly Cash Flow{CLR_RESET}
"""
        print(banner)

    def print_menu(self):
        """Displays main navigation options."""
        print(f"\n{CLR_BOLD}MAIN MENU — SELECT AN ACTION:{CLR_RESET}")
        print(f"  {CLR_GREEN}1.{CLR_RESET} View All Subscriptions (Paginated Table)")
        print(f"  {CLR_GREEN}2.{CLR_RESET} Add New Subscription")
        print(f"  {CLR_GREEN}3.{CLR_RESET} Search & Filter Records")
        print(f"  {CLR_GREEN}4.{CLR_RESET} Edit an Existing Subscription")
        print(f"  {CLR_GREEN}5.{CLR_RESET} Delete a Subscription")
        print(f"  {CLR_GREEN}6.{CLR_RESET} Executive Summary & Spend Analytics")
        print(f"  {CLR_GREEN}7.{CLR_RESET} Active Alerts & Anomaly Warnings")
        print(f"  {CLR_GREEN}8.{CLR_RESET} Bulk Import from CSV")
        print(f"  {CLR_GREEN}9.{CLR_RESET} Export Multi-Format Reports & Charts")
        print(f"  {CLR_GREEN}10.{CLR_RESET} Reload Data / Seed Realistic Sample Dataset")
        print(f"  {CLR_RED}0.{CLR_RESET} Exit")
        print(f"{CLR_DIM}{'-' * 80}{CLR_RESET}")

    def render_subscriptions_table(self, subs: List[Subscription], page_size: int = 10):
        """Renders paginated and styled tabular display of subscriptions."""
        if not subs:
            print(f"\n  {CLR_YELLOW}[i] No subscriptions found matching the criteria.{CLR_RESET}")
            return

        total = len(subs)
        total_pages = (total + page_size - 1) // page_size
        current_page = 0
        ref = date.today()

        while True:
            start_idx = current_page * page_size
            end_idx = min(start_idx + page_size, total)
            page_subs = subs[start_idx:end_idx]

            print(f"\n{CLR_BOLD}SUBSCRIPTION INVENTORY — Page {current_page + 1} of {total_pages} (Total: {total}){CLR_RESET}")
            print("=" * 105)
            print(f"{'ID':<10} {'Name':<24} {'Category':<18} {'Cost':>9} {'Cycle':<10} {'Next Date':<12} {'Days':>6} {'Status':<12}")
            print("-" * 105)

            for s in page_subs:
                dyn_status = s.compute_dynamic_status(ref)
                days = s.days_until_renewal(ref)

                # Format status color
                if dyn_status == SubscriptionStatus.OVERDUE.value:
                    status_col = f"{CLR_RED}{dyn_status:<12}{CLR_RESET}"
                    days_str = f"{CLR_RED}{days:>6}{CLR_RESET}"
                elif dyn_status == SubscriptionStatus.EXPIRING_SOON.value:
                    status_col = f"{CLR_YELLOW}{dyn_status:<12}{CLR_RESET}"
                    days_str = f"{CLR_YELLOW}{days:>6}{CLR_RESET}"
                elif dyn_status == SubscriptionStatus.PAUSED.value:
                    status_col = f"{CLR_DIM}{dyn_status:<12}{CLR_RESET}"
                    days_str = f"{days:>6}"
                else:
                    status_col = f"{CLR_GREEN}{dyn_status:<12}{CLR_RESET}"
                    days_str = f"{days:>6}"

                cost_str = f"${s.cost:>8.2f}"
                name_trunc = s.name[:23]
                cat_trunc = s.category[:17]

                print(f"{s.id:<10} {name_trunc:<24} {cat_trunc:<18} {cost_str} {s.frequency:<10} {s.renewal_date:<12} {days_str} {status_col}")

            print("=" * 105)

            if total_pages <= 1:
                break

            nav = input(f"Navigation: [N]ext | [P]revious | [Q]uit Table ({current_page + 1}/{total_pages}): ").strip().lower()
            if nav == "n" and current_page < total_pages - 1:
                current_page += 1
            elif nav == "p" and current_page > 0:
                current_page -= 1
            elif nav in ("q", ""):
                break

    def action_view_all(self):
        """Displays all subscriptions sorted by renewal date."""
        subs = self.engine.query(sort_by="renewal_date", ascending=True)
        self.render_subscriptions_table(subs)

    def action_add_subscription(self):
        """Guided workflow for adding a new subscription with strict defensive validation."""
        print(f"\n{CLR_BOLD}{CLR_CYAN}--- ADD NEW SUBSCRIPTION ---{CLR_RESET}")
        print("Please enter the requested details. Invalid inputs will prompt for correction.\n")

        try:
            name = prompt_defensive_input("Subscription / Service Name", validate_name)
            cost = prompt_defensive_input("Expected Cost Amount (e.g., 14.99)", validate_cost)

            # Frequency choices
            freq_choices = BillingFrequency.list_values()
            print(f"Allowed Frequencies: {', '.join(freq_choices)}")
            freq = prompt_defensive_input("Billing Frequency", validate_frequency, default_value="Monthly")

            # Category choices
            cat_choices = Category.list_values()
            print(f"Allowed Categories: {', '.join(cat_choices)}")
            cat = prompt_defensive_input("Category", validate_category, default_value="Entertainment")

            # Date
            today_str = date.today().strftime("%Y-%m-%d")
            renewal_date = prompt_defensive_input("Next Renewal Date (YYYY-MM-DD)", validate_date, default_value=today_str)

            # Reminder days
            reminder = prompt_defensive_input("Reminder Alert (Days prior to renewal)", validate_reminder_days, default_value="7")

            # Auto-renew
            ar_input = input("Auto-Renew enabled? ([Y]/n): ").strip().lower()
            auto_renew = ar_input not in ("n", "no", "false", "0")

            # Notes
            notes = input("Optional Notes / Details: ").strip()

            new_sub = Subscription(
                name=name,
                cost=cost,
                frequency=freq,
                category=cat,
                renewal_date=renewal_date,
                reminder_days=reminder,
                auto_renew=auto_renew,
                notes=notes
            )

            self.engine.add_subscription(new_sub)
            self.save_data()

            print(f"\n  {CLR_GREEN}✓ Success! Added subscription '{new_sub.name}' (ID: {new_sub.id}).{CLR_RESET}")
            print(f"  Monthly Equivalent Spend: ${new_sub.monthly_cost:.2f} | Next Renewal: {new_sub.renewal_date}")

        except (KeyboardInterrupt, EOFError):
            print("\n  [i] Add subscription cancelled.")

    def action_search_filter(self):
        """Search and filter records interactively."""
        print(f"\n{CLR_BOLD}{CLR_CYAN}--- SEARCH & FILTER SUBSCRIPTIONS ---{CLR_RESET}")
        kw = input("Keyword search (Name or Notes, press Enter for all): ").strip()
        
        print("\nFilter by Category: [0] All | " + " | ".join(f"[{i}] {c}" for i, c in enumerate(Category.list_values(), 1)))
        cat_choice = input("Select Category (or press Enter for All): ").strip()
        category = None
        if cat_choice.isdigit():
            idx = int(cat_choice)
            cats = Category.list_values()
            if 1 <= idx <= len(cats):
                category = cats[idx - 1]

        print("\nFilter by Status: [0] All | [1] Active | [2] Expiring Soon | [3] Overdue | [4] Paused")
        status_choice = input("Select Status (or press Enter for All): ").strip()
        status_map = {"1": "Active", "2": "Expiring Soon", "3": "Overdue", "4": "Paused"}
        status = status_map.get(status_choice, None)

        print("\nSort by: [1] Renewal Date | [2] Cost (High to Low) | [3] Name")
        sort_choice = input("Select Sort Order [1]: ").strip()
        if sort_choice == "2":
            sort_by = "cost"
            ascending = False
        elif sort_choice == "3":
            sort_by = "name"
            ascending = True
        else:
            sort_by = "renewal_date"
            ascending = True

        filtered = self.engine.query(
            keyword=kw if kw else None,
            category=category,
            status=status,
            sort_by=sort_by,
            ascending=ascending
        )

        self.render_subscriptions_table(filtered)

    def action_edit_subscription(self):
        """Edits an existing subscription."""
        print(f"\n{CLR_BOLD}{CLR_CYAN}--- EDIT SUBSCRIPTION ---{CLR_RESET}")
        sub_id = input("Enter Subscription ID to edit: ").strip()
        sub = self.engine.get_by_id(sub_id)
        if not sub:
            print(f"  {CLR_RED}[!] Subscription with ID '{sub_id}' not found.{CLR_RESET}")
            return

        print(f"\nEditing: {CLR_BOLD}{sub.name}{CLR_RESET} (${sub.cost:.2f} {sub.frequency}, Category: {sub.category})")
        print("Leave any field blank to preserve its current value.\n")

        try:
            # Name
            new_name = prompt_defensive_input("Name", validate_name, default_value=sub.name)
            new_cost = prompt_defensive_input("Cost Amount", validate_cost, default_value=sub.cost)
            new_freq = prompt_defensive_input("Billing Frequency", validate_frequency, default_value=sub.frequency)
            new_cat = prompt_defensive_input("Category", validate_category, default_value=sub.category)
            new_date = prompt_defensive_input("Next Renewal Date (YYYY-MM-DD)", validate_date, default_value=sub.renewal_date)
            new_rem = prompt_defensive_input("Reminder Days", validate_reminder_days, default_value=sub.reminder_days)

            ar_prompt = input(f"Auto-Renew ({sub.auto_renew})? ([Y]/n): ").strip().lower()
            if ar_prompt:
                new_ar = ar_prompt not in ("n", "no", "false", "0")
            else:
                new_ar = sub.auto_renew

            new_notes = input(f"Notes [{sub.notes}]: ").strip()
            if not new_notes:
                new_notes = sub.notes

            updated_data = {
                "name": new_name,
                "cost": new_cost,
                "frequency": new_freq,
                "category": new_cat,
                "renewal_date": new_date,
                "reminder_days": new_rem,
                "auto_renew": new_ar,
                "notes": new_notes
            }

            self.engine.update_subscription(sub.id, updated_data)
            self.save_data()
            print(f"\n  {CLR_GREEN}✓ Subscription '{sub.name}' successfully updated!{CLR_RESET}")

        except (KeyboardInterrupt, EOFError):
            print("\n  [i] Edit cancelled.")

    def action_delete_subscription(self):
        """Deletes an existing subscription with confirmation."""
        print(f"\n{CLR_BOLD}{CLR_RED}--- DELETE SUBSCRIPTION ---{CLR_RESET}")
        sub_id = input("Enter Subscription ID to delete: ").strip()
        sub = self.engine.get_by_id(sub_id)
        if not sub:
            print(f"  {CLR_RED}[!] Subscription with ID '{sub_id}' not found.{CLR_RESET}")
            return

        confirm = input(f"Are you sure you want to permanently delete '{sub.name}' (${sub.cost:.2f})? (yes/no): ").strip().lower()
        if confirm in ("yes", "y"):
            ok, msg = self.engine.delete_subscription(sub_id)
            if ok:
                self.save_data()
                print(f"  {CLR_GREEN}✓ {msg}{CLR_RESET}")
            else:
                print(f"  {CLR_RED}[!] {msg}{CLR_RESET}")
        else:
            print("  [i] Deletion cancelled.")

    def action_executive_summary(self):
        """Displays formatted executive summary and analytics."""
        ref = date.today()
        summary = self.engine.compute_executive_summary(ref)

        print(f"\n{CLR_BOLD}{CLR_CYAN}================================================================================")
        print("                      📊 EXECUTIVE SUMMARY & ANALYTICS                          ")
        print(f"================================================================================{CLR_RESET}")
        print(f"Reference Date: {ref.strftime('%Y-%m-%d')}")
        print(f"Tracked Subscriptions   : {CLR_BOLD}{summary['total_count']}{CLR_RESET}")
        print(f"Active Subscriptions    : {CLR_GREEN}{summary['active_count']}{CLR_RESET}")
        print(f"Expiring Soon (<= 7d)   : {CLR_YELLOW}{summary['expiring_soon_count']}{CLR_RESET}")
        print(f"Overdue Payments        : {CLR_RED}{summary['overdue_count']}{CLR_RESET}")
        print(f"Paused Subscriptions    : {CLR_DIM}{summary['paused_count']}{CLR_RESET}")
        print("-" * 80)
        print(f"Total Monthly Spend     : {CLR_BOLD}${summary['total_monthly_spend']:,.2f}{CLR_RESET}")
        print(f"Projected Annual Outflow: {CLR_BOLD}${summary['projected_annual_spend']:,.2f}{CLR_RESET}")
        print(f"Average Monthly Cost    : ${summary['avg_monthly_spend']:,.2f} per active service")

        if summary.get("highest_cost_subscription"):
            h = summary["highest_cost_subscription"]
            print(f"Costliest Service       : {CLR_BOLD}{h.name}{CLR_RESET} (${h.monthly_cost:,.2f}/mo, {h.frequency})")

        print("\n" + f"{CLR_BOLD}CATEGORY BREAKDOWN:{CLR_RESET}")
        print(f"{'Category':<22} {'Count':>6} {'Monthly ($)':>14} {'Annual ($)':>14} {'Share':>8}")
        print("-" * 68)
        for cat, data in sorted(summary.get("category_breakdown", {}).items(), key=lambda x: x[1].get("monthly_spend", 0), reverse=True):
            print(f"{cat:<22} {data['count']:>6} {data['monthly_spend']:>14,.2f} {data['annual_spend']:>14,.2f} {data['percentage']:>7.1f}%")

        print("=" * 80)

        # Show immediate upcoming
        upcoming = summary.get("upcoming_next_7_days", [])
        if upcoming:
            print(f"\n{CLR_YELLOW}{CLR_BOLD}⚠️ ACTION REQUIRED: RENEWALS IN THE NEXT 7 DAYS:{CLR_RESET}")
            for u in upcoming:
                d = u.days_until_renewal(ref)
                badge = f"TODAY" if d == 0 else f"in {d} day(s)"
                print(f"  • {u.name:<25} ${u.cost:>7.2f} due {u.renewal_date} ({badge}) [Auto-Renew: {u.auto_renew}]")

    def action_active_warnings(self):
        """Displays automated threshold warning indicators and anomalies."""
        budget_str = input("Enter optional monthly budget limit to test against (or press Enter): ").strip()
        budget = float(budget_str) if budget_str and budget_str.replace(".", "", 1).isdigit() else None

        warnings = self.engine.detect_warnings_and_anomalies(budget_limit=budget)

        print(f"\n{CLR_BOLD}--- THRESHOLD WARNINGS & ANOMALY FLAGS ---{CLR_RESET}")
        if not warnings:
            print(f"  {CLR_GREEN}✓ No critical threshold breaches or overdue payments detected!{CLR_RESET}")
            return

        for w in warnings:
            lvl = w["level"]
            col = CLR_RED if lvl == "CRITICAL" else (CLR_YELLOW if lvl == "WARNING" else CLR_CYAN)
            print(f"  {col}[{lvl}] {w['title']}:{CLR_RESET} {w['message']}")

    def action_bulk_import(self):
        """Ingests legacy CSV dataset with automatic format validation and error logging."""
        print(f"\n{CLR_BOLD}{CLR_CYAN}--- BULK DATASET CSV IMPORT ---{CLR_RESET}")
        file_path_str = input("Enter path to CSV file to import: ").strip().strip('"').strip("'")
        if not file_path_str:
            print("  [i] Import cancelled.")
            return

        path = Path(file_path_str)
        if not path.exists():
            print(f"  {CLR_RED}[!] File not found at '{path}'.{CLR_RESET}")
            return

        imported, error_logs = self.storage.bulk_import_csv(path)

        if imported:
            for s in imported:
                self.engine.add_subscription(s)
            self.save_data()
            print(f"\n  {CLR_GREEN}✓ Successfully imported {len(imported)} subscription(s)!{CLR_RESET}")

        if error_logs:
            print(f"\n  {CLR_YELLOW}⚠️ Import encountered {len(error_logs)} row error(s):{CLR_RESET}")
            for err in error_logs[:15]:
                print(f"    - {err}")
            if len(error_logs) > 15:
                print(f"    ... and {len(error_logs) - 15} more errors.")

    def action_export_reports(self):
        """Generates structured Markdown, plain-text audit logs, standardized CSV, and Matplotlib charts."""
        print(f"\n{CLR_BOLD}{CLR_CYAN}--- MULTI-FORMAT REPORT & CHART EXPORTER ---{CLR_RESET}")
        summary = self.engine.compute_executive_summary()
        warnings = self.engine.detect_warnings_and_anomalies()

        export_paths = self.exporter.export_all(summary, self.engine.subscriptions, warnings)

        print(f"  {CLR_GREEN}✓ Markdown Report:{CLR_RESET}    {export_paths['markdown']}")
        print(f"  {CLR_GREEN}✓ System Audit Log:{CLR_RESET}   {export_paths['audit_log']}")
        print(f"  {CLR_GREEN}✓ Standardized CSV:{CLR_RESET}   {export_paths['csv']}")

        # Charts
        if MATPLOTLIB_AVAILABLE:
            chart_files = generate_all_visual_reports(summary, self.engine.subscriptions, self.exporter.export_dir)
            print(f"  {CLR_GREEN}✓ Generated Charts:{CLR_RESET}   {', '.join(chart_files)} in {self.exporter.export_dir}")
        else:
            print(f"  {CLR_YELLOW}[!] Matplotlib is not installed. Visual PNG export skipped.{CLR_RESET}")

        print(f"\n{CLR_BOLD}All reports successfully generated in 'exports/' directory!{CLR_RESET}")

    def action_reload_or_seed(self):
        """Reloads storage or re-seeds with realistic sample data."""
        print(f"\n[1] Reload from current 'subscriptions.json'")
        print(f"[2] Reset database to default 36-record sample dataset")
        choice = input("Select option [1]: ").strip()

        if choice == "2":
            sample_path = self.storage.json_path.parent / "sample_subscriptions.json"
            if sample_path.exists():
                s_storage = SubscriptionStorage(json_path=sample_path)
                subs, _ = s_storage.load_from_json()
                self.engine.set_subscriptions(subs)
                self.save_data()
                print(f"  {CLR_GREEN}✓ Successfully restored 36 realistic sample records!{CLR_RESET}")
            else:
                print("  [!] Sample dataset file not found.")
        else:
            self.load_data()
            print(f"  {CLR_GREEN}✓ Reloaded {len(self.engine.subscriptions)} records from disk.{CLR_RESET}")

    def run(self):
        """Main navigation dispatch loop."""
        self.print_banner()

        while True:
            try:
                self.print_menu()
                choice = input(f"{CLR_BOLD}Enter choice (0-10): {CLR_RESET}").strip()

                if choice == "1":
                    self.action_view_all()
                elif choice == "2":
                    self.action_add_subscription()
                elif choice == "3":
                    self.action_search_filter()
                elif choice == "4":
                    self.action_edit_subscription()
                elif choice == "5":
                    self.action_delete_subscription()
                elif choice == "6":
                    self.action_executive_summary()
                elif choice == "7":
                    self.action_active_warnings()
                elif choice == "8":
                    self.action_bulk_import()
                elif choice == "9":
                    self.action_export_reports()
                elif choice == "10":
                    self.action_reload_or_seed()
                elif choice in ("0", "q", "exit"):
                    print(f"\n{CLR_CYAN}Thank you for using Subscription Reminder. Goodbye!{CLR_RESET}\n")
                    break
                else:
                    print(f"  {CLR_RED}[!] Invalid choice '{choice}'. Please enter a number between 0 and 10.{CLR_RESET}")

            except (KeyboardInterrupt, EOFError):
                print(f"\n\n{CLR_CYAN}Interrupted. Exiting Subscription Reminder. Goodbye!{CLR_RESET}\n")
                break
            except Exception as e:
                print(f"  {CLR_RED}[Error]{CLR_RESET} An unexpected error occurred: {e}")
