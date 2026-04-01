"""
ROSE Visualizer — Animated circle that reacts to voice.
Idle: flat horizontal line with subtle pulse
Active: expanding/contracting circle that reacts to mic amplitude
"""

import math
import time
import threading
import random

try:
    import sounddevice as sd
    import numpy as np
except ImportError:
    sd = None
    np = None


class RoseVisualizer:
    def __init__(self, canvas, colors):
        self.canvas = canvas
        self.colors = colors
        self.is_active = False
        self.amplitude = 0.0
        self.target_amplitude = 0.0
        self.phase = 0.0
        self.particles = []
        self._running = True
        self._animation_id = None

        # Circle params
        self.center_x = 0
        self.center_y = 0
        self.base_radius = 80
        self.line_y = 0

        # Transition
        self.morph_progress = 0.0  # 0 = flat line, 1 = full circle

        self._start_animation()
        self._start_audio_monitor()

    def _start_audio_monitor(self):
        """Monitor mic amplitude in background."""
        def monitor():
            while self._running:
                if self.is_active and sd is not None:
                    try:
                        data = sd.rec(1024, samplerate=44100, channels=1, dtype='float32', blocking=True)
                        self.target_amplitude = float(np.abs(data).max())
                    except Exception:
                        self.target_amplitude = 0.0
                else:
                    self.target_amplitude = 0.0
                time.sleep(0.05)

        threading.Thread(target=monitor, daemon=True).start()

    def activate(self):
        """Transition from flat line to circle."""
        self.is_active = True

    def deactivate(self):
        """Transition from circle to flat line."""
        self.is_active = False

    def _start_animation(self):
        self._animate()

    def _animate(self):
        if not self._running:
            return

        try:
            w = self.canvas.winfo_width()
            h = self.canvas.winfo_height()
            if w < 10 or h < 10:
                self._animation_id = self.canvas.after(50, self._animate)
                return

            self.center_x = w // 2
            self.center_y = h // 2
            self.line_y = h // 2

            self.canvas.delete("all")

            # Smooth amplitude
            self.amplitude += (self.target_amplitude - self.amplitude) * 0.15
            self.phase += 0.05

            # Morph progress
            target_morph = 1.0 if self.is_active else 0.0
            self.morph_progress += (target_morph - self.morph_progress) * 0.04

            if self.morph_progress < 0.1:
                self._draw_flat_line(w, h)
            elif self.morph_progress > 0.9:
                self._draw_circle(w, h)
            else:
                self._draw_morphing(w, h)

            # Draw particles
            self._update_particles(w, h)

        except Exception:
            pass

        self._animation_id = self.canvas.after(16, self._animate)  # ~60 FPS

    def _draw_flat_line(self, w, h):
        """Draw idle flat line with subtle wave."""
        cx, cy = w // 2, h // 2
        points = []
        num_points = 100

        for i in range(num_points):
            x = (i / num_points) * w * 0.6 + w * 0.2
            wave = math.sin(self.phase * 2 + i * 0.1) * 3
            pulse = math.sin(self.phase * 0.5) * 2
            y = cy + wave + pulse
            points.extend([x, y])

        if len(points) >= 4:
            self.canvas.create_line(points, fill=self.colors["accent_cyan"], width=2, smooth=True)

        # Glow dots
        for i in range(0, num_points, 10):
            x = (i / num_points) * w * 0.6 + w * 0.2
            wave = math.sin(self.phase * 2 + i * 0.1) * 3
            y = cy + wave
            glow_size = 2 + math.sin(self.phase + i * 0.5) * 1
            self.canvas.create_oval(x - glow_size, y - glow_size, x + glow_size, y + glow_size,
                                     fill=self.colors["accent_cyan"], outline="")

    def _draw_circle(self, w, h):
        """Draw active voice-reactive 3D blob."""
        cx, cy = w // 2, h // 2
        base_radius = 60 + (self.intensity * 80) if hasattr(self, 'intensity') else self.base_radius + (self.amplitude * 100)
        
        # 3D Depth effect: Draw 3 overlapping blob layers with different phases and colors
        layers = [
            {"color": self.colors.get("accent_purple", "#B026FF"), "offset": 10, "speed": 1.5, "wobble": 3},
            {"color": self.colors.get("accent_blue", "#00F0FF"), "offset": 5, "speed": 1.0, "wobble": 4},
            {"color": self.colors.get("accent_cyan", "#00F0FF"), "offset": 0, "speed": 0.5, "wobble": 5}
        ]
        
        self.canvas.delete("blob")
        
        for layer in layers:
            points = []
            layer_radius = base_radius + layer["offset"] + (self.amplitude * 20)
            
            # Create a wobbly amoeba shape
            for i in range(0, 360, 10):
                angle = math.radians(i)
                phase = self.phase * layer["speed"]
                noise = math.sin(angle * layer["wobble"] + phase) * 15 * (0.5 + self.amplitude)
                noise += math.cos(angle * (layer["wobble"] - 1) - phase) * 10 * (0.5 + self.amplitude)
                
                r = layer_radius + noise
                x = cx + math.cos(angle) * r
                y = cy + math.sin(angle) * r
                points.extend([x, y])
            
            self.canvas.create_polygon(points, smooth=True, fill=layer["color"], 
                                     outline=layer["color"], tags=("blob", "visualizer"))

        self.canvas.create_text(
            cx, cy, text="ROSE",
            font=("Segoe UI", 16, "bold"),
            fill=self.colors["bg_dark"],
            tags="visualizer"
        )

    def _draw_morphing(self, w, h):
        """Draw intermediate morph between line and circle."""
        cx, cy = w // 2, h // 2
        progress = self.morph_progress
        points = []
        num_points = 80

        for i in range(num_points + 1):
            t = i / num_points

            # Line position
            line_x = t * w * 0.6 + w * 0.2
            line_y = cy + math.sin(self.phase * 2 + t * 10) * 3

            # Circle position
            angle = t * 2 * math.pi
            circle_x = cx + math.cos(angle) * self.base_radius
            circle_y = cy + math.sin(angle) * self.base_radius

            # Interpolate
            x = line_x + (circle_x - line_x) * progress
            y = line_y + (circle_y - line_y) * progress
            points.extend([x, y])

        if len(points) >= 4:
            self.canvas.create_line(points, fill=self.colors["accent_cyan"], width=2, smooth=True)

    def _update_particles(self, w, h):
        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= 0.02

            if p["life"] > 0:
                alpha_hex = hex(int(p["life"] * 255))[2:].zfill(2)
                size = p["size"] * p["life"]
                self.canvas.create_oval(
                    p["x"] - size, p["y"] - size,
                    p["x"] + size, p["y"] + size,
                    fill=self.colors["accent_cyan"], outline=""
                )
                alive.append(p)

        self.particles = alive[-50:]  # cap particles

    def stop(self):
        self._running = False
        if self._animation_id:
            try:
                self.canvas.after_cancel(self._animation_id)
            except Exception:
                pass
