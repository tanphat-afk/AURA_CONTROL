"""
gestures/volume.py — Volume control gesture
=============================================
ON   : Hold pinch >= 2 seconds
ADJUST: Distance between thumb + index = volume level
OFF  : Hold pinch >= 1 second while active

Uses platform_utils for cross-platform volume control.
"""

import math
import time
import cv2
import numpy as np
import logging

from config import cfg
from platform_utils import get_volume, set_volume

logger = logging.getLogger("aura.gestures.volume")

_volume_state = {
    "active":        False,
    "anchor_dist":   None,
    "anchor_vol":    None,
    "last_update":   0.0,
    "last_toggle":   0.0,
    "toggle_cd":     1.5,
    "current_vol":   None,
    "closing":       False,
}

_long_pinch_since = None


def check_volume(lm, img, w_cam: int, h_cam: int) -> str | float | None:
    """
    Detect volume control gesture.

    Args:
        lm: hand landmarks
        img: camera frame
        w_cam, h_cam: frame dimensions

    Returns:
        'toggle_on'  — volume mode just enabled
        'toggle_off' — volume mode just disabled
        float        — new volume level (0-100)
        None         — nothing happened
    """
    if not cfg.enable_volume:
        return None

    now   = time.time()
    thumb = lm[4]
    index = lm[8]
    d     = math.hypot(thumb.x - index.x, thumb.y - index.y)

    global _long_pinch_since

    # ── ON: long pinch when NOT active ──────────────────────────────────
    if not _volume_state["active"]:
        is_pinching = d < cfg.pinch_threshold
        if is_pinching:
            if _long_pinch_since is None:
                _long_pinch_since = now
            held = now - _long_pinch_since

            # Progress bar
            px  = int(index.x * w_cam)
            py  = int(index.y * h_cam) - 18
            prog = min(1.0, held / cfg.volume_long_pinch_time)
            bw  = 60
            cv2.rectangle(img, (px - bw // 2, py), (px + bw // 2, py + 8), (40, 40, 40), -1)
            cv2.rectangle(img, (px - bw // 2, py),
                          (px - bw // 2 + int(bw * prog), py + 8), (0, 200, 255), -1)
            cv2.putText(img, "VOL", (px - 14, py - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 200, 255), 1)

            if (held >= cfg.volume_long_pinch_time
                    and now - _volume_state["last_toggle"] > _volume_state["toggle_cd"]):
                _long_pinch_since            = None
                _volume_state["last_toggle"] = now
                cur_vol = get_volume()  # Cross-platform!
                _volume_state["active"]      = True
                _volume_state["anchor_dist"] = d
                _volume_state["anchor_vol"]  = cur_vol
                _volume_state["current_vol"] = cur_vol
                logger.info(f"Volume Mode: ON (vol={cur_vol})")
                return "toggle_on"
        else:
            _long_pinch_since = None
        return None

    # ── OFF: pinch → freeze volume → count 1s ──────────────────────────
    D_FREEZE = 0.09

    if d < D_FREEZE:
        if not _volume_state["closing"]:
            _volume_state["closing"] = True
            if _volume_state["current_vol"] is not None:
                set_volume(_volume_state["current_vol"])  # Cross-platform!

        if _long_pinch_since is None:
            _long_pinch_since = now

        held = now - _long_pinch_since

        # Red progress bar
        px   = int(index.x * w_cam)
        py   = int(index.y * h_cam) - 18
        prog = min(1.0, held / 1.0)
        bw   = 60
        cv2.rectangle(img, (px - bw // 2, py), (px + bw // 2, py + 8), (40, 40, 40), -1)
        cv2.rectangle(img, (px - bw // 2, py),
                      (px - bw // 2 + int(bw * prog), py + 8), (0, 80, 255), -1)
        cv2.putText(img, "OFF", (px - 14, py - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 80, 255), 1)

        if held >= 1.0:
            _long_pinch_since            = None
            _volume_state["active"]      = False
            _volume_state["closing"]     = False
            _volume_state["anchor_dist"] = None
            _volume_state["anchor_vol"]  = None
            _volume_state["last_toggle"] = now
            logger.info("Volume Mode: OFF")
            return "toggle_off"

        # Bar locked at frozen level
        cur = _volume_state["current_vol"] or 0
        _draw_volume_bar(img, w_cam, h_cam, cur, locked=True)
        return None

    else:
        _long_pinch_since        = None
        _volume_state["closing"] = False

    # ── ADJUST ───────────────────────────────────────────────────────
    if _volume_state["closing"]:
        return None

    D_MIN = 0.04
    D_MAX = 0.22
    new_vol = int(np.interp(d, [D_MIN, D_MAX], [0, 100]))
    new_vol = max(0, min(100, new_vol))

    if now - _volume_state["last_update"] < cfg.volume_update_interval:
        new_vol = _volume_state["current_vol"] or 0
    else:
        set_volume(new_vol)  # Cross-platform!
        _volume_state["current_vol"] = new_vol
        _volume_state["last_update"] = now

    _draw_volume_bar(img, w_cam, h_cam, new_vol)
    return float(new_vol)


def _draw_volume_bar(img, w_cam: int, h_cam: int, vol: int, locked: bool = False):
    """Draw volume bar on the right side of the camera frame."""
    bar_h = int(vol / 100 * 120)
    bx    = w_cam - 40
    color = (0, 80, 255) if locked else ((0, 200, 100) if vol < 80 else (0, 80, 255))
    cv2.rectangle(img, (bx, h_cam - 20), (bx + 20, h_cam - 140), (50, 50, 50), -1)
    cv2.rectangle(img, (bx, h_cam - 20), (bx + 20, h_cam - 20 - bar_h), color, -1)
    cv2.putText(img, f"{vol}%", (bx - 12, h_cam - 148),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)


def is_active() -> bool:
    return _volume_state["active"]


def get_current_vol() -> int | None:
    return _volume_state["current_vol"]