import ctypes
from pathlib import Path
from typing import Optional, Tuple, Dict
import re
import subprocess
import sys

from PyQt5.QtCore import pyqtSignal

from .formats import (
    PVR_PIXEL_FORMAT_MAP, DXGI_FORMAT_MAP, VULKAN_FORMAT_MAP, 
    A8_FORMAT, L8_FORMAT, PVRTGENPIXELID4
)

def to_short_path(long_path: Path) -> Path:
    if not hasattr(ctypes.windll, 'kernel32'):
        return long_path

    buffer_size = 260
    short_path_buffer = ctypes.create_unicode_buffer(buffer_size)
    get_short_path = ctypes.windll.kernel32.GetShortPathNameW
    
    if not long_path.exists():
        parent = long_path.parent
        if parent.exists():
            result = get_short_path(str(parent), short_path_buffer, buffer_size)
            if 0 < result < buffer_size:
                return Path(short_path_buffer.value) / long_path.name
        return long_path

    result = get_short_path(str(long_path), short_path_buffer, buffer_size)
    
    if 0 < result < buffer_size:
        return Path(short_path_buffer.value)
    else:
        return long_path

class ChannelAnalysis:
    """Holds the result of a channel constancy analysis."""
    def __init__(self, r_const: bool, g_const: bool, b_const: bool, a_const: bool):
        self.r_is_constant = r_const
        self.g_is_constant = g_const
        self.b_is_constant = b_const
        self.a_is_constant = a_const

    def __repr__(self):
        return f"R:{self.r_is_constant}, G:{self.g_is_constant}, B:{self.b_is_constant}, A:{self.a_is_constant}"



class TextureApiInfo:
    def __init__(self, pvr_id=0, pvr_name="unknown", vk_name="unknown", dxgi_name="unknown"):
        self.pvr_format_id = pvr_id
        self.pvr_format_name = pvr_name
        self.vulkan_format_name = vk_name
        self.dxgi_format_name = dxgi_name

NV_TOOLS_PATH: Path = Path()
PVRTEXTOOL_CLI_PATH: Path = Path()
PVRTEXTLIB_DLL_PATH: Path = Path()
NVCOMPRESS_EXE: Path = Path()
NVDECOMPRESS_EXE: Path = Path()
NVDDSINFO_EXE: Path = Path()
NVTT_EXPORT_EXE: Path = Path()

def update_tool_paths(pvr_path: str, nv_path: str):
    global NV_TOOLS_PATH, PVRTEXTOOL_CLI_PATH, PVRTEXTLIB_DLL_PATH, NVCOMPRESS_EXE, NVDECOMPRESS_EXE, NVDDSINFO_EXE, NVTT_EXPORT_EXE
    
    NV_TOOLS_PATH = Path(nv_path)
    NVCOMPRESS_EXE = NV_TOOLS_PATH / "nvcompress.exe"
    NVDECOMPRESS_EXE = NV_TOOLS_PATH / "nvdecompress.exe"
    NVDDSINFO_EXE = NV_TOOLS_PATH / "nvddsinfo.exe"
    NVTT_EXPORT_EXE = NV_TOOLS_PATH / "nvtt_export.exe"

    pvr_base_path = Path(pvr_path)
    PVRTEXTOOL_CLI_PATH = pvr_base_path / "CLI" / "Windows_x86_64" / "PVRTexToolCLI.exe"
    PVRTEXTLIB_DLL_PATH = pvr_base_path / "Library" / "Windows_x86_64" / "PVRTexLib.dll"

def get_pvr_lib_func(lib, func_name, restype, argtypes):
    func = getattr(lib, func_name)
    func.restype = restype
    func.argtypes = argtypes
    return func


def _is_unopenable_by_pvr(file_path: Path) -> bool:
    """Checks if PVRTexLib can create a handle for the file. A fast check for compatibility."""
    if not PVRTEXTLIB_DLL_PATH.exists():
        return True # Assume it's unopenable if the library is missing
    try:
        pvr_lib = ctypes.CDLL(str(PVRTEXTLIB_DLL_PATH))
        create_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_CreateTextureFromFile", ctypes.c_void_p, [ctypes.c_char_p])
        destroy_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_DestroyTexture", None, [ctypes.c_void_p])
        texture_handle = create_tex(str(to_short_path(file_path)).encode('utf-8'))
        if texture_handle:
            destroy_tex(texture_handle)
            return False # It was opened successfully
        return True # It failed to open
    except (OSError, AttributeError):
        return True

