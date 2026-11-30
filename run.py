#!/usr/bin/env python3
"""Uso:
  python3 run.py                 # ingesta -> agrupar -> redactar -> publicar
  python3 run.py list            # últimas noticias, rechazadas y retenidas
  python3 run.py unpublish SLUG  # retira una noticia y regenera el sitio
Pausa de emergencia: crea un archivo llamado PAUSE en esta carpeta."""
import os, sys
from db import connect, load_config
import ingest, cluster, write, publish

def main():
    cfg = load_config(os.environ.get("GAMENEWS_CONFIG", "config.json"))
    feeds = os.environ.get("GAMENEWS_FEEDS", "feeds.json")
    args = sys.argv[1:]
    con = connect(cfg)
    if args[:1] == ["list"]:
        for s in con.execute("SELECT slug,status,rumor FROM stories ORDER BY id DESC LIMIT 30"):
            print(f"{s['status']:10} {'R' if s['rumor'] else ' '} {s['slug']}")
        print("--- no publicados ---")
        for c in con.execute("SELECT id,status,reason FROM clusters WHERE status IN ('held','rejected') ORDER BY id DESC LIMIT 30"):
            print(f"cluster {c['id']:5} {c['status']:9} {c['reason']}")
        return
    if args[:1] == ["unpublish"] and len(args) == 2:
        con.execute("UPDATE stories SET status='unpublished' WHERE slug=?", (args[1],))
        con.commit(); publish.build(cfg); return
    if os.path.exists("PAUSE"):
        print("PAUSE presente: no se publica nada"); return
    ingest.ingest(cfg, feeds)
    cluster.cluster(cfg)
    write.run(cfg)
    publish.build(cfg)

if __name__ == "__main__":
    main()
