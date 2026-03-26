import speech_recognition as sr
import pyautogui

# Initialize speech recognizer
recognizer = sr.Recognizer()

with sr.Microphone() as source:
    print("Calibrating background noise... Please stay silent for 2 seconds...")
    recognizer.adjust_for_ambient_noise(source, duration=2)
    recognizer.energy_threshold = 150
    recognizer.dynamic_energy_threshold = True  # AI automatically adjusts sensitivity to user volume
    print("🎤 Aura is ready! Say: ...")
    print("🎤 Aura is ready! Say: 'click', 'scroll down', 'scroll up'. (Say 'quit' to stop)")

    while True:
        try:
            # Listen for audio from mic
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=3)

            # Send to Google API for English transcription (free tier)
            command = recognizer.recognize_google(audio, language="en-US").lower()
            print(f"👤 You said: {command}")

            # ------ COMMAND EXECUTION LOGIC ------
            if "click" in command or "press" in command:
                pyautogui.click()
                print("💻 Left click executed!")

            elif "scroll down" in command or "down" in command:
                pyautogui.scroll(-500) # Negative = scroll down (may be reversed on Mac depending on settings)
                print("💻 Scrolled down!")

            elif "scroll up" in command or "up" in command:
                pyautogui.scroll(500)
                print("💻 Scrolled up!")

            elif "quit" in command or "stop" in command:
                print("👋 Aura going to sleep. Goodbye!")
                break

        except sr.WaitTimeoutError:
            pass # No speech, keep waiting
        except sr.UnknownValueError:
            print("🤖 Aura: Didn't catch that, please repeat.")
        except Exception as e:
            print(f"Error: {e}")
