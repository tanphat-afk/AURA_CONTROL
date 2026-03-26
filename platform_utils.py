"""
platform_utils.py — Cross-platform utilities
=============================================
Provides a unified API for volume control and hotkeys
on macOS, Windows, and Linux.

Why this module exists:
  - Old code used osascript → only worked on macOS
  - Each OS has a different way to control volume/hotkeys
  - This module hides those differences → the rest of the app
    only needs to call get_volume() / set_volume() / get_mod_key()

Supported platforms:
  macOS   : osascript (built-in)
  Windows : pycaw (pip install) or nircmd (fallback)
  Linux   : pactl (PulseAudio) or amixer (ALSA fallback)
"""

import platform
import subprocess
import logging

logger = logging.getLogger("aura.platform")

SYSTEM = platform.system()  # "Darwin", "Windows", "Linux"


# ══════════════════════════════════════════════════════════════════════════════
# MODIFIER KEY — used for hotkeys (Zoom, Alt+Tab, etc.)
# ══════════════════════════════════════════════════════════════════════════════

def get_mod_key() -> str:
    """Returns the primary modifier key for the OS.
    macOS: 'command', Windows/Linux: 'ctrl'
    """
    return "command" if SYSTEM == "Darwin" else "ctrl"


def get_alt_key() -> str:
    """Returns the Alt/Option key for Alt+Tab.
    macOS: 'command', Windows/Linux: 'alt'
    """
    return "command" if SYSTEM == "Darwin" else "alt"


# ══════════════════════════════════════════════════════════════════════════════
# VOLUME CONTROL
# ══════════════════════════════════════════════════════════════════════════════

def get_volume() -> int:
    """
    Get current system volume (0–100).
    Returns 50 if unable to read.
    """
    try:
        if SYSTEM == "Darwin":
            return _get_volume_macos()
        elif SYSTEM == "Windows":
            return _get_volume_windows()
        elif SYSTEM == "Linux":
            return _get_volume_linux()
        else:
            logger.warning(f"Unsupported OS for volume: {SYSTEM}")
            return 50
    except Exception as e:
        logger.error(f"Error reading volume: {e}")
        return 50


def set_volume(vol: int) -> None:
    """
    Set system volume (0–100).
    Clamps value to [0, 100] automatically.
    """
    vol = max(0, min(100, int(vol)))
    try:
        if SYSTEM == "Darwin":
            _set_volume_macos(vol)
        elif SYSTEM == "Windows":
            _set_volume_windows(vol)
        elif SYSTEM == "Linux":
            _set_volume_linux(vol)
        else:
            logger.warning(f"Unsupported OS for volume: {SYSTEM}")
    except Exception as e:
        logger.error(f"Error setting volume: {e}")


# ── macOS ─────────────────────────────────────────────────────────────────────

def _get_volume_macos() -> int:
    out = subprocess.check_output(
        ["osascript", "-e", "output volume of (get volume settings)"],
        stderr=subprocess.DEVNULL,
        timeout=2
    )
    return int(out.strip())


def _set_volume_macos(vol: int) -> None:
    subprocess.run(
        ["osascript", "-e", f"set volume output volume {vol}"],
        stderr=subprocess.DEVNULL,
        timeout=2
    )


# ── Windows ───────────────────────────────────────────────────────────────────
#
# Priority 1: pycaw (Python library, most accurate)
# Priority 2: nircmd (command-line tool, no Python package needed)
# Fallback  : PowerShell (always available on Windows 10+)

_pycaw_available = None  # Cache import result


def _check_pycaw() -> bool:
    global _pycaw_available
    if _pycaw_available is None:
        try:
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            from comtypes import CLSCTX_ALL
            from ctypes import cast, POINTER
            _pycaw_available = True
        except ImportError:
            _pycaw_available = False
            logger.info("pycaw not available — using PowerShell fallback for volume")
    return _pycaw_available


def _get_volume_windows() -> int:
    if _check_pycaw():
        return _get_volume_pycaw()
    return _get_volume_powershell()


def _set_volume_windows(vol: int) -> None:
    if _check_pycaw():
        _set_volume_pycaw(vol)
    else:
        _set_volume_powershell(vol)


def _get_volume_pycaw() -> int:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    from ctypes import cast, POINTER

    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    # GetMasterVolumeLevelScalar returns 0.0–1.0
    level = volume.GetMasterVolumeLevelScalar()
    return int(round(level * 100))


def _set_volume_pycaw(vol: int) -> None:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    from ctypes import cast, POINTER

    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    volume.SetMasterVolumeLevelScalar(vol / 100.0, None)


def _get_volume_powershell() -> int:
    """Fallback: use PowerShell — slower but always available."""
    try:
        result = subprocess.check_output(
            ["powershell", "-Command",
             "(Get-AudioDevice -PlaybackVolume).Replace('%','')"],
            stderr=subprocess.DEVNULL,
            timeout=3
        )
        return int(result.strip())
    except Exception:
        # Last resort fallback
        logger.warning("PowerShell volume failed — returning 50")
        return 50


