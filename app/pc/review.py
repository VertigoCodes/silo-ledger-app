#!/usr/bin/env python3
"""
Offline Hybrid Budget Tracker — PC Review Script
Reads synced CSV/JSON files and prints 50/30/20 gauges, envelope balances,
and tag/category filters.

Run from the project root (silo-ledger-app/):

    python app/pc/review.py
    python app/pc/review.py --month 2026-12
    python app/pc/review.py --tag swiggy
    python app/pc/review.py --category dining_delivery --envelopes
"""

import csv
import json
import argparse
import sys
from datetime import date, datetime
from pathlib import Path
from collections import defaultdict


def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_csv(path):
    rows = []
    if not path.exists():
        return rows
    with open(path, 'r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def month_bounds(config, target_month=None):
    """Return (start_date, end_date, month_label) for the current budget month."""
    today = date.today()
    if target_month:
        y, m = map(int, target_month.split('-'))
    else:
        y, m = today.year, today.month
    start_day = int(config.get('month_start_day', 1))

    # If today is before the month_start_day, we're still in the previous budget month
    if today.day < start_day:
        if m == 1:
            y -= 1
            m = 12
        else:
            m -= 1

    start = date(y, m, start_day)
    if m == 12:
        next_start = date(y + 1, 1, start_day)
    else:
        next_start = date(y, m + 1, start_day)
    return start, next_start, f"{y:04d}-{m:02d}"


def fmt(amount, symbol='₹'):
    return f"{symbol}{amount:,.2f}"


def main():
    parser = argparse.ArgumentParser(description='Budget Review')
    parser.add_argument('--sync-dir', default='sync', help='Path to sync folder')
    parser.add_argument('--month', help='Budget month YYYY-MM')
    parser.add_argument('--tag', help='Filter by tag')
    parser.add_argument('--category', help='Filter by category')
    parser.add_argument('--envelopes', action='store_true', help='Show envelope balances')
    parser.add_argument('--503020', action='store_true', help='Show 50/30/20 gauge')
    args = parser.parse_args()

    sync = Path(args.sync_dir)
    config = load_json(sync / 'config.json')
    categories = load_json(sync / 'categories.json')['categories']
    transactions = load_csv(sync / 'transactions.csv')
    paychecks = load_csv(sync / 'paychecks.csv')

    cat_map = {c['id']: c for c in categories}
    symbol = config.get('currency_symbol', '₹')

    start, end, month_label = month_bounds(config, args.month)

    # Filter transactions to current budget month
    month_txns = []
    for t in transactions:
        try:
            d = datetime.strptime(t['date'], '%Y-%m-%d').date()
        except Exception:
            continue
        if start <= d < end:
            month_txns.append(t)

    # Optional filters
    if args.tag:
        month_txns = [
            t for t in month_txns
            if args.tag in [x.strip() for x in (t.get('tags') or '').split(',') if x.strip()]
        ]
    if args.category:
        month_txns = [t for t in month_txns if t.get('category') == args.category]

    # Income and expenses for the month
    income = sum(float(t['amount']) for t in month_txns if float(t['amount']) > 0)
    expenses = [t for t in month_txns if float(t['amount']) < 0]
    total_spent = sum(abs(float(t['amount'])) for t in expenses)

    # Savings target / actuals from paychecks
    savings_target_pct = float(config.get('savings_target_pct', 20))
    needs_target_pct = float(config.get('needs_target_pct', 50))
    wants_target_pct = float(config.get('wants_target_pct', 30))

    savings_done = 0.0
    for p in paychecks:
        try:
            d = datetime.strptime(p['date_received'], '%Y-%m-%d').date()
        except Exception:
            continue
        if start <= d < end and p.get('transfer_status') == 'done':
            savings_done += float(p.get('savings_amount', 0))

    post_savings_income = income - savings_done

    # Bucket / category / tag breakdown
    bucket_spent = defaultdict(float)
    category_spent = defaultdict(float)
    tag_spent = defaultdict(float)

    for t in expenses:
        amt = abs(float(t['amount']))
        bucket = t.get('bucket', 'unknown')
        cat = t.get('category', 'unknown')
        bucket_spent[bucket] += amt
        category_spent[cat] += amt
        for tag in [x.strip() for x in (t.get('tags') or '').split(',') if x.strip()]:
            tag_spent[tag] += amt

    # Output
    print(f"\n=== Budget Review: {month_label} ===")
    print(f"Period: {start} to {end.strftime('%Y-%m-%d')}\n")

    print(f"Income:               {fmt(income, symbol)}")
    print(f"Savings transferred:  {fmt(savings_done, symbol)}")
    print(f"Post-savings pool:    {fmt(post_savings_income, symbol)}\n")

    # Default: show both envelopes and 50/30/20 unless a filter is active
    filter_active = args.tag or args.category
    show_envelopes = args.envelopes or not filter_active
    show_503020 = args.__dict__.get('503020', False) or not filter_active

    if show_envelopes:
        print("--- Envelope Caps ---")
        capped = [c for c in categories if c.get('envelope_capped')]
        if not capped:
            print("No envelope-capped categories configured.")
        for c in capped:
            cap = float(c.get('monthly_cap') or 0)
            spent = category_spent.get(c['id'], 0)
            remaining = cap - spent
            status = "OK" if remaining > 0 else "EXCEEDED"
            print(f"{c['name']:24} {fmt(spent, symbol):>12} / {fmt(cap, symbol):<12} remaining: {fmt(remaining, symbol)} [{status}]")
        print()

    if show_503020:
        print("--- 50 / 30 / 20 Gauge ---")
        buckets = [
            ('Needs', bucket_spent.get('needs', 0), needs_target_pct),
            ('Wants', bucket_spent.get('wants', 0), wants_target_pct),
            ('Savings', savings_done, savings_target_pct),
        ]
        for name, spent, target in buckets:
            pct = (spent / post_savings_income * 100) if post_savings_income else 0
            bar_len = 30
            filled = int(pct / 100 * bar_len)
            bar = '█' * filled + '░' * (bar_len - filled)
            flag = '✓' if pct <= target else '✗'
            print(f"{name:8} [{bar}] {pct:5.1f}% (target ≤{target}%) {flag}")
        print()

    if args.tag or args.category:
        print(f"--- Filtered Detail ({month_label}) ---")
        for t in sorted(month_txns, key=lambda x: x['date'], reverse=True):
            amt = float(t['amount'])
            sign = '+' if amt > 0 else '−'
            tags = t.get('tags') or ''
            note = t.get('note') or ''
            print(f"{t['date']} {sign}{fmt(abs(amt), symbol)} {t['category']:24} tags=[{tags}] note={note}")
        print()

    print(f"Total expenses:       {fmt(total_spent, symbol)}")
    print(f"Remaining pool:       {fmt(post_savings_income - total_spent, symbol)}\n")


if __name__ == '__main__':
    main()
