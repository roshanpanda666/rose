"""
ROSE Voice I/O — Speech recognition input and TTS output.
"""

import threading
import queue
import os
import time
import tempfile
import asyncio
import ctypes


class VoiceIO:
    """Handles speech recognition and text-to-speech for ROSE."""

    def __init__(self):
        self._recognizer = None
        self.voice_name = "en-US-ChristopherNeural"  # Professional male voice

    def _play_mp3(self, file_path: str):
        """Native Windows MP3 playback without pygame/playsound bugs"""
        try:
            mci = ctypes.windll.winmm.mciSendStringW
            mci(f'open "{file_path}" type mpegvideo alias myaudio', None, 0, None)
            mci('play myaudio wait', None, 0, None)
            mci('close myaudio', None, 0, None)
        except Exception as e:
            print(f"[VoiceIO] Error playing audio: {e}")

    def speak(self, text: str):
        """Convert text to speech in a human-like tone using edge-tts."""
        print(f"[ROSE Voice] {text}")
        if not text:
            return

        try:
            import edge_tts
            
            # Temporary file, we let the OS clean it up later to avoid permission/lock issues
            temp_path = os.path.join(tempfile.gettempdir(), f"rose_voice_{int(time.time())}.mp3")
            
            async def generate_audio():
                communicate = edge_tts.Communicate(text, self.voice_name)
                await communicate.save(temp_path)
            
            asyncio.run(generate_audio())
            self._play_mp3(temp_path)
            
        except ImportError:
            # Fallback to beep if edge-tts not installed
            print("[VoiceIO] Please install edge-tts: pip install edge-tts")
            try:
                import winsound
                winsound.Beep(700, 300)
            except Exception:
                pass
        except Exception as e:
            print(f"[VoiceIO] TTS error: {e}")

    def listen(self, timeout: int = 5, phrase_limit: int = 10, device_index=None) -> str:
        """Listen for voice input using sounddevice. Returns recognized text or empty string."""
        try:
            import speech_recognition as sr
            import sounddevice as sd
            import numpy as np

            if self._recognizer is None:
                self._recognizer = sr.Recognizer()
            
            # Query the native sample rate to avoid crashes on Intel SST etc.
            try:
                if device_index is not None:
                    device_info = sd.query_devices(device_index, kind='input')
                else:
                    device_info = sd.query_devices(kind='input')
                fs = int(device_info['default_samplerate'])
            except Exception:
                fs = 16000 # Fallback

            duration = min(timeout, phrase_limit)
            
            # Start recording
            # We record at native rate to ensure compatibility
            myrecording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16', device=device_index)
            sd.wait()  # Wait until recording is finished or stopped
            
            audio_data = sr.AudioData(myrecording.tobytes(), fs, 2)
            text = self._recognizer.recognize_google(audio_data)
            print(f"[VoiceIO] Recognized: {text}")
            return text.strip()
        except Exception as e:
            # Only print error if it's not a timeout/silence
            if "UnknownValueError" not in str(type(e).__name__) and "WaitTimeoutError" not in str(type(e).__name__):
                print(f"[VoiceIO] Listen error: {e}")
            return ""

    def stop_listening(self):
        """Used for Push-to-Talk release to halt recording early."""
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass

    def listen_continuous(self, callback, stop_event: threading.Event = None):
        """Continuously listen and call callback with recognized text."""
        def do_listen():
            while not (stop_event and stop_event.is_set()):
                text = self.listen(timeout=3, phrase_limit=8)
                if text:
                    callback(text)

        threading.Thread(target=do_listen, daemon=True).start()
