"""
MOVE — Mouse Operating Virtual Engine
Hand-gesture mouse control using MediaPipe and PyAutoGUI.
"""

import sys
# Optional mediapipe import – if unavailable we will run in degraded mode
try:
    import mediapipe as mp
    HAS_MEDIAPIPE = True
except ImportError:
    HAS_MEDIAPIPE = False
import os
import threading
import time
import math

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
import cv2
import numpy as np
from theme import create_app_window, styled_frame, styled_label, styled_button, heading, COLORS


class MoveApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("MOVE — Gesture Mouse Control", "900x700")

        self.running = True
        self.tracking_active = False
        self.cap = None
        self.camera_index = 1
        self.status_var = ctk.StringVar(value="Ready")

        # Smoothing
        self.smooth_x = 0
        self.smooth_y = 0
        self.alpha = 0.3  # EMA smoothing factor

        # Click state
        self.click_held = False
        self.last_click_time = 0

        self._build_ui()

    def _build_ui(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # Title
        left = styled_frame(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.pack_propagate(False)
        left.configure(width=220)

        heading(left, "🖐️ MOVE", size=24).pack(pady=(16, 4))
        styled_label(left, "Mouse Operating Virtual Engine", 
                     color=COLORS["text_secondary"], size=11).pack(pady=(0, 24))

        styled_label(left, "STATUS", size=10, bold=True, color=COLORS["text_dim"]).pack(anchor="w", padx=16)
        lbl = ctk.CTkLabel(left, textvariable=self.status_var, font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                           text_color=COLORS["accent_green"])
        lbl.pack(anchor="w", padx=16, pady=(0, 24))
        
        # Controls section
        heading(left, "CONTROLS", size=14).pack(anchor="w", padx=16, pady=(10, 8))
        
        self.cam_var = ctk.StringVar(value="Camera 0")
        cam_frame = ctk.CTkFrame(left, fg_color="transparent")
        cam_frame.pack(fill="x", padx=16, pady=4)
        
        self.cam_dropdown = ctk.CTkOptionMenu(cam_frame, variable=self.cam_var, values=["Camera 0"],
                                               command=self._on_camera_select, fg_color=COLORS["bg_input"], width=100)
        self.cam_dropdown.pack(side="left", fill="x", expand=True)
        
        next_cam_btn = styled_button(cam_frame, text="▶", command=self._switch_camera, width=30)
        next_cam_btn.pack(side="right", padx=2)
        
        refresh_btn = styled_button(cam_frame, text="🔄", command=self._populate_cameras, width=30)
        refresh_btn.pack(side="right", padx=(2, 0))
        
        self._populate_cameras()

        styled_button(left, text="⏹️ Stop Engine", command=self._on_close, 
                      color=COLORS["accent_red"]).pack(fill="x", padx=16, pady=4)

        # Camera feed
        feed_frame = styled_frame(main)
        feed_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 8))

        self.camera_label = ctk.CTkLabel(feed_frame, text="Camera Off — Click 'Start Tracking' to begin",
                                          font=ctk.CTkFont(size=14), text_color=COLORS["text_secondary"])
        self.camera_label.pack(fill="both", expand=True, padx=16, pady=16)

        # Controls + Status
        bottom = ctk.CTkFrame(main, fg_color="transparent")
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.columnconfigure(0, weight=1)

        ctrl_frame = styled_frame(bottom)
        ctrl_frame.grid(row=0, column=0, sticky="ew")

        ctrl_inner = ctk.CTkFrame(ctrl_frame, fg_color="transparent")
        ctrl_inner.pack(fill="x", padx=16, pady=12)

        self.start_btn = styled_button(ctrl_inner, text="▶ Start Tracking", command=self._toggle_tracking)
        # Disable start button if mediapipe missing
        if not HAS_MEDIAPIPE:
            self.start_btn.configure(state="disabled")
        self.start_btn.pack(side="left", padx=(0, 12))

        self.status_label = styled_label(ctrl_inner, "INACTIVE", size=13, bold=True, color=COLORS["text_dim"])
        self.status_label.pack(side="left", padx=12)

        # Sensitivity slider
        styled_label(ctrl_inner, "Sensitivity:", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=(20, 8))
        self.sensitivity_slider = ctk.CTkSlider(ctrl_inner, from_=0.1, to=1.0, number_of_steps=9,
                                                  fg_color=COLORS["bg_input"], progress_color=COLORS["accent_cyan"],
                                                  button_color=COLORS["accent_cyan"], width=120)
        self.sensitivity_slider.set(0.3)
        self.sensitivity_slider.pack(side="left")

        # Gesture guide
        guide = styled_label(ctrl_inner,
                              "👆 Move cursor  |  🤏 Pinch = Click  |  ✊ Hold = Drag  |  🤞 Mid+Thumb = Right Click",
                              size=10, color=COLORS["text_dim"])
        guide.pack(side="right", padx=8)

    def _toggle_tracking(self):
        if not self.tracking_active:
            self._start_tracking()
        else:
            self._stop_tracking()

    def _on_camera_select(self, cam_name):
        idx = int(cam_name.split()[-1])
        if self.camera_index != idx:
            self.camera_index = idx
            self.status_var.set(f"Switched to {cam_name}")
            if self.cap:
                self.cap.release()
                self.cap = None

    def _populate_cameras(self):
        def do_pop():
            cams = []
            for i in range(5):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    cams.append(f"Camera {i}")
                    cap.release()
                else:
                    break
            if cams:
                self.root.after(0, lambda: self.cam_dropdown.configure(values=cams))
        threading.Thread(target=do_pop, daemon=True).start()

    def _switch_camera(self):
        """Deprecated in favor of dropdown, but kept for compatibility."""
        self.camera_index = (self.camera_index + 1) % 5
        self.cam_var.set(f"Camera {self.camera_index}")
        self._on_camera_select(f"Camera {self.camera_index}")

    def _start_tracking(self):
        try:
            self.tracking_active = True
            self.start_btn.configure(text="⏹ Stop Tracking")
            self.status_label.configure(text="● TRACKING", text_color=COLORS["accent_green"])
            threading.Thread(target=self._tracking_loop, daemon=True).start()
        except Exception as e:
            self.status_label.configure(text=f"Error: {e}", text_color=COLORS["accent_red"])

    def _stop_tracking(self):
        self.tracking_active = False
        if self.cap:
            self.cap.release()
            self.cap = None
        self.start_btn.configure(text="▶ Start Tracking")
        self.status_label.configure(text="INACTIVE", text_color=COLORS["text_dim"])
        self.camera_label.configure(image=None, text="Camera Off")

    def _tracking_loop(self):
        if not HAS_MEDIAPIPE:
            # Show friendly message and abort tracking
            self.root.after(0, lambda: self.status_label.configure(
                text="mediapipe not installed – tracking disabled",
                text_color=COLORS["accent_red"]))
            return
        try:
            import mediapipe as mp
            # Robust import for mediapipe solutions on newer Python versions
            try:
                from mediapipe.python.solutions import hands as mp_hands
                from mediapipe.python.solutions import drawing_utils as mp_draw
            except (ImportError, AttributeError):
                import mediapipe.solutions.hands as mp_hands
                import mediapipe.solutions.drawing_utils as mp_draw
                
            import pyautogui

            pyautogui.FAILSAFE = False

            hands_engine = mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                min_detection_confidence=0.7,
                min_tracking_confidence=0.5,
            )

            screen_w, screen_h = pyautogui.size()

            while self.tracking_active and self.running:
                if self.cap is None or not self.cap.isOpened():
                    self.cap = cv2.VideoCapture(self.camera_index)
                
                ret, frame = self.cap.read()
                if not ret:
                    continue

                frame = cv2.flip(frame, 1)  # mirror
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = hands_engine.process(rgb)

                if results.multi_hand_landmarks:
                    hand = results.multi_hand_landmarks[0]
                    mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS,
                                           mp_draw.DrawingSpec(color=(0, 229, 255), thickness=2),
                                           mp_draw.DrawingSpec(color=(179, 136, 255), thickness=2))

                    landmarks = hand.landmark
                    h, w, _ = frame.shape

                    # Index finger tip for cursor position
                    idx_tip = landmarks[8]
                    target_x = idx_tip.x * screen_w
                    target_y = idx_tip.y * screen_h

                    # Exponential moving average smoothing
                    self.alpha = self.sensitivity_slider.get()
                    self.smooth_x = self.smooth_x + self.alpha * (target_x - self.smooth_x)
                    self.smooth_y = self.smooth_y + self.alpha * (target_y - self.smooth_y)

                    pyautogui.moveTo(int(self.smooth_x), int(self.smooth_y), _pause=False)

                    # Gesture detection
                    thumb_tip = landmarks[4]
                    index_tip = landmarks[8]
                    middle_tip = landmarks[12]

                    # Distance between thumb and index (pinch = click)
                    pinch_dist = math.sqrt(
                        (thumb_tip.x - index_tip.x) ** 2 +
                        (thumb_tip.y - index_tip.y) ** 2
                    )

                    # Distance between thumb and middle (right click)
                    right_dist = math.sqrt(
                        (thumb_tip.x - middle_tip.x) ** 2 +
                        (thumb_tip.y - middle_tip.y) ** 2
                    )

                    # Pinch → left click
                    if pinch_dist < 0.04:
                        if not self.click_held:
                            pyautogui.mouseDown(_pause=False)
                            self.click_held = True
                            self.last_click_time = time.time()
                            self.root.after(0, lambda: self.status_label.configure(
                                text="● CLICK", text_color=COLORS["accent_orange"]))
                    else:
                        if self.click_held:
                            pyautogui.mouseUp(_pause=False)
                            self.click_held = False
                            self.root.after(0, lambda: self.status_label.configure(
                                text="● TRACKING", text_color=COLORS["accent_green"]))

                    # Middle + thumb → right click
                    if right_dist < 0.04:
                        pyautogui.rightClick(_pause=False)
                        time.sleep(0.3)

                    # Draw indicators on frame
                    cv2.circle(frame, (int(idx_tip.x * w), int(idx_tip.y * h)), 10, (0, 229, 255), -1)

                # Display frame
                try:
                    from PIL import Image
                    display = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(display)
                    img = img.resize((640, 480), Image.LANCZOS)
                    photo = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
                    self.root.after(0, lambda p=photo: self.camera_label.configure(image=p, text=""))
                except Exception:
                    pass

                time.sleep(0.016)  # ~60 FPS

            hands_engine.close()
        except Exception as e:
            msg = str(e)
            self.root.after(0, lambda m=msg: self.status_label.configure(
                text=f"Error: {m}", text_color=COLORS["accent_red"]))

    def stop(self):
        self.running = False
        self.tracking_active = False
        if self.cap:
            self.cap.release()

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.stop()
        self.root.destroy()


def launch():
    app = MoveApp()
    app.run()


if __name__ == "__main__":
    launch()
