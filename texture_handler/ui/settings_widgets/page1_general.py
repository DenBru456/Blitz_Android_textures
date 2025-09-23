from typing import TYPE_CHECKING
from PyQt5.QtWidgets import QVBoxLayout, QGroupBox, QGridLayout, QLabel, QLineEdit, QPushButton, QHBoxLayout, QComboBox

if TYPE_CHECKING:
    from core.settings_model import SettingsModel
    from ..settings_dialog import SettingsDialog

from .base_page import BaseSettingsPage
from core.settings_model import _list_to_str, _to_list

class Page1General(BaseSettingsPage):
    def __init__(self, main_dialog: 'SettingsDialog', parent=None):
        super().__init__(parent)
        self.main_dialog = main_dialog
        self.texture_type_map = self.main_dialog.texture_type_map
        self.texture_type_map_rev = self.main_dialog.texture_type_map_rev
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        layout.addWidget(self._create_paths_group())
        layout.addWidget(self._create_suffixes_group())
        layout.addWidget(self._create_pbr_detection_group())
        layout.addWidget(self._create_priority_group())
        layout.addStretch(1)

    def _create_paths_group(self) -> QGroupBox:
        group = QGroupBox("Tool Paths")
        form_layout = QGridLayout()
        self.nv_tools_path_edit = QLineEdit()
        self.pvrtextool_path_edit = QLineEdit()
        nv_btn = QPushButton("Browse...")
        nv_btn.clicked.connect(lambda: self.main_dialog.browse_folder(self.nv_tools_path_edit))
        pvr_btn = QPushButton("Browse...")
        pvr_btn.clicked.connect(lambda: self.main_dialog.browse_folder(self.pvrtextool_path_edit))
        form_layout.addWidget(QLabel("NVTT:"), 0, 0); form_layout.addWidget(self.nv_tools_path_edit, 0, 1); form_layout.addWidget(nv_btn, 0, 2)
        form_layout.addWidget(QLabel("PVRTT:"), 1, 0); form_layout.addWidget(self.pvrtextool_path_edit, 1, 1); form_layout.addWidget(pvr_btn, 1, 2)
        group.setLayout(form_layout)
        return group

    def _create_suffixes_group(self) -> QGroupBox:
        group = QGroupBox("General Filename Suffixes")
        layout = QGridLayout()
        self.data_pbr_suffixes_edit = QLineEdit()
        self.data_old_suffixes_edit = QLineEdit()
        self.camo_suffix_edit = QLineEdit()
        self.color_srgb_suffix_edit = QLineEdit()
        self.color_linear_suffix_edit = QLineEdit()
        self.additional_suffixes_edit = QLineEdit()
        self.disposable_parts_edit = QLineEdit()
        self.fallback_type_combo = QComboBox()
        self.fallback_type_combo.addItems(self.texture_type_map.keys())
        layout.addWidget(QLabel("Data (PBR):"), 0, 0); layout.addWidget(self.data_pbr_suffixes_edit, 0, 1)
        layout.addWidget(QLabel("Data (old):"), 1, 0); layout.addWidget(self.data_old_suffixes_edit, 1, 1)
        layout.addWidget(QLabel("Camo:"), 2, 0); layout.addWidget(self.camo_suffix_edit, 2, 1)
        layout.addWidget(QLabel("Color (sRGB):"), 3, 0); layout.addWidget(self.color_srgb_suffix_edit, 3, 1)
        layout.addWidget(QLabel("Color (Linear):"), 4, 0); layout.addWidget(self.color_linear_suffix_edit, 4, 1)
        layout.addWidget(QLabel("Additional:"), 5, 0); layout.addWidget(self.additional_suffixes_edit, 5, 1)
        layout.addWidget(QLabel("Disposable:"), 6, 0); layout.addWidget(self.disposable_parts_edit, 6, 1)
        layout.addWidget(QLabel("Foreigners:"), 7, 0); layout.addWidget(self.fallback_type_combo, 7, 1)
        group.setLayout(layout)
        return group

    def _create_pbr_detection_group(self) -> QGroupBox:
        group = QGroupBox("Folder-Based Detection Rules")
        layout = QGridLayout()
        layout.setColumnStretch(1, 1)
        self.pbr_folders_edit = QLineEdit()
        self.non_pbr_folders_edit = QLineEdit()
        layout.addWidget(QLabel("PBR:"), 0, 0)
        layout.addWidget(self.pbr_folders_edit, 0, 1)
        layout.addWidget(QLabel("Old:"), 1, 0)
        layout.addWidget(self.non_pbr_folders_edit, 1, 1)
        group.setLayout(layout)
        return group

    def _create_priority_group(self) -> QGroupBox:
        group = QGroupBox("Classification Priority (for shared location)")
        layout = QHBoxLayout(group)
        self.priority_data_combo = QComboBox()
        self.priority_data_combo.addItems(["PBR Data", "Old Data"])
        self.priority_color_combo = QComboBox()
        self.priority_color_combo.addItems(["sRGB", "Linear"])
        self.priority_camo_data_combo = QComboBox()
        self.priority_camo_data_combo.addItems(["Camo", "Data (PBR)"])
        self.exclusive_format_combo = QComboBox()
        self.exclusive_format_combo.addItems([k for k in self.texture_type_map.keys() if k != "None (Skip)"])
        layout.addWidget(QLabel("Data:")); layout.addWidget(self.priority_data_combo)
        layout.addWidget(QLabel("|")); layout.addWidget(QLabel("Color:")); layout.addWidget(self.priority_color_combo)
        layout.addWidget(QLabel("|")); layout.addWidget(QLabel("Other:")); layout.addWidget(self.priority_camo_data_combo)
        layout.addWidget(QLabel("|")); layout.addWidget(QLabel("Exclusive Format:")); layout.addWidget(self.exclusive_format_combo)
        layout.addStretch(1)
        return group

    def populate_from_model(self, s: 'SettingsModel') -> None:
        self.nv_tools_path_edit.setText(s.nv_tools_path)
        self.pvrtextool_path_edit.setText(s.pvrtextool_path)
        self.data_pbr_suffixes_edit.setText(s.data_pbr_suffixes)
        self.data_old_suffixes_edit.setText(s.data_old_suffixes)
        self.camo_suffix_edit.setText(s.camo_suffixes)
        self.color_srgb_suffix_edit.setText(s.color_srgb_suffixes)
        self.color_linear_suffix_edit.setText(s.color_linear_suffixes)
        self.additional_suffixes_edit.setText(_list_to_str(s.additional_suffixes))
        self.disposable_parts_edit.setText(_list_to_str(s.disposable_parts))
        self.pbr_folders_edit.setText(_list_to_str(s.pbr_folders))
        self.non_pbr_folders_edit.setText(_list_to_str(s.non_pbr_folders))
        self.priority_data_combo.setCurrentText(f"{s.priority_data} Data")
        self.priority_color_combo.setCurrentText(s.priority_color)
        self.priority_camo_data_combo.setCurrentText(f"{s.priority_camo_data} (PBR)")
        self.exclusive_format_combo.setCurrentText(self.texture_type_map_rev.get(s.exclusive_format_type, 'Camo'))
        self.fallback_type_combo.setCurrentText(self.texture_type_map_rev.get(s.fallback_type, 'Color (Linear)'))

    def update_model_from_ui(self, s: 'SettingsModel') -> None:
        s.nv_tools_path = self.nv_tools_path_edit.text()
        s.pvrtextool_path = self.pvrtextool_path_edit.text()
        s.data_pbr_suffixes = self.data_pbr_suffixes_edit.text()
        s.data_old_suffixes = self.data_old_suffixes_edit.text()
        s.camo_suffixes = self.camo_suffix_edit.text()
        s.color_srgb_suffixes = self.color_srgb_suffix_edit.text()
        s.color_linear_suffixes = self.color_linear_suffix_edit.text()
        s.additional_suffixes = _to_list(self.additional_suffixes_edit.text())
        s.disposable_parts = _to_list(self.disposable_parts_edit.text())
        s.pbr_folders = _to_list(self.pbr_folders_edit.text())
        s.non_pbr_folders = _to_list(self.non_pbr_folders_edit.text())
        s.priority_data = self.priority_data_combo.currentText().split(' ')[0]
        s.priority_color = self.priority_color_combo.currentText()
        s.priority_camo_data = self.priority_camo_data_combo.currentText().split(' ')[0]
        s.exclusive_format_type = self.texture_type_map[self.exclusive_format_combo.currentText()]
        s.fallback_type = self.texture_type_map[self.fallback_type_combo.currentText()]