# 🔔 Subscription Reminder — Personal Finance & Renewal Management

> **Project #16 | Domain: Finance & Personal Management**  
> A robust, accessible Python utility engineered to streamline recurring subscription tracking, validate entries defensively, prevent surprise auto-renewals, and deliver actionable executive financial summaries.

---

## 🌟 Highlights & Key Features

### 1. Dual User Interfaces
* **💻 Interactive ANSI Terminal Console (`main.py`)**: Menu-driven terminal application with color-coded status badges, pagination for large inventories, guided workflows, and crash-resilient input loops.
* **✨ Modern Streamlit Web GUI (`app.py`)**: Executive dashboard featuring KPI summary cards, interactive data filtering and search, real-time Matplotlib charts, form-based data entry with instant validation, bulk CSV ingestion, and one-click report downloads.

### 2. Core Features (Must-Have)
* **Defensive Input Validation**: Real-time sanitization and range guards across all fields (name length, numerical currency boundaries, calendar-valid `YYYY-MM-DD` dates with leap-year handling, and domain-constrained frequencies and categories).
* **Core Business Logic Engine**: Computational algorithms calculating normalized monthly burn rates, annual spend projections, days remaining until next renewal, and dynamic status derivation (`Active`, `Expiring Soon`, `Overdue`, `Paused`, `Cancelled`).
* **Local Data Persistence with Corruption Recovery**: Automated serialization and deserialization to structured JSON and CSV files. Catches missing files or corrupted JSON files gracefully, automatically backing up corrupted data and reinitializing clean working databases without crashing.
* **Record Query & Search**: Multi-criteria keyword searching (across service names and custom notes), category filtering, status filtering, and multi-field sorting.
* **Executive Summary & Analytics**: Key financial indicators including total active services, average monthly cost per service, category expense distribution percentages, and identification of the highest-cost subscription.
* **Visual Data Plotting**: Integrated Matplotlib modules generating publication-quality visual distribution donut charts, top costliest subscription bar charts, and 60-day renewal cash outflow projections.

### 3. Stretch Features (Good-to-Have)
* **Multi-Format Summary Export**: Exports structured GitHub-Flavored Markdown reports (`summary_report.md`), plain-text system audit trails (`audit_log.txt`), standardized CSV records (`subscriptions_export.csv`), and PNG chart graphics into the `exports/` folder.
* **Threshold & Anomaly Warning Engine**: Automated flags for overdue accounts, imminent renewals ($\le 48$ hours), monthly budget threshold breaches, and high-expense cost anomalies relative to your average burn rate.
* **Bulk Dataset CSV Import**: Ingestion of external or legacy CSV files with automatic header mapping (e.g. mapping `Price`, `Fee`, `Amount` to `cost`) and detailed row-by-row error logs.
* **Realistic Sample Dataset**: 36 pre-configured realistic subscriptions spanning Entertainment, Software & Cloud, Utilities, Health & Fitness, Work & Education, and Personal Lifestyle, complete with boundary costs, weekly/quarterly cycles, and edge cases.

---

## 📁 Project Architecture & Directory Structure

```
Subscription reminder/
│
├── app.py                          # Modern Streamlit Web GUI Application
├── main.py                         # Interactive Terminal CLI Entry Point
├── requirements.txt                # Project dependencies (streamlit, matplotlib, pandas, pytest)
├── README.md                       # Comprehensive project documentation & user guide
│
├── src/
│   ├── __init__.py
│   ├── models.py                   # Data structures, enums (Frequency, Category, Status)
│   ├── validation.py               # Defensive input sanitization & boundary validation loops
│   ├── storage.py                  # JSON & CSV persistence, corruption backup & auto-recovery
│   ├── engine.py                   # Computational engine, query/filter, KPI aggregation & alerts
│   ├── visualizer.py               # Matplotlib visual charting & fallback routines
│   ├── exporter.py                 # Markdown, TXT audit log, and standardized CSV exporters
│   └── cli.py                      # Interactive ANSI terminal UI and pagination loop
│
├── data/
│   ├── subscriptions.json          # Active runtime JSON database
│   ├── subscriptions.csv           # Standardized active CSV file
│   ├── sample_subscriptions.json   # 36 realistic seed entries (with boundary/edge test cases)
│   └── sample_subscriptions.csv    # CSV equivalent seed dataset
│
├── exports/                        # Auto-generated reports and visual chart exports
│   ├── summary_report.md           # Formatted Markdown report
│   ├── audit_log.txt               # Plain-text chronological audit trail
│   ├── subscriptions_export.csv    # Standardized CSV export
│   ├── category_distribution.png   # Donut chart of spending by category
│   ├── top_expenses.png            # Bar chart of top monthly expenses
│   └── renewal_schedule.png        # Bar chart of upcoming renewal outflows
│
├── scripts/
│   └── generate_sample_data.py     # Reproducible seed data generator script
│
└── tests/
    ├── __init__.py
    ├── test_validation.py          # Unit tests for defensive sanitization & boundary checks
    ├── test_models_and_engine.py   # Unit tests for cost normalizations, KPIs & alerts
    ├── test_storage.py             # Unit tests for JSON/CSV persistence & corruption recovery
    └── test_exporters.py           # Unit tests for multi-format export & chart generation
```

