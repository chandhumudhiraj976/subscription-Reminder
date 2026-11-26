"""
Main Entry Point for Subscription Reminder Terminal Application.
Usage:
    python main.py
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cli import SubscriptionCLI


def main():
    cli = SubscriptionCLI()
    cli.run()


if __name__ == "__main__":
    main()
