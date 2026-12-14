"""Offline NLU — normalize, extract params, fuzzy + keyword intent match."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple

from mou.config.intents import (
    FUZZY_THRESHOLD,
    INTENTS,
    KEYWORD_HIT_THRESHOLD,
    MIN_TOKEN_LENGTH,
)

try:
    from rapidfuzz import fuzz
    _HAS_RF = True
except ImportError:
    _HAS_RF = False


@dataclass
class ParseResult:
    intent: Optional[str] = None
    plugin: Optional[str] = None
    confidence: float = 0.0
    matched_phrase: str = ""
    params: Dict[str, Any] = field(default_factory=dict)
    raw: str = ""
    normalized: str = ""


_URL_RE = re.compile(r"https?://[^\s<>\"']+|www\.[^\s<>\"']+", re.I)
_PATH_RE = re.compile(r"(?:[A-Za-z]:)?(?:[/\\][\w.\- ]+)+[/\\]?|~(?:[/\\][\w.\- ]+)+")
_NUMBER_RE = re.compile(r"\b(\d+(?:\.\d+)?)\b")
_PROJECT_NAME_RE = re.compile(
    r"(?:project|প্রজেক্ট)\s+(?:named\s+|name\s+|নামে\s+)?([A-Za-z_][\w\-]{0,63})", re.I
)
_NOTE_BODY_RE = re.compile(
    r"(?:note|todo|নোট|টুডু|মনে\s*রাখো|add\s+note|write\s+note|save\s+note)"
    r"\s*(?:that\s+|[:\-–]\s*)?(.+)",
    re.I | re.DOTALL,
)
_LIST_NOTES_RE = re.compile(r"(?:list|show|my)\s+notes|নোট\s*(?:দেখাও|লিস্ট)|আমার\s*নোট", re.I)
_FOLDER_NAME_RE2 = re.compile(
    r"(?:notun|নতুন|new)\s+(?:folder|ফোল্ডার)\s+[\"']?([A-Za-z0-9_\u0980-\u09FF][\w\u0980-\u09FF\-]{0,63})[\"']?",
    re.I,
)
_FOLDER_NAME_RE = re.compile(
    r"(?:folder|directory|ফোল্ডার)\s+(?:named\s+|name\s+|নামে\s+)?"
    r"[\"']?([A-Za-z0-9_\u0980-\u09FF][\w\u0980-\u09FF\-]{0,63})[\"']?",
    re.I,
)
_FOLDER_NAME_RE4 = re.compile(
    r"(?:খোলো|খুলো|khulo|বানাও|তৈরি|create|make)\s+"
    r"[\"']?([A-Za-z0-9_\u0980-\u09FF][\w\u0980-\u09FF\-]{0,63})[\"']?",
    re.I,
)
_SEARCH_QUERY_RE = re.compile(
    r"(?:search|google|খুঁজ|সার্চ)\s+(?:for\s+|করো\s+)?(.+)", re.I
)

_ROMAN_MAP = [
    (r"\bram\b", "র‍্যাম"), (r"\bsystem\b", "সিস্টেম"), (r"\bfolder\b", "ফোল্ডার"),
    (r"\bnotun\b", "নতুন"), (r"\bkhulo\b", "খোলো"), (r"\bkoto\b", "কত"),
    (r"\bhoitase\b", "হচ্ছে"), (r"\buse\b", "ইউজ"), (r"\bamar\b", "আমার"),
]

_BLOCK_NAMES = {
    "khulo", "খোলো", "খুলো", "বানাও", "তৈরি", "new", "notun", "নতুন",
    "create", "make", "open", "folder", "ফোল্ডার", "directory", "ekta", "একটা", "amar", "আমার",
}


def normalize(text: str) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text).strip().lower()
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)


def _expand_roman(text: str) -> str:
    extra = [bn for pat, bn in _ROMAN_MAP if re.search(pat, text, re.I)]
    return text + " " + " ".join(extra) if extra else text


def _fuzzy(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    if _HAS_RF:
        return float(fuzz.partial_ratio(a, b))
    return SequenceMatcher(None, a, b).ratio() * 100.0


def extract_params(raw: str, normalized: str) -> Dict[str, Any]:
    params: Dict[str, Any] = {}
    urls = _URL_RE.findall(raw)
    if urls:
        cleaned = [("https://" + u if u.lower().startswith("www.") else u).rstrip(".,);]\"'") for u in urls]
        params["urls"] = cleaned
        params["url"] = cleaned[0]
    paths = _PATH_RE.findall(raw)
    if paths:
        params["paths"] = [p.strip() for p in paths]
        params["path"] = params["paths"][0]
    nums = _NUMBER_RE.findall(normalized)
    if nums:
        params["numbers"] = [float(n) if "." in n else int(n) for n in nums]
    m = _PROJECT_NAME_RE.search(raw)
    if m:
        params["project_name"] = m.group(1)
    for rex in (_FOLDER_NAME_RE2, _FOLDER_NAME_RE, _FOLDER_NAME_RE4):
        m = rex.search(raw)
        if m and m.group(1).strip().lower() not in _BLOCK_NAMES:
            params["folder_name"] = m.group(1).strip()
            break
    m = _SEARCH_QUERY_RE.search(raw)
    if m:
        params["query"] = m.group(1).strip()
        params["text"] = raw
    if _LIST_NOTES_RE.search(normalized):
        params["list_notes"] = True
    else:
        m = _NOTE_BODY_RE.search(raw)
        if m:
            body = re.sub(r"\s+(please|করুন|করো)$", "", m.group(1).strip(), flags=re.I).strip()
            if len(body) > 1:
                params["note_text"] = body
    return params


def _kw_score(normalized: str, meta: dict) -> Tuple[float, int, str]:
    keywords = meta.get("keywords") or []
    require_any = meta.get("require_any") or []
    hits = [kw for kw in keywords if kw.lower() in normalized]
    if not hits:
        return 0.0, 0, ""
    if require_any and not any(r.lower() in normalized for r in require_any):
        return 0.0, 0, ""
    unique = list(dict.fromkeys(hits))
    score = min(95.0, 50.0 + len(unique) * 12.0)
    if len(unique) >= 3:
        score = min(98.0, score + 5)
    return score, len(unique), "+".join(unique[:5])


def match_intent(normalized: str, params: Dict[str, Any]) -> Tuple[Optional[str], Optional[str], float, str]:
    expanded = _expand_roman(normalized)
    best_intent = best_plugin = None
    best_score = 0.0
    best_phrase = ""

    for intent_key, meta in INTENTS.items():
        for phrase in meta.get("phrases") or []:
            pn = normalize(phrase)
            if len(pn) < MIN_TOKEN_LENGTH:
                continue
            if pn == normalized or pn == expanded:
                score = 100.0
            elif pn in expanded or expanded in pn:
                score = max(92.0, _fuzzy(expanded, pn))
            else:
                score = _fuzzy(expanded, pn)
            if score > best_score:
                best_score, best_intent, best_plugin, best_phrase = score, intent_key, meta.get("plugin"), phrase

        kw_score, hits, evidence = _kw_score(expanded, meta)
        if hits >= KEYWORD_HIT_THRESHOLD and kw_score > best_score:
            best_score, best_intent, best_plugin, best_phrase = kw_score, intent_key, meta.get("plugin"), f"keywords:{evidence}"
        elif hits >= 1 and kw_score >= 70 and kw_score > best_score:
            best_score, best_intent, best_plugin, best_phrase = kw_score, intent_key, meta.get("plugin"), f"keywords:{evidence}"

    if params.get("url") and best_score < 90:
        best_intent, best_plugin, best_score, best_phrase = "download_file", "web_downloader", max(best_score, 88.0), "url_detected"

    if best_score < FUZZY_THRESHOLD:
        return None, None, best_score, best_phrase
    return best_intent, best_plugin, best_score, best_phrase


def parse(user_text: str) -> ParseResult:
    raw = user_text or ""
    normalized = normalize(raw)
    result = ParseResult(raw=raw, normalized=normalized)
    if not normalized:
        return result
    result.params = extract_params(raw, normalized)
    intent, plugin, conf, phrase = match_intent(normalized, result.params)
    result.intent, result.plugin, result.confidence, result.matched_phrase = intent, plugin, round(conf, 1), phrase
    return result
