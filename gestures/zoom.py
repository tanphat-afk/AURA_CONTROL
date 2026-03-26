"""
gestures/zoom.py — Two-hand zoom
=================================
Raise 2 hands → measure distance between index fingers
Spread apart = Zoom In  (Cmd/Ctrl + =)
Bring together = Zoom Out (Cmd/Ctrl + -)
"""

import math
import time
import cv2
import pyautogui
import logging

from config import cfg
from platform_utils import get_mod_key

logger = logging.getLogger("aura.gestures.zoom")

_zoom_state = {
    "active":       False,
    "anchor_dist":  None,
    "last_zoom":    0.0,
}

MOD = get_mod_key()


def check_zoom(hand_list, img, w_cam: int, h_cam: int) -> str | None:
    """
    Detect zoom gesture from 2 hands.

    Args:
        hand_list: list of all hand_landmarks
        img: camera frame (for drawing indicators)
        w_cam, h_cam: frame dimensions

    Returns:
        'start' — zoom mode just started
        'in'    — zoom in
        'out'   — zoom out
        None    — nothing happened
    """
    if not cfg.enable_zoom:
        return None

    if len(hand_list) != 2:
        if _zoom_state["active"]:
            _zoom_state["active"]      = False
            _zoom_state["anchor_dist"] = None
            logger.info("Zoom Mode: OFF")
        return None

    tip0 = hand_list[0].landmark[8]
    tip1 = hand_list[1].landmark[8]
    dist = math.hypot(tip0.x - tip1.x, tip0.y - tip1.y)

    # Draw line connecting the two index fingers
    p0 = (int(tip0.x * w_cam), int(tip0.y * h_cam))
    p1 = (int(tip1.x * w_cam), int(tip1.y * h_cam))
    cv2.line(img, p0, p1, (0, 255, 200), 2)
    cv2.circle(img, p0, 8, (0, 255, 200), -1)
    cv2.circle(img, p1, 8, (0, 255, 200), -1)

    now = time.time()

    if not _zoom_state["active"]:
        _zoom_state["active"]      = True
        _zoom_state["anchor_dist"] = dist
        logger.info(f"Zoom Mode: ON (dist={dist:.3f})")
        return "start"

    delta = dist - _zoom_state["anchor_dist"]

    if abs(delta) < cfg.zoom_deadzone:
        return None
    if now - _zoom_state["last_zoom"] < cfg.zoom_interval:
        return None

    steps = max(1, int(abs(delta) * cfg.zoom_speed_scale))

    if delta > 0:
        for _ in range(steps):
            pyautogui.hotkey(MOD, "=")
        _zoom_state["last_zoom"]   = now
        _zoom_state["anchor_dist"] = dist
        cv2.putText(img, f"ZOOM IN  x{steps}", (w_cam // 2 - 70, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 200), 2)
        return "in"
    else:
        for _ in range(steps):
            pyautogui.hotkey(MOD, "-")
        _zoom_state["last_zoom"]   = now
        _zoom_state["anchor_dist"] = dist
        cv2.putText(img, f"ZOOM OUT x{steps}", (w_cam // 2 - 80, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 200, 255), 2)
        return "out"


def is_active() -> bool:
    return _zoom_state["active"]