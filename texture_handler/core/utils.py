import sys
from pathlib import Path

def get_base_path() -> Path:
    """Gets the base path, whether running as a script or as a frozen .exe."""
    if getattr(sys, 'frozen', False):
        # We are running in a bundle (e.g., PyInstaller).
        return Path(sys._MEIPASS)
    else:
        # We are running in a normal Python environment.
        # The base path is one level up from the 'core' directory.
        return Path(__file__).resolve().parent.parent