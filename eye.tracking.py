import cv2
import mediapipe as mp

# Activate MediaPipe Face Mesh module
mp_face_mesh = mp.solutions.face_mesh
# IMPORTANT NOTE: refine_landmarks=True is the key to enabling iris (pupil) detection
face_mesh = mp_face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True, min_detection_confidence=0.7)

# Open webcam
cap = cv2.VideoCapture(0)

print("Eye tracking active... Press 'q' to quit.")

while cap.isOpened():
    success, img = cap.read()
    if not success:
        break

    # Flip image and convert color space
    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Send frame to AI for processing
    results = face_mesh.process(img_rgb)

    if results.multi_face_landmarks:
        for face_landmarks in results.multi_face_landmarks:
            h, w, _ = img.shape

            # Get left iris coordinates (landmark 468 in Face Mesh)
            left_iris = face_landmarks.landmark[468]
            cx_left, cy_left = int(left_iris.x * w), int(left_iris.y * h)

            # Get right iris coordinates (landmark 473 in Face Mesh)
            right_iris = face_landmarks.landmark[473]
            cx_right, cy_right = int(right_iris.x * w), int(right_iris.y * h)

            # Draw 2 green circles (0, 255, 0) on the irises
            cv2.circle(img, (cx_left, cy_left), 5, (0, 255, 0), -1)
            cv2.circle(img, (cx_right, cy_right), 5, (0, 255, 0), -1)

    # Display result
    cv2.imshow("AuraControl - Eye Tracking Test", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
