#!/usr/bin/env python3
"""Uso:
  python3 run.py                 # ingesta -> agrupar -> redactar -> publicar
  python3 run.py list            # últimas noticias, rechazadas y retenidas
  python3 run.py show SLUG       # texto completo y fuentes de una noticia (basta el principio del slug)
  python3 run.py redo SLUG|all   # retira y vuelve a redactar con las reglas actuales
  python3 run.py seo             # avisos SEO por noticia (title/description, imágenes, longitud)
  python3 run.py requeue         # devuelve a la cola los clusters rechazados
  python3 run.py unpublish SLUG  # retira una noticia y regenera el sitio
  python3 run.py settext SLUG FICHERO.json  # sustituye título, entradilla y texto de una noticia por los de un JSON (ver fixes/) y regenera
  python3 run.py comments on|off|status  # activa o desactiva los comentarios (Remark42) y regenera el sitio
  python3 run.py thin            # noticias publicadas «finas» (muy cortas o con relleno sobre lo que las fuentes no dicen)
  python3 run.py thin redo       # las retira y las devuelve a la cola: se reescriben con las reglas actuales o se descartan
  python3 run.py rumores         # rumores publicados y su estado (pendiente / confirmado / desmentido)
  python3 run.py resolve SLUG si|no   # marca un rumor como confirmado (si) o desmentido (no) y regenera el sitio
  python3 run.py unresolve SLUG  # quita la resolución de un rumor
Pausa de emergencia: crea un archivo llamado PAUSE en esta carpeta."""
import json, os, sys
from db import connect, load_config
import ingest, cluster, write, publish, comments

