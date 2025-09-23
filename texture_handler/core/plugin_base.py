from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, TYPE_CHECKING
from PyQt5.QtCore import pyqtSignal

if TYPE_CHECKING:
    from .engine import TextureEngine

class BasePlugin(ABC):
    """Abstract base class for all texture processing plugins."""

    @abstractmethod
    def get_name(self) -> str:
        """Returns the user-friendly name of the texture type (e.g., 'Color (sRGB)')."""
        pass

    @abstractmethod
    def get_id(self) -> str:
        """Returns the internal ID of the texture type (e.g., 'srgb')."""
        pass

    @abstractmethod
    def process(self, engine: 'TextureEngine', file_path: Path, dest_dir: Path, srgb_temp_dir: Path) -> None:
        """The core processing logic for this texture type."""
        pass