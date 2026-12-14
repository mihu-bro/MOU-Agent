"""
MOU Background Wake Service
PC চালু থাকলে পেছনে চলে → শুধু wake শোনে → শুনলেই full power (command → router → TTS)।

Commands:
  python -m mou --service start
  python -m mou --service stop
  python -m mou --service status
  python -m mou --service run     # foreground (debug / worker process)
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from mou.config import settings as cfg
from mou.config.settings import Settings
from mou.core.hardware_profiler import get_hardware_profile
from mou.core.unified_router import UnifiedRouter
from mou.core.voice_engine import VoiceEngine
from mou.core.voice_mode import SLEEP_PHRASES, os_lang
from mou.utils.logger import logger

_DATA = Path(getattr(Settings, "DATA_DIR", None) or cfg.DATA_DIR)
_LOGS = Path(getattr(cfg, "LOG_DIR", None) or (cfg.BASE_DIR / "logs"))
PID_FILE = _DATA / "mou_service.pid"
SERVICE_LOG = _LOGS / "wake_service.log"


def _ensure_dirs() -> None:
    _DATA.mkdir(parents=True, exist_ok=True)
    _LOGS.mkdir(parents=True, exist_ok=True)


def _read_pid() -> Optional[int]:
    if not PID_FILE.exists():
        return None
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        return pid
    except (ValueError, OSError):
        return None


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        if sys.platform == "win32":
            out = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return str(pid) in (out.stdout or "")
        os.kill(pid, 0)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def _write_pid(pid: int) -> None:
    _ensure_dirs()
    PID_FILE.write_text(str(pid), encoding="utf-8")


def _clear_pid() -> None:
    try:
        PID_FILE.unlink(missing_ok=True)
    except OSError:
        pass


def service_status() -> dict:
    pid = _read_pid()
    running = bool(pid and _pid_alive(pid))
    if pid and not running:
        _clear_pid()
        pid = None
    return {
        "running": running,
        "pid": pid,
        "pid_file": str(PID_FILE),
        "log_file": str(SERVICE_LOG),
    }


class WakeService:
    """
    IDLE  → wake word only
    ACTIVE → listen → UnifiedRouter → speak → back to IDLE on sleep/timeout
    """

    def __init__(self, active_timeout: float = 45.0) -> None:
        self.active_timeout = active_timeout
        self._running = False
        self.engine = VoiceEngine(language=os_lang(), secondary_language="en-US")
        self.router = UnifiedRouter()

    def run_forever(self) -> int:
        _ensure_dirs()
        report = VoiceEngine.dependency_report()
        missing = self.engine.missing_packages()
        if missing:
            msg = f"Wake service needs: {', '.join(missing)}"
            logger.error(msg)
            print(msg)
            print("pip install SpeechRecognition pyttsx3 edge-tts pygame")
            print("Windows mic: pip install pipwin && pipwin install pyaudio")
            return 1

        get_hardware_profile()
        self._running = True
        _write_pid(os.getpid())
        logger.info(
            "Wake service STARTED pid=%s STT=%s TTS=%s Porcupine=%s",
            os.getpid(),
            report.get("speech_recognition"),
            report.get("tts_ready"),
            report.get("porcupine_ready"),
        )
        print(f"MOU Wake Service running (pid={os.getpid()})")
        print(f"Wake: mou | hey mou | মউ | হ্যালো মউ")
        print(f"Log: {SERVICE_LOG}")
        print("Stop: python -m mou --service stop")

        try:
            self.engine.speak("মউ ব্যাকগ্রাউন্ডে চালু। আমাকে ডাকো।", language="bn")
        except Exception as exc:
            logger.warning("Startup TTS failed: %s", exc)

        try:
            while self._running:
                if not self._idle_wait_wake():
                    break
                self._active_session()
        except KeyboardInterrupt:
            logger.info("Wake service interrupted")
        finally:
            self._shutdown()
        return 0

    def _idle_wait_wake(self) -> bool:
        logger.info("IDLE — listening for wake word")
        print("🎙  IDLE — wake word অপেক্ষা...")
        try:
            detected = self.engine.wait_for_wake(prefer_porcupine=True)
        except Exception as exc:
            logger.error("Wake listen error: %s — retry in 3s", exc)
            time.sleep(3)
            return self._running
        if not self._running:
            return False
        if detected:
            logger.info("WAKE DETECTED — power unleashed")
            print("✓ WAKE — ACTIVE")
            try:
                self.engine.speak("হ্যাঁ, বলো।", language="bn")
            except Exception:
                pass
            return True
        return self._running

    def _active_session(self) -> None:
        last = time.time()
        while self._running and (time.time() - last) < self.active_timeout:
            print("🎙  ACTIVE — কমান্ড বলো...")
            try:
                text = self.engine.listen_once(timeout=8.0, phrase_time_limit=15.0)
            except Exception as exc:
                logger.error("Listen error: %s", exc)
                time.sleep(1)
                continue
            if not text:
                continue

            print(f"You › {text}")
            last = time.time()
            low = text.lower().strip()

            if any(p in low for p in SLEEP_PHRASES):
                try:
                    self.engine.speak("ঠিক আছে, ডাকলে আসব।", language="bn")
                except Exception:
                    pass
                print("→ IDLE")
                return

            if low in ("exit", "quit", "বন্ধ করো সার্ভিস", "সার্ভিস বন্ধ"):
                self._running = False
                return

            if self.engine._is_wake(text):
                try:
                    self.engine.speak("হ্যাঁ?", language="bn")
                except Exception:
                    pass
                continue

            try:
                result = self.router.process(text)
            except Exception as exc:
                logger.exception("Router error")
                result = {"message": f"ত্রুটি: {exc}"}

            reply = result.get("message") or "বুঝতে পারিনি।"
            if result.get("intent") == "exit":
                self._running = False
                return
            if result.get("intent") == "help":
                reply = "র‍্যাম, ফোল্ডার, নোট, ডাউনলোড, সার্চ আর চ্যাট করতে পারি।"

            print(f"MOU › {reply}\n")
            speak_text = reply.split("〔")[0].strip()
            if len(speak_text) > 500:
                speak_text = speak_text[:500] + "।"
            try:
                self.engine.speak(speak_text, language="bn")
            except Exception as exc:
                logger.warning("TTS failed: %s", exc)
            last = time.time()

        print("⏱ timeout → IDLE")
        try:
            self.engine.speak("আবার ডাকো।", language="bn")
        except Exception:
            pass

    def _shutdown(self) -> None:
        self._running = False
        try:
            self.engine.stop_wake()
        except Exception:
            pass
        try:
            self.engine.speak("সার্ভিস বন্ধ।", language="bn")
        except Exception:
            pass
        if _read_pid() == os.getpid():
            _clear_pid()
        logger.info("Wake service STOPPED")


def start_detached() -> int:
    """Spawn background worker process and exit."""
    st = service_status()
    if st["running"]:
        print(f"আগে থেকেই চলছে (pid={st['pid']})")
        return 0

    missing = VoiceEngine().missing_packages()
    if missing:
        print(f"আগে ইনস্টল করো: {', '.join(missing)}")
        print("pip install SpeechRecognition pyttsx3 edge-tts pygame")
        return 1

    _ensure_dirs()
    cmd = [sys.executable, "-m", "mou", "--service", "run"]
    log_f = open(SERVICE_LOG, "a", encoding="utf-8")

    popen_kwargs: dict = {
        "stdout": log_f,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        CREATE_NO_WINDOW = 0x08000000
        DETACHED = 0x00000008
        NEW_GROUP = 0x00000200
        popen_kwargs["creationflags"] = DETACHED | NEW_GROUP | CREATE_NO_WINDOW
        popen_kwargs["close_fds"] = True
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **popen_kwargs)
    # Worker writes its own PID; give it a moment
    time.sleep(1.2)
    st = service_status()
    if st["running"]:
        print(f"✓ Wake service স্টার্ট (pid={st['pid']})")
        print(f"  Log: {SERVICE_LOG}")
        print("  Stop: python -m mou --service stop")
        return 0

    # Fallback: parent-tracked pid if worker slow to write
    if _pid_alive(proc.pid):
        _write_pid(proc.pid)
        print(f"✓ Wake service স্টার্ট (pid={proc.pid})")
        print(f"  Log: {SERVICE_LOG}")
        return 0

    print("স্টার্ট ব্যর্থ — logs/wake_service.log দেখো")
    return 1


def stop_service() -> int:
    st = service_status()
    if not st["running"]:
        _clear_pid()
        print("সার্ভিস চলছিল না।")
        return 0
    pid = st["pid"]
    assert pid is not None
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                capture_output=True,
                timeout=15,
            )
        else:
            os.kill(pid, signal.SIGTERM)
            time.sleep(0.8)
            if _pid_alive(pid):
                os.kill(pid, signal.SIGKILL)
    except OSError as exc:
        print(f"বন্ধ করতে সমস্যা: {exc}")
    _clear_pid()
    print(f"✓ সার্ভিস বন্ধ (pid={pid})")
    return 0


def print_status() -> int:
    st = service_status()
    if st["running"]:
        print(f"Status: RUNNING  pid={st['pid']}")
    else:
        print("Status: STOPPED")
    print(f"PID file: {st['pid_file']}")
    print(f"Log:      {st['log_file']}")
    return 0


def handle_service_command(action: str) -> int:
    action = (action or "").strip().lower()
    if action == "start":
        return start_detached()
    if action == "stop":
        return stop_service()
    if action == "status":
        return print_status()
    if action == "run":
        return WakeService().run_forever()
    print("Usage: python -m mou --service start|stop|status|run")
    return 1
