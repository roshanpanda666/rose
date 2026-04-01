import time
import numpy as np

try:
    import sounddevice as sd
except ImportError:
    print("Required packages missing. Please run: pip install sounddevice numpy")
    import sys
    sys.exit(1)

def find_working_mic():
    """Auto-detects the first microphone that can successfully open an audio stream."""
    devices = sd.query_devices()
    for i, d in enumerate(devices):
        if d['max_input_channels'] > 0:
            try:
                samplerate = int(d['default_samplerate'])
                # Attempt to open it briefly; if it throws an error, it's not working.
                with sd.InputStream(device=i, channels=1, samplerate=samplerate, blocksize=1024):
                    return i, d['name'], samplerate
            except Exception:
                continue
    return None, None, None

def select_microphone():
    """Lists available microphones and allows the user to select one or use auto-detection."""
    devices = sd.query_devices()
    input_mics = [(i, d['name'], int(d['default_samplerate'])) for i, d in enumerate(devices) if d['max_input_channels'] > 0]
    
    if not input_mics:
        return None, None, None

    print("\n--- 🎤 What microphone do you want to use? ---")
    for idx, (dev_id, name, sr) in enumerate(input_mics):
        print(f"{idx}: {name}")
    
    choice = input(f"\nEnter Mic Number (0-{len(input_mics)-1}) or press Enter for auto-detect: ").strip()
    if choice.isdigit():
        sel = int(choice)
        if 0 <= sel < len(input_mics):
            return input_mics[sel]
            
    print("Proceeding with auto-detection...")
    return find_working_mic()


def listen_for_claps():
    """Starts the listener after allowing the user to select a microphone."""
    print("\n--- 🎤 Standalone Microphone Tester ---")
    
    working_idx, working_name, samplerate = select_microphone()
    
    if working_idx is None:
        print("\n❌ No working microphone selected.")
        return
        
    print(f"\n✅ Initialized: [{working_idx}] {working_name} ({samplerate} Hz)")
    print("--- Listening for audio ---")
    print("Speak or make noise to test the mic. (Press Ctrl+C to stop)\n")
    
    threshold = 0.3  # Lower threshold for general testing
    
    def audio_callback(indata, frames, time_info, status):
        if status:
            pass
        amplitude = float(np.abs(indata).max())
        if amplitude > threshold:
            print(f"🎤 Audio Detected! (Amplitude: {amplitude:.2f})")

    try:
        with sd.InputStream(device=working_idx,
                            callback=audio_callback,
                            channels=1,
                            samplerate=samplerate,
                            blocksize=1024):
            while True:
                time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nStopped.")
    except Exception as e:
        print(f"\nError during listening: {e}")

if __name__ == "__main__":
    listen_for_claps()

def change_mic():
    """Prompts the user to select a new microphone and returns the configuration."""
    print("\n--- Changing Microphone ---")
    return select_microphone()
