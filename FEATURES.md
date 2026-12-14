# MOU — All feature and note.

**Assistant Name:** MOU (Buggu)  
**Version:** Still rolling  
**last update:** 13/12/2026 
**File:** `MOU/FEATURES.md` — Only full reference.

---

## ১. অ্যাসিস্ট্যান্ট কী কী করতে পারে (সারসংক্ষেপ)

| ক্ষমতা | বিস্তারিত | স্ট্যাটাস |
|--------|-----------|----------|
| AI চ্যাট | যেকোনো প্রশ্ন/আলোচনা — বাংলায় উত্তর, কোড/টার্ম ইংরেজি | ✅ (API key বা Ollama লাগে) |
| Hybrid Brain | Cloud আগে, ব্যর্থ হলে Local | ✅ |
| Web Search | DuckDuckGo দিয়ে সার্চ (API key লাগে না) | ✅ |
| ফাইল লিস্ট | ডিরেক্টরির ফাইল/ফোল্ডার দেখানো | ✅ |
| ফাইল পড়া | টেক্সট ফাইল পড়া (সর্বোচ্চ ~64 KB) | ✅ |
| Shell কমান্ড | নিরাপদ allowlist বাইনারি চালানো | ✅ |
| মেমোরি | কথোপকথন মনে রাখা, fact মনে রাখা, মুছে ফেলা | ✅ |
| হার্ডওয়্যার অ্যাডাপ্ট | RAM/CPU/GPU দেখে context/model/thread অটো সেট | ✅ |
| ডাইনামিক প্লাগইন | `plugins/` ফোল্ডারে `.py` রাখলে অটো লোড | ✅ |
| CLI / REPL | ইন্টারঅ্যাকটিভ চ্যাট + one-shot মোড | ✅ |
| Offline গাইড | Provider না থাকলে সেটআপ নির্দেশনা দেয় | ✅ |
| লগ | `logs/mou.log` এ রোটেটিং লগ | ✅ |
| ভয়েস / GUI | — | ❌ এখনো নেই (Phase 4) |
| Reminder / Task | — | ❌ এখনো নেই (Phase 2) |
| Streaming reply | — | ❌ এখনো নেই |
| Tool-calling loop (LLM নিজে প্লাগইন বাছে) | — | ❌ এখনো নেই |

---

## ২. চালু করার উপায়

```bash
cd MOU
pip install -r requirements.txt
cp .env.example .env          # API key দিলে AI চ্যাট কাজ করবে
PYTHONPATH=. python -m mou                # ইন্টারঅ্যাকটিভ REPL
PYTHONPATH=. python -m mou --once "প্রম্পট"
PYTHONPATH=. python -m mou --status
PYTHONPATH=. python -m mou --local-only   # শুধু Ollama
```

### CLI ফ্ল্যাগ (সব)

| ফ্ল্যাগ | কাজ |
|---------|-----|
| (কোনো ফ্ল্যাগ নেই) | Interactive REPL চালু |
| `--once "টেক্সট"` | একবার উত্তর দিয়ে বের হয়ে যাওয়া |
| `--status` | Hardware + Brain + Plugins ডায়াগনস্টিকস প্রিন্ট করে বের হওয়া |
| `--local-only` | Cloud বাদ, শুধু Ollama |
| `-h` / `--help` | argparse হেল্প |

---

## ৩. REPL বিল্ট-ইন কমান্ড (চ্যাট বক্সে লিখলে)

| লিখবে | কাজ |
|--------|-----|
| `exit` / `quit` / `q` / `বের হও` / `bye` | অ্যাপ বন্ধ |
| `help` / `/help` / `সাহায্য` / `?` | হেল্প মেনু (Bangla) |
| `status` / `/status` | Hardware tier, RAM, CPU, GPU, providers ✓/✗, plugins লিস্ট |
| `clear` / `মুছে ফেল` / `forget memory` / `clear memory` | কথোপকথন মেমোরি মুছে ফেলা |

অন্য যেকোনো টেক্সট → আগে প্লাগইন ম্যাচ চেষ্টা → না মিললে AI Brain।

