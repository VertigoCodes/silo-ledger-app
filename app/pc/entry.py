#!/usr/bin/env python3
"""
Silo Ledger — PC Entry Tool (Local Web Form)
A simple local web form for adding transactions directly from your PC.
Validates against sync/categories.json and appends to sync/transactions.csv.

Run from project root:

    python app/pc/entry.py

Then open http://localhost:5000 in your browser.
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from flask import Flask, request, render_template_string, redirect, url_for, flash

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.shared.helpers import (
    load_json,
    load_csv,
    append_csv_rows,
    validate_transaction,
    generate_txn_id,
)

app = Flask(__name__)
app.secret_key = 'silo-ledger-entry-dev-key'


def get_sync_dir():
    return Path('sync')


def get_categories():
    sync = get_sync_dir()
    data = load_json(sync / 'categories.json')
    return data.get('categories', [])


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Silo Ledger — PC Entry</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; color: #111; max-width: 600px; margin: 0 auto; }
  .card { background: #fff; border-radius: 12px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
  h1 { font-size: 20px; margin: 0 0 16px; }
  label { font-size: 13px; font-weight: 600; color: #555; display: block; margin: 12px 0 6px; }
  input, select, textarea { width: 100%; padding: 10px; border: 1px solid #ccc; border-radius: 8px; font-size: 16px; }
  textarea { min-height: 80px; resize: vertical; }
  .row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .btn { width: 100%; padding: 14px; border: none; border-radius: 10px; font-size: 17px; font-weight: 700; cursor: pointer; margin-top: 16px; }
  .btn-primary { background: #2563eb; color: #fff; }
  .btn-primary:hover { background: #1d4ed8; }
  .btn-secondary { background: #e5e7eb; color: #111; text-decoration: none; display: inline-block; width: auto; }
  .btn-secondary:hover { background: #d1d5db; }
  .type-row { display: flex; gap: 8px; margin-bottom: 4px; }
  .type-btn { flex: 1; padding: 10px; border: 1px solid #ccc; border-radius: 8px; background: #fff; font-size: 16px; font-weight: 600; cursor: pointer; }
  .type-btn.active { background: #2563eb; color: #fff; border-color: #2563eb; }
  .type-btn.active.danger { background: #dc2626; border-color: #dc2626; }
  .chip { display: inline-block; background: #eef2ff; color: #1e3a8a; padding: 6px 10px; border-radius: 20px; margin: 4px 4px 0 0; font-size: 13px; cursor: pointer; border: 1px solid #c7d2fe; }
  .chip.removed { background: #fee2e2; color: #991b1b; border-color: #fca5a5; }
  .tag-input { display: flex; gap: 6px; margin-top: 8px; }
  .tag-input input { flex: 1; }
  .presets { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px; }
  .preset { padding: 6px 10px; background: #f3f4f6; border: 1px solid #d1d5db; border-radius: 20px; font-size: 12px; cursor: pointer; }
  .preset:hover { background: #e5e7eb; }
  .flash { padding: 10px; border-radius: 8px; margin-bottom: 16px; font-size: 14px; }
  .flash.success { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
  .flash.error { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
  .muted { font-size: 12px; color: #6b7280; }
</style>
</head>
<body>
<div class="card">
  <h1>➕ New Entry (PC)</h1>
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
      {% for category, message in messages %}
        <div class="flash {{ category }}">{{ message }}</div>
      {% endfor %}
    {% endif %}
  {% endwith %}
  <form method="POST" action="{{ url_for('add_entry') }}">
    <label>Date</label>
    <input type="date" name="date" value="{{ date or today }}" required>

    <label>Type</label>
    <div class="type-row">
      <button type="button" class="type-btn {{ 'active' if type == 'income' else '' }}" onclick="setType(this, 'income')">Income</button>
      <button type="button" class="type-btn danger {{ 'active' if type == 'expense' else '' }}" onclick="setType(this, 'expense')">Expense</button>
      <input type="hidden" name="type" id="typeInput" value="{{ type or 'expense' }}">
    </div>

    <label>Category</label>
    <select name="category" required>
      {% for c in categories %}
        {% if c.type == type %}
          <option value="{{ c.id }}" {% if selected_category == c.id %}selected{% endif %}>{{ c.name }}</option>
        {% endif %}
      {% endfor %}
    </select>

    <label>Amount (₹)</label>
    <input type="number" name="amount" step="0.01" min="0" value="{{ amount or '' }}" required>

    <label>Tags</label>
    <div id="tagChips" style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px;"></div>
    <div class="tag-input">
      <input type="text" id="newTagInput" placeholder="e.g. swiggy, zudio">
      <button type="button" class="btn btn-secondary" id="addTagBtn" style="width:auto; padding:8px 16px; font-size:14px;">Add</button>
    </div>
    <input type="hidden" name="tags" id="tagsInput" value="{{ tags or '' }}">
    <div class="muted" id="tagHint">Tap suggested tags to add. Type new tags and press Add.</div>

    <label>Note</label>
    <textarea name="note">{{ note or '' }}</textarea>
    <div class="presets" id="notePresets"></div>

    <button type="submit" class="btn btn-primary">Save Entry</button>
    <a href="{{ url_for('index') }}" class="btn btn-secondary" style="margin-left:8px;">Cancel</a>
  </form>
</div>

<script>
  const today = new Date().toISOString().split('T')[0];
  document.querySelector('input[name="date"]').value = today;

  const typeBtns = document.querySelectorAll('.type-btn');
  const typeInput = document.getElementById('typeInput');
  let currentType = typeInput.value;

  function setType(btn, t) {
    currentType = t;
    typeInput.value = t;
    typeBtns.forEach(b => {
      b.className = 'type-btn' + (b.textContent.toLowerCase().includes(t) ? ' active' : '');
      if (t === 'expense') b.classList.add('danger');
      else b.classList.remove('danger');
    });
    // Reload categories filtered by type
    location.search = '?type=' + t;
  }

  // Initialize active state
  typeBtns.forEach(b => {
    if (b.textContent.toLowerCase().includes(currentType)) {
      b.classList.add('active');
      if (currentType === 'expense') b.classList.add('danger');
    }
  });

  let selectedTags = [];
  const tagChips = document.getElementById('tagChips');
  const newTagInput = document.getElementById('newTagInput');
  const addTagBtn = document.getElementById('addTagBtn');
  const tagsInput = document.getElementById('tagsInput');

  // Load suggested tags from page data
  const suggestedTags = {{ tags_json | safe }};
  const currentCategory = '{{ selected_category or categories[0].id if categories else '' }}';

  function renderChips() {
    tagChips.innerHTML = '';
    const shown = new Set(selectedTags);
    suggestedTags.filter(t => t.category_hint === currentCategory).forEach(t => {
      if (shown.has(t.name)) return;
      shown.add(t.name);
      const chip = document.createElement('span');
      chip.className = 'chip';
      chip.textContent = t.name;
      chip.onclick = () => addTag(t.name);
      tagChips.appendChild(chip);
    });
    selectedTags.forEach(name => {
      const chip = document.createElement('span');
      chip.className = 'chip removed';
      chip.textContent = name + ' ✕';
      chip.onclick = () => removeTag(name);
      tagChips.appendChild(chip);
    });
    tagsInput.value = selectedTags.join(',');
  }

  function addTag(name) {
    if (!selectedTags.includes(name)) {
      selectedTags.push(name);
      newTagInput.value = '';
      renderChips();
    }
  }

  function removeTag(name) {
    selectedTags = selectedTags.filter(n => n !== name);
    renderChips();
  }

  addTagBtn.onclick = () => {
    const name = newTagInput.value.trim();
    if (name) addTag(name);
  };
  newTagInput.addEventListener('keypress', e => {
    if (e.key === 'Enter') { e.preventDefault(); addTagBtn.click(); }
  });

  const presetNotes = ['Treat myself', 'Social obligation', 'Impulse buy', 'Necessity', 'Reimbursement', 'Forgot to log earlier'];
  document.getElementById('notePresets').innerHTML = presetNotes.map(p =>
    `<span class="preset" onclick="setNote('${p.replace(/'/g, "\\'")}')">${p}</span>`
  ).join('');

  function setNote(n) {
    document.querySelector('textarea[name="note"]').value = n;
  }

  renderChips();
</script>
</body>
</html>
"""


