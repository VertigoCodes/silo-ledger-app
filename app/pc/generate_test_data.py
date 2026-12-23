#!/usr/bin/env python3
"""
Silo Ledger — Test Data Generator
Populates sync/ CSV files with realistic fake data for development & testing.

Run from project root:

    python app/pc/generate_test_data.py --generate
    python app/pc/generate_test_data.py --clear
    python app/pc/generate_test_data.py --generate --months 12
"""

import csv
import json
import random
import argparse
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from faker import Faker

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.shared.helpers import load_json, fmt

fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)

# ── Config ──────────────────────────────────────────────────────────────

SYNC_DIR = Path("sync")
TXN_HEADER = ["id", "date", "type", "category", "bucket", "amount", "tags", "note", "device", "created_at"]
PAY_HEADER = ["id", "date_received", "gross_amount", "savings_percent", "savings_amount", "transfer_status", "note", "device", "created_at"]
TAG_HEADER = ["id", "name", "category_hint", "created_at", "times_used"]

CATEGORIES = load_json(SYNC_DIR / "categories.json")["categories"]
CATS_BY_ID = {c["id"]: c for c in CATEGORIES}

# Tag pool: (name, category_hint, base_usage_weight)
TAG_POOL = [
    ("swiggy", "dining_delivery", 25),
    ("zomato", "dining_delivery", 18),
    ("blinkit", "groceries", 20),
    ("bigbasket", "groceries", 15),
    ("zudio", "shopping", 12),
    ("amazon", "shopping", 15),
    ("flipkart", "shopping", 10),
    ("uber", "activities", 8),
    ("ola", "activities", 6),
    ("netflix", "activities", 5),
    ("splitwise", "splitwise_settlement", 5),
    ("rent", "rent", 1),
    ("reimbursement", "money_sent_friends", 3),
    ("salary", "salary", 1),
    ("dinner", "dining_delivery", 10),
    ("lunch", "dining_delivery", 12),
    ("weekend", "activities", 8),
    ("grocery", "groceries", 8),
    ("impulse", "shopping", 6),
    ("necessity", "groceries", 5),
]

PRESET_NOTES = [
    "Treat myself",
    "Social obligation",
    "Impulse buy",
    "Necessity",
    "Reimbursement",
    "Forgot to log earlier",
    "Monthly bill",
    "Weekly ration",
    "Date night",
    "Grocery run",
]

DEVICES = ["phone", "pc"]

# Category → typical amount range (INR)
AMOUNT_RANGES = {
    "salary": (45000, 60000),
    "splitwise_settlement": (500, 3000),
    "parents_gift": (2000, 10000),
    "rent": (15000, 25000),
    "credit_card_bill": (3000, 15000),
    "groceries": (800, 4000),
    "dining_delivery": (250, 1200),
    "shopping": (500, 6000),
    "activities": (200, 2500),
    "money_sent_friends": (100, 2000),
    "pay_yourself_first": None,  # Calculated from salary
}


def month_bounds(config, year: int, month: int):
    start_day = int(config.get("month_start_day", 1))
    start = date(year, month, start_day)
    if month == 12:
        next_start = date(year + 1, 1, start_day)
    else:
        next_start = date(year, month + 1, start_day)
    return start, next_start


def random_date_in_month(year: int, month: int, config):
    start, end = month_bounds(config, year, month)
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta - 1))


def random_time():
    return f"T{random.randint(7, 23):02d}:{random.randint(0, 59):02d}:{random.randint(0, 59):02d}+05:30"


def pick_tags(category_id: str, used_tags: set) -> str:
    """Pick 1-3 tags, preferring ones matching the category hint."""
    matching = [t for t in TAG_POOL if t[1] == category_id]
    others = [t for t in TAG_POOL if t[1] != category_id]

    pool = matching + others
    weights = [t[2] for t in pool]
    chosen = random.choices(pool, weights=weights, k=random.randint(1, 3))
    tag_names = [t[0] for t in chosen]
    used_tags.update(tag_names)
    return ",".join(tag_names)


