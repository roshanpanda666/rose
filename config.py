"""
ROSE - Responsive Omnidirectional Smart Entity
Central Configuration
"""

import os

# ── Gemini API ──────────────────────────────────────────────
GEMINI_API_KEY = "AIzaSyCU2ltxvif9n0ICSzIufxlhOgAePPsc5yU"
GEMINI_MODEL = "gemini-2.0-flash"

# ── Paths ───────────────────────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")
D_DRIVE_PATH = "D:\\"
SPARK_PATH = r"c:\Users\roshan\.vscode\the projects\SPARK"
API_USAGE_FILE = os.path.join(PROJECT_ROOT, "api_usage.json")

# ── App Registry ────────────────────────────────────────────
APP_NAMES = {
    "sentri": "SENTRI — System Monitor",
    "sadiasc": "SADIASC — Surveillance",
    "move": "MOVE — Gesture Control",
    "nexus": "NEXUS — File Explorer",
    "pulse": "PULSE — News Feed",
    "pilot": "PILOT — PC Automation",
    "atmos": "ATMOS — Weather Dashboard",
    "spark": "SPARK — Smart Switch",
    "rose": "ROSE — Master Controller",
}

# ── Theme Colors ────────────────────────────────────────────
COLORS = {
    "bg_dark": "#0a0a0f",
    "bg_card": "#12121a",
    "bg_input": "#1a1a2e",
    "accent_cyan": "#00e5ff",
    "accent_purple": "#b388ff",
    "accent_green": "#00e676",
    "accent_red": "#ff1744",
    "accent_orange": "#ff9100",
    "accent_yellow": "#ffea00",
    "text_primary": "#e0e0e0",
    "text_secondary": "#9e9e9e",
    "text_dim": "#616161",
    "border": "#2a2a3a",
    "glow_cyan": "#00e5ff",
}

# ── Audio ───────────────────────────────────────────────────
IRON_MAN_AUDIO = os.path.join(ASSETS_DIR, "iron_man.mp3")
ALARM_FREQ = 2500  # Hz for winsound beep
ALARM_DURATION = 500  # ms

# ── Clap Detection ──────────────────────────────────────────
CLAP_THRESHOLD = 0.6  # amplitude threshold
CLAP_INTERVAL = 0.5  # max seconds between two claps
SAMPLE_RATE = 44100
