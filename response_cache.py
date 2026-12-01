"""Local exact-match cache for deterministic LLM requests."""
import argparse
import hashlib
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path


def key(request):
    if not isinstance(request, dict) or not isinstance(request.get('model'), str) or not request['model'].strip() or 'messages' not in request or not isinstance(request['messages'], list):
        raise ValueError('request requires model and messages list')
    canonical = json.dumps(request, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


class Cache:
    def __init__(self, path, clock=time.time):
        self.path, self.clock = path, clock
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, response TEXT NOT NULL, expires REAL NOT NULL)')

    def put(self, request, response, ttl=3600):
        if type(ttl) is not int or not 1 <= ttl <= 31536000:
            raise ValueError('TTL must be an integer between 1 and 31536000')
        k = key(request)
        payload = json.dumps(response, ensure_ascii=False, allow_nan=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT INTO cache VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET response=excluded.response, expires=excluded.expires', (k, payload, self.clock()+ttl))

    def get(self, request):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute('SELECT response FROM cache WHERE key=? AND expires>?', (key(request), self.clock())).fetchone()
        return {'hit': True, 'response': json.loads(row[0])} if row else {'hit': False}

    def purge(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute('DELETE FROM cache WHERE expires<=?', (self.clock(),)).rowcount


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db', default='cache.sqlite3')
    sub = p.add_subparsers(dest='command', required=True)
    for cmd in ('put', 'get'):
        s = sub.add_parser(cmd)
        s.add_argument('request', type=Path)
        if cmd == 'put':
            s.add_argument('response', type=Path)
            s.add_argument('--ttl', type=int, default=3600)
    sub.add_parser('purge')
    a = p.parse_args()
    try:
        c = Cache(a.db)
        if a.command == 'purge': result = {'removed': c.purge()}
        else:
            req = json.loads(a.request.read_text(encoding='utf-8'))
            if a.command == 'put':
                c.put(req, json.loads(a.response.read_text(encoding='utf-8')), a.ttl)
                result = {'stored': True}
            else: result = c.get(req)
        print(json.dumps(result, ensure_ascii=False))
        return 1 if result.get('hit') is False else 0
    except (ValueError, OSError, sqlite3.Error) as e:
        p.exit(2, f'Error: {e}\n')


if __name__ == '__main__':
    raise SystemExit(main())