@app.route('/', methods=['GET'])
def index():
    categories = get_categories()
    type_filter = request.args.get('type', 'expense')
    selected_category = request.args.get('category', '')
    tags_json = json.dumps([
        {'name': t['name'], 'category_hint': t['category_hint']}
        for t in [
            {'name': 'swiggy', 'category_hint': 'dining_delivery'},
            {'name': 'zomato', 'category_hint': 'dining_delivery'},
            {'name': 'zudio', 'category_hint': 'shopping'},
            {'name': 'amazon', 'category_hint': 'shopping'},
            {'name': 'flipkart', 'category_hint': 'shopping'},
            {'name': 'blinkit', 'category_hint': 'groceries'},
            {'name': 'bigbasket', 'category_hint': 'groceries'},
            {'name': 'uber', 'category_hint': 'activities'},
            {'name': 'ola', 'category_hint': 'activities'},
            {'name': 'netflix', 'category_hint': 'activities'},
            {'name': 'splitwise', 'category_hint': 'splitwise_settlement'},
            {'name': 'salary', 'category_hint': 'salary'},
            {'name': 'rent', 'category_hint': 'rent'},
            {'name': 'reimbursement', 'category_hint': 'money_sent_friends'},
        ]
    ])
    return render_template_string(
        HTML_TEMPLATE,
        categories=categories,
        type=type_filter,
        selected_category=selected_category,
        tags_json=tags_json,
        today=datetime.now().strftime('%Y-%m-%d'),
    )


@app.route('/add', methods=['POST'])
def add_entry():
    categories = get_categories()
    categories_by_id = {c['id']: c for c in categories}

    form = request.form
    row = {
        'id': generate_txn_id(form.get('date', '')),
        'date': form.get('date', ''),
        'type': form.get('type', 'expense'),
        'category': form.get('category', ''),
        'bucket': categories_by_id.get(form.get('category', ''), {}).get('bucket', ''),
        'amount': form.get('amount', ''),
        'tags': form.get('tags', ''),
        'note': form.get('note', ''),
        'device': 'pc',
        'created_at': datetime.now().isoformat(),
    }

    # Sign the amount based on type
    try:
        amt = float(row['amount'])
        if row['type'] == 'expense' and amt > 0:
            row['amount'] = -amt
    except (TypeError, ValueError):
        flash('Invalid amount.', 'error')
        return redirect(url_for('index', type=row['type'], category=row['category']))

    ok, err = validate_transaction(row, categories_by_id)
    if not ok:
        flash(err, 'error')
        return redirect(url_for('index', type=row['type'], category=row['category']))

    sync_dir = get_sync_dir()
    txn_fieldnames = ['id', 'date', 'type', 'category', 'bucket', 'amount', 'tags', 'note', 'device', 'created_at']
    append_csv_rows(sync_dir / 'transactions.csv', [row], txn_fieldnames)

    flash(f"Entry saved: {row['id']}", 'success')
    return redirect(url_for('index', type=row['type']))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
