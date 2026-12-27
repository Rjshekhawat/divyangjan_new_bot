import os, re, json, time, html, hashlib, datetime
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlparse, parse_qs, urljoin
import requests
from bs4 import BeautifulSoup

CRE_URL = "https://rciregistration.nic.in/rehabcouncil/CreCalendarnew.jsp"
QUERIES = ["दिव्यांग", "दिव्यांग योजना", "विशेष शिक्षा दिव्यांग",
           "पैरा खेल दिव्यांग", "भारतीय पुनर्वास परिषद"]
WORDS = re.compile(r"दिव्यांग|विकलांग|विशेष शिक्षा|विशेष शिक्षक|दृष्टिबाधित|दृष्टिहीन|"
                   r"मूक.?बधिर|श्रवण बाधित|ऑटिज|पैरालंपिक|पैरा खे|पैरा एथ|पुनर्वास परिषद")
TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
UA = {"User-Agent": "Mozilla/5.0"}
STATE = "state.json"

def load():
    if os.path.exists(STATE):
        with open(STATE) as f:
            return json.load(f)
    return {"cre": [], "news": [], "note_day": "", "note_no": 0, "cre_ready": False}

def save(s):
    s["news"] = s["news"][-1000:]
    with open(STATE, "w") as f:
        json.dump(s, f)

FOOTER = ("\n\n🔔 ऐसी ही News के लिए Follow ज़रूर करें 👇\n"
          "https://t.me/Special_Education_needs_news")

def api(method, **data):
    for field in ("text", "caption"):      # har post ke niche channel link
        if field in data:
            data[field] += FOOTER
    r = requests.post(f"https://api.telegram.org/bot{TOKEN}/{method}",
                      data={"chat_id": CHAT_ID, **data}, timeout=30)
    time.sleep(4)
    if not r.ok:
        raise RuntimeError(f"Telegram error: {r.text}")

def uid(*parts):
    return hashlib.md5("|".join(parts).lower().encode()).hexdigest()

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def today():
    return datetime.datetime.now(IST).date()

def since(s):
    """Jis din se bot chalu hua; usse pehle ka kuch nahi."""
    return datetime.date.fromisoformat(s.setdefault("since", str(today())))

def make_date(y, m, d):
    try:
        return datetime.date(int(y), int(m), int(d))
    except ValueError:
        return None

def fresh_news(text, s):
    try:
        t = parsedate_to_datetime(text).astimezone(IST)
    except (TypeError, ValueError):
        return False             # date nahi to news nahi
    return t.date() >= max(since(s), today() - datetime.timedelta(days=1))

def cre(s):
    r = requests.get(CRE_URL, headers=UA, timeout=90, verify=False)
    r.raise_for_status()
    rows = {}
    for tr in BeautifulSoup(r.text, "lxml").find_all("tr"):
        c = [" ".join(td.get_text(" ").split()) for td in tr.find_all("td", recursive=False)]
        if len(c) >= 11 and c[0].isdigit():
            rows[uid(c[1], c[2], c[5], c[6])] = c
    if not rows:
        raise RuntimeError("CRE rows nahi mili")
    if not s.get("base_cre"):    # pehli baar: sirf record, kuch nahi bhejna
        s["cre"] = list(set(s["cre"]) | set(rows))
        s["base_cre"] = True
        return save(s)
    for k in [k for k in rows if k not in s["cre"]][:15]:
        c = rows[k]
        m = re.match(r"(\d{2})-(\d{2})-(\d{4})", c[5])
        start = m and make_date(m[3], m[2], m[1])
        if start and start < today():          # nikal chuka program
            s["cre"].append(k)
            continue
        api("sendMessage", text=(
            f"🆕 Naya CRE Program\n\n📚 {c[2]}\n🏫 {c[1][:500]}\n\n📅 {c[5]}\n"
            f"💻 {c[6]} | {c[7]} | {c[8]}\n🗣 {c[3]}\n👥 {c[4][:300]}\n"
            f"💰 {c[9] or 'Page par nahi diya'}\n📞 {c[10]}\n\n🔗 {CRE_URL}")[:4000])
        s["cre"].append(k)
        save(s)

def rci(s):
    base = "https://rehabcouncil.nic.in/hi/"
    try:
        r = requests.get(base, headers=UA, timeout=90)
    except requests.exceptions.SSLError:
        r = requests.get(base, headers=UA, timeout=90, verify=False)
    r.raise_for_status()
    r.encoding = "utf-8"
    items = {}                      # title -> link
    for a in BeautifulSoup(r.text, "lxml").find_all("a", href=True):
        title = " ".join(a.get_text(" ").split()).removesuffix(" नई")
        link = urljoin(base, a["href"].split()[0])
        wanted = any(x in link for x in (".pdf", "/document/", "/form/", "/event/",
                     "/tender/", "/notice/", "advindex", "application.jsp"))
        if wanted and len(title) > 12 and (title not in items or ".pdf" in link):
            items[title] = link
    if not items:
        raise RuntimeError("RCI updates nahi mile")
    done = s.setdefault("rci", [])
    def date_of(link):          # PDF ke naam me YYYYMMDD hota hai
        m = re.search(r"/uploads/\d{4}/\d{2}/(\d{4})(\d{2})(\d{2})", link)
        return m and make_date(*m.groups())
    start = since(s)
    if not s.get("base_rci"):
        done.extend(uid(t) for t, l in items.items() if not (date_of(l) and date_of(l) >= start))
        s["base_rci"] = True
    new = [t for t in items if uid(t) not in done
           and not (date_of(items[t]) and date_of(items[t]) < start)]
    for t in new[:10]:              # baaki agle run me
        api("sendMessage", text=f"📢 RCI अपडेट\n\n{t}\n\n🔗 {items[t]}")
        done.append(uid(t))
        save(s)

