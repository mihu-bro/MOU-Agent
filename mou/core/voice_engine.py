"""
MOU Voice Engine — STT + TTS + Wake Word.
Wake word বললেই ফুল অ্যাকটিভ (listen → process → speak)।

Modes:
  1) Software wake: "mou" / "hey mou" / "হ্যালো মউ" / "মউ" (SpeechRecognition)
  2) Porcupine (optional): PORCUPINE_ACCESS_KEY থাকলে hardware-efficient

Dependencies (optional graceful degrade):
  pip install SpeechRecognition pyttsx3 edge-tts
  pip install pvporcupine pyaudio   # wake-word hardware path
"""

from __future__ import annotations

import asyncio
import os
import re
import tempfile
import threading
from pathlib import Path
from typing import Callable, List, Optional

from mou.config.settings import Settings
from mou.utils.logger import logger

# ── Optional imports ───────────────────────────────────────────────
try:
    import speech_recognition as sr
    _HAS_SR = True
except ImportError:
    sr = None  # type: ignore
    _HAS_SR = False

try:
    import pyttsx3
    _HAS_PYTTSX3 = True
except ImportError:
    pyttsx3 = None  # type: ignore
    _HAS_PYTTSX3 = False

try:
    import edge_tts
    _HAS_EDGE = True
except ImportError:
    edge_tts = None  # type: ignore
    _HAS_EDGE = False

try:
    import pvporcupine
    _HAS_PORCUPINE = True
except ImportError:
    pvporcupine = None  # type: ignore
    _HAS_PORCUPINE = False

try:
    import pyaudio
    _HAS_PYAUDIO = True
except ImportError:
    pyaudio = None  # type: ignore
    _HAS_PYAUDIO = False

try:
    import pygame
    pygame.mixer.init()
    _HAS_PYGAME = True
except Exception:
    _HAS_PYGAME = False


# Default software wake phrases (normalized)
DEFAULT_WAKE_PHRASES = [
    "mou",
    "hey mou",
    "hello mou",
    "hi mou",
    "ok mou",
    "মউ",
    "হ্যালো মউ",
    "হ্যালো মো",
    "মো",
    "ও মউ",
    "kuchu puchu",
]


