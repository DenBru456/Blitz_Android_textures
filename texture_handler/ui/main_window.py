import sys
import os
import shutil
import warnings
from pathlib import Path
from datetime import datetime
from typing import Optional, List
import configparser
import tempfile 
from core.utils import get_base_path 

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLineEdit, QCheckBox, QRadioButton, QGroupBox, QComboBox,
    QProgressBar, QTextEdit, QLabel, QFileDialog, QMessageBox, QDialog,
    QToolButton, QMenu, QAction, QWidgetAction, QStyle
)
from PyQt5.QtCore import QThread, Qt, pyqtSignal, QSize
from PyQt5.QtGui import QShowEvent, QIcon

from .settings_dialog import SettingsDialog
from .multi_encode_dialog import MultiEncodeDialog
from .log_highlighter import LogHighlighter
from .stylesheet import STYLE
from core.config import (
    CfgKey, APP_DATA_DIR, PRESETS_DIR, CONFIG_FILE, config, load_config
)
from core.worker import Worker
from core.plugin_manager import PluginManager
from core.tools import update_tool_paths, PVRTEXTOOL_CLI_PATH, NVCOMPRESS_EXE, NVDDSINFO_EXE, PVRTEXTLIB_DLL_PATH
from core.settings_model import SettingsModel, _list_to_str, _to_list

warnings.filterwarnings('ignore', category=DeprecationWarning)

class ClickableLabel(QLabel):
    """A QLabel that emits a 'clicked' signal when pressed."""
    clicked = pyqtSignal()
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        self.clicked.emit()

