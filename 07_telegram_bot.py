"""
=============================================================
🤖 SMARTBOT ULTRA v4.0 — Barcha Agentlar Birlashtirildi
=============================================================

✅ 04 — Coding Agent: kod yozadi, debug, loyiha yaratadi
✅ 05 — Self-Learning Agent: web izlaydi, RAG, o'rganadi
✅ 06 — Autonomous Agent: rejalashtiradi, murakkab vazifalar
✅ Groq API (Llama 3.3 70B) — tez, GPU siz ishlaydi
✅ Semantic Search (RAG)
✅ Harvester fon rejimida ishlaydi
✅ 7 ta rejim: Suhbat, Kodchi, Qidiruvchi, O'rgatuvchi, Avtonom, Hacker, Tadqiqot

pip install python-telegram-bot==21.6 groq duckduckgo-search
     sentence-transformers wikipedia-api requests beautifulsoup4 numpy httpx==0.27.2
"""

import os, re, json, asyncio, subprocess, sys, tempfile
import hashlib, random, time, logging
import numpy as np
from datetime import datetime
from threading import Thread

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger(__name__)

print("📦 SmartBot Ultra v4.0 yuklanmoqda...")

# ══════════════════════════════════════════════════════════
# SOZLAMALAR
# ══════════════════════════════════════════════════════════
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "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")
BOT_TOKEN    = os.getenv("BOT_TOKEN",    "8667433259:AAHQ-Mqqt-t0e-J3-VUYkdHIgdcBkeWIn0o")
MEMORY_FILE  = os.getenv("MEMORY_FILE",  "bot_memory.json")

MODELS = {
    "llama":   "llama-3.3-70b-versatile",
    "mixtral": "mixtral-8x7b-32768",
    "gemma":   "gemma2-9b-it",
}
DEFAULT_MODEL = "llama"

# ══════════════════════════════════════════════════════════
# GROQ AI
# ══════════════════════════════════════════════════════════
from groq import Groq
groq_client = Groq(api_key=GROQ_API_KEY)

def ask_ai(prompt, system=None, model=None, max_tokens=2048, temp=0.7):
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.append({"role": "user", "content": prompt})
    try:
        r = groq_client.chat.completions.create(
            model=MODELS.get(model or DEFAULT_MODEL),
            messages=msgs, max_tokens=max_tokens, temperature=temp,
        )
        return r.choices[0].message.content.strip()
    except Exception as e:
        return f"❌ AI xatolik: {str(e)[:300]}"

print("✅ Groq AI tayyor!")

# ══════════════════════════════════════════════════════════
# EMBEDDING + RAG
# ══════════════════════════════════════════════════════════
from sentence_transformers import SentenceTransformer
print("🧠 Embedding modeli yuklanmoqda...")
embed_model = SentenceTransformer("all-MiniLM-L6-v2")

knowledge_base = []
kb_matrix      = None

def text_hash(t): return hashlib.sha256(t.encode()).hexdigest()[:16]

def _rebuild_matrix():
    global kb_matrix
    vecs = [np.array(i["embedding"], np.float32) for i in knowledge_base if i.get("embedding")]
    if vecs:
        m = np.vstack(vecs)
        norms = np.linalg.norm(m, axis=1, keepdims=True) + 1e-12
        kb_matrix = m / norms
    else:
        kb_matrix = None

def load_kb():
    global knowledge_base
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                knowledge_base = json.load(f)
            _rebuild_matrix()
            print(f"📥 {len(knowledge_base)} ta bilim yuklandi!")
            return
        except Exception as e:
            log.warning(f"KB yuklash xato: {e}")
    starter = [
        "Python — yuqori darajadagi dasturlash tili.",
        "SQL injection — web ilovalaridagi xavfli zaiflik.",
        "Kali Linux — penetration testing uchun Linux distributivi.",
        "O'zbekiston poytaxti Toshkent shahridir.",
        "Groq — ultra tez LLM inference platformasi.",
        "Docker — ilovalarni konteynerda paketlash texnologiyasi.",
        "Git — kod o'zgarishlarini kuzatish tizimi.",
    ]
    for t in starter:
        _add_to_kb_sync(t, "builtin")
    print("📥 Boshlang'ich bilimlar o'rnatildi!")

