import json, feedparser
for f in json.load(open("feeds.json"))["feeds"]:
    p = feedparser.parse(f["url"])
    print(("OK  " if p.entries else "FALLA"), f["name"], len(p.entries), f["url"])
