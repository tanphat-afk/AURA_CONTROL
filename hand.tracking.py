import cv2
import mediapipe as mp

# Khởi tạo MediaPipe Hand để AI biết hình dạng bàn tay
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

# Bật Webcam (Số 0 thường là webcam mặc định của máy)
cap = cv2.VideoCapture(0)

print("Đang khởi động AuraControl... Bấm phím 'q' trên cửa sổ camera để thoát.")

while cap.isOpened():
    success, img = cap.read()
    if not success:
        print("Không tìm thấy Webcam!")
        break

    # Lật ảnh để không bị ngược chiều như soi gương
    img = cv2.flip(img, 1)
    # MediaPipe cần hệ màu RGB thay vì BGR mặc định của OpenCV
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Đưa ảnh vào AI xử lý
    results = hands.process(img_rgb)

    # Nếu AI nhìn thấy tay, nó sẽ vẽ các điểm khớp (landmarks) và đường nối lên ảnh
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)

    # Hiển thị cửa sổ Video
    cv2.imshow("AuraControl - Hand Tracking Test", img)

    # Lắng nghe phím 'q' để đóng chương trình
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()