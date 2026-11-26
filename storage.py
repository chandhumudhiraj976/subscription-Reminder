"""
Persistent storage management for Subscription Reminder.
Supports JSON and CSV persistence, schema validation, corruption auto-recovery,
and bulk CSV ingestion with detailed row-by-row error logging.
"""

import json
import csv
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

from src.models import Subscription, BillingFrequency, Category, SubscriptionStatus
from src.validation import validate_subscription_payload


DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_JSON_PATH = DEFAULT_DATA_DIR / "subscriptions.json"
DEFAULT_CSV_PATH = DEFAULT_DATA_DIR / "subscriptions.csv"

CSV_FIELDNAMES = [
    "id",
    "name",
    "cost",
    "currency",
    "frequency",
    "category",
    "renewal_date",
    "reminder_days",
    "auto_renew",
    "status",
    "notes",
    "created_at",
]


class StorageError(Exception):
    """Exception raised for storage persistence or formatting errors."""
    pass


class SubscriptionStorage:
    def __init__(self, json_path: Optional[Path] = None, csv_path: Optional[Path] = None):
        self.json_path = Path(json_path) if json_path else DEFAULT_JSON_PATH
        self.csv_path = Path(csv_path) if csv_path else DEFAULT_CSV_PATH
        self.ensure_storage_dir()

    def ensure_storage_dir(self):
        """Ensures that the directory for data files exists."""
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)

    def load_from_json(self) -> Tuple[List[Subscription], List[str]]:
        """
        Loads subscriptions from JSON file with defensive error recovery.
        Detects FileNotFoundError, JSONDecodeError, and malformed structures.
        Returns: (subscriptions_list, warning_logs)
        """
        warnings = []
        if not self.json_path.exists():
            # Automatically create a clean initial template
            self.save_to_json([])
            return [], ["Initial JSON data storage file created."]

        try:
            with open(self.json_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            # Corrupted file handling: preserve corrupt file as backup and recreate clean template
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.json_path.with_suffix(f".corrupted_{timestamp}.bak")
            try:
                shutil.copy2(self.json_path, backup_path)
                backup_msg = f"Corrupted file backed up to {backup_path.name}."
            except Exception as copy_err:
                backup_msg = f"Failed to backup corrupt file: {copy_err}"

            self.save_to_json([])
            msg = f"Corrupted JSON detected ({e}). {backup_msg} Reinitialized clean database."
            return [], [msg]

        if not isinstance(raw_data, list):
            # Not a list of records
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = self.json_path.with_suffix(f".invalid_structure_{timestamp}.bak")
            shutil.copy2(self.json_path, backup_path)
            self.save_to_json([])
            return [], [f"JSON root was not a list. Backed up to {backup_path.name} and reinitialized."]

        valid_subscriptions = []
        for index, item in enumerate(raw_data, start=1):
            if not isinstance(item, dict):
                warnings.append(f"Entry #{index} is not an object. Skipping.")
                continue

            is_valid, cleaned_data, errors = validate_subscription_payload(item)
            if is_valid:
                valid_subscriptions.append(Subscription.from_dict(cleaned_data))
            else:
                warnings.append(f"Entry #{index} ('{item.get('name', 'Unknown')}') had errors: {'; '.join(errors)}. Skipped.")

        return valid_subscriptions, warnings

    def save_to_json(self, subscriptions: List[Subscription]):
        """Persists subscriptions list to JSON atomically with indent formatting."""
        self.ensure_storage_dir()
        temp_path = self.json_path.with_suffix(".tmp")
        data = [sub.to_dict() for sub in subscriptions]

        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            temp_path.replace(self.json_path)
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            raise StorageError(f"Failed to persist subscriptions to JSON: {e}")

    def load_from_csv(self, custom_path: Optional[Path] = None) -> Tuple[List[Subscription], List[str]]:
        """
        Loads subscriptions from a standardized CSV file.
        Returns: (subscriptions_list, warning_logs)
        """
        path = Path(custom_path) if custom_path else self.csv_path
        warnings = []
        if not path.exists():
            return [], [f"CSV file not found at {path}."]

        subscriptions = []
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row_num, row in enumerate(reader, start=2):
                    is_valid, cleaned, errors = validate_subscription_payload(row)
                    if is_valid:
                        subscriptions.append(Subscription.from_dict(cleaned))
                    else:
                        warnings.append(f"Row {row_num} ('{row.get('name', 'Unknown')}'): {', '.join(errors)}")
        except Exception as e:
            warnings.append(f"Error reading CSV file {path}: {e}")

        return subscriptions, warnings

    def save_to_csv(self, subscriptions: List[Subscription], custom_path: Optional[Path] = None):
        """Exports subscriptions to a standardized CSV format."""
        path = Path(custom_path) if custom_path else self.csv_path
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES)
            writer.writeheader()
            for sub in subscriptions:
                writer.writerow(sub.to_dict())

    def bulk_import_csv(self, file_path_or_buffer, has_header: bool = True) -> Tuple[List[Subscription], List[str]]:
        """
        Ingests external/legacy CSV dataset with automatic header mapping and detailed row-by-row error logs.
        Works with file paths or opened text streams / StringIO.
        Returns: (imported_subscriptions, error_log)
        """
        error_logs = []
        imported: List[Subscription] = []

        # Read lines
        if isinstance(file_path_or_buffer, (str, Path)):
            with open(file_path_or_buffer, "r", encoding="utf-8-sig", errors="replace") as f:
                lines = f.readlines()
        else:
            lines = file_path_or_buffer.read().splitlines()

        if not lines:
            return [], ["Import file is completely empty."]

        reader = csv.reader(lines)
        rows = list(reader)
        if not rows:
            return [], ["No data found in CSV."]

        # Header normalization map
        header_map = {
            "name": ["name", "subscription", "subscription_name", "service", "service_name", "title", "description", "item"],
            "cost": ["cost", "price", "amount", "fee", "rate", "charge", "expected_cost"],
            "renewal_date": ["renewal_date", "renewal", "next_renewal", "next_billing", "due_date", "expiry_date", "date"],
            "frequency": ["frequency", "billing_frequency", "period", "cycle", "interval", "billing_cycle"],
            "category": ["category", "type", "tag", "group"],
            "currency": ["currency", "curr"],
            "reminder_days": ["reminder_days", "reminder", "alert_days", "notice_days"],
            "auto_renew": ["auto_renew", "autorenew", "recurring"],
            "status": ["status", "state"],
            "notes": ["notes", "note", "comment", "remarks"]
        }

        col_indices: Dict[str, int] = {}
        first_row = [c.strip().lower().replace(" ", "_") for c in rows[0]]

        # Map discovered headers
        for std_key, aliases in header_map.items():
            for idx, col_name in enumerate(first_row):
                if col_name in aliases or any(alias in col_name for alias in aliases):
                    col_indices[std_key] = idx
                    break

        # Check if first row is a header
        is_header = any(
            any(alias in col for alias in ["name", "price", "cost", "date", "service", "category"])
            for col in first_row
        )

        if is_header:
            data_rows = rows[1:]
            start_row = 2
        else:
            if "name" not in col_indices and len(rows[0]) >= 3:
                col_indices = {"name": 0, "cost": 1, "renewal_date": 2}
            data_rows = rows
            start_row = 1

        for row_idx, row in enumerate(data_rows, start=start_row):
            if not row or all(c.strip() == "" for c in row):
                continue  # skip blank lines

            raw_payload = {}
            for field_name, idx in col_indices.items():
                if idx < len(row):
                    raw_payload[field_name] = row[idx].strip()

            is_valid, cleaned, errors = validate_subscription_payload(raw_payload)
            if is_valid:
                imported.append(Subscription.from_dict(cleaned))
            else:
                entry_name = raw_payload.get("name", f"Row {row_idx}")
                error_logs.append(f"Row {row_idx} [{entry_name}]: {', '.join(errors)}")

        return imported, error_logs
