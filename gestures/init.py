"""
gestures/ — Gesture detection modules
======================================
Each gesture is in its own file for easy maintenance and testing.

Usage:
    from gestures.pinch import check_pinch
    from gestures.scroll import check_scroll
    from gestures.zoom import check_zoom
    from gestures.alttab import check_alttab
    from gestures.volume import check_volume
    from gestures.screenshot import check_screenshot
"""

from gestures.pinch import check_pinch, check_right_click
from gestures.scroll import check_scroll
from gestures.zoom import check_zoom
from gestures.alttab import check_alttab
from gestures.volume import check_volume
from gestures.screenshot import check_screenshot

__all__ = [
    "check_pinch",
    "check_right_click",
    "check_scroll",
    "check_zoom",
    "check_alttab",
    "check_volume",
    "check_screenshot",
]