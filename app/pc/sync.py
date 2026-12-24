#!/usr/bin/env python3
"""
Silo Ledger — PC Sync Script
Fetches pending transactions from MongoDB staging, appends to local CSV ledger,
runs 50/30/20 + envelope calculations, and exports monthly snapshot to backups/.

Run from project root:

    python app/pc/sync.py
    python app/pc/sync.py --export both
    python app/pc/sync.py --close-month

Environment variables:
  MONGODB_URI  — MongoDB Atlas connection string
  DB_NAME      — Database name (default: silo_ledger)
"""

import csv
import json
import argparse
import sys
import os
from datetime import date, datetime
from pathlib import Path
from collections import defaultdict

try:
    from pymongo import MongoClient
except ImportError:
    print("ERROR: pymongo not installed. Run: pip install -r requirements.txt")
    sys.exit(1)

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_csv(path):
    rows = []
    if not Path(path).exists():
        return rows
    with open(path, 'r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def append_csv_rows(path, rows, fieldnames):
    """Append multiple rows to a CSV file. Writes header if file is empty/new."""
    path = Path(path)
    write_header = not path.exists() or path.stat().st_size == 0
    with open(path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        if write_header:
            writer.writeheader()
        for row in rows:
            filtered = {k: v for k, v in row.items() if k in fieldnames}
            writer.writerow(filtered)


def fmt(amount, symbol='₹'):
    return f"{symbol}{amount:,.2f}"


def month_bounds(config, target_month=None):
    today = date.today()
    if target_month:
        y, m = map(int, target_month.split('-'))
    else:
        y, m = today.year, today.month
    start_day = int(config.get('month_start_day', 1))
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


def validate_transaction(row, categories_by_id):
    required = ['id', 'date', 'type', 'category', 'bucket', 'amount', 'tags', 'note', 'device', 'created_at']
    for field in required:
        if field not in row or row[field] is None:
            return False, f"Missing required field: {field}"
    try:
        datetime.strptime(row['date'], '%Y-%m-%d')
    except Exception:
        return False, f"Invalid date: {row['date']}"
    if row['type'] not in ('income', 'expense'):
        return False, f"Invalid type: {row['type']}"
    cat_id = row['category']
    if cat_id not in categories_by_id:
        return False, f"Unknown category: {cat_id}"
    cat = categories_by_id[cat_id]
    if row['bucket'] != cat['bucket']:
        return False, f"Bucket '{row['bucket']}' != category bucket '{cat['bucket']}'"
    try:
        amt = float(row['amount'])
    except Exception:
        return False, f"Invalid amount: {row['amount']}"
    if row['type'] == 'income' and amt < 0:
        return False, "Income amount must be positive"
    if row['type'] == 'expense' and amt > 0:
        return False, "Expense amount must be negative"
    if row['device'] not in ('phone', 'pc'):
        return False, f"Invalid device: {row['device']}"
    return True, None


def fetch_pending(mongo_uri, db_name):
    client = MongoClient(mongo_uri)
    db = client[db_name]
    collection = db['pending_transactions']
    docs = list(collection.find({'synced': False}, {'_id': 0}))
    client.close()
    return docs


def mark_synced(mongo_uri, db_name, ids):
    if not ids:
        return
    client = MongoClient(mongo_uri)
    db = client[db_name]
    collection = db['pending_transactions']
    collection.update_many(
        {'id': {'$in': ids}},
        {'$set': {'synced': True}},
    )
    client.close()


def export_csv_backup(backups_dir, month_label, transactions, income, savings_done, total_spent, post_savings):
    backups_dir = Path(backups_dir)
    backups_dir.mkdir(parents=True, exist_ok=True)
    filename = backups_dir / f"snapshot_{month_label}.csv"
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['Month', month_label])
        writer.writerow(['Income', f"{income:.2f}"])
        writer.writerow(['Savings Transferred', f"{savings_done:.2f}"])
        writer.writerow(['Post-Savings Pool', f"{post_savings:.2f}"])
        writer.writerow(['Total Expenses', f"{total_spent:.2f}"])
        writer.writerow(['Remaining Pool', f"{post_savings - total_spent:.2f}"])
        writer.writerow([])
        writer.writerow(['Date', 'Type', 'Category', 'Bucket', 'Amount', 'Tags', 'Note', 'Device'])
        for t in sorted(transactions, key=lambda x: x['date']):
            writer.writerow([
                t.get('date', ''),
                t.get('type', ''),
                t.get('category', ''),
                t.get('bucket', ''),
                t.get('amount', ''),
                t.get('tags', ''),
                t.get('note', ''),
                t.get('device', ''),
            ])
    return filename


def export_pdf_backup(backups_dir, month_label, config, categories, transactions,
                      income, savings_done, total_spent, post_savings,
                      bucket_spent, category_spent, envelope_status):
    if not HAS_REPORTLAB:
        return None
    backups_dir = Path(backups_dir)
    backups_dir.mkdir(parents=True, exist_ok=True)
    filename = backups_dir / f"snapshot_{month_label}.pdf"

    symbol = config.get('currency_symbol', '₹')
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(filename), pagesize=letter)
    story = []

    story.append(Paragraph(f"Silo Ledger — Monthly Snapshot: {month_label}", styles['Title']))
    story.append(Spacer(1, 12))

    summary_data = [
        ['Metric', 'Amount'],
        ['Income', fmt(income, symbol)],
        ['Savings Transferred', fmt(savings_done, symbol)],
        ['Post-Savings Pool', fmt(post_savings, symbol)],
        ['Total Expenses', fmt(total_spent, symbol)],
        ['Remaining Pool', fmt(post_savings - total_spent, symbol)],
    ]
    summary_table = Table(summary_data, colWidths=[200, 100])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 16))

    # Envelope status
    story.append(Paragraph("Envelope Caps", styles['Heading2']))
    env_data = [['Category', 'Spent', 'Cap', 'Remaining', 'Status']]
    for c in envelope_status:
        env_data.append([
            c['name'],
            fmt(c['spent'], symbol),
            fmt(c['cap'], symbol),
            fmt(c['remaining'], symbol),
            c['status'],
        ])
    env_table = Table(env_data, colWidths=[130, 70, 70, 70, 60])
    env_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(env_table)
    story.append(Spacer(1, 16))

    # Recent transactions
    story.append(Paragraph("Recent Transactions", styles['Heading2']))
    txn_data = [['Date', 'Type', 'Category', 'Amount', 'Tags']]
    for t in sorted(transactions, key=lambda x: x['date'], reverse=True)[:20]:
        txn_data.append([
            t.get('date', ''),
            t.get('type', ''),
            t.get('category', ''),
            fmt(abs(float(t.get('amount', 0))), symbol),
            t.get('tags', ''),
        ])
    txn_table = Table(txn_data, colWidths=[70, 60, 120, 80, 100], repeatRows=1)
    txn_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(txn_table)

    doc.build(story)
    return filename


