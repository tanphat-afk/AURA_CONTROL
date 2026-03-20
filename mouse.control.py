import cv2
import mediapipe as mp
import pyautogui

# Tắt tính năng an toàn tạm thời 
pyautogui.FAILSAFE = False 
# THẦN CHÚ CHỐNG LAG: Tắt độ trễ 0.1s mặc định của PyAutoGUI
pyautogui.PAUSE = 0 

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

screen_w, screen_h = pyautogui.size()

# BIẾN LÀM MƯỢT (SMOOTHING VARIABLES)
prev_x, prev_y = 0, 0
curr_x, curr_y = 0, 0
smooth_factor = 5 # Độ mượt (Từ 3 đến 7. Càng cao chuột càng mượt nhưng sẽ trễ nhẹ)

cap = cv2.VideoCapture(0)

print("🚀 AuraControl V2: Đã kích hoạt chống rung và giảm trễ!")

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
            
            # Tọa độ ĐÍCH mà ngón tay đang chỉ tới
            target_x = int(index_finger.x * screen_w)
            target_y = int(index_finger.y * screen_h)
            
            # THUẬT TOÁN LÀM MƯỢT (Trung bình động)
            # Thay vì nhảy bùm tới đích, chuột sẽ lướt mượt mà từ điểm cũ tới điểm mới
            curr_x = prev_x + (target_x - prev_x) / smooth_factor
            curr_y = prev_y + (target_y - prev_y) / smooth_factor
            
            # Di chuyển chuột bằng tọa độ đã làm mượt
            pyautogui.moveTo(curr_x, curr_y)
            
            # Cập nhật lại vị trí cũ cho vòng lặp tiếp theo
            prev_x, prev_y = curr_x, curr_y

    cv2.imshow("AuraControl - Mouse Controller V2", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()