import sys
import os

# --- CRITICAL: Python Version Check ---
# MediaPipe currently has issues on Python 3.14 on Windows.
if sys.version_info.major == 3 and sys.version_info.minor >= 14:
    print("=" * 60)
    print("⚠️  CRITICAL ERROR: Python 3.14 Detected!")
    print("=" * 60)
    print("MediaPipe is NOT currently compatible with Python 3.14 on Windows.")
    print("Please use Python 3.12 or 3.11 instead.")
    print("\nTry running with:")
    print("  py -3.12 movemousetest.py")
    print("=" * 60)
    # Don't exit yet, try to import anyway just in case the user has a custom build.
    # sys.exit(1)

import cv2
import pyautogui
import math
import time

try:
    import mediapipe as mp
    # Simplified access
    if hasattr(mp, 'solutions'):
        mp_hands = mp.solutions.hands
        mp_draw = mp.solutions.drawing_utils
    else:
        # Fallback for weird installations where the 'solutions' attribute is missing
        try:
            import mediapipe.python.solutions.hands as mp_hands
            import mediapipe.python.solutions.drawing_utils as mp_draw
        except ImportError:
            raise ImportError("MediaPipe 'solutions' module not found.")
    HAS_MP = True
except (ImportError, AttributeError) as e:
    HAS_MP = False
    ERR_MSG = str(e)

def run_test():
    if not HAS_MP:
        print("=" * 60)
        print(f"❌ ERROR: MediaPipe is broken or missing: {ERR_MSG}")
        print("=" * 60)
        print("To fix this, please install Python 3.12 and then run:")
        print("  py -3.12 -m pip install mediapipe opencv-python pyautogui")
        print("\nThen run this script with:")
        print("  py -3.12 movemousetest.py")
        print("=" * 60)
        return

    # Try camera index 0 or 1
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)
    
    if not cap.isOpened():
        print("❌ ERROR: Could not open any camera.")
        return

    # Initialize hand tracking
    hands_detector = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )

    screen_w, screen_h = pyautogui.size()
    pyautogui.FAILSAFE = True 

    print("--- 🖐️ MOVE MOUSE TEST (MediaPipe) ---")
    print("Hold up your hand and move your index finger to track.")
    print("Press 'Q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Flip horizontally and convert to RGB
        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process frame
        results = hands_detector.process(rgb_frame)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Draw hand structure
                mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # Get index finger tip (Landmark 8)
                idx_tip = hand_landmarks.landmark[8]
                x_px = int(idx_tip.x * screen_w)
                y_px = int(idx_tip.y * screen_h)
                
                # Move mouse
                pyautogui.moveTo(x_px, y_px, _pause=False)
                
                # Visual feedback
                h, w, _ = frame.shape
                cv2.circle(frame, (int(idx_tip.x * w), int(idx_tip.y * h)), 15, (0, 255, 255), -1)

        cv2.imshow('MediaPipe Hand Mouse', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    hands_detector.close()

if __name__ == "__main__":
    run_test()