---

## 🚀 Quickstart & Installation

### 1. Prerequisites
- Python 3.10 or higher.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```
*(Dependencies: `streamlit`, `matplotlib`, `pandas`, `pytest`)*

---

## 🖥️ Running the Application

### Option A: Modern Streamlit Web GUI (Recommended)
Launch the modern browser-based GUI dashboard:
```bash
streamlit run app.py
```
* **Dashboard Tab**: Real-time KPI metric cards (Monthly Burn Rate, Annual Projection, Active Subscriptions, Renewals Due $\le 7$ Days, Overdue Payments), budget progress bar, and visual spending charts.
* **Subscriptions Inventory Tab**: Multi-criteria search and filter by category, status, and sort orders with formatted columns.
* **Add / Edit Form**: Interactive forms with defensive validation error feedback.
* **Visual Analytics**: Interactive Matplotlib charts embedded directly into the page.
* **Alerts & Warnings**: Real-time monitoring of budget breaches and overdue accounts.
* **Bulk CSV Import**: Drag-and-drop legacy CSV files with real-time error reporting.
* **Export Reports**: Instant one-click downloads for Markdown, Audit TXT, and CSV.

---

### Option B: Interactive Terminal CLI
Run the menu-driven command prompt:
```bash
python main.py
```

#### Terminal Menu Options:
```
MAIN MENU — SELECT AN ACTION:
  1. View All Subscriptions (Paginated Table)
  2. Add New Subscription
  3. Search & Filter Records
  4. Edit an Existing Subscription
  5. Delete a Subscription
  6. Executive Summary & Spend Analytics
  7. Active Alerts & Anomaly Warnings
  8. Bulk Import from CSV
  9. Export Multi-Format Reports & Charts
  10. Reload Data / Seed Realistic Sample Dataset
  0. Exit
```

---

## 🧪 Running Automated Tests

Run the full automated test suite using `pytest`:
```bash
pytest -v
```

All 19 test cases verify:
- Defensive string sanitization and control-character filtering
- Name, cost, date (`YYYY-MM-DD` and leap years), frequency, and reminder days boundary validation
- Monthly and annual cost normalization formulas across all billing cycles
- Dynamic status derivation (`Active`, `Expiring Soon`, `Overdue`, `Paused`)
- CRUD operations, in-memory query, and multi-criteria filtering
- Financial executive summary aggregations
- Threshold warning indicators and monthly budget limit breach detection
- JSON and CSV persistence roundtrips
- Corrupted JSON auto-recovery (backs up corrupt file and reinitializes clean template)
- Bulk CSV import with valid row parsing and error log tracking
- Markdown, Audit log, and CSV exports alongside Matplotlib PNG generation

---

## 💡 Financial Normalization Formulas

| Billing Frequency | Normalized Monthly Cost | Normalized Annual Cost |
| :--- | :--- | :--- |
| **Weekly** | $\frac{\text{Cost} \times 52}{12}$ | $\text{Cost} \times 52$ |
| **Monthly** | $\text{Cost}$ | $\text{Cost} \times 12$ |
| **Quarterly** | $\frac{\text{Cost}}{3}$ | $\text{Cost} \times 4$ |
| **Yearly** | $\frac{\text{Cost}}{12}$ | $\text{Cost}$ |

---

## 👥 Hackathon Presentation Demo Flow

1. **Terminal Launch**: Launch `python main.py`. Showcase the branded welcome screen and 36 pre-loaded subscriptions (`Option 1`).
2. **Defensive Validation Demo**: Choose `Option 2` (Add New Subscription). Intentionally type invalid values (e.g. empty name, non-numeric price `$abc`, invalid date `2026-02-30`). Show how the input wrapper catches errors without crashing and guides the user to input valid data.
3. **Executive Summary & Warnings**: Select `Option 6` to view the aggregated burn rate and category breakdowns. Select `Option 7` and enter a test monthly budget (e.g. `$500`) to see the critical budget breach warning and overdue alerts.
4. **Multi-Format Export**: Select `Option 9` to export Markdown, Audit log, CSV, and Matplotlib charts to `exports/`.
5. **Modern Streamlit GUI**: Run `streamlit run app.py` to showcase the modern GUI dashboard, interactive filtering, real-time charts, bulk CSV ingestion, and one-click report downloads.
