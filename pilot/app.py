"""
PILOT — Personal Intelligent Linked Operation Terminal
PC automation app — open apps, browsers, execute commands via AI.
"""

import sys
import os
import threading
import subprocess
import webbrowser
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
from theme import create_app_window, styled_frame, styled_label, styled_button, styled_entry, styled_textbox, heading, COLORS
from ai_helper import ask_gemini


class PilotApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("PILOT — PC Automation", "1000x700")

        self.running = True
        self.command_history = []
        self._build_ui()

    def _build_ui(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # Title
        title_frame = ctk.CTkFrame(main, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        heading(title_frame, "🚀 PILOT", size=28).pack(side="left")
        styled_label(title_frame, "Personal Intelligent Linked Operation Terminal", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=16)

        # Command output area
        output_frame = styled_frame(main)
        output_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 8))

        heading(output_frame, "📝 Command Log", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.output = styled_textbox(output_frame)
        self.output.pack(fill="both", expand=True, padx=16, pady=(4, 12))
        self.output.configure(state="disabled")

        self._append_output("🚀 PILOT is ready. Type a command or say what you want to do.\n")
        self._append_output("Examples:\n")
        self._append_output('  • "Open YouTube in Brave"\n')
        self._append_output('  • "Open Notepad"\n')
        self._append_output('  • "Search Google for Python tutorials"\n')
        self._append_output('  • "Open Downloads folder"\n')
        self._append_output('  • "Take a screenshot"\n\n')

        # Input area
        input_frame = styled_frame(main)
        input_frame.grid(row=2, column=0, sticky="ew")

        input_inner = ctk.CTkFrame(input_frame, fg_color="transparent")
        input_inner.pack(fill="x", padx=16, pady=12)
        input_inner.columnconfigure(0, weight=1)

        self.cmd_input = styled_entry(input_inner, placeholder="Tell me what to do...")
        self.cmd_input.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.cmd_input.bind("<Return>", lambda e: self._execute_command())

        styled_button(input_inner, text="Execute", command=self._execute_command, width=90).grid(row=0, column=1)

        # Quick actions
        quick_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        quick_frame.pack(fill="x", padx=16, pady=(0, 8))

        quick_actions = [
            ("🌐 Open Browser", "open browser"),
            ("📁 Downloads", "open downloads folder"),
            ("📷 Screenshot", "take a screenshot"),
            ("🎵 YT Music", "open youtube music"),
            ("💻 Terminal", "open command prompt"),
        ]
        for text, cmd in quick_actions:
            styled_button(quick_frame, text=text, width=110,
                           color=COLORS["bg_input"], hover_color=COLORS["border"],
                           command=lambda c=cmd: self._set_and_execute(c)).pack(side="left", padx=3)

    def _set_and_execute(self, cmd):
        self.cmd_input.delete(0, "end")
        self.cmd_input.insert(0, cmd)
        self._execute_command()

    def _execute_command(self):
        user_cmd = self.cmd_input.get().strip()
        if not user_cmd:
            return
        self.cmd_input.delete(0, "end")
        self._append_output(f"\n> {user_cmd}\n")

        threading.Thread(target=self._process_command, args=(user_cmd,), daemon=True).start()

    def _process_command(self, user_cmd):
        cmd_lower = user_cmd.lower()

        # Direct command matching for common operations
        executed = self._try_direct_commands(cmd_lower, user_cmd)

        if not executed:
            # Use AI to interpret the command
            self._ai_interpret(user_cmd)

    def _try_direct_commands(self, cmd_lower, cmd_original) -> bool:
        try:
            import pyautogui

            # Open browser
            if "open brave" in cmd_lower or "open browser" in cmd_lower:
                self._launch_app(r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe", "Brave Browser")
                return True

            # Open YouTube
            if "youtube music" in cmd_lower or "yt music" in cmd_lower:
                webbrowser.open("https://music.youtube.com")
                self._log("Opened YouTube Music")
                return True

            if "youtube" in cmd_lower and "open" in cmd_lower:
                webbrowser.open("https://www.youtube.com")
                self._log("Opened YouTube")
                return True

            # Open specific URL in Brave
            if "in brave" in cmd_lower:
                url = self._extract_url_intent(cmd_lower)
                if url:
                    try:
                        subprocess.Popen([r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe", url])
                        self._log(f"Opened {url} in Brave")
                    except FileNotFoundError:
                        webbrowser.open(url)
                        self._log(f"Opened {url} in default browser (Brave not found)")
                    return True

            # Google search
            if "search" in cmd_lower and ("google" in cmd_lower or "for" in cmd_lower):
                query = cmd_lower.split("for", 1)[-1].strip() if "for" in cmd_lower else cmd_lower.replace("search", "").replace("google", "").strip()
                if query:
                    webbrowser.open(f"https://www.google.com/search?q={query}")
                    self._log(f"Searched Google for: {query}")
                    return True

            # Open folders
            if "download" in cmd_lower and ("open" in cmd_lower or "folder" in cmd_lower):
                os.startfile(os.path.expanduser("~/Downloads"))
                self._log("Opened Downloads folder")
                return True

            if "desktop" in cmd_lower and "open" in cmd_lower:
                os.startfile(os.path.expanduser("~/Desktop"))
                self._log("Opened Desktop folder")
                return True

            if "documents" in cmd_lower and "open" in cmd_lower:
                os.startfile(os.path.expanduser("~/Documents"))
                self._log("Opened Documents folder")
                return True

            # Screenshot
            if "screenshot" in cmd_lower:
                screenshot = pyautogui.screenshot()
                save_path = os.path.join(os.path.expanduser("~/Desktop"), f"screenshot_{int(time.time())}.png")
                screenshot.save(save_path)
                self._log(f"Screenshot saved to {save_path}")
                return True

            # Open apps
            if "notepad" in cmd_lower:
                self._launch_app("notepad.exe", "Notepad")
                return True
            if "calculator" in cmd_lower or "calc" in cmd_lower:
                self._launch_app("calc.exe", "Calculator")
                return True
            if "command prompt" in cmd_lower or "cmd" in cmd_lower or "terminal" in cmd_lower:
                self._launch_app("cmd.exe", "Command Prompt")
                return True
            if "explorer" in cmd_lower or "file manager" in cmd_lower:
                self._launch_app("explorer.exe", "File Explorer")
                return True
            if "task manager" in cmd_lower:
                self._launch_app("taskmgr.exe", "Task Manager")
                return True

            # Perplexity
            if "perplexity" in cmd_lower:
                webbrowser.open("https://www.perplexity.ai")
                self._log("Opened Perplexity AI")
                return True

        except Exception as e:
            self._log(f"Error: {e}")
            return True

        return False

    def _extract_url_intent(self, cmd_lower):
        url_map = {
            "youtube": "https://www.youtube.com",
            "google": "https://www.google.com",
            "github": "https://github.com",
            "reddit": "https://www.reddit.com",
            "twitter": "https://twitter.com",
            "perplexity": "https://www.perplexity.ai",
            "chatgpt": "https://chat.openai.com",
            "gmail": "https://mail.google.com",
            "wikipedia": "https://www.wikipedia.org",
        }
        for key, url in url_map.items():
            if key in cmd_lower:
                return url
        return None

    def _launch_app(self, exe_path, name):
        try:
            subprocess.Popen(exe_path, shell=True)
            self._log(f"Launched {name}")
        except Exception as e:
            self._log(f"Failed to launch {name}: {e}")

    def _ai_interpret(self, user_cmd):
        self._log("🤖 Interpreting command with AI...")

        prompt = (
            f"User wants to: '{user_cmd}'\n\n"
            "Respond with ONLY a JSON object with these fields:\n"
            '{"action": "open_url|open_app|search|type_text|unknown", '
            '"target": "the url or app name or search query", '
            '"description": "what this does"}\n'
            "Do not include any other text, just the JSON."
        )

        response = ask_gemini(prompt, app_name="pilot",
                              system_instruction="You are PILOT, a PC automation AI. Respond with ONLY valid JSON.")

        try:
            import json
            # Try to extract JSON from response
            response_clean = response.strip()
            if response_clean.startswith("```"):
                response_clean = response_clean.split("\n", 1)[-1].rsplit("```", 1)[0]

            data = json.loads(response_clean)
            action = data.get("action", "unknown")
            target = data.get("target", "")
            desc = data.get("description", "")

            if action == "open_url" and target:
                webbrowser.open(target)
                self._log(f"AI: {desc} (opened {target})")
            elif action == "open_app" and target:
                self._launch_app(target, desc)
            elif action == "search" and target:
                webbrowser.open(f"https://www.google.com/search?q={target}")
                self._log(f"AI: Searched for '{target}'")
            elif action == "type_text" and target:
                import pyautogui
                pyautogui.typewrite(target, interval=0.02)
                self._log(f"AI: Typed text")
            else:
                self._log(f"AI response: {desc or response}")
        except Exception:
            self._log(f"AI: {response}")

    def _log(self, text):
        self.root.after(0, lambda: self._append_output(f"  {text}\n"))

    def _append_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text)
        self.output.configure(state="disabled")
        self.output.see("end")

    def stop(self):
        self.running = False

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.stop()
        self.root.destroy()


def launch():
    app = PilotApp()
    app.run()


if __name__ == "__main__":
    launch()
