import os, json, time, hashlib
import requests
from bs4 import BeautifulSoup

URL = "https://rciregistration.nic.in/rehabcouncil/CreCalendarnew.jsp"
TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]   # jaise @aapka_channel
STATE = "seen.json"

def fetch():
    r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
    r.raise_for_status()
    items = {}
    for tr in BeautifulSoup(r.text, "lxml").find_all("tr"):
        c = [" ".join(td.get_text(" ").split()) for td in tr.find_all("td", recursive=False)]
        if len(c) < 11 or not c[0].isdigit():
            continue
        # S.No aur seats badalte rehte hain, isliye ID me nahi
        key = hashlib.md5("|".join([c[1], c[2], c[5], c[6]]).encode()).hexdigest()
        items[key] = c
    return items

def send(text):
    r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                      data={"chat_id": CHAT_ID, "text": text[:4000]}, timeout=30)
    if not r.ok:
        # token wali URL log me na aaye
        raise RuntimeError(f"Telegram error: {r.text}")

def message(c):
    who = c[4] if len(c[4]) < 300 else c[4][:300] + "..."
    fee = c[9] or "Page par nahi diya"
    return (f"🆕 Naya CRE Program\n\n📚 {c[2]}\n🏫 {c[1]}\n\n"
            f"📅 {c[5]}\n💻 {c[6]} | {c[7]} | {c[8]}\n🗣 {c[3]}\n"
            f"👥 {who}\n💰 {fee}\n📞 {c[10]}\n\n🔗 {URL}")

def save(seen):
    with open(STATE, "w") as f:
        json.dump(sorted(seen), f)

items = fetch()
if not items:
    raise SystemExit("Koi CRE row nahi mili: site band hai ya layout badal gaya")

if not os.path.exists(STATE):   # pehli baar: purane sab record, spam nahi
    send(f"✅ CRE alert chalu. Abhi {len(items)} program list me hain; ab sirf naye aayenge.")
    save(items)
else:
    with open(STATE) as f:
        seen = set(json.load(f))
    new = [k for k in items if k not in seen]
    for k in new[:30]:          # ek baar me max 30, baaki agli baar
        send(message(items[k]))
        seen.add(k)
        save(seen)
        time.sleep(4)
    print("New:", len(new))
