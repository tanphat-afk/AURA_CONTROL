"""
gestures/alttab.py — App Switcher (Alt+Tab)
=============================================
OPEN   : Wave hand quickly
SWITCH : Tilt head right/left (head yaw)
SELECT : Make a fist
AUTO   : Auto-exit after 5 seconds of inactivity
"""

import time
import cv2
import pyautogui
import logging

from config import cfg
from platform_utils import get_alt_key

logger = logging.getLogger("aura.gestures.alttab")

ALT_KEY = get_alt_key()

_alttab_state = {
    "active":      False,
    "last_tab":    0.0,
    "last_action": 0.0,
    "tab_count":   0,
    "yaw_neutral": None,
}

# ── Wave detection ────────────────────────────────────────────────────────────
_wave_buf = []
WAVE_WINDOW   = 0.4
WAVE_MIN_DIST = 0.18
WAVE_COOLDOWN = 1.0
_last_wave_time = 0.0


def _detect_wave(lm) -> bool:
    """Detect hand wave: rapid horizontal wrist movement."""
    global _last_wave_time
    now = time.time()

    if now - _last_wave_time < WAVE_COOLDOWN:
        return False

    x = lm[0].x
    _wave_buf.append((now, x))

    while _wave_buf and now - _wave_buf[0][0] > WAVE_WINDOW:
        _wave_buf.pop(0)

    if len(_wave_buf) < 3:
        return False

    xs    = [p[1] for p in _wave_buf]
    delta = max(xs) - min(xs)

    if delta >= WAVE_MIN_DIST:
        _last_wave_time = now
        _wave_buf.clear()
        return True

    return False


def _fist_closed(lm) -> bool:
    """True when all fingers are curled (fist closed)."""
    return (lm[8].y  > lm[6].y  and
            lm[12].y > lm[10].y and
            lm[16].y > lm[14].y and
            lm[20].y > lm[18].y)


def check_alttab(lm, yaw_deg: float, img, w_cam: int, h_cam: int) -> str | None:
    """
    Detect App Switcher gesture.

    Args:
        lm: hand landmarks
        yaw_deg: head yaw angle (+ = right, - = left)
        img: camera frame
        w_cam, h_cam: frame dimensions

    Returns:
        'open'    — app switcher just opened
        'next'    — switched to next app
        'prev'    — switched to previous app
        'confirm' — app selected
        'timeout' — auto-exited
        None      — nothing happened
    """
    if not cfg.enable_alttab:
        return None

    now = time.time()

    # Auto-timeout
    if (_alttab_state["active"]
            and now - _alttab_state["last_action"] > cfg.alttab_timeout):
        pyautogui.keyUp(ALT_KEY)
        _alttab_state["active"]      = False
        _alttab_state["yaw_neutral"] = None
        logger.info("Alt+Tab: timeout")
        return "timeout"

    # Fist → Confirm
    if _alttab_state["active"] and _fist_closed(lm):
        pyautogui.keyUp(ALT_KEY)
        _alttab_state["active"]      = False
        _alttab_state["yaw_neutral"] = None
        logger.info("Alt+Tab: App selected")
        return "confirm"

    # Wave hand → OPEN
    if _detect_wave(lm) and not _alttab_state["active"]:
        _alttab_state["active"]      = True
        _alttab_state["last_action"] = now
        _alttab_state["tab_count"]   = 0
        _alttab_state["yaw_neutral"] = yaw_deg
        pyautogui.keyDown(ALT_KEY)
        pyautogui.press("tab")
        _alttab_state["tab_count"] = 1
        logger.info(f"Alt+Tab: OPEN (yaw neutral={yaw_deg:.1f}°)")
        return "open"

    # Active → use head pose to switch apps
    if _alttab_state["active"]:
        _alttab_state["last_action"] = now

        if _alttab_state["yaw_neutral"] is None:
            _alttab_state["yaw_neutral"] = yaw_deg
            return None

        delta_yaw = yaw_deg - _alttab_state["yaw_neutral"]

        if abs(delta_yaw) > cfg.alttab_yaw_thresh:
            if now - _alttab_state["last_tab"] < cfg.alttab_tab_interval:
                return None

            if delta_yaw > 0:
                pyautogui.press("tab")
                _alttab_state["tab_count"] += 1
                result = "next"
            else:
                pyautogui.hotkey("shift", "tab")
                _alttab_state["tab_count"] = max(0, _alttab_state["tab_count"] - 1)
                result = "prev"

            _alttab_state["last_tab"]    = now
            _alttab_state["yaw_neutral"] = yaw_deg
            logger.debug(f"{'→ Next' if result == 'next' else '← Prev'} (#{_alttab_state['tab_count']})")
            return result

        # Direction indicator
        mid_x = w_cam // 2
        mid_y = 40
        if delta_yaw > cfg.alttab_yaw_thresh * 0.4:
            cv2.arrowedLine(img, (mid_x - 30, mid_y), (mid_x + 30, mid_y),
                            (255, 140, 0), 2, tipLength=0.4)
        elif delta_yaw < -cfg.alttab_yaw_thresh * 0.4:
            cv2.arrowedLine(img, (mid_x + 30, mid_y), (mid_x - 30, mid_y),
                            (255, 140, 0), 2, tipLength=0.4)

    return None


def is_active() -> bool:
    return _alttab_state["active"]


def get_tab_count() -> int:
    return _alttab_state["tab_count"]