class MenuActionWidget(QWidget):
    """A custom widget for a menu item with a checkbox and a clickable label."""
    toggled = pyqtSignal(bool)
    triggered = pyqtSignal()

    def __init__(self, text: str, is_checked: bool, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 2, 5, 2)
        
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(is_checked)
        self.checkbox.toggled.connect(self.toggled.emit)

        self.button = QPushButton(text)
        self.button.setFlat(True)
        self.button.setObjectName("menuActionButton")
        self.button.clicked.connect(self.triggered.emit)
        
        layout.addWidget(self.checkbox)
        layout.addWidget(self.button)
        layout.addStretch()

    def setChecked(self, state: bool):
        self.checkbox.setChecked(state)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker_thread: Optional[QThread] = None
        self.worker: Optional[Worker] = None
        self.log_file_path: Optional[Path] = None
        self.current_preset_name = "Default"
        self.setWindowIcon(QIcon(str(get_base_path() / 'app_icon.ico')))
        
        load_config()
        self.settings = SettingsModel()
        if config.has_option('PATHS', CfgKey.NV_TOOLS_PATH):
            self.settings.nv_tools_path = config['PATHS'][CfgKey.NV_TOOLS_PATH]
        if config.has_option('PATHS', CfgKey.PVRTEXTOOL_PATH):
            self.settings.pvrtextool_path = config['PATHS'][CfgKey.PVRTEXTOOL_PATH]
        
        self.initUI()
        self.cleanup_old_temp_dirs()
        self.setAcceptDrops(True)
        self.plugin_manager = PluginManager(self.log_message)
        self.load_settings_from_preset(config['General'].get(CfgKey.LAST_PRESET, 'Default'), on_startup=True)

    def showEvent(self, event: QShowEvent):
        """Event triggered when the window is shown."""
        super().showEvent(event)
        # Synchronize the heights of the start and stop buttons.
        stop_button_height = self.stop_button.height()
        self.start_button.setFixedHeight(stop_button_height)
        self.settings_button.setFixedHeight(stop_button_height)
        self.settings_button.setFixedWidth(stop_button_height)

    def initUI(self):
        self.setWindowTitle("Texture handler 1.2.7 (Workflow Control)")
        self.setGeometry(100, 100, 850, 750)
        self.setStyleSheet(STYLE)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        main_layout.addWidget(self._create_path_group())
        options_layout = QHBoxLayout()
        options_layout.addLayout(self._create_left_options_panel(), 1)
        options_layout.addLayout(self._create_right_options_panel(), 1)
        main_layout.addLayout(options_layout)
        
        self.progress_bar = QProgressBar(textVisible=True)
        self.progress_bar.setFormat("Ready")
        self.log_display = QTextEdit(readOnly=True)
        self.highlighter = LogHighlighter(self.log_display.document())

        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.log_display)
        main_layout.addLayout(self._create_control_buttons())

    def _create_path_group(self) -> QGroupBox:
        path_group = QGroupBox("Paths")
        path_layout = QGridLayout()
        self.source_path_edit = QLineEdit()
        self.dest_path_edit = QLineEdit(readOnly=True)
        source_btn = QPushButton("Browse..."); source_btn.clicked.connect(self.browse_source)
        path_layout.addWidget(QLabel("Source:"), 0, 0); path_layout.addWidget(self.source_path_edit, 0, 1); path_layout.addWidget(source_btn, 0, 2)
        path_layout.addWidget(QLabel("Destination:"), 1, 0); path_layout.addWidget(self.dest_path_edit, 1, 1, 1, 2)
        path_group.setLayout(path_layout)
        return path_group

    def _create_left_options_panel(self) -> QVBoxLayout:
        left_opts = QVBoxLayout()
        flags_group = QGroupBox("Processing Flags")
        flags_grid = QGridLayout()
        self.data_check = QCheckBox("Data (PBR)")
        self.camo_check = QCheckBox("Camo")
        self.data_old_check = QCheckBox("Data (old)")
        self.color_linear_check = QCheckBox("Color (Linear)")
        self.color_srgb_check = QCheckBox("Color (sRGB)")
        for i, w in enumerate([self.data_check, self.camo_check, self.data_old_check, self.color_linear_check, self.color_srgb_check]):
            flags_grid.addWidget(w, i, 0)
        flags_group.setLayout(flags_grid)
        self.data_mode_group = QGroupBox("Data Channels")
        data_mode_layout = QHBoxLayout()
        self.data_radio_aaag = QRadioButton("AAAG") 
        self.data_radio_rrrg = QRadioButton("RRRG")
        self.data_radio_auto = QRadioButton("Auto")
        data_mode_layout.addWidget(self.data_radio_aaag) 
        data_mode_layout.addWidget(self.data_radio_rrrg)
        data_mode_layout.addWidget(self.data_radio_auto) 
        self.data_mode_group.setLayout(data_mode_layout)
        self.camo_mode_group = QGroupBox("Camo Method")
        camo_mode_layout = QHBoxLayout()
        self.camo_radio_blitz = QRadioButton("Blitz (A8)") 
        self.camo_radio_astc = QRadioButton("ASTC")
        camo_mode_layout.addWidget(self.camo_radio_blitz) 
        camo_mode_layout.addWidget(self.camo_radio_astc)
        self.camo_mode_group.setLayout(camo_mode_layout)
        left_opts.addWidget(flags_group)
        left_opts.addWidget(self.data_mode_group)
        left_opts.addWidget(self.camo_mode_group)
        left_opts.addStretch(1)
        return left_opts

    def _create_right_options_panel(self) -> QVBoxLayout:
        right_opts = QVBoxLayout()
        astc_group = QGroupBox("ASTC Options")
        astc_layout = QGridLayout()
        astc_formats = ["4x4", "5x4", "5x5", "6x5", "6x6", "8x5", "8x6", "10x5", "10x6", "8x8", "10x8", "10x10", "12x10", "12x12", "Multi"]
        self.astc_format_combo = QComboBox()
        self.astc_format_combo.addItems(astc_formats)
        self.astc_format_combo.currentTextChanged.connect(self._on_astc_mode_changed)
        self.astc_quality_combo = QComboBox()
        self.astc_quality_map = {"Very Fast": "astcveryfast", "Fast": "astcfast", "Medium": "astcmedium", "Thorough": "astcthorough", "Exhaustive": "astcexhaustive"}
        self.astc_quality_combo.addItems(self.astc_quality_map.keys())
        self.multi_encode_config_button = QPushButton("Configure...")
        self.multi_encode_config_button.clicked.connect(self._open_multi_encode_dialog)
        self.multi_encode_config_button.setVisible(False)
        astc_layout.addWidget(QLabel("Block Size:"), 0, 0)
        astc_layout.addWidget(self.astc_format_combo, 0, 1)
        astc_layout.addWidget(self.multi_encode_config_button, 0, 2)
        astc_layout.addWidget(QLabel("Quality:"), 1, 0)
        astc_layout.addWidget(self.astc_quality_combo, 1, 1, 1, 2)
        astc_group.setLayout(astc_layout)
        ignore_group = QGroupBox("Ignore Lists (for Textures)")
        ignore_layout = QGridLayout()
        self.ignore_names_edit, self.ignore_parts_edit, self.ignore_folders_edit = QLineEdit(), QLineEdit(), QLineEdit()
        self.ignore_encodings_edit = QLineEdit()
        self.ignore_encodings_edit.setPlaceholderText("e.g., bc3, bc3 unorm, astc 4x4 unorm, srgb")
        for i, (lbl, w) in enumerate([("Full Names:", self.ignore_names_edit), ("Parts of Name:", self.ignore_parts_edit), ("Folder Names:", self.ignore_folders_edit)]):
            ignore_layout.addWidget(QLabel(lbl), i, 0); ignore_layout.addWidget(w, i, 1)
        ignore_layout.addWidget(QLabel("Encodings:"), ignore_layout.rowCount(), 0); ignore_layout.addWidget(self.ignore_encodings_edit, ignore_layout.rowCount() - 1, 1)
        ignore_group.setLayout(ignore_layout)
        right_opts.addWidget(astc_group); right_opts.addWidget(ignore_group); right_opts.addStretch(1)
        return right_opts

    def _create_control_buttons(self) -> QHBoxLayout:
        button_layout = QHBoxLayout()
        
        self.settings_button = QPushButton()
        self.settings_button.setObjectName("settingsButton")
        icon = self.style().standardIcon(QStyle.SP_FileDialogDetailedView)
        self.settings_button.setIcon(icon)
        self.settings_button.setIconSize(QSize(20, 20))
        self.settings_button.setToolTip("Settings")
        self.settings_button.clicked.connect(self.open_settings_dialog)

        self.clear_log_button = QPushButton("Clear Log", objectName="settingsButton")
        self.clear_log_button.clicked.connect(self.clear_log_display)
        self.open_folder_button = QPushButton("Open Output", objectName="settingsButton")
        self.open_folder_button.clicked.connect(self.open_destination_folder)
        self.open_folder_button.setVisible(False)
        button_layout.addWidget(self.settings_button)
        button_layout.addWidget(self.clear_log_button)
        button_layout.addWidget(self.open_folder_button)
        button_layout.addStretch(1)
        
        self.start_button = QToolButton()
        self.start_button.setText("Start")
        self.start_button.setPopupMode(QToolButton.MenuButtonPopup)
        self.start_button.clicked.connect(lambda: self.start_processing('full'))
        
        self.start_menu = QMenu(self)
        self.start_button.setMenu(self.start_menu)
        self.start_menu.aboutToShow.connect(self._build_start_menu)

        self.stop_button = QPushButton("Stop", enabled=False); self.stop_button.clicked.connect(self.stop_processing)
        button_layout.addWidget(self.start_button); button_layout.addWidget(self.stop_button)
        return button_layout

    def _build_start_menu(self):
        self.start_menu.clear()
        
        debug_label = ClickableLabel("Debug")
        debug_label.setAlignment(Qt.AlignCenter)
        debug_label.setObjectName("menuActionLabel")
        debug_label.clicked.connect(lambda: self.start_processing('debug_only'))
        
        debug_action = QWidgetAction(self.start_menu)
        debug_action.setDefaultWidget(debug_label)
        self.start_menu.addAction(debug_action)
        
        self.start_menu.addSeparator()

        is_staging_enabled = self.settings.staging_nvtt_enabled or self.settings.staging_pvrtt_enabled
        staging_widget = MenuActionWidget("Staging", is_staging_enabled)
        
        def toggle_staging(checked):
            self.settings.staging_nvtt_enabled = checked
            self.settings.staging_pvrtt_enabled = checked
        
        staging_widget.toggled.connect(toggle_staging)
        staging_widget.triggered.connect(lambda: self.start_processing('preprocess_only'))
        staging_action = QWidgetAction(self.start_menu)
        staging_action.setDefaultWidget(staging_widget)
        self.start_menu.addAction(staging_action)
        
        fallback_widget = MenuActionWidget("Fallback", self.settings.run_fallback_conversion)
        fallback_widget.toggled.connect(lambda checked: setattr(self.settings, 'run_fallback_conversion', checked))
        fallback_widget.triggered.connect(lambda: self.start_processing('fallback_only'))
        fallback_action = QWidgetAction(self.start_menu)
        fallback_action.setDefaultWidget(fallback_widget)
        self.start_menu.addAction(fallback_action)

        main_widget = MenuActionWidget("Main", self.settings.main_conversion_enabled)
        main_widget.toggled.connect(lambda checked: setattr(self.settings, 'main_conversion_enabled', checked))
        main_widget.triggered.connect(lambda: self.start_processing('main_only'))
        main_action = QWidgetAction(self.start_menu)
        main_action.setDefaultWidget(main_widget)
        self.start_menu.addAction(main_action)

        sizable_widgets = [debug_label, staging_widget.button, fallback_widget.button, main_widget.button]
        max_width = 0
        for widget in sizable_widgets:
            width = widget.sizeHint().width()
            if width > max_width:
                max_width = width
        
        for widget in sizable_widgets:
            widget.setMinimumWidth(max_width)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and len(e.mimeData().urls()) == 1:
            path = Path(e.mimeData().urls()[0].toLocalFile())
            if path.is_dir():
                e.acceptProposedAction()

    def dropEvent(self, e):
        if not e.mimeData().hasUrls(): return
        path = Path(e.mimeData().urls()[0].toLocalFile())
        if path.is_dir(): self.set_source_path(str(path))

    def closeEvent(self, event):
        config['General'][CfgKey.LAST_PRESET] = self.current_preset_name
        self.save_config()
        if self.worker_thread and self.worker_thread.isRunning():
            self.log_message("[INFO] Window closing..."); 
            self.stop_processing()
            self.worker_thread.wait()
        event.accept()

    def set_source_path(self, path_str: str):
        source_path = Path(path_str)
        self.source_path_edit.setText(path_str)
        dest_name = source_path.name + "_to_android"
        self.dest_path_edit.setText(str(source_path.with_name(dest_name)))
        self.log_message(f"Set source: {path_str}")

    def browse_source(self):
        if d := QFileDialog.getExistingDirectory(self, "Select Source Directory"): self.set_source_path(d)

    def open_destination_folder(self):
        dest_path = self.dest_path_edit.text()
        if dest_path and Path(dest_path).exists():
            try: os.startfile(dest_path)
            except Exception as e: self.log_message(f"[ERROR] Could not open destination folder: {e}")
        else: self.log_message("[ERROR] Destination folder does not exist.")

    def clear_log_display(self):
        self.log_display.clear()
        self.log_message("--- Console log cleared by user. ---")
        
    def _on_astc_mode_changed(self, text: str):
        self.multi_encode_config_button.setVisible(text == "Multi")

    def _open_multi_encode_dialog(self):
        dialog = MultiEncodeDialog(self.settings.astc_formats_multi, self)
        if dialog.exec_() == QDialog.Accepted:
            self.settings.astc_formats_multi = dialog.get_values()
            self.log_message("[INFO] Multi-Encode settings updated.")

    def open_settings_dialog(self):
        dialog = SettingsDialog(self)
        dialog.populate_from_model(self.settings)
        dialog.exec_()

    def start_processing(self, mode: str = 'full'):
        self._update_model_from_ui()
        
        source_path = Path(self.settings.source_path)
        if not source_path.is_dir():
            QMessageBox.warning(self, "Invalid Source", "Please select a valid source directory.")
            return
        
        update_tool_paths(self.settings.pvrtextool_path, self.settings.nv_tools_path)
        
        missing = [p for p in [PVRTEXTOOL_CLI_PATH, PVRTEXTLIB_DLL_PATH, NVCOMPRESS_EXE, NVDDSINFO_EXE] if not p.exists()]
        if missing:
            missing_str = "\n- ".join(map(str, missing))
            QMessageBox.critical(self, "Tools Not Found", f"The following tools are missing:\n- {missing_str}")
            return
            
        try:
            log_dir = APP_DATA_DIR / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            self.log_file_path = log_dir / f"log_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt"
        except Exception as e:
            self.log_file_path = None
            self.log_message(f"[ERROR] Could not create log file directory: {e}")
            
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.open_folder_button.setVisible(False)
        self.log_display.clear()
        self.progress_bar.setValue(0)
        self.log_message(f"[INFO] Logging to file: {self.log_file_path}")
        
        self.worker_thread = QThread()
        self.worker = Worker(self.settings, self.plugin_manager, mode)
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.update_progress)
        self.worker.log.connect(self.log_message)
        self.worker.finished.connect(self.on_processing_finished)
        self.worker_thread.start()

    def stop_processing(self):
        if self.worker:
            self.worker.stop()
            self.stop_button.setText("Stopping...")
            self.stop_button.setEnabled(False)

    def on_processing_finished(self):
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.stop_button.setText("Stop")
        self.open_folder_button.setVisible(True)
        self.progress_bar.setFormat("Finished")
        if self.log_file_path:
            self.log_message(f"[INFO] Log file saved to {self.log_file_path}")
        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait()
        self.log_file_path = None
        self.worker_thread = None
        self.worker = None

    def update_progress(self, val: int, name: str):
        self.progress_bar.setValue(val)
        self.progress_bar.setFormat(f"{val}% - {name}")

    def log_message(self, msg: str):
        full_msg = f"{datetime.now().strftime('%H:%M:%S')} | {msg}"
        self.log_display.append(full_msg)
        if self.log_file_path:
            try:
                with open(self.log_file_path, "a", encoding="utf-8") as f: f.write(f"{full_msg}\n")
            except Exception as e:
                self.log_display.append(f"ERROR: Failed to write to log file: {e}")
                self.log_file_path = None
    
    def get_preset_names(self) -> List[str]:
        custom_presets = [p.stem for p in PRESETS_DIR.glob("*.ini") if p.name.lower() != 'config.ini']
        return sorted(["Default"] + custom_presets)

    def load_settings_from_preset(self, preset_name: str, on_startup: bool = False, save_as_last: bool = True):
        current_nv_path = self.settings.nv_tools_path
        current_pvr_path = self.settings.pvrtextool_path
        new_settings = SettingsModel()
        new_settings.nv_tools_path = current_nv_path
        new_settings.pvrtextool_path = current_pvr_path

        if preset_name != 'Default':
            preset_file = PRESETS_DIR / f"{preset_name}.ini"
            if preset_file.exists():
                preset_config = configparser.ConfigParser()
                preset_config.read(preset_file)
                new_settings.load_from_config(preset_config, is_preset=True)
            else:
                self.log_message(f"[ERROR] Preset '{preset_name}' not found. Loading defaults.")
                preset_name = "Default"
        
        self.settings = new_settings
        self.current_preset_name = preset_name
        
        if on_startup and hasattr(self, 'log_display'): self._update_ui_from_model()
        elif not on_startup: self._update_ui_from_model()
            
        self.setWindowTitle(f"Texture handler 1.2.7- Preset: {preset_name}")
        
        if save_as_last:
            config['General'][CfgKey.LAST_PRESET] = preset_name
            self.save_config()

    def save_settings_to_preset(self, preset_name: str) -> bool:
        self._update_model_from_ui()
        preset_config = configparser.ConfigParser()
        self.settings.save_to_config(preset_config, is_preset=True)
        preset_file = PRESETS_DIR / f"{preset_name}.ini"
        try:
            with open(preset_file, 'w') as f: preset_config.write(f)
            self.log_message(f"[INFO] Saved preset '{preset_name}'")
            return True
        except OSError as e:
            self.log_message(f"[ERROR] Failed to save preset '{preset_name}': {e}")
            return False

    def delete_preset(self, preset_name: str) -> bool:
        preset_file = PRESETS_DIR / f"{preset_name}.ini"
        try:
            preset_file.unlink()
            self.log_message(f"[INFO] Deleted preset: {preset_name}")
            return True
        except OSError as e:
            self.log_message(f"[ERROR] Could not delete preset file '{preset_file}': {e}")
            return False

    def _update_ui_from_model(self):
        s = self.settings
        self.source_path_edit.setText(s.source_path)
        self.dest_path_edit.setText(s.dest_path)
        self.data_check.setChecked(s.do_data)
        self.camo_check.setChecked(s.do_camo)
        self.data_old_check.setChecked(s.do_data_old)
        self.color_linear_check.setChecked(s.do_color_linear)
        self.color_srgb_check.setChecked(s.do_color_srgb)
        self.data_radio_aaag.setChecked(s.data_channel_mode == 'AAAG')
        self.data_radio_rrrg.setChecked(s.data_channel_mode == 'RRRG')
        self.data_radio_auto.setChecked(s.data_channel_mode == 'Auto')
        self.camo_radio_blitz.setChecked(s.camo_mode == 'Blitz')
        self.camo_radio_astc.setChecked(s.camo_mode == 'ASTC')
        self.astc_format_combo.setCurrentText(s.astc_format)
        
        quality_rev_map = {v: k for k, v in self.astc_quality_map.items()}
        self.astc_quality_combo.setCurrentText(quality_rev_map.get(s.astc_quality, "Very Fast"))

        self.ignore_names_edit.setText(_list_to_str(s.ignore_names))
        self.ignore_parts_edit.setText(_list_to_str(s.ignore_parts))
        self.ignore_folders_edit.setText(_list_to_str(s.ignore_folders))
        self.ignore_encodings_edit.setText(_list_to_str(s.ignore_encodings))

    def _update_model_from_ui(self):
        s = self.settings
        s.source_path = self.source_path_edit.text()
        s.dest_path = self.dest_path_edit.text()
        s.do_data = self.data_check.isChecked()
        s.do_camo = self.camo_check.isChecked()
        s.do_data_old = self.data_old_check.isChecked()
        s.do_color_linear = self.color_linear_check.isChecked()
        s.do_color_srgb = self.color_srgb_check.isChecked()
        if self.data_radio_aaag.isChecked(): s.data_channel_mode = "AAAG"
        elif self.data_radio_rrrg.isChecked(): s.data_channel_mode = "RRRG"
        else: s.data_channel_mode = "Auto"
        s.camo_mode = "Blitz" if self.camo_radio_blitz.isChecked() else "ASTC"
        s.astc_format = self.astc_format_combo.currentText()
        s.astc_quality = self.astc_quality_map[self.astc_quality_combo.currentText()]
        
        s.ignore_names = _to_list(self.ignore_names_edit.text())
        s.ignore_parts = _to_list(self.ignore_parts_edit.text())
        s.ignore_folders = _to_list(self.ignore_folders_edit.text())
        s.ignore_encodings = _to_list(self.ignore_encodings_edit.text())

    def apply_settings_to_dialog(self, dialog: 'SettingsDialog'):
        dialog.populate_from_model(self.settings)

    def update_paths_and_save_config(self):
        config['PATHS'][CfgKey.NV_TOOLS_PATH] = self.settings.nv_tools_path
        config['PATHS'][CfgKey.PVRTEXTOOL_PATH] = self.settings.pvrtextool_path
        self.save_config()

    def save_config(self):
        with open(CONFIG_FILE, 'w') as f: config.write(f)
    
    def cleanup_old_temp_dirs(self):
        self.log_message("[INFO] Checking for orphaned temporary directories...")
        found_and_removed = False
        temp_root = Path(tempfile.gettempdir())
        
        for item in temp_root.iterdir():
            if item.is_dir() and (item.name.startswith("srgb_") or item.name.endswith("_preprocessed_dds")):
                try:
                    shutil.rmtree(item)
                    self.log_message(f"[CLEANUP] Removed orphaned temp dir: {item}")
                    found_and_removed = True
                except OSError as e:
                    self.log_message(f"[CLEANUP-ERROR] Could not remove {item}: {e}")
        
        if not found_and_removed:
            self.log_message("[INFO] No orphaned directories found.")