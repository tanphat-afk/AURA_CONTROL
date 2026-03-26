import cv2
import mediapipe as mp
import pyautogui
import speech_recognition as sr
import threading

# --- BASIC SETTINGS ---
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
screen_w, screen_h = pyautogui.size()

# --- GLOBAL VARIABLES (shared between threads) ---
running = True      # Toggle to enable/disable the entire system
smooth_factor = 5   # Default smoothing (voice can change this)

# ==========================================
# RIGHT HEMISPHERE: VOICE LISTENER THREAD
# ==========================================
def voice_worker():
    global running, smooth_factor
    recognizer = sr.Recognizer()

    with sr.Microphone() as source:
        print("⏳ Calibrating mic sensitivity...")
        recognizer.adjust_for_ambient_noise(source, duration=2)
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True
        print("🎤 MIC READY! You can say: 'click', 'fast', 'slow', 'quit'")

        while running:
            try:
                # timeout=1 so it wakes up periodically to check if 'q' was pressed
                audio = recognizer.listen(source, timeout=1, phrase_time_limit=3)
                command = recognizer.recognize_google(audio, language="en-US").lower()
                print(f"👤 Command received: {command}")

                # --- COMMAND HANDLING ---
                if "click" in command or "press" in command:
                    pyautogui.click()
                    print("🖱️ System: LEFT CLICK!")

                elif "fast" in command:
                    smooth_factor = 3
                    print("⚡ System: FAST CURSOR MODE!")

                elif "slow" in command:
                    smooth_factor = 7
                    print("🐢 System: SLOW CURSOR MODE!")

                elif "quit" in command or "stop" in command:
                    running = False
                    print("👋 System: Shutting down AuraControl...")

            except sr.WaitTimeoutError:
                pass # No speech detected in 1 second, loop again
            except sr.UnknownValueError:
                pass # Unintelligible audio, skip
            except Exception as e:
                pass

# ==========================================
# LEFT HEMISPHERE: HAND TRACKING THREAD (MAIN)
# ==========================================
# Activate right hemisphere to run in background
voice_thread = threading.Thread(target=voice_worker)
voice_thread.start()

# Set up vision AI
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)
prev_x, prev_y = 0, 0

print("🚀 CAMERA READY! Raise your hand to control the cursor.")

while running and cap.isOpened():
    success, img = cap.read()
    if not success: break

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            index_finger = hand_landmarks.landmark[8]

            target_x = int(index_finger.x * screen_w)
            target_y = int(index_finger.y * screen_h)

            # Compute smoothed coordinates using current smooth_factor (voice-controlled)
            curr_x = prev_x + (target_x - prev_x) / smooth_factor
            curr_y = prev_y + (target_y - prev_y) / smooth_factor

            pyautogui.moveTo(curr_x, curr_y)
            prev_x, prev_y = curr_x, curr_y

    cv2.imshow("AuraCore - Hand & Voice", img)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        running = False
        break

# Cleanup on shutdown
cap.release()
cv2.destroyAllWindows()
voice_thread.join() # Wait for voice thread to fully stop before closing
print("✅ Fully shut down!")
