"""
PyWebView GUI for LucaDilo`s RaceSimPro project
Created by Loloncio

This script:
- Loads WebView/index.html in a pywebview window.
- Exposes an API for JS (get_config, save_config, list_serial_ports,
  start_sim, stop_sim, quit).
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import threading
import runpy
from pathlib import Path
from typing import Any, Dict, List, Optional

# Import config module (must define CONFIG and save_config)
import config as config_module
import webview
from serial.tools import list_ports

# Paths
# Directory where resources (WebView, scripts) live inside the bundle
if getattr(sys, "frozen", False):
    RESOURCE_DIR = Path(sys._MEIPASS)
else:
    RESOURCE_DIR = Path(__file__).resolve().parent

# Directory where the executable lives (shared by GUI and SIM exes)
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent

WEB_DIR = RESOURCE_DIR / "WebView"
INDEX_HTML = WEB_DIR / "index.html"

# sim_race_pro_script.py is packaged as data inside the bundle
SCRIPT_PATH = RESOURCE_DIR / "sim_race_pro_script.py"


def run_simulator_foreground() -> None:
    """
    Run sim_race_pro_script.py in the current process.
    Used when this script is executed with '--sim-only'.
    """
    if not SCRIPT_PATH.is_file():
        raise FileNotFoundError(f"sim_race_pro_script.py not found at\
            {SCRIPT_PATH}")

    # Execute the script as if it were run as __main__

    runpy.run_path(str(SCRIPT_PATH), run_name="__main__")


class Api:
    """
    Exposed JS API.
    Methods here are available as pywebview.api.<method> in JS.
    """

    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._window: Optional[webview.Window] = None

    # Called from main() after creating the window
    def set_window(self, window: webview.Window) -> None:
        self._window = window

    # -----------------------------
    # Config
    # -----------------------------
    def get_config(self) -> Dict[str, Any]:
        """
        Return the current CONFIG dict from config.py.
        """
        importlib.reload(config_module)
        return config_module.CONFIG

    def save_config(self, new_config: Dict[str, Any]) -> bool:
        """
        Save configuration to config.json using config.save_config().
        """
        config_module.save_config(new_config)
        importlib.reload(config_module)
        return True

    # -----------------------------
    # Serial Ports
    # -----------------------------
    def list_serial_ports(self) -> List[str]:
        """
        Return a list of available serial ports, e.g. ['COM3', 'COM4', ...]
        """
        return [p.device for p in list_ports.comports()]

    # -----------------------------
    # Simulator Control
    # -----------------------------
    def start_sim(self, debug_visible: bool) -> bool:
        """
        Start the simulator as a separate process.

        - Dev (not frozen): run this script (webview_gui.py) with '--sim-only'.
        - Frozen:
            * Debug ON  -> run console EXE 'SimRaceProSim.exe --sim-only'
            * Debug OFF -> run GUI EXE (this one) 'SimRacePro.exe --sim-only'
        """
        with self._lock:
            if self._proc and self._proc.poll() is None:
                # Already running
                return True

            if not SCRIPT_PATH.is_file():
                raise RuntimeError(f"Simulator script not found:\
                    {SCRIPT_PATH}")

            popen_kwargs: Dict[str, Any] = {}

            if getattr(sys, "frozen", False):
                # We are running as a PyInstaller EXE.
                main_exe = Path(sys.executable).resolve()
                exe_dir = main_exe.parent

                if debug_visible:
                    # Use the console EXE for debug
                    sim_exe = exe_dir / "SimRaceProDeb.exe"
                    cmd = [str(sim_exe), "--sim-only"]
                    # Console EXE already has a console;
                    # no special flags needed
                else:
                    # Use the GUI EXE (this one) for silent mode
                    cmd = [str(main_exe), "--sim-only"]
                    if os.name == "nt":
                        creationflags = subprocess.CREATE_NO_WINDOW
                        popen_kwargs["creationflags"] = creationflags
                        popen_kwargs["stdout"] = subprocess.DEVNULL
                        popen_kwargs["stderr"] = subprocess.DEVNULL
            else:
                # Dev mode: run this script (webview_gui.py)
                this_file = Path(__file__).resolve()
                cmd = [sys.executable, "-u", str(this_file), "--sim-only"]

                if os.name == "nt":
                    creationflags = 0
                    if debug_visible:
                        creationflags |= subprocess.CREATE_NEW_CONSOLE
                    else:
                        creationflags |= subprocess.CREATE_NO_WINDOW
                        popen_kwargs["stdout"] = subprocess.DEVNULL
                        popen_kwargs["stderr"] = subprocess.DEVNULL
                    popen_kwargs["creationflags"] = creationflags

            self._proc = subprocess.Popen(cmd, **popen_kwargs)
            return True

    def stop_sim(self) -> bool:
        """
        Stop the simulator process if it is running.
        Returns True if a process was stopped, False otherwise.
        """
        with self._lock:
            if not self._proc:
                return False

            if self._proc.poll() is not None:
                # Already exited
                self._proc = None
                return False

            try:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=5.0)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
            finally:
                self._proc = None

            return True

    def quit(self) -> None:
        """
        Called from JS when the user presses the CLOSE button.
        Stops simulator and closes the window.
        """
        try:
            self.stop_sim()
        except Exception:
            pass

        if self._window is not None:
            self._window.destroy()


# -----------------------------
# App Entrypoint (GUI mode)
# -----------------------------
def main() -> None:
    api = Api()

    if not INDEX_HTML.is_file():
        raise FileNotFoundError(f"index.html not found in: {INDEX_HTML}")

    window = webview.create_window(
        "SimRacePro",
        url=str(INDEX_HTML),
        js_api=api,
        width=900,
        height=700,
        resizable=True,
    )

    api.set_window(window)

    # debug=True to be able to open DevTools and see JS console
    webview.start(debug=False, icon=str(WEB_DIR / "imgs" / "logoLight.ico"))


if __name__ == "__main__":
    # If launched with '--sim-only', do NOT open GUI; just run simulator.
    if "--sim-only" in sys.argv:
        run_simulator_foreground()
    else:
        main()
