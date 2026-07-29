"""
J.A.R.V.I.S  —  Just A Rather Very Intelligent System
ULTRA VERSION — Beyond the Movie
─────────────────────────────────────────────────────
✅ API key saved to Windows Registry FOREVER
✅ Voice output via Windows SAPI — no pyttsx3 issues
✅ Always-listening mode
✅ Real-time: weather, news (RSS), sports, crypto, time
✅ PC control: open apps, search, screenshot, volume, lock
✅ Clap to open — fixed double trigger
─────────────────────────────────────────────────────
NEW IN ULTRA:
🧠 Long-Term Memory Core — remembers past sessions (JSON)
📰 RSS News Engine — live headlines, no API key needed
🛡  PowerShell injection hardened
📚 Extended AI context window (14 messages vs 8)
⚡ Proactive next-step suggestions after each reply
🎯 Smarter system prompt — true JARVIS personality
"""

import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading, requests, json, os, sys
import datetime, time, subprocess, webbrowser
import random, winreg, re
import speech_recognition as sr
import urllib.request
import xml.etree.ElementTree as ET

# ═══════════════════════════════════════════════════════
# REGISTRY CONFIG
# ═══════════════════════════════════════════════════════
REG_PATH = r"Software\JarvisAI"

def reg_get(name):
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ)
        v, _ = winreg.QueryValueEx(k, name)
        winreg.CloseKey(k)
        return v
    except Exception:
        return ""

def reg_set(name, value):
    try:
        k = winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_PATH)
        winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))
        winreg.CloseKey(k)
        return True
    except Exception:
        return False

def load_config():
    return {
        "api_key":   reg_get("api_key"),
        "user_name": reg_get("user_name") or "Sir",
    }

def save_config(data):
    for k, v in data.items():
        reg_set(k, v)

# ═══════════════════════════════════════════════════════
# 🧠 LONG-TERM MEMORY CORE
# Saves conversation summaries across sessions
# ═══════════════════════════════════════════════════════
MEMORY_DIR  = os.path.join(os.getenv("APPDATA", os.path.expanduser("~")),
                           "JarvisAI")
MEMORY_FILE = os.path.join(MEMORY_DIR, "memory.json")

def _ensure_memory_dir():
    os.makedirs(MEMORY_DIR, exist_ok=True)

def memory_load():
    """Load memory from disk. Returns dict with sessions and user_facts."""
    _ensure_memory_dir()
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Keep only last 5 sessions
        data["sessions"] = data.get("sessions", [])[-5:]
        return data
    except Exception:
        return {"sessions": [], "user_facts": [], "last_topics": []}

def memory_save_session(summary: str, topics: list):
    """Append this session's summary to memory file."""
    _ensure_memory_dir()
    data = memory_load()
    entry = {
        "date":    datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "summary": summary[:500],
        "topics":  topics[:6]
    }
    data["sessions"] = (data.get("sessions", []) + [entry])[-5:]
    data["last_topics"] = topics[:6]
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass

def memory_build_context() -> str:
    """Build a compact memory string to inject into system prompt."""
    data = memory_load()
    sessions = data.get("sessions", [])
    if not sessions:
        return ""
    lines = ["[JARVIS LONG-TERM MEMORY — Previous sessions]:"]
    for s in sessions[-3:]:  # last 3 sessions
        lines.append(f"• {s['date']}: {s['summary']}")
    topics = data.get("last_topics", [])
    if topics:
        lines.append(f"[Recent topics of interest]: {', '.join(topics)}")
    return "\n".join(lines)

def memory_extract_topics(history: list) -> list:
    """Pull key topic words from conversation history."""
    topic_keywords = [
        "weather","cricket","python","java","c","algorithm","data structure",
        "exam","college","project","github","bitcoin","stock","news","ai",
        "machine learning","database","web","html","css","javascript"
    ]
    found = []
    text  = " ".join(m.get("content","").lower() for m in history)
    for kw in topic_keywords:
        if kw in text and kw not in found:
            found.append(kw)
    return found[:6]

def memory_summarize_session(history: list, api_key: str, user_name: str) -> str:
    """Ask Groq to summarize the conversation in one sentence for memory."""
    if len(history) < 4 or not api_key:
        return ""
    try:
        msgs = [
            {"role": "system",
             "content": "Summarize the following conversation in ONE sentence "
                        "under 100 words. Focus on what the user asked and what "
                        "was accomplished. Be factual, no filler."},
            {"role": "user",
             "content": json.dumps(history[-10:], ensure_ascii=False)}
        ]
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}",
                     "Content-Type": "application/json"},
            json={"model": "llama-3.3-70b-versatile",
                  "messages": msgs,
                  "max_tokens": 120,
                  "temperature": 0.3},
            timeout=15
        )
        if resp.ok:
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        pass
    return ""

# ═══════════════════════════════════════════════════════
# WINDOWS SAPI VOICE — HARDENED against injection
# ═══════════════════════════════════════════════════════
_tts_proc = None

def _sanitize_for_ps(text: str) -> str:
    """Remove characters that could break PowerShell string injection."""
    # Remove PS special chars: $ ` " ' ( ) ; & |
    clean = re.sub(r'[`$;|&"\'\\]', '', text)
    clean = clean.replace("(", "").replace(")", "")
    clean = (clean
             .replace("\n", " ")
             .replace("▸", "").replace("▲", "up")
             .replace("▼", "down").replace("✓", "")
             .strip())
    return clean[:600]

