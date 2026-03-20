import cv2
import pyautogui
from gaze_tracking import GazeTracking # Import thư viện mới

gaze = GazeTracking()
pyautogui.FAILSAFE = False

cap = cv2.VideoCapture(0)

# Cấu hình làm mượt (Smoothing)
smooth_factor = 8
prev_x, prev_y = 0, 0
screen_w, screen_h = pyautogui.size()

print("--- GAZE TRACKING ACTIVATED ---")

while True:
    success, frame = cap.read()
    if not success:
        break

    # Gửi frame vào thư viện để phân tích
    gaze.refresh(frame)
    
    # Lấy frame đã được vẽ các điểm landmark để hiển thị (tùy chọn)
    frame = gaze.annotated_frame()
    
    # Lấy tọa độ hướng nhìn (giá trị từ 0 đến 1)
    # Thư viện này trả về tỷ lệ vị trí con ngươi trong mắt
    ratio_x = gaze.horizontal_ratio() # 0: Cực trái, 1: Cực phải
    ratio_y = gaze.vertical_ratio()   # 0: Cực trên, 1: Cực dưới

    if ratio_x and ratio_y:
        # Chuyển đổi tỷ lệ thành tọa độ màn hình
        # Lưu ý: Bạn có thể cần điều chỉnh dải ratio (vd: từ 0.3-0.7) để chuột đi hết màn hình
        target_x = ratio_x * screen_w
        target_y = ratio_y * screen_h

        # Làm mượt chuyển động
        curr_x = prev_x + (target_x - prev_x) / smooth_factor
        curr_y = prev_y + (target_y - prev_y) / smooth_factor
        
        pyautogui.moveTo(curr_x, curr_y)
        prev_x, prev_y = curr_x, curr_y

    # Hiển thị text trạng thái lên màn hình web-cam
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