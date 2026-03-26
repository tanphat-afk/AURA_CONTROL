# AuraControl

**Hands-free computer control powered by real-time computer vision and voice recognition.**

AuraControl lets you operate your entire computer — move the cursor, click, scroll, zoom, switch apps, take screenshots, and adjust volume — using only your eyes, hand gestures, head movements, and voice. Built on MediaPipe and OpenCV, it runs locally with zero cloud dependency for tracking.

---

## Table of Contents

- [Demo](#demo)
- [How It Works](#how-it-works)
- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
  - [Eye-Gaze Mode (main.py)](#eye-gaze-mode)
  - [Hand-Gesture Mode (aura_core.py)](#hand-gesture-mode)
  - [Standalone Modules](#standalone-modules)
- [Calibration Workflow](#calibration-workflow)
- [Gesture Reference](#gesture-reference)
- [Voice Commands](#voice-commands)
- [Configuration & Tuning](#configuration--tuning)
- [Technical Deep Dive](#technical-deep-dive)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [Roadmap](#roadmap)
- [License](#license)

---

## How It Works

AuraControl provides two independent control modes that can be used depending on the user's needs and abilities:

### Eye-Gaze Mode (`main.py`)

Uses MediaPipe FaceMesh (468 landmarks + iris refinement) to track where you're looking on screen, then maps gaze direction to cursor position. Intentional blinks trigger mouse clicks.

```
Webcam Frame
    │
    ▼
┌──────────────────────────┐
│   MediaPipe FaceMesh     │
│   (468 pts + iris)       │
└──────────┬───────────────┘
           │
    ┌──────┼──────────┬──────────────┬─────────────────┐
    ▼      ▼          ▼              ▼                  ▼
 Head    Dual       Face          Blink              Voice
 Pose    Iris      Geometry      Detector           Thread
(yaw,   Ratio    (IPD,kappa)   (time-based)       (Google
pitch)  (h,v)                                      STT)
    │      │          │              │                  │
    └──────┴──────┬───┘              │                  │
                  ▼                  │                  │
        ┌─────────────────┐          │                  │
        │ GazeCalibrator  │          │                  │
        │  V4 (11-dim     │          │                  │
        │   polynomial)   │          │                  │
        └────────┬────────┘          │                  │
                 ▼                   ▼                  ▼
        ┌─────────────────┐   ┌───────────┐    ┌────────────┐
        │ Kalman Smoother │   │  Click    │    │  Scroll /  │
        │ (4-state)       │   │  Event    │    │  Recalib   │
        └────────┬────────┘   └─────┬─────┘    └──────┬─────┘
                 │                  │                  │
                 └──────────────────┴──────────────────┘
                                    │
                                    ▼
                             pyautogui.moveTo()
                             pyautogui.click()
```

### Hand-Gesture Mode (`aura_core.py`)

Uses MediaPipe Hands to track your index finger for cursor movement and recognizes a rich set of gestures for clicks, scrolls, zoom, app switching, volume control, and screenshots.

```
Webcam Frame
    │
    ├──► MediaPipe Hands (21 landmarks × 2 hands)
    │        │
    │        ├── Index finger tip → Cursor position (smoothed)
    │        ├── Pinch (thumb+index) → Left click / Double click
    │        ├── Pinch (thumb+middle) → Right click
    │        ├── Triple pinch → Toggle scroll mode
    │        ├── Two-hand spread/pinch → Zoom in/out
    │        ├── Wave hand → Open Alt+Tab app switcher
    │        ├── Pinky hold (1.5s) → Screenshot
    │        └── Long pinch (2s) → Toggle volume control
    │
    └──► MediaPipe FaceMesh (head pose only)
             └── Yaw angle → Navigate Alt+Tab (tilt head left/right)
```

---

## Features

### Eye-Gaze Mode
- **Iris-based cursor control** — Dual-eye iris tracking averaged for stability
- **9-point polynomial calibration** — Personalized mapping from gaze to screen coordinates
- **Face geometry personalization** — Adapts to individual IPD (interpupillary distance) and kappa angle (optical axis offset)
- **Adaptive blink detection** — Time-based (not frame-count), with dynamic EAR threshold that adapts to your eye shape
- **Head pose compensation** — Uses solvePnP to factor in head yaw/pitch when predicting gaze
- **Kalman filter smoothing** — 4-state Kalman filter eliminates cursor jitter
- **Voice commands** — Click, scroll, recalibrate, or quit by voice

### Hand-Gesture Mode
- **Finger cursor control** — Index finger position mapped to full screen with zone margins
- **Single & double click** — Pinch thumb + index finger (single click has ~350ms delay to detect potential double)
- **Right click** — Pinch thumb + middle finger
- **Scroll mode** — Triple-pinch to toggle; move hand up/down to scroll
- **Two-hand zoom** — Spread two hands apart to zoom in, bring together to zoom out
- **App switcher (Alt+Tab)** — Wave hand to open, tilt head to navigate, make fist to confirm
- **Volume control** — Long pinch (2s) to enter volume mode; spread/pinch fingers to adjust
- **Screenshot** — Hold pinky finger up for 1.5 seconds
- **Voice commands** — Click, adjust smoothing speed, quit

---

## Architecture

```
AuraControl/
│
├── main.py                 # Entry point: Eye-Gaze Mode (V4)
├── aura_core.py            # Entry point: Hand-Gesture Mode (V2)
│
├── gaze_calibrator.py      # 9-point calibration with polynomial regression (V4)
├── face_geometry.py        # IPD, kappa angle, eye aspect ratio computation
├── blink_detector.py       # Shim that loads blink_detectorv2
├── blink_detectorv2.py     # Time-based blink detection with adaptive threshold
│
├── eye_tracking.py         # Standalone: iris visualization test
├── hand_tracking.py        # Standalone: hand landmark visualization test
├── mouse_control.py        # Standalone: hand-based mouse control (simple)
├── smooth_gaze_mouse.py    # Standalone: gaze mouse with GazeTracking lib
├── voice_control.py        # Standalone: voice command test
│
├── gaze_calib.json         # Saved calibration coefficients (auto-generated)
└── requirements.txt        # Python dependencies
```

### Module Dependency Graph

```
main.py
  ├── gaze_calibrator.py
  │     └── face_geometry.py
  ├── blink_detector.py
  │     └── blink_detectorv2.py
  └── face_geometry.py

aura_core.py
  └── (self-contained, all gesture logic inline)
```

---

## Project Structure

| File | Description |
|------|-------------|
| `main.py` | **Eye-Gaze Mode** — Full pipeline: FaceMesh → iris tracking → head pose → face geometry → calibration → Kalman smoothing → cursor control + blink-to-click |
| `aura_core.py` | **Hand-Gesture Mode** — Full pipeline: hand tracking → finger cursor → pinch clicks → scroll/zoom/alt-tab/volume/screenshot gestures |
| `gaze_calibrator.py` | 9-point calibration system using 11-dimensional polynomial regression. Saves/loads coefficients to `gaze_calib.json` |
| `face_geometry.py` | Computes personalized face geometry: normalized IPD, kappa angles (optical axis offset per eye), and eye aspect ratios from FaceMesh landmarks |
| `blink_detectorv2.py` | Detects intentional blinks using real-time duration (0.15–0.60s = intentional click), with adaptive EAR threshold based on rolling median |
| `blink_detector.py` | Shim module that re-exports from `blink_detectorv2.py` |
| `eye_tracking.py` | Minimal script to test iris detection with FaceMesh (draws green dots on pupils) |
| `hand_tracking.py` | Minimal script to test MediaPipe hand landmark detection |
| `mouse_control.py` | Simple hand-based mouse control with exponential smoothing |
| `smooth_gaze_mouse.py` | Earlier gaze-to-mouse prototype using the `gaze_tracking` library with auto-calibration |
| `voice_control.py` | Standalone voice command loop (click, scroll, quit) via Google Speech API |
| `gaze_calib.json` | Persisted calibration data (11 polynomial coefficients for X and Y, screen dimensions, version) |
| `requirements.txt` | Python package dependencies |

---

## Prerequisites

- **Python** 3.9 – 3.11 (MediaPipe compatibility)
- **Webcam** — Any USB or built-in camera
- **Microphone** — Required for voice commands
- **Operating System** — macOS, Windows, or Linux
  - Volume control gesture currently uses `osascript` (macOS only). On other platforms, volume gestures will silently fail but all other features work.
  - Alt+Tab uses `Cmd` on macOS and `Alt` on Windows/Linux automatically.

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/EthanCao-tanphat/AuraControl.git
cd AuraControl
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

#### Platform-specific notes

**macOS:**
```bash
# PyAudio may require portaudio
brew install portaudio
pip install -r requirements.txt
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-pyaudio
pip install -r requirements.txt
```

**Windows:**
```bash
# PyAudio wheels are usually available directly
pip install -r requirements.txt
```

### 4. Verify webcam access

```bash
python eye_tracking.py
```

You should see a window with green dots on your pupils. Press `q` to exit.

---

## Usage

### Eye-Gaze Mode

```bash
python main.py
```

**First run:** The 9-point calibration screen appears automatically. Look directly at each dot and hold still until the green progress ring completes. After all 9 points, the system begins controlling your cursor.

**Subsequent runs:** Calibration is loaded from `gaze_calib.json` automatically. You go straight to cursor control.

**Controls while running:**
| Key | Action |
|-----|--------|
| `R` | Reset calibration (re-run 9-point calibration) |
| `Q` | Quit |

**Blink-to-click:** Close both eyes intentionally for 0.15–0.60 seconds. Natural blinks (< 0.10s) and fatigue closes (> 0.60s) are ignored. There is a 1.2-second cooldown between clicks.

### Hand-Gesture Mode

```bash
python aura_core.py
```

No calibration needed — works immediately. Move your index finger to control the cursor. See [Gesture Reference](#gesture-reference) below for the full gesture set.

**Controls while running:**
| Key | Action |
|-----|--------|
| `Q` | Quit |

### Standalone Modules

These are independent test scripts for individual components:

```bash
python eye_tracking.py      # Test iris detection (visual only)
python hand_tracking.py     # Test hand landmark detection (visual only)
python mouse_control.py     # Simple hand → mouse control
python voice_control.py     # Test voice commands in isolation
```

---

## Calibration Workflow

The eye-gaze calibration (used by `main.py`) is critical for accuracy. Here's what happens under the hood:

### Step-by-step

1. **Face geometry stabilization** — Before each calibration point, the system waits for `FaceGeometryTracker` to accumulate 5+ frames of stable face measurements (IPD, kappa angles). The dot appears yellow during this phase.

2. **Sample collection** — For each of the 9 points, the system discards the first 20 frames (settling time) then collects 45 samples of:
   - Horizontal iris ratio (h) and vertical iris ratio (v)
   - Head yaw and pitch from solvePnP
   - Normalized IPD
   - Kappa angles (horizontal and vertical)

3. **Polynomial fit** — An 11-dimensional feature vector is constructed per sample:
   ```
   [h, v, yaw, pitch, h², v², h·v, ipd, kappa_h, kappa_v, 1]
   ```
   Least-squares regression maps these features to screen X and Y coordinates.

4. **Persistence** — Coefficients are saved to `gaze_calib.json` with version, screen dimensions, and feature count. On next launch, if the version and screen resolution match, calibration is loaded instantly.

### When to recalibrate

- After changing monitor or resolution
- After adjusting webcam position
- If cursor accuracy degrades (press `R` or say "calibrate")
- If mean error reported after calibration exceeds 150px

---

## Gesture Reference

### Hand-Gesture Mode (`aura_core.py`)

| Gesture | Action | Details |
|---------|--------|---------|
| Point index finger | Move cursor | Mapped from camera center zone (15–85%) to full screen |
| Pinch: thumb + index | Left click | Single click fires after ~350ms if no second pinch detected |
| Double pinch: thumb + index (×2 fast) | Double click | Two pinches within 380ms |
| Pinch: thumb + middle finger | Right click | Index finger must NOT be pinching simultaneously |
| Triple pinch (×3 fast) | Toggle scroll mode | Three pinches within 800ms. Move hand up/down to scroll |
| Two hands: spread apart | Zoom in | Both index fingers tracked; uses Cmd/Ctrl + `=` |
| Two hands: bring together | Zoom out | Uses Cmd/Ctrl + `-` |
| Wave hand | Open App Switcher | Rapid horizontal wrist movement triggers Alt/Cmd + Tab |
| Tilt head right (while in App Switcher) | Next app | Yaw > 12° from neutral |
| Tilt head left (while in App Switcher) | Previous app | Yaw < -12° from neutral |
| Make fist (while in App Switcher) | Select app | All 4 finger tips below their PIP joints |
| Hold pinky up for 1.5s | Screenshot | Ring and middle fingers must be curled. Saved to `~/Desktop/` |
| Long pinch (2s) | Toggle volume mode | Spread/pinch thumb+index to adjust volume (macOS) |

### Eye-Gaze Mode (`main.py`)

| Action | Trigger | Duration |
|--------|---------|----------|
| Move cursor | Look at target area | Continuous |
| Left click | Intentional blink | 0.15s – 0.60s |
| Scroll up | Say "lên" (up) | — |
| Scroll down | Say "xuống" (down) | — |
| Click | Say "click" / "nhấn" | — |
| Recalibrate | Say "calibrate" / Press `R` | — |
| Quit | Say "thoát" / Press `Q` | — |

---

## Voice Commands

Voice recognition uses Google Speech-to-Text API (requires internet) with Vietnamese language (`vi-VN`).

### Eye-Gaze Mode

| Command (Vietnamese) | Action |
|----------------------|--------|
| "click" / "nhấn" / "kích" | Left click |
| "lên" | Scroll up |
| "xuống" | Scroll down |
| "hiệu chỉnh" / "calibrate" | Reset and redo calibration |
| "thoát" | Quit |

### Hand-Gesture Mode

| Command (Vietnamese) | Action |
|----------------------|--------|
| "click" / "nhấn" | Left click |
| "nhanh" | Set smooth factor to 3 (faster cursor) |
| "chậm" | Set smooth factor to 7 (smoother cursor) |
| "thoát" / "tắt" | Quit |

> **Note:** Voice commands run in a separate daemon thread and do not block the main tracking loop.

---

## Configuration & Tuning

Key parameters you may want to adjust are located at the top of each module:

### Blink Detection (`blink_detectorv2.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `EAR_THRESHOLD` | 0.20 | Initial EAR threshold (adapts dynamically) |
| `MIN_BLINK_DURATION` | 0.15s | Shorter = natural blink, ignored |
| `MAX_BLINK_DURATION` | 0.60s | Longer = fatigue/look away, ignored |
| `CLICK_COOLDOWN` | 1.20s | Minimum time between two blink-clicks |

### Calibration (`gaze_calibrator.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `SAMPLES_PER_POINT` | 45 | Frames collected per calibration point |
| `DISCARD_FIRST_N` | 20 | Frames discarded at start of each point (settling) |
| `CALIB_POINTS` | 9 points | Grid positions (normalized 0–1) |

### Hand Control (`aura_core.py`)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `PINCH_THRESHOLD` | 0.055 | Euclidean distance for pinch detection |
| `DOUBLE_CLICK_WINDOW` | 380ms | Window for second pinch to trigger double-click |
| `SCROLL_SPEED_SCALE` | 600 | Scroll velocity multiplier |
| `CAM_MARGIN_X` | (0.15, 0.85) | Active camera zone for cursor mapping |
| `CAM_MARGIN_Y` | (0.10, 0.85) | Active camera zone for cursor mapping |
| `ZOOM_DEADZONE` | 0.03 | Minimum hand spread change to trigger zoom |
| `ALTTAB_YAW_THRESH` | 12° | Head tilt angle to switch apps |
| `SCREENSHOT_HOLD_TIME` | 1.5s | How long to hold pinky for screenshot |

### Cursor Smoothing

| Mode | Method | Parameter |
|------|--------|-----------|
| Eye-Gaze | Kalman filter | `Q` (process noise) and `R` (measurement noise) in `KalmanSmoother` |
| Hand-Gesture | Exponential moving average | `smooth_factor` (3–7, adjustable by voice) |

---

## Technical Deep Dive

### Face Geometry Personalization (V4)

The V4 calibration model adds three personalization features that significantly improve accuracy across different users:

**IPD (Interpupillary Distance)** — The normalized distance between pupils relative to face width (~0.25–0.35). Users with wider-set eyes produce different iris ratios for the same gaze direction. The model learns this scaling factor during calibration.

**Kappa Angle** — The offset between the iris center and the geometric center of the eye opening. Every person has a different kappa (~5° average). Without compensating for this, gaze tracking has a systematic bias even when head pose is correct. The model learns per-user horizontal and vertical kappa offsets.

**Eye Aspect Ratio** — The height/width ratio of the eye opening. Used to normalize the EAR threshold in the blink detector for people with naturally narrower or wider eyes.

### Blink Detection Philosophy

Frame-counting blink detection is unreliable because frame rate varies (20–35 FPS depending on hardware). AuraControl uses wall-clock time:

| Eye-closed duration | Classification | Action |
|---------------------|---------------|--------|
| < 0.10s | Natural blink | Ignored |
| 0.15s – 0.60s | Intentional blink | → Click |
| > 0.60s | Fatigue / looking away | Ignored |

The EAR threshold adapts dynamically using a rolling median of the last 90 frames (~3 seconds at 30 FPS) when eyes are open.

### Kalman Filter (Eye-Gaze Mode)

A 4-state linear Kalman filter tracks `[x, y, vx, vy]` with constant-velocity model. This provides:
- **Noise rejection** — Measurement noise `R = 8.0` absorbs FaceMesh jitter
- **Prediction** — Velocity states enable smooth cursor movement between frames
- **Responsiveness** — Process noise `Q = 0.01` keeps the filter reactive

---

## Troubleshooting

**Cursor only covers part of the screen (Eye-Gaze Mode)**
- Recalibrate by pressing `R`. Make sure you look directly at each dot, not at the camera.
- Ensure your face is centered and well-lit.

**Blink detection triggers too easily / not at all**
- Adjust `EAR_THRESHOLD` in `blink_detectorv2.py`. Lower = less sensitive, higher = more sensitive.
- Ensure good lighting on your face. Shadows confuse iris detection.

**Calibration error > 150px**
- Sit at a consistent distance from the camera (~50–70cm).
- Keep your head still during calibration.
- Ensure the camera is at eye level.

**PyAudio installation fails**
- macOS: `brew install portaudio` then retry
- Linux: `sudo apt-get install portaudio19-dev`
- Windows: Try `pip install pipwin && pipwin install pyaudio`

**Voice commands not recognized**
- Requires internet (Google Speech API)
- Speak clearly after the "Mic ready" message
- Adjust `energy_threshold` if your environment is noisy

**Hand gestures misfire**
- Ensure consistent lighting
- Keep your hand 30–60cm from the camera
- Adjust `PINCH_THRESHOLD` if pinch gestures trigger too easily or not at all

**"No webcam" error**
- Check that no other application is using the camera
- Try changing `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)` if you have multiple cameras

---

## Contributing

Contributions are welcome! Here's how to get started:

### Development Workflow

1. **Fork** the repository
2. **Clone** your fork locally
3. **Create a branch** for your feature or fix:
   ```bash
   git checkout -b feature/your-feature-name
   ```
4. **Make changes** and test thoroughly with your webcam
5. **Commit** with clear, descriptive messages:
   ```bash
   git commit -m "feat: add Linux volume control support"
   ```
6. **Push** to your fork and open a **Pull Request**

### Commit Convention

We use [Conventional Commits](https://www.conventionalcommits.org/):

| Prefix | Use for |
|--------|---------|
| `feat:` | New features or gestures |
| `fix:` | Bug fixes |
| `refactor:` | Code restructuring without behavior change |
| `docs:` | Documentation updates |
| `perf:` | Performance improvements |
| `test:` | Adding or updating tests |

### Areas Where Help Is Needed

- **Cross-platform volume control** — Currently macOS only (`osascript`). Need implementations for Windows (`pycaw` or `nircmd`) and Linux (`pactl` / `amixer`).
- **Drag-and-drop gesture** — Design and implement a gesture for click-hold-drag.
- **Multi-monitor support** — Calibration and cursor mapping across multiple displays.
- **Configuration file** — Move hardcoded thresholds to a YAML/JSON config file.
- **Unit tests** — Especially for `BlinkDetector`, `FaceGeometry`, and gesture detection logic.
- **GUI settings panel** — A simple overlay or tray icon for adjusting parameters at runtime.

### Code Style

- Python 3.9+ with type hints where practical
- Docstrings for all public classes and functions
- Keep gesture detection functions pure where possible (take landmarks in, return action out)

---

## Roadmap

- [ ] Cross-platform volume control (Windows + Linux)
- [ ] Drag-and-drop gesture
- [ ] Multi-monitor calibration
- [ ] Config file for all thresholds
- [ ] GUI settings overlay
- [ ] Combined mode (eye-gaze + hand gestures simultaneously)
- [ ] Accessibility mode presets (high sensitivity, reduced gestures)
- [ ] Performance profiling and optimization for lower-end hardware

---

## License

This project is currently unlicensed. Please add a `LICENSE` file before distributing.

---

## Acknowledgments

- [MediaPipe](https://mediapipe.dev/) — Face mesh and hand tracking
- [OpenCV](https://opencv.org/) — Computer vision and camera handling
- [PyAutoGUI](https://pyautogui.readthedocs.io/) — Cross-platform mouse/keyboard automation
- [SpeechRecognition](https://pypi.org/project/SpeechRecognition/) — Voice command interface via Google STT
