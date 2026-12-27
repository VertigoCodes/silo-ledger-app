"""
Offline Hybrid Budget Tracker — Shared Helpers

Optional shared CSV/JSON parsing and validation helpers used by PC-side scripts
(app/pc/review.py and any future PC tools). The phone app (app/phone/index.html)
is a self-contained HTML file and does not import this module, but the helpers
here mirror the same logic so phone and PC stay consistent.

Functions:
- load_json / load_csv / append_csv_row
- format_csv_row / escape_csv_field / parse_csv_row
- generate_txn_id / generate_paycheck_id
- validate_transaction_row / validate_paycheck_row
- month_bounds
- fmt / aggregate_by_bucket / aggregate_by_category / aggregate_by_tag
"""

import csv
import json
from datetime import date, datetime
from pathlib import Path
from collections import defaultdict


def load_json(path):
    """Load a JSON file and return the parsed object."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_csv(path):
    """Load a CSV file and return a list of dict rows. Returns [] if file missing."""
    rows = []
    if not Path(path).exists():
        return rows
    with open(path, 'r', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def append_csv_row(path, row_dict, fieldnames):
    """
    Append a single row to a CSV file. Writes the header if the file is empty/new.
    row_dict: dict mapping fieldname -> value
    fieldnames: ordered list of column names
    """
    path = Path(path)
    write_header = not path.exists() or path.stat().st_size == 0
    with open(path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        if write_header:
            writer.writeheader()
        writer.writerow(row_dict)


def append_csv_rows(path, rows, fieldnames):
    """
    Append multiple rows to a CSV file. Writes the header if the file is empty/new.
    rows: list of dicts mapping fieldname -> value
    fieldnames: ordered list of column names
    """
    path = Path(path)
    write_header = not path.exists() or path.stat().st_size == 0
    with open(path, 'a', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        if write_header:
            writer.writeheader()
        for row in rows:
            filtered = {k: v for k, v in row.items() if k in fieldnames}
            writer.writerow(filtered)


def escape_csv_field(val):
    """Escape a value for CSV: wrap in quotes if it contains comma, quote, newline."""
    s = str(val) if val is not None else ''
    if s is None:
        s = ''
    if ',' in s or '"' in s or '\n' in s or '\r' in s:
        return '"' + s.replace('"', '""') + '"'
    return s


def format_csv_row(values, fieldnames=None):
    """
    Format a list or dict of values into a CSV line string.
    If fieldnames is provided, values should be a dict.
    """
    if fieldnames is not None:
        ordered = [values.get(fn, '') for fn in fieldnames]
    else:
        ordered = list(values)
    return ','.join(escape_csv_field(v) for v in ordered)


def parse_csv_line(line):
    """
    Parse a single CSV line into a list of fields using Python's csv reader.
    Handles quoted fields with embedded commas.
    """
    reader = csv.reader([line])
    return next(reader)


def generate_txn_id(date_str):
    """
    Generate a transaction id: txn_YYYYMMDD_NNN
    Uses last 4 digits of timestamp for within-day uniqueness.
    """
    day = date_str.replace('-', '')
    suffix = str(datetime.now().timestamp()).replace('.', '')[-4:].zfill(4)
    return f"txn_{day}_{suffix}"


def generate_paycheck_id(date_str):
    """Generate a paycheck id: py_YYYYMMDD_NNN"""
    day = date_str.replace('-', '')
    suffix = str(datetime.now().timestamp()).replace('.', '')[-4:].zfill(4)
    return f"py_{day}_{suffix}"


def validate_transaction_row(row, categories_by_id):
    """
    Validate a transaction row dict against the categories master.
    Returns (is_valid, error_message).
    """
    required = ['id', 'date', 'type', 'category', 'bucket', 'amount', 'tags', 'note', 'device', 'created_at']
    for field in required:
        if field not in row or row[field] is None:
            return False, f"Missing required field: {field}"

    # Validate date format
    try:
        datetime.strptime(row['date'], '%Y-%m-%d')
    except Exception:
        return False, f"Invalid date format: {row['date']} (expected YYYY-MM-DD)"

    # Validate type
    if row['type'] not in ('income', 'expense'):
        return False, f"Invalid type: {row['type']} (expected 'income' or 'expense')"

    # Validate category exists
    cat_id = row['category']
    if cat_id not in categories_by_id:
        return False, f"Unknown category id: {cat_id}"

    cat = categories_by_id[cat_id]

    # Validate bucket matches category bucket
    if row['bucket'] != cat['bucket']:
        return False, f"Bucket '{row['bucket']}' does not match category bucket '{cat['bucket']}'"

    # Validate amount is numeric
    try:
        amt = float(row['amount'])
    except Exception:
        return False, f"Invalid amount: {row['amount']}"

    # Sign check: income positive, expense negative
    if row['type'] == 'income' and amt < 0:
        return False, "Income amount must be positive"
    if row['type'] == 'expense' and amt > 0:
        return False, "Expense amount must be negative"

    # Validate device
    if row['device'] not in ('phone', 'pc'):
        return False, f"Invalid device: {row['device']}"

    return True, None


# Alias for backward compatibility with imports
validate_transaction = validate_transaction_row


def validate_paycheck_row(row):
    """Validate a paycheck row dict. Returns (is_valid, error_message)."""
    required = ['id', 'date_received', 'gross_amount', 'savings_percent',
                'savings_amount', 'transfer_status', 'note', 'device', 'created_at']
    for field in required:
        if field not in row or row[field] is None:
            return False, f"Missing required field: {field}"

    try:
        datetime.strptime(row['date_received'], '%Y-%m-%d')
    except Exception:
        return False, f"Invalid date_received: {row['date_received']}"

    try:
        gross = float(row['gross_amount'])
        pct = float(row['savings_percent'])
        sav = float(row['savings_amount'])
    except Exception:
        return False, "gross_amount, savings_percent, and savings_amount must be numeric"

    if gross <= 0:
        return False, "gross_amount must be positive"
    if not (0 <= pct <= 100):
        return False, "savings_percent must be between 0 and 100"
    if sav < 0:
        return False, "savings_amount must not be negative"

    if row['transfer_status'] not in ('planned', 'done'):
        return False, f"Invalid transfer_status: {row['transfer_status']}"

    if row['device'] not in ('phone', 'pc'):
        return False, f"Invalid device: {row['device']}"

    return True, None


def month_bounds(config, target_month=None):
    """
    Return (start_date, end_date, month_label) for the current budget month.
    Respects config['month_start_day'].
    If today is before the start day, returns the previous budget month.
    """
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


def filter_month_transactions(transactions, start, end):
    """Return transactions whose date falls within [start, end)."""
    result = []
    for t in transactions:
        try:
            d = datetime.strptime(t['date'], '%Y-%m-%d').date()
        except Exception:
            continue
        if start <= d < end:
            result.append(t)
    return result


def fmt(amount, symbol='₹'):
    """Format an amount with currency symbol and 2 decimals."""
    return f"{symbol}{amount:,.2f}"


def aggregate_by_bucket(expenses):
    """Return dict of bucket -> total spent (positive amounts)."""
    totals = defaultdict(float)
    for t in expenses:
        amt = abs(float(t['amount']))
        totals[t.get('bucket', 'unknown')] += amt
    return totals


def aggregate_by_category(expenses):
    """Return dict of category_id -> total spent (positive amounts)."""
    totals = defaultdict(float)
    for t in expenses:
        amt = abs(float(t['amount']))
        totals[t.get('category', 'unknown')] += amt
    return totals


def aggregate_by_tag(expenses):
    """Return dict of tag_name -> total spent (positive amounts)."""
    totals = defaultdict(float)
    for t in expenses:
        amt = abs(float(t['amount']))
        for tag in [x.strip() for x in (t.get('tags') or '').split(',') if x.strip()]:
            totals[tag] += amt
    return totals


def load_categories(path):
    """Load categories.json and return (categories_list, categories_by_id)."""
    data = load_json(path)
    cats = data.get('categories', [])
    by_id = {c['id']: c for c in cats}
    return cats, by_id
