import cv2
import pyautogui
from gaze_tracking import GazeTracking # Import gaze tracking library

gaze = GazeTracking()
pyautogui.FAILSAFE = False

cap = cv2.VideoCapture(0)

# Smoothing configuration
smooth_factor = 8
prev_x, prev_y = 0, 0
screen_w, screen_h = pyautogui.size()

print("--- GAZE TRACKING ACTIVATED ---")

while True:
    success, frame = cap.read()
    if not success:
        break

    # Send frame to library for analysis
    gaze.refresh(frame)

    # Get annotated frame with landmarks drawn (optional display)
    frame = gaze.annotated_frame()

    # Get gaze direction coordinates (values from 0 to 1)
    # This library returns the pupil position ratio within the eye
    ratio_x = gaze.horizontal_ratio() # 0: far left, 1: far right
    ratio_y = gaze.vertical_ratio()   # 0: far top, 1: far bottom

    if ratio_x and ratio_y:
        # Convert ratio to screen coordinates
        # Note: you may need to adjust the ratio range (e.g., 0.3–0.7) to cover the full screen
        target_x = ratio_x * screen_w
        target_y = ratio_y * screen_h

        # Smooth the movement
        curr_x = prev_x + (target_x - prev_x) / smooth_factor
        curr_y = prev_y + (target_y - prev_y) / smooth_factor

        pyautogui.moveTo(curr_x, curr_y)
        prev_x, prev_y = curr_x, curr_y

    # Display status text on webcam window
    text = ""
    if gaze.is_blinking(): text = "Blinking"
    elif gaze.is_right(): text = "Looking right"
    elif gaze.is_left(): text = "Looking left"
    elif gaze.is_center(): text = "Looking center"

    cv2.putText(frame, text, (90, 60), cv2.FONT_HERSHEY_DUPLEX, 1.6, (147, 58, 31), 2)
    cv2.imshow("AURA Eye Control (GazeTracking)", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
