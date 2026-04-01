"""
ATMOS — Atmospheric Tracking and Meteorological Observation System
Weather, temperature, and air quality dashboard using Open-Meteo API.
"""

import sys
import os
import threading
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import customtkinter as ctk
import requests
from theme import create_app_window, styled_frame, styled_label, styled_button, styled_textbox, styled_progressbar, heading, COLORS
from ai_helper import ask_gemini


class AtmosApp:
    def __init__(self, root=None, embedded=False):
        self.embedded = embedded
        if root:
            self.root = root
        else:
            self.root = create_app_window("ATMOS — Weather Dashboard", "1100x750")

        self.running = True
        self.weather_data = None
        self.location = {"city": "Unknown", "lat": 0, "lon": 0}
        self._build_ui()
        self._detect_location_and_fetch()

    def _build_ui(self):
        main = ctk.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=16)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        # Title
        title_frame = ctk.CTkFrame(main, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        heading(title_frame, "🌤️ ATMOS", size=28).pack(side="left")
        styled_label(title_frame, "Atmospheric Tracking & Meteorological Observation", size=11, color=COLORS["text_secondary"]).pack(side="left", padx=16)

        self.location_label = styled_label(title_frame, "📍 Detecting location...", size=12, color=COLORS["accent_cyan"])
        self.location_label.pack(side="right", padx=16)

        styled_button(title_frame, text="🔄 Refresh", command=self._detect_location_and_fetch, width=80).pack(side="right")

        # Main content
        content = ctk.CTkFrame(main, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)
        content.rowconfigure(1, weight=1)

        # Current weather card (top left)
        self.current_frame = styled_frame(content)
        self.current_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))
        self._build_current_weather(self.current_frame)

        # Air quality card (top right)
        self.aq_frame = styled_frame(content)
        self.aq_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 8))
        self._build_air_quality(self.aq_frame)

        # 7-day forecast (bottom left)
        self.forecast_frame = styled_frame(content)
        self.forecast_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(8, 0))
        self._build_forecast(self.forecast_frame)

        # Details + AI (bottom right)
        detail_frame = styled_frame(content)
        detail_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(8, 0))
        self._build_details(detail_frame)

    def _build_current_weather(self, parent):
        heading(parent, "🌡️ Current Weather", size=18).pack(pady=(16, 4), padx=16, anchor="w")

        self.temp_label = styled_label(parent, "--°C", size=56, bold=True, color=COLORS["accent_cyan"])
        self.temp_label.pack(pady=(8, 0))

        self.condition_label = styled_label(parent, "Loading...", size=18, color=COLORS["text_primary"])
        self.condition_label.pack(pady=(4, 8))

        self.feels_label = styled_label(parent, "Feels like --°C", size=13, color=COLORS["text_secondary"])
        self.feels_label.pack()

        # Wind and humidity row
        info_row = ctk.CTkFrame(parent, fg_color="transparent")
        info_row.pack(fill="x", padx=24, pady=(16, 12))

        self.weather_info = {}
        info_items = [("💨 Wind", "wind"), ("💧 Humidity", "humidity"), ("🌧️ Rain", "rain")]
        for label, key in info_items:
            col = ctk.CTkFrame(info_row, fg_color="transparent")
            col.pack(side="left", expand=True)
            styled_label(col, label, size=10, color=COLORS["text_dim"]).pack()
            val = styled_label(col, "--", size=14, bold=True)
            val.pack()
            self.weather_info[key] = val

    def _build_air_quality(self, parent):
        heading(parent, "🌬️ Air Quality", size=18).pack(pady=(16, 4), padx=16, anchor="w")

        self.aqi_label = styled_label(parent, "AQI: --", size=36, bold=True, color=COLORS["accent_green"])
        self.aqi_label.pack(pady=(12, 4))

        self.aqi_status = styled_label(parent, "Loading...", size=16, color=COLORS["text_secondary"])
        self.aqi_status.pack(pady=(0, 12))

        self.aqi_bar = styled_progressbar(parent, color=COLORS["accent_green"])
        self.aqi_bar.pack(fill="x", padx=24, pady=(0, 12))
        self.aqi_bar.set(0)

        # Pollutant details
        self.pollutant_labels = {}
        pollutants = [("PM₂.₅", "pm2_5"), ("PM₁₀", "pm10"), ("O₃", "ozone"), ("NO₂", "no2"), ("UV Index", "uv")]
        for label, key in pollutants:
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=24, pady=2)
            styled_label(row, label, size=11, color=COLORS["text_secondary"]).pack(side="left")
            val = styled_label(row, "--", size=11, bold=True)
            val.pack(side="right")
            self.pollutant_labels[key] = val

    def _build_forecast(self, parent):
        heading(parent, "📅 7-Day Forecast", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.forecast_scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent", orientation="horizontal", height=160)
        self.forecast_scroll.pack(fill="both", expand=True, padx=8, pady=(4, 12))

        self.forecast_loading = styled_label(self.forecast_scroll, "Loading forecast...", size=12, color=COLORS["text_secondary"])
        self.forecast_loading.pack(pady=40)

    def _build_details(self, parent):
        heading(parent, "📊 Details", size=16).pack(pady=(12, 4), padx=16, anchor="w")

        self.detail_labels = {}
        details = [
            ("Sunrise", "sunrise"), ("Sunset", "sunset"),
            ("Pressure", "pressure"), ("Visibility", "visibility"),
            ("Dew Point", "dewpoint"), ("Cloud Cover", "cloud"),
        ]
        for label, key in details:
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=3)
            styled_label(row, label, size=11, color=COLORS["text_secondary"]).pack(side="left")
            val = styled_label(row, "--", size=11, bold=True)
            val.pack(side="right")
            self.detail_labels[key] = val

        # AI insight
        heading(parent, "🤖 AI Insight", size=14).pack(pady=(12, 4), padx=16, anchor="w")
        self.ai_text = styled_textbox(parent, height=80)
        self.ai_text.pack(fill="both", expand=True, padx=16, pady=(2, 12))
        self.ai_text.configure(state="disabled")

    def _detect_location_and_fetch(self):
        def do_detect():
            try:
                resp = requests.get("https://ipinfo.io/json", timeout=5)
                data = resp.json()
                city = data.get("city", "Unknown")
                loc = data.get("loc", "0,0").split(",")
                lat, lon = float(loc[0]), float(loc[1])
                self.location = {"city": city, "lat": lat, "lon": lon}
                self.root.after(0, lambda: self.location_label.configure(text=f"📍 {city}"))
            except Exception:
                self.location = {"city": "Delhi", "lat": 28.6139, "lon": 77.2090}
                self.root.after(0, lambda: self.location_label.configure(text="📍 Delhi (fallback)"))

            self._fetch_weather()

        threading.Thread(target=do_detect, daemon=True).start()

    def _fetch_weather(self):
        lat, lon = self.location["lat"], self.location["lon"]

        def do_fetch():
            try:
                # Current weather
                weather_url = (
                    f"https://api.open-meteo.com/v1/forecast?"
                    f"latitude={lat}&longitude={lon}"
                    f"&current=temperature_2m,relative_humidity_2m,apparent_temperature,"
                    f"rain,wind_speed_10m,weather_code,cloud_cover,pressure_msl,surface_pressure"
                    f"&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,"
                    f"uv_index_max,rain_sum"
                    f"&timezone=auto"
                )
                resp = requests.get(weather_url, timeout=10)
                weather = resp.json()

                # Air quality
                aq_url = (
                    f"https://air-quality-api.open-meteo.com/v1/air-quality?"
                    f"latitude={lat}&longitude={lon}"
                    f"&current=pm2_5,pm10,ozone,nitrogen_dioxide,european_aqi"
                )
                aq_resp = requests.get(aq_url, timeout=10)
                aq_data = aq_resp.json()

                self.root.after(0, lambda: self._update_display(weather, aq_data))
            except Exception as e:
                self.root.after(0, lambda: self.condition_label.configure(text=f"Error: {e}"))

        threading.Thread(target=do_fetch, daemon=True).start()

    def _update_display(self, weather, aq_data):
        current = weather.get("current", {})
        daily = weather.get("daily", {})

        # Current weather
        temp = current.get("temperature_2m", 0)
        feels = current.get("apparent_temperature", 0)
        humidity = current.get("relative_humidity_2m", 0)
        wind = current.get("wind_speed_10m", 0)
        rain = current.get("rain", 0)
        code = current.get("weather_code", 0)

        self.temp_label.configure(text=f"{temp:.0f}°C")
        self.feels_label.configure(text=f"Feels like {feels:.0f}°C")
        self.condition_label.configure(text=self._weather_description(code))
        self.weather_info["wind"].configure(text=f"{wind:.0f} km/h")
        self.weather_info["humidity"].configure(text=f"{humidity}%")
        self.weather_info["rain"].configure(text=f"{rain:.1f} mm")

        # Color temp based on value
        if temp > 35:
            self.temp_label.configure(text_color=COLORS["accent_red"])
        elif temp > 25:
            self.temp_label.configure(text_color=COLORS["accent_orange"])
        elif temp > 15:
            self.temp_label.configure(text_color=COLORS["accent_yellow"])
        else:
            self.temp_label.configure(text_color=COLORS["accent_cyan"])

        # Air quality
        aq_current = aq_data.get("current", {})
        aqi = aq_current.get("european_aqi", 0)
        pm25 = aq_current.get("pm2_5", 0)
        pm10 = aq_current.get("pm10", 0)
        ozone = aq_current.get("ozone", 0)
        no2 = aq_current.get("nitrogen_dioxide", 0)

        self.aqi_label.configure(text=f"AQI: {aqi}")
        self.aqi_bar.set(min(aqi / 300, 1.0))

        if aqi <= 50:
            self.aqi_status.configure(text="✅ Good", text_color=COLORS["accent_green"])
            self.aqi_bar.configure(progress_color=COLORS["accent_green"])
        elif aqi <= 100:
            self.aqi_status.configure(text="⚠️ Moderate", text_color=COLORS["accent_yellow"])
            self.aqi_bar.configure(progress_color=COLORS["accent_yellow"])
        elif aqi <= 150:
            self.aqi_status.configure(text="🟠 Unhealthy (Sensitive)", text_color=COLORS["accent_orange"])
            self.aqi_bar.configure(progress_color=COLORS["accent_orange"])
        else:
            self.aqi_status.configure(text="🔴 Unhealthy", text_color=COLORS["accent_red"])
            self.aqi_bar.configure(progress_color=COLORS["accent_red"])

        self.pollutant_labels["pm2_5"].configure(text=f"{pm25:.1f} µg/m³")
        self.pollutant_labels["pm10"].configure(text=f"{pm10:.1f} µg/m³")
        self.pollutant_labels["ozone"].configure(text=f"{ozone:.1f} µg/m³")
        self.pollutant_labels["no2"].configure(text=f"{no2:.1f} µg/m³")

        # UV index from daily
        uv_max = daily.get("uv_index_max", [0])[0] if daily.get("uv_index_max") else 0
        self.pollutant_labels["uv"].configure(text=f"{uv_max:.1f}")

        # Details
        pressure = current.get("pressure_msl", 0)
        cloud = current.get("cloud_cover", 0)
        self.detail_labels["pressure"].configure(text=f"{pressure:.0f} hPa")
        self.detail_labels["cloud"].configure(text=f"{cloud}%")
        self.detail_labels["dewpoint"].configure(text=f"~{temp - ((100 - humidity) / 5):.0f}°C")
        self.detail_labels["visibility"].configure(text="Good" if cloud < 70 else "Reduced")

        # Sunrise / Sunset
        if daily.get("sunrise"):
            try:
                sr = daily["sunrise"][0].split("T")[1]
                ss = daily["sunset"][0].split("T")[1]
                self.detail_labels["sunrise"].configure(text=sr)
                self.detail_labels["sunset"].configure(text=ss)
            except Exception:
                pass

        # 7-day forecast
        self._update_forecast(daily)

        # AI insight
        self._generate_ai_insight(temp, humidity, wind, aqi, code)

    def _update_forecast(self, daily):
        for widget in self.forecast_scroll.winfo_children():
            widget.destroy()

        dates = daily.get("time", [])
        max_temps = daily.get("temperature_2m_max", [])
        min_temps = daily.get("temperature_2m_min", [])
        codes = daily.get("weather_code", [])
        rains = daily.get("rain_sum", [])

        for i in range(min(7, len(dates))):
            card = ctk.CTkFrame(self.forecast_scroll, fg_color=COLORS["bg_input"],
                                 corner_radius=12, width=120, height=140)
            card.pack(side="left", padx=6, pady=4)
            card.pack_propagate(False)

            # Day name
            try:
                date_obj = datetime.strptime(dates[i], "%Y-%m-%d")
                day_name = date_obj.strftime("%a") if i > 0 else "Today"
            except Exception:
                day_name = dates[i] if i < len(dates) else "?"

            styled_label(card, day_name, size=11, bold=True, color=COLORS["accent_cyan"]).pack(pady=(10, 2))

            # Weather icon
            icon = self._weather_emoji(codes[i] if i < len(codes) else 0)
            styled_label(card, icon, size=24).pack(pady=2)

            # Temps
            max_t = max_temps[i] if i < len(max_temps) else 0
            min_t = min_temps[i] if i < len(min_temps) else 0
            styled_label(card, f"{max_t:.0f}°", size=16, bold=True).pack()
            styled_label(card, f"{min_t:.0f}°", size=11, color=COLORS["text_dim"]).pack()

            # Rain
            rain = rains[i] if i < len(rains) else 0
            if rain > 0:
                styled_label(card, f"🌧 {rain:.1f}mm", size=9, color=COLORS["accent_cyan"]).pack(pady=(2, 4))

    def _weather_emoji(self, code):
        WMO_MAP = {
            0: "☀️", 1: "🌤️", 2: "⛅", 3: "☁️",
            45: "🌫️", 48: "🌫️",
            51: "🌦️", 53: "🌧️", 55: "🌧️",
            61: "🌧️", 63: "🌧️", 65: "🌧️",
            71: "🌨️", 73: "🌨️", 75: "❄️",
            80: "🌧️", 81: "🌧️", 82: "⛈️",
            95: "⛈️", 96: "⛈️", 99: "⛈️",
        }
        return WMO_MAP.get(code, "🌡️")

    def _weather_description(self, code):
        WMO_DESC = {
            0: "Clear Sky", 1: "Mainly Clear", 2: "Partly Cloudy", 3: "Overcast",
            45: "Foggy", 48: "Depositing Rime Fog",
            51: "Light Drizzle", 53: "Moderate Drizzle", 55: "Dense Drizzle",
            61: "Slight Rain", 63: "Moderate Rain", 65: "Heavy Rain",
            71: "Slight Snowfall", 73: "Moderate Snowfall", 75: "Heavy Snowfall",
            80: "Slight Showers", 81: "Moderate Showers", 82: "Violent Showers",
            95: "Thunderstorm", 96: "Thunderstorm + Hail", 99: "Thunderstorm + Heavy Hail",
        }
        emoji = self._weather_emoji(code)
        desc = WMO_DESC.get(code, "Unknown")
        return f"{emoji} {desc}"

    def _generate_ai_insight(self, temp, humidity, wind, aqi, code):
        def do_insight():
            prompt = (
                f"Weather: {temp}°C, humidity {humidity}%, wind {wind}km/h, AQI {aqi}, "
                f"condition: {self._weather_description(code)}. "
                f"Location: {self.location['city']}. "
                "Give a brief (2-3 sentence) practical weather insight — what to wear, carry umbrella, exercise advice, etc."
            )
            resp = ask_gemini(prompt, app_name="atmos",
                              system_instruction="You are ATMOS, a weather AI. Be practical and concise.")
            self.root.after(0, lambda: self._show_ai(resp))

        threading.Thread(target=do_insight, daemon=True).start()

    def _show_ai(self, text):
        self.ai_text.configure(state="normal")
        self.ai_text.delete("1.0", "end")
        self.ai_text.insert("1.0", text)
        self.ai_text.configure(state="disabled")

    def stop(self):
        self.running = False

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _on_close(self):
        self.stop()
        self.root.destroy()


def launch():
    app = AtmosApp()
    app.run()


if __name__ == "__main__":
    launch()