def _save_kb():
    tmp = MEMORY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(knowledge_base, f, ensure_ascii=False, indent=2)
    os.replace(tmp, MEMORY_FILE)

def _add_to_kb_sync(text, source="user"):
    global knowledge_base
    h = text_hash(text)
    if any(i.get("id") == h for i in knowledge_base):
        return False
    emb = embed_model.encode([text])[0].tolist()
    knowledge_base.append({
        "id": h, "text": text, "embedding": emb,
        "source": source, "time": datetime.now().isoformat()
    })
    _rebuild_matrix()
    try: _save_kb()
    except: pass
    return True

def semantic_search(query, top_k=5):
    if kb_matrix is None or not knowledge_base:
        return []
    q = embed_model.encode([query])[0].astype(np.float32)
    q /= (np.linalg.norm(q) + 1e-12)
    scores = kb_matrix @ q
    idxs = np.argsort(scores)[::-1][:top_k]
    return [knowledge_base[i]["text"] for i in idxs if scores[i] > 0.2]

load_kb()

# ══════════════════════════════════════════════════════════
# WEB QIDIRUV
# ══════════════════════════════════════════════════════════
def web_search_sync(query, n=4):
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=n))
    except Exception as e:
        return [{"title": "Xato", "body": str(e), "href": ""}]

async def web_search(query, n=4):
    return await asyncio.to_thread(web_search_sync, query, n)

# ══════════════════════════════════════════════════════════
# KOD BAJARISH — 04-Agent
# ══════════════════════════════════════════════════════════
_tmp = tempfile.mkdtemp()

def run_code_sync(code, timeout=20):
    fp = os.path.join(_tmp, "run.py")
    with open(fp, "w", encoding="utf-8") as f:
        f.write(code)
    try:
        r = subprocess.run(
            [sys.executable, fp], capture_output=True,
            text=True, timeout=timeout, cwd=_tmp
        )
        return {"ok": r.returncode == 0, "out": r.stdout[:2000], "err": r.stderr[:800]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "out": "", "err": f"Timeout ({timeout}s)"}
    except Exception as e:
        return {"ok": False, "out": "", "err": str(e)}

async def run_code(code):
    return await asyncio.to_thread(run_code_sync, code)

def extract_code(text):
    if "```python" in text:
        return text.split("```python")[1].split("```")[0].strip()
    if "```" in text:
        return text.split("```")[1].split("```")[0].strip()
    return text.strip()

# ══════════════════════════════════════════════════════════
# FOYDALANUVCHI HOLATI
# ══════════════════════════════════════════════════════════
user_histories = {}
user_modes     = {}

def get_mode(uid): return user_modes.get(uid, "suhbat")
def set_mode(uid, m): user_modes[uid] = m
def get_history(uid): return user_histories.setdefault(uid, [])[-10:]

MODE_NAMES = {
    "suhbat":     "💬 Suhbat",
    "kodchi":     "💻 Kodchi",
    "qidiruvchi": "🔍 Qidiruvchi",
    "orgatuvchi": "🎓 O'rgatuvchi",
    "avtonom":    "🤖 Avtonom",
    "hacker":     "🔐 Hacker",
    "tadqiqot":   "🔬 Tadqiqot",
}

