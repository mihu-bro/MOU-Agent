"""
MOU Full GUI Body — Web Control Panel
Screens: Chat | Voice | Memory | Settings (API)
Animations + direct core wiring.
  python -m mou --web
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

from mou.config.settings import Settings
from mou.core.hardware_profiler import get_hardware_profile
from mou.core.unified_router import UnifiedRouter
from mou.gui.api_settings import (
    EDITABLE_KEYS,
    apply_to_settings,
    public_settings,
    read_env_file,
    write_env_keys,
)
from mou.utils.logger import logger

HOST = "127.0.0.1"
PORT = 8765

_router: Optional[UnifiedRouter] = None
_profile = None
_lock = threading.Lock()


def _get_router() -> UnifiedRouter:
    global _router, _profile
    with _lock:
        if _router is None:
            _profile = get_hardware_profile()
            _router = UnifiedRouter()
        return _router


def _reload_brain() -> None:
    """Recreate router so new API keys take effect."""
    global _router
    with _lock:
        old = _router
        _router = UnifiedRouter()
        if old and hasattr(old.memory, "close"):
            try:
                old.memory.close()
            except Exception:
                pass


HTML = r"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>MOU — AI Body</title>
<style>
:root {
  --bg: #070b12;
  --panel: #0f1623;
  --card: #151e2e;
  --border: #243044;
  --text: #e8eef7;
  --muted: #8b9bb4;
  --accent: #3b82f6;
  --accent2: #8b5cf6;
  --ok: #22c55e;
  --warn: #f59e0b;
  --bad: #ef4444;
  --user: #1a3358;
  --bot: #132a1c;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: "Segoe UI", system-ui, sans-serif;
  background: var(--bg); color: var(--text);
  height: 100vh; display: grid;
  grid-template-columns: 240px 1fr;
  overflow: hidden;
}
/* sidebar */
aside {
  background: linear-gradient(180deg, #0d1420 0%, #0a1018 100%);
  border-right: 1px solid var(--border);
  padding: 24px 14px; display: flex; flex-direction: column;
}
.logo {
  font-size: 1.8rem; font-weight: 800; letter-spacing: 3px;
  background: linear-gradient(90deg, var(--accent), var(--accent2));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  animation: glow 3s ease-in-out infinite;
}
@keyframes glow {
  0%,100% { filter: brightness(1); }
  50% { filter: brightness(1.35); }
}
.sub { color: var(--muted); font-size: .8rem; margin: 4px 0 28px; }
nav button {
  width: 100%; text-align: left; padding: 12px 14px; margin-bottom: 6px;
  border: 1px solid transparent; border-radius: 12px;
  background: transparent; color: var(--text); cursor: pointer;
  font-size: .95rem; transition: .2s;
}
nav button:hover { background: var(--card); }
nav button.active {
  background: linear-gradient(90deg, rgba(59,130,246,.2), rgba(139,92,246,.15));
  border-color: rgba(59,130,246,.4);
}
.hw {
  margin-top: auto; padding-top: 16px; border-top: 1px solid var(--border);
  font-size: .8rem; color: var(--muted);
}
.hw b { color: var(--text); }
/* main */
main { display: flex; flex-direction: column; height: 100vh; position: relative; }
.screen { display: none; flex-direction: column; height: 100%; animation: fadeIn .35s ease; }
.screen.active { display: flex; }
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: none; }
}
.topbar {
  padding: 16px 24px; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between;
}
.topbar h2 { font-size: 1.15rem; font-weight: 600; }
.badge {
  font-size: .75rem; padding: 4px 10px; border-radius: 20px;
  background: var(--card); border: 1px solid var(--border); color: var(--muted);
}
.badge.on { border-color: var(--ok); color: var(--ok); }

/* CHAT */
#chat-log {
  flex: 1; overflow-y: auto; padding: 20px 24px;
  display: flex; flex-direction: column; gap: 12px;
}
.msg {
  max-width: 78%; padding: 12px 16px; border-radius: 16px;
  line-height: 1.5; white-space: pre-wrap; font-size: .95rem;
  animation: msgIn .3s ease;
}
@keyframes msgIn {
  from { opacity: 0; transform: scale(.96) translateY(6px); }
  to { opacity: 1; transform: none; }
}
.msg.user { align-self: flex-end; background: var(--user); border-bottom-right-radius: 4px; }
.msg.bot { align-self: flex-start; background: var(--bot); border: 1px solid #1e3d28; border-bottom-left-radius: 4px; }
.msg.sys { align-self: center; color: var(--muted); font-size: .85rem; background: transparent; }
.composer {
  padding: 14px 20px 18px; border-top: 1px solid var(--border); background: var(--panel);
}
.quick { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.quick button {
  padding: 6px 12px; border-radius: 20px; border: 1px solid var(--border);
  background: var(--card); color: var(--text); cursor: pointer; font-size: .82rem;
}
.quick button:hover { border-color: var(--accent); }
.row { display: flex; gap: 10px; }
#inp {
  flex: 1; padding: 14px 18px; border-radius: 14px;
  border: 1px solid var(--border); background: var(--bg); color: var(--text);
  font-size: 1rem; outline: none;
}
#inp:focus { border-color: var(--accent); }
#send {
  padding: 0 22px; border: none; border-radius: 14px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: #fff; font-weight: 600; cursor: pointer;
}
#send:disabled { opacity: .5; }

/* VOICE */
.voice-body {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 28px;
}
.orb {
  width: 160px; height: 160px; border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, #60a5fa, #3b82f6 40%, #1e3a8a 80%);
  box-shadow: 0 0 0 0 rgba(59,130,246,.5);
  animation: pulse 2.2s ease-in-out infinite;
  display: flex; align-items: center; justify-content: center;
  font-size: 2.2rem; font-weight: 800; color: #fff;
}
.orb.listening {
  animation: pulseFast 1s ease-in-out infinite;
  background: radial-gradient(circle at 35% 35%, #34d399, #059669 50%, #064e3b);
}
.orb.active {
  animation: pulseFast .7s ease-in-out infinite;
  background: radial-gradient(circle at 35% 35%, #c4b5fd, #8b5cf6 45%, #4c1d95);
}
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(59,130,246,.45); transform: scale(1); }
  70% { box-shadow: 0 0 0 28px rgba(59,130,246,0); transform: scale(1.03); }
  100% { box-shadow: 0 0 0 0 rgba(59,130,246,0); transform: scale(1); }
}
@keyframes pulseFast {
  0% { box-shadow: 0 0 0 0 rgba(52,211,153,.5); transform: scale(1); }
  70% { box-shadow: 0 0 0 36px rgba(52,211,153,0); transform: scale(1.06); }
  100% { box-shadow: 0 0 0 0 rgba(52,211,153,0); transform: scale(1); }
}
.voice-status { font-size: 1.1rem; color: var(--muted); }
.voice-hint { color: var(--muted); font-size: .9rem; max-width: 360px; text-align: center; line-height: 1.5; }
.voice-actions { display: flex; gap: 12px; }
.voice-actions button {
  padding: 12px 22px; border-radius: 12px; border: 1px solid var(--border);
  background: var(--card); color: var(--text); cursor: pointer; font-weight: 600;
}
.voice-actions button.primary {
  background: linear-gradient(135deg, var(--accent), var(--accent2)); border: none; color: #fff;
}

/* MEMORY */
.mem-body { flex: 1; overflow-y: auto; padding: 20px 24px; }
.mem-toolbar { display: flex; gap: 10px; margin-bottom: 16px; }
.mem-toolbar button {
  padding: 8px 14px; border-radius: 10px; border: 1px solid var(--border);
  background: var(--card); color: var(--text); cursor: pointer;
}
.mem-toolbar button.danger { border-color: var(--bad); color: #fca5a5; }
.mem-item {
  background: var(--card); border: 1px solid var(--border);
  border-radius: 12px; padding: 12px 14px; margin-bottom: 10px;
  animation: msgIn .25s ease;
}
.mem-item .role { font-size: .75rem; color: var(--accent); margin-bottom: 4px; }
.mem-item .txt { font-size: .9rem; white-space: pre-wrap; color: var(--text); }
.mem-item .meta { font-size: .72rem; color: var(--muted); margin-top: 6px; }

/* SETTINGS */
.set-body { flex: 1; overflow-y: auto; padding: 20px 24px; max-width: 720px; }
.field { margin-bottom: 16px; }
.field label { display: block; font-size: .82rem; color: var(--muted); margin-bottom: 6px; }
.field input {
  width: 100%; padding: 12px 14px; border-radius: 10px;
  border: 1px solid var(--border); background: var(--bg); color: var(--text);
  font-size: .95rem;
}
.field input:focus { outline: none; border-color: var(--accent); }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
@media (max-width: 800px) {
  body { grid-template-columns: 1fr; }
  aside { display: none; }
  .grid2 { grid-template-columns: 1fr; }
}
.btn-save {
  margin-top: 8px; padding: 12px 24px; border: none; border-radius: 12px;
  background: linear-gradient(135deg, var(--ok), #16a34a); color: #fff;
  font-weight: 700; cursor: pointer; font-size: 1rem;
}
.toast {
  position: fixed; bottom: 24px; right: 24px; padding: 12px 18px;
  background: var(--card); border: 1px solid var(--ok); border-radius: 12px;
  color: var(--ok); display: none; z-index: 99; animation: msgIn .3s ease;
}
.prov { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0 20px; }
.prov span {
  padding: 6px 12px; border-radius: 8px; font-size: .8rem;
  background: var(--card); border: 1px solid var(--border);
}
.prov span.on { border-color: var(--ok); color: var(--ok); }
.prov span.off { border-color: var(--bad); color: #f87171; }
</style>
</head>
<body>
<aside>
  <div class="logo">MOU</div>
  <div class="sub">Personal AI Body</div>
  <nav>
    <button class="active" data-screen="chat" onclick="go('chat')">💬  Chat</button>
    <button data-screen="voice" onclick="go('voice')">🎙  Voice</button>
    <button data-screen="memory" onclick="go('memory')">🧠  Memory</button>
    <button data-screen="settings" onclick="go('settings')">⚙️  API / Settings</button>
  </nav>
  <div class="hw">
    <div>Tier: <b id="hw-tier">—</b></div>
    <div>RAM: <b id="hw-ram">—</b></div>
    <div style="margin-top:8px">Brain: <b id="hw-brain">—</b></div>
  </div>
</aside>

<main>
  <!-- CHAT -->
  <section id="screen-chat" class="screen active">
    <div class="topbar">
      <h2>Chat</h2>
      <span class="badge" id="chat-badge">Ready</span>
    </div>
    <div id="chat-log"></div>
    <div class="composer">
      <div class="quick">
        <button onclick="quick('র‍্যাম কত')">RAM</button>
        <button onclick="quick('নতুন ফোল্ডার খোলো')">ফোল্ডার</button>
        <button onclick="quick('list notes')">নোট</button>
        <button onclick="quick('ফাইল সাজাও')">ফাইল সাজাও</button>
        <button onclick="quick('help')">Help</button>
      </div>
      <div class="row">
        <input id="inp" placeholder="বাংলা বা English লিখুন..." autofocus
          onkeydown="if(event.key==='Enter')sendChat()"/>
        <button id="send" onclick="sendChat()">পাঠাও</button>
      </div>
    </div>
  </section>

  <!-- VOICE -->
  <section id="screen-voice" class="screen">
    <div class="topbar">
      <h2>Voice</h2>
      <span class="badge" id="voice-badge">Idle</span>
    </div>
    <div class="voice-body">
      <div class="orb" id="orb">MOU</div>
      <div class="voice-status" id="voice-status">Wake word এর অপেক্ষায়</div>
      <div class="voice-hint">
        Terminal-এ <code style="color:#93c5fd">python -m mou --voice</code> চালালে
        মাইক্রোফোন + wake word কাজ করবে।<br/>
        এখান থেকে স্ট্যাটাস দেখুন ও টেস্ট কমান্ড পাঠান।
      </div>
      <div class="voice-actions">
        <button class="primary" onclick="voiceDemo('listening')">Listening demo</button>
        <button onclick="voiceDemo('active')">Active demo</button>
        <button onclick="voiceDemo('idle')">Idle</button>
        <button onclick="quick('র‍্যাম কত'); go('chat')">টেস্ট কমান্ড</button>
      </div>
    </div>
  </section>

  <!-- MEMORY -->
  <section id="screen-memory" class="screen">
    <div class="topbar">
      <h2>Memory</h2>
      <span class="badge" id="mem-count">0 turns</span>
    </div>
    <div class="mem-body">
      <div class="mem-toolbar">
        <button onclick="loadMemory()">↻ Refresh</button>
        <button class="danger" onclick="clearMemory()">🗑 Clear all</button>
      </div>
      <div id="mem-list"></div>
    </div>
  </section>

  <!-- SETTINGS -->
  <section id="screen-settings" class="screen">
    <div class="topbar">
      <h2>API & Settings</h2>
      <span class="badge">Direct → Core</span>
    </div>
    <div class="set-body">
      <div class="prov" id="prov-list"></div>
      <p style="color:var(--muted);font-size:.85rem;margin-bottom:16px">
        API key সেভ করলে <b>.env</b> এ লেখা হয় ও brain সাথে সাথে reload হয়।
        খালি রাখলে পুরনো মান অপরিবর্তিত।
      </p>
      <div class="grid2">
        <div class="field"><label>GROQ_API_KEY</label><input id="GROQ_API_KEY" type="password" placeholder="gsk_..."/></div>
        <div class="field"><label>GEMINI_API_KEY</label><input id="GEMINI_API_KEY" type="password" placeholder="AIza..."/></div>
        <div class="field"><label>OPENROUTER_API_KEY</label><input id="OPENROUTER_API_KEY" type="password"/></div>
        <div class="field"><label>OPENAI_API_KEY</label><input id="OPENAI_API_KEY" type="password"/></div>
        <div class="field"><label>GROQ_MODEL</label><input id="GROQ_MODEL" placeholder="llama-3.1-8b-instant"/></div>
        <div class="field"><label>OLLAMA_MODEL</label><input id="OLLAMA_MODEL" placeholder="phi3:mini"/></div>
        <div class="field"><label>OLLAMA_BASE_URL</label><input id="OLLAMA_BASE_URL" placeholder="http://localhost:11434"/></div>
        <div class="field"><label>ASSISTANT_NAME</label><input id="ASSISTANT_NAME" placeholder="MOU"/></div>
        <div class="field"><label>WAKE_WORD</label><input id="WAKE_WORD" placeholder="mou"/></div>
        <div class="field"><label>TTS_VOICE_BN</label><input id="TTS_VOICE_BN" placeholder="bn-BD-NabanitaNeural"/></div>
      </div>
      <button class="btn-save" onclick="saveSettings()">💾 Save & Reload Core</button>
    </div>
  </section>
</main>
<div class="toast" id="toast"></div>

<script>
const chatLog = document.getElementById('chat-log');

function go(name) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('nav button').forEach(b => b.classList.remove('active'));
  document.getElementById('screen-' + name).classList.add('active');
  document.querySelector(`nav button[data-screen="${name}"]`).classList.add('active');
  if (name === 'memory') loadMemory();
  if (name === 'settings') loadSettings();
}

function addMsg(role, text) {
  const d = document.createElement('div');
  d.className = 'msg ' + role;
  d.textContent = text;
  chatLog.appendChild(d);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function toast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.style.display = 'block';
  setTimeout(() => t.style.display = 'none', 2800);
}

async function refreshStatus() {
  const r = await fetch('/api/status');
  const s = await r.json();
  document.getElementById('hw-tier').textContent = s.tier || '—';
  document.getElementById('hw-ram').textContent = s.ram || '—';
  const online = Object.entries(s.brain || {}).filter(([,v]) => v).map(([k]) => k);
  document.getElementById('hw-brain').textContent = online.join(', ') || 'none';
  const badge = document.getElementById('chat-badge');
  if (online.length) { badge.textContent = 'Online: ' + online[0]; badge.classList.add('on'); }
  else { badge.textContent = 'Offline mode'; badge.classList.remove('on'); }
  // providers on settings
  const pl = document.getElementById('prov-list');
  if (pl) {
    pl.innerHTML = Object.entries(s.brain || {}).map(([k,v]) =>
      `<span class="${v?'on':'off'}">${v?'✓':'✗'} ${k}</span>`).join('');
  }
}

async function sendChat() {
  const inp = document.getElementById('inp');
  const text = inp.value.trim();
  if (!text) return;
  inp.value = '';
  addMsg('user', text);
  const btn = document.getElementById('send');
  btn.disabled = true;
  document.getElementById('chat-badge').textContent = 'Thinking...';
  try {
    const r = await fetch('/api/chat', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({text})
    });
    const j = await r.json();
    addMsg('bot', j.message || '(খালি)');
    await refreshStatus();
  } catch(e) { addMsg('bot', 'Error: ' + e); }
  btn.disabled = false;
  document.getElementById('chat-badge').textContent = 'Ready';
  inp.focus();
}

function quick(t) {
  document.getElementById('inp').value = t;
  if (document.getElementById('screen-chat').classList.contains('active')) sendChat();
  else { go('chat'); setTimeout(sendChat, 200); }
}

function voiceDemo(mode) {
  const orb = document.getElementById('orb');
  const st = document.getElementById('voice-status');
  const badge = document.getElementById('voice-badge');
  orb.className = 'orb';
  if (mode === 'listening') {
    orb.classList.add('listening');
    st.textContent = 'Listening for wake word...';
    badge.textContent = 'Listening';
  } else if (mode === 'active') {
    orb.classList.add('active');
    st.textContent = 'Active — command শুনছি';
    badge.textContent = 'Active';
  } else {
    st.textContent = 'Wake word এর অপেক্ষায়';
    badge.textContent = 'Idle';
  }
}

async function loadMemory() {
  const r = await fetch('/api/memory');
  const j = await r.json();
  document.getElementById('mem-count').textContent = (j.turns || []).length + ' turns';
  const box = document.getElementById('mem-list');
  box.innerHTML = (j.turns || []).slice().reverse().map(t => `
    <div class="mem-item">
      <div class="role">${t.role}</div>
      <div class="txt">${escapeHtml(t.content || '')}</div>
      <div class="meta">${t.created_at || ''} ${t.meta ? JSON.stringify(t.meta) : ''}</div>
    </div>
  `).join('') || '<div class="msg sys">মেমোরি খালি</div>';
}

async function clearMemory() {
  if (!confirm('সব মেমোরি মুছবে?')) return;
  await fetch('/api/memory/clear', {method:'POST'});
  toast('Memory cleared');
  loadMemory();
}

function escapeHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

async function loadSettings() {
  const r = await fetch('/api/settings');
  const j = await r.json();
  for (const k of Object.keys(j.fields || {})) {
    const el = document.getElementById(k);
    if (!el) continue;
    if (k.includes('KEY')) {
      el.placeholder = j.fields[k] ? ('saved: ' + j.fields[k]) : el.placeholder;
      el.value = '';
    } else {
      el.value = j.fields[k] || '';
    }
  }
  await refreshStatus();
}

async function saveSettings() {
  const keys = ['GROQ_API_KEY','GEMINI_API_KEY','OPENROUTER_API_KEY','OPENAI_API_KEY',
    'GROQ_MODEL','OLLAMA_MODEL','OLLAMA_BASE_URL','ASSISTANT_NAME','WAKE_WORD','TTS_VOICE_BN'];
  const body = {};
  keys.forEach(k => {
    const el = document.getElementById(k);
    if (el && el.value.trim()) body[k] = el.value.trim();
  });
  const r = await fetch('/api/settings', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body)
  });
  const j = await r.json();
  toast(j.message || 'Saved');
  keys.forEach(k => { const el = document.getElementById(k); if (el && k.includes('KEY')) el.value = ''; });
  await refreshStatus();
  loadSettings();
}

addMsg('sys', 'MOU AI Body প্রস্তুত — Chat · Voice · Memory · API');
refreshStatus();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        logger.debug("gui %s", fmt % args)

    def _json(self, code: int, obj: Dict[str, Any]) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, html: str) -> None:
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> Dict[str, Any]:
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self._html(HTML)
            return
        if path == "/api/status":
            r = _get_router()
            st = r.status()
            self._json(200, {
                "tier": getattr(_profile, "tier", Settings.HARDWARE_TIER),
                "ram": f"{getattr(_profile, 'available_ram_gb', '?')}/{getattr(_profile, 'total_ram_gb', '?')} GB",
                "brain": st.get("brain"),
                "offline_plugins": st.get("offline_plugins"),
                "memory_turns": st.get("memory_turns"),
                "last_provider": st.get("last_provider"),
            })
            return
        if path == "/api/memory":
            r = _get_router()
            turns = r.memory.get_recent(50)
            self._json(200, {"turns": turns})
            return
        if path == "/api/settings":
            self._json(200, {"fields": public_settings()})
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        path = self.path.split("?")[0]
        data = self._read_json()

        if path == "/api/chat":
            text = (data.get("text") or "").strip()
            result = _get_router().process(text)
            self._json(200, result)
            return

        if path == "/api/memory/clear":
            _get_router().memory.clear_conversation()
            self._json(200, {"ok": True})
            return

        if path == "/api/settings":
            updates = {k: str(v) for k, v in data.items() if k in EDITABLE_KEYS and str(v).strip()}
            if updates:
                write_env_keys(updates)
                apply_to_settings(updates)
                _reload_brain()
                self._json(200, {"ok": True, "message": "Saved & core reloaded", "updated": list(updates.keys())})
            else:
                self._json(200, {"ok": True, "message": "কিছুই বদলায়নি (খালি ফিল্ড)"})
            return

        self._json(404, {"error": "not found"})


def run_web(host: str = HOST, port: int = PORT) -> None:
    _get_router()
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"\n  MOU AI Body → http://{host}:{port}\n  Ctrl+C to stop\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nবন্ধ।")
        server.shutdown()


if __name__ == "__main__":
    run_web()
