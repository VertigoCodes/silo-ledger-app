# Offline Hybrid Budget Tracker — Silo Ledger

Hybrid method: **Pay Yourself First** (automate savings on payday) + **50/30/20** (high-level benchmark) + **Envelope caps** (only 1–2 overspend categories).

Stack: plain-text CSV/JSON (canonical, local) + Vercel + MongoDB Atlas (cloud staging for mobile entry).

## Project layout

All paths below are relative to the project root (`silo-ledger-app/`).

| Path | Purpose | Git? |
|------|---------|------|
| `app/` | Phone HTML form + PC Python scripts | Yes |
| `api/` | Vercel serverless API (cloud staging) | Yes |
| `schema/` | Template `config.json` / `categories.json` | Yes |
| `sync/` | **Canonical live data** — CSV ledger on your PC | **No (gitignored)** |
| `backups/` | Manual encrypted monthly exports | **No (gitignored)** |

## Data files (inside `sync/`)

Same schema as the original spec. `transactions.csv` and `paychecks.csv` are append-only.

### `config.json`

| Field | Rules |
|-------|-------|
| `schema_version` | Bump only if you change the file format |
| `currency` | ISO 4217 code (INR, USD, EUR, etc.) |
| `currency_symbol` | Display symbol |
| `default_savings_percent` | 0–100. Used by Payday calculator |
| `needs_target_pct` | 50 for the 50/30/20 benchmark |
| `wants_target_pct` | 30 |
| `savings_target_pct` | 20 |
| `month_start_day` | 1–31. Day your budget month resets |
| `timezone` | IANA timezone for `created_at` timestamps |

### `categories.json`

| Field | Rules |
|-------|-------|
| `id` | Short, unique, no spaces. Foreign key for transactions. |
| `name` | Human-readable display name |
| `type` | `"income"` or `"expense"` |
| `bucket` | `"needs"`, `"wants"`, or `"savings"` |
| `envelope_capped` | `true` only for capped categories |
| `monthly_cap` | Number or `null` |

### `transactions.csv`

| Column | Rules |
|--------|-------|
| `id` | `txn_YYYYMMDD_NNN` — sortable, unique |
| `date` | `YYYY-MM-DD` |
| `type` | `"income"` or `"expense"` |
| `category` | Must match an `id` in `categories.json` |
| `bucket` | Must match the category's bucket |
| `amount` | Signed number (expenses negative) |
| `tags` | Comma-separated tag names. Empty allowed. |
| `note` | Free text. Optional but encouraged. |
| `device` | `"phone"` or `"pc"` |
| `created_at` | ISO 8601 with timezone offset |

**Correction rule:** If you enter a wrong row, do not edit or delete it. Append a new row with the opposite sign and note `"correction for txn_YYYYMMDD_NNN"`.

### `paychecks.csv`

| Column | Rules |
|--------|-------|
| `id` | `py_YYYYMMDD_NNN` — unique, sortable |
| `date_received` | `YYYY-MM-DD` |
| `gross_amount` | Positive. Salary before deductions |
| `savings_percent` | 0–100 |
| `savings_amount` | `gross_amount × savings_percent / 100` |
| `transfer_status` | `"planned"` or `"done"` |
| `note` | Free text |
| `device` | `"phone"` or `"pc"` |
| `created_at` | ISO 8601 with timezone |

### `tags.csv`

| Column | Rules |
|--------|-------|
| `id` | `tag_NNN` — unique, sortable |
| `name` | Tag text (e.g., `swiggy`) |
| `category_hint` | Which category this tag usually belongs to |
| `created_at` | When the tag was first used |
| `times_used` | Incremented by the app each time a transaction uses this tag |

## Pay Yourself First

**Income − Savings = Amount available to spend**

Numeric example (₹50,000 salary, 20% savings):
- Gross salary: +₹50,000
- Pay Yourself First: −₹10,000
- Remaining to budget: ₹40,000
- Needs: −₹25,000 | Wants: −₹10,000 | Leftover: ₹5,000

## Budgeting Logic

1. **Pay Yourself First:** `savings_amount = gross × default_savings_percent`.
2. **50/30/20:** Monthly spending by bucket ÷ post-savings income.
   - Needs ≤ 50% | Wants ≤ 30% | Savings ≥ 20%
3. **Envelope caps:** `remaining = monthly_cap − SUM(amount)` for current month.

## Sync Architecture (Cloud Hybrid)

```
Mobile Web ──► Vercel API ──► MongoDB Atlas (staging) ──► Local sync.py ──► sync/transactions.csv
```

1. **Mobile entry:** Open the Vercel-hosted website. On Save, entry is POSTed to `/api/transactions` and stored in MongoDB with `synced: false`.
2. **Desktop sync:** Run `python app/pc/sync.py`. It fetches all `synced: false` transactions from MongoDB, validates against `sync/categories.json`, appends to `sync/transactions.csv`, then marks them `synced: true` in MongoDB.
3. **Staging is transient:** MongoDB holds only pending (unsynced) entries. Once synced to CSV, they are marked synced and no longer fetched.
4. **Offline mobile:** If offline, entries are queued in `localStorage` and auto-retried when connectivity returns.

## Phone App (`app/phone/index.html`)

Single-file HTML, hosted on Vercel. Features:
- Dark mode toggle
- API POST to Vercel (no copy/paste needed)
- Offline queue with retry
- Tag chips, preset notes
- Fallback: copy CSV line manually if API unavailable

To configure, edit `API_BASE` in the file to point to your deployed Vercel URL.

## PC Scripts

| Script | Command | Purpose |
|--------|---------|---------|
| `sync.py` | `python app/pc/sync.py` | MongoDB → CSV + calculations + backups |
| `review.py` | `python app/pc/review.py` | 50/30/20 gauges, envelopes, filters |
| `entry.py` | `python app/pc/entry.py` | PC web entry form at `localhost:5000` |

## Git Policy

- Commit: code, schema templates, docs, API, vercel config.
- Ignore: `sync/*` (live CSV data), `backups/*` (exports).
- Reason: financial history never touches git.

## Disaster Recovery

1. Reinstall code from git.
2. Copy `schema/*.example.json` → `sync/config.json` and `sync/categories.json`.
3. Restore CSV files from encrypted USB backup.
4. Redeploy Vercel API, set `MONGODB_URI` and `DB_NAME`.
5. Resume.
