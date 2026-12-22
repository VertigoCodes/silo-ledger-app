# Offline Hybrid Budget Tracker — Silo Ledger

Hybrid method: **Pay Yourself First** (automate savings on payday) + **50/30/20** (high-level benchmark) + **Envelope caps** (only 1–2 overspend categories).

Stack: plain-text CSV/JSON (canonical, local) + Vercel + MongoDB Atlas (cloud staging for mobile entry) + optional local encryption.

## Project layout

All paths below are relative to the project root (`silo-ledger-app/`).

| Path | Purpose | Git? |
|------|---------|------|
| `app/` | Phone HTML form + PC Python scripts | Yes |
| `api/` | Vercel serverless API (cloud staging) | Yes |
| `schema/` | Template `config.json` / `categories.json` | Yes |
| `sync/` | **Canonical live data** — CSV ledger on your PC | **No (gitignored)** |
| `backups/` | Manual encrypted monthly exports | **No (gitignored)** |

## Data flow

```
Mobile Web (Vercel) ──► API ──► MongoDB Atlas (staging) ──► Local sync.py ──► sync/transactions.csv (canonical)
```

1. **Mobile:** Open the Vercel-hosted website, enter an expense, tap Save. Entry is POSTed to the Vercel API and stored in MongoDB Atlas as a pending transaction.
2. **Desktop:** Run `python app/pc/sync.py`. It fetches pending transactions from MongoDB, validates them, appends to `sync/transactions.csv`, marks them synced in MongoDB, and runs 50/30/20 + envelope calculations.
3. **Review:** Run `python app/pc/review.py` to see gauges and filters. Run `python app/pc/entry.py` for PC-side entry.

## The five data files (inside `sync/`)

All files are plain text. `transactions.csv` and `paychecks.csv` are **append-only**.

### `config.json` — Global settings

```json
{
  "schema_version": 1,
  "currency": "INR",
  "currency_symbol": "₹",
  "default_savings_percent": 20,
  "needs_target_pct": 50,
  "wants_target_pct": 30,
  "savings_target_pct": 20,
  "month_start_day": 1,
  "timezone": "Asia/Kolkata"
}
```

### `categories.json` — Category master

```json
{
  "schema_version": 1,
  "categories": [
    {"id": "salary", "name": "Salary", "type": "income", "bucket": "savings", "envelope_capped": false, "monthly_cap": null},
    {"id": "splitwise_settlement", "name": "Splitwise Settlements", "type": "income", "bucket": "needs", "envelope_capped": false, "monthly_cap": null},
    {"id": "parents_gift", "name": "Parents / Family", "type": "income", "bucket": "savings", "envelope_capped": false, "monthly_cap": null},
    {"id": "rent", "name": "Rent", "type": "expense", "bucket": "needs", "envelope_capped": false, "monthly_cap": null},
    {"id": "credit_card_bill", "name": "Credit Card Bill", "type": "expense", "bucket": "needs", "envelope_capped": false, "monthly_cap": null},
    {"id": "groceries", "name": "Groceries", "type": "expense", "bucket": "needs", "envelope_capped": false, "monthly_cap": null},
    {"id": "dining_delivery", "name": "Dining / Delivery", "type": "expense", "bucket": "wants", "envelope_capped": true, "monthly_cap": 8000},
    {"id": "shopping", "name": "Shopping / Impulse", "type": "expense", "bucket": "wants", "envelope_capped": true, "monthly_cap": 5000},
    {"id": "activities", "name": "Activities", "type": "expense", "bucket": "wants", "envelope_capped": false, "monthly_cap": null},
    {"id": "money_sent_friends", "name": "Money Sent to Friends", "type": "expense", "bucket": "wants", "envelope_capped": false, "monthly_cap": null},
    {"id": "pay_yourself_first", "name": "Pay Yourself First", "type": "expense", "bucket": "savings", "envelope_capped": false, "monthly_cap": null}
  ]
}
```

### `transactions.csv` — Append-only ledger

```csv
id,date,type,category,bucket,amount,tags,note,device,created_at
txn_20261221_001,2026-12-21,expense,dining_delivery,wants,-450,swiggy,dinner with friends,phone,2026-12-21T13:05:00+05:30
```

### `paychecks.csv` — Payday log

```csv
id,date_received,gross_amount,savings_percent,savings_amount,transfer_status,note,device,created_at
py_20261225_001,2026-12-25,50000,20,10000,planned,Salary received,pc,2026-12-25T09:00:00+05:30
```

