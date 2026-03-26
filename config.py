"""
config.py — Centralized configuration system
=============================================
Replaces all hardcoded constants scattered throughout the code.

Usage:
    from config import cfg

    # Read a value (auto-loaded from config.json)
    threshold = cfg.pinch_threshold
    cooldown  = cfg.blink_click_cooldown

    # Change at runtime (auto-saved)
    cfg.smooth_factor = 3
    cfg.save()

    # Reset to defaults
    cfg.reset()

Config file location:
    ~/.auracontrol/config.json

If the file does not exist → creates it with default values.
If the file is corrupted → resets to defaults and notifies.
"""

import json
import os
import logging
from dataclasses import dataclass, field, asdict
from typing import Tuple

logger = logging.getLogger("aura.config")

# Config directory
CONFIG_DIR  = os.path.join(os.path.expanduser("~"), ".auracontrol")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


@dataclass
class AuraConfig:
    """
    All tunable parameters for AuraControl.
    Organized into clear groups.
    """

    # ── GENERAL ────────────────────────────────────────────────────────────
    mode: str = "hand"                  # "hand" | "eye" | "both"
    smooth_factor: int = 5              # Cursor smoothing (3=fast, 7=smooth)
    camera_index: int = 0               # Webcam index (0 = default)

    # ── HAND GESTURE — PINCH CLICK ─────────────────────────────────────────
    pinch_threshold: float = 0.055      # Max distance to detect a pinch
    double_click_window: float = 0.38   # Time window for double click (seconds)
    after_click_cooldown: float = 0.55  # Cooldown after each click

    # ── HAND GESTURE — RIGHT CLICK ─────────────────────────────────────────
    right_click_threshold: float = 0.055
    right_click_cooldown: float = 0.6

    # ── HAND GESTURE — SCROLL ──────────────────────────────────────────────
    scroll_speed_scale: int = 600       # Scroll speed (higher = faster)
    scroll_deadzone: float = 0.015      # Dead zone
    scroll_interval: float = 0.04       # Minimum seconds between scrolls
    triple_pinch_window: float = 0.8    # Time window for triple pinch

    # ── HAND GESTURE — ZOOM ────────────────────────────────────────────────
    zoom_deadzone: float = 0.03
    zoom_speed_scale: int = 8
    zoom_interval: float = 0.06

    # ── HAND GESTURE — SCREENSHOT ──────────────────────────────────────────
    screenshot_hold_time: float = 1.5   # Seconds to hold pinky finger
    screenshot_cooldown: float = 2.0

    # ── HAND GESTURE — ALT+TAB ─────────────────────────────────────────────
    alttab_yaw_thresh: float = 12.0     # Head tilt angle to switch apps
    alttab_tab_interval: float = 0.5
    alttab_timeout: float = 5.0         # Auto-exit after N seconds

    # ── HAND GESTURE — VOLUME ──────────────────────────────────────────────
    volume_hold_time: float = 1.0
    volume_update_interval: float = 0.08
    volume_long_pinch_time: float = 2.0 # Seconds to hold pinch to toggle volume

    # ── CAMERA ZONE MAPPING ────────────────────────────────────────────────
    cam_margin_x_min: float = 0.15      # Use only 15-85% of horizontal camera zone
    cam_margin_x_max: float = 0.85
    cam_margin_y_min: float = 0.10      # Use only 10-85% of vertical camera zone
    cam_margin_y_max: float = 0.85

    # ── EYE TRACKING — BLINK DETECTION ─────────────────────────────────────
    ear_threshold: float = 0.20         # EAR below this = eyes closed
    blink_min_duration: float = 0.15    # Shorter = natural blink → ignored
    blink_max_duration: float = 0.60    # Longer = fatigue → ignored
    blink_click_cooldown: float = 1.20  # Seconds between blink-clicks

    # ── EYE TRACKING — CALIBRATION ─────────────────────────────────────────
    calib_samples_per_point: int = 45   # Frames collected per calibration point
    calib_discard_first_n: int = 20     # Discard first N frames (settling time)

    # ── VOICE CONTROL ──────────────────────────────────────────────────────
    voice_enabled: bool = True
    voice_language: str = "en-US"       # Google STT language
    voice_energy_threshold: int = 300   # Mic sensitivity threshold

    # ── FEATURE TOGGLES ────────────────────────────────────────────────────
    enable_pinch_click: bool = True
    enable_right_click: bool = True
    enable_scroll: bool = True
    enable_zoom: bool = True
    enable_screenshot: bool = True
    enable_alttab: bool = True
    enable_volume: bool = True
    enable_blink_click: bool = True

    # ── KEYBOARD SHORTCUT ──────────────────────────────────────────────────
    shortcut_toggle: str = "ctrl+shift+a"  # Quick toggle for AuraControl

    # ─── METHODS ───────────────────────────────────────────────────────────

    @property
    def cam_margin_x(self) -> Tuple[float, float]:
        return (self.cam_margin_x_min, self.cam_margin_x_max)

    @property
    def cam_margin_y(self) -> Tuple[float, float]:
        return (self.cam_margin_y_min, self.cam_margin_y_max)

    def save(self) -> None:
        """Save current config to file."""
        os.makedirs(CONFIG_DIR, exist_ok=True)
        data = asdict(self)
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"Config saved → {CONFIG_FILE}")
        except Exception as e:
            logger.error(f"Error saving config: {e}")

    def reset(self) -> None:
        """Reset all values to defaults."""
        defaults = AuraConfig()
        for key, value in asdict(defaults).items():
            setattr(self, key, value)
        self.save()
        logger.info("Config reset to defaults")

    @classmethod
    def load(cls) -> "AuraConfig":
        """
        Load config from file. If file does not exist or is corrupted,
        returns default config and creates a new file.
        """
        config = cls()

        if not os.path.exists(CONFIG_FILE):
            logger.info("config.json not found → creating with default values")
            config.save()
            return config

        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Only load valid keys (ignore unknown keys from older versions)
            valid_keys = set(asdict(config).keys())
            for key, value in data.items():
                if key in valid_keys:
                    setattr(config, key, value)
                else:
                    logger.warning(f"Unrecognized config key: '{key}' → skipping")

            logger.info(f"Config loaded from {CONFIG_FILE}")
            return config

        except json.JSONDecodeError as e:
            logger.error(f"Config file corrupted: {e} → resetting to defaults")
            config.save()
            return config

        except Exception as e:
            logger.error(f"Error reading config: {e}")
            return config


# ══════════════════════════════════════════════════════════════════════════════
# SINGLETON — import config.cfg from anywhere
# ══════════════════════════════════════════════════════════════════════════════

cfg = AuraConfig.load()