class VoiceEngine:
    """Microphone STT, TTS, and wake-word detection."""

    def __init__(
        self,
        wake_phrases: Optional[List[str]] = None,
        language: str = "bn-BD",
        secondary_language: str = "en-US",
    ) -> None:
        self.wake_phrases = [p.lower().strip() for p in (wake_phrases or DEFAULT_WAKE_PHRASES)]
        self.language = language
        self.secondary_language = secondary_language
        self._recognizer = sr.Recognizer() if _HAS_SR else None
        self._mic = None
        self._tts_lock = threading.Lock()
        self._pyttsx_engine = None
        self._stop_wake = threading.Event()
        self._porcupine = None
        self._pa = None
        self._audio_stream = None

        if _HAS_SR:
            # Energy threshold — auto adjust once on first listen
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.pause_threshold = 0.8
            self._recognizer.non_speaking_duration = 0.5

        logger.info(
            "VoiceEngine deps: SR=%s pyttsx3=%s edge=%s porcupine=%s pyaudio=%s",
            _HAS_SR, _HAS_PYTTSX3, _HAS_EDGE, _HAS_PORCUPINE, _HAS_PYAUDIO,
        )

    # ── Capability checks ──────────────────────────────────────────
    @staticmethod
    def dependency_report() -> dict:
        return {
            "speech_recognition": _HAS_SR,
            "pyttsx3": _HAS_PYTTSX3,
            "edge_tts": _HAS_EDGE,
            "pvporcupine": _HAS_PORCUPINE,
            "pyaudio": _HAS_PYAUDIO,
            "pygame": _HAS_PYGAME,
            "microphone_ready": _HAS_SR,
            "tts_ready": _HAS_EDGE or _HAS_PYTTSX3,
            "porcupine_ready": _HAS_PORCUPINE and _HAS_PYAUDIO and bool(
                os.getenv("PORCUPINE_ACCESS_KEY") or getattr(Settings, "PORCUPINE_ACCESS_KEY", None)
            ),
        }

    def is_ready(self) -> bool:
        return _HAS_SR and (_HAS_EDGE or _HAS_PYTTSX3)

    def missing_packages(self) -> List[str]:
        missing = []
        if not _HAS_SR:
            missing.append("SpeechRecognition")
        if not _HAS_EDGE and not _HAS_PYTTSX3:
            missing.append("edge-tts or pyttsx3")
        return missing

    # ── Microphone ─────────────────────────────────────────────────
    def _get_mic(self):
        if not _HAS_SR:
            raise RuntimeError("SpeechRecognition ইনস্টল নেই")
        if self._mic is None:
            self._mic = sr.Microphone()
            with self._mic as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.8)
                logger.info("Mic calibrated, energy_threshold=%.1f", self._recognizer.energy_threshold)
        return self._mic

    def listen_once(self, timeout: float = 6.0, phrase_time_limit: float = 12.0) -> Optional[str]:
        """একবার কথা শুনে টেক্সট ফেরত (Bangla → English fallback)।"""
        if not _HAS_SR:
            return None
        mic = self._get_mic()
        try:
            with mic as source:
                logger.debug("Listening...")
                audio = self._recognizer.listen(
                    source, timeout=timeout, phrase_time_limit=phrase_time_limit
                )
        except sr.WaitTimeoutError:
            return None
        except Exception as exc:
            logger.error("Mic listen error: %s", exc)
            return None

        # Try Bangla then English
        for lang in (self.language, self.secondary_language):
            try:
                text = self._recognizer.recognize_google(audio, language=lang)
                if text:
                    logger.info("STT [%s]: %s", lang, text)
                    return text.strip()
            except sr.UnknownValueError:
                continue
            except sr.RequestError as exc:
                logger.warning("Google STT unavailable (%s): %s", lang, exc)
                break
            except Exception as exc:
                logger.error("STT error: %s", exc)
                break
        return None

    # ── Wake word ──────────────────────────────────────────────────
    def _is_wake(self, text: str) -> bool:
        if not text:
            return False
        t = text.lower().strip()
        t = re.sub(r"[^\w\u0980-\u09FF\s]", "", t)
        for phrase in self.wake_phrases:
            if phrase in t or t in phrase:
                return True
            # fuzzy-ish: all tokens of phrase present
            tokens = phrase.split()
            if len(tokens) > 1 and all(tok in t for tok in tokens):
                return True
        return False

    def wait_for_wake_software(self, on_partial: Optional[Callable[[str], None]] = None) -> bool:
        """
        ক্রমাগত শোনে; wake phrase শুনলে True।
        Internet লাগে (Google STT)। Mic permission লাগে।
        """
        if not _HAS_SR:
            raise RuntimeError("SpeechRecognition নেই — pip install SpeechRecognition")
        self._stop_wake.clear()
        logger.info("Wake-word listening (software): %s", self.wake_phrases[:5])
        while not self._stop_wake.is_set():
            text = self.listen_once(timeout=4.0, phrase_time_limit=4.0)
            if text:
                if on_partial:
                    on_partial(text)
                if self._is_wake(text):
                    logger.info("Wake word detected: %s", text)
                    return True
        return False

    def wait_for_wake_porcupine(self) -> bool:
        """Porcupine hardware wake (low CPU). Needs access key + pyaudio."""
        key = os.getenv("PORCUPINE_ACCESS_KEY") or getattr(Settings, "PORCUPINE_ACCESS_KEY", None)
        if not (_HAS_PORCUPINE and _HAS_PYAUDIO and key):
            raise RuntimeError("Porcupine ready নয় (key / pyaudio / pvporcupine)")

        keyword = os.getenv("PORCUPINE_KEYWORD", "computer")  # built-in keywords
        self._porcupine = pvporcupine.create(access_key=key, keywords=[keyword])
        self._pa = pyaudio.PyAudio()
        self._audio_stream = self._pa.open(
            rate=self._porcupine.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self._porcupine.frame_length,
        )
        self._stop_wake.clear()
        logger.info("Porcupine wake listening: keyword=%s", keyword)
        try:
            while not self._stop_wake.is_set():
                pcm = self._audio_stream.read(self._porcupine.frame_length, exception_on_overflow=False)
                import struct
                samples = struct.unpack_from("h" * self._porcupine.frame_length, pcm)
                if self._porcupine.process(samples) >= 0:
                    logger.info("Porcupine wake detected")
                    return True
        finally:
            self._cleanup_porcupine()
        return False

    def wait_for_wake(self, prefer_porcupine: bool = True) -> bool:
        """Porcupine থাকলে সেটা, নইলে software wake."""
        report = self.dependency_report()
        if prefer_porcupine and report["porcupine_ready"]:
            try:
                return self.wait_for_wake_porcupine()
            except Exception as exc:
                logger.warning("Porcupine failed, fallback software: %s", exc)
        return self.wait_for_wake_software()

    def stop_wake(self) -> None:
        self._stop_wake.set()
        self._cleanup_porcupine()

    def _cleanup_porcupine(self) -> None:
        try:
            if self._audio_stream:
                self._audio_stream.stop_stream()
                self._audio_stream.close()
        except Exception:
            pass
        try:
            if self._pa:
                self._pa.terminate()
        except Exception:
            pass
        try:
            if self._porcupine:
                self._porcupine.delete()
        except Exception:
            pass
        self._audio_stream = self._pa = self._porcupine = None

    # ── TTS ────────────────────────────────────────────────────────
    def speak(self, text: str, language: str = "bn") -> None:
        """ব্লকিং স্পিক — Edge TTS আগে, ব্যর্থ হলে pyttsx3।"""
        if not text or not text.strip():
            return
        # Strip provider tags like 〔offline · ...〕
        clean = re.sub(r"\n?〔.*?〕", "", text).strip()
        if not clean:
            return
        with self._tts_lock:
            if _HAS_EDGE:
                try:
                    self._speak_edge(clean, language)
                    return
                except Exception as exc:
                    logger.warning("Edge TTS failed: %s", exc)
            if _HAS_PYTTSX3:
                try:
                    self._speak_pyttsx3(clean)
                    return
                except Exception as exc:
                    logger.warning("pyttsx3 failed: %s", exc)
            logger.error("কোনো TTS ইঞ্জিন কাজ করেনি")

    def _speak_edge(self, text: str, language: str) -> None:
        voice = "bn-BD-NabanitaNeural" if language.startswith("bn") else "en-US-AriaNeural"
        # Detect mixed: if mostly ASCII letters → English voice
        ascii_letters = sum(1 for c in text if c.isascii() and c.isalpha())
        bangla_letters = sum(1 for c in text if "\u0980" <= c <= "\u09FF")
        if ascii_letters > bangla_letters * 2 and ascii_letters > 10:
            voice = "en-US-AriaNeural"

        async def _run() -> None:
            communicate = edge_tts.Communicate(text, voice)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                path = tmp.name
            await communicate.save(path)
            self._play_file(path)
            try:
                os.unlink(path)
            except OSError:
                pass

        asyncio.run(_run())

    def _speak_pyttsx3(self, text: str) -> None:
        if self._pyttsx_engine is None:
            self._pyttsx_engine = pyttsx3.init()
            self._pyttsx_engine.setProperty("rate", 175)
        self._pyttsx_engine.say(text)
        self._pyttsx_engine.runAndWait()

    @staticmethod
    def _play_file(path: str) -> None:
        if _HAS_PYGAME:
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.wait(50)
                return
            except Exception as exc:
                logger.debug("pygame play failed: %s", exc)
        # Fallback: OS player
        import subprocess
        import sys
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore
            elif sys.platform == "darwin":
                subprocess.run(["afplay", path], check=False)
            else:
                subprocess.run(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path], check=False)
        except Exception as exc:
            logger.error("Audio play failed: %s", exc)
