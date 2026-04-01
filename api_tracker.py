"""
ROSE API Usage Tracker
Tracks every Gemini API call across all sub-apps.
"""

import json
import os
import threading
from datetime import datetime
from config import API_USAGE_FILE


class APITracker:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._usage_file = API_USAGE_FILE
        self._data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self._usage_file):
            try:
                with open(self._usage_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {"calls": [], "total_calls": 0, "total_tokens": 0}

    def _save(self):
        with self._lock:
            with open(self._usage_file, "w") as f:
                json.dump(self._data, f, indent=2, default=str)

    def track(self, app_name: str, prompt_tokens: int = 0, completion_tokens: int = 0, model: str = ""):
        """Record an API call."""
        total = prompt_tokens + completion_tokens
        entry = {
            "timestamp": datetime.now().isoformat(),
            "app": app_name,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total,
            "model": model,
        }
        with self._lock:
            self._data["calls"].append(entry)
            self._data["total_calls"] += 1
            self._data["total_tokens"] += total
        self._save()

    def get_summary(self) -> dict:
        """Get usage summary grouped by app."""
        summary = {
            "total_calls": self._data["total_calls"],
            "total_tokens": self._data["total_tokens"],
            "by_app": {},
        }
        for call in self._data["calls"]:
            app = call.get("app", "unknown")
            if app not in summary["by_app"]:
                summary["by_app"][app] = {"calls": 0, "tokens": 0}
            summary["by_app"][app]["calls"] += 1
            summary["by_app"][app]["tokens"] += call.get("total_tokens", 0)
        return summary

    def get_recent(self, n: int = 20) -> list:
        """Get the N most recent API calls."""
        return self._data["calls"][-n:]

    def reset(self):
        """Reset all tracking data."""
        with self._lock:
            self._data = {"calls": [], "total_calls": 0, "total_tokens": 0}
        self._save()
