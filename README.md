⚡ Architecture & Flow

Show Code
Download diagram SVG
Show Code
Download diagram SVG
Legacy folders offline/ and personal_ai_assistant/ are deprecated.

🚀 Quickstart

bash
cd MOU && python -m venv .venv
source .venv/bin/activate # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env # Add GROQ_API_KEY=...
Use code with caution.

🖥️ Launch Modes

Command Interface
python -m mou
Interactive CLI
python -m mou --web
Web Panel (http://127.0.0.1:8765)
python -m mou --gui
Desktop GUI (customtkinter)
python -m mou --voice
Hands-Free Voice (মউ / hey mou)
python -m mou --once "র‍্যাম কত"
Single Command Execution
python -m mou --status
System Health Check

🛠️ Capabilities

Command Example Action Mode
র‍্যাম কত / ram koto use hoitase
System & RAM monitor Offline
নতুন ফোল্ডার খোলো Test
Create directory Offline
ফাইল সাজাও
Organize Downloads folder Offline
note কাল মিটিং / list notes
Local note manager Offline
create project my_app
Python project scaffold Offline
download https://...
Direct file downloader Online
search python
DuckDuckGo search Online
Any general prompt
Hybrid LLM Chat API / Ollama

🎙️ Background Wake Service

1. Install Audio Engine
   bash
   pip install SpeechRecognition pyttsx3 edge-tts pygame

# Windows: pipwin install pyaudio

Use code with caution. 2. Daemon Control
bash
python -m mou --service start | status | stop
Use code with caution. 3. Auto-Start on Boot
• Windows: Run scripts\install_startup_windows.bat
• Linux: Run bash scripts/install_startup_linux.sh
Voice Triggers:
• Wake: mou · hey mou · মউ · হ্যালো মউ
• Sleep: Blackout
