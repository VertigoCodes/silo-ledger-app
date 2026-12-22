"""
Vercel Serverless Function — Silo Ledger Transaction API

Endpoints:
  POST  /api/transactions   Insert a pending transaction (from mobile/web)
  GET   /api/transactions   Fetch all pending/synced transactions (for local sync)
  DELETE /api/transactions  Clear processed transactions from MongoDB staging

Environment variables:
  MONGODB_URI  — MongoDB Atlas connection string
  DB_NAME      — Database name (default: silo_ledger)
"""

import json
import os
from http.server import BaseHTTPRequestHandler
from pymongo import MongoClient


# Lazy MongoDB client (serverless functions are stateless per invocation)
def get_db():
    uri = os.environ.get('MONGODB_URI')
    if not uri:
        raise RuntimeError('MONGODB_URI environment variable not set')
    db_name = os.environ.get('DB_NAME', 'silo_ledger')
    client = MongoClient(uri)
    return client[db_name]


def cors_response(status, body, origin='*'):
    return {
        'statusCode': status,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': origin,
            'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type',
        },
        'body': json.dumps(body),
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, body, origin='*'):
        payload = json.dumps(body).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', origin)
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self):
        self._send_json(204, {})

    def do_POST(self):
        if self.path != '/api/transactions':
            self._send_json(404, {'error': 'not found'})
            return

        try:
            content_length = int(self.headers.get('Content-Length', 0))
            raw = self.rfile.read(content_length)
            data = json.loads(raw.decode('utf-8')) if raw else {}

            # Validate required fields
            required = ['id', 'date', 'type', 'category', 'bucket', 'amount', 'device', 'created_at']
            missing = [f for f in required if f not in data or data[f] is None]
            if missing:
                self._send_json(400, {'error': f'Missing fields: {", ".join(missing)}'})
                return

            if data['type'] not in ('income', 'expense'):
                self._send_json(400, {'error': "type must be 'income' or 'expense'"})
                return

            if data['device'] not in ('phone', 'pc'):
                self._send_json(400, {'error': "device must be 'phone' or 'pc'"})
                return

            try:
                float(data['amount'])
            except (TypeError, ValueError):
                self._send_json(400, {'error': 'amount must be numeric'})
                return

            # Ensure tags is a list
            if 'tags' not in data or data['tags'] is None:
                data['tags'] = []
            elif isinstance(data['tags'], str):
                data['tags'] = [t.strip() for t in data['tags'].split(',') if t.strip()]

            if 'note' not in data or data['note'] is None:
                data['note'] = ''
            if 'synced' not in data:
                data['synced'] = False
            if 'rev' not in data:
                data['rev'] = 1

            db = get_db()
            collection = db['pending_transactions']

            # Upsert by id (idempotent retries)
            result = collection.update_one(
                {'id': data['id']},
                {'$set': data},
                upsert=True,
            )

            self._send_json(200, {
                'status': 'ok',
                'matched': result.matched_count,
                'upserted_id': str(result.upserted_id) if result.upserted_id else None,
            })

        except json.JSONDecodeError:
            self._send_json(400, {'error': 'invalid JSON body'})
        except RuntimeError as e:
            self._send_json(500, {'error': str(e)})
        except Exception as e:
            self._send_json(500, {'error': f'internal error: {str(e)}'})

    def do_GET(self):
        if self.path != '/api/transactions':
            self._send_json(404, {'error': 'not found'})
            return

        try:
            db = get_db()
            collection = db['pending_transactions']

            # Optional query params: synced=true/false, limit
            synced_param = self.headers.get('X-Synced') or self._get_query('synced')
            limit = int(self._get_query('limit') or 0)

            query = {}
            if synced_param is not None:
                query['synced'] = synced_param.lower() == 'true'

            cursor = collection.find(query, {'_id': 0})
            if limit > 0:
                cursor = cursor.limit(limit)

            docs = list(cursor)
            self._send_json(200, {
                'status': 'ok',
                'count': len(docs),
                'transactions': docs,
            })

        except RuntimeError as e:
            self._send_json(500, {'error': str(e)})
        except Exception as e:
            self._send_json(500, {'error': f'internal error: {str(e)}'})

    def do_DELETE(self):
        if self.path != '/api/transactions':
            self._send_json(404, {'error': 'not found'})
            return

        try:
            db = get_db()
            collection = db['pending_transactions']

            # Delete all synced transactions, or all if force=true
            force = self._get_query('force') == 'true'
            query = {'synced': True} if not force else {}

            result = collection.delete_many(query)

            self._send_json(200, {
                'status': 'ok',
                'deleted': result.deleted_count,
            })

        except RuntimeError as e:
            self._send_json(500, {'error': str(e)})
        except Exception as e:
            self._send_json(500, {'error': f'internal error: {str(e)}'})

    def _get_query(self, key):
        """Extract a query parameter from the request path."""
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        values = params.get(key)
        return values[0] if values else None

    def log_message(self, format, *args):
        # Suppress default stderr logging in serverless
        pass


# Vercel Python serverless entry point
def handler(request, context):
    # Vercel passes a request-like object; adapt to BaseHTTPRequestHandler interface
    # For simplicity, this class-based handler is used directly by Vercel's Python runtime
    return Handler


# Export for Vercel
handler = Handler
