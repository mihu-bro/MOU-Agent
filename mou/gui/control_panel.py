"""
MOU Desktop Control Panel — CustomTkinter.
Local offline NLU + Cloud/Local brain এক স্ক্রিনে।

চালু: python -m mou --gui
প্রয়োজন: pip install customtkinter  (ও সিস্টেম tkinter)
"""

from __future__ import annotations

import threading
import tkinter as tk
from typing import Optional

try:
    import customtkinter as ctk
except ImportError as exc:
    raise SystemExit(
        "customtkinter লাগবে: pip install customtkinter\n"
        f"বিস্তারিত: {exc}"
    ) from exc

from mou.config.settings import Settings
from mou.core.hardware_profiler import get_hardware_profile
from mou.core.unified_router import UnifiedRouter

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ControlPanel(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{Settings.ASSISTANT_NAME} — Control Panel")
        self.geometry("960x680")
        self.minsize(800, 560)

        self.router = UnifiedRouter()
        self.profile = get_hardware_profile()
        self._busy = False

        self._build_ui()
        self._refresh_status()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ── Sidebar ──
        side = ctk.CTkFrame(self, width=220, corner_radius=0)
        side.grid(row=0, column=0, sticky="nsew")
        side.grid_propagate(False)

        ctk.CTkLabel(
            side, text="MOU", font=ctk.CTkFont(size=28, weight="bold")
        ).pack(pady=(24, 4))
        ctk.CTkLabel(side, text="Control Panel", text_color="gray").pack(pady=(0, 16))

        self.lbl_tier = ctk.CTkLabel(side, text="Tier: —", anchor="w")
        self.lbl_tier.pack(fill="x", padx=16, pady=2)
        self.lbl_ram = ctk.CTkLabel(side, text="RAM: —", anchor="w")
        self.lbl_ram.pack(fill="x", padx=16, pady=2)

        ctk.CTkLabel(side, text="Providers", anchor="w", font=ctk.CTkFont(weight="bold")).pack(
            fill="x", padx=16, pady=(16, 4)
        )
        self.provider_box = ctk.CTkTextbox(side, height=110, activate_scrollbars=False)
        self.provider_box.pack(fill="x", padx=12, pady=4)
        self.provider_box.configure(state="disabled")

        ctk.CTkLabel(side, text="Offline plugins", anchor="w", font=ctk.CTkFont(weight="bold")).pack(
            fill="x", padx=16, pady=(12, 4)
        )
        self.plugin_box = ctk.CTkTextbox(side, height=100, activate_scrollbars=False)
        self.plugin_box.pack(fill="x", padx=12, pady=4)
        self.plugin_box.configure(state="disabled")

        ctk.CTkButton(side, text="Refresh status", command=self._refresh_status).pack(
            fill="x", padx=16, pady=(16, 6)
        )
        ctk.CTkButton(
            side, text="Clear memory", fg_color="#8B3A3A", hover_color="#A04040",
            command=self._clear_memory,
        ).pack(fill="x", padx=16, pady=6)

        mode_fr = ctk.CTkFrame(side, fg_color="transparent")
        mode_fr.pack(fill="x", padx=16, pady=(20, 8))
        ctk.CTkLabel(mode_fr, text="Theme").pack(anchor="w")
        ctk.CTkOptionMenu(
            mode_fr, values=["Dark", "Light", "System"], command=self._set_theme
        ).pack(fill="x", pady=4)

        # ── Main ──
        main = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=12, pady=12)
        main.grid_rowconfigure(0, weight=1)
        main.grid_columnconfigure(0, weight=1)

        self.chat = ctk.CTkTextbox(main, font=ctk.CTkFont(size=14), wrap="word")
        self.chat.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        self.chat.configure(state="disabled")
        self._append("system", f"{Settings.ASSISTANT_NAME} প্রস্তুত। Offline + Cloud + Local একসাথে।")
        self._append("system", "উদাহরণ: র‍্যাম কত | নতুন ফোল্ডার খোলো | সাধারণ চ্যাট")

        # Quick actions
        quick = ctk.CTkFrame(main, fg_color="transparent")
        quick.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        for label, cmd in [
            ("RAM", "র‍্যাম কত"),
            ("ফোল্ডার", "নতুন ফোল্ডার খোলো"),
            ("নোট লিস্ট", "list notes"),
            ("Help", "help"),
        ]:
            ctk.CTkButton(
                quick, text=label, width=90, height=28,
                command=lambda c=cmd: self._quick(c),
            ).pack(side="left", padx=4)

        # Input row
        row = ctk.CTkFrame(main, fg_color="transparent")
        row.grid(row=2, column=0, sticky="ew")
        row.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(row, placeholder_text="এখানে লিখুন (বাংলা/English)...", height=40)
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self._on_send())

        self.btn_send = ctk.CTkButton(row, text="পাঠাও", width=100, height=40, command=self._on_send)
        self.btn_send.grid(row=0, column=1)

        self.status_bar = ctk.CTkLabel(main, text="Ready", anchor="w", text_color="gray")
        self.status_bar.grid(row=3, column=0, sticky="ew", pady=(6, 0))

    def _set_theme(self, mode: str) -> None:
        ctk.set_appearance_mode(mode.lower())

    def _set_text(self, box: ctk.CTkTextbox, text: str) -> None:
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.configure(state="disabled")

    def _refresh_status(self) -> None:
        st = self.router.status()
        self.lbl_tier.configure(text=f"Tier: {self.profile.tier}")
        self.lbl_ram.configure(
            text=f"RAM: {self.profile.available_ram_gb}/{self.profile.total_ram_gb} GB"
        )
        brain_lines = []
        for name, ok in (st.get("brain") or {}).items():
            brain_lines.append(f"{'✓' if ok else '✗'}  {name}")
        self._set_text(self.provider_box, "\n".join(brain_lines) or "none")
        plugs = st.get("offline_plugins") or []
        self._set_text(self.plugin_box, "\n".join(f"• {p}" for p in plugs) or "none")
        self.status_bar.configure(
            text=f"Memory turns: {st.get('memory_turns', 0)} | last: {st.get('last_provider') or '—'}"
        )

    def _clear_memory(self) -> None:
        self.router.memory.clear_conversation()
        self._append("system", "মেমোরি মুছে ফেলা হয়েছে।")
        self._refresh_status()

    def _append(self, role: str, text: str) -> None:
        self.chat.configure(state="normal")
        prefix = {"user": "You › ", "assistant": f"{Settings.ASSISTANT_NAME} › ", "system": "• "}.get(
            role, ""
        )
        self.chat.insert("end", f"{prefix}{text}\n\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _quick(self, cmd: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, cmd)
        self._on_send()

    def _on_send(self) -> None:
        if self._busy:
            return
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._append("user", text)

        if text.lower() in ("exit", "quit", "বের হও"):
            self.destroy()
            return

        self._busy = True
        self.btn_send.configure(state="disabled", text="...")
        self.status_bar.configure(text="Processing...")

        def work() -> None:
            try:
                result = self.router.process(text)
                msg = result.get("message") or ""
                if result.get("intent") == "help":
                    msg = (
                        "Offline: র‍্যাম কত | ফাইল সাজাও | নতুন ফোল্ডার খোলো | "
                        "note ... | download <url> | create project name\n"
                        "Chat: যেকোনো প্রশ্ন (API key বা Ollama লাগবে)"
                    )
                self.after(0, lambda: self._finish(msg))
            except Exception as exc:
                self.after(0, lambda: self._finish(f"ত্রুটি: {exc}"))

        threading.Thread(target=work, daemon=True).start()

    def _finish(self, msg: str) -> None:
        self._append("assistant", msg)
        self._busy = False
        self.btn_send.configure(state="normal", text="পাঠাও")
        self._refresh_status()


def run_gui() -> None:
    app = ControlPanel()
    app.mainloop()


if __name__ == "__main__":
    run_gui()
