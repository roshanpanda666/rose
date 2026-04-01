"""
SENTRI — System Efficiency and Node Telemetry Resource Intelligence
Real-time system monitoring with AI-powered insights.
"""

import sys
import os
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
import psutil
from theme import create_app_window, styled_frame, styled_label, styled_button, styled_textbox, styled_entry, styled_progressbar, heading, COLORS
from ai_helper import ask_gemini


class SentriApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("SENTRI — System Monitor", "1300x800")

        self.running = True
        self._build_ui()
        self._start_monitoring()

    def _build_ui(self):
        # ── Main container ──
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=2)
        main.columnconfigure(1, weight=3)
        main.rowconfigure(1, weight=1)

        # ── Title ──
        title_frame = ctk.CTkFrame(main, fg_color="transparent")
        title_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        heading(title_frame, "⚡ SENTRI", size=28).pack(side="left")
        styled_label(title_frame, "System Efficiency & Node Telemetry Resource Intelligence", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=16)

        # ── Left Panel: Gauges ──
        left = styled_frame(main)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self._build_gauges(left)

        # ── Right Panel: Processes + AI Chat ──
        right = ctk.CTkFrame(main, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.rowconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        # Process list
        proc_frame = styled_frame(right)
        proc_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        self._build_process_list(proc_frame)

        # AI Chat
        chat_frame = styled_frame(right)
        chat_frame.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        self._build_chat(chat_frame)

    def _build_gauges(self, parent):
        heading(parent, "📊 System Resources", size=16).pack(pady=(16, 8), padx=16, anchor="w")

        self.gauges = {}
        gauge_info = [
            ("CPU Usage", "accent_cyan", "cpu"),
            ("RAM Usage", "accent_purple", "ram"),
            ("Disk Usage", "accent_orange", "disk"),
            ("Network ↑↓", "accent_green", "net"),
        ]

        for label_text, color_key, key in gauge_info:
            frame = ctk.CTkFrame(parent, fg_color="transparent")
            frame.pack(fill="x", padx=16, pady=6)

            top = ctk.CTkFrame(frame, fg_color="transparent")
            top.pack(fill="x")
            styled_label(top, label_text, size=12, bold=True).pack(side="left")
            val_label = styled_label(top, "0%", size=12, color=COLORS[color_key])
            val_label.pack(side="right")

            bar = styled_progressbar(frame, color=COLORS[color_key])
            bar.pack(fill="x", pady=(4, 0))
            bar.set(0)

            self.gauges[key] = {"bar": bar, "label": val_label}

        # Extra info labels
        heading(parent, "💻 System Info", size=16).pack(pady=(20, 8), padx=16, anchor="w")

        self.info_labels = {}
        info_items = [
            ("CPU Cores", "cores"),
            ("CPU Freq", "freq"),
            ("RAM Total", "ram_total"),
            ("Uptime", "uptime"),
            ("Battery", "battery"),
        ]
        for label_text, key in info_items:
            frame = ctk.CTkFrame(parent, fg_color="transparent")
            frame.pack(fill="x", padx=16, pady=3)
            styled_label(frame, label_text, size=11, color=COLORS["text_secondary"]).pack(side="left")
            val = styled_label(frame, "—", size=11, bold=True)
            val.pack(side="right")
            self.info_labels[key] = val

    def _build_process_list(self, parent):
        top_bar = ctk.CTkFrame(parent, fg_color="transparent")
        top_bar.pack(fill="x", padx=16, pady=(12, 4))
        heading(top_bar, "🔄 Top Processes", size=16).pack(side="left")

        self.sort_var = ctk.StringVar(value="memory")
        sort_menu = ctk.CTkSegmentedButton(
            top_bar, values=["memory", "cpu"],
            variable=self.sort_var,
            font=ctk.CTkFont(size=11),
            fg_color=COLORS["bg_input"],
            selected_color=COLORS["accent_cyan"],
            selected_hover_color=COLORS["accent_purple"],
            unselected_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
        )
        sort_menu.pack(side="right")

        # Headers
        header_frame = ctk.CTkFrame(parent, fg_color="transparent")
        header_frame.pack(fill="x", padx=16, pady=(8, 2))
        headers = [("Process", 200), ("PID", 60), ("CPU %", 60), ("RAM (MB)", 80)]
        for text, width in headers:
            styled_label(header_frame, text, size=10, bold=True, color=COLORS["text_secondary"]).pack(side="left", padx=4)
            ctk.CTkFrame(header_frame, width=width - 60, fg_color="transparent").pack(side="left")

        self.proc_textbox = styled_textbox(parent, height=200)
        self.proc_textbox.pack(fill="both", expand=True, padx=16, pady=(4, 12))
        self.proc_textbox.configure(state="disabled")

    def _build_chat(self, parent):
        heading(parent, "🤖 Ask ROSE", size=16).pack(pady=(12, 4), padx=16, anchor="w")
        styled_label(parent, "Ask about system performance, resource usage, or optimization tips", size=10, color=COLORS["text_secondary"]).pack(padx=16, anchor="w")

        self.chat_display = styled_textbox(parent, height=120)
        self.chat_display.pack(fill="both", expand=True, padx=16, pady=(8, 8))
        self.chat_display.configure(state="disabled")

        input_frame = ctk.CTkFrame(parent, fg_color="transparent")
        input_frame.pack(fill="x", padx=16, pady=(0, 12))
        input_frame.columnconfigure(0, weight=1)

        self.chat_input = styled_entry(input_frame, placeholder="Ask about your system...")
        self.chat_input.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.chat_input.bind("<Return>", lambda e: self._send_chat())

        styled_button(input_frame, text="Send", command=self._send_chat, width=80).grid(row=0, column=1)

    def _send_chat(self):
        query = self.chat_input.get().strip()
        if not query:
            return
        self.chat_input.delete(0, "end")
        self._append_chat(f"You: {query}\n", COLORS["accent_cyan"])

        # Gather system context
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        context = (
            f"System Status: CPU={cpu}%, RAM={ram.percent}% ({ram.used // (1024**3)}GB/{ram.total // (1024**3)}GB), "
            f"Disk={disk.percent}% used. "
            f"Top processes by memory: "
        )
        try:
            procs = sorted(psutil.process_iter(['name', 'memory_percent', 'cpu_percent']),
                           key=lambda p: p.info.get('memory_percent', 0) or 0, reverse=True)[:5]
            for p in procs:
                context += f"{p.info['name']}({p.info.get('memory_percent', 0):.1f}% RAM), "
        except Exception:
            pass

        prompt = f"{context}\n\nUser question: {query}\n\nProvide a helpful, concise answer about system performance."

        def do_query():
            response = ask_gemini(prompt, app_name="sentri",
                                  system_instruction="You are SENTRI, an AI system monitor assistant. Be concise and actionable.")
            self.root.after(0, lambda: self._append_chat(f"ROSE: {response}\n\n", COLORS["accent_green"]))

        threading.Thread(target=do_query, daemon=True).start()

    def _append_chat(self, text, color=None):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", text)
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def _start_monitoring(self):
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

    def _monitor_loop(self):
        psutil.net_io_counters()  # initialize counters
        while self.running:
            try:
                cpu = psutil.cpu_percent(interval=0.5)
                ram = psutil.virtual_memory()
                disk = psutil.disk_usage("/")
                net = psutil.net_io_counters()

                # Schedule UI updates
                self.root.after(0, self._update_gauges, cpu, ram, disk, net)
                self.root.after(0, self._update_info)
                self.root.after(0, self._update_processes)
            except Exception:
                pass
            time.sleep(1.5)

    def _update_gauges(self, cpu, ram, disk, net):
        try:
            self.gauges["cpu"]["bar"].set(cpu / 100)
            self.gauges["cpu"]["label"].configure(text=f"{cpu:.1f}%")

            self.gauges["ram"]["bar"].set(ram.percent / 100)
            self.gauges["ram"]["label"].configure(text=f"{ram.percent:.1f}%")

            self.gauges["disk"]["bar"].set(disk.percent / 100)
            self.gauges["disk"]["label"].configure(text=f"{disk.percent:.1f}%")

            net_mb = (net.bytes_sent + net.bytes_recv) / (1024 * 1024)
            net_display = min(net_mb / 10000, 1.0)  # normalize to 10GB scale
            self.gauges["net"]["bar"].set(net_display)
            self.gauges["net"]["label"].configure(text=f"↑{net.bytes_sent // (1024**2)}MB ↓{net.bytes_recv // (1024**2)}MB")
        except Exception:
            pass

    def _update_info(self):
        try:
            self.info_labels["cores"].configure(text=f"{psutil.cpu_count(logical=True)} logical")
            freq = psutil.cpu_freq()
            if freq:
                self.info_labels["freq"].configure(text=f"{freq.current:.0f} MHz")

            ram = psutil.virtual_memory()
            self.info_labels["ram_total"].configure(text=f"{ram.total // (1024**3)} GB")

            uptime_s = time.time() - psutil.boot_time()
            hours = int(uptime_s // 3600)
            mins = int((uptime_s % 3600) // 60)
            self.info_labels["uptime"].configure(text=f"{hours}h {mins}m")

            bat = psutil.sensors_battery()
            if bat:
                status = "⚡" if bat.power_plugged else "🔋"
                self.info_labels["battery"].configure(text=f"{status} {bat.percent}%")
            else:
                self.info_labels["battery"].configure(text="N/A (Desktop)")
        except Exception:
            pass

    def _update_processes(self):
        try:
            sort_key = self.sort_var.get()
            key_name = "memory_percent" if sort_key == "memory" else "cpu_percent"

            procs = []
            for p in psutil.process_iter(['name', 'pid', 'cpu_percent', 'memory_info', 'memory_percent']):
                try:
                    info = p.info
                    procs.append(info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            procs.sort(key=lambda x: x.get(key_name, 0) or 0, reverse=True)
            top = procs[:15]

            self.proc_textbox.configure(state="normal")
            self.proc_textbox.delete("1.0", "end")
            for p in top:
                name = (p.get("name", "?") or "?")[:25]
                pid = p.get("pid", "?")
                cpu_p = p.get("cpu_percent", 0) or 0
                mem_mb = (p.get("memory_info").rss if p.get("memory_info") else 0) / (1024 * 1024)
                line = f"  {name:<26} {pid:<8} {cpu_p:>6.1f}%  {mem_mb:>8.1f} MB\n"
                self.proc_textbox.insert("end", line)
            self.proc_textbox.configure(state="disabled")
        except Exception:
            pass

    def stop(self):
        self.running = False

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.running = False
        self.root.destroy()


def launch():
    app = SentriApp()
    app.run()


if __name__ == "__main__":
    launch()