SYSTEM_PROMPTS = {
    "suhbat": """Sen SmartBot — aqlli O'zbek AI yordamchisi.
Har doim O'ZBEK tilida javob ber. Qisqa, aniq, foydali bo'l. Emoji ishlatish mumkin.""",

    "kodchi": """Sen professional dasturchi AI agentsan (04-Coding Agent).
- O'ZBEK tilida tushuntir, kod inglizcha bo'lishi mumkin
- To'liq ishlaydigan kod yoz, auto-debug qil
- Python, JS, HTML, SQL, Bash, Go, Rust — barchasi
- Loyiha yaratishda fayl tuzilmasini ko'rsat""",

    "qidiruvchi": """Sen web qidiruvchi va tahlilchi AI agentsan (05-Agent).
- O'ZBEK tilida javob ber
- Internetdan topilgan ma'lumotni tahlil qil
- Faktlarni aniq va to'liq ber, manbani ko'rsat""",

    "orgatuvchi": """Sen professor darajasidagi AI o'qituvchisan (05-Agent).
- O'ZBEK tilida chuqur va batafsil o'rgat
- Bosqichma-bosqich tushuntir, misollar ber
- Amaliy mashqlar taklif qil""",

    "avtonom": """Sen avtonom AI agentsan (06-Agent) — ReAct pattern.
- Murakkab vazifalarni qadamlarga bo'lib bajara olasan
- Rejalashtir → Qidir → Tahlil → Natija
- O'ZBEK tilida javob ber
- Har qadam uchun fikrlash jarayonini ko'rsat""",

    "hacker": """Sen kiberxavfsizlik mutaxassisi va etik hackerson (04+06 Agent).
- O'ZBEK tilida tushuntir
- Penetration testing, CTF, OSINT, hacking texnikalarini batafsil tushuntir
- Kod va skriptlar yoz (scanner, exploit, tool)
- Amaliy misollar: Kali Linux, Metasploit, Nmap, Burp Suite, Wireshark
- SQL injection, XSS, buffer overflow, reverse engineering — hammasi""",

    "tadqiqot": """Sen ilmiy tadqiqotchi AI agentsan (05+06 Agent).
- Mavzuni chuqur tadqiq qil, ko'p manbalardan ma'lumot to'pla
- O'ZBEK tilida strukturali hisobot taqdim et
- Kirish → Asosiy qism → Faktlar → Xulosa formatida yoz""",
}

# ══════════════════════════════════════════════════════════
# 04-AGENT: CODING AGENT
# ══════════════════════════════════════════════════════════
async def coding_agent(task, max_attempts=3):
    prev_error = ""
    for attempt in range(max_attempts):
        prompt = f"""Vazifa: {task}
{f"Oldingi xato: {prev_error}" if prev_error else ""}

To'liq ishlaydigan Python kodi yoz:
- input() ishlatma
- print() bilan natijani ko'rsat
- try/except bilan xatolarni tut
- Izohlar qo'sh"""
        code_text = ask_ai(prompt,
            system="Sen expert dasturchi. FAQAT Python kodi yoz, hech qanday tushuntirish yozma.",
            temp=0.1)
        code = extract_code(code_text)
        result = await run_code(code)
        if result["ok"]:
            return {"success": True, "code": code, "output": result["out"], "attempts": attempt+1}
        prev_error = result["err"]
    return {"success": False, "code": code, "error": prev_error, "attempts": max_attempts}

async def build_project(description):
    plan_text = ask_ai(
        f"""Loyiha: {description}
3 ta fayl uchun reja va kod tuz. JSON formatda:
{{"files": [{{"name": "fayl.py", "description": "tavsif", "code": "..."}}]}}
FAQAT JSON.""", temp=0.2)
    try:
        clean = re.sub(r'```json|```', '', plan_text).strip()
        return json.loads(clean).get("files", [])
    except:
        return []

# ══════════════════════════════════════════════════════════
# 05-AGENT: SELF-LEARNING AGENT
# ══════════════════════════════════════════════════════════
async def learn_topic(topic):
    search_results = await web_search(f"{topic} explained tutorial", n=5)
    saved = 0
    for r in search_results:
        if r.get("body") and len(r["body"]) > 50:
            if await asyncio.to_thread(_add_to_kb_sync,
                f"{r.get('title','')}: {r['body'][:400]}", f"learn:{topic}"):
                saved += 1

    ctx = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:300]}"
                   for r in search_results if r.get("body"))
    summary = ask_ai(
        f"Mavzu: {topic}\n\nMa'lumotlar:\n{ctx}\n\nO'zbek tilida foydali xulosa yoz.",
        system="Sen o'qituvchi AI. O'zbek tilida aniq va foydali xulosa yoz.", temp=0.3)
    return {"topic": topic, "learned": saved, "summary": summary}

