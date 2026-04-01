"""
ROSE Shared Theme — Dark Neon CustomTkinter Theme
"""

import customtkinter as ctk

# -----------------------------
# Color Palette (Dark Neon)
# -----------------------------
# The active COLORS dict will be set below
COLORS = {}

def apply_theme():
    """Apply the global ROSE dark-neon theme."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

def create_app_window(title: str, geometry: str = "1200x750") -> ctk.CTk:
    """Create a themed CustomTkinter root window."""
    apply_theme()
    root = ctk.CTk()
    root.title(title)
    root.geometry(geometry)
    root.configure(fg_color=COLORS.get("bg_dark", "#0B0E14"))
    root.minsize(900, 600)
    return root


def styled_frame(parent, **kwargs) -> ctk.CTkFrame:
    """Create a styled card-like frame."""
    defaults = {
        "fg_color": COLORS["bg_card"],
        "corner_radius": 16,
        "border_width": 1,
        "border_color": COLORS["border"],
    }
    defaults.update(kwargs)
    return ctk.CTkFrame(parent, **defaults)


def styled_label(parent, text: str, size: int = 14, bold: bool = False, color=None, **kwargs) -> ctk.CTkLabel:
    """Create a themed label."""
    weight = "bold" if bold else "normal"
    return ctk.CTkLabel(
        parent,
        text=text,
        font=ctk.CTkFont(family="Segoe UI", size=size, weight=weight),
        text_color=color or COLORS["text_primary"],
        **kwargs,
    )


def styled_button(parent, text: str, command=None, color=None, hover_color=None, **kwargs) -> ctk.CTkButton:
    """Create a themed neon button."""
    return ctk.CTkButton(
        parent,
        text=text,
        command=command,
        font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
        fg_color=color or COLORS["accent_cyan"],
        hover_color=hover_color or COLORS["accent_purple"],
        text_color=COLORS["bg_dark"],
        corner_radius=12,
        height=38,
        **kwargs,
    )


THEMES = {
    "Default (Neon Cyan)": {
        "bg_dark": "#0B0E14",
        "bg_panel": "#151A22",
        "bg_card": "#1E2532",
        "bg_input": "#1C212B",
        "accent_cyan": "#00F0FF",
        "accent_red": "#FF2A2A",
        "accent_green": "#39FF14",
        "accent_orange": "#FF8A00",
        "accent_purple": "#B026FF",
        "accent_yellow": "#FFD700",
        "text_primary": "#FFFFFF",
        "text_secondary": "#A0ABC0",
        "text_dim": "#5C6A82",
        "border": "#2D3748"
    },
    "Military Green": {
        "bg_dark": "#0a0c0a",
        "bg_panel": "#141814",
        "bg_card": "#1d231d",
        "bg_input": "#1a1f1a",
        "accent_cyan": "#39FF14",
        "accent_red": "#FF3333",
        "accent_green": "#00FF00",
        "accent_orange": "#FFAA00",
        "accent_purple": "#00FFCC",
        "accent_yellow": "#DDFF00",
        "text_primary": "#c8ffc8",
        "text_secondary": "#8bc38b",
        "text_dim": "#5a7a5a",
        "border": "#2b3b2b"
    },
    "Cyberpunk Purple": {
        "bg_dark": "#0d0414",
        "bg_panel": "#1b0a2a",
        "bg_card": "#2a1040",
        "bg_input": "#25003e",
        "accent_cyan": "#00ffff",
        "accent_red": "#ff003c",
        "accent_green": "#fcee0a",
        "accent_orange": "#ff71ce",
        "accent_purple": "#b967ff",
        "accent_yellow": "#fcee0a",
        "text_primary": "#ffffff",
        "text_secondary": "#d6aaff",
        "text_dim": "#8c5ca6",
        "border": "#4a1c73"
    }
}


def styled_entry(parent, placeholder: str = "", **kwargs) -> ctk.CTkEntry:
    """Create a themed text entry."""
    return ctk.CTkEntry(
        parent,
        placeholder_text=placeholder,
        font=ctk.CTkFont(family="Segoe UI", size=13),
        fg_color=COLORS["bg_input"],
        border_color=COLORS["border"],
        text_color=COLORS["text_primary"],
        corner_radius=10,
        height=38,
        **kwargs,
    )


def styled_textbox(parent, **kwargs) -> ctk.CTkTextbox:
    """Create a themed textbox for output / chat."""
    defaults = {
        "font": ctk.CTkFont(family="Consolas", size=12),
        "fg_color": COLORS["bg_input"],
        "text_color": COLORS["text_primary"],
        "border_color": COLORS["border"],
        "border_width": 1,
        "corner_radius": 12,
    }
    defaults.update(kwargs)
    return ctk.CTkTextbox(parent, **defaults)


def styled_progressbar(parent, color=None, **kwargs) -> ctk.CTkProgressBar:
    """Create a themed progress bar."""
    return ctk.CTkProgressBar(
        parent,
        progress_color=color or COLORS["accent_cyan"],
        fg_color=COLORS["bg_input"],
        corner_radius=8,
        height=14,
        **kwargs,
    )


def heading(parent, text: str, size: int = 22) -> ctk.CTkLabel:
    """Create a section heading."""
    return ctk.CTkLabel(
        parent,
        text=text,
        font=ctk.CTkFont(family="Segoe UI", size=size, weight="bold"),
        text_color=COLORS.get("accent_cyan", "#00F0FF"),
    )

CURRENT_THEME_NAME = "Default (Neon Cyan)"
COLORS.update(THEMES[CURRENT_THEME_NAME])

def set_theme(theme_name: str):
    global COLORS, CURRENT_THEME_NAME
    if theme_name in THEMES:
        CURRENT_THEME_NAME = theme_name
        COLORS.update(THEMES[theme_name])
