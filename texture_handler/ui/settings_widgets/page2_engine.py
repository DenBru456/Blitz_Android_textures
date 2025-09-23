import os
from typing import TYPE_CHECKING
from PyQt5.QtWidgets import QVBoxLayout, QGroupBox, QGridLayout, QLabel, QLineEdit, QCheckBox, QHBoxLayout, QComboBox, QSpinBox
from PyQt5.QtGui import QIntValidator

if TYPE_CHECKING:
    from core.settings_model import SettingsModel

from .base_page import BaseSettingsPage
from core.settings_model import _list_to_str, _to_list

class Page2Engine(BaseSettingsPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        layout.addWidget(self._create_main_engine_group())
        layout.addWidget(self._create_output_config_group())
        layout.addWidget(self._create_staging_nvtt_group())
        layout.addWidget(self._create_staging_pvrtt_group())
        layout.addStretch(1)
        
    def _create_main_engine_group(self) -> QGroupBox:
        group = QGroupBox("Main Engine Settings")
        main_v_layout = QVBoxLayout(group)
        grid_layout = QGridLayout()
        grid_layout.setColumnStretch(1, 1)
        
        grid_layout.addWidget(QLabel("Allowed Extensions:"), 0, 0)
        self.main_engine_exts_edit = QLineEdit()
        grid_layout.addWidget(self.main_engine_exts_edit, 0, 1)

        grid_layout.addWidget(QLabel("Exclusive Extensions:"), 1, 0)
        self.exclusive_extensions_edit = QLineEdit()
        grid_layout.addWidget(self.exclusive_extensions_edit, 1, 1)
        
        grid_layout.addWidget(QLabel("Buggy Encodings:"), 2, 0)
        self.force_preconvert_encodings_edit = QLineEdit()
        self.force_preconvert_encodings_edit.setToolTip("Comma-separated list of source encodings that must be decompressed before processing.\ne.g., bc3 srgb, l8, a8")
        grid_layout.addWidget(self.force_preconvert_encodings_edit, 2, 1)
        
        grid_layout.addWidget(QLabel("Timeout (s):"), 3, 0)
        self.command_timeout_edit = QLineEdit()
        self.command_timeout_edit.setValidator(QIntValidator(1, 9999))
        self.command_timeout_edit.setToolTip("Max time in seconds for an external tool to run before being cancelled.")
        grid_layout.addWidget(self.command_timeout_edit, 3, 1)

        main_v_layout.addLayout(grid_layout)

        flags_layout = QHBoxLayout()
        self.keep_preprocessed_check = QCheckBox("Keep Staging Files")
        self.save_preconvert_fallback_files_check = QCheckBox("Keep Fallback Files")
        self.enable_dithering_check = QCheckBox("Dithering")
        
        self.jobs_check = QCheckBox("Jobs:")
        self.jobs_spinbox = QSpinBox()
        self.jobs_spinbox.setMinimum(0)
        self.jobs_spinbox.setMaximum(os.cpu_count() or 1)
        self.jobs_spinbox.setSpecialValueText("Auto")
        self.jobs_spinbox.setToolTip("Enable to manually set the number of parallel jobs.")
        self.jobs_check.toggled.connect(self.toggle_jobs_spinbox)
        
        flags_layout.addWidget(self.keep_preprocessed_check)
        flags_layout.addWidget(self.save_preconvert_fallback_files_check)
        flags_layout.addStretch(1)
        flags_layout.addWidget(self.enable_dithering_check)
        flags_layout.addWidget(self.jobs_check)
        flags_layout.addWidget(self.jobs_spinbox)
        main_v_layout.addLayout(flags_layout)
        
        self.jobs_spinbox.setEnabled(False)
        return group

    def toggle_jobs_spinbox(self, checked: bool):
        self.jobs_spinbox.setEnabled(checked)
        if not checked:
            self.jobs_spinbox.setValue(0)

    def _create_output_config_group(self) -> QGroupBox:
        group = QGroupBox("Output Configuration")
        layout = QGridLayout(group)
        top_row_layout = QHBoxLayout()
        self.gen_hd_mipmaps_check = QCheckBox("HD Mipmaps")
        self.gen_hd_mipmaps_check.setToolTip("Adds the -m flag to generate a full mipmap chain for HD textures.")
        self.gen_sd_mipmaps_check = QCheckBox("SD Mipmaps")
        self.gen_sd_mipmaps_check.setToolTip("Adds the -m flag to generate a full mipmap chain for SD textures.")
        self.generate_hd_check = QCheckBox("HD File")
        self.generate_sd_check = QCheckBox("SD File")
        top_row_layout.addWidget(self.gen_hd_mipmaps_check)
        top_row_layout.addWidget(self.gen_sd_mipmaps_check)
        top_row_layout.addStretch(1)
        top_row_layout.addWidget(self.generate_hd_check)
        top_row_layout.addWidget(self.generate_sd_check)
        layout.addLayout(top_row_layout, 0, 0, 1, 2)
        layout.addWidget(QLabel("HD Suffix:"), 1, 0)
        self.hd_suffix_edit = QLineEdit()
        layout.addWidget(self.hd_suffix_edit, 1, 1)
        layout.addWidget(QLabel("SD Suffix:"), 2, 0)
        self.sd_suffix_edit = QLineEdit()
        layout.addWidget(self.sd_suffix_edit, 2, 1)
        return group

    def _create_staging_nvtt_group(self) -> QGroupBox:
        group = QGroupBox("Staging NVTT")
        group.setCheckable(False)
        group_layout = QVBoxLayout(group)
        exts_layout = QGridLayout()
        exts_layout.addWidget(QLabel("Extensions:"), 0, 0)
        self.staging_nvtt_exts_edit = QLineEdit()
        exts_layout.addWidget(self.staging_nvtt_exts_edit, 0, 1)
        group_layout.addLayout(exts_layout)
        pipeline_layout = QHBoxLayout()
        self.staging_nvtt_colorspace_combo = QComboBox()
        self.staging_nvtt_colorspace_combo.addItems(['Linear', 'sRGB'])
        self.staging_nvtt_encoding_combo = QComboBox()
        self.staging_nvtt_quality_combo = QComboBox()
        self.staging_nvtt_quality_combo.addItems(['Default', 'Fast', 'Production', 'Highest'])
        self.staging_nvtt_mipmaps_combo = QComboBox()
        self.staging_nvtt_mipmaps_combo.addItems(['No', 'Yes'])
        pipeline_layout.addWidget(QLabel("Color:"))
        pipeline_layout.addWidget(self.staging_nvtt_colorspace_combo)
        pipeline_layout.addWidget(QLabel("|"))
        pipeline_layout.addWidget(QLabel("Encoding:"))
        pipeline_layout.addWidget(self.staging_nvtt_encoding_combo)
        pipeline_layout.addWidget(QLabel("|"))
        pipeline_layout.addWidget(QLabel("Compression:"))
        pipeline_layout.addWidget(self.staging_nvtt_quality_combo)
        pipeline_layout.addWidget(QLabel("|"))
        pipeline_layout.addWidget(QLabel("Mipmaps:"))
        pipeline_layout.addWidget(self.staging_nvtt_mipmaps_combo)
        pipeline_layout.addStretch(1)
        group_layout.addLayout(pipeline_layout)
        self.staging_nvtt_colorspace_combo.currentTextChanged.connect(self._on_staging_nvtt_colorspace_changed)
        self._on_staging_nvtt_colorspace_changed(self.staging_nvtt_colorspace_combo.currentText())
        return group

    def _on_staging_nvtt_colorspace_changed(self, text: str):
        current_encoding = self.staging_nvtt_encoding_combo.currentText()
        self.staging_nvtt_encoding_combo.blockSignals(True)
        self.staging_nvtt_encoding_combo.clear()
        options = ["BC1 (DXT1)", "BC3 (DXT5)"]
        if text == 'sRGB':
            valid_options = ["BC3 (DXT5)"]
            self.staging_nvtt_encoding_combo.addItems(valid_options)
        else: # Linear
            self.staging_nvtt_encoding_combo.addItems(options)
        if current_encoding in options:
            self.staging_nvtt_encoding_combo.setCurrentText(current_encoding)
        else:
            self.staging_nvtt_encoding_combo.setCurrentText("BC3 (DXT5)")
        self.staging_nvtt_encoding_combo.blockSignals(False)

    def _create_staging_pvrtt_group(self) -> QGroupBox:
        group = QGroupBox("Staging PVRTT")
        group.setCheckable(False)
        group_layout = QVBoxLayout(group)
        exts_layout = QGridLayout()
        exts_layout.addWidget(QLabel("Extensions:"), 0, 0)
        self.staging_pvrtt_exts_edit = QLineEdit()
        exts_layout.addWidget(self.staging_pvrtt_exts_edit, 0, 1)
        group_layout.addLayout(exts_layout)
        pipeline_layout = QHBoxLayout()
        self.staging_pvrtt_colorspace_combo = QComboBox()
        self.staging_pvrtt_colorspace_combo.addItems(['Linear', 'sRGB'])
        self.staging_pvrtt_encoding_combo = QComboBox()
        self.staging_pvrtt_quality_combo = QComboBox()
        self.staging_pvrtt_quality_combo.addItems(['Default', 'Fast', 'Production', 'Highest'])
        self.staging_pvrtt_mipmaps_combo = QComboBox()
        self.staging_pvrtt_mipmaps_combo.addItems(['No', 'Yes'])
        pipeline_layout.addWidget(QLabel("Color:"))
        pipeline_layout.addWidget(self.staging_pvrtt_colorspace_combo)
        pipeline_layout.addWidget(QLabel("|"))
        pipeline_layout.addWidget(QLabel("Encoding:"))
        pipeline_layout.addWidget(self.staging_pvrtt_encoding_combo)
        pipeline_layout.addWidget(QLabel("|"))
        pipeline_layout.addWidget(QLabel("Compression:"))
        pipeline_layout.addWidget(self.staging_pvrtt_quality_combo)
        pipeline_layout.addWidget(QLabel("|"))
        pipeline_layout.addWidget(QLabel("Mipmaps:"))
        pipeline_layout.addWidget(self.staging_pvrtt_mipmaps_combo)
        pipeline_layout.addStretch(1)
        group_layout.addLayout(pipeline_layout)
        self.staging_pvrtt_colorspace_combo.currentTextChanged.connect(self._on_staging_pvrtt_colorspace_changed)
        self._on_staging_pvrtt_colorspace_changed(self.staging_pvrtt_colorspace_combo.currentText())
        return group

    def _on_staging_pvrtt_colorspace_changed(self, text: str):
        current_encoding = self.staging_pvrtt_encoding_combo.currentText()
        self.staging_pvrtt_encoding_combo.blockSignals(True)
        self.staging_pvrtt_encoding_combo.clear()
        options = ["Original", "RGBA8888", "BC1 (DXT1)", "BC3 (DXT5)"]
        if text == 'sRGB':
            valid_options = ["Original", "RGBA8888", "BC3 (DXT5)"]
            self.staging_pvrtt_encoding_combo.addItems(valid_options)
        else: # Linear
            self.staging_pvrtt_encoding_combo.addItems(options)
        if current_encoding in options:
            self.staging_pvrtt_encoding_combo.setCurrentText(current_encoding)
        else:
            self.staging_pvrtt_encoding_combo.setCurrentText("Original")
        self.staging_pvrtt_encoding_combo.blockSignals(False)

    def populate_from_model(self, s: 'SettingsModel') -> None:
        self.main_engine_exts_edit.setText(_list_to_str(s.main_engine_exts))
        self.exclusive_extensions_edit.setText(_list_to_str(s.exclusive_extensions))
        self.force_preconvert_encodings_edit.setText(_list_to_str(s.force_preconvert_encodings))
        self.command_timeout_edit.setText(str(s.command_timeout))
        self.keep_preprocessed_check.setChecked(s.keep_preprocessed_files)
        self.save_preconvert_fallback_files_check.setChecked(s.save_preconvert_fallback_files)
        self.enable_dithering_check.setChecked(s.enable_dithering)
        self.jobs_check.setChecked(s.enable_job_control)
        self.jobs_spinbox.setValue(s.num_jobs)
        self.generate_hd_check.setChecked(s.generate_hd)
        self.generate_sd_check.setChecked(s.generate_sd)
        self.gen_hd_mipmaps_check.setChecked(s.gen_hd_mipmaps)
        self.gen_sd_mipmaps_check.setChecked(s.gen_sd_mipmaps)
        self.hd_suffix_edit.setText(s.hd_suffix)
        self.sd_suffix_edit.setText(s.sd_suffix)
        self.staging_nvtt_exts_edit.setText(_list_to_str(s.staging_nvtt_exts))
        self.staging_nvtt_colorspace_combo.setCurrentText(s.staging_nvtt_colorspace)
        self._on_staging_nvtt_colorspace_changed(s.staging_nvtt_colorspace)
        self.staging_nvtt_encoding_combo.setCurrentText(s.staging_nvtt_encoding)
        self.staging_nvtt_quality_combo.setCurrentText(s.staging_nvtt_quality)
        self.staging_nvtt_mipmaps_combo.setCurrentText(s.staging_nvtt_mipmaps)
        self.staging_pvrtt_exts_edit.setText(_list_to_str(s.staging_pvrtt_exts))
        self.staging_pvrtt_colorspace_combo.setCurrentText(s.staging_pvrtt_colorspace)
        self._on_staging_pvrtt_colorspace_changed(s.staging_pvrtt_colorspace)
        self.staging_pvrtt_encoding_combo.setCurrentText(s.staging_pvrtt_encoding)
        self.staging_pvrtt_quality_combo.setCurrentText(s.staging_pvrtt_quality)
        self.staging_pvrtt_mipmaps_combo.setCurrentText(s.staging_pvrtt_mipmaps)

    def update_model_from_ui(self, s: 'SettingsModel') -> None:
        s.main_engine_exts = _to_list(self.main_engine_exts_edit.text())
        s.exclusive_extensions = _to_list(self.exclusive_extensions_edit.text())
        s.force_preconvert_encodings = _to_list(self.force_preconvert_encodings_edit.text())
        try:
            s.command_timeout = int(self.command_timeout_edit.text())
        except (ValueError, TypeError):
            s.command_timeout = 300
        s.keep_preprocessed_files = self.keep_preprocessed_check.isChecked()
        s.save_preconvert_fallback_files = self.save_preconvert_fallback_files_check.isChecked()
        s.enable_dithering = self.enable_dithering_check.isChecked()
        s.enable_job_control = self.jobs_check.isChecked()
        s.num_jobs = self.jobs_spinbox.value()
        s.generate_hd = self.generate_hd_check.isChecked()
        s.generate_sd = self.generate_sd_check.isChecked()
        s.gen_hd_mipmaps = self.gen_hd_mipmaps_check.isChecked()
        s.gen_sd_mipmaps = self.gen_sd_mipmaps_check.isChecked()
        s.hd_suffix = self.hd_suffix_edit.text()
        s.sd_suffix = self.sd_suffix_edit.text()
        s.staging_nvtt_exts = _to_list(self.staging_nvtt_exts_edit.text())
        s.staging_nvtt_colorspace = self.staging_nvtt_colorspace_combo.currentText()
        s.staging_nvtt_encoding = self.staging_nvtt_encoding_combo.currentText()
        s.staging_nvtt_quality = self.staging_nvtt_quality_combo.currentText()
        s.staging_nvtt_mipmaps = self.staging_nvtt_mipmaps_combo.currentText()
        s.staging_pvrtt_exts = _to_list(self.staging_pvrtt_exts_edit.text())
        s.staging_pvrtt_colorspace = self.staging_pvrtt_colorspace_combo.currentText()
        s.staging_pvrtt_encoding = self.staging_pvrtt_encoding_combo.currentText()
        s.staging_pvrtt_quality = self.staging_pvrtt_quality_combo.currentText()
        s.staging_pvrtt_mipmaps = self.staging_pvrtt_mipmaps_combo.currentText()