# ══════════════════════════════════════════════════════════
# 06-AGENT: AUTONOMOUS AGENT (ReAct pattern)
# ══════════════════════════════════════════════════════════
async def autonomous_solve(task, user_id):
    steps = []

    # 1. FIKRLA — reja tuz
    think_text = ask_ai(
        f"""Vazifa: {task}
JSON formatda reja tuz:
{{"plan": ["qadam1","qadam2"], "needs_code": true/false, "needs_search": true/false, "type": "code/research/analysis"}}
FAQAT JSON.""",
        system="Sen avtonom agent. Vazifani tahlil qil.", temp=0.2)
    try:
        plan = json.loads(re.sub(r'```json|```', '', think_text).strip())
    except:
        plan = {"plan": ["Vazifani hal qil"], "needs_code": True, "needs_search": True, "type": "analysis"}

    steps.append("📋 *REJA:*\n" + "\n".join(f"{i+1}. {s}" for i,s in enumerate(plan.get("plan",[]))))

    # 2. QIDIR
    ctx = ""
    if plan.get("needs_search"):
        results = await web_search(task, n=4)
        ctx = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:200]}"
                       for r in results if r.get("body"))
        if ctx:
            steps.append(f"🔍 *QIDIRUV:*\n{ctx[:600]}")
            await asyncio.to_thread(_add_to_kb_sync, ctx[:500], f"auto:{task[:30]}")

    # 3. KOD YOZ
    code_out = ""
    if plan.get("needs_code") and plan.get("type") == "code":
        result = await coding_agent(task)
        if result["success"]:
            code_out = f"\n```python\n{result['code'][:1500]}\n```\n✅ Natija: `{result['output'][:300]}`"
        steps.append(f"💻 *KOD:*{code_out}")

    # 4. YAKUNIY JAVOB
    kb_ctx = "\n".join(semantic_search(task))
    final = ask_ai(
        f"""Vazifa: {task}
Reja: {json.dumps(plan.get('plan',[]), ensure_ascii=False)}
Web: {ctx[:600] if ctx else "yo'q"}
KB: {kb_ctx[:300] if kb_ctx else "yo'q"}
Kod: {code_out[:200] if code_out else "yo'q"}

O'ZBEK tilida to'liq, strukturali javob ber.""",
        system=SYSTEM_PROMPTS["avtonom"], max_tokens=2000, temp=0.5)
    steps.append(f"✅ *YAKUNIY JAVOB:*\n{final}")
    return "\n\n".join(steps)

async def deep_research(topic):
    out = [f"🔬 *'{topic}' bo'yicha chuqur tadqiqot*\n"]
    queries = [topic, f"{topic} tutorial", f"{topic} explained", f"{topic} examples"]
    all_results = []
    for q in queries[:3]:
        r = await web_search(q, n=3)
        all_results.extend(r)

    saved = 0
    for r in all_results:
        if r.get("body") and len(r["body"]) > 50:
            if await asyncio.to_thread(_add_to_kb_sync,
                f"{r.get('title','')}: {r['body'][:400]}", f"research:{topic}"):
                saved += 1

    ctx = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:300]}"
                   for r in all_results[:6] if r.get("body"))
    out.append(f"📊 *{saved} ta yangi bilim saqlandi*\n")

    report = ask_ai(
        f"""Mavzu: {topic}
Ma'lumotlar:\n{ctx}

O'zbek tilida professional hisobot yoz:
1. Kirish
2. Asosiy tushunchalar
3. Muhim faktlar va misollar
4. Amaliy qo'llanish
5. Xulosa""",
        system=SYSTEM_PROMPTS["tadqiqot"], max_tokens=2500, temp=0.4)
    out.append(report)
    return "\n".join(out)