def analyze_channels(file_path: Path, log_signal: pyqtSignal) -> Optional[Dict[str, bool]]:
    if not PVRTEXTLIB_DLL_PATH.exists():
        log_signal.emit("[ERROR] PVRTexLib.dll not found, cannot perform channel analysis.")
        return None
    try:
        pvr_lib = ctypes.CDLL(str(PVRTEXTLIB_DLL_PATH))
        create_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_CreateTextureFromFile", ctypes.c_void_p, [ctypes.c_char_p])
        get_header = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureHeader", ctypes.c_void_p, [ctypes.c_void_p])
        get_pvr_format = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTexturePixelFormat", ctypes.c_uint64, [ctypes.c_void_p])
        decompress = get_pvr_lib_func(pvr_lib, "PVRTexLib_Decompress", ctypes.c_bool, [ctypes.c_void_p, ctypes.c_uint32])
        get_data_ptr = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureDataPtr", ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32])
        get_data_size = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureDataSize", ctypes.c_uint64, [ctypes.c_void_p, ctypes.c_int32, ctypes.c_bool, ctypes.c_bool])
        destroy_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_DestroyTexture", None, [ctypes.c_void_p])

        texture_handle = create_tex(str(to_short_path(file_path)).encode('utf-8'))
        if not texture_handle:
            log_signal.emit(f"[ERROR] PVRTexLib could not create texture for analysis: {file_path.name}")
            return None

        try:
            header_handle = get_header(texture_handle)
            if not header_handle: return None
            
            pvr_id = get_pvr_format(header_handle)
            is_compressed = (pvr_id & 0xffffffff00000000) == 0

            if is_compressed:
                if not decompress(texture_handle, 0):
                    log_signal.emit(f"[ERROR] Decompression failed for analysis: {file_path.name}")
                    return None
                pvr_id = get_pvr_format(header_handle)

            rgba_id = PVRTGENPIXELID4(ord('r'), ord('g'), ord('b'), ord('a'), 8, 8, 8, 8)
            bgra_id = PVRTGENPIXELID4(ord('b'), ord('g'), ord('r'), ord('a'), 8, 8, 8, 8)
            argb_id = PVRTGENPIXELID4(ord('a'), ord('r'), ord('g'), ord('b'), 8, 8, 8, 8)
            abgr_id = PVRTGENPIXELID4(ord('a'), ord('b'), ord('g'), ord('r'), 8, 8, 8, 8)
            
            channel_order_map = { rgba_id: "rgba", bgra_id: "bgra", argb_id: "argb", abgr_id: "abgr" }
            channel_order = channel_order_map.get(pvr_id)

            if not channel_order:
                log_signal.emit(f"[WARNING] Channel analysis not supported for format ID {pvr_id} ({file_path.name}). Skipping auto-detect.")
                return None

            bytes_per_pixel = 4
            data_ptr = get_data_ptr(texture_handle, 0, 0, 0, 0)
            data_size = get_data_size(texture_handle, 0, True, True)
            if not data_ptr or data_size == 0: return None
            
            buffer = ctypes.string_at(data_ptr, data_size)
            
            r_offset, g_offset, b_offset, a_offset = (channel_order.find(c) for c in 'rgba')

            first_r = buffer[r_offset] if r_offset != -1 else 0
            first_g = buffer[g_offset] if g_offset != -1 else 0
            first_b = buffer[b_offset] if b_offset != -1 else 0
            first_a = buffer[a_offset] if a_offset != -1 else 0
            
            results = {'r': True, 'g': True, 'b': True, 'a': True}

            for i in range(bytes_per_pixel, len(buffer), bytes_per_pixel):
                if results['r'] and r_offset != -1 and buffer[i + r_offset] != first_r: results['r'] = False
                if results['g'] and g_offset != -1 and buffer[i + g_offset] != first_g: results['g'] = False
                if results['b'] and b_offset != -1 and buffer[i + b_offset] != first_b: results['b'] = False
                if results['a'] and a_offset != -1 and buffer[i + a_offset] != first_a: results['a'] = False
                if not any(results.values()): break

            return results

        finally:
            if texture_handle: destroy_tex(texture_handle)
    except Exception as e:
        log_signal.emit(f"[ERROR] Manual channel analysis failed: {e}")
    return None


def _get_api_info_from_nvddsinfo(file_path: Path, log_signal: pyqtSignal) -> Optional[TextureApiInfo]:
    try:
        safe_file_path = to_short_path(file_path)
        res = subprocess.run(
            [str(NVDDSINFO_EXE), str(safe_file_path)],

            check=True, capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
            encoding='utf-8', errors='ignore'
        )
        if res.stdout:
            output = res.stdout.lower()
            pvr_name = "unknown"
            if "dxt1" in output or "bc1" in output: pvr_name = "DXT1/BC1"
            elif "dxt3" in output or "bc2" in output: pvr_name = "DXT3/BC2"
            elif "dxt5" in output or "bc3" in output: pvr_name = "DXT5/BC3"

            if "srgb" in output:
                pvr_name += " srgb"

            log_signal.emit(f"[LIB-FALLBACK] nvddsinfo derived PVR name for {file_path.name} as '{pvr_name}'")
            return TextureApiInfo(pvr_name=pvr_name)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        log_signal.emit(f"[ERROR] nvddsinfo fallback failed: {e}")
    return None


