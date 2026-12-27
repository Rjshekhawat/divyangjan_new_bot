# Har 10 minute check, har 1 minute ek post
import json, re, time, datetime
import rcibot as b

assert hasattr(b, "FOOTER") and hasattr(b, "govt"), "Pehle followbot.py ko rcibot.py naam se copy karein"
send = b.api
QUEUE, LOG = "queue.json", "notes_log.json"
DISABILITY = re.compile(r"disab|divyang|दिव्यांग|deaf|blind|autis|braille|rehabilitation", re.I)

NOTES = """RPwD Act 2016|19 अप्रैल 2017 से लागू; 21 प्रकार की दिव्यांगताएँ।
Benchmark Disability|कम से कम 40% निर्दिष्ट दिव्यांगता।
आरक्षण|सरकारी नौकरी में 4% और सरकारी/सहायता प्राप्त उच्च शिक्षा संस्थानों में कम से कम 5% सीटें।
निःशुल्क शिक्षा|Benchmark disability वाले बच्चों को 6 से 18 वर्ष तक।
RCI|RCI Act 1992; 1993 से वैधानिक निकाय। पुनर्वास कोर्स और CRR देखता है।
National Trust Act 1999|Autism, Cerebral Palsy, बौद्धिक और बहु-दिव्यांगता के लिए।
UNCRPD|2006 में अपनाया गया; भारत ने 2007 में अनुमोदन किया।
Braille|6 dots का cell; स्पर्श से पढ़ी जाने वाली लिपि।
IEP|हर बच्चे के लिए लक्ष्य, सहायता और मूल्यांकन की अलग योजना।
UDL|Engagement, Representation और Action-Expression के कई तरीके।
Task Analysis|बड़े काम को छोटे क्रमवार चरणों में बाँटकर सिखाना।
Token Economy|सही व्यवहार पर token, जिसे बाद में इनाम से बदला जाता है।
Dyslexia|पढ़ने और शब्द पहचानने में विशेष कठिनाई।
Dysgraphia|लिखने में विशेष कठिनाई।
Dyscalculia|संख्या और गणित समझने में विशेष कठिनाई।
Autism|सामाजिक संवाद में अंतर तथा दोहराव वाले व्यवहार या सीमित रुचियाँ।
ISL|भारतीय सांकेतिक भाषा की अपनी व्याकरण है। ISLRTC नई दिल्ली में है।
राष्ट्रीय संस्थान|NIEPVD देहरादून, NIEPID सिकंदराबाद, AYJNISHD मुंबई।
ADIP योजना|पात्र दिव्यांगजनों को सहायक उपकरण के लिए सहायता।
UDID|दिव्यांगजनों के लिए विशिष्ट पहचान पत्र।
सुगम्य भारत अभियान|3 दिसंबर 2015 को शुरू हुआ।
महत्वपूर्ण दिवस|4 जनवरी Braille, 21 मार्च Down Syndrome, 2 अप्रैल Autism।
महत्वपूर्ण दिवस|23 सितंबर सांकेतिक भाषा, 15 अक्टूबर White Cane, 3 दिसंबर दिव्यांगजन दिवस।""".split("\n")

def read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default

def write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

def enqueue(method, **data):
    text = data.get("text", "")
    if text.startswith("🏛 MSJE") and not DISABILITY.search(text):
        return
    write(QUEUE, read(QUEUE, []) + [[method, data]])

def check():
    b.api = enqueue
    state = b.load()
    for job in (b.rci, b.cre, b.govt, b.news):
        try:
            job(state)
        except Exception as e:
            print(job.__name__, "error:", str(e).replace(b.TOKEN, "***"))
    b.save(state)
    b.api = send

def post():
    queue = read(QUEUE, [])
    if queue:
        method, data = queue[0]
        try:
            send(method, **dict(data))
        except RuntimeError as e:
            if "Too Many Requests" in str(e):
                return
            print("Telegram:", e)
            if method == "sendPhoto":      # photo na chale to sirf text
                queue[0] = ["sendMessage", {"text": data["caption"], "parse_mode": "HTML"}]
            elif "Bad Request" in str(e):
                queue.pop(0)
        else:
            queue.pop(0)
        return write(QUEUE, queue)
    day = str(b.today())                   # khabar nahi to note
    log = read(LOG, {})
    n = log.get(day, 0)
    if n < len(NOTES):                     # ek din me koi note dobara nahi
        title, text = NOTES[n].split("|")
        send("sendMessage", text=f"📖 Study Note\n\n{title}\n\n{text}")
        write(LOG, {day: n + 1})

last = 0
while True:
    start = time.time()
    try:
        if start - last >= 600:
            last = start
            check()
            print(datetime.datetime.now(b.IST).strftime("%I:%M %p"), "check hua, queue:", len(read(QUEUE, [])))
        post()
    except Exception as e:
        print("error:", str(e).replace(b.TOKEN, "***"))
    time.sleep(max(1, 60 - (time.time() - start)))
