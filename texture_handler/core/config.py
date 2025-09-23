import configparser
from pathlib import Path
from typing import Dict, Any

# =============================================================================
# --- 1. Configuration and Constants ---
# =============================================================================

class CfgKey:
    # ASTC stuff
    ASTC_FORMAT = 'astc_format'
    ASTC_QUALITY = 'astc_quality'
    ASTC_FORMATS_MULTI = 'astc_formats_multi'

    # Processing Flags
    DO_DATA = 'do_data'
    DO_CAMO = 'do_camo'
    DO_DATA_OLD = 'do_data_old'
    DO_COLOR_LINEAR = 'do_color_linear'
    DO_COLOR_SRGB = 'do_color_srgb'

    # Modes
    DATA_CHANNEL_MODE = 'data_channel_mode'
    CAMO_MODE = 'camo_mode'

    # Detection Rules
    PBR_FOLDERS = 'pbr_folders'
    NON_PBR_FOLDERS = 'non_pbr_folders'
    FALLBACK_TYPE = 'fallback_type'

    # Suffix Lists
    DATA_PBR_SUFFIXES = 'data_pbr_suffixes'
    DATA_OLD_SUFFIXES = 'data_old_suffixes'
    CAMO_SUFFIXES = 'camo_suffixes'
    COLOR_SRGB_SUFFIXES = 'color_srgb_suffixes'
    COLOR_LINEAR_SUFFIXES = 'color_linear_suffixes'
    ADDITIONAL_SUFFIXES = 'additional_suffixes'
    DISPOSABLE_PARTS = 'disposable_parts'
    ENABLE_SUFFIX_COMBINATIONS = 'enable_suffix_combinations'
    MAIN_ENGINE_EXTS = 'main_engine_exts'
    EXCLUSIVE_EXTENSIONS = 'exclusive_extensions'

    # Ignore Lists
    IGNORE_NAMES = 'ignore_names'
    IGNORE_PARTS = 'ignore_parts'
    IGNORE_FOLDERS = 'ignore_folders'
    IGNORE_ENCODINGS = 'ignore_encodings'
    
    # Passthrough
    PASSTHROUGH_ENABLED = 'passthrough_enabled'
    PASSTHROUGH_EXTS = 'passthrough_exts'
    PASSTHROUGH_FILTER_MAIN_IGNORED = 'passthrough_filter_main_ignored'
    PASSTHROUGH_IGNORE_NAMES = 'passthrough_ignore_names'
    PASSTHROUGH_IGNORE_PARTS = 'passthrough_ignore_parts'
    PASSTHROUGH_IGNORE_FOLDERS = 'passthrough_ignore_folders'
    PASSTHROUGH_IGNORE_ENCODINGS = 'passthrough_ignore_encodings'

    # Pre-processor
    PREPROCESSOR_ENABLED = 'preprocessor_enabled'
    PREPROCESSOR_EXTS = 'preprocessor_exts'
    PREPROCESSOR_COLORSPACE = 'preprocessor_colorspace'
    PREPROCESSOR_ENCODING = 'preprocessor_encoding'
    PREPROCESSOR_QUALITY = 'preprocessor_quality'
    PREPROCESSOR_MIPMAPS = 'preprocessor_mipmaps'
    
    # Paths and Directories
    SOURCE_PATH = 'source_path'
    DEST_PATH = 'dest_path'
    PVRTEXTOOL_PATH = 'pvrtextool_path'
    NV_TOOLS_PATH = 'nv_tools_path'
    PREPROCESSOR_DIR = 'preprocessor_dir'
    SRGB_TEMP_DIR = 'srgb_temp_dir'

    # Classification Priorities
    PRIORITY_DATA = 'priority_data'
    PRIORITY_COLOR = 'priority_color'
    PRIORITY_CAMO_DATA = 'priority_camo_data'
    EXCLUSIVE_FORMAT_TYPE = 'exclusive_format_type'

    # stuff
    ENABLE_DITHERING = 'enable_dithering'
    GEN_HD_MIPMAPS = 'gen_hd_mipmaps'
    GEN_SD_MIPMAPS = 'gen_sd_mipmaps'
    COMMAND_TIMEOUT = 'command_timeout'
    NUM_JOBS = 'num_jobs'

    # stuff2
    GENERATE_HD = 'generate_hd' # Added this missing key
    GENERATE_SD = 'generate_sd'
    HD_SUFFIX = 'hd_suffix'
    SD_SUFFIX = 'sd_suffix'

    # Meta
    KEEP_PREPROCESSED_FILES = 'keep_preprocessed_files'
    LAST_PRESET = 'last_preset'

# --- Application Directories and Files ---
APP_DATA_DIR = Path.home() / "Documents" / "Volvo456" / "conv_to_android"
CONFIG_DIR = APP_DATA_DIR / "configs"
CONFIG_FILE = CONFIG_DIR / "config.ini"
PRESETS_DIR = CONFIG_DIR
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

# --- Global ConfigParser instance ---
config = configparser.ConfigParser()

# --- Texture Format Identifiers (PVRTexLib Custom) ---
A8_FORMAT = ord('a') + (8 << 32)
L8_FORMAT = ord('l') + (8 << 32)
REVERSE_FORMAT_MAP = {A8_FORMAT: "A8", L8_FORMAT: "L8"}

# --- Default Suffixes and Identifiers ---
DEFAULT_DATA_PBR_SUFFIXES = "NM:ANM;RM;MASK;MISC;AO"
DEFAULT_DATA_OLD_SUFFIXES = "NM;NM_2"
DEFAULT_CAMO_SUFFIXES = "CM;AO"
DEFAULT_COLOR_SRGB_SUFFIXES = "BC;AM"
DEFAULT_COLOR_LINEAR_SUFFIXES = "AM"
DEFAULT_PBR_FOLDER_NAMES = ["PBR", "images_pbr"]

def get_default_tool_paths() -> Dict[str, str]:
    """Returns a dictionary with the default paths for external tools."""
    return {
        CfgKey.NV_TOOLS_PATH: r"C:\Program Files\NVIDIA Corporation\NVIDIA Texture Tools",
        CfgKey.PVRTEXTOOL_PATH: r"C:\Imagination Technologies\PowerVR_Graphics\PowerVR_Tools\PVRTexTool",
    }

def load_config() -> None:
    """Loads the config.ini file or creates it with defaults if it doesn't exist."""
    if not CONFIG_FILE.exists():
        config['PATHS'] = get_default_tool_paths()
        config['General'] = {CfgKey.LAST_PRESET: 'Default'}
        with open(CONFIG_FILE, 'w') as f:
            config.write(f)
    else:
        config.read(CONFIG_FILE)
        if 'PATHS' not in config:
            config['PATHS'] = get_default_tool_paths()
        if 'General' not in config:
            config['General'] = {CfgKey.LAST_PRESET: 'Default'}
        if CfgKey.PVRTEXTOOL_PATH not in config['PATHS']:
            config['PATHS'][CfgKey.PVRTEXTOOL_PATH] = get_default_tool_paths()[CfgKey.PVRTEXTOOL_PATH]
        if CfgKey.NV_TOOLS_PATH not in config['PATHS']:
            config['PATHS'][CfgKey.NV_TOOLS_PATH] = get_default_tool_paths()[CfgKey.NV_TOOLS_PATH]

def to_bool(value: Any) -> bool:
    """Converts a string or other value to a boolean, robustly."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ('true', '1', 'yes', 'on')
    return bool(value)