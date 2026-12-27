import os, re
os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("CHAT_ID", "x")
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote
import hindibot as b

# Telegram par kuch nahi bhejta, sirf screen par dikhata hai
for q in b.QUERIES:
    try:
        r = requests.get(f"https://www.bing.com/news/search?q={quote(q)}&format=rss&cc=in&setlang=hi&mkt=hi-IN",
                         headers=b.UA, timeout=30)
        items = list(ET.fromstring(r.content).iter("item"))
    except Exception as e:
        print(q, "-> error:", e)
        continue
    good = []
    for i in items:
        f = {e.tag.split("}")[-1]: (e.text or "") for e in i}
        t = f.get("title", "")
        if re.search(r"[\u0900-\u097F]", t) and b.WORDS.search(t + " " + f.get("description", "")):
            good.append((t, bool(f.get("Image"))))
    print(f"\n{q}: kul {len(items)}, Hindi kaam ki {len(good)}")
    for t, img in good[:3]:
        print(" -", t[:80], "[photo]" if img else "")
