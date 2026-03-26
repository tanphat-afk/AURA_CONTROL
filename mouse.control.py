import cv2
import mediapipe as mp
import pyautogui

# Temporarily disable failsafe
pyautogui.FAILSAFE = False
# ANTI-LAG TRICK: Disable PyAutoGUI's default 0.1s delay
pyautogui.PAUSE = 0

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

screen_w, screen_h = pyautogui.size()

# SMOOTHING VARIABLES
prev_x, prev_y = 0, 0
curr_x, curr_y = 0, 0
smooth_factor = 5 # Smoothing level (3 to 7. Higher = smoother but slightly more lag)

cap = cv2.VideoCapture(0)

print("🚀 AuraControl V2: Anti-jitter and lag reduction active!")

while cap.isOpened():
    success, img = cap.read()
    if not success:
        break

    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            index_finger = hand_landmarks.landmark[8]

            # TARGET coordinates where the finger is pointing
            target_x = int(index_finger.x * screen_w)
            target_y = int(index_finger.y * screen_h)

            # SMOOTHING ALGORITHM (Moving average)
            # Instead of jumping directly to target, cursor glides smoothly from old to new position
            curr_x = prev_x + (target_x - prev_x) / smooth_factor
            curr_y = prev_y + (target_y - prev_y) / smooth_factor

            # Move cursor to smoothed coordinates
            pyautogui.moveTo(curr_x, curr_y)

            # Update previous position for next iteration
            prev_x, prev_y = curr_x, curr_y

    cv2.imshow("AuraControl - Mouse Controller V2", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
