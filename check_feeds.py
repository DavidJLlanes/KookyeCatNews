"""Comprueba los feeds de feeds.json. Uso: venv/bin/python check_feeds.py [solo-fallos]"""
import json, sys, socket, feedparser
socket.setdefaulttimeout(20)
feedparser.USER_AGENT = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
solo = sys.argv[1:] == ["solo-fallos"]
for f in json.load(open("feeds.json"))["feeds"]:
    p = feedparser.parse(f["url"])
    ok = bool(p.entries)
    if solo and ok: continue
    print(("OK   " if ok else "FALLA"), f["name"], len(p.entries), f["url"])
