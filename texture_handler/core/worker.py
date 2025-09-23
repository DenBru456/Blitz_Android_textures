import tempfile
import shutil
import time
import re
from pathlib import Path
from typing import Dict, Any, Optional

from PyQt5.QtCore import QObject, pyqtSignal

from .config import CfgKey
from .engine import TextureEngine
from .plugin_manager import PluginManager
from .settings_model import SettingsModel

class Worker(QObject):
    finished = pyqtSignal()
    progress = pyqtSignal(int, str)
    log = pyqtSignal(str)

    def __init__(self, settings: SettingsModel, plugin_manager: PluginManager, mode: str = 'full'):
        super().__init__()
        self.settings = settings
        self.plugin_manager = plugin_manager
        self.mode = mode
        
        class DummyEngine(TextureEngine):
            def run_command(self, cmd: list, cwd: Optional[Path] = None) -> None:
                str_cmd = [str(c) for c in cmd]
                self.log.emit(f"[DEBUG] Would execute: {' '.join(str_cmd)}")
                return None
        
        self.engine = DummyEngine(settings, self.log) if self.mode == 'debug_only' else TextureEngine(settings, self.log)
        
        self.start_time = 0; self.files_scanned = 0; self.files_processed = 0
        self.files_ignored = 0; self.files_copied = 0; self.errors = 0

    def stop(self) -> None:
        self.log.emit("--- STOP request received. Finishing current file... ---")
        self.engine.stop()

    def run(self) -> None:
        self.start_time = time.time()
        source_dir = Path(self.settings.source_path)
        if not source_dir.is_dir():
            self.log.emit(f"[ERROR] Source not found: {source_dir}")
            self.finished.emit()
            return
            
        try:
            if self.mode == 'debug_only': self._run_debug_mode()
            elif self.mode == 'preprocess_only': self._run_staging_only_mode()
            elif self.mode == 'fallback_only': self._run_fallback_only_mode()
            elif self.mode == 'main_only': self._run_main_mode(staging_dir=None)
            elif self.mode == 'full': self._run_full_mode()
        finally:
            self._log_summary()
            self.finished.emit()

    def _get_files_to_process(self):
        """Gets all files and filters out non-image types."""
        all_files = [p for p in Path(self.settings.source_path).rglob('*') if p.is_file()]
        image_extensions = {'.dds', '.tga', '.png', '.pvr'}
        image_files = [f for f in all_files if f.suffix.lower() in image_extensions]
        
        ignored_count = len(all_files) - len(image_files)
        if ignored_count > 0:
            self.log.emit(f"[INFO] Ignored {ignored_count} non-image files (e.g., desktop.ini).")
            self.files_ignored += ignored_count

        return image_files

    def _run_debug_mode(self):
        self.log.emit("\n--- STARTING DEBUG MODE (DRY RUN) ---")
        files_to_iterate = self._get_files_to_process()
        self.files_scanned = len(files_to_iterate)
        for i, file_path in enumerate(files_to_iterate):
            self.progress.emit(int(((i + 1) / self.files_scanned) * 100), file_path.name)
            self.log.emit(f"--- Analyzing: {file_path.name} ---")
            tex_type = self.engine.get_texture_type(file_path)
            self.log.emit(f"[DEBUG] Classification Result: {tex_type or 'None'}")
    
    def _run_staging_only_mode(self):
        self.log.emit("\n--- STARTING STAGING ONLY MODE ---")
        self.engine.run_staging(Path(self.settings.source_path))
        self.log.emit("--- Staging finished. ---")

    def _run_fallback_only_mode(self):
        if not self.settings.run_fallback_conversion:
            self.log.emit("\n--- Fallback conversion is disabled. Skipping. ---")
            return
            
        self.log.emit("\n--- STARTING FALLBACK ONLY MODE ---")
        files_to_iterate = self._get_files_to_process()
        self.files_scanned = len(files_to_iterate)
        with tempfile.TemporaryDirectory(prefix="fallback_") as temp_dir:
            for i, file_path in enumerate(files_to_iterate):
                if not self.engine._is_running: break
                self.progress.emit(int(((i + 1) / self.files_scanned) * 100), file_path.name)
                
                # First, classify the file to determine its intended purpose
                tex_type = self.engine.get_texture_type(file_path)
                
                # Determine the required destination colorspace based on the classification
                dest_colorspace = 'srgb' if tex_type == 'srgb' else 'linear'
                
                # Call the single, intelligent preprocessing function
                self.engine.preprocess_input_for_pvrt(file_path, dest_colorspace, Path(temp_dir))

    def _run_full_mode(self):
        staging_dir = None
        if self.settings.staging_nvtt_enabled or self.settings.staging_pvrtt_enabled:
            staging_dir = self.engine.run_staging(Path(self.settings.source_path))
            self.settings.preprocessor_dir = str(staging_dir)
        
        if self.settings.main_conversion_enabled:
            self._run_main_mode(staging_dir)
        else:
            self.log.emit("--- Main conversion disabled by user. Skipping. ---")

    def _run_main_mode(self, staging_dir: Optional[Path]):
        srgb_temp_dir = None
        try:
            srgb_temp_dir = Path(tempfile.mkdtemp(prefix="srgb_"))
            self.settings.srgb_temp_dir = str(srgb_temp_dir)
            self.log.emit(f"[INFO] Using temp sRGB dir: {srgb_temp_dir}")
            

            # Get ALL files, not just images, so passthrough works correctly.
            all_files = [p for p in Path(self.settings.source_path).rglob('*') if p.is_file()]
            image_extensions = {'.dds', '.tga', '.png', '.pvr'}
            self.files_scanned = len(all_files)
            
            for i, file_path in enumerate(all_files):
                if not self.engine._is_running: break
                
                self.progress.emit(int(((i + 1) / self.files_scanned) * 100 if self.files_scanned > 0 else 0), file_path.name)
                
                is_image = file_path.suffix.lower() in image_extensions
                
                # Check ignore lists early for images
                is_on_main_ignore_list = self._check_main_ignore_list(file_path) if is_image else False

                # Always check for passthrough first for ALL files.
                if self._handle_passthrough(file_path, is_on_main_ignore_list):
                    self.files_copied += 1
                
                # If it's not an image, we are done with it.
                if not is_image:
                    self.files_ignored += 1
                    continue
                
                # If it's an image on the ignore list, we are also done with it.
                if is_on_main_ignore_list:
                    self.log.emit(f"[IGNORE] Skipping main processing for '{file_path.name}'.")
                    self.files_ignored += 1
                    continue
                
                # --- Original Image Processing Logic Resumes Here ---
                tex_type = self.engine.get_texture_type(file_path)

                do_process = False
                if tex_type:
                    flag_name = f"do_{tex_type}"
                    if tex_type in ["srgb", "linear"]: flag_name = f"do_color_{tex_type}"
                    do_process = getattr(self.settings, flag_name, False)
                
                if not do_process:
                    self.log.emit(f"[IGNORE] Skipping '{file_path.name}' (classified as '{tex_type}') because its processing flag is disabled.")
                    self.files_ignored += 1
                    continue

                path_to_process = self._get_path_to_process(file_path, staging_dir)
                if not path_to_process:
                    continue # Error was logged in the function

                plugin = self.plugin_manager.get_plugin(tex_type)
                if plugin:
                    try:
                        plugin.process(self.engine, path_to_process, Path(self.settings.dest_path), srgb_temp_dir)
                        self.files_processed += 1
                    except Exception as e:
                        self.log.emit(f"[ERROR] Unhandled exception in plugin '{plugin.get_name()}': {e}")
                        self.errors += 1
        finally:
            self._cleanup_temp_dirs(srgb_temp_dir, staging_dir)

    def _check_main_ignore_list(self, file_path: Path) -> bool:
        if any(s in file_path.name for s in self.settings.ignore_parts) or \
           file_path.name in self.settings.ignore_names or \
           any(p in file_path.parts for p in self.settings.ignore_folders):
            return True
        api_info = self.engine.get_api_info(file_path)
        if api_info and self.settings.ignore_encodings:
            description = f"{api_info.pvr_format_name} {api_info.dxgi_format_name} {api_info.vulkan_format_name}".lower()
            for ignore_str in self.settings.ignore_encodings:
                if all(word in description for word in ignore_str.lower().split()):
                    self.log.emit(f"[IGNORE] Ignored '{file_path.name}' due to encoding match: '{ignore_str}'")
                    return True
        return False
    
    def _handle_passthrough(self, file_path: Path, is_on_main_ignore_list: bool) -> bool:
        if not self.settings.passthrough_enabled: return False
        ext = file_path.suffix.lstrip('.').lower()
        is_candidate = (ext in self.settings.passthrough_exts) or \
                       (self.settings.passthrough_filter_main_ignored and is_on_main_ignore_list)
        if not is_candidate: return False
        if any(p in file_path.name for p in self.settings.passthrough_ignore_parts) or \
           file_path.name in self.settings.passthrough_ignore_names or \
           any(p in file_path.parts for p in self.settings.passthrough_ignore_folders):
            return False
        rel_path = file_path.relative_to(self.settings.source_path)
        dest_path = Path(self.settings.dest_path) / rel_path
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file_path, dest_path)
        self.log.emit(f"[COPY] Copied passthrough file: {file_path.name}")
        return True

    def _get_path_to_process(self, file_path: Path, staging_dir: Optional[Path]) -> Optional[Path]:
        ext = file_path.suffix.lstrip('.').lower()
        if staging_dir and (ext in self.settings.staging_nvtt_exts or ext in self.settings.staging_pvrtt_exts):
            rel_path = file_path.relative_to(self.settings.source_path)
            dds_path = (staging_dir / rel_path).with_suffix('.dds')
            if dds_path.exists():
                self.log.emit(f"[INFO] Using staged '{dds_path.name}' for '{file_path.name}'")
                return dds_path
            else:
                self.log.emit(f"[WARNING] Staged DDS for '{file_path.name}' not found. It may have failed. Skipping original.")
                self.errors += 1
                return None
        return file_path

    def _cleanup_temp_dirs(self, srgb_temp: Optional[Path], preproc_dir: Optional[Path]):
        if srgb_temp and srgb_temp.exists():
            shutil.rmtree(srgb_temp, ignore_errors=True)
            self.log.emit(f"[CLEANUP] Cleaned up temp sRGB dir: {srgb_temp}")
        if preproc_dir and preproc_dir.exists() and not self.settings.keep_preprocessed_files:
            shutil.rmtree(preproc_dir, ignore_errors=True)
            self.log.emit(f"[CLEANUP] Cleaned up temp staging dir: {preproc_dir}")
        elif preproc_dir:
             self.log.emit(f"[INFO] Keeping staged files at: {preproc_dir}")

    def _log_summary(self):
        end_time = time.time()
        elapsed = end_time - self.start_time
        summary = [ "\n" + ("-" * 25), "--- Run Summary ---" ]
        mode_map = {
            'debug_only': 'Debug (Dry Run)',
            'preprocess_only': 'Staging Only',
            'fallback_only': 'Fallback Only',
            'main_only': 'Main Conversion Only',
            'full': 'Full Run'
        }
        summary.append(f"Mode: {mode_map.get(self.mode, 'Unknown')}")
        
        summary.extend([
            f"Total Time: {elapsed:.2f} seconds",
            f"Files Scanned: {self.files_scanned}",
            f"Files Processed: {self.files_processed}",
            f"Files Copied (Passthrough): {self.files_copied}",
            f"Files Saved (Fallback): {self.engine.files_saved_fallback}",
            f"Files Ignored: {self.files_ignored}",
            f"Errors: {self.errors}",
            "-" * 25
        ])
        self.log.emit("\n".join(summary))
