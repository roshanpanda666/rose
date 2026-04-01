"""
ROSE — Responsive Omnidirectional Smart Entity
The master controller that commands all sub-apps.
Activated by double-clap, voice-controlled, with animated visualizer.
"""

import sys
import os
import subprocess
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
from config import COLORS, IRON_MAN_AUDIO, SPARK_PATH, PROJECT_ROOT, APP_NAMES
from theme import apply_theme, styled_frame, styled_label, styled_button, styled_entry, styled_textbox, heading, THEMES, CURRENT_THEME_NAME
from rose_main.clap_detector import ClapDetector
from rose_main.voice_io import VoiceIO
from rose_main.visualizer import RoseVisualizer
from ai_helper import ask_gemini
from api_tracker import APITracker


class RoseApp:
    def __init__(self):
        apply_theme()
        self.root = ctk.CTk()
        self.root.title("ROSE — Responsive Omnidirectional Smart Entity")
        self.root.geometry("1100x750")
        self.root.configure(fg_color=COLORS["bg_dark"])
        self.root.minsize(900, 600)

        self.running = True
        self.is_awake = False
        self.launched_apps = {}  # track sub-processes
        self.is_ptt_active = False

        # Initialize components
        self.voice = VoiceIO()
        self.clap_detector = ClapDetector(threshold=0.08, callback=self._on_double_clap)
        self.tracker = APITracker()

        self._build_ui()

        # Start clap detection
        self.clap_detector.start()
        self._log("� Welcome to ROSE. Double-clap to wake me up.\n")
        
        # Internal Mic Test to see if we're getting signal
        def mic_test():
            time.sleep(2)
            amp = self.clap_detector.get_amplitude()
            if amp < 0.001:
                self.root.after(0, lambda: self._log("⚠️ Warning: No mic signal detected. Check your mic selection.\n"))
        threading.Thread(target=mic_test, daemon=True).start()

    def _build_ui(self):
        self.main_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        self.main_frame.pack(fill="both", expand=True, padx=16, pady=16)
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(1, weight=1)

        # ── Top bar ──
        top = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        heading(top, "🌹 ROSE", size=30).pack(side="left")
        styled_label(top, "Responsive Omnidirectional Smart Entity", size=12,
                      color=COLORS["text_secondary"]).pack(side="left", padx=16)

        self.status_badge = styled_label(top, "● DORMANT", size=13, bold=True, color=COLORS["text_dim"])
        self.status_badge.pack(side="right", padx=16)

        self.wake_btn = styled_button(top, text="⚡ Wake Up", command=self._manual_wake, width=100)
        self.wake_btn.pack(side="right", padx=4)

        styled_button(top, text="📊 API Stats", command=self._show_api_stats, width=90,
                       color=COLORS.get("accent_purple", "#B026FF")).pack(side="right", padx=4)

        # Theme Switcher
        self.theme_var = ctk.StringVar(value=CURRENT_THEME_NAME)
        theme_dropdown = ctk.CTkOptionMenu(top, variable=self.theme_var, values=list(THEMES.keys()),
                                           command=self._change_theme, width=130, fg_color=COLORS.get("bg_input", "#1C212B"))
        theme_dropdown.pack(side="right", padx=8)

        # Mic Switcher
        self.mic_var = ctk.StringVar(value="Default Mic")
        self.mic_dropdown = ctk.CTkOptionMenu(top, variable=self.mic_var, values=["Default Mic"], width=130, fg_color=COLORS.get("bg_input", "#1C212B"), command=self._on_mic_select)
        self.mic_dropdown.pack(side="right", padx=8)
        self._populate_mics()

        # ── Main content ──
        content = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        # Left: Visualizer + controls
        left = ctk.CTkFrame(content, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)

        # Visualizer canvas
        viz_frame = styled_frame(left)
        viz_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

        self.canvas = ctk.CTkCanvas(viz_frame, bg=COLORS["bg_dark"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=16, pady=16)

        self.visualizer = RoseVisualizer(self.canvas, COLORS)

        # App launcher grid
        launcher_frame = styled_frame(left)
        launcher_frame.grid(row=1, column=0, sticky="ew")

        heading(launcher_frame, "🚀 App Launcher", size=14).pack(pady=(10, 6), padx=16, anchor="w")

        btn_grid = ctk.CTkFrame(launcher_frame, fg_color="transparent")
        btn_grid.pack(fill="x", padx=12, pady=(0, 10))

        app_buttons = [
            ("⚡ SENTRI", "sentri", COLORS["accent_cyan"]),
            ("🔒 SADIASC", "sadiasc", COLORS["accent_red"]),
            ("🖐️ MOVE", "move", COLORS["accent_green"]),
            ("📂 NEXUS", "nexus", COLORS["accent_orange"]),
            ("📡 PULSE", "pulse", COLORS["accent_purple"]),
            ("🚀 PILOT", "pilot", COLORS["accent_yellow"]),
            ("🌤️ ATMOS", "atmos", COLORS["accent_cyan"]),
            ("💡 SPARK", "spark", "#ff6b6b"),
        ]

        for i, (text, key, color) in enumerate(app_buttons):
            btn = ctk.CTkButton(
                btn_grid, text=text, width=110, height=36,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                fg_color=color, hover_color=COLORS["accent_purple"],
                text_color=COLORS["bg_dark"], corner_radius=10,
                command=lambda k=key: self._launch_app(k),
            )
            btn.grid(row=i // 4, column=i % 4, padx=4, pady=3, sticky="ew")

        for c in range(4):
            btn_grid.columnconfigure(c, weight=1)

        # Right: Chat log + input
        right = styled_frame(content)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        heading(right, "💬 Command Center", size=16).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))

        self.chat_display = styled_textbox(right)
        self.chat_display.grid(row=1, column=0, sticky="nsew", padx=16, pady=(4, 8))
        self.chat_display.configure(state="disabled")

        input_frame = ctk.CTkFrame(right, fg_color="transparent")
        input_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 12))
        input_frame.columnconfigure(0, weight=1)

        self.cmd_input = styled_entry(input_frame, placeholder="Type a command or speak...")
        self.cmd_input.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.cmd_input.bind("<Return>", lambda e: self._handle_text_input())

        styled_button(input_frame, text="Send", command=self._handle_text_input, width=70).grid(row=0, column=1, padx=(0, 4))

        self.mic_btn = styled_button(input_frame, text="🎤", command=self._start_voice_input,
                                      width=40, color=COLORS["accent_red"])
        self.mic_btn.grid(row=0, column=2)

    def _change_theme(self, new_theme):
        from theme import set_theme
        set_theme(new_theme)
        if hasattr(self, 'main_frame'):
            self.main_frame.destroy()
        if hasattr(self, 'visualizer'):
            self.visualizer.stop()
        self._build_ui()
        self._log(f"Theme switched to {new_theme}.\n")

    def _on_mic_select(self, mic_name):
        mic_idx = getattr(self, "input_mics", {}).get(mic_name, None)
        if hasattr(self, "clap_detector"):
            self.clap_detector.set_device(mic_idx)
        self._log(f"🎤 Switched microphone to: {mic_name}\n")

    def _populate_mics(self):
        def do_pop():
            try:
                import sounddevice as sd
                devices = sd.query_devices()
                self.input_mics = {d['name']: i for i, d in enumerate(devices) if d['max_input_channels'] > 0}
                names = list(self.input_mics.keys())
                if names:
                    self.root.after(0, lambda: self.mic_dropdown.configure(values=names))
                    
                    # Prioritize index 7 if it exists, otherwise use names[0]
                    default_name = names[0]
                    for name, idx in self.input_mics.items():
                        if idx == 7:
                            default_name = name
                            break
                    self.root.after(0, lambda: self.mic_var.set(default_name))
                    self.root.after(0, lambda: self._on_mic_select(default_name))
            except Exception as e:
                self.input_mics = {}
                print("Failed to query mics", e)
        threading.Thread(target=do_pop, daemon=True).start()

    def _on_m_press(self, event):
        if self.root.focus_get() == self.cmd_input: return
        self._start_voice_input()

    def _on_m_release(self, event):
        if self.root.focus_get() == self.cmd_input: return
        self.voice.stop_listening()
        self.is_ptt_active = False

    def _on_double_clap(self):
        """Called when double-clap is detected."""
        if not self.is_awake:
            self.root.after(0, self._wake_up)

    def _manual_wake(self):
        if not self.is_awake:
            self._wake_up()
        else:
            self._sleep()

    def _wake_up(self):
        self.is_awake = True
        self.wake_btn.configure(text="😴 Sleep")
        self.status_badge.configure(text="● ONLINE", text_color=COLORS["accent_green"])
        self.visualizer.activate()

        self._log("🌹 ROSE is waking up...\n")

        def do_wake():
            # Play Iron Man music
            self._play_intro_music()
            time.sleep(0.5)

            # Greet
            greeting = "Hello Roshan. ROSE is online. All systems are operational. How can I help you today?"
            self.root.after(0, lambda: self._log(f"🌹 {greeting}\n\n"))
            self.voice.speak(greeting)

        threading.Thread(target=do_wake, daemon=True).start()

    def _sleep(self):
        self.is_awake = False
        self.wake_btn.configure(text="⚡ Wake Up")
        self.status_badge.configure(text="● DORMANT", text_color=COLORS["text_dim"])
        self.visualizer.deactivate()
        self._log("😴 ROSE is going to sleep.\n\n")
        self.voice.speak("Going to sleep. Clap twice to wake me up.")

    def _play_intro_music(self):
        def play():
            try:
                import ctypes
                import os
                if os.path.exists(IRON_MAN_AUDIO):
                    mci = ctypes.windll.winmm.mciSendStringW
                    mci(f'open "{IRON_MAN_AUDIO}" type mpegvideo alias intro_music', None, 0, None)
                    mci('play intro_music', None, 0, None)
                    time.sleep(10) # Only play for 10 seconds
                    mci('stop intro_music', None, 0, None)
                    mci('close intro_music', None, 0, None)
                else:
                    self.root.after(0, lambda: self._log("⚠️ Place iron_man.mp3 in assets/ folder for intro music.\n"))
                    # Play a welcome beep instead
                    import winsound
                    winsound.Beep(800, 200)
                    winsound.Beep(1000, 200)
                    winsound.Beep(1200, 300)
            except Exception as e:
                self.root.after(0, lambda: self._log(f"⚠️ Audio error: {e}\n"))
        threading.Thread(target=play, daemon=True).start()

    def _handle_text_input(self):
        text = self.cmd_input.get().strip()
        if not text:
            return
        self.cmd_input.delete(0, "end")
        self._process_command(text)

    def _start_voice_input(self):
        if self.is_ptt_active: return
        self.is_ptt_active = True
        self.mic_btn.configure(text="⏳", fg_color=COLORS.get("accent_orange", "#FF8A00"))
        self._log("🎤 Listening...\n")

        mic_name = self.mic_var.get()
        mic_idx = getattr(self, "input_mics", {}).get(mic_name, None)

        def do_listen():
            text = self.voice.listen(timeout=5, phrase_limit=10, device_index=mic_idx)
            
            self.root.after(0, lambda: self.mic_btn.configure(text="🎤", fg_color=COLORS.get("accent_red", "#FF2A2A")))
            self.root.after(0, lambda: setattr(self, "is_ptt_active", False))

            if text:
                self.root.after(0, lambda: self._process_command(text))
            else:
                self.root.after(0, lambda: self._log("🎤 Didn't catch that. Try again.\n"))

        threading.Thread(target=do_listen, daemon=True).start()

    def _process_command(self, text):
        self._log(f"You: {text}\n")

        cmd_lower = text.lower()

        # Route commands to apps
        if any(w in cmd_lower for w in ["system", "monitor", "ram", "cpu", "sentri"]):
            self._launch_app("sentri")
            self._respond("Launching SENTRI to check your system.")
        elif any(w in cmd_lower for w in ["security", "camera", "surveillance", "sadiasc"]):
            self._launch_app("sadiasc")
            self._respond("Activating SADIASC security surveillance.")
        elif any(w in cmd_lower for w in ["mouse", "hand", "gesture", "move"]):
            self._launch_app("move")
            self._respond("Starting MOVE hand gesture control.")
        elif any(w in cmd_lower for w in ["file", "drive", "folder", "movie", "nexus", "d drive"]):
            self._launch_app("nexus")
            self._respond("Opening NEXUS file explorer for your D drive.")
        elif any(w in cmd_lower for w in ["news", "headline", "pulse", "latest"]):
            self._launch_app("pulse")
            self._respond("Fetching the latest news on PULSE.")
        elif any(w in cmd_lower for w in ["open", "launch", "browser", "youtube", "pilot", "automation"]):
            if "pilot" in cmd_lower or any(w in cmd_lower for w in ["app", "browser", "notepad", "youtube", "brave"]):
                self._launch_app("pilot")
                self._respond(f"PILOT is ready. Sending command: {text}")
        elif any(w in cmd_lower for w in ["weather", "temperature", "air", "atmos", "forecast"]):
            self._launch_app("atmos")
            self._respond("Loading ATMOS weather dashboard.")
        elif any(w in cmd_lower for w in ["spark", "smart switch"]):
            self._launch_app("spark")
            self._respond("Launching SPARK.")
        elif any(w in cmd_lower for w in ["api", "usage", "track", "stats"]):
            self._show_api_stats()
            self._respond("Here are your API usage stats.")
        elif any(w in cmd_lower for w in ["sleep", "goodbye", "bye", "shut down", "stop"]):
            self._sleep()
        elif any(w in cmd_lower for w in ["hello", "hi", "hey"]):
            self._respond("Hello Roshan! What would you like me to do?")
        elif any(w in cmd_lower for w in ["launch all", "open all", "all apps"]):
            self._launch_all_apps()
            self._respond("Launching all applications!")
        else:
            # Use AI for general queries
            self._ai_respond(text)

    def _respond(self, text):
        self._log(f"🌹 {text}\n\n")
        threading.Thread(target=lambda: self.voice.speak(text), daemon=True).start()

    def _ai_respond(self, query):
        self._log("🌹 Thinking...\n")

        def do_ai():
            response = ask_gemini(
                query, app_name="rose",
                system_instruction=(
                    "You are ROSE (Responsive Omnidirectional Smart Entity), a Jarvis-like AI assistant "
                    "for Roshan. You control a suite of apps: SENTRI (system monitor), SADIASC (security cam), "
                    "MOVE (hand gesture mouse), NEXUS (file explorer), PULSE (news), PILOT (PC automation), "
                    "ATMOS (weather). Be concise, helpful, and slightly witty. Keep responses under 3 sentences."
                )
            )
            self.root.after(0, lambda: self._respond(response))

        threading.Thread(target=do_ai, daemon=True).start()

    def _launch_app(self, app_key):
        """Launch a sub-app in a separate process."""
        if app_key == "spark":
            try:
                subprocess.Popen(["cmd", "/c", "start", "", SPARK_PATH], shell=True)
                self._log(f"🚀 Launched SPARK\n")
            except Exception as e:
                self._log(f"❌ Failed to launch SPARK: {e}\n")
            return

        app_paths = {
            "sentri": os.path.join(PROJECT_ROOT, "sentri", "app.py"),
            "sadiasc": os.path.join(PROJECT_ROOT, "sadiasc", "app.py"),
            "move": os.path.join(PROJECT_ROOT, "move", "app.py"),
            "nexus": os.path.join(PROJECT_ROOT, "nexus", "app.py"),
            "pulse": os.path.join(PROJECT_ROOT, "pulse", "app.py"),
            "pilot": os.path.join(PROJECT_ROOT, "pilot", "app.py"),
            "atmos": os.path.join(PROJECT_ROOT, "atmos", "app.py"),
        }

        path = app_paths.get(app_key)
        if not path:
            self._log(f"❌ Unknown app: {app_key}\n")
            return

        try:
            # Don't relaunch if already running
            if app_key in self.launched_apps:
                proc = self.launched_apps[app_key]
                if proc.poll() is None:  # still running
                    self._log(f"ℹ️ {APP_NAMES.get(app_key, app_key)} is already running.\n")
                    return

            proc = subprocess.Popen([sys.executable, path], cwd=PROJECT_ROOT)
            self.launched_apps[app_key] = proc
            self._log(f"🚀 Launched {APP_NAMES.get(app_key, app_key)}\n")
        except Exception as e:
            self._log(f"❌ Failed to launch {app_key}: {e}\n")

    def _launch_all_apps(self):
        apps = ["sentri", "sadiasc", "move", "nexus", "pulse", "pilot", "atmos"]

        def do_launch():
            for app_key in apps:
                self.root.after(0, lambda k=app_key: self._launch_app(k))
                time.sleep(1)  # stagger launches

        threading.Thread(target=do_launch, daemon=True).start()

    def _show_api_stats(self):
        summary = self.tracker.get_summary()
        text = f"📊 API Usage Summary\n"
        text += f"{'='*30}\n"
        text += f"Total Calls: {summary['total_calls']}\n"
        text += f"Total Tokens: {summary['total_tokens']}\n\n"
        text += f"By App:\n"
        for app, data in summary.get("by_app", {}).items():
            text += f"  {APP_NAMES.get(app, app)}: {data['calls']} calls, {data['tokens']} tokens\n"
        text += "\n"
        self._log(text)

    def _log(self, text):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", text)
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def run(self):
        self.root.bind("<KeyPress-m>", self._on_m_press)
        self.root.bind("<KeyRelease-m>", self._on_m_release)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.running = False
        self.clap_detector.stop()
        self.visualizer.stop()

        # Terminate all launched apps
        for key, proc in self.launched_apps.items():
            try:
                proc.terminate()
            except Exception:
                pass

        self.root.destroy()


def launch():
    app = RoseApp()
    app.run()


if __name__ == "__main__":
    launch()
