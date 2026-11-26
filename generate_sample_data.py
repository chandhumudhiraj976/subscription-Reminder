"""
Generates realistic sample datasets (35+ entries) for Subscription Reminder.
Includes standard active entries, imminent renewals, overdue items, edge frequencies,
boundary costs, and diverse categories.
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
from src.models import Subscription, Category, BillingFrequency, SubscriptionStatus
from src.storage import SubscriptionStorage

SAMPLES = [
    # Entertainment
    {"name": "Netflix 4K Ultra", "cost": 22.99, "renewal_date": "2026-11-25", "frequency": "Monthly", "category": "Entertainment", "auto_renew": True, "notes": "Family streaming plan"},
    {"name": "Spotify Premium Family", "cost": 16.99, "renewal_date": "2026-11-28", "frequency": "Monthly", "category": "Entertainment", "auto_renew": True, "notes": "6 member music plan"},
    {"name": "Disney+ Bundle (Hulu/ESPN)", "cost": 24.99, "renewal_date": "2026-12-02", "frequency": "Monthly", "category": "Entertainment", "auto_renew": True, "notes": "Ad-free trio"},
    {"name": "HBO Max Annual", "cost": 149.99, "renewal_date": "2027-04-15", "frequency": "Yearly", "category": "Entertainment", "auto_renew": True, "notes": "Billed annually with 16% discount"},
    {"name": "YouTube Premium Student", "cost": 7.99, "renewal_date": "2026-11-20", "frequency": "Monthly", "category": "Entertainment", "auto_renew": True, "notes": "Overdue payment retry required"},
    {"name": "PlayStation Plus Extra", "cost": 39.99, "renewal_date": "2027-01-10", "frequency": "Quarterly", "category": "Entertainment", "auto_renew": True, "notes": "Quarterly gaming catalog"},
    {"name": "Crunchyroll Mega Fan", "cost": 9.99, "renewal_date": "2026-12-14", "frequency": "Monthly", "category": "Entertainment", "auto_renew": True, "notes": "Anime streaming"},
    {"name": "Nintendo Switch Online", "cost": 19.99, "renewal_date": "2027-08-20", "frequency": "Yearly", "category": "Entertainment", "auto_renew": True, "notes": "Individual annual plan"},

    # Software & Cloud
    {"name": "GitHub Copilot Individual", "cost": 10.00, "renewal_date": "2026-11-24", "frequency": "Monthly", "category": "Software & Cloud", "auto_renew": True, "notes": "AI code assistant (due tomorrow)"},
    {"name": "OpenAI ChatGPT Plus", "cost": 20.00, "renewal_date": "2026-12-01", "frequency": "Monthly", "category": "Software & Cloud", "auto_renew": True, "notes": "GPT-4 and advanced reasoning"},
    {"name": "Claude Pro Subscription", "cost": 20.00, "renewal_date": "2026-12-05", "frequency": "Monthly", "category": "Software & Cloud", "auto_renew": True, "notes": "Anthropic AI subscription"},
    {"name": "AWS Production Tier", "cost": 249.50, "renewal_date": "2026-11-30", "frequency": "Monthly", "category": "Software & Cloud", "auto_renew": True, "notes": "EC2 and RDS cloud hosting"},
    {"name": "Adobe Creative Cloud All Apps", "cost": 59.99, "renewal_date": "2026-12-18", "frequency": "Monthly", "category": "Software & Cloud", "auto_renew": True, "notes": "Design and editing suite"},
    {"name": "JetBrains All Products Pack", "cost": 289.00, "renewal_date": "2027-02-28", "frequency": "Yearly", "category": "Software & Cloud", "auto_renew": True, "notes": "Annual IDE development license"},
    {"name": "Google One 2TB Cloud Storage", "cost": 99.99, "renewal_date": "2027-06-15", "frequency": "Yearly", "category": "Software & Cloud", "auto_renew": True, "notes": "Google Drive and Photos backup"},
    {"name": "1Password Family Vault", "cost": 59.88, "renewal_date": "2027-05-10", "frequency": "Yearly", "category": "Software & Cloud", "auto_renew": True, "notes": "Secure credential manager"},
    {"name": "Notion Plus & AI Add-on", "cost": 18.00, "renewal_date": "2026-12-09", "frequency": "Monthly", "category": "Software & Cloud", "auto_renew": True, "notes": "Workspace and documentation"},
    {"name": "NordVPN 2-Year Plan", "cost": 89.00, "renewal_date": "2026-11-15", "frequency": "Yearly", "category": "Software & Cloud", "auto_renew": False, "notes": "Expired 8 days ago - manual renewal needed"},

    # Utilities & Telecom
    {"name": "Home Fiber Broadband (1 Gbps)", "cost": 75.00, "renewal_date": "2026-12-01", "frequency": "Monthly", "category": "Utilities", "auto_renew": True, "notes": "ISP monthly billing"},
    {"name": "Mobile Unlimited 5G Plan", "cost": 45.00, "renewal_date": "2026-12-10", "frequency": "Monthly", "category": "Utilities", "auto_renew": True, "notes": "Cellular phone contract"},
    {"name": "iCloud+ 50GB Storage", "cost": 0.99, "renewal_date": "2026-12-12", "frequency": "Monthly", "category": "Utilities", "auto_renew": True, "notes": "Micro-spend boundary test"},
    {"name": "Electricity Budget Billing", "cost": 120.00, "renewal_date": "2026-11-27", "frequency": "Monthly", "category": "Utilities", "auto_renew": True, "notes": "Fixed utility installment"},

    # Health & Fitness
    {"name": "Equinox Elite Gym Pass", "cost": 180.00, "renewal_date": "2026-12-01", "frequency": "Monthly", "category": "Health & Fitness", "auto_renew": True, "notes": "High cost fitness club"},
    {"name": "Strava Premium Athlete", "cost": 79.99, "renewal_date": "2027-09-01", "frequency": "Yearly", "category": "Health & Fitness", "auto_renew": True, "notes": "Cycling and running GPS analytics"},
    {"name": "Headspace Mindfulness App", "cost": 69.99, "renewal_date": "2026-11-18", "frequency": "Yearly", "category": "Health & Fitness", "auto_renew": False, "notes": "Overdue - auto-renew turned off"},
    {"name": "MyFitnessPal Premium", "cost": 19.99, "renewal_date": "2026-12-22", "frequency": "Monthly", "category": "Health & Fitness", "auto_renew": True, "notes": "Nutrition and macro tracking"},
    {"name": "Weekly Personal Training Session", "cost": 65.00, "renewal_date": "2026-11-26", "frequency": "Weekly", "category": "Health & Fitness", "auto_renew": True, "notes": "Weekly coaching check-in"},

    # Work & Education
    {"name": "Harvard Business Review Digital", "cost": 12.00, "renewal_date": "2026-12-15", "frequency": "Monthly", "category": "Work & Education", "auto_renew": True, "notes": "Monthly business journal"},
    {"name": "Coursera Plus Annual", "cost": 399.00, "renewal_date": "2027-03-01", "frequency": "Yearly", "category": "Work & Education", "auto_renew": True, "notes": "Unlimited professional certificates"},
    {"name": "Duolingo Super Family", "cost": 119.99, "renewal_date": "2027-07-22", "frequency": "Yearly", "category": "Work & Education", "auto_renew": True, "notes": "Language learning subscription"},
    {"name": "Medium Membership", "cost": 5.00, "renewal_date": "2026-12-04", "frequency": "Monthly", "category": "Work & Education", "auto_renew": True, "notes": "Tech and engineering articles"},

    # Personal & Lifestyle
    {"name": "HelloFresh Family Meal Box", "cost": 69.50, "renewal_date": "2026-11-29", "frequency": "Weekly", "category": "Personal & Lifestyle", "auto_renew": True, "notes": "Weekly dinner ingredient delivery"},
    {"name": "Blue Bottle Specialty Coffee Club", "cost": 22.00, "renewal_date": "2026-12-08", "frequency": "Monthly", "category": "Personal & Lifestyle", "auto_renew": True, "notes": "Artisan coffee beans"},
    {"name": "Audible Premium Plus", "cost": 14.95, "renewal_date": "2026-12-11", "frequency": "Monthly", "category": "Personal & Lifestyle", "auto_renew": True, "notes": "Audiobook credit per month"},
    {"name": "The New York Times All Access", "cost": 4.00, "renewal_date": "2026-12-03", "frequency": "Monthly", "category": "Personal & Lifestyle", "auto_renew": True, "notes": "Promotional rate news access"},
    {"name": "MasterClass Annual Pass", "cost": 120.00, "renewal_date": "2027-01-20", "frequency": "Yearly", "category": "Personal & Lifestyle", "auto_renew": False, "notes": "Annual subscription - paused status", "status": "Paused"}
]


def generate():
    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    subs = [Subscription.from_dict(item) for item in SAMPLES]

    storage = SubscriptionStorage(
        json_path=data_dir / "sample_subscriptions.json",
        csv_path=data_dir / "sample_subscriptions.csv"
    )

    # Save to sample files
    storage.save_to_json(subs)
    storage.save_to_csv(subs)

    # Also seed active working database
    active_storage = SubscriptionStorage(
        json_path=data_dir / "subscriptions.json",
        csv_path=data_dir / "subscriptions.csv"
    )
    active_storage.save_to_json(subs)
    active_storage.save_to_csv(subs)

    print(f"Successfully generated {len(subs)} sample subscriptions in {data_dir}")


if __name__ == "__main__":
    generate()
