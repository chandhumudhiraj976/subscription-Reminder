"""
Defensive Input Validation and Sanitization Routines for Subscription Reminder.
Provides robust checks, boundary enforcement, and crash-resilient input wrappers.
"""

from datetime import datetime, date
import re
from typing import Any, Tuple, Optional, Callable
from src.models import BillingFrequency, Category, SubscriptionStatus


class ValidationError(Exception):
    """Custom exception raised when domain validation rules are violated."""
    pass


def sanitize_string(value: Any, max_len: int = 120) -> str:
    """Sanitizes text by stripping whitespace and non-printable control characters."""
    if value is None:
        return ""
    text = str(value).strip()
    # Remove control characters except standard whitespace
    text = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", text)
    return text[:max_len]


def validate_name(name: Any) -> Tuple[bool, str, str]:
    """
    Validates subscription name.
    Returns: (is_valid, sanitized_name, error_message)
    """
    sanitized = sanitize_string(name, max_len=80)
    if not sanitized:
        return False, "", "Subscription name cannot be empty or only whitespace."
    if len(sanitized) < 2:
        return False, sanitized, "Subscription name must be at least 2 characters long."
    return True, sanitized, ""


def validate_cost(cost: Any, min_val: float = 0.0, max_val: float = 1_000_000.0) -> Tuple[bool, float, str]:
    """
    Validates subscription cost amount.
    Returns: (is_valid, parsed_cost, error_message)
    """
    try:
        # Strip currency symbols if user typed '$14.99'
        if isinstance(cost, str):
            clean_str = cost.strip().replace("$", "").replace("€", "").replace("£", "").replace("₹", "").replace(",", "")
            val = float(clean_str)
        else:
            val = float(cost)
    except (ValueError, TypeError):
        return False, 0.0, f"Invalid cost '{cost}'. Must be a valid numeric amount."

    if val < min_val:
        return False, val, f"Cost cannot be negative (min: {min_val})."
    if val > max_val:
        return False, val, f"Cost exceeds maximum allowable threshold ({max_val:,.2f}). Check for accidental typos."

    return True, round(val, 2), ""


def validate_date(date_str: Any) -> Tuple[bool, str, str]:
    """
    Validates date string format (YYYY-MM-DD) and calendar validity.
    Returns: (is_valid, normalized_date_str, error_message)
    """
    if not date_str:
        return False, "", "Renewal date is required."

    s_date = str(date_str).strip()
    # Check general regex
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", s_date):
        return False, s_date, "Date must follow the format YYYY-MM-DD (e.g., 2026-12-31)."

    try:
        parsed = datetime.strptime(s_date, "%Y-%m-%d").date()
    except ValueError as e:
        return False, s_date, f"Invalid calendar date: {e}"

    # Year range guard
    if parsed.year < 2000 or parsed.year > 2100:
        return False, s_date, "Renewal year must be between 2000 and 2100."

    return True, parsed.strftime("%Y-%m-%d"), ""


def validate_frequency(freq: Any) -> Tuple[bool, str, str]:
    """
    Validates and normalizes billing frequency.
    Returns: (is_valid, normalized_frequency, error_message)
    """
    if not freq:
        return True, BillingFrequency.MONTHLY.value, ""

    s_freq = str(freq).strip().lower()
    for valid_enum in BillingFrequency:
        if s_freq == valid_enum.value.lower() or s_freq == valid_enum.name.lower():
            return True, valid_enum.value, ""

    valid_options = ", ".join(BillingFrequency.list_values())
    return False, "", f"Invalid frequency '{freq}'. Choose from: {valid_options}."


def validate_category(cat: Any) -> Tuple[bool, str, str]:
    """
    Validates and normalizes category.
    Returns: (is_valid, normalized_category, error_message)
    """
    if not cat:
        return True, Category.OTHER.value, ""

    s_cat = str(cat).strip().lower()
    for valid_enum in Category:
        if s_cat == valid_enum.value.lower() or s_cat == valid_enum.name.lower():
            return True, valid_enum.value, ""

    # Allow custom category fallback or assign to Other
    return True, Category.OTHER.value, ""


