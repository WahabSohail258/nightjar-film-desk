"""The lab with ticketed intake. Place beside lab.py."""
import re
import sqlite3
from lab import Lab, serve

class TicketLab(Lab):
    def do_POST(self):
        if self.path == '/v2/orders':
            return self.place(2)
        super().do_POST()

    def do_GET(self):
        match = re.fullmatch(r'/v2/tickets/([a-f0-9]{32})', self.path)
        if not match:
            return super().do_GET()
        with sqlite3.connect(self.server.db) as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT outcome,polls FROM orders WHERE ticket=? AND edition=2', (match[1],)).fetchone()
            if row:
                db.execute('UPDATE orders SET polls=polls+1 WHERE ticket=?', (match[1],))
        if row:
            self.reply(200, {'outcome':row[0] if row[1] else 'pending','message':self.server.message})
        else:
            self.reply(404, {'error':'unknown ticket'})

if __name__ == '__main__':
    serve(TicketLab)