### `tags.csv` — Tag master list

```csv
id,name,category_hint,created_at,times_used
tag_001,swiggy,dining_delivery,2026-12-21T13:05:00+05:30,12
```

## Pay Yourself First

Move savings **before** budgeting anything else:

> **Income − Savings = Amount available to spend**

Example (₹50,000 salary, 20% savings):
- Gross salary: +₹50,000
- Pay Yourself First: −₹10,000
- Remaining to budget: ₹40,000
- Needs: −₹25,000 | Wants: −₹10,000 | Leftover: ₹5,000

## Setup

### One-time (PC)

1. Clone or unzip the repo to `silo-ledger-app/`.
2. Copy `schema/config.example.json` → `sync/config.json` and edit currency/timezone if needed.
3. Copy `schema/categories.example.json` → `sync/categories.json` and tweak envelope caps.
4. Create empty CSV files with headers (see schema files for examples):
   - `sync/transactions.csv`
   - `sync/paychecks.csv`
   - `sync/tags.csv`
5. Install Python dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

### One-time (Vercel + MongoDB)

1. Create a MongoDB Atlas cluster (free M0 tier) and get your connection string.
2. Create a Vercel account and connect this repo.
3. In Vercel project settings, add Environment Variables:
   - `MONGODB_URI` — your MongoDB Atlas connection string
   - `DB_NAME` — database name (default: `silo_ledger`)
4. Deploy. Note your Vercel URL (e.g., `https://silo-ledger.vercel.app`).
5. Open `app/phone/index.html` and update `API_BASE` to your Vercel URL:
   ```javascript
   const API_BASE = 'https://your-vercel-app.vercel.app/api';
   ```

### Daily workflow

**On mobile (< 30 seconds):**
1. Open the Vercel website on your phone.
2. Enter date, type, category, amount, tags, note.
3. Tap Save Entry → entry is sent to MongoDB staging.
4. (Offline? Entry is queued locally and retried when you're back online.)

**On desktop (payday + weekly review):**
1. Set `MONGODB_URI` environment variable.
2. Run `python app/pc/sync.py` — pulls pending entries from MongoDB, appends to `sync/transactions.csv`, clears MongoDB staging.
3. Run `python app/pc/review.py` — see 50/30/20 gauges + envelope balances.
4. (Optional) Run `python app/pc/entry.py` for PC-side entry form at `http://localhost:5000`.
5. Monthly: `sync.py` exports CSV + PDF snapshots to `backups/`.

## Scripts

| Script | Purpose |
|--------|---------|
| `app/pc/sync.py` | MongoDB → CSV sync + calculations + backups export |
| `app/pc/review.py` | 50/30/20 gauges, envelope balances, tag/category filters |
| `app/pc/entry.py` | PC-side local web entry form (`http://localhost:5000`) |

## Security & Long-Term Safety

- **Canonical data** lives in `sync/` as CSV/JSON — opens in any text editor in 20 years.
- **MongoDB is transient staging only** — entries are cleared after sync to CSV.
- **At rest:** Rely on device encryption (Android lock + BitLocker/FileVault on PC). Wrap `sync/` in Cryptomator for extra protection.
- **Backups:** `sync.py` exports CSV + PDF to `backups/` monthly. Copy to encrypted USB.

## Git Policy

- Commit: `README.md`, `EXPENSE_TRACKER_SPEC.md`, `.gitignore`, `app/`, `api/`, `schema/`, `vercel.json`, `requirements.txt`.
- Ignore: `sync/*`, `backups/*`, OS/editor temp files.
- Reason: financial history never touches git.

## Disaster Recovery

1. Reinstall app code from git.
2. Copy `schema/*.example.json` into `sync/` as `config.json` and `categories.json`.
3. Restore latest CSV files from encrypted USB backup.
4. Reconfigure Vercel + MongoDB environment variables.
5. Resume.

## Maintenance Checklist

- [ ] Vercel API deployed and `MONGODB_URI` set.
- [ ] `MONGODB_URI` set on desktop for `sync.py`.
- [ ] `categories.json` has no more than 2 envelope-capped categories.
- [ ] Monthly backup (CSV + PDF) to encrypted USB completed.
- [ ] Yearly restore test completed.
- [ ] Paychecks marked `done` after real bank transfer.