def generate_month_data(year: int, month: int, config, txn_counter: int, used_tags: set):
    """Generate transactions for a single month."""
    rows = []
    start, end = month_bounds(config, year, month)
    symbol = config.get("currency_symbol", "₹")
    default_savings_pct = int(config.get("default_savings_percent", 20))

    # Number of transactions this month (more expenses than income)
    n_expenses = random.randint(12, 25)
    n_income = random.randint(0, 2)

    # ── Expenses ──
    for _ in range(n_expenses):
        cat = random.choice([c for c in CATEGORIES if c["type"] == "expense"])
        cat_id = cat["id"]
        bucket = cat["bucket"]

        amt_range = AMOUNT_RANGES[cat_id]
        if amt_range:
            amount = round(random.uniform(*amt_range), 2)
        else:
            amount = 0

        txn_date = random_date_in_month(year, month, config)
        txn_id = f"txn_{txn_date.strftime('%Y%m%d')}_{txn_counter:03d}"
        txn_counter += 1

        tags = pick_tags(cat_id, used_tags)
        note = random.choice(PRESET_NOTES) if random.random() < 0.7 else fake.sentence(nb_words=4)
        device = random.choice(DEVICES)
        created_at = f"{txn_date.isoformat()}{random_time()}"

        rows.append({
            "id": txn_id,
            "date": txn_date.isoformat(),
            "type": "expense",
            "category": cat_id,
            "bucket": bucket,
            "amount": -amount,
            "tags": tags,
            "note": note,
            "device": device,
            "created_at": created_at,
        })

        # Pay Yourself First on payday (first week of month)
        if cat_id == "pay_yourself_first":
            pass  # handled in paychecks

    # ── Income ──
    if n_income > 0:
        cat = random.choice([c for c in CATEGORIES if c["type"] == "income"])
        cat_id = cat["id"]
        bucket = cat["bucket"]

        if cat_id == "salary":
            amount = round(random.uniform(*AMOUNT_RANGES["salary"]), 2)
        elif cat_id == "splitwise_settlement":
            amount = round(random.uniform(*AMOUNT_RANGES["splitwise_settlement"]), 2)
        elif cat_id == "parents_gift":
            amount = round(random.uniform(*AMOUNT_RANGES["parents_gift"]), 2)
        else:
            amount = round(random.uniform(1000, 5000), 2)

        txn_date = random_date_in_month(year, month, config)
        txn_id = f"txn_{txn_date.strftime('%Y%m%d')}_{txn_counter:03d}"
        txn_counter += 1

        tags = pick_tags(cat_id, used_tags)
        note = random.choice(PRESET_NOTES)
        device = random.choice(DEVICES)
        created_at = f"{txn_date.isoformat()}{random_time()}"

        rows.append({
            "id": txn_id,
            "date": txn_date.isoformat(),
            "type": "income",
            "category": cat_id,
            "bucket": bucket,
            "amount": amount,
            "tags": tags,
            "note": note,
            "device": device,
            "created_at": created_at,
        })

    return rows, txn_counter


def generate_paychecks(years_months: list, config, pay_counter: int, used_tags: set):
    """Generate paychecks for each month."""
    rows = []
    default_savings_pct = int(config.get("default_savings_percent", 20))

    for year, month in years_months:
        gross = round(random.uniform(45000, 60000), 2)
        savings_pct = default_savings_pct
        savings_amount = round(gross * savings_pct / 100, 2)

        # Payday: 1st to 5th of month
        pay_day = random.randint(1, 5)
        pay_date = date(year, month, pay_day)
        pay_id = f"py_{pay_date.strftime('%Y%m%d')}_{pay_counter:03d}"
        pay_counter += 1

        # Planned row
        rows.append({
            "id": pay_id,
            "date_received": pay_date.isoformat(),
            "gross_amount": gross,
            "savings_percent": savings_pct,
            "savings_amount": savings_amount,
            "transfer_status": "planned",
            "note": "Salary received",
            "device": "pc",
            "created_at": f"{pay_date.isoformat()}{random_time()}",
        })

        # Done row (next day)
        done_date = pay_date + timedelta(days=random.randint(1, 2))
        done_id = f"py_{done_date.strftime('%Y%m%d')}_{pay_counter:03d}"
        pay_counter += 1
        rows.append({
            "id": done_id,
            "date_received": done_date.isoformat(),
            "gross_amount": gross,
            "savings_percent": savings_pct,
            "savings_amount": savings_amount,
            "transfer_status": "done",
            "note": "Transfer completed",
            "device": "pc",
            "created_at": f"{done_date.isoformat()}{random_time()}",
        })

    return rows, pay_counter