---

## ৪. প্লাগইন কমান্ড (সব ট্রিগার + উদাহরণ)

প্লাগইন **আগে** ম্যাচ হয়; ম্যাচ না হলে Brain-এ যায়।

### ৪.১ web_search

**নাম:** `web_search`  
**কাজ:** DuckDuckGo HTML সার্চ, টপ ৫ রেজাল্ট (টাইটেল + URL)  
**API key লাগে না**

| ট্রিগার প্যাটার্ন | উদাহরণ |
|-------------------|--------|
| `search ...` | `search artificial intelligence` |
| `google ...` | `google weather Dhaka` |
| `খুঁজ ...` | `খুঁজ পাইথন টিউটোরিয়াল` |
| `সার্চ ...` | `সার্চ করো machine learning` |
| `search for ...` | `search for best free LLM` |
| `খুঁজ করো ...` / `সার্চ করো ...` | `সার্চ করো বাংলা নিউজ` |

---

### ৪.২ file_ops

**নাম:** `file_ops`  
**কাজ:** ডিরেক্টরি লিস্ট (সর্বোচ্চ ১০০ এন্ট্রি) অথবা টেক্সট ফাইল পড়া (সর্বোচ্চ ৬৪,০০০ বাইট; আউটপুট প্রিভিউ ~৪০০০ অক্ষর)  
**রিলেটিভ পাথ** → `MOU/data/` এর নিচে resolve হয়  
**অ্যাবসলিউট / `~` পাথ** সাপোর্টেড

| ট্রিগার | উদাহরণ |
|---------|--------|
| `list PATH` | `list .` |
| `dir PATH` | `dir /home` |
| `ls PATH` | `ls data` |
| `ফাইল দেখাও PATH` | `ফাইল দেখাও .` |
| `read PATH` | `read mou.db` (বাইনারি হলে error) |
| `cat PATH` | `cat notes.txt` |
| `পড় PATH` / `পড়াও PATH` | `পড়াও file notes.txt` |
| `read file PATH` | `read file README.md` |

সীমা:
- ফাইল > 64 KB → `"File too large"`
- ডিরেক্টরি না থাকলে → `"Not a directory: ..."`
- ফাইল না থাকলে → `"File not found: ..."`

---

### ৪.৩ shell_exec

**নাম:** `shell_exec`  
**কাজ:** allowlist-এ থাকা বাইনারি চালানো (shell=False, timeout ১৫ সেকেন্ড)  
**Arbitrary shell নিষিদ্ধ**

| ট্রিগার | উদাহরণ |
|---------|--------|
| `run CMD` | `run date` |
| `execute CMD` | `execute uname -a` |
| `shell CMD` | `shell whoami` |
| `কমান্ড CMD` | `কমান্ড pwd` |

**Allowlist (শুধু এগুলো):**

```
echo, date, whoami, pwd, uname, uptime,
ls, cat, head, tail, wc, df, free,
python, python3, pip, pip3
```

অন্য বাইনারি → `"Binary 'X' not in allowlist. Allowed: [...]"`  
Timeout → `"Command timed out"`

উদাহরণ:
- `run date`
- `run whoami`
- `run free -h`  (যদি `free` allowlist-এ থাকে — আছে)
- `run ls -la`   (`ls` আছে)
- `run rm -rf /` → **ব্লক** (rm allowlist-এ নেই)

---

### ৪.৪ memory (প্লাগইন)

**নাম:** `memory`  
**কাজ:** কথোপকথন মুছা, fact মনে রাখা

| ট্রিগার | উদাহরণ | ফল |
|---------|--------|-----|
| `clear` / `forget` / `মুছে ফেল` / `ভুলে যা` (+ optional memory/history/সব) | `forget memory` | Conversation turns মুছে যায় |
| `remember that ...` | `remember that I like Python` | Fact সেভ |
| `মনে রাখ ...` | `মনে রাখ আমার নাম রাকিব` | Fact সেভ |
| `remember ...` | `remember my timezone is BST` | Fact সেভ |

