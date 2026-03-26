"""
gestures/pinch.py — Pinch click detection
==========================================
Single click : pinch thumb + index finger
Double click : pinch twice quickly
Right click  : pinch thumb + MIDDLE finger
"""

import math
import time
import threading
import pyautogui
import logging

from config import cfg

logger = logging.getLogger("aura.gestures.pinch")

# ── PINCH STATE (Single + Double Click) ───────────────────────────────────────

_pinch_state = {
    "last_close_time": 0.0,
    "was_open":        True,
    "pending_timer":   None,
    "last_fire_time":  0.0,
}


def _fire_single():
    """Timer callback — fire single click if no second pinch detected."""
    _pinch_state["pending_timer"] = None
    _pinch_state["last_fire_time"] = time.time()
    pyautogui.click()
    logger.debug("Single click!")


def check_pinch(landmarks) -> str | None:
    """
    Detect single / double click from thumb + index finger pinch.

    Args:
        landmarks: hand_landmarks.landmark from MediaPipe Hands

    Returns:
        'single' — when single click fires (after delay)
        'double' — when double click fires
        None     — nothing happened
    """
    if not cfg.enable_pinch_click:
        return None

    thumb = landmarks[4]
    index = landmarks[8]
    d     = math.hypot(thumb.x - index.x, thumb.y - index.y)
    now   = time.time()
    is_closed = d < cfg.pinch_threshold

    # Detect EDGE: open → closed
    if is_closed and _pinch_state["was_open"]:
        _pinch_state["was_open"] = False

        # Cooldown after the most recent click
        if now - _pinch_state["last_fire_time"] < cfg.after_click_cooldown:
            return None

        # Debounce: two closes too close together
        pinch_close_gap = 0.12
        if now - _pinch_state["last_close_time"] < pinch_close_gap:
            return None

        time_since_last = now - _pinch_state["last_close_time"]
        _pinch_state["last_close_time"] = now

        if _pinch_state["pending_timer"] is not None:
            # Timer already waiting → second pinch → DOUBLE CLICK
            _pinch_state["pending_timer"].cancel()
            _pinch_state["pending_timer"] = None
            _pinch_state["last_fire_time"] = now
            pyautogui.doubleClick()
            logger.debug("Double click!")
            return "double"

        elif time_since_last <= cfg.double_click_window:
            # Second pinch arrived very fast (before timer was set)
            _pinch_state["last_fire_time"] = now
            pyautogui.doubleClick()
            logger.debug("Double click (fast)!")
            return "double"

        else:
            # First pinch → set timer waiting for second pinch
            t = threading.Timer(cfg.double_click_window, _fire_single)
            t.daemon = True
            t.start()
            _pinch_state["pending_timer"] = t
            return None  # Nothing fired yet, waiting for timer

    elif not is_closed:
        _pinch_state["was_open"] = True

    return None


# ── RIGHT CLICK ───────────────────────────────────────────────────────────────

_last_right_time = 0.0


def check_right_click(landmarks) -> bool:
    """
    Right click = pinch thumb (4) + MIDDLE finger (12).
    Only fires when index finger is NOT pinching (avoids conflict).

    Returns:
        True if right click fired, False otherwise.
    """
    if not cfg.enable_right_click:
        return False

    global _last_right_time
    thumb  = landmarks[4]
    middle = landmarks[12]

    d   = math.hypot(thumb.x - middle.x, thumb.y - middle.y)
    now = time.time()

    if d < cfg.right_click_threshold and (now - _last_right_time) > cfg.right_click_cooldown:
        # Ensure index finger is not pinching
        index = landmarks[8]
        d_left = math.hypot(thumb.x - index.x, thumb.y - index.y)
        if d_left > cfg.right_click_threshold:
            _last_right_time = now
            pyautogui.rightClick()
            logger.debug(f"Right click! (d={d:.3f})")
            return True
    return False


# ── UTILITY ───────────────────────────────────────────────────────────────────

def get_pinch_distance(landmarks) -> float:
    """Returns the distance between thumb and index finger."""
    thumb = landmarks[4]
    index = landmarks[8]
    return math.hypot(thumb.x - index.x, thumb.y - index.y)

def is_pinch_pending() -> bool:
    """True if waiting on the timer for a single click."""
    return _pinch_state["pending_timer"] is not None