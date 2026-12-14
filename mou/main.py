"""MOU — single entry point."""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mou.config.settings import Settings
from mou.core.hardware_profiler import get_hardware_profile
from mou.utils.logger import logger


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mou",
        description="MOU Personal AI — Offline NLU + Cloud/Local Brain",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            python -m mou
            python -m mou --web
            python -m mou --voice
            python -m mou --service start
            python -m mou --service stop
            python -m mou --service status
            python -m mou --gui
            python -m mou --once "র‍্যাম কত"
            python -m mou --status
        """),
    )
    parser.add_argument("--once", type=str, metavar="TEXT")
    parser.add_argument("--local-only", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--gui", action="store_true")
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--voice", action="store_true")
    parser.add_argument("--service", type=str, metavar="ACTION",
                        help="Background wake service: start|stop|status|run")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)

    if args.local_only:
        Settings.LOCAL_ONLY = True

    if args.service:
        from mou.core.wake_service import handle_service_command
        return handle_service_command(args.service)
    if args.voice:
        from mou.core.voice_mode import run_voice_mode
        return run_voice_mode()
    if args.gui:
        try:
            from mou.gui.control_panel import run_gui
            run_gui()
            return 0
        except Exception as exc:
            print(f"GUI ব্যর্থ: {exc}\nবিকল্প: python -m mou --web", file=sys.stderr)
            return 1
    if args.web:
        from mou.gui.web_panel import run_web
        run_web(port=args.port)
        return 0

    from mou.core.unified_router import UnifiedRouter

    profile = get_hardware_profile()
    router = UnifiedRouter()
    logger.info("MOU start %s", Settings.to_dict())

    if args.status:
        st = router.status()
        print(f"Tier: {profile.tier} | RAM: {profile.total_ram_gb} GB")
        print("Brain:", st["brain"])
        print("Plugins:", st["offline_plugins"])
        return 0

    if args.once:
        print(router.process(args.once).get("message") or "")
        return 0

    print(f"\n  MOU v1.0 · Offline + Cloud + Local")
    print(f"  Tier: {profile.tier} | Plugins: {len(router.plugins.names)}")
    up = [k for k, v in router.brain.status().items() if v]
    print(f"  Brain: {', '.join(up) or 'offline-only mode'}")
    print("  help | status | exit  ·  UI: --web  ·  Voice: --voice\n")

    while True:
        try:
            user = input("You › ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nবিদায়!")
            break
        if not user:
            continue
        low = user.lower()
        if low in ("exit", "quit", "q", "বের হও"):
            print("বিদায়!")
            break
        if low in ("status", "/status"):
            print(router.status())
            continue
        result = router.process(user)
        if result.get("intent") == "exit":
            print("বিদায়!")
            break
        print(f"\nMOU › {result.get('message')}\n")

    if hasattr(router.memory, "close"):
        router.memory.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
