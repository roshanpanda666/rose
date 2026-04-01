"""
PULSE — Personalized Unified Live Stream Engine
News scraper and podcast-style feed with AI summaries.
"""

import sys
import os
import threading
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
import requests
import feedparser
from theme import create_app_window, styled_frame, styled_label, styled_button, styled_textbox, heading, COLORS
from ai_helper import ask_gemini


class PulseApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("PULSE — News Feed", "1100x750")

        self.running = True
        self.articles = []
        self.tts_engine = None
        self.is_reading = False
        self._build_ui()
        self._fetch_news()

    def _build_ui(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # Title bar
        title_frame = ctk.CTkFrame(main, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        heading(title_frame, "📡 PULSE", size=28).pack(side="left")
        styled_label(title_frame, "Personalized Unified Live Stream Engine", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=16)

        btn_frame = ctk.CTkFrame(title_frame, fg_color="transparent")
        btn_frame.pack(side="right")

        styled_button(btn_frame, text="🔄 Refresh", command=self._fetch_news, width=90).pack(side="left", padx=4)
        self.read_btn = styled_button(btn_frame, text="🎙️ Read to Me", command=self._toggle_reading,
                                       color=COLORS["accent_purple"], width=110)
        self.read_btn.pack(side="left", padx=4)
        styled_button(btn_frame, text="🤖 AI Summary", command=self._ai_summary,
                       color=COLORS["accent_green"], width=110).pack(side="left", padx=4)

        # Content
        content = ctk.CTkFrame(main, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=2)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        # News feed
        feed_frame = styled_frame(content)
        feed_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        heading(feed_frame, "📰 Latest Headlines", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.feed_scroll = ctk.CTkScrollableFrame(feed_frame, fg_color="transparent")
        self.feed_scroll.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        self.loading_label = styled_label(self.feed_scroll, "🔄 Loading news...", size=13, color=COLORS["text_secondary"])
        self.loading_label.pack(pady=40)

        # Summary panel
        summary_frame = styled_frame(content)
        summary_frame.grid(row=0, column=1, sticky="nsew")

        heading(summary_frame, "🤖 AI Summary", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.summary_display = styled_textbox(summary_frame)
        self.summary_display.pack(fill="both", expand=True, padx=16, pady=(4, 12))
        self.summary_display.configure(state="disabled")

        # Status
        self.status_label = styled_label(main, "", size=10, color=COLORS["text_dim"])
        self.status_label.grid(row=2, column=0, sticky="w", pady=(4, 0))

    def _fetch_news(self):
        self._set_status("Fetching latest news...")

        def do_fetch():
            articles = []

            # Google News RSS
            rss_feeds = [
                ("https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en", "Google News"),
                ("https://feeds.bbci.co.uk/news/rss.xml", "BBC"),
                ("https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml", "NYT"),
                ("https://www.reddit.com/r/worldnews/.json?limit=10", "Reddit"),
            ]

            for url, source in rss_feeds:
                try:
                    if "reddit" in url:
                        headers = {"User-Agent": "ROSE-PULSE/1.0"}
                        resp = requests.get(url, headers=headers, timeout=10)
                        data = resp.json()
                        for post in data.get("data", {}).get("children", [])[:10]:
                            pd = post.get("data", {})
                            articles.append({
                                "title": pd.get("title", ""),
                                "source": "Reddit r/worldnews",
                                "link": f"https://reddit.com{pd.get('permalink', '')}",
                                "published": datetime.fromtimestamp(pd.get("created_utc", 0)).strftime("%I:%M %p"),
                                "summary": pd.get("selftext", "")[:200] or "Click to read",
                            })
                    else:
                        feed = feedparser.parse(url)
                        for entry in feed.entries[:10]:
                            articles.append({
                                "title": entry.get("title", "No title"),
                                "source": source,
                                "link": entry.get("link", ""),
                                "published": entry.get("published", ""),
                                "summary": entry.get("summary", "")[:200],
                            })
                except Exception:
                    continue

            self.articles = articles
            self.root.after(0, lambda: self._display_articles(articles))

        threading.Thread(target=do_fetch, daemon=True).start()

    def _display_articles(self, articles):
        for widget in self.feed_scroll.winfo_children():
            widget.destroy()

        if not articles:
            styled_label(self.feed_scroll, "No articles found. Check internet connection.",
                          size=13, color=COLORS["text_secondary"]).pack(pady=40)
            return

        for i, article in enumerate(articles):
            card = ctk.CTkFrame(self.feed_scroll, fg_color=COLORS["bg_input"], corner_radius=12,
                                 border_width=1, border_color=COLORS["border"])
            card.pack(fill="x", padx=4, pady=4)

            # Source badge + time
            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=12, pady=(10, 2))

            badge_colors = {
                "Google News": COLORS["accent_cyan"],
                "BBC": COLORS["accent_red"],
                "NYT": COLORS["accent_green"],
                "Reddit r/worldnews": COLORS["accent_orange"],
            }
            badge_color = badge_colors.get(article["source"], COLORS["accent_purple"])

            styled_label(top, f"● {article['source']}", size=10, bold=True, color=badge_color).pack(side="left")
            styled_label(top, article.get("published", ""), size=9, color=COLORS["text_dim"]).pack(side="right")

            # Title
            title_btn = ctk.CTkButton(
                card, text=article["title"], anchor="w",
                fg_color="transparent", hover_color=COLORS["bg_card"],
                text_color=COLORS["text_primary"],
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                height=30, corner_radius=4,
                command=lambda url=article["link"]: self._open_link(url),
            )
            title_btn.pack(fill="x", padx=8, pady=2)

            # Summary snippet
            if article.get("summary"):
                import re
                clean = re.sub('<[^<]+?>', '', article["summary"])[:150]
                styled_label(card, clean, size=10, color=COLORS["text_secondary"]).pack(anchor="w", padx=12, pady=(0, 10))

        self._set_status(f"Loaded {len(articles)} articles")

    def _open_link(self, url):
        if url:
            import webbrowser
            webbrowser.open(url)

    def _toggle_reading(self):
        if self.is_reading:
            self.is_reading = False
            self.read_btn.configure(text="🎙️ Read to Me")
            return

        self.is_reading = True
        self.read_btn.configure(text="⏹ Stop Reading")

        def do_read():
            try:
                import pyttsx3
                engine = pyttsx3.init()
                engine.setProperty("rate", 160)

                for article in self.articles:
                    if not self.is_reading:
                        break
                    text = f"From {article['source']}: {article['title']}."
                    engine.say(text)
                    engine.runAndWait()
                    time.sleep(0.5)

                engine.stop()
            except Exception:
                pass
            self.is_reading = False
            self.root.after(0, lambda: self.read_btn.configure(text="🎙️ Read to Me"))

        threading.Thread(target=do_read, daemon=True).start()

    def _ai_summary(self):
        if not self.articles:
            return
        self._set_status("🤖 Generating AI summary...")

        def do_summary():
            headlines = "\n".join([f"- [{a['source']}] {a['title']}" for a in self.articles[:20]])
            prompt = (
                f"Here are today's top headlines:\n{headlines}\n\n"
                "Provide a brief, engaging podcast-style summary of the major themes and key stories. "
                "Be conversational, like a morning news briefing."
            )
            response = ask_gemini(prompt, app_name="pulse",
                                  system_instruction="You are PULSE, a news AI anchor. Be concise and engaging.")
            self.root.after(0, lambda: self._show_summary(response))

        threading.Thread(target=do_summary, daemon=True).start()

    def _show_summary(self, text):
        self.summary_display.configure(state="normal")
        self.summary_display.delete("1.0", "end")
        self.summary_display.insert("1.0", text)
        self.summary_display.configure(state="disabled")
        self._set_status("AI summary ready")

    def _set_status(self, text):
        self.status_label.configure(text=text)

    def stop(self):
        self.running = False
        self.is_reading = False

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.stop()
        self.root.destroy()


def launch():
    app = PulseApp()
    app.run()


if __name__ == "__main__":
    launch()
