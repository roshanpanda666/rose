"""
ROSE Clap Detector — Detects double clap to wake ROSE.
Uses sounddevice to monitor microphone amplitude.
"""

import time
import threading
import numpy as np

try:
    import sounddevice as sd
except ImportError:
    sd = None


class ClapDetector:
    def __init__(self, threshold=0.6, interval=0.8, sample_rate=44100, callback=None, device_index=None):
        self.threshold = threshold
        self.interval = interval  # max time between two claps
        self.sample_rate = sample_rate
        self.callback = callback  # called when double-clap detected
        self.device_index = device_index
        self.running = False
        self._last_clap_time = 0
        self._clap_count = 0
        self._lock = threading.Lock()
        self._thread = None

    def set_device(self, device_index):
        """Switch to a newly selected microphone device."""
        if self.device_index == device_index:
            return
            
        self.device_index = device_index
        if self.running:
            self.stop()
            # Wait for thread to finish neatly
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=1.0)
            self.start()

    def start(self):
        if sd is None:
            print("[ClapDetector] sounddevice not available")
            return
        if self.running:
            return
            
        self.running = True
        self._thread = threading.Thread(target=self._listen, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False

    def _listen(self):
        # Print which mic is being used
        try:
            if self.device_index is not None:
                device_info = sd.query_devices(self.device_index, kind='input')
            else:
                device_info = sd.query_devices(kind='input')
            print(f"\n[ClapDetector] 🎤 Listening on microphone: {device_info['name']}")
            
            # VERY IMPORTANT: Use the native sample rate of the microphone to prevent crashes 
            self.sample_rate = int(device_info['default_samplerate'])
        except Exception as e:
            print(f"[ClapDetector] Could not query device info or samplerate: {e}")

        def audio_callback(indata, frames, time_info, status):
            if not self.running:
                return

            amplitude = np.abs(indata).max()
            current_time = time.time()

            if amplitude > self.threshold:
                with self._lock:
                    if current_time - self._last_clap_time > 0.1:  # debounce (shortened from 0.15)
                        if current_time - self._last_clap_time < self.interval:
                            self._clap_count += 1
                        else:
                            self._clap_count = 1

                        self._last_clap_time = current_time

                        if self._clap_count >= 2:
                            self._clap_count = 0
                            if self.callback:
                                self.callback()

        try:
            with sd.InputStream(device=self.device_index,
                                callback=audio_callback,
                                channels=1,
                                samplerate=self.sample_rate,
                                blocksize=1024):
                while self.running:
                    time.sleep(0.1)
        except Exception as e:
            print(f"[ClapDetector] Error: {e}")

    def get_amplitude(self):
        """Get current mic amplitude for visualizer."""
        if sd is None:
            return 0
        try:
            data = sd.rec(1024, samplerate=self.sample_rate, channels=1, dtype='float32',
                          blocking=True)
            return float(np.abs(data).max())
        except Exception:
            return 0

if __name__ == "__main__":
    def on_double_clap():
        print("\n[ClapDetector] 👏👏 Double clap detected! 👏👏")

    if sd is None:
        print("sounddevice is not installed. Test cannot run.")
        import sys
        sys.exit(1)

    print("\n--- Available Microphones ---")
    devices = sd.query_devices()
    for i, d in enumerate(devices):
        if d['max_input_channels'] > 0:
            print(f"[{i}] {d['name']}")
    
    detector = ClapDetector(callback=on_double_clap)
    detector.start()

    print("\n[Test] Listening for claps...")
    print("[Test] Type a Mic ID to switch microphones dynamically, or 'q' to quit.\n")
    try:
        while True:
            # Note: input() blocks the main thread, but ClapDetector runs in a background thread 
            # so it continues listening for claps flawlessly.
            user_input = input("-> Enter Mic ID to switch: ")
            if user_input.lower() == 'q':
                break
            try:
                mic_id = int(user_input)
                detector.set_device(mic_id)
            except ValueError:
                print("Please enter a valid number or 'q'.")
    except KeyboardInterrupt:
        pass
    finally:
        detector.stop()

