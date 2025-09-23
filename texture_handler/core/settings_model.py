from dataclasses import dataclass, field
from typing import Set, Dict, Any, List
import configparser

from .config import (
    CfgKey, to_bool, get_default_tool_paths,
    DEFAULT_DATA_PBR_SUFFIXES, DEFAULT_DATA_OLD_SUFFIXES, DEFAULT_CAMO_SUFFIXES,
    DEFAULT_COLOR_SRGB_SUFFIXES, DEFAULT_COLOR_LINEAR_SUFFIXES, DEFAULT_PBR_FOLDER_NAMES
)

def _to_list(value: Any, delimiter=',') -> List[str]:
    """Converts a comma-separated string to a list, preserving order and removing duplicates."""
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        items = [item.strip() for item in value.split(delimiter) if item.strip()]
        return list(dict.fromkeys(items))
    return []

def _list_to_str(value: List[str], delimiter=',') -> str:
    """Converts a list to a comma-separated string without changing order."""
    return delimiter.join(value)


@dataclass
class SettingsModel:
    _SECTIONS: Dict[str, List[str]] = field(default_factory=lambda: {
        "Paths": [CfgKey.NV_TOOLS_PATH, CfgKey.PVRTEXTOOL_PATH],
        "ProcessingFlags": [CfgKey.DO_DATA, CfgKey.DO_CAMO, CfgKey.DO_DATA_OLD, CfgKey.DO_COLOR_LINEAR, CfgKey.DO_COLOR_SRGB],
        "Modes": [CfgKey.DATA_CHANNEL_MODE, CfgKey.CAMO_MODE],
        "AstcOptions": [CfgKey.ASTC_FORMAT, CfgKey.ASTC_QUALITY],
        "DetectionRules": [CfgKey.PBR_FOLDERS, CfgKey.NON_PBR_FOLDERS, CfgKey.FALLBACK_TYPE],
        "DataAutoAdvanced": [
            'data_auto_advanced_enabled',
            'data_advanced_bc3_map',
            'data_advanced_bc1_map',
            'data_advanced_rgba8_map',
            'data_advanced_unknown_map'
        ],        
        "Suffixes": [CfgKey.DATA_PBR_SUFFIXES, CfgKey.DATA_OLD_SUFFIXES, CfgKey.CAMO_SUFFIXES, CfgKey.COLOR_SRGB_SUFFIXES, CfgKey.COLOR_LINEAR_SUFFIXES, CfgKey.ADDITIONAL_SUFFIXES, CfgKey.DISPOSABLE_PARTS],
        "Engine": [CfgKey.MAIN_ENGINE_EXTS, CfgKey.EXCLUSIVE_EXTENSIONS, CfgKey.ENABLE_SUFFIX_COMBINATIONS, CfgKey.PASSTHROUGH_FILTER_MAIN_IGNORED, CfgKey.KEEP_PREPROCESSED_FILES, CfgKey.ENABLE_DITHERING, 'verbose_logging', 'force_preconvert_encodings', 'save_preconvert_fallback_files', 'main_conversion_enabled', 'run_fallback_conversion', CfgKey.COMMAND_TIMEOUT, CfgKey.NUM_JOBS, 'enable_job_control'],
        "Output": [CfgKey.GENERATE_HD, CfgKey.GENERATE_SD, CfgKey.HD_SUFFIX, CfgKey.SD_SUFFIX, CfgKey.GEN_HD_MIPMAPS, CfgKey.GEN_SD_MIPMAPS],
        "StagingNVTT": ['staging_nvtt_enabled', 'staging_nvtt_exts', 'staging_nvtt_colorspace', 'staging_nvtt_encoding', 'staging_nvtt_quality', 'staging_nvtt_mipmaps'],
        "StagingPVRTT": ['staging_pvrtt_enabled', 'staging_pvrtt_exts', 'staging_pvrtt_colorspace', 'staging_pvrtt_encoding', 'staging_pvrtt_quality', 'staging_pvrtt_mipmaps'],
        "Passthrough": [CfgKey.PASSTHROUGH_ENABLED, CfgKey.PASSTHROUGH_EXTS, CfgKey.PASSTHROUGH_IGNORE_NAMES, CfgKey.PASSTHROUGH_IGNORE_PARTS, CfgKey.PASSTHROUGH_IGNORE_FOLDERS, CfgKey.PASSTHROUGH_IGNORE_ENCODINGS],
        "Priorities": [CfgKey.PRIORITY_DATA, CfgKey.PRIORITY_COLOR, CfgKey.PRIORITY_CAMO_DATA, CfgKey.EXCLUSIVE_FORMAT_TYPE],
        "AstcMultiEncode": ['astc_formats_multi'],
        "Experimental": ['enable_color_flip_priority', 'enable_sibling_flip_priority']
    }, repr=False)

    nv_tools_path: str = get_default_tool_paths()[CfgKey.NV_TOOLS_PATH]
    pvrtextool_path: str = get_default_tool_paths()[CfgKey.PVRTEXTOOL_PATH]
    source_path: str = ""
    dest_path: str = ""
    do_data: bool = True; do_camo: bool = True; do_data_old: bool = True; do_color_linear: bool = True; do_color_srgb: bool = True
    data_channel_mode: str = 'Auto'; camo_mode: str = 'Blitz'
    astc_format: str = 'Multi'; astc_quality: str = 'astcveryfast'
    astc_formats_multi: Dict[str, str] = field(default_factory=lambda: {'srgb': '8x8', 'camo': '6x6', 'data': '8x5', 'data_old': '6x6', 'linear': '6x6'})
    ignore_names: List[str] = field(default_factory=list); ignore_parts: List[str] = field(default_factory=list); ignore_folders: List[str] = field(default_factory=list); ignore_encodings: List[str] = field(default_factory=list)
    pbr_folders: List[str] = field(default_factory=lambda: DEFAULT_PBR_FOLDER_NAMES)
    non_pbr_folders: List[str] = field(default_factory=lambda: ["images", "NonPBR","CamouflageMasks"])
    fallback_type: str = 'linear'
    
    # Suffixes are now strings to preserve the sibling structure
    data_pbr_suffixes: str = DEFAULT_DATA_PBR_SUFFIXES
    data_old_suffixes: str = DEFAULT_DATA_OLD_SUFFIXES
    camo_suffixes: str = DEFAULT_CAMO_SUFFIXES
    color_srgb_suffixes: str = DEFAULT_COLOR_SRGB_SUFFIXES
    color_linear_suffixes: str = DEFAULT_COLOR_LINEAR_SUFFIXES
    
    additional_suffixes: List[str] = field(default_factory=lambda: ["_hd", "_sd", "_skin"])
    disposable_parts: List[str] = field(default_factory=lambda: [".dx11"])
    main_engine_exts: List[str] = field(default_factory=lambda: ["dds", "pvr"])
    exclusive_extensions: List[str] = field(default_factory=lambda: [".pvr"])
    enable_suffix_combinations: bool = True 
    passthrough_filter_main_ignored: bool = False 
    keep_preprocessed_files: bool = False 
    enable_dithering: bool = False
    generate_hd: bool = True 
    generate_sd: bool = True 
    gen_hd_mipmaps: bool = False 
    gen_sd_mipmaps: bool = True
    hd_suffix: str = ".hd.astc" 
    sd_suffix: str = ".astc"
    force_preconvert_encodings: List[str] = field(default_factory=lambda: ["bc3 srgb", "rgba8888", "timeout"])
    
    run_fallback_conversion: bool = True
    save_preconvert_fallback_files: bool = False
    
    main_conversion_enabled: bool = True
    verbose_logging: bool = False
    command_timeout: int = 300
    enable_job_control: bool = True
    num_jobs: int = 0
    
    staging_nvtt_enabled: bool = True
    staging_nvtt_exts: List[str] = field(default_factory=lambda: ["tga", "png"])
    staging_nvtt_colorspace: str = 'Linear'; staging_nvtt_encoding: str = 'BC3 (DXT5)'; staging_nvtt_quality: str = 'Default'; staging_nvtt_mipmaps: str = 'No'
    
    staging_pvrtt_enabled: bool = True
    staging_pvrtt_exts: List[str] = field(default_factory=lambda: ["pvr"])
    staging_pvrtt_colorspace: str = 'Linear'; staging_pvrtt_encoding: str = 'Original (Passthrough)'; staging_pvrtt_quality: str = 'Default'; staging_pvrtt_mipmaps: str = 'No'

    passthrough_enabled: bool = True
    passthrough_exts: List[str] = field(default_factory=lambda: ["sc2", "scg", "yaml", "dvpl"])
    passthrough_ignore_names: List[str] = field(default_factory=list); passthrough_ignore_parts: List[str] = field(default_factory=list); passthrough_ignore_folders: List[str] = field(default_factory=list); passthrough_ignore_encodings: List[str] = field(default_factory=list)
    priority_data: str = 'PBR'; priority_color: str = 'sRGB'; priority_camo_data: str = 'Data'; exclusive_format_type: str = 'camo'
    preprocessor_dir: str = ""; srgb_temp_dir: str = ""
    data_auto_advanced_enabled: bool = True
    data_advanced_bc3_map: str = "GA"
    data_advanced_bc1_map: str = "RG"
    data_advanced_rgba8_map: str = "RGBA"
    data_advanced_unknown_map: str = "RGBA"
    
    enable_color_flip_priority: bool = True
    enable_sibling_flip_priority: bool = True

    def to_dict(self) -> Dict[str, str]:
        data = {}
        for section, keys in self._SECTIONS.items():
            for key in keys:
                value = getattr(self, key)
                if key == 'astc_formats_multi' and isinstance(value, dict):
                    for sub_key, sub_val in value.items():
                        data[f"astc_multi_{sub_key}"] = str(sub_val)
                elif isinstance(value, list):
                    data[key] = _list_to_str(value)
                else:
                    data[key] = str(value)
        return data

    def load_from_config(self, parser: configparser.ConfigParser, is_preset: bool = False):
        suffix_keys = {CfgKey.DATA_PBR_SUFFIXES, CfgKey.DATA_OLD_SUFFIXES, CfgKey.CAMO_SUFFIXES, CfgKey.COLOR_SRGB_SUFFIXES, CfgKey.COLOR_LINEAR_SUFFIXES}
        
        for section, keys in self._SECTIONS.items():
            if is_preset and section == "Paths":
                continue

            section_to_check = section
            if section in ["StagingNVTT", "StagingPVRTT"] and not parser.has_section(section) and parser.has_section("Preprocessor"):
                section_to_check = "Preprocessor"

            if not parser.has_section(section_to_check):
                continue
                
            for key in keys:
                if not parser.has_option(section_to_check, key):
                    if key == 'run_fallback_conversion' and parser.has_option(section_to_check, 'save_preconvert_fallback_files'):
                        value_str = parser.get(section_to_check, 'save_preconvert_fallback_files')
                        setattr(self, key, to_bool(value_str))
                    if key in ['staging_nvtt_enabled', 'staging_pvrtt_enabled'] and parser.has_option(section_to_check, 'preprocessor_enabled'):
                         value_str = parser.get(section_to_check, 'preprocessor_enabled')
                         setattr(self, key, to_bool(value_str))
                    continue
                
                value_str = parser.get(section_to_check, key)
                
                if key == 'astc_formats_multi':
                    multi_data = {}
                    for multi_key in self.astc_formats_multi.keys():
                        if parser.has_option(section_to_check, multi_key):
                            multi_data[multi_key] = parser.get(section_to_check, multi_key)
                    self.astc_formats_multi = multi_data
                    continue

                target_attr = getattr(self, key)
                attr_type = self.__annotations__.get(key, type(target_attr))
                
                if key in suffix_keys:
                    setattr(self, key, value_str)
                elif attr_type == bool:
                    setattr(self, key, to_bool(value_str))
                elif attr_type == List[str]:
                    setattr(self, key, _to_list(value_str))
                elif attr_type == int:
                    try:
                        setattr(self, key, int(value_str))
                    except (ValueError, TypeError):
                        pass
                else:
                    setattr(self, key, value_str)

    def save_to_config(self, parser: configparser.ConfigParser, is_preset: bool = False):
        for section, keys in self._SECTIONS.items():
            if is_preset and section == "Paths":
                continue
                
            if not parser.has_section(section):
                parser.add_section(section)
            for key in keys:
                value = getattr(self, key)
                
                if key == 'astc_formats_multi' and isinstance(value, dict):
                    for sub_key, sub_val in value.items():
                        parser.set(section, sub_key, str(sub_val))
                    continue

                if isinstance(value, list):
                    parser.set(section, key, _list_to_str(value))
                else:
                    parser.set(section, key, str(value))