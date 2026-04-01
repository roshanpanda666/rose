"""
NEXUS — Navigable EXplorer Unified System
D: drive file explorer with AI-powered file search.
"""

import sys
import os
import threading
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
from theme import create_app_window, styled_frame, styled_label, styled_button, styled_entry, styled_textbox, heading, COLORS
from ai_helper import ask_gemini
from config import D_DRIVE_PATH


class NexusApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("NEXUS — File Explorer", "1200x750")

        self.running = True
        self.current_path = D_DRIVE_PATH
        self._build_ui()
        self._load_directory(self.current_path)

    def _build_ui(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)

        # Title
        title_frame = ctk.CTkFrame(main, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        heading(title_frame, "📂 NEXUS", size=28).pack(side="left")
        styled_label(title_frame, "Navigable Explorer Unified System", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=16)

        # Navigation bar
        nav_frame = styled_frame(main)
        nav_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        nav_inner = ctk.CTkFrame(nav_frame, fg_color="transparent")
        nav_inner.pack(fill="x", padx=16, pady=10)
        nav_inner.columnconfigure(1, weight=1)

        styled_button(nav_inner, text="⬆ Up", command=self._go_up, width=60).grid(row=0, column=0, padx=(0, 8))

        self.path_entry = styled_entry(nav_inner, placeholder="Path...")
        self.path_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.path_entry.bind("<Return>", lambda e: self._navigate_to_path())

        styled_button(nav_inner, text="Go", command=self._navigate_to_path, width=50).grid(row=0, column=2, padx=(0, 8))

        self.search_entry = styled_entry(nav_inner, placeholder="🔍 Search files...")
        self.search_entry.grid(row=0, column=3, sticky="ew", padx=(8, 8))
        self.search_entry.bind("<Return>", lambda e: self._search_files())
        nav_inner.columnconfigure(3, weight=1)

        styled_button(nav_inner, text="Search", command=self._search_files, width=70).grid(row=0, column=4, padx=(0, 8))
        styled_button(nav_inner, text="🤖 AI Find", command=self._ai_search, width=80,
                       color=COLORS["accent_purple"]).grid(row=0, column=5)

        # Content area
        content = ctk.CTkFrame(main, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew")
        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=2)
        content.rowconfigure(0, weight=1)

        # File list
        file_frame = styled_frame(content)
        file_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.file_scroll = ctk.CTkScrollableFrame(file_frame, fg_color="transparent")
        self.file_scroll.pack(fill="both", expand=True, padx=8, pady=8)

        # Info / AI panel
        info_frame = styled_frame(content)
        info_frame.grid(row=0, column=1, sticky="nsew")

        heading(info_frame, "📋 Info & AI", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.info_display = styled_textbox(info_frame, height=200)
        self.info_display.pack(fill="both", expand=True, padx=16, pady=(4, 8))
        self.info_display.configure(state="disabled")

        # Status bar
        self.status_label = styled_label(main, "", size=10, color=COLORS["text_dim"])
        self.status_label.grid(row=3, column=0, sticky="w", pady=(4, 0))

    def _load_directory(self, path):
        if not os.path.exists(path):
            self._set_status(f"Path not found: {path}")
            return

        self.current_path = path
        self.path_entry.delete(0, "end")
        self.path_entry.insert(0, path)

        # Clear existing items
        for widget in self.file_scroll.winfo_children():
            widget.destroy()

        try:
            items = sorted(os.listdir(path), key=lambda x: (not os.path.isdir(os.path.join(path, x)), x.lower()))
            file_count = 0
            dir_count = 0

            for item in items:
                full_path = os.path.join(path, item)
                is_dir = os.path.isdir(full_path)

                if is_dir:
                    dir_count += 1
                    icon = "📁"
                    color = COLORS["accent_cyan"]
                else:
                    file_count += 1
                    ext = os.path.splitext(item)[1].lower()
                    icon_map = {
                        ".mp4": "🎬", ".mkv": "🎬", ".avi": "🎬", ".mov": "🎬",
                        ".mp3": "🎵", ".wav": "🎵", ".flac": "🎵",
                        ".jpg": "🖼️", ".png": "🖼️", ".jpeg": "🖼️", ".gif": "🖼️",
                        ".pdf": "📄", ".doc": "📄", ".docx": "📄", ".txt": "📝",
                        ".zip": "📦", ".rar": "📦", ".7z": "📦",
                        ".exe": "⚙️", ".py": "🐍", ".js": "📜",
                    }
                    icon = icon_map.get(ext, "📄")
                    color = COLORS["text_primary"]

                btn = ctk.CTkButton(
                    self.file_scroll,
                    text=f"  {icon}  {item}",
                    anchor="w",
                    fg_color="transparent",
                    hover_color=COLORS["bg_input"],
                    text_color=color,
                    font=ctk.CTkFont(family="Segoe UI", size=12),
                    height=32,
                    corner_radius=8,
                    command=lambda fp=full_path, d=is_dir: self._on_item_click(fp, d),
                )
                btn.pack(fill="x", padx=4, pady=1)

            self._set_status(f"📁 {dir_count} folders, 📄 {file_count} files")
        except PermissionError:
            self._set_status("⛔ Access denied to this directory")
        except Exception as e:
            self._set_status(f"Error: {e}")

    def _on_item_click(self, path, is_dir):
        if is_dir:
            self._load_directory(path)
        else:
            self._show_file_info(path)
            threading.Thread(target=lambda: os.startfile(path), daemon=True).start()

    def _show_file_info(self, path):
        try:
            stat = os.stat(path)
            size_mb = stat.st_size / (1024 * 1024)
            info = (
                f"File: {os.path.basename(path)}\n"
                f"Path: {path}\n"
                f"Size: {size_mb:.2f} MB\n"
                f"Extension: {os.path.splitext(path)[1]}\n"
            )
            self.info_display.configure(state="normal")
            self.info_display.delete("1.0", "end")
            self.info_display.insert("1.0", info)
            self.info_display.configure(state="disabled")
        except Exception:
            pass

    def _go_up(self):
        parent = os.path.dirname(self.current_path.rstrip(os.sep))
        if parent and os.path.exists(parent):
            self._load_directory(parent)

    def _navigate_to_path(self):
        path = self.path_entry.get().strip()
        if path:
            self._load_directory(path)

    def _search_files(self):
        query = self.search_entry.get().strip()
        if not query:
            return
        self._set_status(f"Searching for '{query}'...")

        def do_search():
            results = []
            try:
                for root_dir, dirs, files in os.walk(self.current_path):
                    for f in files:
                        if query.lower() in f.lower():
                            results.append(os.path.join(root_dir, f))
                            if len(results) >= 50:
                                break
                    if len(results) >= 50:
                        break
            except Exception:
                pass

            self.root.after(0, lambda: self._show_search_results(results, query))

        threading.Thread(target=do_search, daemon=True).start()

    def _show_search_results(self, results, query):
        for widget in self.file_scroll.winfo_children():
            widget.destroy()

        self._set_status(f"Found {len(results)} results for '{query}'")

        # Add "Back" button
        back_btn = styled_button(self.file_scroll, text="← Back to browsing",
                                  command=lambda: self._load_directory(self.current_path),
                                  color=COLORS["bg_input"], hover_color=COLORS["border"])
        back_btn.pack(fill="x", padx=4, pady=(4, 8))

        for fp in results:
            rel = os.path.relpath(fp, self.current_path)
            btn = ctk.CTkButton(
                self.file_scroll, text=f"  📄  {rel}", anchor="w",
                fg_color="transparent", hover_color=COLORS["bg_input"],
                text_color=COLORS["text_primary"],
                font=ctk.CTkFont(family="Segoe UI", size=11), height=28, corner_radius=6,
                command=lambda p=fp: self._on_item_click(p, False),
            )
            btn.pack(fill="x", padx=4, pady=1)

    def _ai_search(self):
        query = self.search_entry.get().strip()
        if not query:
            return
        self._set_status("🤖 AI is searching...")

        def do_ai():
            # Get some file listings for context
            file_list = []
            try:
                for root_dir, dirs, files in os.walk(self.current_path):
                    for f in files:
                        file_list.append(os.path.relpath(os.path.join(root_dir, f), self.current_path))
                        if len(file_list) >= 200:
                            break
                    if len(file_list) >= 200:
                        break
            except Exception:
                pass

            prompt = (
                f"I'm looking for: '{query}' in my files.\n"
                f"Current directory: {self.current_path}\n"
                f"Here are some files in this directory:\n"
                + "\n".join(file_list[:100]) +
                f"\n\nWhich files are most likely what I'm looking for? List the most relevant file paths."
            )
            response = ask_gemini(prompt, app_name="nexus",
                                  system_instruction="You are NEXUS, an AI file finder. Be concise, list file paths.")
            self.root.after(0, lambda: self._show_ai_result(response))

        threading.Thread(target=do_ai, daemon=True).start()

    def _show_ai_result(self, text):
        self.info_display.configure(state="normal")
        self.info_display.delete("1.0", "end")
        self.info_display.insert("1.0", f"🤖 AI Suggestion:\n\n{text}")
        self.info_display.configure(state="disabled")
        self._set_status("AI search complete")

    def _set_status(self, text):
        self.status_label.configure(text=text)

    def stop(self):
        self.running = False

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.stop()
        self.root.destroy()


def launch():
    app = NexusApp()
    app.run()


if __name__ == "__main__":
    launch()
