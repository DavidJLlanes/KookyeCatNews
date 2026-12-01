import json, os, sqlite3, time

def load_config(path="config.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def connect(cfg):
    os.makedirs(os.path.dirname(cfg["db_path"]) or ".", exist_ok=True)
    con = sqlite3.connect(cfg["db_path"])
    con.row_factory = sqlite3.Row
    con.executescript("""
    CREATE TABLE IF NOT EXISTS articles(
      id INTEGER PRIMARY KEY, url TEXT UNIQUE, source TEXT, domain TEXT,
      official INTEGER, title TEXT, summary TEXT, published INTEGER,
      fetched INTEGER, cluster_id INTEGER);
    CREATE TABLE IF NOT EXISTS clusters(
      id INTEGER PRIMARY KEY, created INTEGER, status TEXT DEFAULT 'new', reason TEXT);
    CREATE TABLE IF NOT EXISTS stories(
      id INTEGER PRIMARY KEY, cluster_id INTEGER UNIQUE, slug TEXT UNIQUE,
      title TEXT, dek TEXT, body TEXT, sources TEXT, rumor INTEGER DEFAULT 0,
      status TEXT, created INTEGER, published_at INTEGER);
    """)
    for tbl, col in (("articles", "image TEXT"), ("stories", "images TEXT"), ("stories", "poll TEXT"), ("stories", "games TEXT"), ("stories", "seo_title TEXT"), ("stories", "meta TEXT"), ("stories", "outcome TEXT"), ("articles", "full TEXT"), ("stories", "opinion TEXT"), ("stories", "wv TEXT"), ("stories", "facts TEXT")):
        try:
            con.execute(f"ALTER TABLE {tbl} ADD COLUMN {col}")
        except sqlite3.OperationalError:
            pass
    return con

def now():
    return int(time.time())
