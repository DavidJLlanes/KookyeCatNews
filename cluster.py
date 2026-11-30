import re, unicodedata
from db import connect, load_config, now

STOP = set("""el la los las un una unos unas de del al y o a en con por para que se su sus es son
lo le les como mas pero sobre entre ya nos este esta estos estas ha han hay sera ser the of and to in
for on with is are its it from by at an as be new nuevo nueva primer primera tras ante hasta desde
juego juegos videojuego""".split())

def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", s)

def tokens(title):
    return {t for t in norm(title) if t not in STOP and len(t) > 2}

def similar(a, b, jac, min_shared):
    inter = a & b
    if len(inter) < min_shared:
        return False
    return len(inter) / len(a | b) >= jac

def cluster(cfg):
    con = connect(cfg)
    cutoff = now() - cfg["window_hours"] * 3600
    rows = con.execute(
        "SELECT * FROM articles WHERE published>=? ORDER BY published", (cutoff,)).fetchall()
    members = {}  # cluster_id -> [(id, tokens)]
    for r in rows:
        if r["cluster_id"]:
            members.setdefault(r["cluster_id"], []).append((r["id"], tokens(r["title"])))
    for r in rows:
        if r["cluster_id"]:
            continue
        tk = tokens(r["title"])
        best, best_score = None, 0
        for cid, ms in members.items():
            for _, mt in ms:
                if similar(tk, mt, cfg["cluster_jaccard"], cfg["cluster_min_shared"]):
                    score = len(tk & mt) / len(tk | mt)
                    if score > best_score:
                        best, best_score = cid, score
        if best is None:
            cur = con.execute("INSERT INTO clusters(created) VALUES(?)", (now(),))
            best = cur.lastrowid
        con.execute("UPDATE articles SET cluster_id=? WHERE id=?", (best, r["id"]))
        members.setdefault(best, []).append((r["id"], tk))
    con.commit()
    print(f"[cluster] {len(members)} grupos en ventana")

if __name__ == "__main__":
    cluster(load_config())
