"""
MOU Voice Mode — Wake word → full active session.

Flow:
  [IDLE]  wait for wake ("mou" / "হ্যালো মউ" / Porcupine)
  [ACTIVE] beep/confirm → listen command → UnifiedRouter → speak reply
  timeout / "stop listening" → back to IDLE
"""

from __future__ import annotations

import time
from typing import Optional

from mou.config.settings import Settings
from mou.core.hardware_profiler import get_hardware_profile
from mou.core.unified_router import UnifiedRouter
from mou.core.voice_engine import VoiceEngine
from mou.utils.logger import logger

# Commands that end active session (back to wake-only)
SLEEP_PHRASES = {
    "stop", "sleep", "go to sleep", "that's all", "thank you",
    "থামো", "ঘুমাও", "বন্ধ করো", "রেস্ট নাও", "ধন্যবাদ",
}


class VoiceMode:
    def __init__(self, active_timeout: float = 45.0) -> None:
        self.active_timeout = active_timeout
        self.engine = VoiceEngine(
            language=os_lang(),
            secondary_language="en-US",
        )
        self.router = UnifiedRouter()
        self._running = False

    def run(self) -> int:
        report = VoiceEngine.dependency_report()
        print("── MOU Voice Mode ──")
        print(f"  STT: {'✓' if report['speech_recognition'] else '✗ SpeechRecognition'}")
        print(f"  TTS: {'✓' if report['tts_ready'] else '✗ edge-tts/pyttsx3'}")
        print(f"  Porcupine: {'✓' if report['porcupine_ready'] else '✗ (software wake ব্যবহার হবে)'}")
        print(f"  Wake phrases: mou | hey mou | হ্যালো মউ | মউ")
        print()

        missing = self.engine.missing_packages()
        if missing:
            print("ইনস্টল করো:")
            print("  pip install SpeechRecognition pyttsx3 edge-tts pygame")
            print("  # Windows mic: pip install pyaudio")
            print("  # অথবা: pip install pipwin && pipwin install pyaudio")
            print(f"মিসিং: {', '.join(missing)}")
            return 1

        get_hardware_profile()  # adapt settings
        self._running = True
        self.engine.speak("মউ প্রস্তুত। আমাকে ডাকো।", language="bn")

        try:
            while self._running:
                self._idle_wait_wake()
                if not self._running:
                    break
                self._active_session()
        except KeyboardInterrupt:
            print("\nভয়েস মোড বন্ধ।")
        finally:
            self.engine.stop_wake()
            self.engine.speak("বিদায়।", language="bn")
        return 0

    def _idle_wait_wake(self) -> None:
        print("🎙  Wake word এর অপেক্ষায়... (বলো: মউ / hey mou)")
        logger.info("State=IDLE waiting wake")
        detected = self.engine.wait_for_wake(prefer_porcupine=True)
        if detected:
            print("✓ Wake detected — ACTIVE")
            self.engine.speak("হ্যাঁ, বলো।", language="bn")

    def _active_session(self) -> None:
        """Wake এর পর টানা কমান্ড শোনা — timeout এ idle এ ফিরে।"""
        logger.info("State=ACTIVE")
        last_activity = time.time()

        while self._running and (time.time() - last_activity) < self.active_timeout:
            print("🎙  কমান্ড বলো...")
            text = self.engine.listen_once(timeout=8.0, phrase_time_limit=15.0)
            if not text:
                print("  (কিছু শোনা যায়নি)")
                continue

            print(f"You › {text}")
            last_activity = time.time()

            if self._is_sleep(text):
                self.engine.speak("ঠিক আছে, ডাকলে আসব।", language="bn")
                print("→ Sleep (idle)")
                return

            if text.lower().strip() in ("exit", "quit", "বন্ধ", "বের হও"):
                self._running = False
                return

            # Another wake while active — just acknowledge
            if self.engine._is_wake(text):
                self.engine.speak("হ্যাঁ?", language="bn")
                continue

            result = self.router.process(text)
            if result.get("intent") == "help":
                reply = (
                    "আমি র‍্যাম চেক, ফোল্ডার তৈরি, নোট, ডাউনলোড এবং চ্যাট করতে পারি।"
                )
            elif result.get("intent") == "exit":
                self._running = False
                return
            else:
                reply = result.get("message") or "বুঝতে পারিনি।"

            print(f"MOU › {reply}\n")
            # Speak without long offline tags if possible
            speak_text = reply.split("〔")[0].strip()
            # Limit very long replies for voice
            if len(speak_text) > 500:
                speak_text = speak_text[:500] + "।"
            self.engine.speak(speak_text, language="bn")
            last_activity = time.time()

        print("⏱ Active timeout — আবার wake word চাই")
        self.engine.speak("আমি শুনছি না, আবার ডাকো।", language="bn")

    @staticmethod
    def _is_sleep(text: str) -> bool:
        t = text.lower().strip()
        return any(p in t for p in SLEEP_PHRASES)


def os_lang() -> str:
    lang = getattr(Settings, "SYSTEM_LANGUAGE", "bn") or "bn"
    if str(lang).startswith("bn"):
        return "bn-BD"
    return "en-US"


def run_voice_mode() -> int:
    return VoiceMode().run()
