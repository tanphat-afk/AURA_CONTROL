import cv2
import mediapipe as mp

# Kích hoạt module Face Mesh của MediaPipe
mp_face_mesh = mp.solutions.face_mesh
# LƯU Ý QUAN TRỌNG: refine_landmarks=True là chìa khóa để AI tìm mống mắt (Iris)
face_mesh = mp_face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True, min_detection_confidence=0.7)

# Bật Webcam
cap = cv2.VideoCapture(0)

print("Đang quét ánh mắt... Bấm phím 'q' để thoát.")

while cap.isOpened():
    success, img = cap.read()
    if not success:
        break

    # Lật ảnh và chuyển hệ màu
    img = cv2.flip(img, 1)
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Đưa ảnh cho AI xử lý
    results = face_mesh.process(img_rgb)

    if results.multi_face_landmarks:
        for face_landmarks in results.multi_face_landmarks:
            h, w, _ = img.shape
            
            # Lấy tọa độ con ngươi mắt trái (Điểm số 468 trong Face Mesh)
            left_iris = face_landmarks.landmark[468]
            cx_left, cy_left = int(left_iris.x * w), int(left_iris.y * h)
            
            # Lấy tọa độ con ngươi mắt phải (Điểm số 473 trong Face Mesh)
            right_iris = face_landmarks.landmark[473]
            cx_right, cy_right = int(right_iris.x * w), int(right_iris.y * h)

            # Vẽ 2 vòng tròn màu Xanh lá cây (0, 255, 0) lên con ngươi
            cv2.circle(img, (cx_left, cy_left), 5, (0, 255, 0), -1)
            cv2.circle(img, (cx_right, cy_right), 5, (0, 255, 0), -1)

    # Hiển thị kết quả
    cv2.imshow("AuraControl - Eye Tracking Test", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()