# ══════════════════════════════════════════════════════════
# ASOSIY SMART PROCESS — hammasini birlashtiradi
# ══════════════════════════════════════════════════════════
async def smart_process(user_id, text):
    mode = get_mode(user_id)
    history = get_history(user_id)

    hist_text = ""
    if history:
        hist_text = "Oldingi suhbat:\n" + "\n".join(
            f"{'Siz' if h['role']=='user' else 'Bot'}: {h['content'][:150]}"
            for h in history[-4:])

    kb_ctx = semantic_search(text, top_k=4)
    kb_text = ("📚 Bilimlar bazasidan:\n" + "\n".join(f"• {t[:200]}" for t in kb_ctx)) if kb_ctx else ""

    # ── 06-Agent: AVTONOM ──
    if mode == "avtonom":
        result = await autonomous_solve(text, user_id)
        _save_hist(user_id, text, result)
        return result

    # ── 05+06-Agent: TADQIQOT ──
    if mode == "tadqiqot":
        result = await deep_research(text)
        _save_hist(user_id, text, result)
        return result

    # ── 04-Agent: KODCHI ──
    if mode == "kodchi":
        if any(w in text.lower() for w in ["loyiha", "project", "yaratib ber"]):
            files = await build_project(text)
            if files:
                out = "🏗️ *Loyiha tayyor!*\n\n"
                for f in files:
                    out += f"📄 `{f.get('name','file.py')}`\n_{f.get('description','')}_\n"
                    out += f"```python\n{f.get('code','')[:700]}\n```\n\n"
                _save_hist(user_id, text, out)
                return out

        if any(w in text.lower() for w in ["yoz", "kod", "code", "script", "dastur",
                                             "funksiya", "html", "sql", "debug", "tuzat"]):
            result = await coding_agent(text)
            if result["success"]:
                out = (f"✅ Kod {result['attempts']}-urinishda ishladi!\n\n"
                      f"```python\n{result['code'][:2000]}\n```\n\n"
                      f"▶️ Natija:\n```\n{result['output'][:500]}\n```")
            else:
                out = (f"❌ {result['attempts']} urinish, xato:\n"
                      f"```python\n{result['code'][:1500]}\n```\n{result.get('error','')[:400]}")
            _save_hist(user_id, text, out)
            return out

    # ── 04+06-Agent: HACKER ──
    if mode == "hacker":
        search_r = await web_search(f"{text} exploit tutorial kali linux", n=4)
        ctx = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:250]}"
                       for r in search_r if r.get("body"))
        code_out = ""
        if any(w in text.lower() for w in ["skript", "tool", "scanner", "exploit",
                                             "kod", "yoz", "payload", "script"]):
            result = await coding_agent(text)
            if result["success"]:
                code_out = f"\n\n💻 *Kod:*\n```python\n{result['code'][:1500]}\n```"
        prompt = f"{text}\n\nWeb: {ctx[:600]}\n{kb_text}\n{code_out}"
        ans = ask_ai(prompt, system=SYSTEM_PROMPTS["hacker"], max_tokens=2000, temp=0.4)
        _save_hist(user_id, text, ans)
        return ans

    # ── 05-Agent: QIDIRUVCHI / O'RGATUVCHI ──
    if mode in ("qidiruvchi", "orgatuvchi"):
        search_r = await web_search(text, n=4)
        ctx = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:250]}"
                       for r in search_r if r.get("body"))
        for r in search_r:
            if r.get("body"):
                asyncio.create_task(asyncio.to_thread(
                    _add_to_kb_sync, f"{r.get('title','')}: {r.get('body','')[:300]}", f"search"))
        prompt = f"{text}\n\nInternet:\n{ctx}\n\n{kb_text}\n\n{hist_text}"
        ans = ask_ai(prompt, system=SYSTEM_PROMPTS[mode], max_tokens=2000, temp=0.5)
        _save_hist(user_id, text, ans)
        return ans

    # ── SUHBAT (default) ──
    web_ctx = ""
    if any(w in text.lower() for w in ["nima", "qanday", "kim", "qachon", "izla",
                                         "top", "hozir", "yangi", "2025", "2026"]):
        search_r = await web_search(text, n=3)
        web_ctx = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:200]}"
                           for r in search_r if r.get("body"))
    prompt = f"{text}\n\n{kb_text}\n\n{'Web: '+web_ctx if web_ctx else ''}\n\n{hist_text}"
    ans = ask_ai(prompt, system=SYSTEM_PROMPTS["suhbat"], max_tokens=1500, temp=0.7)
    _save_hist(user_id, text, ans)
    return ans

def _save_hist(uid, user_text, bot_text):
    h = user_histories.setdefault(uid, [])
    h.append({"role": "user",      "content": user_text[:400]})
    h.append({"role": "assistant", "content": bot_text[:400]})
    if len(h) > 30:
        user_histories[uid] = h[-30:]