SITES = {
    "DEPwD": ["https://depwd.gov.in/%e0%a4%a8%e0%a4%af%e0%a4%be-%e0%a4%95%e0%a5%8d%e0%a4%af%e0%a4%be-%e0%a4%b9%e0%a5%88-4/",
              "https://depwd.gov.in/en/whats-new-2/"],
    "MSJE": ["https://socialjustice.gov.in/whats-new/1493"],
}

def row_date(text):              # 16/12/2026 ya 19 Feb 2025
    for pat, fmt in ((r"\b\d{2}[/.-]\d{2}[/.-]\d{4}\b", "%d/%m/%Y"),
                     (r"\b\d{1,2} [A-Za-z]{3} \d{4}\b", "%d %b %Y")):
        m = re.search(pat, text)    # pehli date = publish date
        if m:
            try:
                return datetime.datetime.strptime(re.sub(r"[.-]", "/", m[0]), fmt).date()
            except ValueError:
                pass

def site_rows(url):
    try:
        r = requests.get(url, headers=UA, timeout=90)
    except requests.exceptions.SSLError:
        r = requests.get(url, headers=UA, timeout=90, verify=False)
    r.raise_for_status()
    r.encoding = "utf-8"
    out = []
    for tr in BeautifulSoup(r.text, "lxml").find_all("tr"):
        cells = [" ".join(td.get_text(" ").split()) for td in tr.find_all("td")]
        a = tr.find("a", href=True)
        date = row_date(" | ".join(cells))
        if a and date:
            out.append((max(cells, key=len), date, urljoin(url, a["href"])))
    return out

def govt(s):
    done, bad = s.setdefault("govt", []), []
    for name, urls in SITES.items():
        rows = []
        for url in urls:
            try:
                rows = site_rows(url)
            except requests.RequestException as e:
                print(name, "site error:", e)
            if rows:
                break
        if not rows:
            bad.append(name)
            continue
        new = [x for x in rows if since(s) <= x[1] <= today() and uid(name, x[0]) not in done]
        for title, date, link in new[:10]:
            api("sendMessage", text=(f"🏛 {name} अपडेट\n\n{title[:900]}\n\n"
                                     f"📅 {date:%d-%m-%Y}\n🔗 {link}"))
            done.append(uid(name, title))
            save(s)
    if bad:
        raise RuntimeError(f"list nahi mili: {bad}")

def news(s):
    count = 0
    for q in QUERIES:
        r = requests.get(f"https://www.bing.com/news/search?q={quote(q)}&format=rss&cc=in&setlang=hi&mkt=hi-IN",
                         headers=UA, timeout=30)
        r.raise_for_status()
        for item in ET.fromstring(r.content).iter("item"):
            f = {e.tag.split("}")[-1]: (e.text or "") for e in item}
            title = f.get("title", "")
            desc = BeautifulSoup(f.get("description", ""), "html.parser").get_text()
            key = uid(title)
            if not fresh_news(f.get("pubDate", ""), s) or key in s["news"] or not WORDS.search(title + " " + desc) \
                    or not re.search(r"[\u0900-\u097F]", title):
                continue
            link = parse_qs(urlparse(f.get("link", "")).query).get("url", [f.get("link", "")])[0]
            text = (f"📰 <b>{html.escape(title[:200])}</b>\n\n{html.escape(desc[:500])}\n\n"
                    f"स्रोत: {html.escape(f.get('Source', ''))}\n"
                    f"<a href=\"{html.escape(link)}\">पूरी खबर पढ़ें</a>")
            try:
                img = f.get("Image", "")
                if not img:
                    raise RuntimeError("no image")
                api("sendPhoto", photo=img + "&w=700", caption=text, parse_mode="HTML")
            except RuntimeError:
                api("sendMessage", text=text, parse_mode="HTML")
            s["news"].append(key)
            save(s)
            count += 1
            if count >= 5:
                return

def note(s):
    now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    today = str(now.date())
    if now.hour < 8 or s["note_day"] == today:
        return
    with open("notes.json", encoding="utf-8") as f:
        notes = json.load(f)
    n = notes[s["note_no"] % len(notes)]
    api("sendMessage", text=f"📖 Aaj ka Study Note\n\n{n['title']}\n\n{n['text']}")
    s["note_day"], s["note_no"] = today, s["note_no"] + 1
    save(s)

if __name__ == "__main__":
    state, failed = load(), []
    for job in (rci, cre, govt, news, note):      # ek fail ho to baaki chalte rahein
        try:
            job(state)
        except Exception as e:
            print(job.__name__, "error:", str(e).replace(TOKEN, "***"))
            failed.append(job.__name__)
    save(state)
    if failed:
        raise SystemExit(f"Fail: {failed}")
