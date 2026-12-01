"""Panel de contenido, coste y afiliación (complementa a deploy/stats.sh, que analiza el tráfico del servidor).

  python3 stats.py            informe general
  python3 stats.py review [N] muestra aleatoria de N noticias publicadas (7 días) para revisar a mano (indica si son v1 o v2)
"""
import json, os, random, sqlite3, sys, time
from db import load_config

PRICES = {  # USD por millón de tokens (entrada, entrada en caché, salida); ajústalos a tu tarifa
    "deepseek": (0.27, 0.07, 1.10),
    "claude": (3.0, 0.3, 15.0),
}

def _price(model):
    return PRICES["claude" if "claude" in (model or "") else "deepseek"]

def llm(cfg, days=30):
    p = os.path.join(os.path.dirname(cfg["db_path"]) or ".", "llm_usage.jsonl")
    lim = time.time() - days * 86400
    agg = {}
    try:
        for ln in open(p, encoding="utf-8"):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r["t"] < lim: continue
            a = agg.setdefault(r["role"], [0, 0, 0, 0.0])
            pi, pc, po = _price(r.get("model"))
            hit = min(r.get("hit", 0), r["in"])
            a[0] += 1; a[1] += r["in"]; a[2] += r["out"]
            a[3] += ((r["in"] - hit) * pi + hit * pc + r["out"] * po) / 1e6
    except OSError:
        pass
    return agg

def main():
    cfg = load_config(os.environ.get("GAMENEWS_CONFIG", "config.json"))
    if len(sys.argv) > 1 and sys.argv[1] == "review":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        con = sqlite3.connect(cfg["db_path"]); con.row_factory = sqlite3.Row
        rows = con.execute("select slug,title,coalesce(wv,'v1') wv from stories where status='published' and published_at>? ", (time.time() - 7 * 86400,)).fetchall()
        print(f"Revisa estas {min(n, len(rows))} noticias (de {len(rows)} de la última semana) contra sus fuentes:\n")
        for r in random.sample(rows, min(n, len(rows))):
            print(f"  {cfg['base_url'].rstrip('/')}/noticias/{r['slug']}/\n    [{r['wv']}] {r['title']}")
        print("\nSi alguna falla: python3 run.py unpublish <slug>.")
        return
    con = sqlite3.connect(cfg["db_path"])
    print("== Noticias ==")
    for lbl, d in (("24 h", 1), ("7 días", 7), ("30 días", 30)):
        n = con.execute("select count(*) from stories where status='published' and published_at>?", (time.time() - d * 86400,)).fetchone()[0]
        print(f"  publicadas {lbl}: {n}")
    print("  clusters (7 días):", ", ".join(f"{s}={n}" for s, n in con.execute("select status,count(*) from clusters group by status")))
    print("\n== Redactor (7 días): v1 clásico / v2 nuevo ==")
    for wv, n, words, op in con.execute("select coalesce(wv,'v1'),count(*),avg(length(body)-length(replace(body,' ',''))+1),sum(opinion is not null and opinion!='') "
                                        "from stories where status='published' and published_at>? group by coalesce(wv,'v1')", (time.time() - 7 * 86400,)):
        print(f"  {wv}: {n} noticias, media {words:.0f} palabras, con «Lo que pensamos»: {op}")
    try:
        rj = [json.loads(x) for x in open(os.path.join(os.path.dirname(cfg["db_path"]) or ".", "rejects.log"), encoding="utf-8")]
        rj = [x for x in rj if x["t"] > time.time() - 7 * 86400]
        v2 = [x for x in rj if str(x.get("reason", "")).startswith("v2:")]
        print(f"  rechazos 7 días: {len(rj)} (de ellos fallos del v2: {len(v2)}; ahí la noticia cae al redactor clásico)")
        for x in v2[-3:]:
            print("    ·", x["reason"][:130])
    except OSError:
        pass
    print("\n== IA (30 días) ==")
    tot = 0.0
    for role, (n, i, o, c) in sorted(llm(cfg).items()):
        print(f"  {role:10} {n:5} llamadas  {i/1e6:6.2f}M in  {o/1e6:5.2f}M out  ~{c:6.2f} USD"); tot += c
    print(f"  total ~{tot:.2f} USD (precios en stats.PRICES)" if tot else "  sin datos todavía (se registran desde esta versión)")
    print("\n== Datos externos ==")
    d = os.path.dirname(cfg["db_path"]) or "."
    for f in ("steam.json", "igdb.json", "free.json", "opencritic.json"):
        pth = os.path.join(d, f)
        print(f"  {f:16}", f"actualizado hace {(time.time() - os.path.getmtime(pth)) / 3600:.1f} h" if os.path.exists(pth) else "NO existe")
    print("\n== Clics de compra (14 días) ==")
    ip = os.path.join(d, "interact.db")
    try:
        ic = sqlite3.connect(ip)
        day = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 14 * 86400))
        rows = ic.execute("select store,sum(n) from aff where day>=? group by store", (day,)).fetchall()
        print("  " + (", ".join(f"{s}: {n}" for s, n in rows) if rows else "ninguno todavía"))
        for pth, n in ic.execute("select path,sum(n) c from aff where day>=? group by path order by c desc limit 8", (day,)):
            print(f"   {n:4}  {pth}")
    except sqlite3.Error:
        print("  sin datos todavía")

if __name__ == "__main__":
    main()