# ══════════════════════════════════════════════════════════
# FON HARVESTER — 08-agent (background thread)
# ══════════════════════════════════════════════════════════
TOPICS = [
    "O'zbekiston tarixi", "Python dasturlash", "Sun'iy intellekt",
    "Kiberxavfsizlik", "SQL injection", "Kali Linux",
    "Penetration testing", "Etik hacking", "OSINT texnikalar",
    "Machine learning", "Docker Kubernetes", "FastAPI",
    "React JavaScript", "Linux buyruqlari", "Git GitHub",
    "Kriptografiya", "Blockchain", "Zero-day zaiflik",
    "Amir Temur", "Alisher Navoiy", "Samarqand tarixi",
]

def _harvester_worker():
    try:
        import wikipediaapi
        wiki_uz = wikipediaapi.Wikipedia(user_agent="SmartBot/4.0", language="uz")
        wiki_en = wikipediaapi.Wikipedia(user_agent="SmartBot/4.0", language="en")
        def get_wiki(topic):
            p = wiki_uz.page(topic)
            if not p.exists(): p = wiki_en.page(topic)
            return p.summary[:1000] if p.exists() else ""
    except ImportError:
        log.warning("wikipedia-api o'rnatilmagan, harvester faqat web qidiruvdan foydalanadi")
        wiki_uz = wiki_en = None
        def get_wiki(topic): return ""

    log.info("🌱 Fon harvester ishga tushdi")
    while True:
        try:
            topic = random.choice(TOPICS)
            content = get_wiki(topic)
            if not content:
                results = web_search_sync(topic, n=2)
                content = " ".join(r.get("body","") for r in results)[:800]

            words = content.split()
            chunks = [" ".join(words[i:i+80]) for i in range(0, len(words), 80) if len(" ".join(words[i:i+80])) > 40]
            saved = 0
            for c in chunks:
                h = text_hash(c)
                if not any(i.get("id") == h for i in knowledge_base):
                    emb = embed_model.encode([c])[0].tolist()
                    knowledge_base.append({
                        "id": h, "text": c, "embedding": emb,
                        "source": f"harvest:{topic}", "time": datetime.now().isoformat()
                    })
                    saved += 1
            if saved > 0:
                _rebuild_matrix()
                _save_kb()
                log.info(f"💾 +{saved} bilim ({topic}), jami: {len(knowledge_base)}")
        except Exception as e:
            log.warning(f"Harvester xato: {e}")
        time.sleep(40)

# ══════════════════════════════════════════════════════════
# TELEGRAM HANDLERS
# ══════════════════════════════════════════════════════════
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (Application, CommandHandler, MessageHandler,
                          CallbackQueryHandler, ContextTypes, filters)

def make_mode_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💬 Suhbat",     callback_data="mode_suhbat"),
         InlineKeyboardButton("💻 Kodchi",      callback_data="mode_kodchi")],
        [InlineKeyboardButton("🔍 Qidiruvchi",  callback_data="mode_qidiruvchi"),
         InlineKeyboardButton("🎓 O'rgatuvchi", callback_data="mode_orgatuvchi")],
        [InlineKeyboardButton("🤖 Avtonom",     callback_data="mode_avtonom"),
         InlineKeyboardButton("🔐 Hacker",      callback_data="mode_hacker")],
        [InlineKeyboardButton("🔬 Tadqiqot",    callback_data="mode_tadqiqot")],
    ])

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    set_mode(uid, "suhbat")
    await update.message.reply_text(
        "🤖 *SmartBot Ultra v4.0*\n\n"
        "Birlashtirilgan agentlar:\n"
        "💻 *04* — Coding Agent \\(kod, debug, loyiha\\)\n"
        "🧠 *05* — Self\\-Learning \\(o'rganadi, RAG\\)\n"
        "🚀 *06* — Autonomous \\(murakkab vazifalar\\)\n"
        "🔐 *\\+* Hacker/Security mode\n"
        "🔬 *\\+* Tadqiqot mode\n\n"
        f"📊 Bilimlar bazasi: *{len(knowledge_base)} ta fakt*\n\n"
        "Rejimni tanlang 👇",
        parse_mode="MarkdownV2", reply_markup=make_mode_kb()
    )

