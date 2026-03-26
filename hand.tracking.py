import cv2
import mediapipe as mp

# Initialize MediaPipe Hands so the AI knows the shape of a hand
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

# Open webcam (index 0 is usually the default webcam)
cap = cv2.VideoCapture(0)

print("Starting AuraControl... Press 'q' in the camera window to quit.")

while cap.isOpened():
    success, img = cap.read()
    if not success:
        print("Webcam not found!")
        break

    # Flip image so it is not mirrored
    img = cv2.flip(img, 1)
    # MediaPipe requires RGB color space instead of OpenCV's default BGR
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Send frame to AI for processing
    results = hands.process(img_rgb)

    # If the AI detects a hand, draw joint landmarks and connections on the image
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)

    # Display the video window
    cv2.imshow("AuraControl - Hand Tracking Test", img)

    # Listen for 'q' key to close the program
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()