"""Bangla + English intent dictionary for offline NLU."""

from __future__ import annotations

FUZZY_THRESHOLD = 62
KEYWORD_HIT_THRESHOLD = 2
MIN_TOKEN_LENGTH = 2

INTENTS: dict[str, dict] = {
    "organize_files": {
        "plugin": "file_organizer",
        "phrases": [
            "organize files", "organise files", "sort files", "arrange files",
            "organize downloads", "sort downloads", "clean downloads",
            "organize folder", "sort folder",
            "ফাইল সাজাও", "ফাইল সাজা", "ফাইল গুছাও", "ফাইল গুছান",
            "ডাউনলোড সাজাও", "ডাউনলোড গুছাও", "ফোল্ডার সাজাও", "ফাইল সর্ট",
            "ফাইলগুলো সাজিয়ে দাও",
        ],
        "keywords": ["organize", "organise", "sort", "arrange", "সাজাও", "সাজা", "গুছাও", "সর্ট"],
        "require_any": ["file", "files", "folder", "downloads", "ফাইল", "ফোল্ডার", "ডাউনলোড"],
    },
    "system_status": {
        "plugin": "system_monitor",
        "phrases": [
            "system status", "system health", "system info", "ram usage", "cpu usage",
            "memory usage", "check ram", "how much ram", "disk space", "pc status",
            "র‍্যাম কত", "র‍্যাম কতো", "র‍্যাম দেখাও", "মেমোরি কত", "সিপিইউ কত",
            "সিস্টেম স্ট্যাটাস", "সিস্টেম তথ্য", "ডিস্ক স্পেস", "পিসি স্ট্যাটাস",
            "আমার সিস্টেমে র‍্যাম কত ইউজ হচ্ছে", "র‍্যাম কত ব্যবহার হচ্ছে",
            "amar system e ram koto", "ram koto use hoitase", "system e ram koto use",
        ],
        "keywords": [
            "ram", "cpu", "memory", "disk", "system", "resource", "usage",
            "র‍্যাম", "র্যাম", "মেমোরি", "সিপিইউ", "সিস্টেম", "ডিস্ক", "ইউজ", "ব্যবহার",
        ],
        "require_any": [
            "ram", "cpu", "memory", "disk", "system", "pc",
            "র‍্যাম", "র্যাম", "মেমোরি", "সিপিইউ", "সিস্টেম", "ডিস্ক", "পিসি",
        ],
    },
    "create_folder": {
        "plugin": "folder_ops",
        "phrases": [
            "create folder", "new folder", "make folder", "mkdir", "open folder",
            "নতুন ফোল্ডার", "ফোল্ডার খোলো", "ফোল্ডার খুলো", "ফোল্ডার তৈরি", "ফোল্ডার বানাও",
            "একটা নতুন ফোল্ডার খোলো", "amar ekta notun folder khulo", "notun folder khulo",
        ],
        "keywords": ["folder", "directory", "mkdir", "ফোল্ডার", "ডিরেক্টরি"],
        "require_any": [
            "create", "new", "make", "open", "খোলো", "খুলো", "তৈরি", "বানাও", "নতুন", "notun", "mkdir",
        ],
    },
    "build_project": {
        "plugin": "project_builder",
        "phrases": [
            "create project", "new project", "scaffold project", "build project",
            "make project", "init project", "python project",
            "প্রজেক্ট বানাও", "প্রজেক্ট তৈরি", "নতুন প্রজেক্ট", "পাইথন প্রজেক্ট",
        ],
        "keywords": ["project", "scaffold", "প্রজেক্ট"],
        "require_any": ["create", "new", "make", "build", "init", "বানাও", "তৈরি", "নতুন"],
    },
    "download_file": {
        "plugin": "web_downloader",
        "phrases": [
            "download", "download file", "download from", "fetch url",
            "ডাউনলোড", "ডাউনলোড করো", "ফাইল ডাউনলোড", "লিংক থেকে নামাও",
        ],
        "keywords": ["download", "ডাউনলোড", "fetch"],
        "require_any": [],
    },
    "quick_note": {
        "plugin": "quick_notes",
        "phrases": [
            "note", "add note", "take note", "todo", "list notes", "show notes", "my notes",
            "নোট", "নোট লেখো", "নোট রাখো", "মনে রাখো", "টুডু", "নোট দেখাও", "নোট লিস্ট", "আমার নোট",
        ],
        "keywords": ["note", "todo", "নোট", "টুডু", "মনে"],
        "require_any": [],
    },
    "web_search": {
        "plugin": "web_search",
        "phrases": [
            "search", "google", "search for", "খুঁজ", "সার্চ", "সার্চ করো", "খুঁজ করো",
        ],
        "keywords": ["search", "google", "খুঁজ", "সার্চ"],
        "require_any": [],
    },
    "help": {
        "plugin": None,
        "phrases": ["help", "commands", "menu", "সাহায্য", "হেল্প", "কমান্ড", "মেনু", "কী করতে পারো"],
        "keywords": ["help", "সাহায্য", "হেল্প", "কমান্ড", "মেনু"],
        "require_any": [],
    },
    "exit": {
        "plugin": None,
        "phrases": ["exit", "quit", "bye", "বের হও", "বন্ধ", "বিদায়", "থামো"],
        "keywords": ["exit", "quit", "bye", "বের", "বিদায়", "থামো"],
        "require_any": [],
    },
}

FILE_CATEGORIES: dict[str, list[str]] = {
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".odt", ".rtf", ".md", ".epub"],
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".ico", ".heic"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
    "Code": [".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".cs", ".go", ".rs", ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".sql"],
    "Spreadsheets": [".xls", ".xlsx", ".csv", ".ods"],
    "Presentations": [".ppt", ".pptx", ".odp"],
    "Installers": [".exe", ".msi", ".dmg", ".deb", ".rpm", ".apk"],
}
