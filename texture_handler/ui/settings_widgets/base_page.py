from typing import TYPE_CHECKING
from PyQt5.QtWidgets import QWidget

if TYPE_CHECKING:
    from core.settings_model import SettingsModel

class BaseSettingsPage(QWidget):
    """
    A base class for a settings page widget.
    It's not abstract, but defines the interface for populating and updating the model.
    Subclasses are expected to implement these methods.
    """
    def __init__(self, parent=None):
        super().__init__(parent)

    def populate_from_model(self, model: 'SettingsModel') -> None:
        """Loads settings from the data model into the UI controls."""
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement 'populate_from_model'"
        )

    def update_model_from_ui(self, model: 'SettingsModel') -> None:
        """Saves settings from the UI controls back to the data model."""
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement 'update_model_from_ui'"
        )