def get_texture_api_info(file_path: Path, log_signal: pyqtSignal) -> Optional[TextureApiInfo]:
    if not PVRTEXTLIB_DLL_PATH.exists(): return _get_api_info_from_nvddsinfo(file_path, log_signal)
    
    if file_path.suffix.lower() not in ['.dds', '.dx11.dds', '.pvr']:
        return TextureApiInfo(pvr_name="uncompressed")

    info = None
    try:
        pvr_lib = ctypes.CDLL(str(PVRTEXTLIB_DLL_PATH))
        create_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_CreateTextureFromFile", ctypes.c_void_p, [ctypes.c_char_p])
        get_header = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureHeader", ctypes.c_void_p, [ctypes.c_void_p])
        get_pvr_format = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTexturePixelFormat", ctypes.c_uint64, [ctypes.c_void_p])
        get_vk_format = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureVulkanFormat", ctypes.c_uint32, [ctypes.c_void_p])
        get_dxgi_format = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureDXGIFormat", ctypes.c_uint32, [ctypes.c_void_p])
        destroy_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_DestroyTexture", None, [ctypes.c_void_p])
        
        texture_handle = create_tex(str(to_short_path(file_path)).encode('utf-8'))
        if not texture_handle:
            log_signal.emit(f"[LIB] PVRTexLib failed to create handle for {file_path.name}. Trying fallback.")
            return _get_api_info_from_nvddsinfo(file_path, log_signal)

        try:
            header_handle = get_header(texture_handle)
            if not header_handle:
                log_signal.emit(f"[LIB] Could not get a valid texture header for {file_path.name}. Treating as unknown.")
                return _get_api_info_from_nvddsinfo(file_path, log_signal)

            pvr_id = get_pvr_format(header_handle)
            pvr_name = PVR_PIXEL_FORMAT_MAP.get(pvr_id, f"pvr_id:{pvr_id}")
            if pvr_id == A8_FORMAT: pvr_name = "a8"
            elif pvr_id == L8_FORMAT: pvr_name = "l8"
            
            info = TextureApiInfo(
                pvr_id=pvr_id, pvr_name=pvr_name,
                vk_name=VULKAN_FORMAT_MAP.get(get_vk_format(header_handle), "unknown"),
                dxgi_name=DXGI_FORMAT_MAP.get(get_dxgi_format(header_handle), "unknown")
            )
            log_signal.emit(f"[LIB] API Info for {file_path.name}: PVR={info.pvr_format_name}, VK={info.vulkan_format_name}, DXGI={info.dxgi_format_name}")
            return info
        finally:
            if texture_handle: destroy_tex(texture_handle)
    except (OSError, AttributeError) as e:
        log_signal.emit(f"[ERROR] Failed to use PVRTexLib.dll for API info: {e}. Trying fallback.")
        return _get_api_info_from_nvddsinfo(file_path, log_signal)

def get_dimensions_with_pvrtextlib(file_path: Path, log_signal: pyqtSignal) -> Optional[Tuple[int, int]]:
    if not PVRTEXTLIB_DLL_PATH.exists(): return None
    try:
        pvr_lib = ctypes.CDLL(str(PVRTEXTLIB_DLL_PATH))
        create_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_CreateTextureFromFile", ctypes.c_void_p, [ctypes.c_char_p])
        get_header = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureHeader", ctypes.c_void_p, [ctypes.c_void_p])
        get_width = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureWidth", ctypes.c_uint32, [ctypes.c_void_p, ctypes.c_uint32])
        get_height = get_pvr_lib_func(pvr_lib, "PVRTexLib_GetTextureHeight", ctypes.c_uint32, [ctypes.c_void_p, ctypes.c_uint32])
        destroy_tex = get_pvr_lib_func(pvr_lib, "PVRTexLib_DestroyTexture", None, [ctypes.c_void_p])
        
        texture_handle = create_tex(str(to_short_path(file_path)).encode('utf-8'))
        if not texture_handle: return None
        try:
            header_handle = get_header(texture_handle)
            if not header_handle: return None
            width, height = get_width(header_handle, 0), get_height(header_handle, 0)
            log_signal.emit(f"[LIB] Got dimensions via PVRTexLib: {width}x{height}")
            return width, height
        finally:
            if texture_handle: destroy_tex(texture_handle)
    except (OSError, AttributeError) as e:
        log_signal.emit(f"[ERROR] Failed to use PVRTexLib.dll for dimensions: {e}")
    return None