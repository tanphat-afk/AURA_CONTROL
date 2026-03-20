import speech_recognition as sr
import pyautogui

# Khởi tạo công cụ nghe
recognizer = sr.Recognizer()

with sr.Microphone() as source:
    print("Đang khử tiếng ồn nền... Vui lòng giữ im lặng 2 giây...")
    recognizer.adjust_for_ambient_noise(source, duration=2)
    recognizer.energy_threshold = 150
    recognizer.dynamic_energy_threshold = True  # AI tự động tăng/giảm độ nhạy theo âm lượng người dùng
    print("🎤 Aura đã sẵn sàng! Hãy nói: ...")
    print("🎤 Aura đã sẵn sàng! Hãy nói: 'click chuột', 'cuộn xuống', 'cuộn lên'. (Nói 'thoát' để dừng)")

    while True:
        try:
            # Lắng nghe âm thanh từ mic
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=3)
            
            # Gửi lên Google API dịch thành tiếng Việt bản Free
            command = recognizer.recognize_google(audio, language="vi-VN").lower()
            print(f"👤 Bạn nói: {command}")

            # ------ LOGIC THỰC THI LỆNH ------
            if "click" in command or "nhấn" in command:
                pyautogui.click()
                print("💻 Đã click trái!")
                
            elif "cuộn xuống" in command or "xuống" in command:
                pyautogui.scroll(-500) # Số âm là cuộn xuống (trên Mac có thể ngược lại tùy setting)
                print("💻 Đã cuộn trang!")
                
            elif "cuộn lên" in command or "lên" in command:
                pyautogui.scroll(500)
                print("💻 Đã cuộn trang lên!")
                
            elif "thoát" in command or "tắt máy" in command:
                print("👋 Aura đi ngủ đây. Tạm biệt!")
                break

        except sr.WaitTimeoutError:
            pass # Không ai nói gì thì bỏ qua, chờ tiếp
        except sr.UnknownValueError:
            print("🤖 Aura: Mình nghe chưa rõ, bạn nói lại nhé.")
        except Exception as e:
            print(f"Lỗi: {e}")