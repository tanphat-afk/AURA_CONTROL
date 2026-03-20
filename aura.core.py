import cv2
import mediapipe as mp
import pyautogui
import speech_recognition as sr
import threading

# --- CÀI ĐẶT CƠ BẢN ---
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0
screen_w, screen_h = pyautogui.size()

# --- BIẾN TOÀN CỤC (Để 2 luồng nói chuyện với nhau) ---
running = True      # Biến để bật/tắt toàn bộ hệ thống
smooth_factor = 5   # Độ mượt mặc định (Giọng nói có thể đổi số này)

# ==========================================
# BÁN CẦU NÃO PHẢI: LUỒNG NGHE GIỌNG NÓI
# ==========================================
def voice_worker():
    global running, smooth_factor
    recognizer = sr.Recognizer()
    
    with sr.Microphone() as source:
        print("⏳ Đang thiết lập độ nhạy Mic...")
        recognizer.adjust_for_ambient_noise(source, duration=2)
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True
        print("🎤 MIC SẴN SÀNG! Bạn có thể nói: 'Click', 'Chuột nhanh', 'Chuột chậm', 'Thoát'")
        
        while running:
            try:
                # timeout=1 để nó thường xuyên thức dậy kiểm tra xem bạn có bấm 'q' tắt máy chưa
                audio = recognizer.listen(source, timeout=1, phrase_time_limit=3)
                command = recognizer.recognize_google(audio, language="vi-VN").lower()
                print(f"👤 Bạn ra lệnh: {command}")
                
                # --- XỬ LÝ LỆNH ---
                if "click" in command or "nhấn" in command:
                    pyautogui.click()
                    print("🖱️ Hệ thống: ĐÃ CLICK TRÁI!")
                    
                elif "nhanh" in command:
                    smooth_factor = 3
                    print("⚡ Hệ thống: CHUỘT CHẾ ĐỘ NHANH!")
                    
                elif "chậm" in command:
                    smooth_factor = 7
                    print("🐢 Hệ thống: CHUỘT CHẾ ĐỘ CHẬM!")
                    
                elif "thoát" in command or "tắt máy" in command:
                    running = False
                    print("👋 Hệ thống: Đang tắt AuraControl...")
                    
            except sr.WaitTimeoutError:
                pass # Hết 1 giây không ai nói gì thì lặp lại
            except sr.UnknownValueError:
                pass # Nghe tạp âm không hiểu thì bỏ qua cho đỡ phiền
            except Exception as e:
                pass

# ==========================================
# BÁN CẦU NÃO TRÁI: LUỒNG NHÌN TAY (CHÍNH)
# ==========================================
# Kích hoạt Bán cầu não phải chạy song song ở chế độ nền
voice_thread = threading.Thread(target=voice_worker)
voice_thread.start()

# Thiết lập AI Thị giác
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)
prev_x, prev_y = 0, 0

print("🚀 CAMERA SẴN SÀNG! Giơ tay lên để điều khiển chuột.")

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
            
            # Tính toán tọa độ theo smooth_factor hiện tại (Do miệng điều khiển)
            curr_x = prev_x + (target_x - prev_x) / smooth_factor
            curr_y = prev_y + (target_y - prev_y) / smooth_factor
            
            pyautogui.moveTo(curr_x, curr_y)
            prev_x, prev_y = curr_x, curr_y

    cv2.imshow("AuraCore - Hand & Voice", img)
    
    # Bấm 'q' cũng có thể thoát hệ thống
    if cv2.waitKey(1) & 0xFF == ord('q'):
        running = False
        break

# Dọn dẹp chiến trường khi tắt máy
cap.release()
cv2.destroyAllWindows()
voice_thread.join() # Chờ luồng giọng nói tắt hẳn mới đóng chương trình
print("✅ Đã tắt hoàn toàn!")