def validate_reminder_days(days: Any, min_days: int = 0, max_days: int = 365) -> Tuple[bool, int, str]:
    """
    Validates reminder threshold days before renewal.
    Returns: (is_valid, parsed_days, error_message)
    """
    try:
        val = int(days)
    except (ValueError, TypeError):
        return False, 7, f"Reminder days must be an integer, got '{days}'."

    if val < min_days or val > max_days:
        return False, val, f"Reminder days must be between {min_days} and {max_days} days."

    return True, val, ""


def validate_subscription_payload(payload: dict) -> Tuple[bool, dict, list[str]]:
    """
    Validates an entire subscription record dictionary (used for bulk imports and forms).
    Returns: (is_all_valid, cleaned_dict, list_of_error_strings)
    """
    errors = []
    cleaned = {}

    # Name
    ok, name, err = validate_name(payload.get("name"))
    if not ok:
        errors.append(err)
    cleaned["name"] = name

    # Cost
    ok, cost, err = validate_cost(payload.get("cost"))
    if not ok:
        errors.append(err)
    cleaned["cost"] = cost

    # Renewal Date
    ok, r_date, err = validate_date(payload.get("renewal_date"))
    if not ok:
        errors.append(err)
    cleaned["renewal_date"] = r_date

    # Frequency
    ok, freq, err = validate_frequency(payload.get("frequency", "Monthly"))
    if not ok:
        errors.append(err)
    cleaned["frequency"] = freq

    # Category
    ok, cat, err = validate_category(payload.get("category", "Other"))
    if not ok:
        errors.append(err)
    cleaned["category"] = cat

    # Reminder Days
    ok, r_days, err = validate_reminder_days(payload.get("reminder_days", 7))
    if not ok:
        errors.append(err)
    cleaned["reminder_days"] = r_days

    # Currency
    curr = sanitize_string(payload.get("currency", "USD"), max_len=10).upper() or "USD"
    cleaned["currency"] = curr

    # Auto renew
    raw_ar = payload.get("auto_renew", True)
    if isinstance(raw_ar, str):
        cleaned["auto_renew"] = raw_ar.strip().lower() in ("true", "1", "yes", "y", "t")
    else:
        cleaned["auto_renew"] = bool(raw_ar)

    # Status
    raw_status = sanitize_string(payload.get("status", SubscriptionStatus.ACTIVE.value))
    matched_status = next((s.value for s in SubscriptionStatus if s.value.lower() == raw_status.lower()), SubscriptionStatus.ACTIVE.value)
    cleaned["status"] = matched_status

    # Notes
    cleaned["notes"] = sanitize_string(payload.get("notes", ""), max_len=250)

    # Preserve ID / created_at if provided
    if payload.get("id"):
        cleaned["id"] = str(payload.get("id"))
    if payload.get("created_at"):
        cleaned["created_at"] = str(payload.get("created_at"))

    return (len(errors) == 0), cleaned, errors


def prompt_defensive_input(
    prompt_text: str,
    validator_func: Callable[[str], Tuple[bool, Any, str]],
    default_value: Optional[Any] = None
) -> Any:
    """
    Centralized terminal input wrapper that loops until valid user input is provided.
    Catches invalid characters, blank inputs, type casts, and displays helpful error hints.
    """
    default_hint = f" [{default_value}]" if default_value is not None else ""
    while True:
        try:
            raw_input = input(f"{prompt_text}{default_hint}: ").strip()
            if not raw_input and default_value is not None:
                # User pressed enter to accept default
                ok, parsed, err = validator_func(str(default_value))
                if ok:
                    return parsed

            ok, parsed, err = validator_func(raw_input)
            if ok:
                return parsed
            print(f"  \033[91m[!] Invalid Input:\033[0m {err}")
        except (KeyboardInterrupt, EOFError):
            print("\n  \033[93mOperation cancelled by user.\033[0m")
            raise
