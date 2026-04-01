"""
SADIASC — Smart Anomaly Detection Intelligence and Surveillance Cam
Security surveillance with YOLO object detection and AI-powered alerts.
"""

import sys
import os
import threading
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
from PIL import Image, ImageTk
import cv2
import numpy as np
from theme import create_app_window, styled_frame, styled_label, styled_button, styled_textbox, heading, COLORS
from ai_helper import ask_gemini


class SadiascApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("SADIASC — Surveillance System", "1300x800")

        self.running = True
        self.camera_active = False
        self.alarm_active = False
        self.yolo_model = None
        self.cap = None
        self.detection_log = []
        self._build_ui()

    def _build_ui(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(1, weight=1)

        # Title
        title_frame = ctk.CTkFrame(main, fg_color="transparent")
        title_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        heading(title_frame, "🔒 SADIASC", size=28).pack(side="left")
        styled_label(title_frame, "Smart Anomaly Detection Intelligence & Surveillance Cam", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=16)

        # Left: Camera feed
        left = styled_frame(main)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self._build_camera_panel(left)

        # Right: Controls + Log
        right = ctk.CTkFrame(main, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.rowconfigure(1, weight=1)
        right.rowconfigure(2, weight=1)
        right.columnconfigure(0, weight=1)

        ctrl = styled_frame(right)
        ctrl.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._build_controls(ctrl)

        log_frame = styled_frame(right)
        log_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        self._build_log(log_frame)

        ai_frame = styled_frame(right)
        ai_frame.grid(row=2, column=0, sticky="nsew")
        self._build_ai_panel(ai_frame)

    def _build_camera_panel(self, parent):
        heading(parent, "📹 Live Feed", size=16).pack(pady=(16, 8), padx=16, anchor="w")

        self.camera_label = ctk.CTkLabel(parent, text="Camera Off\n\nClick 'Activate' to start surveillance",
                                          font=ctk.CTkFont(size=14), text_color=COLORS["text_secondary"])
        self.camera_label.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.status_label = styled_label(parent, "● INACTIVE", size=13, bold=True, color=COLORS["text_dim"])
        self.status_label.pack(pady=(0, 12))

    def _build_controls(self, parent):
        heading(parent, "⚙️ Controls", size=16).pack(pady=(12, 8), padx=16, anchor="w")

        btn_frame = ctk.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=16, pady=(0, 12))

        self.activate_btn = styled_button(btn_frame, text="▶ Activate", command=self._toggle_camera)
        self.activate_btn.pack(side="left", padx=(0, 8))

        self.alarm_btn = styled_button(btn_frame, text="🔔 Alarm Off", command=self._toggle_alarm,
                                        color=COLORS["accent_red"], hover_color="#ff4444")
        self.alarm_btn.pack(side="left", padx=(0, 8))

        styled_button(btn_frame, text="🗑 Clear Log", command=self._clear_log,
                       color=COLORS["bg_input"], hover_color=COLORS["border"]).pack(side="left")

    def _build_log(self, parent):
        heading(parent, "📋 Detection Log", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.log_textbox = styled_textbox(parent, height=150)
        self.log_textbox.pack(fill="both", expand=True, padx=16, pady=(4, 12))
        self.log_textbox.configure(state="disabled")

    def _build_ai_panel(self, parent):
        heading(parent, "🤖 AI Analysis", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.ai_display = styled_textbox(parent, height=100)
        self.ai_display.pack(fill="both", expand=True, padx=16, pady=(4, 12))
        self.ai_display.configure(state="disabled")

    def _toggle_camera(self):
        if not self.camera_active:
            self._start_camera()
        else:
            self._stop_camera()

    def _start_camera(self):
        try:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                self._log_event("ERROR: No camera detected!")
                return

            self.camera_active = True
            self.activate_btn.configure(text="⏹ Deactivate")
            self.status_label.configure(text="● ACTIVE — Monitoring", text_color=COLORS["accent_green"])
            self._log_event("Surveillance activated")

            # Load YOLO model
            self._load_yolo()

            # Start camera thread
            threading.Thread(target=self._camera_loop, daemon=True).start()
        except Exception as e:
            self._log_event(f"ERROR: {str(e)}")

    def _stop_camera(self):
        self.camera_active = False
        if self.cap:
            self.cap.release()
        self.activate_btn.configure(text="▶ Activate")
        self.status_label.configure(text="● INACTIVE", text_color=COLORS["text_dim"])
        self.camera_label.configure(image=None, text="Camera Off")
        self._log_event("Surveillance deactivated")

    def _load_yolo(self):
        if self.yolo_model is None:
            try:
                from ultralytics import YOLO
                self.yolo_model = YOLO("yolov8n.pt")
                self._log_event("YOLO model loaded successfully")
            except Exception as e:
                self._log_event(f"YOLO load failed: {e}. Using basic detection.")

    def _camera_loop(self):
        frame_count = 0
        while self.camera_active and self.running:
            ret, frame = self.cap.read()
            if not ret:
                continue

            display_frame = frame.copy()
            detections = []

            # Run YOLO every 3 frames for performance
            if self.yolo_model and frame_count % 3 == 0:
                try:
                    results = self.yolo_model(frame, verbose=False, conf=0.5)
                    for r in results:
                        for box in r.boxes:
                            cls_id = int(box.cls[0])
                            conf = float(box.conf[0])
                            label = self.yolo_model.names[cls_id]
                            x1, y1, x2, y2 = map(int, box.xyxy[0])

                            # Draw bounding box
                            color_bgr = (0, 229, 255) if label == "person" else (0, 230, 118)
                            cv2.rectangle(display_frame, (x1, y1), (x2, y2), color_bgr, 2)
                            cv2.putText(display_frame, f"{label} {conf:.1%}", (x1, y1 - 10),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_bgr, 2)

                            detections.append(label)

                            if label == "person":
                                self._on_person_detected(conf)
                except Exception:
                    pass

            # Convert to CTk image
            try:
                rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb)
                img = img.resize((640, 480), Image.LANCZOS)
                photo = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
                self.root.after(0, lambda p=photo: self.camera_label.configure(image=p, text=""))
            except Exception:
                pass

            frame_count += 1
            time.sleep(0.033)  # ~30 FPS

    def _on_person_detected(self, confidence):
        now = datetime.now().strftime("%H:%M:%S")
        self.root.after(0, lambda: self._log_event(f"⚠️ PERSON DETECTED ({confidence:.0%}) at {now}"))
        self.root.after(0, lambda: self.status_label.configure(text="🚨 ALERT — Person Detected!", text_color=COLORS["accent_red"]))

        # Trigger alarm
        if self.alarm_active:
            threading.Thread(target=self._play_alarm, daemon=True).start()

        # AI analysis (throttled)
        if not hasattr(self, "_last_ai_time") or time.time() - self._last_ai_time > 10:
            self._last_ai_time = time.time()
            threading.Thread(target=self._ai_analyze, daemon=True).start()

    def _ai_analyze(self):
        prompt = (
            f"A security camera detected a person at {datetime.now().strftime('%I:%M %p')}. "
            "Provide a brief security alert summary and recommendation in 2-3 sentences."
        )
        response = ask_gemini(prompt, app_name="sadiasc",
                              system_instruction="You are SADIASC, a security AI. Be concise, alert-style.")
        self.root.after(0, lambda: self._update_ai(response))

    def _update_ai(self, text):
        self.ai_display.configure(state="normal")
        self.ai_display.delete("1.0", "end")
        self.ai_display.insert("1.0", text)
        self.ai_display.configure(state="disabled")

    def _play_alarm(self):
        try:
            import winsound
            for _ in range(3):
                winsound.Beep(2500, 300)
                time.sleep(0.1)
        except Exception:
            pass

    def _toggle_alarm(self):
        self.alarm_active = not self.alarm_active
        if self.alarm_active:
            self.alarm_btn.configure(text="🔔 Alarm On", fg_color=COLORS["accent_green"])
            self._log_event("Alarm system enabled")
        else:
            self.alarm_btn.configure(text="🔔 Alarm Off", fg_color=COLORS["accent_red"])
            self._log_event("Alarm system disabled")

    def _log_event(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", f"[{timestamp}] {text}\n")
        self.log_textbox.configure(state="disabled")
        self.log_textbox.see("end")

    def _clear_log(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.stop()
        self.root.destroy()


def launch():
    app = SadiascApp()
    app.run()


if __name__ == "__main__":
    launch()
