from typing import TYPE_CHECKING
from PyQt5.QtWidgets import QVBoxLayout, QGroupBox, QGridLayout, QLabel, QLineEdit, QCheckBox, QComboBox

if TYPE_CHECKING:
    from core.settings_model import SettingsModel

from .base_page import BaseSettingsPage
from core.settings_model import _list_to_str, _to_list

class Page3Advanced(BaseSettingsPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        layout.addWidget(self._create_data_advanced_group())
        layout.addWidget(self._create_passthrough_group())
        layout.addWidget(self._create_experimental_group())
        layout.addWidget(self._create_misc_group())
        layout.addStretch(1)

    def _create_data_advanced_group(self) -> QGroupBox:
        self.data_advanced_group = QGroupBox("Data Mode Auto (Advanced)")
        self.data_advanced_group.setCheckable(True)
        self.data_advanced_group.setToolTip(
            "Enable format-based rules for Data mode auto-detection.\n"
            "This overrides the default pixel analysis method."
        )
        layout = QGridLayout(self.data_advanced_group)
        map_options = ["GA", "RG", "BR", "RGBA"]
        layout.addWidget(QLabel("BC3 (DXT5):"), 0, 0)
        self.bc3_map_combo = QComboBox()
        self.bc3_map_combo.addItems(map_options)
        layout.addWidget(self.bc3_map_combo, 0, 1)
        layout.addWidget(QLabel("BC1 (DXT1):"), 1, 0)
        self.bc1_map_combo = QComboBox()
        self.bc1_map_combo.addItems(map_options)
        layout.addWidget(self.bc1_map_combo, 1, 1)


        layout.addWidget(QLabel("RGBA8:"), 2, 0)
        self.rgba8_map_combo = QComboBox()
        self.rgba8_map_combo.addItems(map_options)
        layout.addWidget(self.rgba8_map_combo, 2, 1)
        
        layout.addWidget(QLabel("Unknown:"), 3, 0)
        self.unknown_map_combo = QComboBox()
        self.unknown_map_combo.addItems(map_options)
        layout.addWidget(self.unknown_map_combo, 3, 1)

        return self.data_advanced_group
        
    def _create_passthrough_group(self) -> QGroupBox:
        self.passthrough_group = QGroupBox("File Passthrough (Copy Other Files)")
        self.passthrough_group.setCheckable(True)
        layout = QGridLayout(self.passthrough_group)
        layout.addWidget(QLabel("Copy Extensions:"), 0, 0)
        self.passthrough_exts_edit = QLineEdit()
        self.passthrough_exts_edit.setToolTip("e.g., sc2,scg,yaml")
        layout.addWidget(self.passthrough_exts_edit, 0, 1)
        layout.addWidget(QLabel("Ignore Names:"), 1, 0)
        self.passthrough_ignore_names_edit = QLineEdit()
        layout.addWidget(self.passthrough_ignore_names_edit, 1, 1)
        layout.addWidget(QLabel("Ignore Parts of Name:"), 2, 0)
        self.passthrough_ignore_parts_edit = QLineEdit()
        layout.addWidget(self.passthrough_ignore_parts_edit, 2, 1)
        layout.addWidget(QLabel("Ignore Folder Names:"), 3, 0)
        self.passthrough_ignore_folders_edit = QLineEdit()
        layout.addWidget(self.passthrough_ignore_folders_edit, 3, 1)
        layout.addWidget(QLabel("Ignore Encodings:"), 4, 0)
        self.passthrough_ignore_encodings_edit = QLineEdit()
        layout.addWidget(self.passthrough_ignore_encodings_edit, 4, 1)
        return self.passthrough_group
        
    def _create_experimental_group(self) -> QGroupBox:
        group = QGroupBox("Experimental Classification Rules")
        layout = QVBoxLayout(group)
        self.enable_color_flip_check = QCheckBox(" Color Flip Priority")
        self.enable_color_flip_check.setToolTip(
            "If a shared color suffix (e.g., AM) has an sRGB-only sibling (e.g., BC),\n"
            "classify the shared file with the OPPOSITE of the normal color priority."
        )
        self.enable_sibling_flip_check = QCheckBox("Sibling Flip Priority (Non-Colors)")
        self.enable_sibling_flip_check.setToolTip(
            "If a file's suffix causes a conflict (e.g., NM for PBR/Old),\n"
            "and a sibling file exists (e.g., ANM), choose the LOWER priority option."
        )
        layout.addWidget(self.enable_color_flip_check)
        layout.addWidget(self.enable_sibling_flip_check)
        return group
        
    def _create_misc_group(self) -> QGroupBox:
        group = QGroupBox("MISC")
        layout = QVBoxLayout(group)
        self.enable_combinations_check = QCheckBox("Additional Suffix Combinations")
        self.passthrough_filter_main_ignored_check = QCheckBox("Pass main ignore to passthrough")
        self.verbose_logging_check = QCheckBox("Verbose Logging")
        layout.addWidget(self.enable_combinations_check)
        layout.addWidget(self.passthrough_filter_main_ignored_check)
        layout.addWidget(self.verbose_logging_check)
        return group

    def populate_from_model(self, s: 'SettingsModel') -> None:
        self.data_advanced_group.setChecked(s.data_auto_advanced_enabled)
        self.bc3_map_combo.setCurrentText(s.data_advanced_bc3_map)
        self.bc1_map_combo.setCurrentText(s.data_advanced_bc1_map)
        self.rgba8_map_combo.setCurrentText(s.data_advanced_rgba8_map)
        self.unknown_map_combo.setCurrentText(s.data_advanced_unknown_map)
        self.passthrough_group.setChecked(s.passthrough_enabled)
        self.passthrough_exts_edit.setText(_list_to_str(s.passthrough_exts))
        self.passthrough_ignore_names_edit.setText(_list_to_str(s.passthrough_ignore_names))
        self.passthrough_ignore_parts_edit.setText(_list_to_str(s.passthrough_ignore_parts))
        self.passthrough_ignore_folders_edit.setText(_list_to_str(s.passthrough_ignore_folders))
        self.passthrough_ignore_encodings_edit.setText(_list_to_str(s.passthrough_ignore_encodings))
        self.enable_color_flip_check.setChecked(s.enable_color_flip_priority)
        self.enable_sibling_flip_check.setChecked(s.enable_sibling_flip_priority)
        self.enable_combinations_check.setChecked(s.enable_suffix_combinations)
        self.passthrough_filter_main_ignored_check.setChecked(s.passthrough_filter_main_ignored)
        self.verbose_logging_check.setChecked(s.verbose_logging)

    def update_model_from_ui(self, s: 'SettingsModel') -> None:
        s.data_auto_advanced_enabled = self.data_advanced_group.isChecked()
        s.data_advanced_bc3_map = self.bc3_map_combo.currentText()
        s.data_advanced_bc1_map = self.bc1_map_combo.currentText()
        s.data_advanced_rgba8_map = self.rgba8_map_combo.currentText()
        s.data_advanced_unknown_map = self.unknown_map_combo.currentText()
        s.passthrough_enabled = self.passthrough_group.isChecked()
        s.passthrough_exts = _to_list(self.passthrough_exts_edit.text())
        s.passthrough_ignore_names = _to_list(self.passthrough_ignore_names_edit.text())
        s.passthrough_ignore_parts = _to_list(self.passthrough_ignore_parts_edit.text())
        s.passthrough_ignore_folders = _to_list(self.passthrough_ignore_folders_edit.text())
        s.passthrough_ignore_encodings = _to_list(self.passthrough_ignore_encodings_edit.text())
        s.enable_color_flip_priority = self.enable_color_flip_check.isChecked()
        s.enable_sibling_flip_priority = self.enable_sibling_flip_check.isChecked()
        s.enable_suffix_combinations = self.enable_combinations_check.isChecked()
        s.passthrough_filter_main_ignored = self.passthrough_filter_main_ignored_check.isChecked()
        s.verbose_logging = self.verbose_logging_check.isChecked()