def _set_volume_powershell(vol: int) -> None:
    try:
        # Use nircmd if available
        subprocess.run(
            ["nircmd", "setsysvolume", str(int(vol / 100 * 65535))],
            stderr=subprocess.DEVNULL,
            timeout=2
        )
    except FileNotFoundError:
        # nircmd not available — use PowerShell
        try:
            subprocess.run(
                ["powershell", "-Command",
                 f"Set-AudioDevice -PlaybackVolume {vol}"],
                stderr=subprocess.DEVNULL,
                timeout=3
            )
        except Exception as e:
            logger.error(f"Windows set_volume failed: {e}")


# ── Linux ─────────────────────────────────────────────────────────────────────
#
# Priority 1: pactl (PulseAudio / PipeWire — most common)
# Priority 2: amixer (ALSA — always available)

_linux_audio_backend = None  # "pactl" | "amixer" | None


def _detect_linux_backend() -> str:
    global _linux_audio_backend
    if _linux_audio_backend is not None:
        return _linux_audio_backend

    # Try pactl first (PulseAudio / PipeWire)
    try:
        subprocess.run(
            ["pactl", "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2
        )
        _linux_audio_backend = "pactl"
        logger.info("Linux audio backend: pactl (PulseAudio/PipeWire)")
        return "pactl"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    # Fallback: amixer (ALSA)
    try:
        subprocess.run(
            ["amixer", "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2
        )
        _linux_audio_backend = "amixer"
        logger.info("Linux audio backend: amixer (ALSA)")
        return "amixer"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    _linux_audio_backend = "none"
    logger.warning("Neither pactl nor amixer found — volume unavailable")
    return "none"


def _get_volume_linux() -> int:
    backend = _detect_linux_backend()

    if backend == "pactl":
        out = subprocess.check_output(
            ["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
            stderr=subprocess.DEVNULL,
            timeout=2
        ).decode()
        # Output format: "Volume: front-left: 42000 /  64% / ..."
        for part in out.split("/"):
            part = part.strip()
            if part.endswith("%"):
                return int(part.replace("%", ""))
        return 50

    elif backend == "amixer":
        out = subprocess.check_output(
            ["amixer", "sget", "Master"],
            stderr=subprocess.DEVNULL,
            timeout=2
        ).decode()
        # Output format: "... [75%] [on]"
        import re
        match = re.search(r"\[(\d+)%\]", out)
        if match:
            return int(match.group(1))
        return 50

    return 50


def _set_volume_linux(vol: int) -> None:
    backend = _detect_linux_backend()

    if backend == "pactl":
        subprocess.run(
            ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{vol}%"],
            stderr=subprocess.DEVNULL,
            timeout=2
        )
    elif backend == "amixer":
        subprocess.run(
            ["amixer", "sset", "Master", f"{vol}%"],
            stderr=subprocess.DEVNULL,
            timeout=2
        )


# ══════════════════════════════════════════════════════════════════════════════
# SCREENSHOT PATH
# ══════════════════════════════════════════════════════════════════════════════

import os
import datetime


def get_screenshot_path() -> str:
    """
    Returns the appropriate screenshot save path for the OS.
    macOS/Linux: ~/Desktop/screenshot_YYYYMMDD_HHMMSS.png
    Windows    : ~/Pictures/Screenshots/screenshot_YYYYMMDD_HHMMSS.png
    """
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"screenshot_{ts}.png"

    if SYSTEM == "Windows":
        folder = os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")
    else:
        folder = os.path.join(os.path.expanduser("~"), "Desktop")

    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, filename)


# ══════════════════════════════════════════════════════════════════════════════
# CAMERA UTILS
# ══════════════════════════════════════════════════════════════════════════════

def check_camera(index: int = 0) -> bool:
    """
    Check if a camera is available.
    Returns True if it can be opened, False otherwise.
    """
    import cv2
    cap = cv2.VideoCapture(index)
    if cap.isOpened():
        cap.release()
        return True
    return False


def check_microphone() -> bool:
    """
    Check if a microphone is available.
    """
    try:
        import speech_recognition as sr
        mic = sr.Microphone()
        with mic as source:
            pass  # No error = mic OK
        return True
    except (OSError, AttributeError, ImportError):
        return False


# ══════════════════════════════════════════════════════════════════════════════
# SYSTEM INFO (debug)
# ══════════════════════════════════════════════════════════════════════════════

def system_info() -> dict:
    """Returns system information for debugging."""
    import sys
    info = {
        "os": SYSTEM,
        "os_version": platform.version(),
        "python": sys.version,
        "machine": platform.machine(),
    }

    # Screen size
    try:
        import pyautogui
        info["screen"] = f"{pyautogui.size()[0]}x{pyautogui.size()[1]}"
    except Exception:
        info["screen"] = "unknown"

    # Camera
    info["camera"] = check_camera()

    # Audio backend (Linux)
    if SYSTEM == "Linux":
        info["audio_backend"] = _detect_linux_backend()

    return info
