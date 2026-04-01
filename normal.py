import time
import sounddevice as sd
from rose_main.clap_detector import ClapDetector

def on_clap():
    print("\n👏👏 CLAP DETECTED! 👏👏\n")

def find_working_mic():
    devices = sd.query_devices()
    for i, d in enumerate(devices):
        if d['max_input_channels'] > 0:
            try:
                # Test if we can open an input stream with this device
                samplerate = int(d['default_samplerate'])
                with sd.InputStream(device=i, channels=1, samplerate=samplerate, blocksize=1024):
                    # If it opens without throwing an exception, it works!
                    return i, d['name']
            except Exception:
                continue
    return None, None

if __name__ == "__main__":
    print("--- Auto-detecting working microphone ---")
    working_idx, working_name = find_working_mic()
    
    if working_idx is None:
        print("❌ Could not find any working microphones on this system.")
        import sys
        sys.exit(1)
        
    print(f"✅ Found working microphone: [{working_idx}] {working_name}")
    print("--- Starting Clap Detector ---")
    
    detector = ClapDetector(callback=on_clap, device_index=working_idx)
    detector.start()
    
    print("Listening for claps... (Press Ctrl+C to exit)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        detector.stop()
        print("\nStopped.") 