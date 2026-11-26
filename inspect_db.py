import sqlite3

conn = sqlite3.connect('db.sqlite3')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
tables = [r[0] for r in cur.fetchall()]
print(f"Total tables in db.sqlite3: {len(tables)}\n")
for t in tables:
    if not t.startswith('sqlite_') and not t.startswith('django_') and not t.startswith('auth_'):
        cur.execute(f"PRAGMA table_info({t});")
        cols = [c[1] for c in cur.fetchall()]
        print(f"Table: {t}")
        print(f"  Columns: {', '.join(cols)}\n")
conn.close()
