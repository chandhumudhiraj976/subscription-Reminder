"""
Matplotlib Visual Data Plotting Module for Subscription Reminder.
Generates publication-quality charts for category distributions, top expense rankings,
and renewal timeline forecasts. Includes defensive ImportError fallbacks.
"""

import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import date

# Set local writable matplotlib cache dir
mpl_cache_dir = Path(__file__).resolve().parent.parent / ".mplconfig"
mpl_cache_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(mpl_cache_dir))

try:
    import matplotlib
    # Use non-interactive backend for headless terminal & server environments
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    plt = None

from src.models import Subscription, SubscriptionStatus


# Clean modern color palette
CHART_COLORS = [
    "#4361EE", "#3A0CA3", "#7209B7", "#F72585", "#4CC9F0",
    "#06D6A0", "#FFD166", "#EF476F", "#118AB2", "#073B4C"
]


def create_category_pie_chart(category_breakdown: Dict[str, Dict[str, Any]], save_path: Optional[Path] = None):
    """
    Renders a donut/pie chart displaying monthly expenditure distribution across categories.
    Returns the figure object or None if matplotlib is unavailable.
    """
    if not MATPLOTLIB_AVAILABLE:
        return None

    # Filter out categories with zero spend
    cats = []
    spends = []
    for cat, data in category_breakdown.items():
        if data.get("monthly_spend", 0) > 0:
            cats.append(cat)
            spends.append(data["monthly_spend"])

    if not spends:
        cats = ["No Active Subscriptions"]
        spends = [1.0]

    fig, ax = plt.subplots(figsize=(7, 5), facecolor="#FAFAFA")
    ax.set_facecolor("#FAFAFA")

    wedges, texts, autotexts = ax.pie(
        spends,
        labels=cats,
        autopct="%1.1f%%" if sum(spends) > 1 else "",
        pctdistance=0.75,
        startangle=140,
        colors=CHART_COLORS[:len(cats)],
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=2)
    )

    for text in texts:
        text.set_fontsize(9)
        text.set_color("#2B2D42")
    for autotext in autotexts:
        autotext.set_fontsize(9)
        autotext.set_weight("bold")
        autotext.set_color("white")

    ax.set_title("Monthly Spend by Category", fontsize=14, weight="bold", pad=15, color="#1D3557")
    plt.tight_layout()

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=200, bbox_inches="tight")

    return fig


def create_top_expenses_bar_chart(subscriptions: List[Subscription], top_n: int = 8, save_path: Optional[Path] = None):
    """
    Renders a horizontal bar chart displaying top monthly subscription expenses.
    """
    if not MATPLOTLIB_AVAILABLE:
        return None

    # Filter active and sort by monthly cost
    active_subs = [s for s in subscriptions if s.status not in (SubscriptionStatus.CANCELLED.value, SubscriptionStatus.PAUSED.value)]
    sorted_subs = sorted(active_subs, key=lambda s: s.monthly_cost, reverse=True)[:top_n]

    if not sorted_subs:
        return None

    # Reverse for top-down display in barh
    names = [s.name for s in reversed(sorted_subs)]
    costs = [s.monthly_cost for s in reversed(sorted_subs)]

    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor="#FAFAFA")
    ax.set_facecolor("#FAFAFA")

    bars = ax.barh(names, costs, color="#4361EE", edgecolor="none", height=0.6, alpha=0.9)

    # Style axes
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CCCCCC")
    ax.spines["bottom"].set_color("#CCCCCC")
    ax.xaxis.set_major_formatter(ticker.FormatStrFormatter("$%.2f"))
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    # Add data labels
    for bar in bars:
        width = bar.get_width()
        ax.annotate(
            f"${width:,.2f}/mo",
            xy=(width, bar.get_y() + bar.get_height() / 2),
            xytext=(6, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=9,
            weight="bold",
            color="#2B2D42"
        )

    ax.set_title(f"Top {len(sorted_subs)} Costliest Subscriptions (Normalized Monthly)", fontsize=13, weight="bold", pad=15, color="#1D3557")
    ax.set_xlabel("Equivalent Monthly Cost (USD)", fontsize=10, labelpad=8)
    plt.tight_layout()

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=200, bbox_inches="tight")

    return fig


def create_renewal_schedule_chart(subscriptions: List[Subscription], ref_date: Optional[date] = None, save_path: Optional[Path] = None):
    """
    Visualizes upcoming renewals grouped by week over the next 60 days.
    """
    if not MATPLOTLIB_AVAILABLE:
        return None

    reference = ref_date or date.today()
    active_subs = [s for s in subscriptions if s.status not in (SubscriptionStatus.CANCELLED.value, SubscriptionStatus.PAUSED.value)]

    # Group into time buckets: Overdue, 1-7 days, 8-14 days, 15-30 days, 31-60 days
    buckets = {
        "Overdue": 0.0,
        "1 - 7 Days": 0.0,
        "8 - 14 Days": 0.0,
        "15 - 30 Days": 0.0,
        "31 - 60 Days": 0.0
    }

    for sub in active_subs:
        days = sub.days_until_renewal(reference)
        cost = sub.cost  # actual next payment
        if days < 0:
            buckets["Overdue"] += cost
        elif 0 <= days <= 7:
            buckets["1 - 7 Days"] += cost
        elif 8 <= days <= 14:
            buckets["8 - 14 Days"] += cost
        elif 15 <= days <= 30:
            buckets["15 - 30 Days"] += cost
        elif 31 <= days <= 60:
            buckets["31 - 60 Days"] += cost

    labels = list(buckets.keys())
    values = list(buckets.values())
    colors = ["#EF476F", "#F72585", "#7209B7", "#4361EE", "#06D6A0"]

    fig, ax = plt.subplots(figsize=(8, 4.2), facecolor="#FAFAFA")
    ax.set_facecolor("#FAFAFA")

    bars = ax.bar(labels, values, color=colors, width=0.55)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("$%.0f"))
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    for bar in bars:
        h = bar.get_height()
        if h > 0:
            ax.annotate(
                f"${h:,.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 4),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
                weight="bold",
                color="#2B2D42"
            )

    ax.set_title("Upcoming Renewal Outflows (Next 60 Days)", fontsize=13, weight="bold", pad=15, color="#1D3557")
    ax.set_ylabel("Total Outflow Amount (USD)", fontsize=10, labelpad=8)
    plt.tight_layout()

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=200, bbox_inches="tight")

    return fig


def generate_all_visual_reports(summary: Dict[str, Any], subscriptions: List[Subscription], export_dir: Path, ref_date: Optional[date] = None) -> List[str]:
    """Generates all visual chart files and saves them to the exports directory."""
    if not MATPLOTLIB_AVAILABLE:
        return ["Matplotlib is not installed. Visual chart generation skipped."]

    export_dir = Path(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)
    generated = []

    # Category pie chart
    p1 = export_dir / "category_distribution.png"
    f1 = create_category_pie_chart(summary.get("category_breakdown", {}), save_path=p1)
    if f1:
        plt.close(f1)
        generated.append(str(p1.name))

    # Top expenses bar chart
    p2 = export_dir / "top_expenses.png"
    f2 = create_top_expenses_bar_chart(subscriptions, save_path=p2)
    if f2:
        plt.close(f2)
        generated.append(str(p2.name))

    # Upcoming schedule
    p3 = export_dir / "renewal_schedule.png"
    f3 = create_renewal_schedule_chart(subscriptions, ref_date=ref_date, save_path=p3)
    if f3:
        plt.close(f3)
        generated.append(str(p3.name))

    return generated
