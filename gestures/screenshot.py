"""
gestures/screenshot.py — Screenshot gesture
=============================================
Raise pinky finger (landmark 20) + hold 1.5 seconds → take screenshot.
Other fingers must be curled to avoid accidental activation.
"""

import time
import cv2
import pyautogui
import logging

from config import cfg
from platform_utils import get_screenshot_path

logger = logging.getLogger("aura.gestures.screenshot")

_screenshot_state = {
    "pinky_up_since": None,
    "last_shot":      0.0,
}


def check_screenshot(lm, img, w_cam: int, h_cam: int) -> str | None:
    """
    Detect screenshot gesture.

    Args:
        lm: hand landmarks
        img: camera frame
        w_cam, h_cam: frame dimensions

    Returns:
        'shot'    — screenshot just taken
        'holding' — pinky held but not long enough yet
        None      — not active
    """
    if not cfg.enable_screenshot:
        return None

    pinky_tip = lm[20]
    pinky_pip = lm[18]
    ring_tip  = lm[16]
    ring_pip  = lm[14]
    mid_tip   = lm[12]
    mid_pip   = lm[10]

    # Pinky must be extended (tip above pip)
    pinky_up = pinky_tip.y < pinky_pip.y

    # Ring and middle fingers must be curled → intentional gesture
    ring_down   = ring_tip.y > ring_pip.y
    middle_down = mid_tip.y  > mid_pip.y

    now = time.time()

    if pinky_up and ring_down and middle_down:
        if _screenshot_state["pinky_up_since"] is None:
            _screenshot_state["pinky_up_since"] = now

        held = now - _screenshot_state["pinky_up_since"]

        # Progress bar
        px = int(pinky_tip.x * w_cam)
        py = int(pinky_tip.y * h_cam)
        progress = min(1.0, held / cfg.screenshot_hold_time)
        bar_w    = 60
        bar_x    = px - bar_w // 2
        cv2.rectangle(img, (bar_x, py + 14), (bar_x + bar_w, py + 22),
                      (60, 60, 60), -1)
        cv2.rectangle(img, (bar_x, py + 14),
                      (bar_x + int(bar_w * progress), py + 22),
                      (0, 255, 180), -1)
        cv2.circle(img, (px, py), 10, (0, 255, 180), 2)

        # Held long enough → take screenshot
        if (held >= cfg.screenshot_hold_time
                and now - _screenshot_state["last_shot"] > cfg.screenshot_cooldown):
            _screenshot_state["pinky_up_since"] = None
            _screenshot_state["last_shot"]      = now

            path = get_screenshot_path()  # Cross-platform path!
            shot = pyautogui.screenshot()
            shot.save(path)
            logger.info(f"Screenshot → {path}")
            return "shot"

        return "holding"

    else:
        _screenshot_state["pinky_up_since"] = None
        return None