def main():
    cfg = load_config(os.environ.get("GAMENEWS_CONFIG", "config.json"))
    feeds = os.environ.get("GAMENEWS_FEEDS", "feeds.json")
    args = sys.argv[1:]
    con = connect(cfg)
    if args[:1] == ["list"]:
        for s in con.execute("SELECT slug,status,rumor FROM stories ORDER BY id DESC LIMIT 30"):
            print(f"{s['status']:10} {'R' if s['rumor'] else ' '} {s['slug']}")
        print("--- no publicados ---")
        for c in con.execute("SELECT id,status,reason FROM clusters WHERE status IN ('held','rejected','duplicate','skipped') ORDER BY id DESC LIMIT 30"):
            print(f"cluster {c['id']:5} {c['status']:9} {c['reason']}")
        return
    if args[:1] == ["seo"]:
        import seo as _seo
        bad = 0
        for s in con.execute("SELECT * FROM stories WHERE status='published' ORDER BY published_at DESC").fetchall():
            probs = _seo.lint_story(dict(s), cfg["site_name"])
            if probs:
                bad += 1; print(f"{s['slug'][:60]:60} " + "; ".join(probs))
        print(f"{bad} noticias con avisos SEO"); return
    if args[:1] == ["rumores"]:
        for s in con.execute("SELECT slug,outcome,published_at FROM stories WHERE status='published' AND rumor=1 ORDER BY published_at DESC"):
            print(f"{({'si': 'CONFIRMADO', 'no': 'DESMENTIDO'}).get(s['outcome'], 'pendiente'):11} {s['slug']}")
        return
    if args[:1] in (["resolve"], ["unresolve"]) and len(args) >= 2:
        rows = con.execute("SELECT slug FROM stories WHERE status='published' AND rumor=1 AND slug LIKE ?", (args[1] + "%",)).fetchall()
        if len(rows) != 1:
            print("coincidencias:", [x["slug"] for x in rows] or "ninguna", "- indica un slug de rumor que coincida con uno solo"); return
        val = None
        if args[0] == "resolve":
            if len(args) != 3 or args[2] not in ("si", "no"):
                print("uso: run.py resolve SLUG si|no"); return
            val = args[2]
        con.execute("UPDATE stories SET outcome=? WHERE slug=?", (val, rows[0]["slug"]))
        con.commit(); publish.build(cfg); print(f"{rows[0]['slug']}: {val or 'sin resolver'}"); return
    if args[:1] == ["requeue"]:
        n = con.execute("UPDATE clusters SET status='new', reason=NULL WHERE status='rejected'").rowcount
        con.commit(); print(f"{n} clusters rechazados vuelven a la cola"); return
    if args[:1] == ["show"] and len(args) == 2:
        r = con.execute("SELECT title,dek,body,sources FROM stories WHERE slug LIKE ?", (args[1] + "%",)).fetchone()
        if not r: print("no encontrada"); return
        import json as _j
        print(r["title"], "\n", r["dek"], "\n\n", r["body"], "\n\nFuentes:")
        for x in _j.loads(r["sources"]): print(" -", x["name"], x["url"])
        return
    if args[:1] == ["redo"] and len(args) == 2:
        rows = con.execute("SELECT slug,cluster_id FROM stories WHERE status='published'" +
                           ("" if args[1] == "all" else " AND slug LIKE ?"),
                           () if args[1] == "all" else (args[1] + "%",)).fetchall()
        if not rows:
            print("ninguna noticia publicada coincide con ese slug"); return
        for r in rows:
            con.execute("DELETE FROM stories WHERE slug=?", (r["slug"],))
            con.execute("UPDATE clusters SET status='new', reason=NULL WHERE id=?", (r["cluster_id"],))
        con.commit(); publish.build(cfg)
        print(f"{len(rows)} noticias retiradas; se volverán a redactar en las próximas ejecuciones"); return
    if args[:1] == ["thin"]:
        minw = int(cfg.get("thin_min_words", 110))
        bad = []
        for r_ in con.execute("SELECT slug,title,body,cluster_id,COALESCE(wv,'v1') wv FROM stories WHERE status='published' ORDER BY published_at DESC").fetchall():
            wc = len(r_["body"].split())
            m = write.FILLER_META.search(r_["body"])
            if wc < minw or m:
                bad.append((r_, wc, m.group(0) if m else ""))
        if not bad:
            print("ninguna noticia publicada es fina"); return
        for r_, wc, m in bad:
            print(f"{wc:4d} palabras [{r_['wv']}] {r_['slug'][:58]}" + (f"  · relleno: «{m}»" if m else ""))
        if args[1:] == ["redo"]:
            for r_, _, _ in bad:
                con.execute("DELETE FROM stories WHERE slug=?", (r_["slug"],))
                con.execute("UPDATE clusters SET status='new', reason=NULL WHERE id=?", (r_["cluster_id"],))
            con.commit(); publish.build(cfg)
            print(f"\n{len(bad)} noticias retiradas y devueltas a la cola: se reescribirán con las reglas actuales o se descartarán")
        else:
            print(f"\n{len(bad)} noticias finas (menos de {minw} palabras o con relleno). Para retirarlas y reescribirlas: python3 run.py thin redo")
        return
    if args[:1] == ["comments"] and len(args) == 2 and args[1] in ("on", "off", "status"):
        fp = comments.flag_path(cfg)
        if args[1] == "on":
            open(fp, "w").close(); publish.build(cfg)
        elif args[1] == "off":
            os.path.exists(fp) and os.remove(fp); publish.build(cfg)
        c = comments.conf(cfg)
        print("comentarios:", f"ACTIVOS ({c['host']})" if c else "desactivados"); return
    if args[:1] == ["settext"] and len(args) == 3:
        rows = con.execute("SELECT slug FROM stories WHERE status='published' AND slug LIKE ?", (args[1] + "%",)).fetchall()
        if len(rows) != 1:
            print("coincidencias:", [r["slug"] for r in rows] or "ninguna", "- indica un slug que coincida con una sola"); return
        with open(args[2], encoding="utf-8") as f:
            d = json.load(f)
        if not all(str(d.get(k, "")).strip() for k in ("title", "dek", "body")):
            print("el JSON necesita title, dek y body"); return
        con.execute("UPDATE stories SET title=?, dek=?, body=?, seo_title=?, meta=?, opinion=NULL, wv='manual' WHERE slug=?",
                    (d["title"].strip(), d["dek"].strip(), d["body"].strip(), d.get("seo_title"), d.get("meta"), rows[0]["slug"]))
        con.commit(); publish.build(cfg)
        print("texto sustituido en", rows[0]["slug"]); return
    if args[:1] == ["unpublish"] and len(args) == 2:
        rows = con.execute("SELECT slug FROM stories WHERE status='published' AND slug LIKE ?", (args[1] + "%",)).fetchall()
        if len(rows) != 1:
            print("coincidencias:", [r["slug"] for r in rows] or "ninguna", "- indica un slug que coincida con una sola"); return
        con.execute("UPDATE stories SET status='unpublished' WHERE slug=?", (rows[0]["slug"],))
        con.commit(); publish.build(cfg); return
    try:
        os.nice(10)            # la generación cede CPU a Nginx: la web no debe notarla
    except (AttributeError, OSError):
        pass
    if os.path.exists("PAUSE"):
        print("PAUSE presente: no se publica nada"); return
    ingest.ingest(cfg, feeds)
    cluster.cluster(cfg)
    write.run(cfg)
    try:
        import steam; steam.refresh(cfg)
    except Exception as ex:
        print("[steam]", ex)
    try:
        import freeapis
        freeapis.refresh(cfg)     # Epic, GamerPower, FreeToGame, Twitch y jugadores de Steam (cada fuente con su caducidad)
    except Exception as ex:
        print("[free]", ex)
    try:
        import itad
        itad.refresh(cfg)         # mínimos históricos de precio (solo si hay ITAD_API_KEY)
    except Exception as ex:
        print("[itad]", ex)
    try:
        import opencritic, sqlite3 as _sq
        if opencritic.key():
            _c = _sq.connect(cfg["db_path"])
            _names = [g for (j,) in _c.execute("SELECT games FROM stories WHERE status='published' ORDER BY published_at DESC LIMIT 60") for g in json.loads(j or "[]")]
            _c.close(); opencritic.refresh(cfg, _names)
    except Exception as ex:
        print("[opencritic]", ex)
    try:
        import igdb, sqlite3
        igdb.refresh(cfg)
        if igdb.creds():
            con = sqlite3.connect(cfg["db_path"])
            names = [g for (j,) in con.execute("SELECT games FROM stories WHERE status='published' ORDER BY published_at DESC LIMIT 200") for g in json.loads(j or "[]")]
            con.close(); igdb.lookup(cfg, names)
    except Exception as ex:
        print("[igdb]", ex)
    publish.build(cfg)

if __name__ == "__main__":
    main()