নোট: REPL-এ `clear` / `মুছে ফেল` বিল্ট-ইন fast-path-ও আছে (একই কাজ)।

Memory store ভিতরে:
- `add_turn(role, content, meta)`
- `get_recent(limit)` — ডিফল্ট context window: `MAX_MEMORY_TURNS` (ডিফল্ট ২০)
- `set_preference` / `get_preference`
- `add_fact` / `search` (LIKE keyword; Chroma থাকলে semantic)
- DB পাথ fallback: `data/mou.db` → `~/.mou/mou.db` → `/tmp/mou_ai/mou.db` → in-memory

---

## ৫. AI Brain (Hybrid)

### Provider অর্ডার (ডিফল্ট: cloud-first)

1. **Groq** (`GROQ_API_KEY`) — মডেল ডিফল্ট: `llama-3.1-8b-instant`
2. **Gemini** (`GEMINI_API_KEY`) — মডেল ডিফল্ট: `gemini-1.5-flash`
3. **OpenRouter** (`OPENROUTER_API_KEY`) — মডেল ডিফল্ট: `google/gemini-flash-1.5`
4. **Ollama** (local) — `http://localhost:11434`

`--local-only` দিলে শুধু Ollama।

### Ollama fallback মডেল লিস্ট (ইনস্টল না থাকলে অন্যটা খোঁজে)

```
phi3:mini → gemma2:2b → qwen2:0.5b → qwen2:1.5b → llama3.2:1b
```

Hardware tier অনুযায়ী ডিফল্ট local model:
- **low** → `qwen2:0.5b`
- **mid** → `phi3:mini`
- **high** → `gemma2:2b`

### System prompt নীতি

- Non-technical আলোচনায় **বাংলায়** উত্তর
- কোড, ভেরিয়েবল, কমান্ড, লগ, টেকনিক্যাল টার্ম **ইংরেজি**
- সংক্ষিপ্ত, স্পষ্ট; না জানলে বলা

সফল উত্তরের শেষে ট্যাগ: `〔groq〕` / `〔gemini〕` / `〔openrouter〕` / `〔ollama〕`

কোনো provider না থাকলে পূর্ণ offline সেটআপ গাইড (Groq + Ollama) দেখায়।

---

## ৬. Hardware Profiler (অটো)

স্টার্টআপে `psutil` (+ optional `GPUtil`) দিয়ে মাপে।

| Tier | শর্ত (আনুমানিক) | max_context | max_threads | vector memory | recommended local model |
|------|------------------|-------------|-------------|---------------|-------------------------|
| low | RAM < 4 GB বা CPU ≤ 2 | 1024 | 1–2 | বন্ধ | qwen2:0.5b |
| mid | মাঝামাঝি | 4096 | 2–4 | RAM ≥ 8 হলে | phi3:mini |
| high | RAM ≥ 12 ও CPU ≥ 6 (GPU থাকলে আরও) | 8192 | 4–8 | চালু | gemma2:2b |

মাপা হয়: total/available RAM (GB), CPU count, CPU freq MHz, GPU name + VRAM MB।

---

## ৭. কনফিগ / এনভায়রনমেন্ট (`.env`)

| ভেরিয়েবল | ডিফল্ট | মানে |
|-----------|--------|------|
| `ASSISTANT_NAME` | MOU | নাম |
| `SYSTEM_LANGUAGE` | bn | bn / en |
| `GROQ_API_KEY` | (খালি) | Cloud primary |
| `GEMINI_API_KEY` | (খালি) | Cloud |
| `OPENROUTER_API_KEY` | (খালি) | Cloud |
| `OPENAI_API_KEY` | (খালি) | রিজার্ভড (provider চেইনে এখন সরাসরি নেই) |
| `GROQ_MODEL` | llama-3.1-8b-instant | |
| `GEMINI_MODEL` | gemini-1.5-flash | |
| `OPENROUTER_MODEL` | google/gemini-flash-1.5 | |
| `OLLAMA_BASE_URL` | http://localhost:11434 | |
| `OLLAMA_MODEL` | phi3:mini | tier override করতে পারে |
| `MAX_MEMORY_TURNS` | 20 | context history |
| `REQUEST_TIMEOUT` | 30 | সেকেন্ড |

