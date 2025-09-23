from typing import TYPE_CHECKING
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox,
    QComboBox, QPushButton, QLabel, QFileDialog,
    QMessageBox, QInputDialog, QStackedWidget, QLineEdit
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon

from core.settings_model import SettingsModel
from core.utils import get_base_path

# Import the new page widgets
from .settings_widgets.base_page import BaseSettingsPage
from .settings_widgets.page1_general import Page1General
from .settings_widgets.page2_engine import Page2Engine
from .settings_widgets.page3_advanced import Page3Advanced

if TYPE_CHECKING:
    from .main_window import MainWindow

class SettingsDialog(QDialog):
    def __init__(self, main_window: 'MainWindow', parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.setWindowTitle("Settings & Presets")
        self.setWindowIcon(QIcon(str(get_base_path() / 'app_icon.ico')))
        self.setMinimumWidth(650)
        self.setStyleSheet(self.main_window.styleSheet())
        self.current_page = 0
        
        self.texture_type_map = {
            plugin.get_name(): plugin.get_id() for plugin in self.main_window.plugin_manager.get_all_plugins()
        }
        self.texture_type_map["None (Skip)"] = "None"
        self.texture_type_map_rev = {v: k for k, v in self.texture_type_map.items()}

        layout = QVBoxLayout(self)
        
        self.stacked_widget = QStackedWidget()
        self.pages = [
            Page1General(self),
            Page2Engine(self),
            Page3Advanced(self)
        ]
        for page in self.pages:
            self.stacked_widget.addWidget(page)

        layout.addWidget(self.stacked_widget)
        layout.addWidget(self._create_preset_group())
        
        self._populate_presets_combo()
        self._update_page_navigation()

    def _create_preset_group(self) -> QGroupBox:
        group = QGroupBox("Preset Management && Navigation")
        layout = QHBoxLayout()
        self.preset_combo = QComboBox()
        load_btn = QPushButton("Load"); load_btn.clicked.connect(self._load_preset)
        save_btn = QPushButton("Save"); save_btn.clicked.connect(self._save_preset)
        delete_btn = QPushButton("Delete"); delete_btn.clicked.connect(self._delete_preset)
        self.left_btn = QPushButton("<"); self.left_btn.clicked.connect(self._go_to_previous_page)
        self.right_btn = QPushButton(">"); self.right_btn.clicked.connect(self._go_to_next_page)
        self.page_label = QLabel(); self.page_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.preset_combo, 1); layout.addWidget(load_btn); layout.addWidget(save_btn); layout.addWidget(delete_btn)
        layout.addStretch(); layout.addWidget(self.left_btn); layout.addWidget(self.page_label); layout.addWidget(self.right_btn)
        group.setLayout(layout)
        return group
    
    def _go_to_previous_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._update_page_navigation()

    def _go_to_next_page(self):
        if self.current_page < self.stacked_widget.count() - 1:
            self.current_page += 1
            self._update_page_navigation()

    def _update_page_navigation(self):
        self.stacked_widget.setCurrentIndex(self.current_page)
        self.page_label.setText(f"{self.current_page + 1} / {self.stacked_widget.count()}")
        self.left_btn.setEnabled(self.current_page > 0)
        self.right_btn.setEnabled(self.current_page < self.stacked_widget.count() - 1)

    def _populate_presets_combo(self):
        self.preset_combo.clear()
        self.preset_combo.addItems(self.main_window.get_preset_names())
        self.preset_combo.setCurrentText(self.main_window.current_preset_name)

    def _load_preset(self):
        preset_name = self.preset_combo.currentText()
        if not preset_name: return
        self.main_window.load_settings_from_preset(preset_name)
        self.populate_from_model(self.main_window.settings)
        QMessageBox.information(self, "Preset Loaded", f"Settings from '{preset_name}' have been loaded.")

    def _save_preset(self):
        preset_name, ok = QInputDialog.getText(self, "Save Preset", "Enter a name for this preset:")
        if ok and preset_name:
            if preset_name in ['Default']:
                QMessageBox.warning(self, "Save Error", f"{preset_name} is a built-in preset")
                return
            self.update_model_from_ui()           
            if self.main_window.save_settings_to_preset(preset_name):
                self.main_window.current_preset_name = preset_name
                self._populate_presets_combo()
                self.preset_combo.setCurrentText(preset_name)

    def _delete_preset(self):
        preset_name = self.preset_combo.currentText()
        if not preset_name or preset_name == 'Default':
            QMessageBox.warning(self, "Delete Error", "Cannot delete the built-in Default preset.")
            return
        reply = QMessageBox.question(self, 'Confirm Delete', f"Delete preset '{preset_name}'?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            if self.main_window.delete_preset(preset_name):
                self.main_window.load_settings_from_preset('Default')
                self.populate_from_model(self.main_window.settings)
                self._populate_presets_combo()

    def browse_folder(self, line_edit: QLineEdit):
        if (d := QFileDialog.getExistingDirectory(self, "Select Folder", line_edit.text())):
            line_edit.setText(d)

    def populate_from_model(self, s: SettingsModel):
        for page in self.pages:
            page.populate_from_model(s)

    def update_model_from_ui(self):
        s = self.main_window.settings
        for page in self.pages:
            page.update_model_from_ui(s)

    def closeEvent(self, event):
        self.update_model_from_ui()
        self.main_window.update_paths_and_save_config()
        self.main_window.log_message("[INFO] Settings updated.")
        event.accept()