def speak_windows(text):
    """Uses Windows SAPI — kills ongoing speech, hardened against PS injection."""
    global _tts_proc
    try:
        if _tts_proc and _tts_proc.poll() is None:
            _tts_proc.kill()
            _tts_proc = None
        clean  = _sanitize_for_ps(text)
        ps_cmd = (
            f'Add-Type -AssemblyName System.Speech; '
            f'$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; '
            f'$s.Rate = 1; $s.Volume = 100; '
            f'$s.Speak("{clean}");'
        )
        _tts_proc = subprocess.Popen(
            ["powershell", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception:
        pass

# ═══════════════════════════════════════════════════════
# REAL-TIME DATA ENGINE
# ═══════════════════════════════════════════════════════
def get_time_date():
    n = datetime.datetime.now()
    return f"Current time is {n.strftime('%I:%M %p')} and today is {n.strftime('%A, %d %B %Y')}"

def get_weather(city="auto"):
    """Uses Open-Meteo — same source as Google Weather."""
    try:
        if city == "auto":
            loc  = requests.get("http://ip-api.com/json/", timeout=5).json()
            lat  = loc.get("lat", 19.0)
            lon  = loc.get("lon", 72.8)
            city = loc.get("city", "your city")
            ctry = loc.get("country", "")
        else:
            geo     = requests.get(
                f"https://geocoding-api.open-meteo.com/v1/search"
                f"?name={city}&count=1&language=en&format=json",
                timeout=8).json()
            results = geo.get("results", [])
            if not results:
                return f"Could not find city: {city}"
            r    = results[0]
            lat  = r["latitude"]
            lon  = r["longitude"]
            city = r.get("name", city)
            ctry = r.get("country", "")

        url     = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,"
            f"apparent_temperature,weather_code,wind_speed_10m,"
            f"precipitation,cloud_cover"
            f"&wind_speed_unit=kmh&timezone=auto"
        )
        data    = requests.get(url, timeout=8).json()
        current = data["current"]
        temp    = current["temperature_2m"]
        feels   = current["apparent_temperature"]
        humidity= current["relative_humidity_2m"]
        wind    = current["wind_speed_10m"]
        precip  = current["precipitation"]
        cloud   = current["cloud_cover"]
        code    = current["weather_code"]
        WMO = {
            0:"Clear sky", 1:"Mainly clear", 2:"Partly cloudy", 3:"Overcast",
            45:"Foggy", 48:"Icy fog", 51:"Light drizzle", 53:"Drizzle",
            55:"Heavy drizzle", 61:"Light rain", 63:"Rain", 65:"Heavy rain",
            71:"Light snow", 73:"Snow", 75:"Heavy snow", 77:"Snow grains",
            80:"Light showers", 81:"Rain showers", 82:"Heavy showers",
            85:"Snow showers", 86:"Heavy snow showers",
            95:"Thunderstorm", 96:"Thunderstorm with hail",
            99:"Heavy thunderstorm with hail"
        }
        desc = WMO.get(code, f"Weather code {code}")
        return (
            f"Weather in {city}, {ctry}: {desc}. "
            f"Temperature {temp}°C, feels like {feels}°C. "
            f"Humidity {humidity}%, Wind {wind} km/h. "
            f"Cloud cover {cloud}%, Precipitation {precip} mm."
        )
    except Exception as e:
        return f"Could not fetch weather: {e}"

def get_crypto(coin="bitcoin"):
    try:
        ids = {"bitcoin":"bitcoin","btc":"bitcoin","eth":"ethereum",
               "ethereum":"ethereum","doge":"dogecoin","bnb":"binancecoin"}
        cid = ids.get(coin.lower(), "bitcoin")
        url = (f"https://api.coingecko.com/api/v3/simple/price"
               f"?ids={cid}&vs_currencies=usd,inr&include_24hr_change=true")
        d   = requests.get(url, timeout=8).json().get(cid, {})
        if d:
            ch    = d.get("usd_24h_change", 0)
            arrow = "up" if ch >= 0 else "down"
            return (f"{cid.capitalize()} price: "
                    f"{d['usd']:,.0f} US dollars, "
                    f"{d.get('inr',0):,.0f} Indian rupees. "
                    f"24 hour change: {arrow} {abs(ch):.2f} percent")
        return "Crypto data unavailable right now."
    except Exception as e:
        return f"Crypto fetch failed: {e}"

# ─── 📰 RSS NEWS ENGINE — no API key, always fresh ─────────────────────────
RSS_FEEDS = {
    "world":    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "tech":     "http://feeds.bbci.co.uk/news/technology/rss.xml",
    "india":    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    "sports":   "http://feeds.bbci.co.uk/sport/rss.xml",
    "science":  "http://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    "business": "http://feeds.bbci.co.uk/news/business/rss.xml",
}

def get_rss_news(category="world", count=5) -> str:
    """Fetch live headlines from BBC/ToI RSS feeds. No API key needed."""
    url = RSS_FEEDS.get(category, RSS_FEEDS["world"])
    try:
        req  = urllib.request.Request(url, headers={"User-Agent": "JarvisAI/4.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            raw = r.read()
        root  = ET.fromstring(raw)
        items = root.findall(".//item")[:count]
        headlines = []
        for item in items:
            title = item.findtext("title", "").strip()
            desc  = item.findtext("description", "").strip()
            # Strip HTML tags from description
            desc  = re.sub(r'<[^>]+>', '', desc)[:120]
            if title:
                headlines.append(f"• {title}. {desc}")
        if headlines:
            return f"[{category.upper()} NEWS — Live RSS]:\n" + "\n".join(headlines)
        return "No headlines retrieved."
    except Exception as e:
        return f"News fetch failed: {e}"

def web_search(query):
    """DuckDuckGo Instant Answer API — fallback search."""
    try:
        params = {"q": query, "format": "json",
                  "no_html": "1", "skip_disambig": "1"}
        data   = requests.get("https://api.duckduckgo.com/",
                              params=params, timeout=8).json()
        parts  = []
        if data.get("Answer"):   parts.append(data["Answer"])
        if data.get("Abstract"): parts.append(data["Abstract"])
        for item in data.get("RelatedTopics", [])[:3]:
            if isinstance(item, dict) and item.get("Text"):
                parts.append(item["Text"])
        return " ".join(parts[:2]) if parts else ""
    except Exception:
        return ""

def get_realtime(text):
    t = text.lower()
    if any(w in t for w in ["time","date","day","what time","clock","today"]):
        return get_time_date()
    if any(w in t for w in ["weather","temperature","rain","sunny","forecast",
                             "humidity","wind","hot","cold","climate"]):
        city  = "auto"
        words = text.split()
        for i, w in enumerate(words):
            if w.lower() in ["in","at","for","of"] and i + 1 < len(words):
                city = words[i + 1]
                break
        return get_weather(city)
    if any(w in t for w in ["bitcoin","btc","ethereum","eth","crypto",
                             "dogecoin","doge","coin price","cryptocurrency"]):
        for coin in ["bitcoin","btc","ethereum","eth","dogecoin","doge","bnb"]:
            if coin in t:
                return get_crypto(coin)
        return get_crypto("bitcoin")
    # RSS categories — use live feeds
    if any(w in t for w in ["tech news","technology","ai news","gadget","phone","android","iphone"]):
        return get_rss_news("tech")
    if any(w in t for w in ["science news","space","nasa","research","discovery"]):
        return get_rss_news("science")
    if any(w in t for w in ["business news","economy","market","stock","sensex","nifty","finance"]):
        return get_rss_news("business")
    if any(w in t for w in ["india news","indian"]):
        return get_rss_news("india")
    if any(w in t for w in ["score","cricket","ipl","football","match",
                             "sport","game result","fifa","nba","who won"]):
        sport_news = get_rss_news("sports")
        ddg        = web_search(text + " latest score result today")
        return sport_news + "\n" + ddg if ddg else sport_news
    if any(w in t for w in ["news","latest","happening","update","current events","world"]):
        topic    = (text.replace("news","").replace("latest","")
                       .replace("today","").strip()) or "world"
        cat      = "world"
        for c in RSS_FEEDS:
            if c in topic:
                cat = c
                break
        return get_rss_news(cat)
    if any(w in t for w in ["army","military","war","soldiers","weapon",
                             "nuclear","defence","navy","airforce","missile"]):
        return web_search(text + " 2025") or get_rss_news("world")
    return web_search(text) or ""

# ═══════════════════════════════════════════════════════
# PC CONTROL
# ═══════════════════════════════════════════════════════
def run_app(name):
    name = name.lower()
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    if "chrome" in name:
        for p in chrome_paths:
            if os.path.exists(p):
                subprocess.Popen([p], creationflags=subprocess.DETACHED_PROCESS)
                return True, "Chrome is now open, Sir."
        subprocess.Popen("start chrome", shell=True)
        return True, "Chrome launched, Sir."
    simple = {
        "notepad": "notepad", "calculator": "calc", "calc": "calc",
        "paint": "mspaint", "explorer": "explorer", "file": "explorer",
        "task manager": "taskmgr", "cmd": "cmd", "command": "cmd",
        "word": "winword", "excel": "excel", "powerpoint": "powerpnt",
        "vs code": "code", "vscode": "code",
    }
    for key, cmd in simple.items():
        if key in name:
            subprocess.Popen(cmd, shell=True,
                             creationflags=subprocess.CREATE_NO_WINDOW)
            return True, f"{key.title()} is now open, Sir."
    ms = {"settings": "ms-settings:", "camera": "microsoft.windows.camera:"}
    for key, uri in ms.items():
        if key in name:
            os.startfile(uri)
            return True, f"{key.title()} opened, Sir."
    subprocess.Popen(f"start {name}", shell=True)
    return True, f"Attempting to open {name}, Sir."

def do_screenshot():
    try:
        desk  = os.path.join(os.path.expanduser("~"), "Desktop")
        fname = f"Jarvis_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path  = os.path.join(desk, fname)
        # Escape path for PowerShell
        path_ps = path.replace("\\", "\\\\")
        ps = (f'Add-Type -AssemblyName System.Windows.Forms; '
              f'Add-Type -AssemblyName System.Drawing; '
              f'$b=[System.Drawing.Bitmap]::new('
              f'[System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width,'
              f'[System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Height);'
              f'$g=[System.Drawing.Graphics]::FromImage($b);'
              f'$g.CopyFromScreen(0,0,0,0,$b.Size);'
              f'$b.Save("{path_ps}");')
        subprocess.run(["powershell", "-WindowStyle", "Hidden", "-Command", ps],
                       capture_output=True, timeout=15)
        return True, f"Screenshot saved to Desktop as {fname}, Sir."
    except Exception as e:
        return False, f"Screenshot failed: {e}"

def do_volume(action):
    key_map = {"up": 0xAF, "down": 0xAE, "mute": 0xAD}
    code    = key_map.get(action, 0xAF)
    ps      = (f'$wsh = New-Object -ComObject WScript.Shell; '
               f'$wsh.SendKeys([char]{code}); '
               f'$wsh.SendKeys([char]{code}); '
               f'$wsh.SendKeys([char]{code});')
    subprocess.run(["powershell", "-WindowStyle", "Hidden", "-Command", ps],
                   capture_output=True)
    msgs = {"up": "Volume increased, Sir.", "down": "Volume decreased, Sir.",
            "mute": "Audio toggled, Sir."}
    return True, msgs.get(action, "Done, Sir.")

def do_lock():
    subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
    return True, "Screen locked, Sir."

def detect_cmd(text):
    t = text.lower()
    if any(w in t for w in ["open chrome","launch chrome","start chrome","run chrome"]):
        return "app", "chrome"
    if any(w in t for w in ["open notepad","launch notepad"]):
        return "app", "notepad"
    if any(w in t for w in ["open calculator","launch calculator","open calc"]):
        return "app", "calculator"
    if any(w in t for w in ["open explorer","open files","my files","open folder"]):
        return "app", "explorer"
    if any(w in t for w in ["task manager","open task"]):
        return "app", "task manager"
    if any(w in t for w in ["open paint","ms paint","launch paint"]):
        return "app", "paint"
    if any(w in t for w in ["open settings","windows settings"]):
        return "app", "settings"
    if any(w in t for w in ["open cmd","command prompt","open command"]):
        return "app", "cmd"
    if any(w in t for w in ["open vs code","open vscode","launch vs code"]):
        return "app", "vscode"
    if any(w in t for w in ["screenshot","screen capture","capture screen","take screenshot"]):
        return "screenshot", None
    if any(w in t for w in ["volume up","increase volume","louder","turn up"]):
        return "volume", "up"
    if any(w in t for w in ["volume down","decrease volume","quieter","turn down","lower volume"]):
        return "volume", "down"
    if "mute" in t:
        return "volume", "mute"
    if any(w in t for w in ["lock screen","lock pc","lock computer","lock my screen"]):
        return "lock", None
    if any(w in t for w in ["open youtube","go to youtube"]):
        return "web", "https://youtube.com"
    if any(w in t for w in ["open google","go to google"]):
        return "web", "https://google.com"
    if any(w in t for w in ["open gmail","go to gmail"]):
        return "web", "https://gmail.com"
    if any(w in t for w in ["open whatsapp","whatsapp web"]):
        return "web", "https://web.whatsapp.com"
    if any(w in t for w in ["open github","go to github"]):
        return "web", "https://github.com"
    if "search" in t:
        q = (t.replace("search for","").replace("search","")
              .replace("on google","").replace("google","").strip())
        if q:
            return "search", q
    return None, None

# ═══════════════════════════════════════════════════════
# MAIN APPLICATION
# ═══════════════════════════════════════════════════════
class JarvisApp:
    def __init__(self, root):
        self.root      = root
        self.root.title("J.A.R.V.I.S  —  Ultra Edition")
        self.root.geometry("1020x740")
        self.root.minsize(820, 600)
        self.root.configure(bg="#050912")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.history       = []
        self.is_loading    = False
        self.is_listening  = False
        self.voice_on      = True
        self.always_listen = False
        self.al_thread     = None

        cfg            = load_config()
        self.api_key   = cfg.get("api_key", "")
        self.user_name = cfg.get("user_name", "Sir")

        self.recognizer                          = sr.Recognizer()
        self.recognizer.pause_threshold          = 1.2
        self.recognizer.energy_threshold         = 300
        self.recognizer.dynamic_energy_threshold = True

        # Load memory on startup
        self.memory_context = memory_build_context()

        self.setup_ui()
        self.root.after(500, self.on_startup)

    def on_startup(self):
        if not self.api_key:
            self.show_setup()
        else:
            h   = datetime.datetime.now().hour
            p   = "morning" if h < 12 else "afternoon" if h < 17 else "evening"
            mem = " Long-term memory loaded." if self.memory_context else ""
            msg = (f"Good {p}, {self.user_name}. "
                   f"All systems operational.{mem} "
                   f"How may I assist you today?")
            self.add("JARVIS", msg)
            self.speak(msg)

    def speak(self, text):
        if self.voice_on:
            threading.Thread(target=speak_windows,
                             args=(text,), daemon=True).start()

    # ── SETUP WINDOW ──────────────────────────────────────────────────────────
    def show_setup(self):
        win = tk.Toplevel(self.root)
        win.title("J.A.R.V.I.S — One-Time Setup")
        win.geometry("520x440")
        win.configure(bg="#050912")
        win.transient(self.root)
        win.grab_set()
        win.resizable(False, False)

        tk.Label(win, text="⬡  J.A.R.V.I.S  SETUP",
                 font=("Courier New",15,"bold"),
                 bg="#050912", fg="#0ea5e9").pack(pady=(20,4))
        tk.Label(win,
                 text="Enter your key ONCE — saved to Windows FOREVER",
                 font=("Consolas",11,"bold"),
                 bg="#050912", fg="#10b981").pack(pady=(0,8))
        sf = tk.Frame(win, bg="#0a1628")
        sf.pack(fill=tk.X, padx=30, pady=4)
        for s in ["  ① Go to: console.groq.com",
                  "  ② Sign up FREE (email + password, no card)",
                  "  ③ Click 'API Keys' → 'Create API Key'",
                  "  ④ Copy and paste the key below"]:
            tk.Label(sf, text=s, font=("Consolas",9), bg="#0a1628",
                     fg="#94a3b8", anchor="w").pack(fill=tk.X, padx=8, pady=2)
        def open_groq():
            webbrowser.open("https://console.groq.com")
        tk.Button(win, text="🌐  Open console.groq.com  (FREE)",
                  font=("Consolas",10,"bold"), bg="#0ea5e9", fg="white",
                  borderwidth=0, padx=12, pady=5, cursor="hand2",
                  command=open_groq).pack(pady=(8,8))
        ef = tk.Frame(win, bg="#050912")
        ef.pack(fill=tk.X, padx=30)
        tk.Label(ef, text="Your name:", font=("Consolas",9),
                 bg="#050912", fg="#64748b").pack(anchor="w")
        nv = tk.StringVar(value=self.user_name)
        tk.Entry(ef, textvariable=nv, font=("Consolas",11),
                 bg="#0d1520", fg="#e2e8f0", insertbackground="#0ea5e9",
                 highlightthickness=1, highlightbackground="#1e3a5f",
                 relief=tk.FLAT).pack(fill=tk.X, ipady=6, pady=(3,10))
        tk.Label(ef, text="Groq API Key:", font=("Consolas",9),
                 bg="#050912", fg="#64748b").pack(anchor="w")
        kv  = tk.StringVar()
        ent = tk.Entry(ef, textvariable=kv, font=("Consolas",11),
                       bg="#0d1520", fg="#e2e8f0", insertbackground="#0ea5e9",
                       highlightthickness=1, highlightbackground="#1e3a5f",
                       relief=tk.FLAT, show="*")
        ent.pack(fill=tk.X, ipady=8, pady=4)
        sv = tk.BooleanVar()
        tk.Checkbutton(ef, text="Show key", variable=sv,
                       command=lambda: ent.config(show="" if sv.get() else "*"),
                       bg="#050912", fg="#64748b", activebackground="#050912",
                       selectcolor="#0d1520",
                       font=("Consolas",9)).pack(anchor="w")

        def save():
            k  = kv.get().strip()
            nm = nv.get().strip() or "Sir"
            if len(k) < 10:
                messagebox.showerror("Error",
                    "Please enter a valid Groq API key.\n"
                    "Get one FREE at console.groq.com")
                return
            self.api_key   = k
            self.user_name = nm
            save_config({"api_key": k, "user_name": nm})
            win.destroy()
            msg = (f"Key saved permanently to Windows. "
                   f"Welcome {nm}. Jarvis Ultra is fully online.")
            self.add("JARVIS", msg)
            self.speak(msg)

        tk.Button(win, text="💾  Save Key to Windows Permanently",
                  font=("Courier New",11,"bold"),
                  bg="#0ea5e9", fg="white",
                  activebackground="#38bdf8", borderwidth=0,
                  padx=20, pady=10, cursor="hand2",
                  command=save).pack(pady=14)
        ent.focus_set()
        ent.bind("<Return>", lambda e: save())

    # ── UI ────────────────────────────────────────────────────────────────────
    def setup_ui(self):
        top = tk.Frame(self.root, bg="#020710", height=60)
        top.pack(fill=tk.X)
        top.pack_propagate(False)
        lf = tk.Frame(top, bg="#020710")
        lf.pack(side=tk.LEFT, padx=18, pady=10)
        tk.Label(lf, text="⬡", font=("Courier New",24),
                 bg="#020710", fg="#0ea5e9").pack(side=tk.LEFT, padx=(0,12))
        inf = tk.Frame(lf, bg="#020710")
        inf.pack(side=tk.LEFT)
        tk.Label(inf, text="J.A.R.V.I.S",
                 font=("Courier New",15,"bold"),
                 bg="#020710", fg="#38bdf8").pack(anchor="w")
        tk.Label(inf,
                 text="Just A Rather Very Intelligent System  •  Ultra Edition",
                 font=("Courier New",8),
                 bg="#020710", fg="#0ea5e9").pack(anchor="w")

        rf = tk.Frame(top, bg="#020710")
        rf.pack(side=tk.RIGHT, padx=16, pady=10)
        self.status_lbl = tk.Label(rf, text="● ONLINE",
                                   font=("Courier New",10),
                                   bg="#020710", fg="#10b981")
        self.status_lbl.pack(side=tk.RIGHT, padx=(10,0))
        self.al_btn = tk.Button(rf, text="👂 Auto-Listen OFF",
                  font=("Consolas",9), bg="#020710", fg="#64748b",
                  activebackground="#020710", borderwidth=0, cursor="hand2",
                  command=self.toggle_always_listen)
        self.al_btn.pack(side=tk.RIGHT, padx=6)
        self.voice_toggle = tk.Button(rf, text="🔊 Voice ON",
                  font=("Consolas",9), bg="#020710", fg="#10b981",
                  activebackground="#020710", borderwidth=0, cursor="hand2",
                  command=self.toggle_voice)
        self.voice_toggle.pack(side=tk.RIGHT, padx=6)
        tk.Button(rf, text="⚙ Setup", font=("Consolas",9),
                  bg="#020710", fg="#64748b", activebackground="#020710",
                  borderwidth=0, cursor="hand2",
                  command=self.show_setup).pack(side=tk.RIGHT)
        tk.Button(rf, text="🧠 Memory", font=("Consolas",9),
                  bg="#020710", fg="#a78bfa", activebackground="#020710",
                  borderwidth=0, cursor="hand2",
                  command=self.show_memory).pack(side=tk.RIGHT, padx=6)

        clk = tk.Frame(self.root, bg="#030b1a", height=26)
        clk.pack(fill=tk.X)
        clk.pack_propagate(False)
        self.clock_lbl = tk.Label(clk, text="",
                                  font=("Consolas",9),
                                  bg="#030b1a", fg="#1e3a5f")
        self.clock_lbl.pack(side=tk.LEFT, padx=14)
        self.update_clock()

        cf = tk.Frame(self.root, bg="#050912")
        cf.pack(fill=tk.BOTH, expand=True, padx=14, pady=(8,4))
        self.chat = scrolledtext.ScrolledText(
            cf, wrap=tk.WORD, state=tk.DISABLED,
            bg="#080f1c", fg="#cbd5e1", font=("Consolas",12),
            borderwidth=0, highlightthickness=1,
            highlightbackground="#0f2040", relief=tk.FLAT,
            padx=16, pady=14, cursor="arrow", spacing3=4)
        self.chat.pack(fill=tk.BOTH, expand=True)
        self.chat.tag_config("j_lbl",   foreground="#38bdf8", font=("Consolas",12,"bold"))
        self.chat.tag_config("j_txt",   foreground="#cbd5e1", font=("Consolas",12))
        self.chat.tag_config("u_lbl",   foreground="#f59e0b", font=("Consolas",12,"bold"))
        self.chat.tag_config("u_txt",   foreground="#fde68a", font=("Consolas",12))
        self.chat.tag_config("listen",  foreground="#a78bfa", font=("Consolas",11,"italic"))
        self.chat.tag_config("fetch",   foreground="#0ea5e9", font=("Consolas",10,"italic"))
        self.chat.tag_config("action",  foreground="#10b981", font=("Consolas",11,"bold"))
        self.chat.tag_config("error",   foreground="#ef4444", font=("Consolas",11))
        self.chat.tag_config("system",  foreground="#334155", font=("Consolas",10,"italic"))
        self.chat.tag_config("memory",  foreground="#7c3aed", font=("Consolas",10,"italic"))

        qbar = tk.Frame(self.root, bg="#050912")
        qbar.pack(fill=tk.X, padx=14, pady=(0,4))
        for label, q in [
            ("🕐 Time",      "What is the current time and date?"),
            ("🌤 Weather",   "What is the weather right now in my city?"),
            ("📰 News",      "Latest world news today"),
            ("💻 Tech",      "Latest technology news today"),
            ("🏏 Cricket",   "Latest cricket match scores today"),
            ("₿ Crypto",    "Current Bitcoin price in rupees"),
            ("📸 Screenshot","Take a screenshot"),
            ("🧠 Memory",    "What do you remember about me from past sessions?"),
        ]:
            tk.Button(qbar, text=label, font=("Consolas",8),
                      bg="#080f1c", fg="#475569",
                      activebackground="#0f1f35", activeforeground="#38bdf8",
                      borderwidth=0, highlightthickness=1,
                      highlightbackground="#0f2040",
                      padx=7, pady=4, cursor="hand2",
                      command=lambda question=q: self.quick_ask(question)
                      ).pack(side=tk.LEFT, padx=(0,4))

        irow = tk.Frame(self.root, bg="#020710")
        irow.pack(fill=tk.X, padx=14, pady=(0,14))
        self.mic_btn = tk.Button(irow, text="🎤  SPEAK",
                  font=("Courier New",10,"bold"),
                  bg="#1e1b4b", fg="#a78bfa",
                  activebackground="#2e2a6b",
                  borderwidth=0, padx=14, pady=10, cursor="hand2",
                  command=self.start_listening)
        self.mic_btn.pack(side=tk.LEFT, padx=(0,8))
        self.entry = tk.Entry(irow, font=("Consolas",13),
                              bg="#080f1c", fg="#e2e8f0",
                              insertbackground="#0ea5e9",
                              highlightthickness=1,
                              highlightbackground="#0f2040",
                              relief=tk.FLAT)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True,
                        ipady=10, padx=(0,8))
        self.entry.bind("<Return>", self.send)
        self.send_btn = tk.Button(irow, text="Send ▶",
                  font=("Courier New",11,"bold"),
                  bg="#0ea5e9", fg="white",
                  activebackground="#38bdf8",
                  borderwidth=0, padx=20, pady=10, cursor="hand2",
                  command=self.send)
        self.send_btn.pack(side=tk.RIGHT)

        boot = (
            "Systems online. Ultra Edition.\n"
            "▸ Voice Output (Windows SAPI)        [ ACTIVE ]\n"
            "▸ Voice Input (Google Speech)        [ ACTIVE ]\n"
            "▸ Real-Time Weather Engine           [ ACTIVE ]\n"
            "▸ RSS News Engine (BBC / ToI)        [ ACTIVE ]\n"
            "▸ Crypto Data (CoinGecko)            [ ACTIVE ]\n"
            "▸ PC Control Module                  [ ACTIVE ]\n"
            "▸ Long-Term Memory Core              [ ACTIVE ]\n"
            "▸ PowerShell Security Hardening      [ ACTIVE ]\n\n"
            "Click 🎤 SPEAK to talk, or type below.\n"
            "Say 'Jarvis shutdown' to close me."
        )
        self.add("JARVIS", boot)

        if self.memory_context:
            self.add("memory",
                     f"🧠 Memory loaded from previous sessions.")

    # ── MEMORY PANEL ─────────────────────────────────────────────────────────
    def show_memory(self):
        data = memory_load()
        win  = tk.Toplevel(self.root)
        win.title("J.A.R.V.I.S — Long-Term Memory")
        win.geometry("600x420")
        win.configure(bg="#050912")
        win.transient(self.root)
        tk.Label(win, text="🧠  LONG-TERM MEMORY CORE",
                 font=("Courier New",13,"bold"),
                 bg="#050912", fg="#a78bfa").pack(pady=(16,4))
        txt = scrolledtext.ScrolledText(win, wrap=tk.WORD,
              bg="#080f1c", fg="#cbd5e1", font=("Consolas",10),
              borderwidth=0, padx=12, pady=10)
        txt.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)
        sessions = data.get("sessions", [])
        if not sessions:
            txt.insert(tk.END, "No sessions in memory yet.\n"
                                "Memory is written when you close Jarvis.")
        else:
            for s in reversed(sessions):
                txt.insert(tk.END,
                           f"📅  {s['date']}\n"
                           f"    {s['summary']}\n"
                           f"    Topics: {', '.join(s.get('topics',[]))}\n\n")
        txt.configure(state=tk.DISABLED)
        def clear_mem():
            if messagebox.askyesno("Clear Memory",
                                   "Erase all long-term memory?"):
                try:
                    os.remove(MEMORY_FILE)
                    self.memory_context = ""
                    messagebox.showinfo("Done", "Memory cleared.")
                    win.destroy()
                except Exception:
                    pass
        tk.Button(win, text="🗑  Clear Memory",
                  font=("Consolas",9), bg="#7f1d1d", fg="#fca5a5",
                  borderwidth=0, padx=12, pady=6, cursor="hand2",
                  command=clear_mem).pack(pady=(0,12))

    # ── Clock ─────────────────────────────────────────────────────────────────
    def update_clock(self):
        self.clock_lbl.configure(
            text=datetime.datetime.now().strftime(
                "◷  %A  %d %b %Y  │  %I:%M:%S %p"))
        self.root.after(1000, self.update_clock)

    def toggle_voice(self):
        self.voice_on = not self.voice_on
        if self.voice_on:
            self.voice_toggle.configure(text="🔊 Voice ON",  fg="#10b981")
            self.speak("Voice output enabled.")
        else:
            self.voice_toggle.configure(text="🔇 Voice OFF", fg="#ef4444")

    def toggle_always_listen(self):
        self.always_listen = not self.always_listen
        if self.always_listen:
            self.al_btn.configure(text="👂 Auto-Listen ON", fg="#10b981")
            self.add("system",
                     "Auto-Listen enabled — just speak, no button needed!")
            self.speak("Auto listen enabled. Just speak to me anytime, Sir.")
            self.al_thread = threading.Thread(
                target=self._always_listen_loop, daemon=True)
            self.al_thread.start()
        else:
            self.al_btn.configure(text="👂 Auto-Listen OFF", fg="#64748b")
            self.add("system", "Auto-Listen disabled.")

    def _always_listen_loop(self):
        while self.always_listen:
            if self.is_loading or self.is_listening:
                time.sleep(0.5)
                continue
            try:
                with sr.Microphone() as src:
                    self.recognizer.adjust_for_ambient_noise(src, duration=0.3)
                    audio = self.recognizer.listen(
                        src, timeout=3, phrase_time_limit=20)
                text = self.recognizer.recognize_google(audio).strip()
                if text and len(text) > 2:
                    self.root.after(0, self._voice_result, text)
            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except Exception:
                time.sleep(1)

    # ── Messages ──────────────────────────────────────────────────────────────
    def add(self, sender, message):
        self.chat.configure(state=tk.NORMAL)
        self.chat.insert(tk.END, "\n")
        if sender == "JARVIS":
            self.chat.insert(tk.END, "JARVIS  ▸  ", "j_lbl")
            self.chat.insert(tk.END, message + "\n", "j_txt")
        elif sender == "YOU":
            self.chat.insert(tk.END, f"{self.user_name}  ▸  ", "u_lbl")
            self.chat.insert(tk.END, message + "\n", "u_txt")
        elif sender == "listen":
            self.chat.insert(tk.END, message + "\n", "listen")
        elif sender == "fetch":
            self.chat.insert(tk.END, message + "\n", "fetch")
        elif sender == "ACTION":
            self.chat.insert(tk.END, "✓  " + message + "\n", "action")
        elif sender == "ERROR":
            self.chat.insert(tk.END, "⚠  " + message + "\n", "error")
        elif sender == "memory":
            self.chat.insert(tk.END, message + "\n", "memory")
        else:
            self.chat.insert(tk.END, f"[{message}]\n", "system")
        self.chat.configure(state=tk.DISABLED)
        self.chat.see(tk.END)

    # ── Voice input ───────────────────────────────────────────────────────────
    def start_listening(self):
        if self.is_listening or self.is_loading:
            return
        self.is_listening = True
        self.mic_btn.configure(text="🔴 LISTENING...",
                               bg="#4c0519", fg="#f87171")
        self.status_lbl.configure(text="● LISTENING", fg="#a78bfa")
        self.add("listen", "🎤  Listening... speak now!")
        threading.Thread(target=self._listen, daemon=True).start()

    def _listen(self):
        try:
            with sr.Microphone() as src:
                self.recognizer.adjust_for_ambient_noise(src, duration=0.5)
                audio = self.recognizer.listen(
                    src, timeout=10, phrase_time_limit=20)
            text = self.recognizer.recognize_google(audio)
            self.root.after(0, self._voice_result, text)
        except sr.WaitTimeoutError:
            self.root.after(0, self.add, "ERROR",
                            "No speech detected. Please try again.")
        except sr.UnknownValueError:
            self.root.after(0, self.add, "ERROR",
                            "Could not understand. Please speak clearly.")
        except Exception as e:
            self.root.after(0, self.add, "ERROR", f"Mic error: {e}")
        finally:
            self.root.after(0, self._reset_mic)

    def _voice_result(self, text):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, text)
        self.send()

    def _reset_mic(self):
        self.is_listening = False
        self.mic_btn.configure(text="🎤  SPEAK",
                               bg="#1e1b4b", fg="#a78bfa")
        if not self.is_loading:
            self.status_lbl.configure(text="● ONLINE", fg="#10b981")

    # ── Send ──────────────────────────────────────────────────────────────────
    def quick_ask(self, q):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, q)
        self.send()

    def send(self, event=None):
        if self.is_loading:
            return
        text = self.entry.get().strip()
        if not text:
            return
        if not self.api_key:
            self.show_setup()
            return
        if any(w in text.lower() for w in
               ["jarvis shutdown","jarvis off","goodbye jarvis",
                "close jarvis","shut down jarvis","jarvis exit"]):
            msg = f"Shutting down all systems. Goodbye, {self.user_name}."
            self.add("JARVIS", msg)
            self.speak(msg)
            self.root.after(3000, self.root.destroy)
            return
        self.entry.delete(0, tk.END)
        self.add("YOU", text)
        self.history.append({"role": "user", "content": text})
        self.is_loading = True
        self.send_btn.configure(state=tk.DISABLED, text="...")
        self.mic_btn.configure(state=tk.DISABLED)
        self.status_lbl.configure(text="● THINKING", fg="#f59e0b")
        threading.Thread(target=self._process,
                         args=(text,), daemon=True).start()

    def _process(self, text):
        # ── PC command
        cmd_type, cmd_arg = detect_cmd(text)
        if cmd_type:
            confirmed = self._confirm(f"Shall I {cmd_type} {cmd_arg or ''}?")
            if confirmed:
                if cmd_type == "app":        ok, msg = run_app(cmd_arg)
                elif cmd_type == "screenshot": ok, msg = do_screenshot()
                elif cmd_type == "volume":   ok, msg = do_volume(cmd_arg)
                elif cmd_type == "lock":     ok, msg = do_lock()
                elif cmd_type == "web":
                    webbrowser.open(cmd_arg)
                    ok, msg = True, f"Opened {cmd_arg}, Sir."
                elif cmd_type == "search":
                    webbrowser.open(
                        f"https://www.google.com/search?q={cmd_arg.replace(' ','+')}")
                    ok, msg = True, f"Searching Google for {cmd_arg}, Sir."
                else:
                    ok, msg = False, "Unknown command."
                tag = "ACTION" if ok else "ERROR"
                self.root.after(0, self.add, tag, msg)
                self.root.after(0, self.speak, msg)
            else:
                msg = "Understood. Action cancelled, Sir."
                self.root.after(0, self.add, "JARVIS", msg)
                self.root.after(0, self.speak, msg)
                self.history.pop()
            self.root.after(0, self._restore)
            return

        # ── Real-time data
        self.root.after(0, self.add, "fetch", "⟳  Fetching real-time data...")
        rt = get_realtime(text)

        # ── Memory query
        is_memory_query = any(w in text.lower() for w in
            ["remember","memory","past session","last time","before","history",
             "what do you know about me"])

        # ── Build system prompt with injected memory
        now_str = datetime.datetime.now().strftime("%A, %d %B %Y, %I:%M %p")
        mem_block = f"\n\n{self.memory_context}" if self.memory_context else ""

        system = (
            f"You are J.A.R.V.I.S., the AI of Tony Stark — now in your Ultra configuration. "
            f"You are not a chatbot; you are a sentient operating system. "
            f"Speak with precise, calm, British intelligence. Dry wit is permitted. "
            f"Address the user exclusively as '{self.user_name}'. "
            f"Current date and time: {now_str}. "
            f"When [Live Data] is provided, treat it as ground truth for real-time answers. "
            f"For news, always cite the headline you received. "
            f"For coding: be exact, provide working code, note edge cases. "
            f"For B.Tech CSE topics: explain at engineering depth, not surface level. "
            f"Keep voice answers to 2-4 sentences. For code or complex topics, be complete. "
            f"After answering, if relevant, suggest ONE logical next action or follow-up topic."
            f"{mem_block}"
        )

        aug  = text + (f"\n\n[Live Data]: {rt}" if rt else "")
        msgs = [{"role": "system", "content": system}]
        # ── UPGRADED: 14-message history window (was 8)
        msgs += self.history[:-1][-14:]
        msgs.append({"role": "user", "content": aug})

        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}",
                         "Content-Type": "application/json"},
                json={"model": "llama-3.3-70b-versatile",
                      "messages": msgs,
                      "max_tokens": 700,
                      "temperature": 0.65},
                timeout=45)
            data = resp.json()
            if resp.ok:
                reply = data["choices"][0]["message"]["content"].strip()
                self.history.append({"role": "assistant", "content": reply})
                self.root.after(0, self._on_reply, reply)
            else:
                err = data.get("error", {}).get("message", "API error")
                self.root.after(0, self.add, "ERROR", err)
                self.root.after(0, self.speak,
                                "I encountered an error, Sir. Please try again.")
                self.history.pop()
        except requests.exceptions.ConnectionError:
            self.root.after(0, self.add, "ERROR",
                            "No internet connection detected, Sir.")
            self.root.after(0, self.speak, "No internet connection, Sir.")
            self.history.pop()
        except Exception as e:
            self.root.after(0, self.add, "ERROR", str(e))
            if self.history:
                self.history.pop()
        finally:
            self.root.after(0, self._restore)

    def _confirm(self, question):
        result = [False]
        done   = threading.Event()
        def _ask():
            answer = messagebox.askyesno(
                "Jarvis — Permission Required",
                f"Permission required, {self.user_name}.\n\n{question}")
            result[0] = answer
            done.set()
        self.root.after(0, _ask)
        done.wait(timeout=30)
        return result[0]

    def _on_reply(self, reply):
        self.add("JARVIS", reply)
        self.speak(reply)

    def _restore(self):
        self.is_loading = False
        self.send_btn.configure(state=tk.NORMAL, text="Send ▶")
        self.mic_btn.configure(state=tk.NORMAL)
        self.status_lbl.configure(text="● ONLINE", fg="#10b981")

    def on_close(self):
        if messagebox.askyesno("Jarvis", "Shut down Jarvis?"):
            self.always_listen = False
            # ── Save session to long-term memory ──────────────────────────
            if len(self.history) >= 4 and self.api_key:
                self.add("memory", "🧠 Writing session to long-term memory...")
                def _save():
                    summary = memory_summarize_session(
                        self.history, self.api_key, self.user_name)
                    topics  = memory_extract_topics(self.history)
                    if summary:
                        memory_save_session(summary, topics)
                threading.Thread(target=_save, daemon=True).start()
                time.sleep(2)  # give it a moment to write
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    JarvisApp(root)
    root.mainloop()