def main():
    parser = argparse.ArgumentParser(description='Silo Ledger — Sync from MongoDB staging to CSV')
    parser.add_argument('--sync-dir', default='sync', help='Path to sync folder')
    parser.add_argument('--backups-dir', default='backups', help='Path to backups folder')
    parser.add_argument('--month', help='Budget month YYYY-MM')
    parser.add_argument('--export', choices=['none', 'csv', 'pdf', 'both'], default='none', help='Export format (default: none)')
    parser.add_argument('--close-month', action='store_true', help='Print monthly close report')
    args = parser.parse_args()

    sync = Path(args.sync_dir)
    backups = Path(args.backups_dir)

    config = load_json(sync / 'config.json')
    categories_data = load_json(sync / 'categories.json')
    categories = categories_data['categories']
    categories_by_id = {c['id']: c for c in categories}
    symbol = config.get('currency_symbol', '₹')

    mongo_uri = os.environ.get('MONGODB_URI')
    if not mongo_uri:
        print("ERROR: MONGODB_URI environment variable not set.")
        print("Set it and try again: $env:MONGODB_URI='mongodb+srv://...'")
        sys.exit(1)
    db_name = os.environ.get('DB_NAME', 'silo_ledger')

    # 1. Fetch pending transactions from MongoDB staging
    print("Fetching pending transactions from MongoDB staging...")
    pending = fetch_pending(mongo_uri, db_name)
    print(f"  Found {len(pending)} pending transaction(s).")

    if not pending:
        print("  Nothing to sync. Exiting.")
        return

    # 2. Validate and append to local CSV
    txn_fieldnames = ['id', 'date', 'type', 'category', 'bucket', 'amount', 'tags', 'note', 'device', 'created_at']
    valid_rows = []
    errors = []
    synced_ids = []

    for doc in pending:
        # Normalize tags: MongoDB stores as list, CSV needs comma-separated string
        row_for_csv = dict(doc)
        if isinstance(row_for_csv.get('tags'), list):
            row_for_csv['tags'] = ','.join(row_for_csv['tags'])
        ok, err = validate_transaction(row_for_csv, categories_by_id)
        if ok:
            valid_rows.append(row_for_csv)
            synced_ids.append(doc['id'])
        else:
            errors.append(f"  SKIP {doc.get('id', '?')}: {err}")

    if errors:
        print("  Validation errors:")
        for e in errors:
            print(e)

    if valid_rows:
        append_csv_rows(sync / 'transactions.csv', valid_rows, txn_fieldnames)
        print(f"  Appended {len(valid_rows)} row(s) to sync/transactions.csv")

    # Mark synced in MongoDB
    mark_synced(mongo_uri, db_name, synced_ids)
    print(f"  Marked {len(synced_ids)} transaction(s) as synced in MongoDB.")

    # 3. Run calculations for current month
    transactions = load_csv(sync / 'transactions.csv')
    paychecks = load_csv(sync / 'paychecks.csv')

    start, end, month_label = month_bounds(config, args.month)
    month_txns = []
    for t in transactions:
        try:
            d = datetime.strptime(t['date'], '%Y-%m-%d').date()
        except Exception:
            continue
        if start <= d < end:
            month_txns.append(t)

    income = sum(float(t['amount']) for t in month_txns if float(t['amount']) > 0)
    expenses = [t for t in month_txns if float(t['amount']) < 0]
    total_spent = sum(abs(float(t['amount'])) for t in expenses)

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

    bucket_spent = defaultdict(float)
    category_spent = defaultdict(float)
    for t in expenses:
        amt = abs(float(t['amount']))
        bucket_spent[t.get('bucket', 'unknown')] += amt
        category_spent[t.get('category', 'unknown')] += amt

    # Envelope status
    envelope_status = []
    capped = [c for c in categories if c.get('envelope_capped')]
    for c in capped:
        cap = float(c.get('monthly_cap') or 0)
        spent = category_spent.get(c['id'], 0)
        remaining = cap - spent
        status = "OK" if remaining > 0 else "EXCEEDED"
        envelope_status.append({
            'name': c['name'],
            'spent': spent,
            'cap': cap,
            'remaining': remaining,
            'status': status,
        })

    # 4. Print summary
    print(f"\n=== Budget Review: {month_label} ===")
    print(f"Period: {start} to {end.strftime('%Y-%m-%d')}\n")
    print(f"Income:               {fmt(income, symbol)}")
    print(f"Savings transferred:  {fmt(savings_done, symbol)}")
    print(f"Post-savings pool:    {fmt(post_savings_income, symbol)}\n")

    print("--- Envelope Caps ---")
    if not capped:
        print("  No envelope-capped categories configured.")
    for c in envelope_status:
        print(f"  {c['name']:24} {fmt(c['spent'], symbol):>12} / {fmt(c['cap'], symbol):<12} remaining: {fmt(c['remaining'], symbol)} [{c['status']}]")
    print()

    print("--- 50 / 30 / 20 Gauge ---")
    buckets = [
        ('Needs', bucket_spent.get('needs', 0), needs_target_pct),
        ('Wants', bucket_spent.get('wants', 0), wants_target_pct),
        ('Savings', savings_done, savings_target_pct),
    ]
    for name, spent, target in buckets:
        pct = (spent / post_savings_income * 100) if post_savings_income else 0
        flag = '✓' if pct <= target else '✗'
        print(f"  {name:8} {pct:5.1f}% (target ≤{target}%) {flag}")
    print()

    print(f"Total expenses:       {fmt(total_spent, symbol)}")
    print(f"Remaining pool:       {fmt(post_savings_income - total_spent, symbol)}\n")

    # 5. Export backups (only if --export is specified)
    if args.export in ('csv', 'both'):
        csv_file = export_csv_backup(backups, month_label, month_txns, income, savings_done, total_spent, post_savings_income)
        print(f"Exported CSV backup: {csv_file}")
    if args.export in ('pdf', 'both'):
        if HAS_REPORTLAB:
            pdf_file = export_pdf_backup(backups, month_label, config, categories, month_txns,
                                         income, savings_done, total_spent, post_savings_income,
                                         bucket_spent, category_spent, envelope_status)
            print(f"Exported PDF backup: {pdf_file}")
        else:
            print("PDF export skipped: reportlab not installed. Run: pip install reportlab")
    if args.export == 'none':
        print("Backup export skipped (use --export csv|pdf|both to enable)")

    if args.close_month:
        print("\n=== Monthly Close ===")
        print(f"Month: {month_label}")
        print(f"Savings rate: {(savings_done / income * 100) if income else 0:.1f}%")
        print(f"Spending rate: {(total_spent / post_savings_income * 100) if post_savings_income else 0:.1f}% of post-savings pool")
        exceeded = [c for c in envelope_status if c['status'] == 'EXCEEDED']
        if exceeded:
            print("Envelope breaches:")
            for c in exceeded:
                print(f"  - {c['name']}: {fmt(c['spent'], symbol)} / {fmt(c['cap'], symbol)}")
        else:
            print("No envelope breaches.")


if __name__ == '__main__':
    main()