ফাইল: `.env.example` কপি করে `.env` বানাও। কী কখনো কোডে hardcode হয় না।

---

## ৮. ফোল্ডার ও রানটাইম ফাইল

```
MOU/
├── FEATURES.md          ← এই নোট
├── project_plan.md
├── requirements.txt
├── .env.example
├── .env                 ← তুমি তৈরি করবে
├── mou/                 ← প্যাকেজ
│   ├── main.py          ← CLI
│   ├── __main__.py      ← python -m mou
│   ├── config/settings.py
│   ├── core/
│   │   ├── hardware_profiler.py
│   │   ├── plugin_manager.py
│   │   ├── brain/       ← hybrid + providers
│   │   └── memory/      ← sqlite + optional chroma
│   ├── plugins/         ← এখানে নতুন .py রাখলে অটো লোড
│   └── utils/logger.py
├── data/
│   └── mou.db           ← SQLite মেমোরি
└── logs/
    └── mou.log          ← Rotating log (5 MB × 3 backup)
```

নতুন প্লাগইন: `mou/plugins/my_tool.py` এ `BasePlugin` subclass → রিস্টার্ট → অটো রেজিস্টার।

---

## ৯. ডিপেন্ডেন্সি

**Required (`requirements.txt`):**
- python-dotenv, requests, psutil
- groq, google-generativeai, openai
- beautifulsoup4

**Optional (কমেন্ট আউট):**
- GPUtil — GPU নাম/VRAM
- chromadb — vector semantic memory (tier mid/high + ENABLE_VECTOR_MEMORY)

---

## ১০. নিরাপত্তা / সীমা (ছোট কিছুও)

- Shell: **শুধু allowlist**, `shell=False`, timeout ১৫s
- ফাইল রিড: ৬৪ KB ক্যাপ; রিলেটিভ পাথ `data/` এ সীমাবদ্ধ (অ্যাবসলিউট দিলে বাইরেও পড়া যায়)
- ফাইল লিস্ট: সর্বোচ্চ ১০০ এন্ট্রি
- API কী: শুধু `.env`
- লগ: `logs/mou.log` (sensitive কী লগ হয় না ডিজাইন অনুযায়ী)
- SQLite: WAL mode, busy_timeout, path fallback
- কোনো ভয়েস/মাইক/সিস্টেম শাটডাউন/অ্যাপ লঞ্চ **এই কোডবেসে নেই** (পুরনো `personal_ai_assistant/` আলাদা লিগ্যাসি)

---

## ১১. যা এখনো নেই (সৎ তালিকা)

- ভয়েস ইনপুট/আউটপুট / wake word
- GUI / TUI
- Reminder, alarm, calendar
- Wikipedia / YouTube / Weather ডেডিকেটেড প্লাগইন
- PC automation (window, volume, brightness, screenshot)
- LLM function-calling লুপ (মডেল নিজে প্লাগইন সিলেক্ট)
- Streaming টোকেন আউটপুট
- Multi-user / auth
- ইমেজ জেনারেশন

এগুলো `project_plan.md` Phase 2–4 এ প্ল্যান করা।

---

## ১২. দ্রুত টেস্ট চেকলিস্ট

```bash
PYTHONPATH=. python -m mou --status
PYTHONPATH=. python -m mou --once "run date"
PYTHONPATH=. python -m mou --once "list ."
PYTHONPATH=. python -m mou --once "search python"
PYTHONPATH=. python -m mou --once "remember that test fact 1"
PYTHONPATH=. python -m mou --once "কেমন আছো?"    # key না থাকলে offline গাইড
```

---

*এই ফাইল = MOU-এর বর্তমান ক্ষমতার সম্পূর্ণ ইনভেন্টরি। কোড বদলালে এই নোটও আপডেট করতে হবে।*