def generate_tags(used_tags: set):
    """Generate tag master rows."""
    rows = []
    for i, (name, hint, weight) in enumerate(TAG_POOL, 1):
        if name not in used_tags:
            used_tags.add(name)
        times = random.randint(1, weight * 3)
        created = fake.date_time_between(start_date="-6m", end_date="now")
        rows.append({
            "id": f"tag_{i:03d}",
            "name": name,
            "category_hint": hint,
            "created_at": created.isoformat() + "+05:30",
            "times_used": times,
        })
    return rows


def clear_csv_files():
    """Reset all CSV files to header-only."""
    files = {
        "transactions.csv": TXN_HEADER,
        "paychecks.csv": PAY_HEADER,
        "tags.csv": TAG_HEADER,
    }
    for fname, header in files.items():
        path = SYNC_DIR / fname
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
    print("✅ Cleared all CSV files to header-only.")


def generate(months: int = 6):
    """Generate test data for the given number of months."""
    config = load_json(SYNC_DIR / "config.json")

    # Start from (months-1) months ago up to current month
    today = date.today()
    years_months = []
    for i in range(months - 1, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        years_months.append((y, m))

    clear_csv_files()

    txn_counter = 1
    pay_counter = 1
    used_tags = set()
    all_txns = []

    # Generate transactions month by month
    for year, month in years_months:
        rows, txn_counter = generate_month_data(year, month, config, txn_counter, used_tags)
        all_txns.extend(rows)

    # Sort by date
    all_txns.sort(key=lambda r: r["date"])

    # Write transactions
    with open(SYNC_DIR / "transactions.csv", "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TXN_HEADER, lineterminator="\n")
        for row in all_txns:
            writer.writerow(row)

    # Generate paychecks
    pay_rows, pay_counter = generate_paychecks(years_months, config, pay_counter, used_tags)
    pay_rows.sort(key=lambda r: r["date_received"])

    with open(SYNC_DIR / "paychecks.csv", "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=PAY_HEADER, lineterminator="\n")
        for row in pay_rows:
            writer.writerow(row)

    # Generate tags
    tag_rows = generate_tags(used_tags)
    tag_rows.sort(key=lambda r: r["name"])

    with open(SYNC_DIR / "tags.csv", "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=TAG_HEADER, lineterminator="\n")
        for row in tag_rows:
            writer.writerow(row)

    # Summary
    income = sum(r["amount"] for r in all_txns if r["amount"] > 0)
    expenses = sum(abs(r["amount"]) for r in all_txns if r["amount"] < 0)
    print(f"✅ Generated {len(all_txns)} transactions over {months} month(s)")
    print(f"   Income: ₹{income:,.2f} | Expenses: ₹{expenses:,.2f}")
    print(f"   Paychecks: {len(pay_rows)} rows ({len(years_months)} months × 2)")
    print(f"   Tags: {len(tag_rows)} unique tags")
    print(f"   Files: sync/transactions.csv, sync/paychecks.csv, sync/tags.csv")


def main():
    parser = argparse.ArgumentParser(description="Generate test data for Silo Ledger")
    parser.add_argument("--generate", action="store_true", help="Generate fake test data")
    parser.add_argument("--clear", action="store_true", help="Clear all CSV files to header-only")
    parser.add_argument("--months", type=int, default=6, help="Number of months to generate (default: 6)")
    args = parser.parse_args()

    if args.clear:
        clear_csv_files()
    elif args.generate:
        generate(args.months)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
