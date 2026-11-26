"""
Modern Streamlit GUI Application for Subscription Reminder.
Provides a reactive dashboard, KPI cards, visual charts, interactive search & filter,
form validations, bulk CSV ingestion, and multi-format exports.

Run:
    streamlit run app.py
"""

import sys
from pathlib import Path
from datetime import date, datetime
import io

# Ensure project root is available
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd

from src.models import Subscription, Category, BillingFrequency, SubscriptionStatus
from src.storage import SubscriptionStorage, DEFAULT_JSON_PATH, DEFAULT_DATA_DIR
from src.engine import SubscriptionEngine
from src.validation import (
    validate_name,
    validate_cost,
    validate_date,
    validate_frequency,
    validate_category,
    validate_reminder_days,
    validate_subscription_payload
)
from src.visualizer import (
    create_category_pie_chart,
    create_top_expenses_bar_chart,
    create_renewal_schedule_chart,
    MATPLOTLIB_AVAILABLE
)
from src.exporter import ReportExporter


# ---------------- PAGE CONFIGURATION ----------------
st.set_page_config(
    page_title="Subscription Reminder",
    page_icon="🔔",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom modern CSS styling
st.markdown("""
<style>
    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }
    .metric-title {
        font-size: 0.85rem;
        color: #64748B;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .metric-val {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1E293B;
        margin-top: 4px;
    }
    .badge-active { background-color: #DCFCE7; color: #166534; padding: 3px 8px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }
    .badge-expiring { background-color: #FEF9C3; color: #854D0E; padding: 3px 8px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }
    .badge-overdue { background-color: #FEE2E2; color: #991B1B; padding: 3px 8px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }
    .badge-paused { background-color: #F1F5F9; color: #475569; padding: 3px 8px; border-radius: 6px; font-weight: 600; font-size: 0.8rem; }
</style>
""", unsafe_allow_html=True)


# ---------------- STATE MANAGEMENT ----------------
if "storage" not in st.session_state:
    st.session_state.storage = SubscriptionStorage()
if "engine" not in st.session_state:
    st.session_state.engine = SubscriptionEngine()
    subs, warnings = st.session_state.storage.load_from_json()
    st.session_state.engine.set_subscriptions(subs)
    st.session_state.startup_warnings = warnings
if "exporter" not in st.session_state:
    st.session_state.exporter = ReportExporter()
if "budget_limit" not in st.session_state:
    st.session_state.budget_limit = 350.0

engine: SubscriptionEngine = st.session_state.engine
storage: SubscriptionStorage = st.session_state.storage
exporter: ReportExporter = st.session_state.exporter


def save_current_state():
    """Helper to commit engine records to persistent files."""
    storage.save_to_json(engine.subscriptions)
    storage.save_to_csv(engine.subscriptions)


# ---------------- SIDEBAR NAVIGATION ----------------
with st.sidebar:
    st.title("🔔 SubTracker")
    st.caption("Personal Finance & Subscription Reminder")
    st.markdown("---")

    nav_selection = st.radio(
        "Navigation",
        [
            "📊 Executive Dashboard",
            "📋 Subscriptions Inventory",
            "➕ Add Subscription",
            "✏️ Edit / Delete",
            "📈 Visual Analytics",
            "⚠️ Alerts & Warnings",
            "📥 Bulk CSV Import",
            "📤 Export Reports"
        ],
        index=0
    )

    st.markdown("---")
    st.subheader("⚙️ Spending Controls")
    budget_input = st.number_input(
        "Monthly Budget Target ($)",
        min_value=0.0,
        max_value=100000.0,
        value=float(st.session_state.budget_limit),
        step=25.0
    )
    st.session_state.budget_limit = budget_input

    st.markdown("---")
    st.caption("Quick Database Actions")
    col_reset1, col_reset2 = st.columns(2)
    with col_reset1:
        if st.button("🔄 Reload Data", use_container_width=True):
            loaded, _ = storage.load_from_json()
            engine.set_subscriptions(loaded)
            st.success("Reloaded!")
            st.rerun()

    with col_reset2:
        if st.button("🌱 Reset Sample", use_container_width=True):
            sample_path = DEFAULT_DATA_DIR / "sample_subscriptions.json"
            if sample_path.exists():
                s_storage = SubscriptionStorage(json_path=sample_path)
                sample_subs, _ = s_storage.load_from_json()
                engine.set_subscriptions(sample_subs)
                save_current_state()
                st.success("36 Samples Loaded!")
                st.rerun()


# Reference date for all calculations
ref_date = date.today()
summary = engine.compute_executive_summary(ref_date)
active_warnings = engine.detect_warnings_and_anomalies(budget_limit=st.session_state.budget_limit, ref_date=ref_date)


# ---------------- TAB 1: EXECUTIVE DASHBOARD ----------------
if nav_selection == "📊 Executive Dashboard":
    st.header("📊 Executive Financial Dashboard")
    st.caption(f"Financial summary and renewal monitoring as of **{ref_date.strftime('%B %d, %Y')}**")

    # Critical Alerts banner if overdue exists or budget breached
    critical_alerts = [w for w in active_warnings if w["level"] == "CRITICAL"]
    if critical_alerts:
        for alert in critical_alerts:
            st.error(f"🚨 **{alert['title']}**: {alert['message']}")

    # KPI Top Metrics Row
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Monthly Burn Rate</div>
            <div class="metric-val">${summary['total_monthly_spend']:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)
    with m2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Projected Annual Outflow</div>
            <div class="metric-val">${summary['projected_annual_spend']:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)
    with m3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Active Subscriptions</div>
            <div class="metric-val">{summary['active_count']}</div>
        </div>
        """, unsafe_allow_html=True)
    with m4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Due in ≤ 7 Days</div>
            <div class="metric-val" style="color:#D97706;">{summary['expiring_soon_count']}</div>
        </div>
        """, unsafe_allow_html=True)
    with m5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-title">Overdue Payments</div>
            <div class="metric-val" style="color:#DC2626;">{summary['overdue_count']}</div>
        </div>
        """, unsafe_allow_html=True)

    # Budget Progress Indicator
    if st.session_state.budget_limit > 0:
        ratio = min(summary['total_monthly_spend'] / st.session_state.budget_limit, 1.0)
        pct = (summary['total_monthly_spend'] / st.session_state.budget_limit) * 100
        progress_text = f"Monthly Budget Used: ${summary['total_monthly_spend']:,.2f} of ${st.session_state.budget_limit:,.2f} ({pct:.1f}%)"
        st.progress(ratio, text=progress_text)

    st.markdown("### ⚡ Imminent Renewals (Next 7 Days)")
    upcoming_7 = summary.get("upcoming_next_7_days", [])
    if upcoming_7:
        up_data = []
        for s in upcoming_7:
            days_left = s.days_until_renewal(ref_date)
            timing = "TODAY" if days_left == 0 else f"{days_left} day(s)"
            up_data.append({
                "Service Name": s.name,
                "Category": s.category,
                "Renewal Date": s.renewal_date,
                "Days Remaining": timing,
                "Amount Due": f"${s.cost:.2f} {s.currency}",
                "Frequency": s.frequency,
                "Auto-Renew": "✅ Yes" if s.auto_renew else "❌ Manual"
            })
        st.dataframe(pd.DataFrame(up_data), use_container_width=True, hide_index=True)
    else:
        st.info("✅ No subscriptions are due for renewal in the next 7 days.")

    # Visual previews
    st.markdown("### 📌 Spend Distribution Overview")
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        if MATPLOTLIB_AVAILABLE:
            fig1 = create_category_pie_chart(summary.get("category_breakdown", {}))
            if fig1:
                st.pyplot(fig1, use_container_width=True)
        else:
            st.warning("Matplotlib not detected.")

    with chart_col2:
        if MATPLOTLIB_AVAILABLE:
            fig2 = create_top_expenses_bar_chart(engine.subscriptions, top_n=6)
            if fig2:
                st.pyplot(fig2, use_container_width=True)
        else:
            st.warning("Matplotlib not detected.")


# ---------------- TAB 2: SUBSCRIPTIONS INVENTORY ----------------
elif nav_selection == "📋 Subscriptions Inventory":
    st.header("📋 Subscriptions Inventory")
    st.caption("Browse, search, and filter all tracked subscription records.")

    # Search & Filter Controls
    f_col1, f_col2, f_col3, f_col4 = st.columns([3, 2, 2, 2])
    with f_col1:
        search_kw = st.text_input("🔍 Search Keyword (Name or Notes)", placeholder="e.g. Netflix, AI, Gym...")
    with f_col2:
        all_cats = ["All"] + Category.list_values()
        selected_cat = st.selectbox("Category Filter", all_cats, index=0)
    with f_col3:
        all_statuses = ["All"] + SubscriptionStatus.list_values()
        selected_status = st.selectbox("Status Filter", all_statuses, index=0)
    with f_col4:
        sort_choice = st.selectbox("Sort By", ["Next Renewal Date", "Monthly Cost (High to Low)", "Subscription Name"], index=0)

    # Sort mapping
    sort_by_param = "renewal_date"
    asc_param = True
    if sort_choice == "Monthly Cost (High to Low)":
        sort_by_param = "cost"
        asc_param = False
    elif sort_choice == "Subscription Name":
        sort_by_param = "name"
        asc_param = True

    filtered_subs = engine.query(
        keyword=search_kw,
        category=selected_cat,
        status=selected_status,
        sort_by=sort_by_param,
        ascending=asc_param,
        ref_date=ref_date
    )

    st.markdown(f"**Showing {len(filtered_subs)} of {len(engine.subscriptions)} record(s)**")

    if filtered_subs:
        table_rows = []
        for s in filtered_subs:
            dyn_status = s.compute_dynamic_status(ref_date)
            days = s.days_until_renewal(ref_date)
            table_rows.append({
                "ID": s.id,
                "Name": s.name,
                "Category": s.category,
                "Billed Amount": f"${s.cost:.2f} {s.currency}",
                "Frequency": s.frequency,
                "Monthly Equiv": f"${s.monthly_cost:.2f}",
                "Renewal Date": s.renewal_date,
                "Days Left": days,
                "Status": dyn_status,
                "Auto-Renew": s.auto_renew,
                "Notes": s.notes
            })

        df = pd.DataFrame(table_rows)
        st.dataframe(
            df,
            column_config={
                "Days Left": st.column_config.NumberColumn(format="%d days"),
                "Auto-Renew": st.column_config.CheckboxColumn(),
            },
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No subscriptions match your filter criteria.")


# ---------------- TAB 3: ADD SUBSCRIPTION ----------------
elif nav_selection == "➕ Add Subscription":
    st.header("➕ Add New Subscription")
    st.caption("Enroll a new recurring expense into your tracking portfolio.")

    with st.form("add_sub_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            name_in = st.text_input("Subscription Name *", placeholder="e.g., Spotify, GitHub, Gym")
            cost_in = st.number_input("Cost Amount ($) *", min_value=0.0, max_value=1000000.0, value=14.99, step=1.0)
            freq_in = st.selectbox("Billing Frequency *", BillingFrequency.list_values(), index=1)
            cat_in = st.selectbox("Category *", Category.list_values(), index=0)
            curr_in = st.selectbox("Currency", ["USD", "EUR", "GBP", "CAD", "INR", "AUD"], index=0)

        with col2:
            date_in = st.date_input("Next Renewal Date *", value=ref_date)
            reminder_in = st.slider("Reminder Alert (Days Before Renewal)", min_value=0, max_value=60, value=7)
            ar_in = st.checkbox("Auto-Renewal Enabled", value=True)
            status_in = st.selectbox("Initial Status", [SubscriptionStatus.ACTIVE.value, SubscriptionStatus.PAUSED.value], index=0)
            notes_in = st.text_area("Optional Notes", placeholder="Plan tier, family members, or cancellation terms")

        submitted = st.form_submit_button("➕ Save Subscription", use_container_width=True)

        if submitted:
            # Defensive validation check
            payload = {
                "name": name_in,
                "cost": cost_in,
                "renewal_date": date_in.strftime("%Y-%m-%d"),
                "frequency": freq_in,
                "category": cat_in,
                "currency": curr_in,
                "reminder_days": reminder_in,
                "auto_renew": ar_in,
                "status": status_in,
                "notes": notes_in
            }

            is_valid, cleaned, errors = validate_subscription_payload(payload)
            if not is_valid:
                for err in errors:
                    st.error(f"Validation Error: {err}")
            else:
                new_sub = Subscription.from_dict(cleaned)
                engine.add_subscription(new_sub)
                save_current_state()
                st.success(f"🎉 Successfully added '{new_sub.name}' (Monthly: ${new_sub.monthly_cost:.2f})!")


# ---------------- TAB 4: EDIT / DELETE ----------------
elif nav_selection == "✏️ Edit / Delete":
    st.header("✏️ Edit or Delete Subscriptions")
    st.caption("Update record parameters or safely remove cancelled services.")

    if not engine.subscriptions:
        st.info("No subscriptions available in database.")
    else:
        sub_options = {f"{s.name} (${s.cost:.2f} {s.frequency}) [ID: {s.id}]": s.id for s in engine.subscriptions}
        selected_label = st.selectbox("Select Subscription to Modify", list(sub_options.keys()))
        selected_id = sub_options[selected_label]
        sub_to_edit = engine.get_by_id(selected_id)

        if sub_to_edit:
            edit_tab, del_tab = st.tabs(["✏️ Edit Subscription", "🗑️ Delete Subscription"])

            with edit_tab:
                with st.form("edit_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        e_name = st.text_input("Name", value=sub_to_edit.name)
                        e_cost = st.number_input("Cost ($)", min_value=0.0, max_value=1000000.0, value=float(sub_to_edit.cost), step=1.0)
                        
                        f_idx = BillingFrequency.list_values().index(sub_to_edit.frequency) if sub_to_edit.frequency in BillingFrequency.list_values() else 1
                        e_freq = st.selectbox("Frequency", BillingFrequency.list_values(), index=f_idx)
                        
                        c_idx = Category.list_values().index(sub_to_edit.category) if sub_to_edit.category in Category.list_values() else 0
                        e_cat = st.selectbox("Category", Category.list_values(), index=c_idx)

                    with col2:
                        parsed_date = sub_to_edit.get_parsed_renewal_date()
                        e_date = st.date_input("Renewal Date", value=parsed_date)
                        e_rem = st.slider("Reminder Days", min_value=0, max_value=60, value=int(sub_to_edit.reminder_days))
                        e_ar = st.checkbox("Auto-Renew", value=sub_to_edit.auto_renew)
                        
                        s_idx = SubscriptionStatus.list_values().index(sub_to_edit.status) if sub_to_edit.status in SubscriptionStatus.list_values() else 0
                        e_status = st.selectbox("Status", SubscriptionStatus.list_values(), index=s_idx)
                        e_notes = st.text_area("Notes", value=sub_to_edit.notes)

                    update_btn = st.form_submit_button("💾 Save Updates", use_container_width=True)
                    if update_btn:
                        payload = {
                            "name": e_name,
                            "cost": e_cost,
                            "frequency": e_freq,
                            "category": e_cat,
                            "renewal_date": e_date.strftime("%Y-%m-%d"),
                            "reminder_days": e_rem,
                            "auto_renew": e_ar,
                            "status": e_status,
                            "notes": e_notes
                        }
                        is_valid, cleaned, errors = validate_subscription_payload(payload)
                        if not is_valid:
                            for err in errors:
                                st.error(err)
                        else:
                            engine.update_subscription(sub_to_edit.id, cleaned)
                            save_current_state()
                            st.success(f"✓ Updated '{e_name}' successfully!")
                            st.rerun()

            with del_tab:
                st.warning(f"⚠️ Are you sure you want to permanently delete **{sub_to_edit.name}**?")
                if st.button("🗑️ Yes, Delete Subscription", type="primary"):
                    ok, msg = engine.delete_subscription(sub_to_edit.id)
                    if ok:
                        save_current_state()
                        st.success(msg)
                        st.rerun()


# ---------------- TAB 5: VISUAL ANALYTICS ----------------
elif nav_selection == "📈 Visual Analytics":
    st.header("📈 Financial Trends & Visual Analytics")
    st.caption("Matplotlib visual models of category distribution, top expenses, and outflow timelines.")

    if not MATPLOTLIB_AVAILABLE:
        st.error("Matplotlib is not installed. Please run `pip install matplotlib`.")
    else:
        v_col1, v_col2 = st.columns(2)
        with v_col1:
            st.subheader("Category Expenditure Distribution")
            fig_pie = create_category_pie_chart(summary.get("category_breakdown", {}))
            if fig_pie:
                st.pyplot(fig_pie, use_container_width=True)

        with v_col2:
            st.subheader("Top Costliest Subscriptions")
            fig_top = create_top_expenses_bar_chart(engine.subscriptions, top_n=8)
            if fig_top:
                st.pyplot(fig_top, use_container_width=True)

        st.subheader("Upcoming Cash Outflows (Next 60 Days)")
        fig_sched = create_renewal_schedule_chart(engine.subscriptions, ref_date=ref_date)
        if fig_sched:
            st.pyplot(fig_sched, use_container_width=True)

        # Tabular Summary of Categories
        st.markdown("### Category Analytics Table")
        cat_rows = []
        for cat, data in sorted(summary.get("category_breakdown", {}).items(), key=lambda x: x[1].get("monthly_spend", 0), reverse=True):
            cat_rows.append({
                "Category": cat,
                "Active Services": data["count"],
                "Monthly Spend": f"${data['monthly_spend']:,.2f}",
                "Annual Spend": f"${data['annual_spend']:,.2f}",
                "Spend Share": f"{data['percentage']}%"
            })
        st.dataframe(pd.DataFrame(cat_rows), use_container_width=True, hide_index=True)


# ---------------- TAB 6: ALERTS & WARNINGS ----------------
elif nav_selection == "⚠️ Alerts & Warnings":
    st.header("⚠️ Threshold Warnings & Anomaly Engine")
    st.caption("Automated detection of overdue accounts, imminent deadlines, budget breaches, and cost anomalies.")

    if not active_warnings:
        st.success("✅ Clean health check! No overdue payments, cost anomalies, or budget breaches detected.")
    else:
        for w in active_warnings:
            lvl = w["level"]
            if lvl == "CRITICAL":
                st.error(f"🚨 **[{lvl}] {w['title']}**\n\n{w['message']}")
            elif lvl == "WARNING":
                st.warning(f"⚠️ **[{lvl}] {w['title']}**\n\n{w['message']}")
            else:
                st.info(f"ℹ️ **[{lvl}] {w['title']}**\n\n{w['message']}")


# ---------------- TAB 7: BULK CSV IMPORT ----------------
elif nav_selection == "📥 Bulk CSV Import":
    st.header("📥 Bulk Dataset Ingestion")
    st.caption("Import external or legacy CSV files with automatic header mapping and real-time row error validation.")

    uploaded_file = st.file_uploader("Upload CSV File", type=["csv"])
    if uploaded_file is not None:
        file_text = io.StringIO(uploaded_file.getvalue().decode("utf-8-sig", errors="replace"))
        imported_subs, error_logs = storage.bulk_import_csv(file_text)

        col_imp1, col_imp2 = st.columns(2)
        with col_imp1:
            st.metric("Valid Rows Parsed", len(imported_subs))
        with col_imp2:
            st.metric("Rejected / Errored Rows", len(error_logs))

        if imported_subs:
            st.markdown("#### Preview of Valid Records to Ingest:")
            preview_data = [{"Name": s.name, "Cost": f"${s.cost:.2f}", "Frequency": s.frequency, "Date": s.renewal_date, "Category": s.category} for s in imported_subs[:10]]
            st.dataframe(pd.DataFrame(preview_data), use_container_width=True, hide_index=True)

            if st.button("🚀 Confirm & Add to Database", type="primary"):
                for s in imported_subs:
                    engine.add_subscription(s)
                save_current_state()
                st.success(f"Successfully imported {len(imported_subs)} new subscriptions!")
                st.rerun()

        if error_logs:
            st.markdown("#### Row Validation Errors Log:")
            for err in error_logs:
                st.error(f"• {err}")


# ---------------- TAB 8: MULTI-FORMAT EXPORTS ----------------
elif nav_selection == "📤 Export Reports":
    st.header("📤 Multi-Format Report Exporter")
    st.caption("Generate executive Markdown summaries, audit logs, and standardized CSV files for external analysis.")

    exp_paths = exporter.export_all(summary, engine.subscriptions, active_warnings, ref_date=ref_date)

    col_e1, col_e2, col_e3 = st.columns(3)

    # Markdown Export
    with col_e1:
        st.subheader("📝 Markdown Report")
        st.caption("Formatted report for GitHub or Notion.")
        with open(exp_paths["markdown"], "r", encoding="utf-8") as f:
            md_content = f.read()
        st.download_button(
            "⬇️ Download Markdown",
            data=md_content,
            file_name="subscription_executive_summary.md",
            mime="text/markdown",
            use_container_width=True
        )

    # Plain text Audit Log
    with col_e2:
        st.subheader("📋 System Audit Log")
        st.caption("Plain-text log with audit trails & warnings.")
        with open(exp_paths["audit_log"], "r", encoding="utf-8") as f:
            log_content = f.read()
        st.download_button(
            "⬇️ Download Audit Log",
            data=log_content,
            file_name="subscription_audit_log.txt",
            mime="text/plain",
            use_container_width=True
        )

    # CSV Export
    with col_e3:
        st.subheader("📊 Standardized CSV")
        st.caption("Clean dataset for Excel or Google Sheets.")
        with open(exp_paths["csv"], "r", encoding="utf-8") as f:
            csv_content = f.read()
        st.download_button(
            "⬇️ Download CSV",
            data=csv_content,
            file_name="subscriptions_export.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.markdown("---")
    st.subheader("Preview: Markdown Executive Summary")
    with st.expander("Click to expand report preview", expanded=True):
        st.markdown(md_content)