async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 Buyruqlar:\n\n"
        "/start — Bosh menyu\n"
        "/mode — Rejim tanlash\n"
        "/code <vazifa> — Kod yozish (04-agent)\n"
        "/project <tavsif> — Loyiha yaratish (04-agent)\n"
        "/learn <mavzu> — O'rganish (05-agent)\n"
        "/research <mavzu> — Chuqur tadqiqot (06-agent)\n"
        "/solve <vazifa> — Avtonom hal qilish (06-agent)\n"
        "/search <so'rov> — Web qidiruv\n"
        "/stats — Statistika\n"
        "/clear — Tarixni tozalash\n\n"
        "Yoki shunchaki xabar yozing!"
    )

async def cmd_mode(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Rejimni tanlang:", reply_markup=make_mode_kb())

async def cb_mode(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    mode = q.data.replace("mode_", "")
    set_mode(q.from_user.id, mode)
    name = MODE_NAMES.get(mode, mode)
    await q.edit_message_text(f"✅ Rejim: {name}\n\nHozir yozing!", reply_markup=None)

async def cmd_code(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    task = " ".join(ctx.args) if ctx.args else ""
    if not task:
        await update.message.reply_text("❓ Ishlatish: /code <nima yozish kerak>"); return
    msg = await update.message.reply_text("💻 04-Agent: kod yozilmoqda...")
    result = await coding_agent(task)
    if result["success"]:
        out = (f"✅ {result['attempts']}-urinishda ishladi!\n\n"
              f"```python\n{result['code'][:2000]}\n```\n\n"
              f"▶️ Natija:\n```\n{result['output'][:500]}\n```")
    else:
        out = f"❌ Xato:\n```python\n{result['code'][:1500]}\n```\n{result.get('error','')[:400]}"
    await _send(update, msg, out)

async def cmd_project(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    desc = " ".join(ctx.args) if ctx.args else ""
    if not desc:
        await update.message.reply_text("❓ Ishlatish: /project <loyiha tavsifi>"); return
    msg = await update.message.reply_text("🏗️ 04-Agent: loyiha rejalashtirilmoqda...")
    files = await build_project(desc)
    if files:
        out = "🏗️ *Loyiha tayyor!*\n\n"
        for f in files:
            out += f"📄 `{f.get('name','file.py')}`\n_{f.get('description','')}_\n"
            out += f"```python\n{f.get('code','')[:700]}\n```\n\n"
    else:
        out = "❌ Loyiha yaratishda xato. Qayta urinib ko'ring."
    await _send(update, msg, out)

async def cmd_learn(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    topic = " ".join(ctx.args) if ctx.args else ""
    if not topic:
        await update.message.reply_text("❓ Ishlatish: /learn <mavzu>"); return
    msg = await update.message.reply_text(f"🧠 05-Agent: '{topic}' o'rganilmoqda...")
    result = await learn_topic(topic)
    out = f"✅ *'{topic}'* bo'yicha {result['learned']} ta yangi bilim saqlandi!\n\n{result['summary']}"
    await _send(update, msg, out)

async def cmd_research(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    topic = " ".join(ctx.args) if ctx.args else ""
    if not topic:
        await update.message.reply_text("❓ Ishlatish: /research <mavzu>"); return
    msg = await update.message.reply_text(f"🔬 06-Agent: '{topic}' bo'yicha tadqiqot...")
    result = await deep_research(topic)
    await _send(update, msg, result)

async def cmd_solve(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    task = " ".join(ctx.args) if ctx.args else ""
    if not task:
        await update.message.reply_text("❓ Ishlatish: /solve <murakkab vazifa>"); return
    msg = await update.message.reply_text("🤖 06-Agent: vazifa tahlil qilinmoqda...")
    result = await autonomous_solve(task, update.effective_user.id)
    await _send(update, msg, result)

async def cmd_search(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = " ".join(ctx.args) if ctx.args else ""
    if not q:
        await update.message.reply_text("❓ Ishlatish: /search <so'rov>"); return
    msg = await update.message.reply_text("🔍 Qidirilmoqda...")
    results = await web_search(q, n=5)
    ctx_text = "\n".join(f"• {r.get('title','')}: {r.get('body','')[:250]}"
                        for r in results if r.get("body"))
    ans = ask_ai(f"Savol: {q}\n\nNatijalar:\n{ctx_text}\n\nO'zbek tilida javob ber.",
                system="Sen qidiruv tahlilchisi. O'zbek tilida aniq javob ber.", temp=0.3)
    await _send(update, msg, ans)

async def cmd_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    fsize = mtime = "—"
    if os.path.exists(MEMORY_FILE):
        st = os.stat(MEMORY_FILE)
        fsize = f"{st.st_size // 1024} KB"
        mtime = datetime.fromtimestamp(st.st_mtime).strftime("%H:%M:%S")
    await update.message.reply_text(
        f"📊 SmartBot Ultra v4.0\n\n"
        f"🧠 Bilimlar bazasi: {len(knowledge_base)} ta fakt\n"
        f"📁 Fayl: {fsize} | Yangilangan: {mtime}\n"
        f"👥 Foydalanuvchilar: {len(user_histories)} ta\n\n"
        f"Agentlar:\n"
        f"  💻 04-Coding Agent: Faol\n"
        f"  🧠 05-Learning Agent: Faol\n"
        f"  🚀 06-Autonomous Agent: Faol\n"
        f"  🌱 Harvester: Fon rejimida (har 40s)"
    )

async def cmd_clear(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_histories.pop(update.effective_user.id, None)
    await update.message.reply_text("🗑️ Suhbat tarixi tozalandi!")

async def handle_msg(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    text = update.message.text
    uid  = update.effective_user.id
    icon = MODE_NAMES.get(get_mode(uid), "💬").split()[0]
    msg  = await update.message.reply_text(f"{icon} Fikrlamoqda...")
    try:
        answer = await smart_process(uid, text)
        await _send(update, msg, answer)
    except Exception as e:
        log.error(f"Xato: {e}")
        await msg.edit_text(f"❌ Xatolik: {str(e)[:200]}")

async def _send(update, msg, text):
    if not text: text = "🤔 Javob tayyorlanmadi."
    chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
    for i, chunk in enumerate(chunks):
        try:
            if i == 0: await msg.edit_text(chunk, parse_mode="Markdown")
            else: await update.message.reply_text(chunk, parse_mode="Markdown")
        except:
            try:
                if i == 0: await msg.edit_text(chunk)
                else: await update.message.reply_text(chunk)
            except: pass

async def on_error(update, ctx: ContextTypes.DEFAULT_TYPE):
    log.error(f"Bot xato: {ctx.error}")

# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════
def main():
    Thread(target=_harvester_worker, daemon=True).start()
    log.info("🌱 Harvester thread ishga tushdi")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",    cmd_start))
    app.add_handler(CommandHandler("help",     cmd_help))
    app.add_handler(CommandHandler("mode",     cmd_mode))
    app.add_handler(CommandHandler("code",     cmd_code))
    app.add_handler(CommandHandler("project",  cmd_project))
    app.add_handler(CommandHandler("learn",    cmd_learn))
    app.add_handler(CommandHandler("research", cmd_research))
    app.add_handler(CommandHandler("solve",    cmd_solve))
    app.add_handler(CommandHandler("search",   cmd_search))
    app.add_handler(CommandHandler("stats",    cmd_stats))
    app.add_handler(CommandHandler("clear",    cmd_clear))
    app.add_handler(CallbackQueryHandler(cb_mode, pattern="^mode_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_msg))
    app.add_error_handler(on_error)

    print("╔═══════════════════════════════════════════╗")
    print("║  🤖 SmartBot Ultra v4.0 ISHGA TUSHDI!   ║")
    print("║  💻 04-Coding Agent      ✅ FAOL         ║")
    print("║  🧠 05-Learning Agent    ✅ FAOL         ║")
    print("║  🚀 06-Autonomous Agent  ✅ FAOL         ║")
    print("║  🔐 Hacker Mode          ✅ FAOL         ║")
    print("║  🔬 Tadqiqot Mode        ✅ FAOL         ║")
    print("║  🌱 Harvester            ✅ FON REJIMI   ║")
    print("╚═══════════════════════════════════════════╝")

    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
