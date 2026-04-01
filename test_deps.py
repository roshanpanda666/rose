import sys
print(f"Python Version: {sys.version}")

try:
    import mediapipe as mp
    print(f"Mediapipe imported successfully. Version: {mp.__version__}")
    print(f"Mediapipe dir: {dir(mp)}")
    import mediapipe.solutions.hands as hands
    print("Mediapipe.solutions.hands imported successfully.")
except Exception as e:
    print(f"Mediapipe import failed: {e}")

try:
    import edge_tts
    print("edge-tts imported successfully.")
except Exception as e:
    print(f"edge-tts import failed: {e}")
