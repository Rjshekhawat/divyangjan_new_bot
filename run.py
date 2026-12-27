import os, sys, json, time, subprocess, datetime
import requests

GAP = 3 * 60 * 60                      # 3 ghante
TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def clock(t):
    return t.strftime("%d-%m %I:%M %p")

def call(method, **data):
    try:
        return requests.post(f"https://api.telegram.org/bot{TOKEN}/{method}",
                             data={"chat_id": CHAT_ID, **data}, timeout=30).json()
    except Exception:
        return {"ok": False}

def status(text):
    """Channel me ek hi status message, har baar usi ko badalta hai."""
    try:
        with open("status.json") as f:
            mid = json.load(f)
        r = call("editMessageText", message_id=mid, text=text)
        if r.get("ok") or "not modified" in r.get("description", ""):
            return
        if "not found" not in r.get("description", ""):
            return
    except (OSError, ValueError):
        pass
    r = call("sendMessage", text=text, disable_notification=True)
    if r.get("ok"):
        with open("status.json", "w") as f:
            json.dump(r["result"]["message_id"], f)

while True:
    print(f"\n[{clock(datetime.datetime.now(IST))}] Check chal raha hai...", flush=True)
    ok = subprocess.run([sys.executable, "-W", "ignore", "rcibot.py"]).returncode == 0
    now = datetime.datetime.now(IST)
    nxt = now + datetime.timedelta(seconds=GAP)
    result = "✅ Sab theek" if ok else "⚠️ Kuch error aaya, Termux dekhein"
    status(f"🤖 Bot Status\n\n{result}\n🕒 Pichhla check: {clock(now)}\n⏭ Agla check: {clock(nxt)}")
    print(result)
    end = time.time() + GAP
    while time.time() < end:
        m = int((end - time.time()) // 60) + 1
        print(f"\r⏳ Agla check {m} minute baad ({nxt:%I:%M %p})   ", end="", flush=True)
        time.sleep(min(60, max(1, end - time.time())))
