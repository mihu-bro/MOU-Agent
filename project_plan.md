# MOU Project Plan

**Status:** v1.1 — Background Wake Service DONE  
**Updated:** 2026-11-26

## Structure

```
MOU/
├── README.md
├── requirements.txt
├── .env.example
├── scripts/
│   ├── install_startup_windows.bat
│   └── install_startup_linux.sh
├── mou/
│   ├── main.py
│   ├── config/
│   ├── core/
│   │   ├── wake_service.py   ← NEW background daemon
│   │   ├── voice_engine.py
│   │   ├── voice_mode.py
│   │   └── ...
│   ├── plugins/
│   ├── gui/
│   └── utils/
├── data/mou_service.pid
└── logs/wake_service.log
```

## Pipeline
Input → NLU → Plugin | Brain → Memory → Output

## Modes
CLI | --web | --voice | --gui | --service start|stop|status|run

## Completed
- [x] Unified offline + cloud core
- [x] Web GUI body
- [x] Voice mode (foreground)
- [x] Background wake service (idle → wake → full active)

## Pending
- [ ] GUI-native mic/wake
- [ ] Tray icon
- [ ] Tool-calling / reminder plugins
