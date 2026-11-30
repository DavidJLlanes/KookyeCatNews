import json, feedparser
feedparser.USER_AGENT = "KookyeCatNewsBot/1.0 (+https://kookyecat.es)"
for f in json.load(open("feeds.json"))["feeds"]:
    p = feedparser.parse(f["url"])
    print(("OK  " if p.entries else "FALLA"), f["name"], len(p.entries), f["url"])
