import sys
import os
import re
import itertools
import subprocess
from pathlib import Path
import shutil
from typing import Optional, Tuple, Dict, Any, List, Set, Literal

from PyQt5.QtCore import pyqtSignal

from .config import CfgKey
from . import tools
from .tools import get_dimensions_with_pvrtextlib, get_texture_api_info, to_short_path, TextureApiInfo, analyze_channels, _is_unopenable_by_pvr
from .settings_model import SettingsModel
from .formats import RGBA_8888_ID, BGRA_8888_ID, ARGB_8888_ID, ABGR_8888_ID

TextureType = Literal["srgb", "camo", "data", "data_old", "linear"]

class TextureEngine:
    def __init__(self, settings: SettingsModel, log_signal: pyqtSignal):
        self.config = settings
        self.log = log_signal
        self._is_running = True
        self.sibling_folder_cache: Dict[Path, List[str]] = {}
        self.api_info_cache: Dict[Path, Optional[TextureApiInfo]] = {}
        self.tools = tools
        self.files_saved_fallback = 0

    def stop(self):
        self._is_running = False

    def get_job_count(self) -> int:
        """Returns the user-configured number of jobs. 0 means auto."""
        return self.config.num_jobs

    def get_api_info(self, file_path: Path) -> Optional[TextureApiInfo]:
        if file_path not in self.api_info_cache:
            self.api_info_cache[file_path] = get_texture_api_info(file_path, self.log)
        return self.api_info_cache[file_path]

    def get_channel_analysis(self, file_path: Path) -> Optional[Dict[str, bool]]:
        return analyze_channels(file_path, self.log)

    def run_command(self, cmd: List[Any], cwd: Optional[Path] = None) -> Optional[subprocess.CompletedProcess]:
        str_cmd = [str(to_short_path(c)) if isinstance(c, Path) else str(c) for c in cmd]
        safe_cwd = to_short_path(cwd) if cwd else None
        self.log.emit(f"Executing: {' '.join(str_cmd)}" + (f" in {safe_cwd}" if safe_cwd else ""))
        try:
            res = subprocess.run(
                str_cmd, check=True, capture_output=True, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
                encoding='utf-8', errors='ignore', cwd=safe_cwd, timeout=self.config.command_timeout
            )
            if res.stdout: self.log.emit(f"[STDOUT] {res.stdout.strip()}")
            if res.stderr: self.log.emit(f"[STDERR] {res.stderr.strip()}")
            return res
        except subprocess.TimeoutExpired:
            self.log.emit(f"[ERROR] Command timed out after {self.config.command_timeout} seconds: {' '.join(str_cmd)}")
            return None
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            err_msg = e.stderr.strip() if hasattr(e, 'stderr') and e.stderr else f"Command failed or executable not found: {cmd[0]}"
            self.log.emit(f"[ERROR] {err_msg}")
            return None

    def _save_fallback_file(self, intermediate_file: Path, original_file: Path):
        if not self.config.save_preconvert_fallback_files:
            return
        source_dir = Path(self.config.source_path)
        fallback_dir = source_dir.parent / f"{source_dir.name}_fallback"
        rel_path = original_file.relative_to(self.config.source_path)
        dest_path = (fallback_dir / rel_path).with_suffix(intermediate_file.suffix)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(intermediate_file, dest_path)
        self.log.emit(f"[FALLBACK] Saved pre-converted file to: {dest_path}")
        self.files_saved_fallback += 1

    def preprocess_input_for_pvrt(self, file_path: Path, dest_colorspace: Literal['linear', 'srgb'], temp_dir: Path) -> Optional[Path]:
        is_buggy = False
        api_info = self.get_api_info(file_path)
        if self.config.run_fallback_conversion:
            if _is_unopenable_by_pvr(file_path):
                is_buggy = True
                self.log.emit(f"[INFO] File '{file_path.name}' is unopenable by PVRTexTool. Forcing fallback.")
            elif api_info and self.config.force_preconvert_encodings:
                format_info_str = f"{api_info.pvr_format_name} {api_info.dxgi_format_name} {api_info.vulkan_format_name}".lower().replace('_', ' ')
                if api_info.pvr_format_id in [RGBA_8888_ID, BGRA_8888_ID, ARGB_8888_ID, ABGR_8888_ID]:
                    format_info_str += " rgba8888"
                for rule in self.config.force_preconvert_encodings:
                    keywords = rule.lower().split()
                    if keywords and all(keyword in format_info_str for keyword in keywords):
                        is_buggy = True
                        self.log.emit(f"[INFO] Fallback rule '{rule}' matched for '{file_path.name}'.")
                        break
        if is_buggy:
            if dest_colorspace == 'linear':
                self.log.emit("[FALLBACK] Buggy file requires conversion to Linear DDS.")
                intermediate_dds = temp_dir / (self.get_base_name(file_path) + "_fallback.dds")
                cmd = [self.tools.NVTT_EXPORT_EXE, "--format", "bc3", "--export-transfer-function", "linear", "--no-cuda", "--output", intermediate_dds, file_path]
                if self.run_command(cmd):
                    self._save_fallback_file(intermediate_dds, file_path)
                    return intermediate_dds
            else:
                self.log.emit("[FALLBACK] Buggy file requires conversion to sRGB TGA.")
                intermediate_tga = temp_dir / (self.get_base_name(file_path) + "_fallback.tga")
                if self.run_command([self.tools.NVDECOMPRESS_EXE, file_path, intermediate_tga]):
                    self._save_fallback_file(intermediate_tga, file_path)
                    return intermediate_tga
            return None
            
        if file_path.suffix.lower() not in ['.dds', '.dx11.dds']:
            return file_path
        
        is_source_srgb = ('srgb' in api_info.pvr_format_name.lower() or 'srgb' in api_info.vulkan_format_name.lower() or 'srgb' in api_info.dxgi_format_name.lower()) if api_info else False
        
        if is_source_srgb and dest_colorspace == 'linear':
            self.log.emit(f"[INFO] Converting sRGB source '{file_path.name}' to Linear for processing.")
            intermediate_dds = temp_dir / (self.get_base_name(file_path) + "_linear_temp.dds")
            cmd = [self.tools.NVTT_EXPORT_EXE, "--format", "bc3", "--export-transfer-function", "linear", "--no-cuda", "--output", intermediate_dds, file_path]
            if self.run_command(cmd):
                self._save_fallback_file(intermediate_dds, file_path) # ADDED THIS LINE
                return intermediate_dds
            return None
        
        elif not is_source_srgb and dest_colorspace == 'srgb':
            self.log.emit(f"[INFO] Converting Linear source '{file_path.name}' to sRGB for processing.")
            intermediate_tga = temp_dir / (self.get_base_name(file_path) + "_srgb_temp.tga")
            if self.run_command([self.tools.NVDECOMPRESS_EXE, file_path, intermediate_tga]):
                self._save_fallback_file(intermediate_tga, file_path) # ADDED THIS LINE
                return intermediate_tga
            return None

        return file_path

    def get_dimensions(self, file_path: Path) -> Optional[Tuple[int, int]]:
        if (dims := get_dimensions_with_pvrtextlib(file_path, self.log)):
            return dims
        if file_path.suffix.lower() in ['.dds', '.dx11.dds']:
            res = self.run_command([self.tools.NVDDSINFO_EXE, file_path])
            if res and res.stdout:
                if m := re.search(r"(\d+)\s*x\s*(\d+)", res.stdout):
                    return int(m.group(1)), int(m.group(2))
                width_match = re.search(r"Width:\s+(\d+)", res.stdout)
                height_match = re.search(r"Height:\s+(\d+)", res.stdout)
                if width_match and height_match:
                    return int(width_match.group(1)), int(height_match.group(1))
        self.log.emit(f"[ERROR] Could not determine dimensions for {file_path.name}.")
        return None

    def get_base_name(self, file_path: Path) -> str:
        name = file_path.name
        for part in self.config.disposable_parts:
            if part in name:
                name = name.replace(part, '')
        stem = Path(name).stem
        while stem != name:
            name = stem
            stem = Path(name).stem
        return name

    def _generate_suffix_combinations(self, suffixes: List[str]) -> List[str]:
        if not suffixes: return []
        combinations = set()
        for i in range(1, len(suffixes) + 1):
            for p in itertools.permutations(suffixes, i):
                combinations.add("".join(p))
        return sorted(list(combinations), key=len, reverse=True)

    def _get_detection_name(self, file_path: Path) -> str:
        base_name = self.get_base_name(file_path)
        if not self.config.additional_suffixes: return base_name
        stripping_suffixes = self.config.additional_suffixes
        if self.config.enable_suffix_combinations:
            stripping_suffixes = self._generate_suffix_combinations(self.config.additional_suffixes)
        else:
            stripping_suffixes = sorted(list(self.config.additional_suffixes), key=len, reverse=True)
        for suffix in stripping_suffixes:
            if base_name.lower().endswith(suffix.lower()):
                return base_name[:-len(suffix)]
        return base_name

    def get_output_base(self, file_path: Path, dest_dir: Path) -> Path:
        base_str = self.config.source_path
        path_str = str(file_path)
        if self.config.preprocessor_dir and path_str.startswith(self.config.preprocessor_dir):
            base_str = self.config.preprocessor_dir
        elif self.config.srgb_temp_dir and path_str.startswith(self.config.srgb_temp_dir):
            base_str = self.config.srgb_temp_dir
        rel_path = file_path.parent.relative_to(base_str)
        out_folder = dest_dir / rel_path
        out_folder.mkdir(parents=True, exist_ok=True)
        return out_folder / self.get_base_name(file_path)

    def add_global_flags_to_command(self, cmd: List[Any], is_sd: bool):
        if self.config.enable_dithering:
            cmd.append("-dither")
        if is_sd:
            cmd.extend(["-m", "0"] if not self.config.gen_sd_mipmaps else ["-m"])
        else:
            cmd.extend(["-m", "0"] if not self.config.gen_hd_mipmaps else ["-m"])

    def save_pvr(self, file_path: Path, base_cmd: List[Any], out_base: Path, out_ext: str) -> None:
        if not self._is_running: return
        dims = self.get_dimensions(file_path)
        if not dims:
            self.log.emit(f"[ERROR] No dimensions for {file_path.name}. Skipping PVR save.")
            return
        w, h = dims
        if self.config.generate_hd:
            hd_cmd = base_cmd + ["-i", file_path]
            self.add_global_flags_to_command(hd_cmd, is_sd=False)
            hd_path = out_base.with_name(f"{out_base.name}{self.config.hd_suffix}{out_ext}")
            self.log.emit(f"--- Generating HD: {hd_path.name} ---")
            if not self.run_command(hd_cmd + ["-o", hd_path], cwd=file_path.parent):
                self.log.emit(f"[ERROR] Failed HD for {file_path.name}.")
        if not self._is_running: return
        if self.config.generate_sd:
            sd_cmd = base_cmd + ["-i", file_path]
            self.add_global_flags_to_command(sd_cmd, is_sd=True)
            sd_w, sd_h = max(1, w // 2), max(1, h // 2)
            sd_path = out_base.with_name(f"{out_base.name}{self.config.sd_suffix}{out_ext}")
            self.log.emit(f"--- Generating SD: {sd_path.name} ---")
            if not self.run_command(sd_cmd + ["-r", f"{sd_w},{sd_h}", "-o", sd_path], cwd=file_path.parent):
                self.log.emit(f"[ERROR] Failed SD for {file_path.name}.")

    def _parse_raw_suffixes(self, suffix_str: str) -> List[str]:
        """Correctly parses a complex suffix string into a flat list of suffixes."""
        if not suffix_str:
            return []
        
        flat_list = []
        # Split by semicolon for major groups
        groups = [g.strip() for g in suffix_str.split(';') if g.strip()]
        
        for group_str in groups:
            # Check for sibling definitions (colon)
            if ':' in group_str:
                parts = group_str.split(':', 1)
                primary = parts[0].strip()
                siblings_str = parts[1]
                
                # Add the primary suffix
                if primary:
                    flat_list.append(primary)
                
                # Split the siblings string by comma and add them
                siblings = [s.strip() for s in siblings_str.split(',') if s.strip()]
                flat_list.extend(siblings)
            else:
                # No siblings, just add the group itself
                flat_list.append(group_str)
                
        # Return a list with unique suffixes, preserving order of first appearance
        return list(dict.fromkeys(flat_list))

    def _parse_sibling_suffixes(self, suffix_str: str) -> List[Set[str]]:
        if not suffix_str: return []
        parsed_groups = []
        groups = [g.strip() for g in suffix_str.split(';') if g.strip()]
        for group_str in groups:
            if ':' in group_str:
                parts = group_str.split(':', 1)
                primary = parts[0].strip()
                siblings = {s.strip() for s in parts[1].split(',') if s.strip()}
                siblings.add(primary)
                parsed_groups.append(siblings)
            else:
                parsed_groups.append({group_str})
        return parsed_groups

    def get_texture_type(self, file_path: Path) -> Optional[TextureType]:
        if file_path.suffix.lower() in self.config.exclusive_extensions:
            return self.config.exclusive_format_type
        detection_name = self._get_detection_name(file_path)
        all_suffixes_map = {
            "data": self._parse_raw_suffixes(self.config.data_pbr_suffixes),
            "data_old": self._parse_raw_suffixes(self.config.data_old_suffixes),
            "camo": self._parse_raw_suffixes(self.config.camo_suffixes),
            "srgb": self._parse_raw_suffixes(self.config.color_srgb_suffixes),
            "linear": self._parse_raw_suffixes(self.config.color_linear_suffixes),
        }
        
        if self.config.verbose_logging:
            self.log.emit(f"[DEBUG] Suffix map being used for '{file_path.name}': {all_suffixes_map}")
        
        best_match_suffix = ""
        for suffixes in all_suffixes_map.values():
            for suffix in suffixes:
                if detection_name.endswith(suffix) and len(suffix) > len(best_match_suffix):
                    best_match_suffix = suffix
        if not best_match_suffix:
            return self.config.fallback_type
        conflicting_matches = {
            tex_type for tex_type, suffixes in all_suffixes_map.items()
            if best_match_suffix in suffixes
        }
        if len(conflicting_matches) == 1:
            return list(conflicting_matches)[0]
        parent_dir = file_path.parent
        if parent_dir not in self.sibling_folder_cache:
            self.sibling_folder_cache[parent_dir] = [self._get_detection_name(p) for p in parent_dir.iterdir() if p.is_file()]
        sibling_names = self.sibling_folder_cache[parent_dir]
        base_name = detection_name[:-len(best_match_suffix)]
        if self.config.enable_color_flip_priority and conflicting_matches == {"srgb", "linear"}:
            non_shared_srgb = set(all_suffixes_map["srgb"]) - set(all_suffixes_map["linear"])
            has_srgb_sibling = any(sibling.startswith(base_name) and sibling[len(base_name):] in non_shared_srgb for sibling in sibling_names)
            if has_srgb_sibling:
                self.log.emit(f"[INFO] Color Flip Rule: Found sRGB-only sibling for '{file_path.name}'. Inverting color priority.")
                return "linear" if self.config.priority_color == 'sRGB' else "srgb"
        if self.config.enable_sibling_flip_priority and not conflicting_matches.issubset({"srgb", "linear"}):
            pbr_siblings = self._parse_sibling_suffixes(self.config.data_pbr_suffixes)
            old_siblings = self._parse_sibling_suffixes(self.config.data_old_suffixes)
            parsed_rules = pbr_siblings + old_siblings
            all_possible_siblings = set()
            for group in parsed_rules:
                if best_match_suffix in group:
                    all_possible_siblings.update(group)
            all_possible_siblings.discard(best_match_suffix)
            has_other_sibling = any(sibling.startswith(base_name) and sibling[len(base_name):] in all_possible_siblings for sibling in sibling_names)
            if has_other_sibling:
                self.log.emit(f"[INFO] Sibling Flip Rule: Sibling found for '{file_path.name}'. Resolving with lower priority.")
                if conflicting_matches == {"data", "data_old"}:
                    return "data_old" if self.config.priority_data == 'PBR' else "data"
                if conflicting_matches == {"camo", "data"}:
                    return "data" if self.config.priority_camo_data == 'Camo' else "camo"
        if "data" in conflicting_matches and "data_old" in conflicting_matches:
            return "data" if self.config.priority_data == 'PBR' else "data_old"
        if "srgb" in conflicting_matches and "linear" in conflicting_matches:
            return "srgb" if self.config.priority_color == 'sRGB' else "linear"
        if "camo" in conflicting_matches and "data" in conflicting_matches:
            return "camo" if self.config.priority_camo_data == 'Camo' else "data"
        final_priority_order = ["data", "srgb", "data_old", "camo", "linear"]
        for t in final_priority_order:
            if t in conflicting_matches:
                return t
        return self.config.fallback_type

    def get_astc_block_size(self, tex_type: TextureType) -> str:
        if self.config.astc_format == 'Multi':
            return self.config.astc_formats_multi.get(tex_type, '8x8')
        return self.config.astc_format

    def run_staging(self, source_dir: Path) -> Path:
        output_dir = source_dir.parent / f"{source_dir.name}_staging"
        self.log.emit(f"--- Staging to DDS enabled. Output dir: {output_dir}")
        output_dir.mkdir(exist_ok=True)
        all_exts = set(self.config.staging_nvtt_exts + self.config.staging_pvrtt_exts)
        files_to_process = [p for p in source_dir.rglob('*') if p.suffix.lstrip('.').lower() in all_exts]
        for file_path in files_to_process:
            if not self._is_running: break
            ext = file_path.suffix.lstrip('.').lower()
            rel_path = file_path.relative_to(source_dir)
            dds_path = (output_dir / rel_path).with_suffix('.dds')
            dds_path.parent.mkdir(parents=True, exist_ok=True)
            self.log.emit(f"[STAGING] Converting {file_path.name}")
            cmd = []
            if ext in self.config.staging_nvtt_exts:
                cmd = [self.tools.NVCOMPRESS_EXE]
                quality = self.config.staging_nvtt_quality
                if quality == 'Fast': cmd.append('-fast')
                elif quality == 'Production': cmd.append('-production')
                elif quality == 'Highest': cmd.append('-highest')
                if self.config.staging_nvtt_mipmaps == 'No': cmd.append('-nomips')
                if self.config.staging_nvtt_colorspace == 'sRGB': cmd.append('-srgb')
                encoding = self.config.staging_nvtt_encoding
                if "BC1" in encoding: cmd.append('-bc1')
                elif "BC3" in encoding: cmd.append('-bc3')
                cmd.extend(["-alpha", file_path, dds_path])
            elif ext in self.config.staging_pvrtt_exts:
                cmd = [self.tools.PVRTEXTOOL_CLI_PATH, "-shh", "-i", file_path, "-o", dds_path]
                encoding = self.config.staging_pvrtt_encoding
                if "Original" not in encoding:
                    pvr_format_str = ""
                    if "BC1" in encoding: pvr_format_str = "BC1,ubn"
                    elif "BC3" in encoding: pvr_format_str = "BC3,ubn"
                    elif "RGBA8888" in encoding: pvr_format_str = "r8g8b8a8,ubn"
                    if pvr_format_str:
                        colorspace = self.config.staging_pvrtt_colorspace
                        pvr_colorspace = "srgb" if colorspace == 'sRGB' else "lrgb"
                        cmd.extend(["-f", f"{pvr_format_str},{pvr_colorspace}"])
                if self.config.staging_pvrtt_mipmaps == 'No':
                    cmd.extend(["-m", "0"])
            if cmd and not self.run_command(cmd):
                self.log.emit(f"[ERROR] Failed to stage {file_path.name}. This file will be skipped.")
        return output_dir