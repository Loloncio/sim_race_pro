"""
config.py

Configuration system for SimRacePro:
- Provides default configuration values.
- Loads optional overrides from config.json.
- Exposes:
    - CONFIG: full nested configuration dictionary.
    - Flat constants for backwards compatibility.
    - get_default_config() and save_config() for the GUI to use.
"""

from __future__ import annotations

import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict

# -----------------------------
# Paths
# -----------------------------
if getattr(sys, "frozen", False):
    # When frozen, use the executable folder as runtime config location
    RUNTIME_DIR = Path(sys.executable).resolve().parent
else:
    # In dev, use the directory of this config.py file
    RUNTIME_DIR = Path(__file__).resolve().parent

CONFIG_PATH = RUNTIME_DIR / "config.json"

# ---------------------------------------------------------
# Default configuration
# ---------------------------------------------------------

DEFAULT_CONFIG: Dict[str, Any] = {
    "serial": {
        "port": "COM10",
        "baud_rate": 115200,
    },
    "debug": {
        "serial_logs": False,
        "raw_gxgy": False,
    },
    "telemetry": {
        # Telemetry transmission to the Arduino
        "send_telemetry": True,
        "tx_rate_hz": 20,
    },
    "modules": {
        "handbrake_enabled": False,
        "manual_tx_enabled": False,
        "keyboard_sim_enabled": True,
    },
    "wheel": {
        "angle_min": -450.0,
        "angle_max": 450.0,
        "deadzone_deg": 0.5,
        "steer_gain": 3,
    },
    "game": {
        "selected_game": "F1",  # "F1" or "ACC"
        # Gear-shifter thresholds (0..255)
        "gear_y_map": {"up_max": 125, "down_min": 140},
        # H-shifter X/Y axis thresholds
        "invert_gx": True,
        "x_right_max": 104,
        "x_center_min": 110,
        "x_center_max": 132,
        "x_left_min": 138,
    },
}


# ---------------------------------------------------------
# Internal utilities
# ---------------------------------------------------------


def _deep_merge(base: Any, override: Any) -> Any:
    """
    Recursively merge two structures.
    - If both values are dictionaries, merge key-by-key.
    - Otherwise, the override value takes precedence.
    """
    if isinstance(base, dict) and isinstance(override, dict):
        result = dict(base)
        for key, value in override.items():
            if key in result:
                result[key] = _deep_merge(result[key], value)
            else:
                result[key] = value
        return result
    return override


def _load_config_file() -> Dict[str, Any]:
    """
    Load config.json from disk if it exists, otherwise return {}.
    """
    if not CONFIG_PATH.is_file():
        return {}
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # On any parse error, we fall back to defaults; you can log if needed.
        return {}


# ---------------------------------------------------------
# Public API
# ---------------------------------------------------------

# Full nested configuration dictionary:
# DEFAULT_CONFIG with overrides from config.json on top
_CONFIG_FROM_FILE = _load_config_file()
CONFIG: Dict[str, Any] = _deep_merge(DEFAULT_CONFIG, _CONFIG_FROM_FILE)


def get_default_config() -> Dict[str, Any]:
    """Return a deep copy of the default configuration."""
    return deepcopy(DEFAULT_CONFIG)


def save_config(config: Dict[str, Any]) -> None:
    """
    Persist given config dict to config.json in RUNTIME_DIR.
    The saved file is always merged with DEFAULT_CONFIG to
    ensure all keys exist.
    """
    merged = _deep_merge(DEFAULT_CONFIG, config)
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------
# Flat constants for backward compatibility
# ---------------------------------------------------------

# Serial
SERIAL_PORT: str = CONFIG["serial"]["port"]
BAUD_RATE: int = CONFIG["serial"]["baud_rate"]

# Debug
DEBUG_SERIAL_LOGS: bool = CONFIG["debug"]["serial_logs"]
DEBUG_RAW_GXGY: bool = CONFIG["debug"]["raw_gxgy"]

# Telemetry
SEND_TELEMETRY: bool = CONFIG["telemetry"]["send_telemetry"]
TX_RATE_HZ: int = CONFIG["telemetry"]["tx_rate_hz"]

# Modules
HANDBRAKE_ENABLED: bool = CONFIG["modules"]["handbrake_enabled"]
MANUAL_TX_ENABLED: bool = CONFIG["modules"]["manual_tx_enabled"]
KEYBOARD_SIM_ENABLED: bool = CONFIG["modules"]["keyboard_sim_enabled"]

# Wheel
ANGLE_MIN: float = CONFIG["wheel"]["angle_min"]
ANGLE_MAX: float = CONFIG["wheel"]["angle_max"]
ANGLE_DEADZONE_DEG: float = CONFIG["wheel"]["deadzone_deg"]
STEER_GAIN: float = CONFIG["wheel"]["steer_gain"]

# Game
SELECTED_GAME: str = CONFIG["game"]["selected_game"]

GEAR_Y_MAP: Dict[str, int] = CONFIG["game"]["gear_y_map"]
INVERT_GX: bool = CONFIG["game"]["invert_gx"]
X_RIGHT_MAX: int = CONFIG["game"]["x_right_max"]
X_CENTER_MIN: int = CONFIG["game"]["x_center_min"]
X_CENTER_MAX: int = CONFIG["game"]["x_center_max"]
X_LEFT_MIN: int = CONFIG["game"]["x_left_min"]

