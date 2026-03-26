"""
gestures/scroll.py — Scroll mode (triple pinch toggle)
=======================================================
ON/OFF: Pinch 3 times quickly (< 0.8s)
WHEN ON: Move hand up/down to scroll
"""

import math
import time
import pyautogui
import logging

from config import cfg

logger = logging.getLogger("aura.gestures.scroll")

_scroll_state = {
    "active":          False,
    "anchor_y":        None,
    "last_scroll":     0.0,
    "pinch_times":     [],
    "was_open":        True,
    "last_toggle":     0.0,
    "toggle_cooldown": 0.8,
}


def check_scroll(landmarks, norm_y: float) -> str | None:
    """
    Call every frame.

    Args:
        landmarks: hand landmarks
        norm_y: normalized Y position [0,1] of index finger

    Returns:
        'toggle_on'  — scroll mode just enabled
        'toggle_off' — scroll mode just disabled
        'up'         — scrolling up
        'down'       — scrolling down
        None         — nothing happened
    """
    if not cfg.enable_scroll:
        return None

    thumb = landmarks[4]
    index = landmarks[8]
    d     = math.hypot(thumb.x - index.x, thumb.y - index.y)
    now   = time.time()
    is_closed = d < cfg.pinch_threshold

    # Detect EDGE open→closed to count pinches
    if is_closed and _scroll_state["was_open"]:
        _scroll_state["was_open"] = False
        _scroll_state["pinch_times"].append(now)
        # Keep only the 3 most recent pinches within the time window
        _scroll_state["pinch_times"] = [
            t for t in _scroll_state["pinch_times"]
            if now - t <= cfg.triple_pinch_window
        ][-3:]

        # 3 pinches detected → TOGGLE
        if (len(_scroll_state["pinch_times"]) == 3
                and now - _scroll_state["last_toggle"] > _scroll_state["toggle_cooldown"]):
            _scroll_state["pinch_times"] = []
            _scroll_state["last_toggle"] = now

            if not _scroll_state["active"]:
                _scroll_state["active"]   = True
                _scroll_state["anchor_y"] = norm_y
                logger.info("Scroll Mode: ON")
                return "toggle_on"
            else:
                _scroll_state["active"]   = False
                _scroll_state["anchor_y"] = None
                logger.info("Scroll Mode: OFF")
                return "toggle_off"

    elif not is_closed:
        _scroll_state["was_open"] = True

    # Scroll logic when active
    if _scroll_state["active"]:
        if _scroll_state["anchor_y"] is None:
            _scroll_state["anchor_y"] = norm_y
            return None

        delta_y = norm_y - _scroll_state["anchor_y"]
        if abs(delta_y) < cfg.scroll_deadzone:
            return None
        if now - _scroll_state["last_scroll"] < cfg.scroll_interval:
            return None

        scroll_amount = int(-delta_y * cfg.scroll_speed_scale)
        if scroll_amount == 0:
            return None

        pyautogui.scroll(scroll_amount)
        _scroll_state["last_scroll"] = now
        _scroll_state["anchor_y"]    = norm_y
        return "up" if scroll_amount > 0 else "down"

    return None


@property
def is_active() -> bool:
    return _scroll_state["active"]