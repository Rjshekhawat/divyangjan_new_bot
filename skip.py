# Ek hi baar chalana hai: purana sab "dekha hua" mark karta hai, kuch bhejta nahi
import os, time
os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("CHAT_ID", "x")

code = open("rcibot.py", encoding="utf-8").read()
if "def old(" not in code:      # aaj se pehle ki news rokne wala filter
    mark = 'if key in s["news"] or '
    assert mark in code and "def news(s):" in code, "rcibot.py alag hai"
    code = code.replace(mark, 'if old(f.get("pubDate", ""), s) or key in s["news"] or ')
    code = code.replace("def news(s):", '''def old(date, s):
    from email.utils import parsedate_to_datetime
    try:
        return parsedate_to_datetime(date).timestamp() < s.get("start", 0)
    except (TypeError, ValueError):
        return False

def news(s):''')
    open("rcibot.py", "w", encoding="utf-8").write(code)

import rcibot as b
b.api = lambda *a, **k: None    # Telegram par kuch nahi jayega

s = b.load()
s["start"] = time.time()
for job in (b.rci, b.cre, b.news):
    try:
        for _ in range(100):
            before = (len(s.get("rci", [])), len(s["cre"]), len(s["news"]), s["cre_ready"])
            job(s)
            if before == (len(s.get("rci", [])), len(s["cre"]), len(s["news"]), s["cre_ready"]):
                break
        print("✅", job.__name__, "ka purana data hata diya")
    except Exception as e:
        print("⚠️", job.__name__, "fail:", e)
b.save(s)
