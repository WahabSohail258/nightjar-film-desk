"""Nightjar's fictional local supplier. Python standard library."""
import argparse
import hashlib
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCHEMA = """CREATE TABLE IF NOT EXISTS orders (
studio TEXT, id TEXT, lab TEXT, cents INTEGER, edition INTEGER, ticket TEXT UNIQUE,
outcome TEXT, polls INTEGER DEFAULT 0, PRIMARY KEY(studio,id))"""
FIELDS = {'studio', 'id', 'lab', 'cents'}

class Lab(BaseHTTPRequestHandler):
    def reply(self, status, data):
        raw = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == '/health':
            return self.reply(200, {'status': 'open'})
        self.reply(404, {'error': 'unknown'})

    def do_POST(self):
        if self.path != '/v1/orders':
            return self.reply(404, {'error': 'unknown'})
        self.place(1)

    def place(self, edition):
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 8192:
                raise ValueError()
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict) or set(data) != FIELDS:
                raise ValueError()
            studio, order, lab, cents = (data[k] for k in ('studio','id','lab','cents'))
            if not all(isinstance(s,str) and s for s in (studio,order,lab)) or type(cents) != int or cents < 0:
                raise ValueError()
        except (TypeError, ValueError):
            return self.reply(400, {'error': 'bad order'})
        ticket = hashlib.sha256(json.dumps([studio,order]).encode()).hexdigest()[:32]
        with sqlite3.connect(self.server.db) as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT lab,cents,edition,outcome FROM orders WHERE studio=? AND id=?', (studio,order)).fetchone()
            if row and tuple(row[:3]) != (lab,cents,edition):
                return self.reply(409, {'error': 'original terms differ'})
            outcome = row[3] if row else ('refused' if self.server.mode == 'full' else 'confirmed')
            if not row:
                db.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?,0)', (studio,order,lab,cents,edition,ticket,outcome))
        if not row and self.server.mode == 'drop':
            self.close_connection = True
            return
        if edition == 1:
            self.reply(200, {'outcome':outcome, 'message':self.server.message})
        else:
            self.reply(202, {'ticket':ticket,'message':self.server.message})

def serve(handler=Lab):
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--db', required=True)
    parser.add_argument('--mode', choices=['normal','drop','full'], default='normal')
    parser.add_argument('--message', default='Received at the counter.')
    args = parser.parse_args()
    with sqlite3.connect(args.db) as db:
        db.execute(SCHEMA)
    server = ThreadingHTTPServer(('127.0.0.1',args.port), handler)
    server.db, server.mode, server.message = args.db,args.mode,args.message
    server.serve_forever()

if __name__ == '__main__':
    serve()
